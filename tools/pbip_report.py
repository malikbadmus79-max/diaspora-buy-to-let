"""The report pages, theme and bookmarks. Called by gen_pbip.py."""
import json
import shutil

from gen_pbip import MAP, NAME, RP, SCHEMA, THEME, platform, wjson
from pbip_model import MEASURE_NAMES, ROOT, SETTINGS, SLIDERS

DEF = SCHEMA + "/report/definition"
NAVY, BLUE, ORANGE, GREY, TEXT, LIGHT, PAGE = "#1F2A44", "#0072B2", "#D55E00", "#5A6270", "#1F2A44", "#E3E7ED", "#F3F5F8"
GREEN, SKY = "#009E73", "#56B4E9"
FONT, SEMI = "Segoe UI", "Segoe UI Semibold"
PANEL = (16, 104, 232, 568)
CX, CY, CW, CH = 260, 104, 1004, 568


# ------------------------------------------------------------------ small builders

def lit(v):
    if isinstance(v, bool):
        s = "true" if v else "false"
    elif isinstance(v, (int, float)):
        s = f"{v}D"
    else:
        s = "'" + str(v).replace("'", "''") + "'"
    return {"expr": {"Literal": {"Value": s}}}


def colour(c):
    return {"solid": {"color": lit(c)}}


def props(selector=None, **kw):
    out = {"properties": {k: v if isinstance(v, dict) else lit(v) for k, v in kw.items()}}
    if selector:
        out["selector"] = selector
    return [out]


def mea(name):
    assert name in MEASURE_NAMES, name
    return {"Measure": {"Expression": {"SourceRef": {"Entity": "_Measures"}}, "Property": name}}


def col(entity, name):
    return {"Column": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": name}}


def field(f):
    return mea(f) if isinstance(f, str) else col(*f)


def ref(f):
    return f"_Measures.{f}" if isinstance(f, str) else f"{f[0]}.{f[1]}"


def proj(f, label=None, active=False):
    out = {"field": field(f), "queryRef": ref(f), "nativeQueryRef": f if isinstance(f, str) else f[1]}
    if label:
        out["displayName"] = label
    if active:
        out["active"] = True
    return out


def query(sort=None, **roles):
    q = {"queryState": {role: {"projections": items} for role, items in roles.items()}}
    if sort:
        q["sortDefinition"] = {"sort": [{"field": field(sort[0]), "direction": sort[1]}], "isDefaultSort": False}
    return q


def box(title=None, subtitle=None, plain=False, alt=None, pad=10, size=11):
    out = {"title": props(show=False)}
    if title:
        text = {"expr": mea(title[1])} if isinstance(title, tuple) else title
        out["title"] = props(show=True, text=text, fontSize=size, fontFamily=SEMI, fontColor=colour(TEXT), alignment="left", titleWrap=True)
    if subtitle:
        text = {"expr": mea(subtitle[1])} if isinstance(subtitle, tuple) else subtitle
        out["subTitle"] = props(show=True, text=text, fontSize=9, fontFamily=FONT, fontColor=colour(GREY), alignment="left", titleWrap=True)
    out["background"] = props(show=not plain) if plain else props(show=True, color=colour("#FFFFFF"), transparency=0)
    out["border"] = props(show=False) if plain else props(show=True, color=colour(LIGHT), width=1, radius=6)
    out["dropShadow"] = props(show=False)
    p = 0 if plain else pad
    out["padding"] = props(top=p, bottom=p, left=p, right=p)
    out["visualHeader"] = props(show=not plain)
    if alt:
        out["general"] = props(altText=alt)
    return out


def compare(entity, column, value):
    return {"Version": 2, "From": [{"Name": "w", "Entity": entity, "Type": 0}], "Where": [{"Condition": {"Comparison": {
        "ComparisonKind": 0, "Left": {"Column": {"Expression": {"SourceRef": {"Source": "w"}}, "Property": column}}, "Right": {"Literal": {"Value": value}}}}}]}


def in_list(entity, column, values):
    return {"Version": 2, "From": [{"Name": "w", "Entity": entity, "Type": 0}], "Where": [{"Condition": {"In": {
        "Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "w"}}, "Property": column}}], "Values": [[{"Literal": {"Value": f"'{v}'"}}] for v in values]}}}]}


def at_most(measure, n):
    """Visual filter: measure is n or less, and not blank."""
    m = {"Measure": {"Expression": {"SourceRef": {"Source": "m"}}, "Property": measure}}
    part = lambda kind, v: {"Comparison": {"ComparisonKind": kind, "Left": m, "Right": {"Literal": {"Value": v}}}}  # noqa: E731
    return {"filters": [{"name": "top_" + measure.lower().replace(" ", "_"), "field": mea(measure), "type": "Advanced", "howCreated": "User", "filter": {
        "Version": 2, "From": [{"Name": "m", "Entity": "_Measures", "Type": 0}], "Where": [{"Condition": {"And": {"Left": part(2, "1D"), "Right": part(4, f"{n}D")}}}]}}]}


class Page:
    def __init__(self, name, tab):
        self.name, self.tab, self.visuals, self.extra = name, tab, [], {}

    def add(self, name, xywh, visual, filters=None):
        x, y, w, h = xywh
        z = (len(self.visuals) + 1) * 1000
        v = {"$schema": f"{DEF}/visualContainer/2.8.0/schema.json", "name": f"{self.name}_{name}", "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z}, "visual": visual}
        if filters:
            v["filterConfig"] = filters
        self.visuals.append(v)


# ------------------------------------------------------------------ visuals

def text(paragraphs, size=9, colour_=TEXT, plain=False, title=None, alt=None):
    runs = []
    for p in paragraphs:
        bits = p if isinstance(p, list) else [(p, False)]
        runs.append({"textRuns": [{"value": t, "textStyle": {"fontFamily": SEMI if bold else FONT, "fontSize": f"{size}pt", "color": colour_}} for t, bold in bits]})
    return {"visualType": "textbox", "objects": {"general": [{"properties": {"paragraphs": runs}}]}, "visualContainerObjects": box(title, plain=plain, alt=alt, pad=8)}


def shape_text(measure, size, colour_, font=SEMI):
    """A shape whose title shows a text measure: it wraps, and needs no query of its own row."""
    out = box(plain=True)
    out["title"] = props(show=True, text={"expr": mea(measure)}, fontSize=size, fontFamily=font, fontColor=colour(colour_), alignment="left", titleWrap=True)
    return {"visualType": "shape", "objects": {"fill": props(show=False), "outline": props(show=False)}, "visualContainerObjects": out}


def rectangle(fill):
    return {"visualType": "shape", "objects": {"shape": props(tileShape="rectangle"), "fill": props({"id": "default"}, show=True, fillColor=colour(fill), transparency=0), "outline": props(show=False)},
            "visualContainerObjects": box(plain=True)}


def card(measure, size=24, label=True, name=None, colour_=TEXT, title=None, subtitle=None, plain=False, alt=None):
    return {"visualType": "card", "query": query(Values=[proj(measure, name)]),
            "objects": {"labels": props(fontSize=size, fontFamily=SEMI, color=colour(colour_), labelDisplayUnits=1), "categoryLabels": props(show=label, fontSize=9, fontFamily=FONT, color=colour(GREY)),
                        "wordWrap": props(show=True)},
            "visualContainerObjects": box(title, subtitle, plain=plain, alt=alt, pad=6, size=10)}


def table(columns, title, subtitle=None, sort=None, size=9, alt=None, right=(), rowpad=2):
    """columns: (field, label, width)."""
    objects = {"total": props(totals=False), "columnHeaders": props(fontSize=size, fontFamily=SEMI, fontColor=colour(GREY), autoSizeColumnWidth=False, wordWrap=True),
               "values": props(fontSize=size, fontFamily=FONT, fontColorPrimary=colour(TEXT), fontColorSecondary=colour(TEXT), backColorSecondary=colour("#F8F9FB"), wordWrap=True),
               "grid": props(rowPadding=rowpad, gridVertical=False, gridHorizontal=True, gridHorizontalColor=colour(LIGHT)),
               "columnWidth": [p for f, _, w in columns for p in props({"metadata": ref(f)}, value=w)]}
    if right:
        objects["columnFormatting"] = [p for f in right for p in props({"metadata": ref(f)}, alignment="Right", styleHeader=True, styleValues=True)]
    return {"visualType": "tableEx", "query": query(sort, Values=[proj(f, label) for f, label, _ in columns]), "objects": objects,
            "visualContainerObjects": box(title, subtitle, alt=alt), "drillFilterOtherVisuals": True}


AXIS = dict(fontSize=9, fontFamily=FONT, labelColor=colour(GREY))


def slider(name, page_sync=True):
    key = SLIDERS[name][0]
    default = SETTINGS[key]["default"]
    v = {"visualType": "slicer", "query": query(Values=[proj((name, name), active=True)]),
         "objects": {"data": props(mode="Single", numericStart=float(default)),
                     "header": props(show=True, text=name, fontColor=colour(GREY), fontFamily=FONT, textSize=9),
                     "items": props(fontColor=colour(TEXT), fontFamily=FONT, textSize=9),
                     "general": [{"properties": {"filter": {"filter": compare(name, name, f"{float(default)}M")}}}]},
         "visualContainerObjects": box(plain=True, alt=f"Slider: {name}. Default {default}")}
    if page_sync:
        v["syncGroup"] = {"groupName": name, "fieldChanges": True, "filterChanges": True}
    return v


def dropdown(f, header, single=False, selected=None, sync=None):
    v = {"visualType": "slicer", "query": query(Values=[proj(f, active=True)]),
         "objects": {"data": props(mode="Dropdown"), "header": props(show=True, text=header, fontColor=colour(GREY), fontFamily=FONT, textSize=9),
                     "items": props(fontColor=colour(TEXT), fontFamily=FONT, textSize=9), "selection": props(singleSelect=single, selectAllCheckboxEnabled=False)},
         "visualContainerObjects": box(plain=True, alt=f"Filter: {header}")}
    if selected:
        v["objects"]["general"] = [{"properties": {"filter": {"filter": in_list(*f, [selected])}}}]
    if sync:
        v["syncGroup"] = {"groupName": sync, "fieldChanges": True, "filterChanges": True}
    return v


def button(label, link):
    sel = {"id": "default"}
    return {"visualType": "actionButton",
            "objects": {"icon": props(sel, shapeType="blank"), "text": props(show=True) + props(sel, text=label, fontColor=colour("#FFFFFF"), fontSize=10, fontFamily=SEMI, horizontalAlignment="center", verticalAlignment="middle"),
                        "fill": props(show=True) + props(sel, fillColor=colour(BLUE), transparency=0), "outline": props(show=False)},
            "visualContainerObjects": {**box(plain=True, alt=label), "visualLink": props(show=True, **link)}}


def navigator():
    def each(**by_state):
        return [p for state, kw in by_state.items() for p in props({"id": state}, **kw)]
    white, pale = colour("#FFFFFF"), colour("#C8D1DC")
    return {"visualType": "pageNavigator", "objects": {
        "text": each(**{s: dict(show=True, fontColor=pale if s == "default" else white, fontSize=10, fontFamily=SEMI if s == "selected" else FONT) for s in ("default", "hover", "press", "selected")}),
        "fill": each(**{s: dict(show=True, fillColor=colour(BLUE if s in ("press", "selected") else NAVY), transparency=0) for s in ("default", "hover", "press", "selected")}),
        "outline": each(**{s: dict(show=False) for s in ("default", "hover", "press", "selected")}), "shape": props(tileShape="rectangleRounded", rectangleRoundedCurve=12),
        "pages": props(showHiddenPages=False, showTooltipPages=False), "layout": props(cellPadding=4)}, "visualContainerObjects": box(plain=True, alt="Page buttons")}


def frame(p: Page, title: str) -> None:
    """The same on every page: header, page buttons, title, panel, footer and provisional badge."""
    p.add("band", (0, 0, 1280, 44), rectangle(NAVY))
    p.add("name", (16, 8, 440, 30), text(["Your Pounds, Measured in Naira"], 13, "#FFFFFF", plain=True))
    p.add("nav", (620, 6, 644, 32), navigator())
    p.add("title", (16, 48, 1248, 52), shape_text(title, 14, TEXT))
    p.add("panel", PANEL, rectangle("#FFFFFF"))
    p.add("footer", (16, 682, 900, 28), shape_text("Data as of", 9, GREY, FONT))
    p.add("badge", (930, 680, 334, 28), text([[("Provisional: ", True), ("all of 2025 and January to June 2026 (*)", False)]], 9, ORANGE, plain=True))


def panel_note(p: Page, y: int, h: int, paragraphs, size=9) -> None:
    p.add("panel_note", (PANEL[0] + 8, y, PANEL[2] - 16, h), text(paragraphs, size, GREY, plain=True))


LA, HOME = ("Local authority", "Local authority"), ("Home type", "Home type")
CODE = ("Local authority", "LAD23CD")


def pages() -> list[Page]:
    out = []
    # 1 ---------------------------------------------------------------- Answer
    p = Page("answer", "Answer")
    frame(p, "Headline")
    p.add("defaults", (20, 108, 224, 400), table([(("Default setting", "Default used"), "Defaults used", 116), ("Default value", "Value", 70)], None, size=9, right=("Default value",),
                                                sort=(("Default setting", "Default used"), "Ascending"), rowpad=5, alt="The default settings behind this page"))
    p.visuals[-1]["visual"]["visualContainerObjects"].update({"border": props(show=False)})
    panel_note(p, 516, 150, ["This page always shows the defaults.", "Change them on the Screener page.", "An area counts only if one home type passes every screen."])
    p.add("zero", (CX, CY, 150, 282), card("Areas passing at the defaults", 80, label=False, title="Areas that pass", subtitle="of 318 local authorities in England & Wales", colour_=ORANGE,
                                         alt="Number of local authorities that pass every screen at the defaults"))
    nm = "Near miss default"
    p.add("near_misses", (CX + 160, CY, 480, 282), table(
        [((nm, "Rank"), "#", 28), (LA, "Local authority", 142), (HOME, "Home type", 70), ((nm, "Net yield"), "Net yield", 62), ((nm, "Gap to pass"), "Gap to 6%", 62), ((nm, "Real growth"), "Real growth", 66)],
        "The closest eight miss by 0.12 to 0.71 points", "They pass every other screen. Real growth is 2015 to June 2026, after CPIH", sort=((nm, "Rank"), "Ascending"), rowpad=2,
        alt="Near misses ranked by gap to the 6% net yield"),
        {"filters": [{"name": "near_miss_top", "field": col(nm, "Rank"), "type": "Advanced", "howCreated": "User", "filter": {"Version": 2, "From": [{"Name": "n", "Entity": nm, "Type": 0}], "Where": [
            {"Condition": {"Comparison": {"ComparisonKind": 4, "Left": {"Column": {"Expression": {"SourceRef": {"Source": "n"}}, "Property": "Rank"}}, "Right": {"Literal": {"Value": "8L"}}}}}]}}]})
    p.add("break_even", (CX, CY + 292, 640, 276), table(
        [(("Break-even default", "Setting"), "Setting", 142), ("Default", "Default", 70), ("First area passes at", "First area passes at", 122), ("Which area", "Which", 184), ("Five areas pass at", "Five pass at", 84)],
        "What has to give: one setting at a time", "No mortgage rate and no budget is enough alone, because the yield is worked out before mortgage interest",
        sort=(("Break-even default", "Setting"), "Ascending"), rowpad=4, right=("Default", "First area passes at", "Five areas pass at"), alt="The value of each setting at which the first and the fifth area pass"))
    p.add("map", (CX + 650, CY, 354, 568), {
        "visualType": "shapeMap", "query": query(Category=[proj(CODE, "Area code", active=True)], Value=[proj("Gap to net yield threshold", "Gap to 6% net yield")],
                                                 Tooltips=[proj("Best net yield", "Best net yield"), proj("Best home type", "Home type and result")]),
        "objects": {"shape": [{"properties": {"map": {"geoJson": {"type": lit("packaged"), "name": lit(MAP), "content": {"expr": {"ResourcePackageItem": {
                        "PackageName": "RegisteredResources", "PackageType": 1, "ItemName": MAP}}}}}, "projectionEnum": lit("mercator")}}],
                    "defaultColors": props(defaultShow=True, defaultColor=colour("#D9DDE3"), borderColor=colour("#FFFFFF"), borderThickness=0.3),
                    "legend": props(show=True, position="Bottom", fontSize=8, labelColor=colour(GREY)),
                    "dataPoint": [{"properties": {"fill": {"solid": {"color": {"expr": {"FillRule": {"Input": mea("Gap to net yield threshold"), "FillRule": {"linearGradient2": {
                        "min": {"color": lit(BLUE)["expr"], "value": lit(0)["expr"]}, "max": {"color": lit("#F1F4F8")["expr"], "value": lit(3)["expr"]},
                        "nullColoringStrategy": {"strategy": lit("noColor")["expr"]}}}}}}}}}, "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}]}}]},
        "visualContainerObjects": box("The only four areas that reach 6% are in the North East", "Real prices fell in all four. Best single home type in each area. Darker = closer to 6% or above. Grey = no figure", alt="Map of the gap to a 6% net yield by local authority"),
        "drillFilterOtherVisuals": True})
    p.extra["visualInteractions"] = [{"source": f"answer_{a}", "target": f"answer_{b}", "type": "NoFilter"} for a in ("map", "near_misses", "break_even", "defaults")
                                     for b in ("zero", "break_even", "defaults", "near_misses") if a != b]
    out.append(p)

    # 2 ---------------------------------------------------------------- Screener
    p = Page("screener", "Screener")
    frame(p, "Screener title")
    p.add("s_home", (24, 108, 216, 50), dropdown(HOME, "Home type (All = any one)"))
    for i, name in enumerate(SLIDERS):
        p.add(f"s_{SLIDERS[name][0]}", (24, 160 + i * 66, 216, 66), slider(name))
    p.add("reset", (32, 630, 200, 32), button("Reset to defaults", {"type": "Bookmark", "bookmark": "reset_screener"}))
    p.add("count", (CX, CY, 244, 84), card("Authorities passing", 26, alt="Local authorities passing at these settings"))
    p.add("gap", (CX + 253, CY, 244, 84), card("Closest gap", 26, alt="Smallest gap to pass"))
    p.add("fails", (CX + 506, CY, 244, 84), card("Authorities failing only on yield or cover", 26, alt="Authorities within budget and growing that fail on yield or cover"))
    p.add("needed", (CX + 759, CY, 245, 84), card("Net yield needed", 26, alt="Net yield that meets both the yield and the cover screen"))
    cols = [("Shortlist rank", "#", 26), (LA, "Local authority", 152), (HOME, "Home type", 78), ("Median price", "Median price", 66), ("Yearly rent", "Yearly rent", 58), ("Net yield", "Net yield", 54),
            ("Gap to pass", "Gap to pass", 58), ("Interest cover result", "Interest cover", 66), ("Real growth", "Real growth", 58), ("Stamp duty", "Stamp duty", 62), ("Cash needed", "Cash needed", 66),
            ("Sample", "Sales", 66), ("Result", "Result", 160)]
    p.add("shortlist", (CX, CY + 94, CW, 474), table(cols, "Shortlist: the 14 closest, ranked by net yield", "Within budget and growing faster than inflation. Rents are conservative. Duty and cash: a non-resident who already owns a home. Right-click a row to drill through",
                                                   sort=("Shortlist rank", "Ascending"), rowpad=3, right=("Interest cover result", "Sample"), alt="Ranked shortlist"), at_most("Shortlist rank", 14))
    out.append(p)

    # 3 ---------------------------------------------------------------- Trade-offs
    p = Page("tradeoffs", "Trade-offs")
    frame(p, "Trade-offs title")
    p.add("s_home", (24, 108, 216, 50), dropdown(HOME, "Home type", single=True, selected="Terraced"))
    for i, name in enumerate(list(SLIDERS)[:4]):
        p.add(f"s_{SLIDERS[name][0]}", (24, 160 + i * 66, 216, 66), slider(name))
    panel_note(p, 430, 190, ["Mortgage rate, LTV and budget are on the Screener. They do not move this chart.", "The labels sort areas by two screens. They are not advice.",
                             "Areas with under 100 sales in 2015 or now are left out."])
    p.add("reset", (32, 630, 200, 32), button("Reset to defaults", {"type": "Bookmark", "bookmark": "reset_tradeoffs"}))
    line = dict(show=True, lineColor=colour(GREY), transparency=0, style="dashed", position="back")
    p.add("scatter", (CX, CY, CW, CH), {
        "visualType": "scatterChart", "query": query(Category=[proj(LA, active=True)], Series=[proj(("Quadrant", "Quadrant"))], X=[proj("Net yield, plotted", "Net yield")], Y=[proj("Real growth, plotted", "Real growth")]),
        "objects": {"categoryLabels": props(show=True, fontSize=8, color=colour(GREY)), "legend": props(show=False), "bubbles": props(bubbleSize=-10.0),
                    "dataPoint": [x for name, c in (("Winners", GREEN), ("Yield traps", ORANGE), ("Growth plays", BLUE), ("Avoid", "#8C8C8C")) for x in props(
                        {"data": [{"scopeId": {"Comparison": {"ComparisonKind": 0, "Left": col("Quadrant", "Quadrant"), "Right": {"Literal": {"Value": f"'{name}'"}}}}}]}, fill=colour(c))],
                    "categoryAxis": props(**AXIS, showAxisTitle=True, titleText="Net yield, after costs", titleFontSize=9, titleColor=colour(GREY), start=0.0, end=0.11, gridlineShow=False),
                    "valueAxis": props(**AXIS, showAxisTitle=True, titleText="Real price growth, 2015 to June 2026", titleFontSize=9, titleColor=colour(GREY), start=-0.5, end=0.7, gridlineShow=False),
                    "xAxisReferenceLine": props({"id": "1"}, displayName="Net yield threshold", value={"expr": mea("Threshold line")}, **line),
                    "y1AxisReferenceLine": props({"id": "2"}, displayName="No real growth", value=0, **line)},
        "visualContainerObjects": box("Each dot is one local authority", "Dashed lines: the net yield threshold, and zero real growth", alt="Scatter of net yield against real price growth in four quadrants"), "drillFilterOtherVisuals": True})
    for name, x, y, c in (("Growth plays", 330, 160, BLUE), ("Winners", 1060, 160, GREEN), ("Avoid", 330, 580, "#6B6B6B"), ("Yield traps", 1060, 580, ORANGE)):
        p.add("q_" + name.lower().replace(" ", "_"), (x, y, 190, 32), card(f"{name} count", 14, label=False, colour_=c, plain=True, alt=f"Number of areas in the {name} quadrant"))
    out.append(p)

    # 4 ---------------------------------------------------------------- Naira
    p = Page("naira", "Naira lens")
    frame(p, "Naira title")
    p.add("s_home", (24, 108, 216, 50), dropdown(("Naira lens", "Naira home type"), "Home type", single=True, selected="All types"))
    p.add("s_region", (24, 164, 216, 50), dropdown(("Local authority", "Region"), "Region"))
    p.add("s_area", (24, 220, 216, 50), dropdown(LA, "Local authority"))
    panel_note(p, 290, 370, [[("Exchange-rate effect, not a real return", True)], "Price only: no rent, tax, fees or mortgage.", "Not adjusted for inflation in Nigeria, where prices rose too.",
                             "CBN official rate, monthly median. Bought June 2015, valued June 2026.", "The three large figures are for the typical (middle) area and do not move with the filters. The table does."])
    p.add("total", (CX, CY, 240, 104), card("Typical naira multiple", 34, label=False, colour_=ORANGE, title="Total in naira", alt="Typical total multiple in naira"))
    p.add("price_part", (CX + 250, CY, 240, 104), card("Typical price multiple in pounds", 34, label=False, title="= price in pounds", alt="Part from the price in pounds"))
    p.add("fx_part", (CX + 500, CY, 240, 104), card("Exchange-rate multiple", 34, label=False, title="× exchange rate alone", alt="Part from the exchange rate"))
    p.add("budget", (CX + 750, CY, 254, 104), card("Budget in naira", 34, label=False, title="£180,000 in naira, June 2026", alt="Default budget in naira"))
    p.add("fx_line", (CX, CY + 114, 490, 290), {
        "visualType": "lineChart", "query": query((("Exchange rate", "Month"), "Ascending"), Category=[proj(("Exchange rate", "Month"), active=True)], Y=[proj("Naira per pound", "Naira per £")]),
        "objects": {"lineStyles": props(strokeWidth=2), "dataPoint": props(fill=colour(BLUE)), "legend": props(show=False), "categoryAxis": props(**AXIS, showAxisTitle=False),
                    "valueAxis": props(**AXIS, showAxisTitle=False, gridlineColor=colour(LIGHT), start=0.0)},
        "visualContainerObjects": box("One pound went from about ₦306 to ₦1,822", "Naira per £, CBN official rate, June 2015 to June 2026", alt="Line of naira per pound")})
    p.add("lagos", (CX, CY + 414, 490, 154), card("Lagos asking price", 30, label=False, title=("m", "Lagos card title"), alt="Lagos asking price, middle of 12 areas, not comparable"))
    p.add("areas", (CX + 500, CY + 114, 504, 454), table(
        [("Naira rank", "#", 26), (LA, "Local authority", 124), ("Price in 2015", "Price 2015", 60), ("Price in Jun 2026", "Price Jun 2026", 60), ("Price multiple", "£ price", 48), ("Exchange multiple", "Rate", 46),
         ("Naira multiple", "Total", 50), ("Value now (₦m)", "Value now", 56)],
        "Most of the gain is the exchange rate in every area", "Top 12 in the selection. £ price × rate = total. CBN rate; not a real return", sort=("Naira rank", "Ascending"), rowpad=3, alt="Naira multiples by area"), at_most("Naira rank", 12))
    out.append(p)

    # 5 ---------------------------------------------------------------- Deep dive (drillthrough)
    p = Page("deepdive", "Area deep dive")
    frame(p, "Deep dive title")
    p.add("back", (32, 114, 200, 32), button("← Back", {"type": "Back"}))
    p.add("s_home", (24, 156, 216, 50), dropdown(HOME, "Home type (blank = all types)"))
    p.add("settings", (24, 216, 216, 80), shape_text("Settings used, costs", 9, GREY, FONT))
    p.add("settings_loan", (24, 300, 216, 60), shape_text("Settings used, loan", 9, GREY, FONT))
    panel_note(p, 380, 280, ["* Provisional: sales are still being registered.", "Prices are hidden under 100 sales, and flagged at 100 to 199.", "Rent is the ONS average for all current tenancies, not new lets."])
    for i, (name, alt) in enumerate((("Area price, latest", "Median price"), ("Area rent, latest", "Yearly rent"), ("Area net yield", "Net yield"), ("Area cash needed", "Cash needed"))):
        p.add(f"k{i}", (CX + i * 253, CY, 245, 80), card(name, 20, name=alt, alt=alt))
    p.add("index", (CX, CY + 90, 600, 236), {
        "visualType": "lineChart", "query": query((("Period", "Short label"), "Ascending"), Category=[proj(("Period", "Short label"), "Period", active=True)],
                                                  Y=[proj("Price index", "Price"), proj("Rent index", "Rent"), proj("CPIH index", "CPIH")]),
        "objects": {"lineStyles": props(strokeWidth=2, showMarker=True, markerSize=4), "legend": props(show=True, position="TopRight", showTitle=False, fontSize=9, labelColor=colour(GREY)),
                    "dataPoint": [x for n, c in (("Price index", BLUE), ("Rent index", ORANGE), ("CPIH index", "#8C8C8C")) for x in props({"metadata": f"_Measures.{n}"}, fill=colour(c))],
                    "labels": props(show=True, fontSize=8, color=colour(GREY)) + [x for n, c, where, on in (("Price index", BLUE, "Above", True), ("Rent index", ORANGE, "Above", False), ("CPIH index", GREY, "Under", True))
                                                                                        for x in props({"metadata": f"_Measures.{n}"}, showSeries=on, color=colour(c), labelPosition=where)], "categoryAxis": props(**AXIS, showAxisTitle=False), "valueAxis": props(show=False, gridlineShow=False)},
        "visualContainerObjects": box("Price, rent and inflation, 2015 = 100", "Price above CPIH means real growth. Yearly rents are in the table. * Provisional", alt="Price, rent and CPIH indexes by year")})
    p.add("sales", (CX, CY + 336, 600, 232), {
        "visualType": "clusteredColumnChart", "query": query((("Period", "Short label"), "Ascending"), Category=[proj(("Period", "Short label"), "Period", active=True)], Y=[proj("Area sales", "Sales")]),
        "objects": {"labels": props(show=True, fontSize=9, color=colour(TEXT), labelDisplayUnits=1), "dataPoint": props(fill=colour(SKY)), "categoryAxis": props(**AXIS, showAxisTitle=False),
                    "valueAxis": props(show=False, gridlineShow=False), "legend": props(show=False)},
        "visualContainerObjects": box("Registered sales", "The last column is 12 months, not a year, and overlaps 2025. * Provisional: still filling up", alt="Sales by year")})
    p.add("history", (CX + 610, CY + 90, 394, 478), table(
        [(("Period", "Period"), "Period", 86), ("Area price", "Median price", 66), ("Area rent", "Yearly rent", 58), ("Area sales", "Sales", 48), ("Area status", "Status", 110)],
        "Every period, with its flags", sort=(("Period", "Period"), "Ascending"), rowpad=6, alt="Price, rent, sales and status by period"))
    p.extra |= {"type": "Drillthrough", "visibility": "HiddenInViewMode",
                "filterConfig": {"filters": [{"name": f"drill_{i}", "field": col(*f), "type": "Categorical", "howCreated": "Drillthrough"} for i, f in enumerate((LA, CODE, HOME))]},
                "pageBinding": {"name": "deepdive_binding", "type": "Drillthrough", "referenceScope": "Default", "acceptsFilterContext": "Default",
                                "parameters": [{"name": f"param_{i}", "boundFilter": f"drill_{i}", "fieldExpr": col(*f)} for i, f in enumerate((LA, CODE, HOME))]}}
    out.append(p)

    # 6 ---------------------------------------------------------------- Trust
    p = Page("trust", "Trust & method")
    frame(p, "Trust title")
    note = (ROOT / "docs" / "phase5a_result.md").read_text(encoding="utf-8").split("### How the defaults were set\n\n")[1].split("\n")[0]
    panel_note(p, 110, 556, [[("How the defaults were set", True)], note, [("How to read a status", True)], "Pass: every cell is within a limit set before the check was run. Only M1 passed as a blind test. The figures behind the other six passes had been seen before.", "Fail-explained: the cause is known.",
                             "Fail-partly explained: part of the cause is known.", "Fail-unexplained: to be checked again on the next data release."])
    vc = "Validation check"
    p.add("checks", (CX, CY, 580, 366), table(
        [((vc, "Check"), "ID", 32), ((vc, "What is compared"), "What is compared", 244), ((vc, "Tolerance"), "Limit", 80), ((vc, "Cells"), "Cells", 40), ((vc, "Outside"), "Outside", 54), ((vc, "Status"), "Status", 98)],
        "All 15 checks", None, sort=((vc, "Check"), "Ascending"), size=8, rowpad=1, alt="Validation checks and their status"))
    da = "Data as of"
    p.add("vintage", (CX + 590, CY, 414, 268), table(
        [((da, "Dataset"), "Dataset", 218), ((da, "Released"), "Released", 80), ((da, "Shown to"), "Shown to", 80)],
        "Data as of", None, sort=((da, "Dataset"), "Ascending"), size=8, rowpad=1, alt="Release date and last date shown for each source"))
    p.add("limits", (CX, CY + 376, 580, 192), text([
        [("Limits", True)], "• Rents are ONS model estimates for all current tenancies, usually below rent on a new let. They are averages; prices are medians, and the homes differ.",
        "• 20% for voids and management and £1,500 for flats are assumptions. The service charge is one national figure (English Housing Survey, 2023-24).",
        "• Net yield is before ground rent, repairs, insurance, mortgage interest and tax. Interest cover uses the chosen rate, not a stressed one.",
        "• Growth is not adjusted for a change in the mix of homes sold. Averages hide streets. City of London and Isles of Scilly have no ONS rent.",
        "• In most affordable flat markets, prices fell in real terms. Lagos figures are asking prices and are not comparable."], 8, alt="Limits"))
    p.add("credits", (CX + 590, CY + 278, 414, 290), text([
        [("Credits and licences", True)],
        "Contains HM Land Registry data © Crown copyright and database right 2021. This data is licensed under the Open Government Licence v3.0. Price Paid address data is used only on a local machine, with the permission of Royal Mail and Ordnance Survey for non-commercial use. None is shown.",
        "UK House Price Index: Contains HM Land Registry data © Crown copyright and database right 2020. This data is licensed under the Open Government Licence v3.0.",
        "Rents, CPIH and boundaries: Source: Office for National Statistics licensed under the Open Government Licence v.3.0. Contains OS data © Crown copyright and database right 2026. Contains Royal Mail data © Royal Mail copyright and database right 2026.",
        "English Housing Survey and tax rates: Contains public sector information licensed under the Open Government Licence v3.0.",
        "Nigeria Property Centre monthly index, September to November 2026, CC BY 4.0 (creativecommons.org/licenses/by/4.0); averaged by this project. nigeriapropertycentre.com/market-trends/average-prices",
        "Exchange rates: Central Bank of Nigeria; monthly medians calculated by this project.", "Non-commercial portfolio project by Malik Badmus."], 7.5, alt="Credits and licences"))
    out.append(p)
    return out


# ------------------------------------------------------------------ files

def bookmark(page: Page, name: str, label: str) -> dict:
    state = {}
    for v in page.visuals:
        vis = v["visual"]
        if vis["visualType"] != "slicer":
            continue
        general = vis["objects"].get("general")
        entry = {"visualType": "slicer", "objects": {"merge": {"general": general}} if general else {"remove": [{"object": "general", "property": "filter"}]}}
        if general and "numericStart" in vis["objects"]["data"][0]["properties"]:
            entry["objects"]["merge"]["data"] = vis["objects"]["data"]
        state[v["name"]] = {"singleVisual": entry}
    return {"$schema": f"{DEF}/bookmark/2.1.0/schema.json", "displayName": label, "name": name,
            "options": {"applyOnlyToTargetVisuals": True, "targetVisualNames": list(state), "suppressActiveSection": True, "suppressDisplay": True},
            "explorationState": {"version": "1.3", "activeSection": page.name, "sections": {page.name: {"visualContainers": state}}}}


def write_report() -> None:
    keep = RP / "StaticResources" / "RegisteredResources" / MAP
    if not keep.exists():
        raise SystemExit(f"Map file missing: {keep}")
    if (RP / "definition").exists():
        shutil.rmtree(RP / "definition")
    d = RP / "definition"
    platform(RP, "Report")
    wjson(RP / "definition.pbir", {"version": "4.0", "datasetReference": {"byPath": {"path": f"../{NAME}.SemanticModel"}}})
    wjson(RP.parent / f"{NAME}.pbip", {"version": "1.0", "artifacts": [{"report": {"path": f"{NAME}.Report"}}], "settings": {"enableAutoRecovery": True}})
    wjson(d / "version.json", {"$schema": f"{DEF}/versionMetadata/1.0.0/schema.json", "version": "2.0.0"})
    wjson(d / "report.json", {
        "$schema": f"{DEF}/report/3.2.0/schema.json",
        "themeCollection": {"customTheme": {"name": THEME, "reportVersionAtImport": {"visual": "2.8.0", "report": "3.2.0", "page": "2.1.0"}, "type": "RegisteredResources"}},
        "objects": {"outspacePane": props(expanded=False)},
        "resourcePackages": [{"name": "RegisteredResources", "type": "RegisteredResources", "items": [{"name": THEME, "path": THEME, "type": "CustomTheme"}, {"name": MAP, "path": MAP, "type": "ShapeMap"}]}],
        "settings": {"useStylableVisualContainerHeader": True, "exportDataMode": "AllowSummarized", "defaultDrillFilterOtherVisuals": True, "useEnhancedTooltips": True}})
    wjson(RP / "StaticResources" / "RegisteredResources" / THEME, {
        "name": "UK naira", "dataColors": [BLUE, ORANGE, GREEN, SKY, "#E69F00", "#8C8C8C"], "foreground": TEXT, "foregroundNeutralSecondary": GREY, "background": "#FFFFFF", "backgroundLight": PAGE,
        "backgroundNeutral": LIGHT, "tableAccent": BLUE, "good": GREEN, "neutral": "#8C8C8C", "bad": ORANGE, "maximum": BLUE, "center": "#FFFFFF", "minimum": ORANGE,
        "textClasses": {"callout": {"fontFace": SEMI, "fontSize": 26, "color": TEXT}, "title": {"fontFace": SEMI, "fontSize": 11, "color": TEXT}, "header": {"fontFace": SEMI, "fontSize": 11, "color": TEXT},
                        "label": {"fontFace": FONT, "fontSize": 9, "color": GREY}}})
    built = pages()
    wjson(d / "pages" / "pages.json", {"$schema": f"{DEF}/pagesMetadata/1.0.0/schema.json", "pageOrder": [p.name for p in built], "activePageName": built[0].name})
    for p in built:
        back = props(color=colour(PAGE), transparency=0)
        wjson(d / "pages" / p.name / "page.json", {"$schema": f"{DEF}/page/2.1.0/schema.json", "name": p.name, "displayName": p.tab, "displayOption": "FitToPage", "height": 720, "width": 1280,
                                                  "objects": {"background": back, "outspace": back}, **p.extra})
        for v in p.visuals:
            wjson(d / "pages" / p.name / "visuals" / v["name"] / "visual.json", v)
    marks = [bookmark(built[1], "reset_screener", "Reset to defaults"), bookmark(built[2], "reset_tradeoffs", "Reset to defaults (Trade-offs)")]
    wjson(d / "bookmarks" / "bookmarks.json", {"$schema": f"{DEF}/bookmarksMetadata/1.0.0/schema.json", "items": [{"name": b["name"]} for b in marks]})
    for b in marks:
        wjson(d / "bookmarks" / f"{b['name']}.bookmark.json", b)
