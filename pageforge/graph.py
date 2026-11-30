"""LangGraph owns a bounded generate→check→repair loop with observable terminal states."""

import hashlib
import time
from datetime import datetime, timezone
from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from opentelemetry import trace

from .memory import Memory
from .models import RunRequest
from .providers import Provider
from .sandbox import check, node_json
from .storage import run_dir, write_report

tracer = trace.get_tracer("pageforge")


class State(TypedDict, total=False):
    source: str
    issues: list[dict]
    passed: bool
    attempts: list[dict]
    repairs: list[dict]
    memories: list[dict]


async def run_agent(
    run_id: str,
    request: RunRequest,
    *,
    memory: Memory | None = None,
    checker=check,
    max_repairs: int = 3,
    learn: bool = True,
) -> dict:
    started = time.perf_counter()
    provider = Provider(request.provider)
    owned_memory = memory is None
    memory = memory or Memory()
    brief, brand = request.brief, request.brand
    events = []
    report = {
        "id": run_id,
        "status": "running",
        "request": request.model_dump(),
        "created_at": datetime.now(timezone.utc).isoformat(),
        "attempts": [],
        "repairs": [],
        "events": events,
        "evidence_type": "deterministic_fixture_real_browser"
        if request.provider == "fixture"
        else "live_model_real_browser",
    }

    def record(name, detail):
        event = {
            "stage": name,
            "elapsed_ms": round((time.perf_counter() - started) * 1000, 2),
            "detail": detail,
        }
        events.append(event)

    async def plan(state):
        record("plan", " → ".join(brief.required_sections))
        memories = (
            memory.search(brand.fingerprint(), brief.product + " " + brief.audience)
            if request.config == "memory"
            else []
        )
        return {"memories": memories, "attempts": [], "repairs": []}

    async def generate(state):
        record("generate", f"provider={request.provider}; memory_recipes={len(state['memories'])}")
        source = await provider.generate(brief, brand, state["memories"])
        return {"source": source}

    async def verify(state):
        index = len(state["attempts"])
        record("check", f"attempt={index}; viewports=390,768,1440")
        findings = await checker(
            state["source"], brief, brand, run_id, index, fixture=request.provider == "fixture"
        )
        attempt = {"index": index, **findings}
        attempts = [*state["attempts"], attempt]
        report.update(attempts=attempts, repairs=state["repairs"], usage=provider.usage())
        write_report(run_id, report)
        return {
            "source": findings.get("source", state["source"]),
            "issues": findings["issues"],
            "passed": findings["passed"],
            "attempts": attempts,
        }

    async def repair(state):
        before = state["source"]
        record(
            "repair",
            f"strategy={'whole-file' if request.config == 'repair' else 'DOM-grounded AST'}",
        )
        if request.config == "repair":
            after = await provider.regenerate(before, state["issues"], brief, brand)
            detail = {
                "strategy": "whole-file",
                "edits": 1,
                "beforeHash": hashlib.sha256(before.encode()).hexdigest(),
                "afterHash": hashlib.sha256(after.encode()).hexdigest(),
            }
        else:
            patches = await provider.repair(before, state["issues"], brief, brand)
            if not patches:
                raise RuntimeError("No safe targeted repair available; human review required")
            detail = await node_json(
                "sandbox/patch.mjs",
                {
                    "source": before,
                    "expectedHash": hashlib.sha256(before.encode()).hexdigest(),
                    "patches": [p.model_dump() for p in patches],
                },
            )
            after = detail.pop("source")
            detail["patches"] = [p.model_dump() for p in patches]
        detail.update(before_source=before, after_source=after)
        return {"source": after, "repairs": [*state["repairs"], detail]}

    def route(state):
        if state["passed"] or request.config == "single" or len(state["repairs"]) >= max_repairs:
            return "finish"
        return "repair"

    async def finish(state):
        if learn and state["passed"] and request.config == "memory" and state["repairs"]:
            for issue in state["attempts"][0]["issues"]:
                memory.add(
                    brand.fingerprint(),
                    brief.product + " " + brief.audience,
                    {
                        "code": issue["code"],
                        "resolution": "Use approved brand tokens and required accessible content",
                    },
                )
            record("learn", "Stored brand-scoped failure taxonomy; no test reference answers")
        status = "passed" if state["passed"] else "escalated"
        record("finish", status)
        report.update(
            status=status,
            attempts=state["attempts"],
            repairs=state["repairs"],
            usage=provider.usage(),
            latency_ms=round((time.perf_counter() - started) * 1000, 2),
            memory_hits=len(state["memories"]),
        )
        write_report(run_id, report)
        return {}

    def observed(name, function):
        async def step(state):
            with tracer.start_as_current_span(name) as span:
                span.set_attribute("pageforge.run_id", run_id)
                return await function(state)

        return step

    graph = StateGraph(State)
    for name, function in {
        "plan": plan,
        "generate": generate,
        "check": verify,
        "repair": repair,
        "finish": finish,
    }.items():
        graph.add_node(name, observed(name, function))
    graph.add_edge(START, "plan")
    graph.add_edge("plan", "generate")
    graph.add_edge("generate", "check")
    graph.add_conditional_edges("check", route, {"repair": "repair", "finish": "finish"})
    graph.add_edge("repair", "check")
    graph.add_edge("finish", END)
    try:
        with tracer.start_as_current_span("pageforge.run"):
            await graph.compile().ainvoke({}, config={"recursion_limit": 30})
    except Exception as error:
        # Errors are terminal evidence, never an unverified green status.
        report.update(
            status="error",
            error=str(error)[:2000],
            latency_ms=(time.perf_counter() - started) * 1000,
            usage=provider.usage(),
        )
        write_report(run_id, report)
    finally:
        if owned_memory:
            memory.close()
    run_dir(run_id).mkdir(parents=True, exist_ok=True)
    return report
