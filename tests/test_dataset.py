"""Distinct identifiers alone are insufficient: benchmark and warm-up content must differ."""

import json

from pageforge.storage import ROOT


def content(folder):
    values = []
    for path in sorted((ROOT / "evals" / folder).glob("*.json")):
        brief = json.loads(path.read_text())["brief"]
        brief.pop("id")
        values.append(json.dumps(brief, sort_keys=True))
    return values


def test_frozen_briefs_are_unique_and_disjoint_from_warmup():
    held_out, warmup = content("briefs"), content("warmup")
    assert len(held_out) == len(set(held_out)) == 30
    assert len(warmup) == len(set(warmup)) == 10
    assert set(held_out).isdisjoint(warmup)


def test_seed_matrix_contains_one_hundred_unique_combinations():
    from collections import Counter
    from pageforge.fixtures import DEFECTS

    cases = json.loads((ROOT / "evals/seeded_bugs/cases.json").read_text())
    assert len(cases) == len({(case["brief_id"], case["injected"]) for case in cases}) == 100
    assert Counter(case["injected"] for case in cases) == Counter({code: 10 for code in DEFECTS})
