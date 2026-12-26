"""The Power BI project files follow the brief. The numbers are checked by tools/check_expected.py, which runs the measures themselves."""
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
MODEL = ROOT / "powerbi/uk_naira.SemanticModel/definition"
REPORT = ROOT / "powerbi/uk_naira.Report"
PAGES = REPORT / "definition/pages"
FRAME = {"shape", "textbox", "pageNavigator", "actionButton", "slicer", "image"}  # header, monogram, title, panel, buttons, sliders, footer and badge
SHOWN = ["answer", "screener", "tradeoffs", "naira", "deepdive", "trust"]  # the seventh page is only the pop-up


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


TMDL = {p.stem: read(p) for p in (MODEL / "tables").glob("*.tmdl")}
MODEL_TEXT = "\n".join(TMDL.values())
VISUALS = {p.name: [json.loads(read(v)) for v in sorted(p.glob("visuals/*/visual.json"))] for p in PAGES.iterdir() if p.is_dir()}
REPORT_TEXT = json.dumps(VISUALS, ensure_ascii=False)


def test_model_reads_only_the_pbi_views():
    sources = re.findall(r'\[Schema = "(\w+)", Item = "(\w+)"\]', MODEL_TEXT)
    views = set(re.findall(r"VIEW pbi\.(\w+)", read(ROOT / "sql/03_views.sql")))
    assert len(sources) == 16 and {s for s, _ in sources} == {"pbi"} and {v for _, v in sources} <= views
    assert MODEL_TEXT.count("Sql.Database(Server, Database") == 16 and "Query=" not in MODEL_TEXT
    expressions = read(MODEL / "expressions.tmdl")
    assert '"localhost\\SQLEXPRESS"' in expressions and '"uk_lagos"' in expressions
    assert not re.search(r"password|user id|(uid|pwd)\s*=", (MODEL_TEXT + expressions).lower())


def test_no_auto_date_table_and_no_two_way_filter():
    everything = MODEL_TEXT + "".join(read(p) for p in MODEL.glob("*.tmdl"))
    assert "__PBI_TimeIntelligenceEnabled = 0" in everything
    assert "LocalDateTable" not in everything and "DateTableTemplate" not in everything and "crossFilteringBehavior" not in everything and "CROSSFILTER" not in everything
    links = read(MODEL / "relationships.tmdl")
    assert links.count("relationship ") == 7 and "isActive" not in links


def test_sliders_match_the_settings_file():
    settings = {p["name"]: p for p in json.loads(read(ROOT / "docs/dashboard_settings.json"))["parameters"]}
    from pbip_model import SLIDERS, literal
    links = read(MODEL / "relationships.tmdl")
    for name, (key, _, measure) in SLIDERS.items():
        s = settings[key]
        assert "GENERATESERIES ( " + ", ".join(f"CURRENCY ( {literal(s[k])} )" for k in ("min", "max", "step")) + " )" in TMDL[name.replace("/", "-")]
        assert f"SELECTEDVALUE ( '{name}'[{name}], {literal(s['default'])} )" in TMDL["_Measures"] and name not in links
        assert (s["max"] - s["min"]) / s["step"] <= 1000  # Power BI samples a slider with more values than this
        assert abs(round((s["default"] - s["min"]) / s["step"]) - (s["default"] - s["min"]) / s["step"]) < 1e-9  # the default is one of the steps


def test_pages_and_navigation():
    listed = json.loads(read(PAGES / "pages.json"))
    assert listed["pageOrder"] == [*SHOWN, "tip"] and listed["activePageName"] == "answer"
    for name in SHOWN:
        page, visuals = json.loads(read(PAGES / name / "page.json")), VISUALS[name]
        kinds = [v["visual"]["visualType"] for v in visuals]
        assert (page["width"], page["height"]) == (1280, 720) and page.get("visibility") == ("HiddenInViewMode" if name == "deepdive" else None)
        assert kinds.count("pageNavigator") == 1
        text = json.dumps(visuals, ensure_ascii=False)
        assert '"Data as of"' in text and "(p) = provisional: " in text and "all of 2025 and January to June 2026" in text


@pytest.mark.parametrize("name", SHOWN)
def test_each_page_fits_and_keeps_to_eight_visuals(name):
    visuals = VISUALS[name]
    assert sum(v["visual"]["visualType"] not in FRAME for v in visuals) <= 8
    panel = [tuple(v["position"][k] for k in ("x", "y", "width", "height")) for v in visuals if v["name"].endswith("_panel")]
    assert panel == ([] if name == "answer" else [(16, 104, 224, 572)])  # the Answer page has its big number and the defaults there
    for v in visuals:
        p = v["position"]
        assert p["x"] >= 0 and p["y"] >= 0 and p["x"] + p["width"] <= 1280 and p["y"] + p["height"] <= 720
        if v["visual"]["visualType"] == "slicer":
            assert p["x"] >= 16 and p["x"] + p["width"] <= 240


def test_the_answer_page_has_no_sliders_and_uses_the_sql_defaults():
    assert not [v for v in VISUALS["answer"] if v["visual"]["visualType"] in ("slicer", "actionButton")]
    text = json.dumps(VISUALS["answer"])
    assert "Areas passing at the defaults" in text and "Near miss default" in text and "Break-even default" in text and '"Authorities passing"' not in text


def test_the_pop_up_page():
    page = json.loads(read(PAGES / "tip/page.json"))
    assert (page["width"], page["height"], page["visibility"]) == (320, 230, "HiddenInViewMode")
    for measure in ("Tip area", "Tip home type", "Tip price", "Tip gross yield", "Tip net yield", "Tip real growth", "Tip result"):
        assert f'"{measure}"' in json.dumps(VISUALS["tip"])
    linked = {v["name"] for name in SHOWN for v in VISUALS[name] if "'tip'" in json.dumps(v["visual"].get("visualContainerObjects", {}).get("visualTooltip", []))}
    assert {"answer_near_misses", "tradeoffs_scatter", "tradeoffs_nearest"} <= linked


def test_the_map_has_a_normal_tooltip_with_six_fields():
    v = next(v["visual"] for v in VISUALS["answer"] if v["name"] == "answer_map")
    shown = {p["displayName"] for role in ("Value", "Tooltips") for p in v["query"]["queryState"][role]["projections"]}
    assert shown == {"Local authority", "Best home type", "Best net yield", "Gross yield", "Gap to 6%", "Real growth"}
    tip = v["visualContainerObjects"]["visualTooltip"][0]["properties"]
    assert tip["show"]["expr"]["Literal"]["Value"] == "true" and tip["type"]["expr"]["Literal"]["Value"] == "'Default'"


def test_nothing_is_smaller_than_9_points():
    sizes = [float(n) for n in re.findall(r'"(?:fontSize|textSize|titleFontSize)": (?:\{"expr": \{"Literal": \{"Value": )?"\'?(\d+(?:\.\d+)?)(?:pt|D|L)?\'?"', REPORT_TEXT)]
    assert len(sizes) > 200 and min(sizes) >= 9
    theme = json.loads(read(REPORT / "StaticResources/RegisteredResources/theme_uk_naira.json"))
    assert min(c["fontSize"] for c in theme["textClasses"].values()) >= 9


def contrast(a, b):
    def light(c):
        v = [int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        return sum(w * (x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4) for w, x in zip((0.2126, 0.7152, 0.0722), v))
    hi, lo = sorted((light(a), light(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def test_text_colours_are_readable():
    from pbip_model import STATUS
    import pbip_report as r
    for c in (r.TEXT, r.SECOND, r.MUTED):
        assert contrast(c, r.WHITE) >= 4.5 and contrast(c, "#F3F5F8") >= 4.5
    for c in (r.ACCENT, r.ORANGE, *(s[0] for s in STATUS.values())):
        assert contrast(c, r.WHITE) >= 4.5
    assert contrast(r.TEXT, r.TINT) >= 4.5  # numbers on the data bars


def test_no_marketplace_visuals_or_web_images():
    kinds = {v["visual"]["visualType"] for vs in VISUALS.values() for v in vs}
    assert kinds <= FRAME | {"card", "cardVisual", "tableEx", "shapeMap", "scatterChart", "lineChart", "clusteredBarChart", "clusteredColumnChart", "columnChart"}
    assert "http" not in re.sub(r'"\$schema": "[^"]+"', "", REPORT_TEXT) and "publicCustomVisuals" not in read(REPORT / "definition/report.json")
    svg = read(REPORT / "StaticResources/RegisteredResources/monogram.svg")
    assert "<image" not in svg and "href" not in svg


def test_a_click_does_not_filter_the_title_or_the_cards():
    for name, targets in (("screener", ("title", "count", "gap", "fails", "needed")), ("tradeoffs", ("title", "q_winners", "q_yield_traps")), ("trust", ("title",))):
        off = {i["target"] for i in json.loads(read(PAGES / name / "page.json"))["visualInteractions"] if i["type"] == "NoFilter"}
        assert {f"{name}_{t}" for t in targets} <= off


def test_every_field_in_the_report_exists():
    measures = set(re.findall(r"^\tmeasure '?(.+?)'? =", TMDL["_Measures"], re.M))
    for entity, name in re.findall(r'"Measure": \{"Expression": \{"SourceRef": \{"Entity": "([^"]+)"\}\}, "Property": "([^"]+)"', REPORT_TEXT):
        assert entity == "_Measures" and name in measures, name
    for entity, name in re.findall(r'"Column": \{"Expression": \{"SourceRef": \{"Entity": "([^"]+)"\}\}, "Property": "([^"]+)"', REPORT_TEXT):
        assert re.search(rf"^\tcolumn '?{re.escape(name)}'?( =)?\s*$", TMDL[entity.replace("/", "-")], re.M), (entity, name)


def test_build_stops_on_marks_the_brief_rules_out(monkeypatch):
    import gen_pbip
    gen_pbip.lint()
    clean = gen_pbip.visible_text()
    assert len(clean) > 300 and any("the extremes for terraced homes" in s for s in clean) and any("Click to apply" in s or "Reset" in s for s in clean)
    for mark in "*;\u2014":
        monkeypatch.setattr(gen_pbip, "visible_text", lambda mark=mark: [*clean, f"2025{mark}"])
        with pytest.raises(SystemExit, match="Not built"):
            gen_pbip.lint()


def test_deep_dive_shows_the_home_type_as_text():
    assert not [v for v in VISUALS["deepdive"] if v["visual"]["visualType"] == "slicer"]
    assert '"Area panel"' in json.dumps(VISUALS["deepdive"]) and '"Home type: "' in TMDL["_Measures"] and "Open from the Screener: right-click an area, then Drill through" in MODEL_TEXT.replace('""', '"')


def test_the_deep_dive_stays_light():
    """Every visual waits for the others, so this page keeps to 12, header and footer included."""
    assert len(VISUALS["deepdive"]) <= 12


def test_the_screener_shows_gross_beside_net_yield_without_bars():
    v = next(v["visual"] for v in VISUALS["screener"] if v["name"] == "screener_shortlist")
    shown = [p["nativeQueryRef"] for p in v["query"]["queryState"]["Values"]["projections"]]
    assert shown.index("Net yield") == shown.index("Gross yield") + 1 and "dataBars" not in json.dumps(v)


def test_no_bars_behind_the_naira_table():
    assert "dataBars" not in json.dumps(VISUALS["naira"])


def test_reset_bookmarks_cover_every_slicer():
    for page, name in (("screener", "reset_screener"), ("tradeoffs", "reset_tradeoffs")):
        mark = json.loads(read(REPORT / f"definition/bookmarks/{name}.bookmark.json"))
        assert set(mark["options"]["targetVisualNames"]) == {v["name"] for v in VISUALS[page] if v["visual"]["visualType"] == "slicer"}
        assert name in json.dumps(VISUALS[page])


def test_map_file_covers_the_318_areas():
    path = REPORT / "StaticResources/RegisteredResources/lad_may_2023_ew_buc.json"
    shapes = json.loads(read(path))["objects"]["lad"]["geometries"]
    codes = {s["properties"]["LAD23CD"] for s in shapes}
    assert path.stat().st_size < 1_000_000 and len(shapes) == len(codes) == 318 and {c[0] for c in codes} == {"E", "W"}


def test_the_sample_settings_are_on_the_trust_page_only():
    for name in ('"Hide below (sales)"', '"Flag below (sales)"'):
        assert name in json.dumps(VISUALS["trust"]) and name not in json.dumps(VISUALS["answer"])
    table = next(v for v in VISUALS["answer"] if v["name"] == "answer_defaults")
    assert '"8L"' in json.dumps(table["filterConfig"])  # the first eight settings. The other two are the sample settings


def test_labels_credits_and_the_defaults_note():
    text = REPORT_TEXT
    for words in ("Contains OS data © Crown copyright and database right", "HM Land Registry data © Crown copyright", "Open Government Licence v3.0", "Office for National Statistics", "CC BY 4.0",
                  "Nigeria Property Centre", "Central Bank of Nigeria", "Exchange-rate effect, not a real return", "They are not advice"):
        assert words in text, words
    note = read(ROOT / "docs/phase5a_result.md").split("### How the defaults were set\n\n")[1].split("\n")[0]
    assert note in text and "pre-registered" not in (text + MODEL_TEXT).lower()


def test_no_local_power_bi_files_are_tracked():
    import subprocess
    out = subprocess.run(["git", "ls-files", "powerbi"], cwd=ROOT, capture_output=True, text=True).stdout
    assert ".abf" not in out and "localSettings" not in out
    assert not re.search(r"[\w.]+@[\w-]+\.\w+", MODEL_TEXT + text_of_report())


def text_of_report() -> str:
    return "".join(read(p) for p in (REPORT / "definition").rglob("*.json"))
