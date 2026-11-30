"use client";
// Generated code stays outside this origin; the workbench displays evidence artifacts.
import { useEffect, useState } from "react";

type Finding = {
  code: string;
  node: string;
  selector: string;
  file?: string;
  line?: number;
  expected: string;
  actual: string;
  viewport: string;
  message: string;
};
type Attempt = {
  index: number;
  passed: boolean;
  issues: Finding[];
  source: string;
  latency_ms: number;
  screenshots: Record<string, string>;
};
type Run = {
  id: string;
  status: string;
  request: {
    brief: { product: string; audience: string };
    config: string;
    provider: string;
  };
  attempts: Attempt[];
  repairs: {
    strategy: string;
    edits: number;
    before_source: string;
    after_source: string;
  }[];
  events?: { stage: string; elapsed_ms: number; detail: string }[];
  latency_ms?: number;
  error?: string;
  usage?: { api_cost_usd: number | null; calls: number };
};

const brand = {
  name: "Evergreen",
  colors: {
    surface: "#f4f3ed",
    ink: "#172c25",
    accent: "#d2ed89",
    muted: "#53665d",
    white: "#ffffff",
  },
  fonts: ["Arial", "sans-serif"],
  spacing: [0, 4, 8, 12, 16, 20, 24, 32, 40, 48, 64, 80, 96],
  banned_phrases: ["guaranteed profits", "risk-free", "best in the world"],
  disclaimer: "Illustrative demo. No customer outcomes are guaranteed.",
};
const image = (run: Run, attempt: number, viewport: string) =>
  `/api/runs/${run.id}/screenshots/${attempt}/${viewport}`;
const unique = (findings: Finding[]) => [
  ...new Map(findings.map((x) => [`${x.code}:${x.node}`, x])).values(),
];

export default function Home() {
  const [runs, setRuns] = useState<Run[]>([]),
    [selected, setSelected] = useState("");
  const [product, setProduct] = useState("Fieldnote"),
    [audience, setAudience] = useState("Independent creative teams");
  const [viewport, setViewport] = useState("desktop"),
    [tab, setTab] = useState("evidence");
  const [busy, setBusy] = useState(false),
    [error, setError] = useState("");
  const [slider, setSlider] = useState(50),
    [compare, setCompare] = useState(false);
  const [audienceCompare, setAudienceCompare] = useState(false);
  const current = runs.find((x) => x.id === selected) || runs[0];
  const final = current?.attempts?.at(-1),
    first = current?.attempts?.[0];
  async function refresh() {
    try {
      const response = await fetch("/api/runs");
      if (!response.ok)
        throw new Error("The backend is offline. Start the API to load runs.");
      setRuns(await response.json());
    } catch (e) {
      setError(String(e));
    }
  }
  useEffect(() => {
    void refresh();
    const timer = setInterval(refresh, 4000);
    return () => clearInterval(timer);
  }, []);
  async function generate() {
    setBusy(true);
    setError("");
    try {
      const response = await fetch("/api/runs", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          brief: {
            id: `demo-${Date.now()}`,
            product,
            audience,
            goal: "a more focused working day",
            cta: "Explore the workspace",
            required_sections: ["hero", "features", "proof", "footer"],
          },
          brand,
          audiences: [audience, "Growing operations teams"],
          config: "grounded",
          provider: "fixture",
        }),
      });
      if (!response.ok)
        throw new Error(
          (await response.json()).detail || "Could not create variants",
        );
      const data = await response.json();
      setSelected(data.ids[0]);
      await refresh();
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  }
  return (
    <div className="shell">
      <aside className="sidebar">
        <a className="logo" href="/" >
          <span className="logo-symbol">
            P<span>↗</span>
          </span>
          pageforge<span className="version">0.1</span>
        </a>
        <div className="workspace-label">
          WORKSPACE <span>⌘ K</span>
        </div>
        <button className="nav-item active" onClick={() => setTab("evidence")}>
          <span>▧</span> Generation lab{" "}
          <span className="nav-count">{runs.length}</span>
        </button>
        <a
          className="nav-item"
          href="https://github.com/jatinmallarapu/pageforge/tree/main/evals"
        >
          <span>◈</span> Evaluation suite <span>↗</span>
        </a>
        <a
          className="nav-item"
          href="https://github.com/jatinmallarapu/pageforge#how-validation-works"
        >
          <span>▤</span> Validation rules <span>↗</span>
        </a>
        <div className="sidebar-bottom">
          <span className="dot" /> LOCAL WORKBENCH
          <p>
            Generated is a starting point.
            <br />
            Verified is the standard.
          </p>
          <a href="https://github.com/jatinmallarapu/pageforge">
            View source ↗
          </a>
        </div>
      </aside>
      <main className="workspace">
        <header className="topbar">
          <div>
            Workspace <span>/</span> <strong>Generation lab</strong>
          </div>
          <div className="topbar-right">
            <span className="provider-pill">◉ Fixture provider · $0 API</span>
            <a href="https://github.com/jatinmallarapu/pageforge">
              Documentation ↗
            </a>
            <span className="avatar">JM</span>
          </div>
        </header>
        <section className="intro">
          <div>
            <p className="eyebrow">BUILD. INSPECT. REPAIR.</p>
            <h1>
              A page is a hypothesis.
              <br />
              <em>Make it earn the green.</em>
            </h1>
            <p className="intro-copy">
              From a brief to on-brand variants. Real browser checks.
              <br className="desktop-break" /> Targeted repairs. Every decision
              leaves a trace.
            </p>
          </div>
          <div
            className="loop-diagram"
            aria-label="Plan generate check repair workflow"
          >
            <span>01 PLAN</span>
            <i>→</i>
            <span>02 GENERATE</span>
            <i>↓</i>
            <span className="loop-check">
              03 CHECK <b>✓</b>
            </span>
            <i>←</i>
            <span>04 REPAIR</span>
            <small>A bounded loop. A visible outcome.</small>
          </div>
        </section>
        <section className="brief-bar" aria-label="Generation brief">
          <div className="brief-number">01</div>
          <label>
            PRODUCT
            <input
              value={product}
              onChange={(e) => setProduct(e.target.value)}
              maxLength={100}
            />
          </label>
          <label className="audience-field">
            AUDIENCE
            <input
              value={audience}
              onChange={(e) => setAudience(e.target.value)}
              maxLength={150}
            />
          </label>
          <div className="brand-token">
            <span>BRAND</span>
            <div>
              <i style={{ background: brand.colors.ink }} />
              <i style={{ background: brand.colors.accent }} />
              <i style={{ background: brand.colors.surface }} /> Evergreen
            </div>
          </div>
          <button
            className="generate"
            onClick={generate}
            disabled={busy || !product.trim() || !audience.trim()}
          >
            {busy ? "Queuing…" : "Generate 2 variants"} <span>↗</span>
          </button>
        </section>
        {error && (
          <div className="error" role="alert">
            {error}
            <button
              onClick={() => {
                setError("");
                void refresh();
              }}
            >
              Retry
            </button>
          </div>
        )}
        <section className="results-header">
          <div>
            <h2>
              The evidence desk <span>{runs.length} RUNS</span>
            </h2>
            <p>Inspect the page, then inspect the proof.</p>
          </div>
          <div className="viewports" role="group" aria-label="Preview viewport">
            {["mobile", "tablet", "desktop"].map((x) => (
              <button
                key={x}
                className={viewport === x ? "selected" : ""}
                onClick={() => setViewport(x)}
              >
                {x === "mobile" ? "▯" : x === "tablet" ? "▣" : "▰"} {x}
              </button>
            ))}
          </div>
        </section>
        <div className="evidence-grid">
          <section className={`variant-panel ${audienceCompare ? "audience-mode" : ""}`}>
            <div className="panel-heading">
              <span className="small-label">GENERATED VARIANTS</span>
              <button className="compare-audiences" disabled={runs.length < 2} aria-pressed={audienceCompare} onClick={() => setAudienceCompare(!audienceCompare)}>
                {audienceCompare ? "Inspect one variant" : "Compare audiences"} ⇄
              </button>
              <span className="subtle">
                {viewport === "mobile"
                  ? "390"
                  : viewport === "tablet"
                    ? "768"
                    : "1440"}
                px viewport
              </span>
            </div>
            {runs.length > 0 ? (
              <>
                <div className="variant-tabs">
                  {runs.slice(0, 6).map((run, i) => (
                    <button
                      key={run.id}
                      className={current?.id === run.id ? "selected" : ""}
                      onClick={() => {
                        setSelected(run.id);
                        setCompare(false);
                      }}
                    >
                      <span className={`status-dot ${run.status}`} />{" "}
                      {run.request.brief.product} <small>/{i + 1}</small>
                    </button>
                  ))}
                </div>
                {audienceCompare && <div className="variant-comparison">{runs.slice(0,2).map(run => {
                  const attempt = run.attempts.at(-1);
                  return <figure key={run.id}><figcaption><span className={`status-dot ${run.status}`}/>{run.request.brief.audience}</figcaption>{attempt?.screenshots?.[viewport] ? <img src={image(run,attempt.index,viewport)} alt={`${viewport} variant for ${run.request.brief.audience}`}/> : <p>Waiting for browser evidence…</p>}</figure>;
                })}</div>}
                <div className="browser-chrome">
                  <span />
                  <span />
                  <span />
                  <div>
                    preview.pageforge / {current?.request.brief.audience}
                  </div>
                  <span className="preview-status">{current?.status}</span>
                </div>
                <div className={`page-preview ${viewport}`} tabIndex={0} role="region" aria-label="Generated page preview">
                  {final?.screenshots?.[viewport] ? (
                    <div className="image-stack">
                      <img
                        src={image(current, final.index, viewport)}
                        alt={`Verified ${viewport} landing-page variant for ${current.request.brief.audience}`}
                      />
                      {compare && first && (
                        <img
                          className="before-image"
                          style={{ clipPath: `inset(0 ${100 - slider}% 0 0)` }}
                          src={image(current, 0, viewport)}
                          alt="Initial page before repair"
                        />
                      )}
                    </div>
                  ) : (
                    <div className="empty-preview">
                      <span className="spinner" />
                      <h3>
                        {current?.status === "error"
                          ? "Run needs attention"
                          : "Evidence is on its way"}
                      </h3>
                      <p>
                        {current?.error ||
                          "Building the page and checking three viewports."}
                      </p>
                    </div>
                  )}
                </div>
                {final && (
                  <div className="preview-footer">
                    <span>
                      {first?.issues.length || 0} initial findings →{" "}
                      {final.issues.length} final findings
                    </span>
                    <button
                      onClick={() => setCompare(!compare)}
                      disabled={!current.repairs.length}
                    >
                      {compare ? "Hide comparison" : "Compare before / after"} ⇄
                    </button>
                  </div>
                )}
                {compare && (
                  <label className="diff-slider">
                    BEFORE
                    <input
                      type="range"
                      min="0"
                      max="100"
                      value={slider}
                      onChange={(e) => setSlider(Number(e.target.value))}
                      aria-label="Before and after screenshot split"
                    />
                    AFTER
                  </label>
                )}
              </>
            ) : (
              <div className="empty-preview">
                <div className="empty-icon">▧</div>
                <h3>Your next variant starts here.</h3>
                <p>
                  Add a product and an audience, then generate.
                  <br />
                  No API key is required for the fixture demo.
                </p>
                <button className="secondary" onClick={generate}>
                  Run the first brief ↗
                </button>
              </div>
            )}
          </section>
          <aside className="inspection-panel">
            <div className="inspection-tabs">
              {["evidence", "history", "source"].map((x) => (
                <button
                  key={x}
                  className={tab === x ? "selected" : ""}
                  onClick={() => setTab(x)}
                >
                  {x}
                </button>
              ))}
            </div>
            <div className="inspection-content" tabIndex={0} role="region" aria-label="Validation evidence details">
              {current ? (
                <>
                  <div className="run-status">
                    <span className={`status-label ${current.status}`}>
                      {current.status === "passed"
                        ? "✓ Verified"
                        : current.status === "escalated"
                          ? "↗ Human review"
                          : current.status === "error"
                            ? "! Run error"
                            : "◌ In progress"}
                    </span>
                    <span className="subtle">{current.id.slice(0, 8)}</span>
                  </div>
                  <div className="stat-row">
                    <div>
                      <strong>{first?.passed ? "PASS" : "FAIL"}</strong>
                      <span>INITIAL CHECK</span>
                    </div>
                    <div>
                      <strong>{current.repairs.length}</strong>
                      <span>REPAIRS</span>
                    </div>
                    <div>
                      <strong>
                        {current.latency_ms
                          ? (current.latency_ms / 1000).toFixed(1) + "s"
                          : "—"}
                      </strong>
                      <span>ELAPSED</span>
                    </div>
                  </div>
                  {tab === "evidence" && (
                    <>
                      <div className="rule-summary">
                        <h3>Validation coverage</h3>
                        {[
                          ["Brand tokens", "Palette, fonts, spacing"],
                          ["Layout", "390 · 768 · 1440px"],
                          ["Accessibility", "axe-core serious / critical"],
                          ["Copy contract", "CTA, disclaimer, banned phrases"],
                        ].map(([name, description]) => (
                          <div className="rule-row" key={name}>
                            <span
                              className={
                                final?.passed ? "rule-check" : "rule-pending"
                              }
                            >
                              {final?.passed ? "✓" : "◌"}
                            </span>
                            <div>
                              <strong>{name}</strong>
                              <p>{description}</p>
                            </div>
                            <span className="subtle">
                              {final?.passed ? "PASS" : "CHECK"}
                            </span>
                          </div>
                        ))}
                      </div>
                      <div className="findings-title">
                        <h3>Initial findings</h3>
                        <span>{unique(first?.issues || []).length}</span>
                      </div>
                      {unique(first?.issues || [])
                        .slice(0, 8)
                        .map((issue, i) => (
                          <div className="finding" key={i}>
                            <div>
                              <span className="finding-code">
                                {issue.code.replaceAll("_", " ")}
                              </span>
                              <span className="finding-location">
                                {issue.file || "DOM"}:{issue.line || "?"}
                              </span>
                            </div>
                            <code>{issue.selector}</code>
                            <p>
                              <span>Observed</span>{" "}
                              {issue.actual ||
                                (issue.code.startsWith("a11y:")
                                  ? "Flagged by axe; see expected rule below"
                                  : "(missing)")}
                            </p>
                            <p>
                              <span>Expected</span> {issue.expected}
                            </p>
                          </div>
                        ))}
                      {!first?.issues.length && (
                        <p className="subtle">No initial findings recorded.</p>
                      )}
                    </>
                  )}
                  {tab === "history" && (
                    <>
                      <h3 className="section-title">Repair trajectory</h3>
                      {current.attempts.map((attempt, i) => (
                        <div className="history-item" key={i}>
                          <span
                            className={`history-marker ${attempt.passed ? "pass" : ""}`}
                          >
                            {attempt.passed ? "✓" : i + 1}
                          </span>
                          <div>
                            <strong>
                              {i === 0
                                ? "Initial generation"
                                : `After repair ${i}`}
                            </strong>
                            <p>
                              {attempt.issues.length} findings ·{" "}
                              {(attempt.latency_ms / 1000).toFixed(1)}s browser
                              check
                            </p>
                            {current.repairs[i - 1] && (
                              <code>
                                {current.repairs[i - 1].strategy} ·{" "}
                                {current.repairs[i - 1].edits} edits
                              </code>
                            )}
                          </div>
                        </div>
                      ))}
                      <h3 className="section-title">Tool trace</h3>
                      {current.events?.map((event, i) => (
                        <div className="trace" key={i}>
                          <span>{(event.elapsed_ms / 1000).toFixed(1)}s</span>
                          <div>
                            <strong>{event.stage}</strong>
                            <p>{event.detail}</p>
                          </div>
                        </div>
                      ))}
                    </>
                  )}
                  {tab === "source" && (
                    <>
                      <h3 className="section-title">Verified component</h3>
                      <p className="subtle">
                        The source that produced this browser evidence.
                      </p>
                      <pre tabIndex={0}>
                        {final?.source || "Waiting for the first build…"}
                      </pre>
                      {current.repairs.map((repair, i) => (
                        <details key={i}>
                          <summary>
                            Repair {i + 1} · {repair.strategy}
                          </summary>
                          <h4>Before</h4>
                          <pre tabIndex={0}>{repair.before_source}</pre>
                          <h4>After</h4>
                          <pre tabIndex={0}>{repair.after_source}</pre>
                        </details>
                      ))}
                    </>
                  )}
                  <div className="evidence-note">
                    {current.request.provider === "fixture"
                      ? "Deterministic fixture + real Chromium. This is software validation evidence, not an LLM quality score."
                      : "Live model run. Check usage and validation evidence before interpreting quality."}
                  </div>
                </>
              ) : (
                <div className="inspection-placeholder">
                  <span>◈</span>
                  <h3>Nothing hidden.</h3>
                  <p>
                    Selectors, computed values, source lines and targeted edits
                    appear here after your first run.
                  </p>
                </div>
              )}
            </div>
          </aside>
        </div>
        <footer className="workspace-footer">
          <span>PAGEFORGE / OPEN-SOURCE INTERFACE ENGINEERING</span>
          <span>
            Bounded repairs. Explicit escalation. No invented results.
          </span>
        </footer>
      </main>
    </div>
  );
}
