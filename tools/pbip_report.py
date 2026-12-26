"""The report pages, theme and bookmarks. Called by gen_pbip.py."""
import json
import shutil

from gen_pbip import MAP, NAME, RP, SCHEMA, THEME, platform, wjson, write
from pbip_model import BANDS, MEASURE_NAMES, QUADRANTS, ROOT, SETTINGS, SLIDERS, STATUS

DEF = SCHEMA + "/report/definition"
PAGE, WHITE, LINE, GRID, HEADER = "#F3F5F8", "#FFFFFF", "#E3E7ED", "#E8ECF1", "#0F1E33"
TEXT, SECOND, MUTED = "#1A2433", "#3F4A5A", "#5F6B7A"
ACCENT, TINT, ORANGE = "#1D4F91", "#A9C1E0", BANDS["falling"]  # orange is only for yield traps. The tint is the accent behind dark numbers
CORNERS = {"Winners": ACCENT, "Yield traps": ORANGE, "Growth plays": "#6E9FD3", "Avoid": "#8A94A3"}
FONT, SEMI = "Segoe UI", "Segoe UI Semibold"
PANEL = (16, 104, 224, 572)
LOGO = "monogram.svg"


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


CARD_SHADOW = dict(show=True, preset="Custom", position="Outer", transparency=90, shadowSpread=0, shadowBlur=6, shadowDistance=2, angle=90)
ICONS_OFF = {k: False for k in ("showVisualInformationButton", "showVisualWarningButton", "showVisualErrorButton", "showDrillRoleSelector", "showDrillUpButton", "showDrillToggleButton", "showDrillDownLevelButton",
                                "showDrillDownExpandButton", "showPinButton", "showSeeDataLayoutToggleButton", "showOptionsMenu", "showFilterRestatementButton", "showTooltipButton", "showSmartNarrativeButton",
                                "showFollowVisualButton", "showCopyVisualImageButton", "showCommentButton", "showPersonalizeVisualButton")}


def by_measure(name):
    return {"solid": {"color": {"expr": mea(name)}}}


def words(text):
    return {"expr": mea(text[1])} if isinstance(text, tuple) else text


def box(title=None, subtitle=None, plain=False, alt=None, pad=12, size=12, title_colour=TEXT, title_font=SEMI, hides=False, tooltip=False):
    """The card around a visual. plain: no card. hides: see-through on the deep dive page until an area is chosen."""
    out = {"title": props(show=False)}
    if title:
        out["title"] = props(show=True, text=words(title), fontSize=size, fontFamily=title_font, fontColor=colour(title_colour), alignment="left", titleWrap=True)
    if subtitle:
        out["subTitle"] = props(show=True, text=words(subtitle), fontSize=10, fontFamily=FONT, fontColor=colour(MUTED), alignment="left", titleWrap=True)
    if plain:
        out |= {"background": props(show=False), "border": props(show=False), "dropShadow": props(show=False)}
    else:
        pick = (lambda name, _: by_measure(name)) if hides else (lambda _, c: colour(c))
        out |= {"background": props(show=True, color=pick("Deep dive box", WHITE), transparency=0), "border": props(show=True, color=pick("Deep dive line", LINE), width=1, radius=8),
                "dropShadow": props(color=pick("Deep dive shadow", HEADER), **CARD_SHADOW)}
    p = 0 if plain else pad
    out["padding"] = props(top=p, bottom=p, left=p, right=p)
    out["visualHeader"] = props(show=not plain, **({} if plain else {"showFocusModeButton": True, **ICONS_OFF}))
    if tooltip:
        out["visualTooltip"] = props(show=True, type="Canvas", section="tip")
    if alt:
        out["general"] = props(altText=words(alt))
    return out


def compare(entity, column, value):
    return {"Version": 2, "From": [{"Name": "w", "Entity": entity, "Type": 0}], "Where": [{"Condition": {"Comparison": {
        "ComparisonKind": 0, "Left": {"Column": {"Expression": {"SourceRef": {"Source": "w"}}, "Property": column}}, "Right": {"Literal": {"Value": value}}}}}]}


def in_list(entity, column, values):
    return {"Version": 2, "From": [{"Name": "w", "Entity": entity, "Type": 0}], "Where": [{"Condition": {"In": {
        "Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "w"}}, "Property": column}}], "Values": [[{"Literal": {"Value": f"'{v}'"}}] for v in values]}}}]}


def at_most(f, n):
    """Visual filter: the measure (or whole-number column) is n or less, and not blank."""
    entity, name, kind = ("_Measures", f, "Measure") if isinstance(f, str) else (*f, "Column")
    left = {kind: {"Expression": {"SourceRef": {"Source": "m"}}, "Property": name}}
    end = "D" if isinstance(f, str) else "L"
    part = lambda how, v: {"Comparison": {"ComparisonKind": how, "Left": left, "Right": {"Literal": {"Value": f"{v}{end}"}}}}  # noqa: E731
    return {"filters": [{"name": "top_" + name.lower().replace(" ", "_"), "field": field(f), "type": "Advanced", "howCreated": "User", "filter": {
        "Version": 2, "From": [{"Name": "m", "Entity": entity, "Type": 0}], "Where": [{"Condition": {"And": {"Left": part(2, 1), "Right": part(4, n)}}}]}}]}


def top_n(f, order, n, highest=True):
    """Visual filter: the n values of column f with the highest (or lowest) value of a measure. Power BI picks them first, and only then works out the other fields."""
    entity, name = f
    column = lambda source: {"Column": {"Expression": {"SourceRef": {"Source": source}}, "Property": name}}  # noqa: E731
    inner = {"Version": 2, "From": [{"Name": "t", "Entity": entity, "Type": 0}, {"Name": "m", "Entity": "_Measures", "Type": 0}], "Select": [column("t") | {"Name": "field"}],
             "OrderBy": [{"Direction": 2 if highest else 1, "Expression": {"Measure": {"Expression": {"SourceRef": {"Source": "m"}}, "Property": order}}}], "Top": n}
    return {"filters": [{"name": "top_" + order.lower().replace(" ", "_"), "field": field(f), "type": "TopN", "howCreated": "User", "filter": {
        "Version": 2, "From": [{"Name": "subquery", "Expression": {"Subquery": {"Query": inner}}, "Type": 2}, {"Name": "t", "Entity": entity, "Type": 0}],
        "Where": [{"Condition": {"In": {"Expressions": [column("t")], "Table": {"SourceRef": {"Source": "subquery"}}}}}]}}]}


class Page:
    def __init__(self, name, tab, size=(1280, 720)):
        self.name, self.tab, self.size, self.visuals, self.extra = name, tab, size, [], {}

    def add(self, name, xywh, visual, filters=None, edge=None):
        """edge: a border colour of its own."""
        if edge:
            visual["visualContainerObjects"]["border"][0]["properties"]["color"] = colour(edge)
        x, y, w, h = xywh
        z = (len(self.visuals) + 1) * 1000
        v = {"$schema": f"{DEF}/visualContainer/2.8.0/schema.json", "name": f"{self.name}_{name}", "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z}, "visual": visual}
        if filters:
            v["filterConfig"] = filters
        self.visuals.append(v)


# ------------------------------------------------------------------ visuals

def text(paragraphs, size=9, colour_=TEXT, plain=True, alt=None, align=None, bold=False, back=None, pads=None):
    """paragraphs: strings, or lists of (words, bold, colour). back: a plain background colour. pads: space above, below, left and right."""
    runs = []
    for p in paragraphs:
        bits = p if isinstance(p, list) else [(p, bold)]
        runs.append({"textRuns": [{"value": t, "textStyle": {"fontFamily": SEMI if b else FONT, "fontSize": f"{size}pt", "color": own or colour_}} for t, b, own in ((*x, None)[:3] for x in bits)]}
                    | ({"horizontalTextAlignment": align} if align else {}))
    around = box(plain=plain, alt=alt) | {"visualHeader": props(show=False)}
    if back:
        around["background"] = props(show=True, color=colour(back), transparency=0)
    if pads:
        around["padding"] = props(**dict(zip(("top", "bottom", "left", "right"), pads)))
    return {"visualType": "textbox", "objects": {"general": [{"properties": {"paragraphs": runs}}]}, "visualContainerObjects": around}


def shape_text(measure, size, colour_, font=SEMI, sub=None, align="left", sub_size=10):
    """A shape whose title shows a text measure, with an optional second line."""
    out = box(("m", measure), sub, plain=True, size=size, title_colour=colour_, title_font=font)
    out["title"][0]["properties"]["alignment"] = lit(align)
    if sub:
        out["subTitle"][0]["properties"]["fontSize"] = lit(sub_size)
    out["spacing"] = props(customizeSpacing=True, verticalSpacing=0, spaceBelowTitle=0, spaceBelowSubTitle=0, spaceBelowTitleArea=0)
    return {"visualType": "shape", "objects": {"fill": props(show=False), "outline": props(show=False)}, "visualContainerObjects": out}


def rectangle(fill, card_=False):
    """card_: a white card. The colour then comes from the container, so that it can have the border and shadow of the other cards."""
    return {"visualType": "shape", "objects": {"shape": props(tileShape="rectangle"), "fill": props(show=False) if card_ else props({"id": "default"}, show=True, fillColor=colour(fill), transparency=0),
                                               "outline": props(show=False)},
            "visualContainerObjects": box(pad=0) | {"visualHeader": props(show=False)} if card_ else box(plain=True)}


def monogram():
    return {"visualType": "image", "objects": {"general": [{"properties": {"imageUrl": {"expr": {"ResourcePackageItem": {"PackageName": "RegisteredResources", "PackageType": 1, "ItemName": LOGO}}}}}]},
            "visualContainerObjects": box(plain=True, alt="Monogram of the pound and naira signs")}


def card(measure, size=24, title=None, subtitle=None, plain=False, alt=None, hides=False, colour_=TEXT, pad=12):
    return {"visualType": "card", "query": query(Values=[proj(measure)]),
            "objects": {"labels": props(fontSize=size, fontFamily=SEMI, color=colour(colour_), labelDisplayUnits=1), "categoryLabels": props(show=False), "wordWrap": props(show=True)},
            "visualContainerObjects": box(title, subtitle, plain=plain, alt=alt, size=10, title_colour=SECOND, title_font=FONT, hides=hides, pad=pad)}


def multi_card(measures, value, label=None, layout=None, cards=None, alt=None, container=None):
    """The newer card visual: several figures, or a text of many lines, in one visual and one query. label: {measure: heading measure}. cards: look of each card."""
    every = {"id": "default"}
    objects = {"value": props(every, show=True, labelDisplayUnits=1, textWrap=True, horizontalAlignment="left", **value),
               "label": props(every, show=bool(label), position="aboveValue", matchValueAlignment=True, textWrap=True, fontSize=10, fontFamily=FONT, fontColor=colour(SECOND))
               + [x for m, heading in (label or {}).items() for x in props({"metadata": ref(m)}, text={"expr": mea(heading)})],
               "layout": props(**(layout or {})) + props(every, **(layout or {})), "divider": props(every, show=False), "accentBar": props(every, show=False),
               "fillCustom": props(every, show=bool(cards), **({"fillColor": cards["fill"], "transparency": 0} if cards else {})),
               "outline": props(every, show=bool(cards), **({"lineColor": cards["line"], "weight": 1, "transparency": 0} if cards else {})),
               "shadowCustom": props(every, show=False), "glowCustom": props(every, show=False),
               "shapeCustomRectangle": props(every, tileShape="rectangleRoundedByPixel", rectangleRoundedCurve=8)}
    return {"visualType": "cardVisual", "query": query(Data=[proj(m) for m in measures]), "objects": objects, "visualContainerObjects": container or box(plain=True, alt=alt)}


def table(columns, title=None, subtitle=None, sort=None, size=10, alt=None, right=(), rowpad=2, hides=False, coloured=None, bars=None, head=9):
    """columns: (field, label, width). coloured: {field: colour measure}. bars: {field: (colour, lowest, highest)}."""
    columns_ = [c for c in columns if c]
    objects = {"total": props(totals=False), "columnHeaders": props(fontSize=head, fontFamily=SEMI, fontColor=colour(SECOND), autoSizeColumnWidth=False, wordWrap=True),
               "values": props(fontSize=size, fontFamily=FONT, fontColorPrimary=colour(TEXT), fontColorSecondary=colour(TEXT), backColorPrimary=colour(WHITE), backColorSecondary=colour(WHITE), wordWrap=True),
               "grid": props(rowPadding=rowpad, gridVertical=False, gridHorizontal=True, gridHorizontalColor=colour(GRID), outlineColor=colour(LINE)),
               "columnWidth": [p for f, _, w in columns_ for p in props({"metadata": ref(f)}, value=w)]}
    if hides:
        objects["columnHeaders"][0]["properties"] |= {"fontColor": by_measure("Deep dive header"), "backColor": by_measure("Deep dive box"), "outline": lit("None")}
        objects["grid"][0]["properties"] |= {"outlineColor": by_measure("Deep dive line"), "gridHorizontalColor": by_measure("Deep dive grid")}
        objects["values"][0]["properties"] |= {k: by_measure("Deep dive text") for k in ("fontColorPrimary", "fontColorSecondary")} | {k: by_measure("Deep dive box") for k in ("backColorPrimary", "backColorSecondary")}
    for f, measure in (coloured or {}).items():
        objects["values"] += props({"data": [{"dataViewWildcard": {"matchingOption": 1}}], "metadata": ref(f)}, fontColor=by_measure(measure))
    form = {}
    for f in right:
        form.setdefault(ref(f), {}).update(alignment="Right", styleHeader=True, styleValues=True)
    for f, (c, low, high) in (bars or {}).items():
        bar = {"positiveColor": colour(c), "negativeColor": colour(c), "axisColor": colour(WHITE), "reverseDirection": lit(False), "hideText": lit(False)}
        bar |= {k: lit(v) for k, v in (("minValue", low), ("maxValue", high)) if v is not None}
        form.setdefault(ref(f), {})["dataBars"] = bar
    if form:
        objects["columnFormatting"] = [p for f, kw in form.items() for p in props({"metadata": f}, **kw)]
    return {"visualType": "tableEx", "query": query(sort, Values=[proj(f, label) for f, label, _ in columns_]), "objects": objects,
            "visualContainerObjects": box(title, subtitle, alt=alt, hides=hides), "drillFilterOtherVisuals": True}


AXIS = dict(fontSize=9, fontFamily=FONT, labelColor=colour(MUTED))
WILD = {"data": [{"dataViewWildcard": {"matchingOption": 1}}]}


def reference(value, name, label=None, id_="1", **kw):
    """A dashed line across a chart. label: 'Name' to write the name beside it."""
    more = dict(dataLabelShow=True, dataLabelText=label, dataLabelColor=colour(SECOND), dataLabelHorizontalPosition="right", dataLabelVerticalPosition="above") if label else {}
    look = dict(show=True, displayName=name, value={"expr": mea(value)} if isinstance(value, str) else value, lineColor=colour(MUTED), transparency=0, style="dashed", position="front")
    return props({"id": id_}, **(look | more | kw))


def ranked_bars(category, value, label, title, subtitle, sort, alt, fill, end=None, inside=False, margin=40, lines=None, tooltip=False, named=False):
    """Horizontal bars, one per area, each with its own label text."""
    return {"visualType": "clusteredBarChart", "query": query(sort, Category=[proj(category, active=True)], Y=[proj(value)], Tooltips=[proj(sort[0])] if sort[0] != value else []),
            "objects": {"dataPoint": props(fill=fill) if "expr" not in str(fill)[:40] or "Literal" in str(fill) else props(WILD, fill=fill),
                        "categoryAxis": props(show=False) if named else props(**AXIS, showAxisTitle=False, innerPadding=30.0, maxMarginFactor=margin, gridlineShow=False) , "valueAxis": props(show=False, gridlineShow=False, start=0.0, end={"expr": mea(end)} if isinstance(end, str) else end),
                        "legend": props(show=False),
                        "labels": props(show=True, fontSize=9, fontFamily=SEMI, color=colour(WHITE if inside else TEXT), labelPosition="InsideEnd" if inside else "OutsideEnd", labelOverflow=True, enableValueDataLabel=True)
                        + props(WILD | {"metadata": ref(value)}, dynamicLabelValue={"expr": mea(label)}),
                        **(lines or {})},
            "visualContainerObjects": box(title, subtitle, alt=alt, tooltip=tooltip), "drillFilterOtherVisuals": True}


RANGE_NAMES = {"Voids and management (%)": "Voids, management", "Flat service charge (£ a year)": "Service charge", "Budget, purchase price (£)": "Budget"}  # shorter, so that the range fits beside the name


def slider(name, page_sync=True):
    key = SLIDERS[name][0]
    default = SETTINGS[key]["default"]
    low, high = (f"{SETTINGS[key][k]:,}" for k in ("min", "max"))
    short = RANGE_NAMES.get(name, name.removesuffix(" (%)"))
    label = f"{short}, {low}-{high}%" if name.endswith(" (%)") else f"{short}, £50k-£1m" if short == "Budget" else f"{short}, £{low}-£{high}"
    v = {"visualType": "slicer", "query": query(Values=[proj((name, name), active=True)]),
         "objects": {"data": props(mode="Single", numericStart=float(default)),
                     "header": props(show=True, text=label, fontColor=colour(SECOND), fontFamily=SEMI, textSize=10),
                     "items": props(fontColor=colour(TEXT), fontFamily=FONT, textSize=9),
                     "numericInputStyle": props(fontColor=colour(TEXT), fontFamily=FONT, textSize=9, background=colour(WHITE)),
                     "slider": props(show=True, color=colour(ACCENT), handleFillColor=colour(ACCENT), handleBorderColor=colour(ACCENT), secondaryLineColor=colour(LINE)),
                     "general": [{"properties": {"filter": {"filter": compare(name, name, f"{float(default)}M")}}}]},
         "visualContainerObjects": box(plain=True, alt=f"Slider: {name}. Default {default}")}
    if page_sync:
        v["syncGroup"] = {"groupName": name, "fieldChanges": True, "filterChanges": True}
    return v


def dropdown(f, header, single=False, selected=None, sync=None):
    v = {"visualType": "slicer", "query": query(Values=[proj(f, active=True)]),
         "objects": {"data": props(mode="Dropdown"), "header": props(show=True, text=header, fontColor=colour(SECOND), fontFamily=SEMI, textSize=10),
                     "items": props(fontColor=colour(TEXT), fontFamily=FONT, textSize=9), "selection": props(singleSelect=single, selectAllCheckboxEnabled=False)},
         "visualContainerObjects": box(plain=True, alt=f"Filter: {header}")}
    if selected:
        v["objects"]["general"] = [{"properties": {"filter": {"filter": in_list(*f, [selected])}}}]
    if sync:
        v["syncGroup"] = {"groupName": sync, "fieldChanges": True, "filterChanges": True}
    return v


STATES = ("default", "hover", "press", "selected")


def each(**by_state):
    return [p for state, kw in by_state.items() for p in props({"id": state}, **kw)]


def button(label, link):
    """An outline button: white, with an accent border and accent text."""
    three = STATES[:3]
    return {"visualType": "actionButton",
            "objects": {"icon": props({"id": "default"}, shapeType="blank"), "shape": each(**{s: dict(tileShape="rectangleRounded", rectangleRoundedCurve=20) for s in three}),
                        "text": props(show=True) + each(**{s: dict(text=label, fontColor=colour(ACCENT), fontSize=10, fontFamily=SEMI, horizontalAlignment="center", verticalAlignment="middle") for s in three}),
                        "fill": props(show=True) + each(**{s: dict(fillColor=colour(WHITE if s == "default" else "#EAF1FA"), transparency=0) for s in three}),
                        "outline": props(show=True) + each(**{s: dict(lineColor=colour(ACCENT), weight=1, transparency=0) for s in three})},
            "visualContainerObjects": {**box(plain=True, alt=label), "visualLink": props(show=True, **link)}}


def navigator():
    """The open page is a white pill. The other names are white at 75% on the header colour."""
    return {"visualType": "pageNavigator", "objects": {
        "text": each(**{s: dict(show=True, fontColor=colour(HEADER if s == "selected" else "#C3C7CC" if s == "default" else WHITE), fontSize=11, fontFamily=SEMI if s == "selected" else FONT) for s in STATES}),
        "fill": each(**{s: dict(show=True, fillColor=colour(WHITE if s == "selected" else HEADER), transparency=0) for s in STATES}),
        "outline": each(**{s: dict(show=False) for s in STATES}), "shape": each(**{s: dict(tileShape="pill") for s in STATES}),
        "pages": props(showHiddenPages=False, showTooltipPages=False), "layout": props(cellPadding=4)}, "visualContainerObjects": box(plain=True, alt="Page buttons")}


def frame(p: Page, line1: str, line2=None, long=False) -> None:
    """long: the second part of the headline takes two lines. The same on every page: header, page buttons, headline, left panel, footer and provisional badge."""
    p.add("name", (0, 0, 1280, 48), text(["Your Pounds, Measured in Naira"], 13, WHITE, bold=True, back=HEADER, pads=(11, 0, 52, 0)))
    p.add("logo", (16, 10, 28, 28), monogram())
    p.add("nav", (660, 10, 604, 28), navigator())
    p.add("title", (16, 49, 1248, 62) if long else (16, 52, 1248, 46), shape_text(line1, 16, TEXT, sub=line2, sub_size=9 if long else 10))
    p.add("footer", (16, 690, 860, 22), shape_text("Data as of", 9, MUTED, FONT))
    p.add("badge", (884, 688, 380, 24), text([[("(p) = provisional: ", True), ("all of 2025 and January to June 2026", False)]], 9, MUTED, align="right"))


def panel(p: Page, y: int = 0, paragraphs=None) -> None:
    """The white left panel. Its note, from height y, is the text of the same visual."""
    p.add("panel", PANEL, text(paragraphs, 9, MUTED, plain=False, pads=(y - PANEL[1], 8, 8, 8)) if paragraphs else rectangle(WHITE, card_=True))


LA, HOME = ("Local authority", "Local authority"), ("Home type", "Home type")
CODE = ("Local authority", "LAD23CD")
C1, C2, C3, C4 = 252, 508, 764, 1020  # four columns of 244 with gutters of 12
TOP, W = 104, 1012


def no_filter(page, sources, targets):
    """Clicking a row or a dot must not change the page's own counts."""
    return [{"source": f"{page}_{a}", "target": f"{page}_{b}", "type": "NoFilter"} for a in sources for b in targets if a != b]


def pages() -> list[Page]:
    out = []
    # 1 ---------------------------------------------------------------- Answer
    p = Page("answer", "Answer")
    frame(p, "Headline, line 1", ("m", "Headline, line 2"), long=True)
    p.add("zero", (16, TOP, 224, 180), edge=ACCENT, visual=card("Areas passing at the defaults", 40, title="Areas that pass", subtitle="of 318 local authorities in England & Wales", alt="Number of local authorities that pass every screen at the defaults"))
    p.add("needed", (36, 252, 184, 20), text(["6% net yield needed"], 9, SECOND, align="center"))
    p.add("defaults", (16, 296, 224, 380), table([(("Default setting", "Default used"), "Setting", 126), ("Default value", "Value", 66)], "Defaults used",
                                                 "Fixed here. Change them on the Screener. One home type must pass every screen.", size=9, right=("Default value",),
                                                 sort=(("Default setting", "Default used"), "Ascending"), rowpad=3, alt="The default settings behind this page"), at_most(("Default setting", "sort"), 8))
    nm = "Near miss default"
    p.add("near_misses", (C1, TOP, 500, 300), ranked_bars(LA, "Near miss yield", "Near miss label", "The closest eight miss by 0.12 to 0.71pp", "Net yield of terraced homes. They pass every other screen",
                                                         ("Near miss yield", "Descending"), "Bars of net yield for the eight nearest areas, with a line at the 6% needed", colour(ACCENT), end=0.075, inside=True, margin=32,
                                                         lines={"y1AxisReferenceLine": reference("Default threshold", "\u00a0\u00a0\u00a06% needed", "Name")}, tooltip=True), at_most((nm, "Rank"), 8))
    p.add("break_even", (C1, 416, 500, 260), table(
        [(("Break-even default", "Setting"), "Setting", 140), ("Default", "Default", 58), ("First area passes at", "First passes at", 88), ("Which area", "Which", 114), ("Five areas pass at", "Five pass", 60)],
        "What has to give", "One setting at a time. No mortgage rate or budget is enough alone",
        sort=(("Break-even default", "Setting"), "Ascending"), size=9, rowpad=2, right=("Default", "First area passes at", "Five areas pass at"), alt="The value of each setting at which the first and the fifth area pass"))
    p.add("map", (C3, TOP, 500, 572), {
        "visualType": "shapeMap", "query": query(Category=[proj(CODE, "Area code", active=True)], Value=[proj("Best net yield", "Best net yield")],
                                                 Tooltips=[proj("Tip area", "Local authority"), proj("Best home type", "Best home type"), proj("Tip gross yield", "Gross yield"), proj("Gap to net yield threshold", "Gap to 6%"), proj("Tip real growth", "Real growth")]),
        "objects": {"shape": [{"properties": {"map": {"geoJson": {"type": lit("packaged"), "name": lit(MAP), "content": {"expr": {"ResourcePackageItem": {
                        "PackageName": "RegisteredResources", "PackageType": 1, "ItemName": MAP}}}}}, "projectionEnum": lit("mercator")}}],
                    "defaultColors": props(defaultShow=True, defaultColor=colour(BANDS["none"]), borderColor=colour(WHITE), borderThickness=0.5),
                    "legend": props(show=False), "dataPoint": props(WILD, fill=by_measure("Map colour"))},
        "visualContainerObjects": {**box("Four North East areas clear 6% but fail on falling real prices", "Gap between 6% and the best net yield of any home type", alt="Map of the gap to 6% by local authority, in bands"), "visualTooltip": props(show=True, type="Default"),
                                   "padding": props(top=12, bottom=12, left=12, right=12)},
        "drillFilterOtherVisuals": True})
    p.add("map_legend", (C3 + 12, 172, 176, 96), text([[("⬤ ", False, BANDS.get(k, WHITE)), (w, False)] for k, w in (
        ("clear", "Within 0.5pp, or above"), ("near", "0.5 to 1pp short"), ("low", "More than 1pp short"), ("falling", "Yield trap"), ("", "No figure"))], 9, SECOND))
    p.add("map_none", (C3 + 13, 239, 10, 10), {"visualType": "shape", "objects": {"shape": props(tileShape="oval"), "fill": props({"id": "default"}, show=True, fillColor=colour(BANDS["none"]), transparency=0),
                                                                                "outline": props({"id": "default"}, show=True, lineColor=colour(SECOND), weight=1.0, transparency=0)}, "visualContainerObjects": box(plain=True, alt="Legend dot: no figure")})
    p.add("map_names", (C3 + 328, 176, 160, 96), shape_text("Yield trap names", 9, ORANGE))
    p.extra["visualInteractions"] = no_filter("answer", ["map", "near_misses", "break_even", "defaults"], ["zero", "break_even", "defaults", "near_misses", "title", "footer", "map_names"])
    shared = {"name", "logo", "nav", "title", "footer", "badge"}
    for v in p.visuals:  # room for the two-line subtitle: everything 10 lower, and the lowest cards 10 shorter
        at = v["position"]
        if v["name"].removeprefix("answer_") not in shared:
            at["height"] -= 10 * (at["y"] + at["height"] == 676)
            at["y"] += 10
    out.append(p)

    # 2 ---------------------------------------------------------------- Screener
    p = Page("screener", "Screener")
    frame(p, "Screener title, line 1", ("m", "Screener title, line 2"))
    panel(p)
    p.add("s_home", (24, 106, 208, 54), dropdown(HOME, "Home type (All = any one)"))
    for i, name in enumerate(SLIDERS):
        p.add(f"s_{SLIDERS[name][0]}", (24, 164 + i * 67, 208, 67), slider(name))
    p.add("reset", (32, 636, 192, 32), button("Reset to defaults", {"type": "Bookmark", "bookmark": "reset_screener"}))
    for name, x, measure, title, alt in (("count", C1, "Authorities passing", "Authorities passing", "Local authorities passing at these settings"),
                                         ("gap", C2, "Gap or margin card", ("m", "Gap or margin card title"), "Smallest gap to pass, or the best margin when an area passes"),
                                         ("fails", C3, "Authorities failing only on yield or cover", "Failing only on yield or cover", "Authorities within budget and growing that fail on yield or cover"),
                                         ("needed", C4, "Net yield needed", "Net yield needed", "Net yield that meets both the yield and the cover screen")):
        p.add(name, (x, TOP, 244, 88), card(measure, 24, title=title, alt=alt))
    cols = [("Shortlist rank", "#", 26), (LA, "Local authority", 148), (HOME, "Home type", 74), ("Median price", "Median price", 66), ("Yearly rent", "Yearly rent", 56), ("Gross yield", "Gross yield", 48), ("Net yield", "Net yield", 48),
            ("Gap or margin", "Gap to pass", 124), ("Interest cover result", "Interest cover", 66), ("Real growth", "Real growth", 55), ("Stamp duty", "Stamp duty", 57), ("Cash needed", "Cash needed", 62),
            ("Sample", "Sales", 54), ("Shortlist result", "Result", 98)]
    p.extra["visualInteractions"] = no_filter("screener", ["shortlist"], ["title", "footer", "count", "gap", "fails", "needed"])
    p.add("shortlist", (C1, 204, W, 472), table(
        cols, "Shortlist: the 14 closest, ranked by net yield", "Within budget and growing faster than inflation. Gross yield is before costs. Duty and cash: a non-resident who already owns a home. Right-click to drill through",
        sort=("Shortlist rank", "Ascending"), rowpad=3, right=("Median price", "Yearly rent", "Gross yield", "Net yield", "Gap or margin", "Interest cover result", "Real growth", "Stamp duty", "Cash needed", "Sample"), coloured={"Shortlist result": "Shortlist colour"},
        alt="Ranked shortlist"), top_n(("Screener", "Row"), "Shortlist order", 14))
    out.append(p)

    # 3 ---------------------------------------------------------------- Trade-offs
    p = Page("tradeoffs", "Trade-offs")
    frame(p, "Trade-offs title, line 1", ("m", "Trade-offs title, line 2"))
    panel(p, 436, ["Mortgage rate, LTV and budget are on the Screener. They do not move this page.", "The labels sort areas by two screens. They are not advice.",
                             "Areas with under 100 sales in 2015 or now are left out.", "Named: yield traps, and the extremes for terraced homes (Manchester and Westminster). The list on the right shows the nearest. Point at any dot for its name."])
    p.add("s_home", (24, 106, 208, 54), dropdown(HOME, "Home type", single=True, selected="Terraced"))
    for i, name in enumerate(list(SLIDERS)[:4]):
        p.add(f"s_{SLIDERS[name][0]}", (24, 164 + i * 67, 208, 67), slider(name))
    p.add("reset", (32, 636, 192, 32), button("Reset to defaults", {"type": "Bookmark", "bookmark": "reset_tradeoffs"}))
    axis = dict(**AXIS, showAxisTitle=True, titleFontSize=9, titleFontFamily=FONT, titleColor=colour(MUTED))
    scatter = {
        "visualType": "scatterChart", "query": query(Category=[proj(LA, active=True)], Series=[proj(("Quadrant", "Quadrant"))], X=[proj("Net yield, plotted", "Net yield")], Y=[proj("Real growth, plotted", "Real growth")]),
        "objects": {"categoryLabels": props(show=False), "legend": props(show=False), "bubbles": props(bubbleSize=-20.0), "markers": props(transparency=30, borderShow=False),
                    "dataPoint": [x for name, c in CORNERS.items() for x in props(
                        {"data": [{"scopeId": {"Comparison": {"ComparisonKind": 0, "Left": col("Quadrant", "Quadrant"), "Right": {"Literal": {"Value": f"'{name}'"}}}}}]}, fill=colour(c))],
                    "categoryAxis": props(**axis, titleText="Net yield, after costs", start=0.0, end=0.10, gridlineShow=False),
                    "valueAxis": props(**axis, titleText="Real price growth, 2015 to June 2026 (p)", start=-0.5, end=0.7, gridlineShow=True, gridlineColor=colour(GRID), gridlineThickness=1, gridlineStyle="solid"),
                    "xAxisReferenceLine": reference("Threshold line", "Net yield threshold", position="back"),
                    "y1AxisReferenceLine": reference(0, "No real growth", id_="2", position="back")},
        "visualContainerObjects": box("Each dot is one local authority", "Dashed lines: the net yield threshold, and zero real growth", alt="Scatter of net yield against real price growth in four quadrants", tooltip=True), "drillFilterOtherVisuals": True}
    # A scatter chart cannot take its labels from a measure, so a copy behind it holds only the areas that have a label
    names = json.loads(json.dumps(scatter))
    names["query"] = query(Category=[proj(LA, active=True)], X=[proj("Net yield, labelled", "Net yield")], Y=[proj("Real growth, labelled", "Real growth")])
    for a in ("categoryAxis", "valueAxis"):
        names["objects"][a][0]["properties"] |= {"labelColor": colour(WHITE), "titleColor": colour(WHITE)}
    for gone in ("xAxisReferenceLine", "y1AxisReferenceLine"):
        del names["objects"][gone]
    names["objects"] |= {"categoryLabels": props(show=True, fontSize=9, fontFamily=FONT, color=colour(TEXT)), "dataPoint": props(defaultColor=colour(WHITE))}
    names["objects"]["markers"] = props(transparency=100, borderShow=False)
    for part in ("title", "subTitle"):
        names["visualContainerObjects"][part][0]["properties"]["fontColor"] = colour(WHITE)
    names["visualContainerObjects"]["general"] = props(altText="Names of the areas picked out on the chart")
    scatter["visualContainerObjects"] |= {"background": props(show=False), "border": props(show=False), "dropShadow": props(show=False)}
    p.add("names", (C1, TOP, 760, 572), names)
    corners = [f"q_{q.lower().replace(' ', '_')}" for _, q in QUADRANTS]
    p.extra["visualInteractions"] = no_filter("tradeoffs", ["scatter", "names", "nearest"], ["title", "footer", *corners]) + no_filter("tradeoffs", ["scatter", "nearest"], ["names", "nearest", "scatter"])
    p.add("scatter", (C1, TOP, 760, 572), scatter)
    for name, x, y, c in (("Growth plays", 312, 164, SECOND), ("Winners", 816, 164, ACCENT), ("Avoid", 312, 588, SECOND), ("Yield traps", 816, 588, ORANGE)):
        p.add("q_" + name.lower().replace(" ", "_"), (x, y, 184, 32), card(f"{name} count", 12, colour_=c, plain=True, alt=f"Number of areas in the {name} quadrant"))
    p.add("nearest", (1024, TOP, 240, 572), ranked_bars(LA, "Short of the winners box", "Winners bar label", "Nearest the winners box", f"Up to £{SETTINGS['budget_gbp']['default']:,}. Points short on yield plus points short on real growth",
                                                       ("Short of the winners box", "Ascending"), "The eight areas nearest to having both the yield and the growth", by_measure("Winners bar colour"), end="Winners bar end", named=True, tooltip=True),
          top_n(LA, "Nearest order", 8, highest=False))
    out.append(p)

    # 4 ---------------------------------------------------------------- Naira
    p = Page("naira", "Naira lens")
    frame(p, "Naira title, line 1", ("m", "Naira title, line 2"))
    panel(p, 292, [[("Exchange-rate effect, not a real return", True, SECOND)], "Price only: no rent, tax, fees or mortgage.", "Not adjusted for inflation in Nigeria, where prices rose too.",
                             "CBN official rate, monthly median. Bought June 2015, valued June 2026 (p).", "The filters move the headline, the total, the price in pounds and the table. The figures are for the typical (middle) area of your selection."])
    p.add("s_home", (24, 108, 208, 52), dropdown(("Naira lens", "Naira home type"), "Home type", single=True, selected="All types"))
    p.add("s_region", (24, 164, 208, 52), dropdown(("Local authority", "Region"), "Region"))
    p.add("s_area", (24, 220, 208, 52), dropdown(LA, "Local authority"))
    for name, x, measure, title, alt in (("total", 252, "Total in naira, shown", "Total in naira", "Typical total multiple in naira"), ("price_part", 512, "Price in pounds, shown", "Price in pounds", "Part from the price in pounds"),
                                         ("fx_part", 772, "Exchange-rate multiple", "Exchange rate alone", "Part from the exchange rate")):
        p.add(name, (x, TOP, 232, 88), card(measure, 24, title=title, alt=alt))
    for name, x, sign in (("equals", 484, "="), ("times", 744, "×")):
        p.add(name, (x, 122, 28, 52), text([sign], 28, SECOND, align="center", bold=True))
    p.add("budget", (C4, TOP, 244, 88), card("Budget in naira", 24, title="£180,000 in naira, June 2026", alt="Default budget in naira"))
    p.add("fx_line", (C1, 204, 500, 440), {
        "visualType": "lineChart", "query": query((("Exchange rate", "Month"), "Ascending"), Category=[proj(("Exchange rate", "Month"), active=True)], Y=[proj("Naira per pound", "Naira per £")]),
        "objects": {"lineStyles": props(strokeWidth=2.5, showMarker=False), "dataPoint": props(fill=colour(ACCENT)), "legend": props(show=False), "categoryAxis": props(**AXIS, showAxisTitle=False, gridlineShow=False),
                    "valueAxis": props(**AXIS, showAxisTitle=False, gridlineShow=True, gridlineColor=colour(GRID), gridlineThickness=1, gridlineStyle="solid", start=0.0),
                    "xAxisReferenceLine": reference({"expr": {"Literal": {"Value": "datetime'2023-06-01T00:00:00'"}}}, "June 2023: official rate freed", "Name", dataLabelHorizontalPosition="left")},
        "visualContainerObjects": box("One pound went from about ₦306 to ₦1,822", "Naira per £, CBN official rate, June 2015 to June 2026", alt="Line of naira per pound")})
    p.add("lagos", (C1, 654, 500, 20), shape_text("Lagos note", 9, MUTED, FONT))
    p.add("areas", (C3, 204, 500, 472), table(
        [("Naira rank", "#", 26), (LA, "Local authority", 148), ("Price in 2015", "Price 2015", 66), ("Price in Jun 2026", "Price Jun 26 (p)", 66), ("Price multiple", "£ price", 50),
         ("Naira multiple", "Total", 56), ("Value now (₦m)", "Value now", 56)],
        "Most of the gain is the exchange rate in every area", "Top 12 in the selection. £ price × exchange rate = total", sort=("Naira rank", "Ascending"), rowpad=4, right=("Price in 2015", "Price in Jun 2026", "Price multiple", "Naira multiple", "Value now (₦m)"),
        alt="Naira multiples by area"), at_most("Naira rank", 12))
    out.append(p)

    # 5 ---------------------------------------------------------------- Deep dive (drillthrough)
    p = Page("deepdive", "Area deep dive")
    frame(p, "Deep dive title", ("m", "Deep dive subtitle"))
    p.add("panel", PANEL, multi_card(["Area panel"], dict(fontSize=9, fontFamily=FONT, fontColor=colour(SECOND)), layout=dict(alignment="top", paddingUniform=0), container=box(plain=False, alt="The area, its figures, the settings in use and notes")
                                     | {"padding": props(top=48, bottom=8, left=12, right=8), "visualHeader": props(show=False)}))
    p.add("back", (32, 116, 192, 32), button("← Back", {"type": "Back"}))
    figures = {"Area price, shown": "Median price heading", "Area rent, shown": "Yearly rent heading", "Area net yield": "Net yield heading", "Area cash needed": "Cash needed heading"}
    p.add("figures", (C1, TOP, W, 88), multi_card(list(figures), dict(fontSize=24, fontFamily=SEMI, fontColor=colour(TEXT)), label=figures, layout=dict(style="Cards", columnCount=4, rowCount=1, cellPadding=12, paddingUniform=12),
                                                  cards=dict(fill=by_measure("Deep dive box"), line=by_measure("Deep dive line")), alt="Median price, yearly rent, net yield and cash needed"))
    lines = (("Price", ACCENT), ("Rent", BANDS["near"]), ("CPIH", "#8A94A3"))
    ends = [f"{n}, latest" for n, _ in lines]  # one point each, without a dot: they only carry the names at the end of the lines
    p.add("index", (C1, 204, 572, 240), {
        "visualType": "lineChart", "query": query((("Period", "Short label"), "Ascending"), Category=[proj(("Period", "Short label"), "Period", active=True)], Y=[proj(f"{n} index", n) for n, _ in lines] + [proj(e, "Latest") for e in ends]),
        "objects": {"lineStyles": props(strokeWidth=2.5, showMarker=True, markerSize=6) + [x for e in ends for x in props({"metadata": ref(e)}, showMarker=False, strokeShow=False)], "legend": props(show=False),
                    "dataPoint": [x for n, c in lines for name in (f"{n} index", f"{n}, latest") for x in props({"metadata": ref(name)}, fill=colour(c))],
                    "labels": props(show=True, fontSize=9, fontFamily=SEMI, color=colour(TEXT), enableValueDataLabel=True, labelDensity=100.0)
                    + [x for e in ends for x in props({"metadata": ref(e)}, labelPosition="Above")]
                    + [x for n, _ in lines for x in props({"metadata": f"_Measures.{n} index"}, showSeries=False)],
                    "categoryAxis": props(**AXIS, showAxisTitle=False, gridlineShow=False), "valueAxis": props(show=False, gridlineShow=False),
                    "y1AxisReferenceLine": reference("Index base line", "100", "Name", position="back", dataLabelHorizontalPosition="left")},
        "visualContainerObjects": box(("m", "Index title"), ("m", "Index subtitle"), alt="Price, rent and CPIH indexes by year", hides=True)})
    p.add("sales", (C1, 456, 572, 220), {
        "visualType": "clusteredColumnChart", "query": query((("Period", "Short label"), "Ascending"), Category=[proj(("Period", "Short label"), "Period", active=True)], Y=[proj("Area sales", "Sales")]),
        "objects": {"labels": props(show=True, fontSize=9, fontFamily=FONT, color=colour(TEXT), labelDisplayUnits=1), "dataPoint": props(WILD, fill=by_measure("Sales bar colour")),
                    "categoryAxis": props(**AXIS, showAxisTitle=False, innerPadding=30.0), "valueAxis": props(show=False, gridlineShow=False), "legend": props(show=False)},
        "visualContainerObjects": box(("m", "Sales title"), ("m", "Sales subtitle"), alt="Sales by year", hides=True)})
    p.add("history", (836, 204, 428, 472), table(
        [(("Period", "Period"), "Period", 118), ("Area price", "Median price", 66), ("Area rent", "Yearly rent", 58), ("Area sales", "Sales", 58), ("History row", "Status", 92)],
        ("m", "History title"), sort=(("Period", "Period"), "Ascending"), rowpad=3, hides=True, right=("Area price", "Area rent", "Area sales"), bars={"Area sales": (TINT, 0.0, None)}, alt="Price, rent, sales and status by period"))
    p.extra |= {"type": "Drillthrough", "visibility": "HiddenInViewMode",
                "filterConfig": {"filters": [{"name": f"drill_{i}", "field": col(*f), "type": "Categorical", "howCreated": "Drillthrough"} for i, f in enumerate((LA, CODE, HOME))]},
                "pageBinding": {"name": "deepdive_binding", "type": "Drillthrough", "referenceScope": "Default", "acceptsFilterContext": "Default",
                                "parameters": [{"name": f"param_{i}", "boundFilter": f"drill_{i}", "fieldExpr": col(*f)} for i, f in enumerate((LA, CODE, HOME))]}}
    out.append(p)

    # 6 ---------------------------------------------------------------- Trust
    p = Page("trust", "Trust & method")
    frame(p, "Trust title")
    note = (ROOT / "docs" / "phase5a_result.md").read_text(encoding="utf-8").split("### How the defaults were set\n\n")[1].split("\n")[0]
    panel(p, 108, [[("How the defaults were set", True, SECOND)], note, " ", [("Limits", True, SECOND)], "1. ONS rents average all current tenancies and lag new-let rents. The new-let rent uplift slider lets you test that gap.",
                             "2. Voids of 20% and the £1,500 flat charge are assumptions, the same in every area.", "3. Net yield is before ground rent, repairs, insurance, mortgage interest and tax.",
                             "4. Interest cover uses the chosen rate, not a stressed one.", "5. Growth is not adjusted for the mix of homes sold.", "6. In most affordable flat markets, prices fell in real terms.",
                             "7. City of London and Isles of Scilly have no ONS rent."])
    p.add("limits_title", (24, 620, 208, 20), text([[("Sample size", True, SECOND)]], 9, MUTED))
    p.add("limit", (24, 637, 208, 34), shape_text("Hide below (sales)", 9, MUTED, FONT, sub=("m", "Flag below (sales)"), sub_size=9))
    meaning = {"Pass": "every cell is within its limit", "Fail-explained": "the cause is known", "Fail-partly explained": "part of the cause is known", "Fail-unexplained": "check again at next release"}
    for x, (status, (c, icon)) in zip((C1, C2, C3, C4), STATUS.items()):
        key = status.lower().replace("-", "_").replace(" ", "_")
        p.add(f"word_{key}", (x, TOP, 244, 52), text([[(f"{icon} {status}", True, c)], meaning[status]], 9, SECOND, plain=False, pads=(8, 4, 60, 4)))
        p.add(f"count_{key}", (x + 8, TOP + 4, 48, 44), card(f"Checks: {status}", 24, plain=True, colour_=c, alt=f"Number of checks: {status}"))
    vc, da = "Validation check", "Data as of"
    p.add("checks", (C1, 168, 620, 336), table(
        [((vc, "Check"), "ID", 28), ((vc, "What is compared"), "What is compared", 262), ((vc, "Tolerance"), "Limit", 82), ("Outside, shown", "Outside", 78), ("Status, shown", "Status", 140)],
        None, None, sort=((vc, "Check"), "Ascending"), size=9, rowpad=0, right=("Outside, shown",), coloured={"Status, shown": "Status colour"}, alt="Validation checks and their status"))
    p.add("vintage", (884, 168, 380, 336), table(
        [((da, "Dataset"), "Dataset", 182), ((da, "Released"), "Released", 82), ((da, "Shown to"), "Shown to", 82)],
        "Data as of", None, sort=((da, "Dataset"), "Ascending"), size=9, rowpad=1, alt="Release date and last date shown for each source"))
    p.add("blind", (896, 436, 356, 60), text(["Limits were set before each check was run. Only M1 passed as a blind test. The figures behind the other six passes had been seen before."], 9, MUTED))
    p.extra["visualInteractions"] = no_filter("trust", ["checks", "vintage"], ["title", "footer", "checks", "vintage", *(v["name"].removeprefix("trust_") for v in p.visuals if "_count_" in v["name"])])
    left = [[("Credits and licences.", True, SECOND), (" Non-commercial portfolio project by Malik Badmus.", False)],
            "Price Paid: Contains HM Land Registry data © Crown copyright and database right 2021. This data is licensed under the Open Government Licence v3.0. Address data is used only on a local machine, with the permission of Royal Mail and Ordnance Survey for non-commercial use. None is shown.",
            "UK House Price Index: Contains HM Land Registry data © Crown copyright and database right 2020. This data is licensed under the Open Government Licence v3.0.",
            "English Housing Survey and tax rates: Contains public sector information licensed under the Open Government Licence v3.0."]
    right = ["Rents, CPIH and boundaries: Source: Office for National Statistics licensed under the Open Government Licence v.3.0. Contains OS data © Crown copyright and database right 2026. Contains Royal Mail data © Royal Mail copyright and database right 2026.",
             "Nigeria Property Centre monthly index, September to November 2026, CC BY 4.0 (creativecommons.org/licenses/by/4.0), averaged by this project. nigeriapropertycentre.com/market-trends/average-prices",
             "Exchange rates: Central Bank of Nigeria, monthly medians calculated by this project.",
             "On rents and new lets: ONS, Private rental growth measures, a UK comparison (January 2023), and ONS blog, How we measure rental price inflation (April 2025)."]
    p.add("credits_left", (C1, 516, W, 160), text(left, 9, MUTED, plain=False, pads=(4, 4, 8, 512), alt="Credits and licences, first column"))
    p.add("credits_right", (C3, 520, 492, 152), text(right, 9, MUTED, alt="Credits and licences, second column"))
    out.append(p)

    # 7 ---------------------------------------------------------------- Tooltip for the map, the bars and the scatter
    p = Page("tip", "Area tooltip", (320, 230))
    p.add("rule", (0, 0, 4, 230), rectangle(ACCENT))
    p.add("area", (16, 10, 292, 28), shape_text("Tip area", 12, TEXT))
    for i, (label, measure) in enumerate((("Home type", "Tip home type"), ("Median price", "Tip price"), ("Gross yield", "Tip gross yield"), ("Net yield", "Tip net yield"), ("Real growth", "Tip real growth"), ("Status", "Tip result"))):
        p.add(f"l{i}", (16, 44 + i * 30, 104, 24), text([label], 9, MUTED))
        p.add(f"v{i}", (120, 43 + i * 30, 188, 24), shape_text(measure, 10, TEXT, align="right"))
    p.extra |= {"type": "Tooltip", "visibility": "HiddenInViewMode", "pageBinding": {"name": "tip_binding", "type": "Tooltip", "parameters": []}}
    out.append(p)
    return out


def svg() -> str:
    """The £ and ₦ monogram, drawn as lines so that it needs no font."""
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 56 56" width="56" height="56"><rect width="56" height="56" rx="12" fill="#FFFFFF"/>'
            f'<g fill="none" stroke="{ACCENT}" stroke-width="3.6" stroke-linecap="round" stroke-linejoin="round"><path d="M24 18a6 6 0 0 0-11.500 2.500c0 4 2 6 2 10.500 0 4-2 6.500-4 8.500h14.500"/><path d="M9.500 29h11"/></g>'
            f'<g fill="none" stroke="{HEADER}" stroke-width="3.600" stroke-linecap="round" stroke-linejoin="round"><path d="M33 39.500V15.500L44.500 39.500V15.500"/><path d="M29.500 24.500H48M29.500 30.500H48"/></g></svg>\n')


def theme() -> dict:
    """Report theme: the same colours, type and cards for anything added later in Desktop."""
    solid = lambda c: {"solid": {"color": c}}  # noqa: E731
    grid = {"gridlineShow": True, "gridlineColor": solid(GRID), "gridlineThickness": 1, "gridlineStyle": "solid", "labelColor": solid(MUTED), "fontSize": 9, "fontFamily": FONT, "showAxisTitle": False}
    chart = {"*": {"categoryAxis": [grid | {"gridlineShow": False}], "valueAxis": [grid], "legend": [{"position": "TopLeft", "fontSize": 9, "labelColor": solid(MUTED), "fontFamily": FONT}]}}
    return {
        "name": "UK naira", "dataColors": [ACCENT, BANDS["near"], TINT, "#5F6B7A", "#8A94A3", BANDS["low"]], "foreground": TEXT, "foregroundNeutralSecondary": SECOND, "foregroundNeutralTertiary": MUTED, "background": WHITE,
        "backgroundLight": PAGE, "backgroundNeutral": LINE, "tableAccent": ACCENT, "good": STATUS["Pass"][0], "neutral": STATUS["Fail-explained"][0], "bad": STATUS["Fail-unexplained"][0], "maximum": ACCENT,
        "center": BANDS["near"], "minimum": BANDS["low"], "null": BANDS["none"], "hyperlink": ACCENT,
        "textClasses": {"callout": {"fontFace": SEMI, "fontSize": 24, "color": TEXT}, "title": {"fontFace": SEMI, "fontSize": 12, "color": TEXT}, "header": {"fontFace": SEMI, "fontSize": 9, "color": SECOND},
                        "label": {"fontFace": FONT, "fontSize": 9, "color": MUTED}},
        "visualStyles": {
            "*": {"*": {"background": [{"show": True, "color": solid(WHITE), "transparency": 0}], "border": [{"show": True, "color": solid(LINE), "width": 1, "radius": 8}],
                        "dropShadow": [CARD_SHADOW | {"color": solid(HEADER)}], "padding": [{"top": 12, "bottom": 12, "left": 12, "right": 12}],
                        "subTitle": [{"fontSize": 10, "fontFamily": FONT, "fontColor": solid(MUTED)}]}},
            "page": {"*": {"background": [{"color": solid(PAGE), "transparency": 0}], "outspace": [{"color": solid(PAGE), "transparency": 0}]}},
            "lineChart": {"*": chart["*"] | {"lineStyles": [{"strokeWidth": 2.5, "showMarker": False}]}},
            "clusteredBarChart": {"*": {"categoryAxis": [grid | {"gridlineShow": False, "innerPadding": 30}]}}, "clusteredColumnChart": {"*": chart["*"] | {"categoryAxis": [grid | {"gridlineShow": False, "innerPadding": 30}]}},
            "scatterChart": chart, "tableEx": {"*": {"values": [{"fontSize": 10, "fontFamily": FONT}], "columnHeaders": [{"fontSize": 9, "fontFamily": SEMI, "fontColor": solid(SECOND)}]}}}}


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
        "resourcePackages": [{"name": "RegisteredResources", "type": "RegisteredResources", "items": [{"name": THEME, "path": THEME, "type": "CustomTheme"}, {"name": MAP, "path": MAP, "type": "ShapeMap"},
            {"name": LOGO, "path": LOGO, "type": "Image"}]}],
        "settings": {"useStylableVisualContainerHeader": True, "exportDataMode": "AllowSummarized", "defaultDrillFilterOtherVisuals": True, "useEnhancedTooltips": True}})
    wjson(RP / "StaticResources" / "RegisteredResources" / THEME, theme())
    write(RP / "StaticResources" / "RegisteredResources" / LOGO, svg())
    built = pages()
    wjson(d / "pages" / "pages.json", {"$schema": f"{DEF}/pagesMetadata/1.0.0/schema.json", "pageOrder": [p.name for p in built], "activePageName": built[0].name})
    for p in built:
        back = props(color=colour(PAGE), transparency=0)
        wjson(d / "pages" / p.name / "page.json", {"$schema": f"{DEF}/page/2.1.0/schema.json", "name": p.name, "displayName": p.tab, "displayOption": "ActualSize" if p.name == "tip" else "FitToPage", "height": p.size[1], "width": p.size[0],
                                                  "objects": {"background": back, "outspace": back}, **p.extra})
        for v in p.visuals:
            wjson(d / "pages" / p.name / "visuals" / v["name"] / "visual.json", v)
    marks = [bookmark(built[1], "reset_screener", "Reset to defaults"), bookmark(built[2], "reset_tradeoffs", "Reset to defaults (Trade-offs)")]
    wjson(d / "bookmarks" / "bookmarks.json", {"$schema": f"{DEF}/bookmarksMetadata/1.0.0/schema.json", "items": [{"name": b["name"]} for b in marks]})
    for b in marks:
        wjson(d / "bookmarks" / f"{b['name']}.bookmark.json", b)
