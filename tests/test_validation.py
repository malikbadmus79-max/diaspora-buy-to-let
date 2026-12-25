"""Phase 4: the saved results follow the committed rules, and the exact checks still hold against the warehouse."""
import json
import re
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import validate  # noqa: E402
from warehouse import connect  # noqa: E402

SUMMARY = pd.read_csv(ROOT / "docs" / "validation_summary.csv").set_index("check")
BAD = pd.read_csv(ROOT / "docs" / "validation_mismatches.csv")
CELLS = pd.read_parquet(ROOT / "data" / "interim" / "validation_cells.parquet")


@pytest.fixture(scope="module")
def c():
    return connect()


def test_rules_unchanged_since_before_the_checks():
    first = subprocess.run(["git", "show", "1270fc7:docs/validation_rules.json"], cwd=ROOT, capture_output=True, check=True).stdout
    assert json.loads(first) == json.loads((ROOT / "docs" / "validation_rules.json").read_text(encoding="utf-8"))


def test_results_follow_the_rules():
    """Pass or fail worked out again from each pair of figures, not from the saved flags."""
    assert set(SUMMARY.index) == set(validate.RULES["checks"])
    for check, rule in validate.RULES["checks"].items():
        if "min_pct" not in rule:
            continue
        x = CELLS[CELLS.check == check]
        gap = 100 * (x.ours / x.official - 1)
        outside = int(((gap < rule["min_pct"]) | (gap > rule["max_pct"])).sum())
        assert (len(x), outside) == tuple(SUMMARY.loc[check, ["cells", "outside"]]), check
        assert (SUMMARY.loc[check, "status"] == "Pass") == (outside == 0)


def test_every_mismatch_is_logged_with_a_cause():
    assert BAD.groupby("check").size().to_dict() == SUMMARY.outside[SUMMARY.outside > 0].to_dict()
    assert BAD.cause.notna().all()
    prices = BAD[BAD.check.str.startswith("M")]
    assert prices.existing_only_gap_pct.abs().max() < 1.7  # late new homes explain the price failures


def test_status_labels():
    status = SUMMARY.status.to_dict()
    assert {k for k, v in status.items() if v == "Fail-explained"} == {"S1", "S2", "S3", "M2", "M3", "M4"}
    assert status["S4"] == "Fail-partly explained" and status["S5"] == "Fail-unexplained"
    passed = SUMMARY[SUMMARY.status == "Pass"]
    assert len(passed) == 7 and list(passed.index[~passed.seen_before]) == ["M1"]  # the only blind pass


def test_report_shows_the_same_results():
    text = (ROOT / "docs" / "phase4_result.md").read_text(encoding="utf-8")
    for check, row in SUMMARY.iterrows():
        line = re.search(rf"^\| \*\*{check}\*\* .*$", text, re.M).group()
        assert line.endswith(f"**{row.status}** |") and f"| {row.cells:,} | {row.outside} |" in line, check
    assert f"{len(BAD)} mismatches" in text


def test_official_reader_against_known_cells():
    """Read by hand from the ONS files: England and Wales, year ending March 2023."""
    for measure, low, high in (("count", 600_000, 800_000), ("median", 285_000, 285_000)):
        x = validate.official_hpssa(measure)
        v = x[(x.area == "K04000001") & (x.type == "A") & (x.period == pd.Period("2023-03", "M"))].official
        assert len(v) == 1 and low <= v.iloc[0] <= high


def test_cpih_exact(c):
    assert validate.cpih(c).ok.all()


def test_lagos_trace_and_flags(c):
    assert validate.lagos(c) == ([], [])


def test_a_wrong_figure_is_caught():
    frame = pd.DataFrame({"area": ["UK"], "type": ["month"], "period": ["2020-01"], "ours": [100.1], "official": [100.0]})
    assert not validate.compare("C1", frame, 1).ok.any()
    with pytest.raises(SystemExit):
        validate.compare("C1", frame, 2)  # a missing cell stops the run
