"""The Power BI model: tables (pbi views only), what-if tables, relationships and measures. Used by gen_pbip.py and check_expected.py."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SETTINGS = {p["name"]: p for p in json.loads((ROOT / "docs" / "dashboard_settings.json").read_text(encoding="utf-8"))["parameters"]}
LABELS = {"mortgage_rate_pct": "Mortgage rate", "ltv_pct": "Loan to value", "budget_gbp": "Budget (price)", "voids_management_pct": "Voids and management",
          "service_charge_flat_gbp": "Flat service charge", "net_yield_threshold_pct": "Net yield threshold", "rent_uplift_pct": "New-let rent uplift", "icr_required": "Interest cover",
          "min_sales_shown": "Hide below (sales)", "min_sales_unflagged": "Flag below (sales)"}
ORDER = ["voids_management_pct", "net_yield_threshold_pct", "rent_uplift_pct", "service_charge_flat_gbp", "mortgage_rate_pct", "budget_gbp", "ltv_pct", "icr_required", "min_sales_shown",
         "min_sales_unflagged"]
SHORT_LABEL = {"voids_management_pct": "Voids, management"}  # for the narrow table on the Answer page, as on the slider
TYPES = {1: "Detached", 2: "Semi-detached", 3: "Terraced", 4: "Flat or maisonette", 6: "All types"}


def m_case(col: str, names: dict) -> str:
    return "".join(f'if [{col}] = {json.dumps(k)} then {json.dumps(v)} else ' for k, v in names.items()) + "null"


def sql_case(col: str, names: dict) -> str:
    q = lambda v: "'" + v + "'" if isinstance(v, str) else v  # noqa: E731
    return f"CASE {col} " + " ".join(f"WHEN {q(k)} THEN {q(v)}" for k, v in names.items()) + " END"


GBP, PCT2, INT = '"£"#,0', '0.00"%"', "#,0"
MONTH = ("#date(Number.IntegerDivide([month_key], 10000), Number.Mod(Number.IntegerDivide([month_key], 100), 100), 1)",
         "DATEFROMPARTS(month_key / 10000, month_key / 100 % 100, 1)")
# table: view, filter (M, SQL), columns (name, type, source or (M, SQL) expression, options)
TABLES = {
    "Local authority": ("dim_geography", ('[geography_level] = "local authority"', "geography_level = 'local authority'"), [
        ("geography_key", "int64", None, {"hidden": 1}), ("LAD23CD", "string", "geography_code", {}), ("Local authority", "string", "geography_name", {}),
        ("Region", "string", "region_name", {}), ("Country", "string", "country_name", {})]),
    "Home type": ("dim_property_type", ("[property_type_key] <= 4", "property_type_key <= 4"), [
        ("property_type_key", "int64", None, {"hidden": 1}), ("Home type", "string", "property_type_name", {"sort": "property_type_key"})]),
    "Period": ("dim_period", None, [
        ("period_key", "int64", None, {"hidden": 1}), ("Period", "string", ('if [is_latest_12_months] then "Year to Jun 26 (p)" else [period_label]', "CASE WHEN is_latest_12_months = 1 THEN 'Year to Jun 26 (p)' ELSE period_label END"), {"sort": "sort_order"}),
        ("Short label", "string", ('if [is_latest_12_months] then "Jun 26 (p)" else [period_label] & (if [period_key] >= 20250101 then " (p)" else "")',
                                   "CASE WHEN is_latest_12_months = 1 THEN 'Jun 26 (p)' ELSE CONCAT(period_label, CASE WHEN period_key >= 20250101 THEN ' (p)' ELSE '' END) END"), {"sort": "sort_order"}),
        ("sort_order", "int64", None, {"hidden": 1}), ("is_latest_12_months", "boolean", None, {"hidden": 1}), ("first_month", "dateTime", None, {"hidden": 1, "fmt": "yyyy-mm-dd"}),
        ("last_day", "dateTime", None, {"hidden": 1, "fmt": "yyyy-mm-dd"})]),
    "Screener": ("screener_default", ("[property_type_key] <= 4", "property_type_key <= 4"), [
        ("geography_key", "int64", None, {"hidden": 1}), ("property_type_key", "int64", None, {"hidden": 1}), ("sale_count", "int64", None, {"hidden": 1}),
        ("sample_status", "string", None, {"hidden": 1}), ("median_price_gbp", "double", None, {"hidden": 1}), ("annual_rent_gbp", "double", None, {"hidden": 1}),
        ("has_data", "int64", None, {"hidden": 1}), ("meets_growth", "int64", None, {"hidden": 1}), ("real_growth_pct", "double", None, {"hidden": 1}),
        ("stamp_duty_non_resident_gbp", "double", None, {"hidden": 1})]),
    "Area history": ("la_yield", None, [
        ("geography_key", "int64", None, {"hidden": 1}), ("period_key", "int64", None, {"hidden": 1}), ("property_type_key", "int64", None, {"hidden": 1}),
        ("sale_count", "int64", None, {"hidden": 1}), ("sample_status", "string", None, {"hidden": 1}), ("median_price_gbp", "double", None, {"hidden": 1}),
        ("annual_rent_gbp", "double", None, {"hidden": 1}), ("data_status", "string", None, {"hidden": 1})]),
    "CPIH": ("cpih_month", None, [("Month", "dateTime", MONTH, {"hidden": 1, "fmt": "mmm yyyy"}), ("cpih_index_2015_100", "double", None, {"hidden": 1}), ("year_average", "double", None, {"hidden": 1})]),
    "Exchange rate": ("fx_month", ('[currency_code] = "GBP" and [month_key] >= 20150101', "currency_code = 'GBP' AND month_key >= 20150101"), [
        ("Month", "dateTime", MONTH, {"fmt": "mmm yyyy"}), ("ngn_per_unit", "double", None, {"hidden": 1})]),
    "Naira lens": ("naira_lens", None, [
        ("geography_key", "int64", None, {"hidden": 1}), ("Naira home type", "string", (m_case("property_type_key", TYPES), sql_case("property_type_key", TYPES)), {"sort": "property_type_key"}),
        ("property_type_key", "int64", None, {"hidden": 1}), ("price_then_gbp", "double", None, {"hidden": 1}), ("price_now_gbp", "double", None, {"hidden": 1}),
        ("price_now_ngn", "double", None, {"hidden": 1}), ("price_multiple", "double", None, {"hidden": 1}), ("fx_multiple", "double", None, {"hidden": 1}),
        ("naira_multiple", "double", None, {"hidden": 1})]),
    "Naira headline": ("naira_headline", None, [
        ("ngn_per_gbp", "double", None, {"hidden": 1}), ("budget_gbp", "double", None, {"hidden": 1}), ("budget_ngn", "double", None, {"hidden": 1}),
        ("typical_naira_multiple", "double", None, {"hidden": 1}), ("typical_price_multiple", "double", None, {"hidden": 1}), ("fx_multiple", "double", None, {"hidden": 1}),
        ("label", "string", None, {"hidden": 1}), ("note", "string", None, {"hidden": 1})]),
    "Lagos card": ("lagos_card", None, [("label", "string", None, {"hidden": 1}), ("lowest_area_ngn", "double", None, {"hidden": 1}), ("middle_area_ngn", "double", None, {"hidden": 1}),
                                        ("highest_area_ngn", "double", None, {"hidden": 1})]),
    "Headline default": ("headline_default", None, [("local_authorities", "int64", None, {"hidden": 1}), ("passing", "int64", None, {"hidden": 1})]),
    "Near miss default": ("near_miss_default", None, [
        ("Rank", "int64", "miss_rank", {}), ("geography_key", "int64", None, {"hidden": 1}), ("property_type_key", "int64", None, {"hidden": 1}),
        ("Median price", "double", "median_price_gbp", {"fmt": GBP}), ("Net yield", "double", "net_yield_pct", {"fmt": PCT2}),
        ("Gap to pass", "double", "gap_to_pass_pp", {"fmt": '0.00"pp"'}), ("Real growth", "double", "real_growth_pct", {"fmt": '+0.0"%";-0.0"%"'})]),
    "Break-even default": ("break_even_default", None, [
        ("Setting", "string", (m_case("parameter_name", {k: LABELS[k] for k in ORDER[:6]}), sql_case("parameter_name", {k: LABELS[k] for k in ORDER[:6]})), {"sort": "sort"}),
        ("sort", "int64", (m_case("parameter_name", {k: i for i, k in enumerate(ORDER[:6], 1)}), sql_case("parameter_name", {k: i for i, k in enumerate(ORDER[:6], 1)})), {"hidden": 1}),
        ("parameter_name", "string", None, {"hidden": 1}), ("default_value", "double", None, {"hidden": 1}), ("first_area_value", "double", None, {"hidden": 1}),
        ("first_geography_key", "int64", None, {"hidden": 1}), ("first_property_type_key", "int64", None, {"hidden": 1}), ("fifth_area_value", "double", None, {"hidden": 1})]),
    "Default setting": ("parameter", None, [
        ("Default used", "string", (m_case("parameter_name", {k: LABELS[k] for k in ORDER} | SHORT_LABEL), sql_case("parameter_name", {k: LABELS[k] for k in ORDER} | SHORT_LABEL)), {"sort": "sort"}),
        ("sort", "int64", (m_case("parameter_name", {k: i for i, k in enumerate(ORDER, 1)}), sql_case("parameter_name", {k: i for i, k in enumerate(ORDER, 1)})), {"hidden": 1}),
        ("parameter_name", "string", None, {"hidden": 1}), ("default_value", "double", None, {"hidden": 1})]),
    "Validation check": ("validation_check", None, [
        ("Check", "string", "check_id", {"sort": "sort_order"}), ("sort_order", "int64", None, {"hidden": 1}), ("What is compared", "string", "title", {}), ("Tolerance", "string", "tolerance", {}),
        ("Status", "string", "status", {}), ("Cells", "int64", "cells", {"fmt": INT}), ("Outside", "int64", "cells_outside", {"fmt": INT})]),
    "Data as of": ("data_as_of", ('[used_for] <> "Validation only" and [used_for] <> "Tooltip only"', "used_for NOT IN ('Validation only', 'Tooltip only')"), [
        ("Dataset", "string", "dataset", {}), ("Released", "dateTime", "release_date", {"fmt": "d mmm yyyy"}), ("Downloaded", "dateTime", "pull_date", {"fmt": "d mmm yyyy"}),
        ("Shown to", "dateTime", "latest_date_shown", {"fmt": "d mmm yyyy"}), ("Used for", "string", "used_for", {})]),
}
# Disconnected what-if tables: table and slider name -> (setting, format, step, measure). Steps come from dashboard_settings.json
SLIDERS = {
    "Voids and management (%)": ("voids_management_pct", "0.00", "Set voids and management"),
    "New-let rent uplift (%)": ("rent_uplift_pct", "0.00", "Set new-let rent uplift"),
    "Net yield threshold (%)": ("net_yield_threshold_pct", "0.00", "Set net yield threshold"),
    "Flat service charge (£ a year)": ("service_charge_flat_gbp", "#,0", "Set flat service charge"),
    "Budget, purchase price (£)": ("budget_gbp", "#,0", "Set budget"),
    "Mortgage rate (%)": ("mortgage_rate_pct", "0.00", "Set mortgage rate"),
    "Loan to value (%)": ("ltv_pct", "0", "Set loan to value"),
}
QUADRANTS = [(1, "Winners"), (2, "Yield traps"), (3, "Growth plays"), (4, "Avoid")]
RELATIONSHIPS = [("Screener", "geography_key", "Local authority"), ("Screener", "property_type_key", "Home type"), ("Area history", "geography_key", "Local authority"),
                 ("Area history", "period_key", "Period"), ("Naira lens", "geography_key", "Local authority"), ("Near miss default", "geography_key", "Local authority"),
                 ("Near miss default", "property_type_key", "Home type")]

# ---------------------------------------------------------------- measures: (name, folder, format, description, DAX, hidden)
BANDS = {"low": "#D6E4F3", "near": "#6E9FD3", "clear": "#1D4F91", "falling": "#C2410C", "none": "#9AA3AF"}  # map: over 1pp short, 0.5 to 1pp, within 0.5pp or above, yield trap, no figure
STATUS = {"Pass": ("#2E7D32", "✓"), "Fail-explained": ("#475569", "◆"), "Fail-partly explained": ("#96600F", "▲"), "Fail-unexplained": ("#B42318", "✕")}  # colour and icon, always with the word
S = "'Screener'"
VARS = """VAR _kept = ( 1 + [Set new-let rent uplift] / 100 ) * ( 1 - [Set voids and management] / 100 )
VAR _charge = [Set flat service charge]
VAR _yield = [Set net yield threshold] / 100
VAR _need = [Net yield needed]
VAR _budget = [Set budget]
"""
NET = f"( {S}[annual_rent_gbp] * _kept - IF ( {S}[property_type_key] = 4, _charge, 0 ) )"
PRICE = f"{S}[median_price_gbp]"
OTHERS = f"{S}[has_data] = 1 && {PRICE} <= _budget && {S}[meets_growth] = 1"
PASS = f"{OTHERS} && {NET} - _need * {PRICE} >= -0.000001"
ONE = f"COUNTROWS ( {S} ) = 1 && MAX ( {S}[has_data] ) = 1"
AREAS = f"COUNTROWS ( DISTINCT ( SELECTCOLUMNS ( FILTER ( {S}, %s ), \"@area\", {S}[geography_key] ) ) ) + 0"
CLOSEST = VARS + f"""VAR _rows =
    ADDCOLUMNS ( FILTER ( {S}, {OTHERS} ), "@yield", DIVIDE ( {NET}, {PRICE} ) )
VAR _best = TOPN ( 1, _rows, [@yield], DESC, {S}[geography_key], ASC, {S}[property_type_key], ASC )
VAR _area = LOOKUPVALUE ( 'Local authority'[Local authority], 'Local authority'[geography_key], MAXX ( _best, {S}[geography_key] ) )
VAR _type = LOWER ( LOOKUPVALUE ( 'Home type'[Home type], 'Home type'[property_type_key], MAXX ( _best, {S}[property_type_key] ) ) )
VAR _short = _need - MAXX ( _best, [@yield] )
"""
FMT_SETTING = """SWITCH (
        TRUE (),
        ISBLANK ( _v ), "No value",
        _p IN { "budget_gbp", "service_charge_flat_gbp" }, "£" & FORMAT ( ROUNDDOWN ( _v, 0 ), "#,0" ),
        _p = "icr_required", FORMAT ( _v, "0.00" ) & " times",
        _p IN { "min_sales_shown", "min_sales_unflagged" }, FORMAT ( _v, "0" ),
        _v & "%"
    )"""
KIND = "VAR _kind = IF ( HASONEVALUE ( 'Home type'[property_type_key] ), MAX ( 'Home type'[property_type_key] ), 6 )\n"
H = "'Area history'"


def history(column: str, period: str = "") -> str:
    return f"CALCULATE ( MAX ( {H}[{column}] ), {H}[property_type_key] = _kind{period} )"


BASE = ", REMOVEFILTERS ( 'Period' ), 'Period'[period_key] = 20150101"
LATEST = ", REMOVEFILTERS ( 'Period' ), 'Period'[is_latest_12_months] = TRUE ()"
ONE_AREA = "HASONEVALUE ( 'Local authority'[geography_key] )"


def literal(v) -> str:
    return f"{v:g}" if v != int(v) else str(int(v))


def end_column(me: str, text: bool) -> str:
    """Calculated column for the deep dive chart: the name at the end of a line, or the height at which it is written. Filled for the latest period only. The millionths give two equal values an order."""
    names = ("Price", "Rent", "CPIH")
    first = lambda c: f"100 * DIVIDE ( {H}[{c}], LOOKUPVALUE ( {H}[{c}], {H}[geography_key], {H}[geography_key], {H}[property_type_key], {H}[property_type_key], {H}[period_key], 20150101 ) )"  # noqa: E731
    value = {"Price": first("median_price_gbp"), "Rent": first("annual_rent_gbp"),
             "CPIH": "VAR _from = RELATED ( 'Period'[first_month] ) VAR _to = RELATED ( 'Period'[last_day] ) RETURN AVERAGEX ( FILTER ( ALL ( 'CPIH' ), 'CPIH'[Month] >= _from && 'CPIH'[Month] <= _to ), 'CPIH'[cpih_index_2015_100] )"}
    if text:
        return f"""IF (
    RELATED ( 'Period'[is_latest_12_months] ),
    VAR _v = {value[me]}
    RETURN IF ( NOT ISBLANK ( _v ), "{me} " & FORMAT ( _v, "0" ) )
)"""
    a, b = [x for x in names if x != me]
    return f"""IF (
    RELATED ( 'Period'[is_latest_12_months] ),
    VAR _v = {value[me]}
    VAR _a = {value[a]}
    VAR _b = {value[b]}
    VAR _mine = _v - {names.index(me)} / 1000000
    VAR _p = IF ( ISBLANK ( _a ), _mine, _a - {names.index(a)} / 1000000 )
    VAR _q = IF ( ISBLANK ( _b ), _mine, _b - {names.index(b)} / 1000000 )
    VAR _top = MAX ( _mine, MAX ( _p, _q ) )
    VAR _low = MIN ( _mine, MIN ( _p, _q ) )
    VAR _three = NOT ISBLANK ( _a ) && NOT ISBLANK ( _b )
    VAR _middle = _mine + _p + _q - _top - _low
    VAR _height = MAX ( _top, 100 ) - MIN ( _low, 100 ) + 5
    VAR _under = _top - _middle < 0.3 * _height && _middle - _low > 0.2 * _height
    RETURN
        SWITCH (
            TRUE (),
            ISBLANK ( _v ), BLANK (),
            _mine = _top, IF ( _three && NOT _under, MAX ( _mine, _middle + 0.2 * _height ), _mine ),
            _mine = _low, _mine - 0.32 * _height,
            IF ( _under, _mine - 0.27 * _height, _mine )
        )
)"""


# Worked out once at refresh, because no slider moves them. table -> (name, type, DAX)
CALCULATED = {"Area history": [(f"{me.lower()}_end_{part}", kind, end_column(me, part == "label")) for me in ("Price", "Rent", "CPIH") for part, kind in (("height", "double"), ("label", "string"))],
              "Screener": [("Row", "int64", "'Screener'[geography_key] * 10 + 'Screener'[property_type_key]")]}  # Row: one number for each area and home type
MEASURES = []


def m(name, folder, fmt, desc, dax, hidden=False):
    MEASURES.append((name, folder, fmt, desc, dax, hidden))


for slider, (key, fmt, name) in SLIDERS.items():
    m(name, "1 Settings", fmt, f"Value of the slider, or the default ({literal(SETTINGS[key]['default'])}) when nothing is chosen.",
      f"CONVERT ( SELECTEDVALUE ( '{slider}'[{slider}], {literal(SETTINGS[key]['default'])} ), DOUBLE )")  # DOUBLE: the slider tables are currency, which rounds products to four decimals
m("Required cover", "1 Settings", "0.00", "Net rent must be this many times the interest. Fixed; not a slider.", literal(SETTINGS["icr_required"]["default"]))
m("Net yield needed", "1 Settings", "0.00%", "The net yield that meets both the yield and the interest cover screen.",
  "MAX ( [Set net yield threshold] / 100, [Required cover] * [Set loan to value] / 100 * [Set mortgage rate] / 100 )")
m("Settings used, costs", "1 Settings", None, "The yield settings now in force.",
  """"Settings: voids and management " & [Set voids and management] & "%, net yield " & [Set net yield threshold]
    & "%, new-let rent uplift " & [Set new-let rent uplift] & "%, flat service charge £" & FORMAT ( [Set flat service charge], "#,0" )""")
m("Settings used, loan", "1 Settings", None, "The budget and loan settings now in force.",
  """"Budget £" & FORMAT ( [Set budget], "#,0" ) & ", mortgage rate " & [Set mortgage rate] & "%, LTV " & FORMAT ( [Set loan to value], "0" ) & "%\"""")

m("Local authorities", "2 Screens", INT, "Local authorities in England & Wales.", "COUNTROWS ( ALL ( 'Local authority' ) )")
m("Authorities passing", "2 Screens", INT, "Local authorities where at least one single home type passes every screen at the chosen settings.", VARS + "RETURN\n    " + AREAS % PASS)
m("Authorities failing only on yield or cover", "2 Screens", INT, "Authorities within budget and with real growth that do not pass.",
  VARS + "RETURN\n    " + AREAS % OTHERS + " - [Authorities passing]")
m("Median price", "2 Screens", GBP, "Median sold price, 12 months to June 2026. One home type at a time.", f"IF ( COUNTROWS ( {S} ) = 1, MAX ( {PRICE} ) )")
m("Yearly rent", "2 Screens", GBP, "ONS average rent for all current tenancies, 12 months to June 2026.", f"IF ( {ONE}, MAX ( {S}[annual_rent_gbp] ) )")
m("Gross yield", "2 Screens", "0.00%", "ONS rent over median price, before any costs. No slider moves it, and it is not a screen.", "DIVIDE ( [Yearly rent], [Median price] )")
m("Net rent", "2 Screens", GBP, "Rent after uplift, voids, management and the flat service charge.", VARS + f"RETURN\n    IF ( {ONE}, SUMX ( {S}, {NET} ) )")
m("Net yield", "2 Screens", "0.00%", "Net rent over median price, at the chosen settings.", "DIVIDE ( [Net rent], [Median price] )")
m("Interest cover", "2 Screens", "0.00", "Net rent over yearly interest at the chosen mortgage rate, not a stressed rate.",
  "DIVIDE ( [Net rent], [Median price] * [Set loan to value] / 100 * [Set mortgage rate] / 100 )")
m("Interest cover result", "2 Screens", None, "Cover with pass or fail against the required cover.",
  "VAR _c = [Interest cover]\nRETURN\n    IF ( NOT ISBLANK ( _c ), FORMAT ( _c, \"0.00\" ) & IF ( _c >= [Required cover] - 0.0000001, \" pass\", \" fail\" ) )")
m("Stamp duty", "2 Screens", GBP, "For a non-resident who already owns a home. Fixed, from SQL.", f"IF ( COUNTROWS ( {S} ) = 1, MAX ( {S}[stamp_duty_non_resident_gbp] ) )")
m("Cash needed", "2 Screens", GBP, "Deposit at the chosen LTV plus non-resident stamp duty.",
  "VAR _p = [Median price]\nRETURN\n    IF ( NOT ISBLANK ( _p ), _p * ( 1 - [Set loan to value] / 100 ) + [Stamp duty] )")
m("Real growth", "2 Screens", "+0.0%;-0.0%;0.0%", "Price growth after CPIH, 2015 to the 12 months to June 2026. Fixed, from SQL.",
  f"IF ( COUNTROWS ( {S} ) = 1, DIVIDE ( MAX ( {S}[real_growth_pct] ), 100 ) )")
m("Sample", "2 Screens", None, "Sales in the period, with a warning at 100 to 199. Under 100 is hidden.",
  f"""VAR _n = MAX ( {S}[sale_count] )
RETURN
    IF (
        COUNTROWS ( {S} ) = 1,
        SWITCH ( MAX ( {S}[sample_status] ), "Shown", FORMAT ( _n, "#,0" ), "Hidden: too few sales", "Hidden (under 100)", FORMAT ( _n, "#,0" ) & " small" )
    )""")
m("Gap to pass", "2 Screens", '0.00"pp"', "Extra net yield needed to meet the yield and cover screens, in percentage points. 0 means both are met.",
  "VAR _y = [Net yield]\nRETURN\n    IF ( NOT ISBLANK ( _y ), MAX ( 0, ROUND ( 100 * ( [Net yield needed] - _y ), 6 ) ) )")
m("Gap or margin", "2 Screens", None, "Gap to pass as text. When both screens are met: how far the net yield clears the net yield needed.",
  """VAR _y = [Net yield]
VAR _gap = ROUND ( 100 * ( [Net yield needed] - _y ), 6 )
VAR _size = IF ( ROUND ( ABS ( _gap ), 2 ) = 0, "<0.01pp", FORMAT ( ABS ( _gap ), "0.00" ) & "pp" )
RETURN
    IF ( NOT ISBLANK ( _y ), IF ( _gap > 0, _size, "Clears by " & _size ) )""")
m("Result", "2 Screens", None, "Pass, or the screens that fail.",
  VARS + f"""VAR _y = [Net yield]
VAR _fails =
    IF ( MAX ( {PRICE} ) > _budget, ", price" ) & IF ( _y < _yield - 0.0000000001, ", yield" ) & IF ( [Interest cover] < [Required cover] - 0.0000001, ", cover" )
        & IF ( MAX ( {S}[meets_growth] ) = 0, ", growth" )
RETURN
    SWITCH ( TRUE (), COUNTROWS ( {S} ) <> 1, BLANK (), ISBLANK ( _y ), "No data", _fails = "", "Pass", "Fails: " & MID ( _fails, 3, 60 ) )""")
m("Shortlist rank", "2 Screens", "0", "Order by net yield among home types within budget and with real growth. 1 is closest to passing, or best.",
  VARS + f"""VAR _mine = [Net yield]
VAR _in = MAX ( {S}[meets_growth] ) = 1 && [Median price] <= _budget
VAR _rows = FILTER ( ALLSELECTED ( {S} ), {OTHERS} )
RETURN
    IF ( {ONE} && _in, COUNTROWS ( FILTER ( _rows, DIVIDE ( {NET}, {PRICE} ) > _mine + 0.0000000001 ) ) + 1 )""")
m("Shortlist order", "2 Screens", "0.00%", "Net yield of the home types within budget and with real growth, and blank for all others. Picks the 14 rows of the table first, so that its columns are worked out for those rows only.",
  VARS + f"RETURN\n    IF ( {ONE} && MAX ( {S}[meets_growth] ) = 1 && MAX ( {PRICE} ) <= _budget, DIVIDE ( SUMX ( {S}, {NET} ), MAX ( {PRICE} ) ) )")
m("Best net yield", "2 Screens", "0.00%", "Highest net yield of any single home type in the area, whatever its price or growth.",
  VARS + f"RETURN\n    MAXX ( FILTER ( {S}, {S}[has_data] = 1 ), DIVIDE ( {NET}, {PRICE} ) )")
m("Gap to net yield threshold", "2 Screens", '0.00"pp";"met by "0.00"pp"', "Threshold minus the best net yield in the area. Used to colour the map.",
  "VAR _y = [Best net yield]\nRETURN\n    IF ( NOT ISBLANK ( _y ), [Set net yield threshold] - 100 * _y )")
m("Best home type", "2 Screens", None, "Home type with the highest net yield in the area, and the result of its screens.",
  VARS + f"""VAR _best = TOPN ( 1, FILTER ( {S}, {S}[has_data] = 1 ), DIVIDE ( {NET}, {PRICE} ), DESC, {S}[property_type_key], ASC )
VAR _t = MAXX ( _best, {S}[property_type_key] )
RETURN
    IF ( NOT ISBLANK ( _t ), LOOKUPVALUE ( 'Home type'[Home type], 'Home type'[property_type_key], _t ) & ". " & CALCULATE ( [Result], 'Home type'[property_type_key] = _t ) )""")
m("Closest gap", "2 Screens", '0.00"pp"', "Gap to pass of the closest home type that meets every other screen.", CLOSEST + "RETURN\n    IF ( NOT ISEMPTY ( _best ), MAX ( 0, ROUND ( 100 * _short, 6 ) ) )")
m("Gap or margin card", "2 Screens", None, "Closest gap, or the best margin when an area passes.",
  CLOSEST + "RETURN\n    IF ( ISEMPTY ( _best ), \"None\", IF ( [Authorities passing] > 0, \"+\" & FORMAT ( - 100 * _short, \"0.00\" ), FORMAT ( 100 * _short, \"0.00\" ) ) & \"pp\" )")
m("Gap or margin card title", "2 Screens", None, "Name of the card.", "IF ( [Authorities passing] > 0, \"Best margin\", \"Closest gap\" )")
m("Map colour", "4 Answer", None, "Colour band of the gap between the threshold and the best net yield in the area. Orange: a yield trap, where the threshold is met but real prices fell. Same values as the legend on the Answer page.",
  VARS + f"""VAR _y = [Best net yield]
VAR _best = TOPN ( 1, FILTER ( {S}, {S}[has_data] = 1 ), DIVIDE ( {NET}, {PRICE} ), DESC, {S}[property_type_key], ASC )
RETURN
    SWITCH ( TRUE (), ISBLANK ( _y ), "{BANDS['none']}", _y >= _yield - 0.0000000001 && MAXX ( _best, {S}[meets_growth] ) = 0, "{BANDS['falling']}", _y >= _yield - 0.0000000001, "{BANDS['clear']}",
        _y >= _yield - 0.0050000001, "{BANDS['clear']}", _y >= _yield - 0.0100000001, "{BANDS['near']}", "{BANDS['low']}" )""")
m("Screener title", "2 Screens", None, "Finding for the Screener page.",
  CLOSEST + """VAR _n = [Authorities passing]
RETURN
    SWITCH (
        TRUE (),
        ISEMPTY ( _best ), "No home type at these settings is both within budget and growing faster than inflation",
        _n = 0, "No local authority passes at these settings. Closest: " & _area & " " & _type & ", " & FORMAT ( 100 * _short, "0.00" ) & "pp short of the net yield needed",
        _n & " of " & [Local authorities] & IF ( _n = 1, " local authorities passes", " local authorities pass" ) & " at these settings, led by " & _area & " " & _type
    )""")

QUAD = "SWITCH ( TRUE (), ISBLANK ( _y ) || ISBLANK ( _g ), 0, _y >= _t && _g > 0, 1, _y >= _t, 2, _g > 0, 3, 4 )"
QV = "VAR _t = [Set net yield threshold] / 100 - 0.0000000001\n"
for axis, base in (("Net yield, plotted", "Net yield"), ("Real growth, plotted", "Real growth")):
    m(axis, "3 Trade-offs", "0.00%" if "yield" in axis else "+0.0%;-0.0%;0.0%", f"{base}, only for areas in the quadrant shown.",
      QV + f"VAR _y = [Net yield]\nVAR _g = [Real growth]\nRETURN\n    IF ( {QUAD} = SELECTEDVALUE ( 'Quadrant'[order] ), [{base}] )")
m("Area label", "3 Trade-offs", None, "The area's name if it is worth a label: a yield trap (the 10 highest), one of the 8 highest yields, or Westminster, Salford or Middlesbrough. Otherwise blank.",
  VARS + f"""VAR _y = IF ( {ONE}, DIVIDE ( SUMX ( {S}, {NET} ), MAX ( {PRICE} ) ) )
VAR _g = MAX ( {S}[real_growth_pct] )
VAR _area = SELECTEDVALUE ( 'Local authority'[Local authority] )
VAR _all =
    SELECTCOLUMNS (
        FILTER ( ALLSELECTED ( {S} ), {S}[has_data] = 1 && NOT ISBLANK ( {S}[real_growth_pct] ) ),
        "@yield", DIVIDE ( {NET}, {PRICE} ), "@grows", {S}[meets_growth]
    )
VAR _top = MINX ( TOPN ( 8, _all, [@yield], DESC ), [@yield] )
VAR _top_traps = MINX ( TOPN ( 10, FILTER ( _all, [@grows] = 0 ), [@yield], DESC ), [@yield] )
VAR _is_trap = _y >= _yield - 0.0000000001 && _g <= 0
RETURN
    IF (
        NOT ISBLANK ( _y ) && NOT ISBLANK ( _g )
            && ( _y >= _top - 0.0000000001 || ( _is_trap && _y >= _top_traps - 0.0000000001 ) || _area IN {{ "Westminster", "Salford", "Middlesbrough" }} ),
        _area
    )""")
m("Net yield, labelled", "3 Trade-offs", "0.00%", "Where a name sits, left to right. Names of yield traps start to the right of their dot, so that they do not cover each other. Other names keep clear of the threshold line.",
  "VAR _name = [Area label]\nVAR _y = [Net yield]\nVAR _line = [Set net yield threshold] / 100\nVAR _half = 0.0018 + 0.00044 * LEN ( _name )\nRETURN\n    IF ( NOT ISBLANK ( _name ), IF ( _y >= _line - 0.0000000001, IF ( [Real growth] <= 0, _y + _half, MAX ( _y, _line + _half ) ), MIN ( _y, _line - _half ) ) )")
m("Real growth, labelled", "3 Trade-offs", "+0.0%;-0.0%;0.0%", "Where a name sits, up and down. Names of yield traps are level with their dot, and names in the Avoid corner sit a little lower.",
  "VAR _g = [Real growth]\nRETURN\n    IF ( NOT ISBLANK ( [Area label] ), _g + SWITCH ( TRUE (), _g > 0, 0, [Net yield] >= [Set net yield threshold] / 100 - 0.0000000001, 0.027, -0.02 ) )")
m("Threshold line", "3 Trade-offs", "0.00%", "Position of the vertical line.", "[Set net yield threshold] / 100")
COUNTQ = VARS + f"""VAR _rows = FILTER ( {S}, {S}[has_data] = 1 && NOT ISBLANK ( {S}[real_growth_pct] ) )
VAR _met = FILTER ( _rows, {NET} - _yield * {PRICE} >= -0.000001 )
"""
for order, name in QUADRANTS:
    src = "_met" if order < 3 else "EXCEPT ( _rows, _met )"
    grow = "= 1" if order in (1, 3) else "= 0"
    m(f"{name} count", "3 Trade-offs", None, f"Label and number of areas in the {name} quadrant.",
      COUNTQ + f"RETURN\n    \"{name}: \" & ( COUNTROWS ( FILTER ( {src}, {S}[meets_growth] {grow} ) ) + 0 )")
m("Trade-offs title", "3 Trade-offs", None, "Finding for the Trade-offs page.",
  COUNTQ + f"""VAR _win = COUNTROWS ( FILTER ( _met, {S}[meets_growth] = 1 ) ) + 0
VAR _trap = COUNTROWS ( FILTER ( _met, {S}[meets_growth] = 0 ) ) + 0
VAR _grow = COUNTROWS ( FILTER ( EXCEPT ( _rows, _met ), {S}[meets_growth] = 1 ) ) + 0
VAR _type = LOWER ( SELECTEDVALUE ( 'Home type'[Home type], "home type" ) )
RETURN
    IF ( _win = 0, "No " & _type & " market combines", _win & " " & _type & IF ( _win = 1, " market combines", " markets combine" ) )
        & " a " & [Set net yield threshold] & "% net yield with real price growth. " & _grow & IF ( _grow = 1, " grows", " grow" ) & " without the yield, and "
        & _trap & IF ( _trap = 1, " has", " have" ) & " the yield but falling real prices\"""")

m("Areas passing at the defaults", "4 Answer", "0", "From SQL (pbi.headline_default). Does not move with the sliders.", "MAX ( 'Headline default'[passing] )")
m("Headline", "4 Answer", None, "The headline sentence, built from the default settings and the SQL near-miss list.",
  """VAR _yield = LOOKUPVALUE ( 'Default setting'[default_value], 'Default setting'[parameter_name], "net_yield_threshold_pct" )
VAR _first = CALCULATETABLE ( 'Near miss default', ALL ( 'Near miss default' ), 'Near miss default'[Rank] = 1 )
VAR _area = LOOKUPVALUE ( 'Local authority'[Local authority], 'Local authority'[geography_key], MAXX ( _first, 'Near miss default'[geography_key] ) )
VAR _type = LOWER ( LOOKUPVALUE ( 'Home type'[Home type], 'Home type'[property_type_key], MAXX ( _first, 'Near miss default'[property_type_key] ) ) )
RETURN
    IF (
        [Areas passing at the defaults] = 0,
        "On realistic costs, no median-priced home pairs a " & _yield & "% net yield with real price growth. " & [Local authorities] & " local authorities, 2015 to Jun 2026. Four North East areas clear 6% but lost value in real terms. The closest with real growth is " & _area & " " & _type
            & " at " & FORMAT ( MAXX ( _first, 'Near miss default'[Net yield] ), "0.00" ) & "%. Buying below the median brings back 2 to 34 areas. Use the Screener sliders to test each assumption.",
        "On realistic costs, " & [Areas passing at the defaults] & " areas pass every screen. " & [Local authorities] & " local authorities, 2015 to Jun 2026."
    )""")
m("Default value", "4 Answer", None, "Default setting as text.",
  "VAR _p = SELECTEDVALUE ( 'Default setting'[parameter_name] )\nVAR _v = SELECTEDVALUE ( 'Default setting'[default_value] )\nRETURN\n    " + FMT_SETTING)
for name, column in (("Default", "default_value"), ("First area passes at", "first_area_value"), ("Five areas pass at", "fifth_area_value")):
    fmt = FMT_SETTING if "Five" not in name else FMT_SETTING.replace('"No value"', '"-"')
    m(name, "4 Answer", None, "Break-even value from SQL (pbi.break_even_default), as text.",
      f"VAR _p = SELECTEDVALUE ( 'Break-even default'[parameter_name] )\nVAR _v = SELECTEDVALUE ( 'Break-even default'[{column}] )\nRETURN\n    {fmt}")
m("Which area", "4 Answer", None, "The first area to pass.",
  """VAR _a = SELECTEDVALUE ( 'Break-even default'[first_geography_key] )
VAR _t = SELECTEDVALUE ( 'Break-even default'[first_property_type_key] )
RETURN
    IF (
        ISBLANK ( _a ), "-",
        LOOKUPVALUE ( 'Local authority'[Local authority], 'Local authority'[geography_key], _a ) & ", " & SUBSTITUTE ( LOWER ( LOOKUPVALUE ( 'Home type'[Home type], 'Home type'[property_type_key], _t ) ), " or maisonette", "" )
    )""")

X = '0.00"×"'
TYPICAL = """VAR _kind = SELECTEDVALUE ( 'Naira lens'[property_type_key], 6 )
RETURN
    MEDIANX ( FILTER ( 'Naira lens', 'Naira lens'[property_type_key] = _kind && NOT ISBLANK ( 'Naira lens'[naira_multiple] ) ), 'Naira lens'[%s] )"""
m("Typical naira multiple", "5 Naira", '0.0"×"', "Typical (middle) area of the selection, bought June 2015, valued June 2026. All home types unless one is chosen.", TYPICAL % "naira_multiple")
m("Exchange-rate multiple", "5 Naira", X, "Naira per pound, June 2026 over June 2015.", "MAX ( 'Naira headline'[fx_multiple] )")
m("Typical price multiple in pounds", "5 Naira", X, "Typical (middle) area of the selection, median price in pounds.", TYPICAL % "price_multiple")
for name, base, fmt in (("Total in naira, shown", "Typical naira multiple", "0.0"), ("Price in pounds, shown", "Typical price multiple in pounds", "0.00")):
    m(name, "5 Naira", None, f"{base} as text.", f"IF ( ISBLANK ( [{base}] ), \"No figure\", FORMAT ( [{base}], \"{fmt}\" ) & \"×\" )")
m("Budget in naira", "5 Naira", None, "Default budget at the June 2026 CBN monthly median rate.",
  "\"₦\" & FORMAT ( DIVIDE ( MAX ( 'Naira headline'[budget_ngn] ), 1000000 ), \"#,0\" ) & \"m\"")
m("Naira title", "5 Naira", None, "Finding for the Naira page.",
  """VAR _kind = SELECTEDVALUE ( 'Naira lens'[property_type_key], 6 )
VAR _home = SWITCH ( _kind, 1, "detached home", 2, "semi-detached home", 3, "terraced home", 4, "flat", "home" )
VAR _place = SWITCH ( TRUE (), HASONEVALUE ( 'Local authority'[Local authority] ), " in " & VALUES ( 'Local authority'[Local authority] ), HASONEVALUE ( 'Local authority'[Region] ), " in " & VALUES ( 'Local authority'[Region] ) )
RETURN
    IF (
        ISBLANK ( [Typical naira multiple] ), "Too few sales to compare 2015 with 2026 for this selection",
        "In naira, a typical " & _home & _place & " bought in June 2015 is worth " & FORMAT ( [Typical naira multiple], "0.0" ) & "× as much, of which " & FORMAT ( [Exchange-rate multiple], "0.00" )
            & "× is the exchange rate alone. " & MAX ( 'Naira headline'[label] )
    )""")
m("Naira per pound", "5 Naira", "#,0", "CBN official rate, monthly median.", "AVERAGE ( 'Exchange rate'[ngn_per_unit] )")
NL = "'Naira lens'"
for name, column, fmt in (("Price in 2015", "price_then_gbp", GBP), ("Price in Jun 2026", "price_now_gbp", GBP), ("Price multiple", "price_multiple", X),
                          ("Exchange multiple", "fx_multiple", X), ("Naira multiple", "naira_multiple", X)):
    m(name, "5 Naira", fmt, "One area and home type. From SQL.", f"IF ( COUNTROWS ( {NL} ) = 1 && NOT ISBLANK ( MAX ( {NL}[naira_multiple] ) ), MAX ( {NL}[{column}] ) )")
m("Value now (₦m)", "5 Naira", '"₦"#,0"m"', "June 2026 value in millions of naira.", f"IF ( COUNTROWS ( {NL} ) = 1 && NOT ISBLANK ( MAX ( {NL}[naira_multiple] ) ), DIVIDE ( MAX ( {NL}[price_now_ngn] ), 1000000 ) )")
m("Naira rank", "5 Naira", "0", "Order by naira multiple within the current selection.",
  f"""VAR _mine = [Naira multiple]
RETURN
    IF ( NOT ISBLANK ( _mine ), COUNTROWS ( FILTER ( ALLSELECTED ( {NL} ), {NL}[naira_multiple] > _mine ) ) + 1 )""")
m("Lagos note", "5 Naira", None, "The only Lagos figures in the report.",
  """"Lagos asking prices range ₦" & FORMAT ( MAX ( 'Lagos card'[lowest_area_ngn] ) / 1000000, "#,0" ) & "m to ₦" & FORMAT ( MAX ( 'Lagos card'[highest_area_ngn] ) / 1000000, "#,0" )
    & "m. Not comparable with sold prices.\"""")

m("Deep dive title", "6 Deep dive", None, "Finding for the drillthrough page.",
  KIND + f"""VAR _area = SELECTEDVALUE ( 'Local authority'[Local authority] )
VAR _type = IF ( _kind = 6, "all home types", LOWER ( SELECTEDVALUE ( 'Home type'[Home type] ) ) )
VAR _g = DIVIDE ( [Area price index, latest], [Area CPIH index, latest] ) - 1
RETURN
    IF (
        ISBLANK ( _area ), [Deep dive message],
        _area & ", " & _type & ": "
            & IF ( ISBLANK ( _g ), "too few sales to compare 2015 with today", "real prices are " & IF ( _g >= 0, "up ", "down " ) & FORMAT ( ABS ( _g ), "0.0%" ) & " since 2015" )
            & IF ( _kind <> 6, " (" & [Result] & ")" )
    )""")
m("Area price", "6 Deep dive", GBP, "Median sold price for the period.", KIND + f"RETURN\n    IF ( {ONE_AREA}, {history('median_price_gbp')} )")
m("Area rent", "6 Deep dive", GBP, "Yearly rent for the period.", KIND + f"RETURN\n    IF ( {ONE_AREA}, {history('annual_rent_gbp')} )")
m("Area sales", "6 Deep dive", INT, "Registered category A sales in the period.", KIND + f"RETURN\n    IF ( {ONE_AREA}, {history('sale_count')} )")
m("Area status", "6 Deep dive", None, "Settled or Provisional, with the sample flag.",
  KIND + f"""VAR _s = {history('sample_status')}
RETURN
    IF ( {ONE_AREA}, {history('data_status')} & SWITCH ( _s, "Shown", "", "Hidden: too few sales", ", hidden", ", small sample" ) )""")
m("Area price, latest", "6 Deep dive", GBP, "Median sold price, 12 months to June 2026.", KIND + f"RETURN\n    IF ( {ONE_AREA}, {history('median_price_gbp', LATEST)} )")
m("Area rent, latest", "6 Deep dive", GBP, "Yearly rent, 12 months to June 2026.", KIND + f"RETURN\n    IF ( {ONE_AREA}, {history('annual_rent_gbp', LATEST)} )")
m("Price index", "6 Deep dive", "0", "Median price, 2015 = 100.", KIND + f"RETURN\n    100 * DIVIDE ( [Area price], IF ( {ONE_AREA}, {history('median_price_gbp', BASE)} ) )")
m("Rent index", "6 Deep dive", "0", "Yearly rent, 2015 = 100.", KIND + f"RETURN\n    100 * DIVIDE ( [Area rent], IF ( {ONE_AREA}, {history('annual_rent_gbp', BASE)} ) )")
m("CPIH index", "6 Deep dive", "0", "Average CPIH: ONS yearly average, or the mean of the latest 12 months. 2015 = 100.",
  f"""VAR _from = MIN ( 'Period'[first_month] )
VAR _to = MAX ( 'Period'[last_day] )
RETURN
    IF (
        {ONE_AREA} && HASONEVALUE ( 'Period'[period_key] ),
        CALCULATE (
            IF ( SELECTEDVALUE ( 'Period'[is_latest_12_months] ), AVERAGE ( 'CPIH'[cpih_index_2015_100] ), MAX ( 'CPIH'[year_average] ) ),
            'CPIH'[Month] >= _from, 'CPIH'[Month] <= _to
        )
    )""")
m("Area price index, latest", "6 Deep dive", "0.0", "Price index, 12 months to June 2026.", "CALCULATE ( [Price index]" + LATEST + " )", True)
m("Area CPIH index, latest", "6 Deep dive", "0.0", "CPIH index, 12 months to June 2026.", "CALCULATE ( [CPIH index]" + LATEST + " )", True)
for me in ("Price", "Rent", "CPIH"):
    m(f"{me} end label", "6 Deep dive", None, f"Name and value of the {me} line at its last point. Worked out at refresh.", KIND + f"RETURN\n    IF ( {ONE_AREA}, {history(me.lower() + '_end_label')} )")
    m(f"{me}, latest", "6 Deep dive", ("dynamic", f'"""" & [{me} end label] & """"'), f"Only sets the height of the {me} label at the last point: the lowest name goes below its line, and the others move apart when two lines end close together, so that no name is left out. Shown as the name and the index itself. Worked out at refresh.",
      KIND + f"RETURN\n    IF ( {ONE_AREA}, {history(me.lower() + '_end_height')} )")
m("Sales bar colour", "6 Deep dive", None, "Lighter bars for provisional periods.", "IF ( MAX ( 'Period'[period_key] ) >= 20250101, \"#A9C1E0\", \"#1D4F91\" )")


def one_type(name, desc, value):
    """Text for a figure that needs one area and one home type."""
    m(name, "6 Deep dive", None, desc, f"IF ( {ONE_AREA}, IF ( HASONEVALUE ( 'Home type'[property_type_key] ), {value}, \"-\" ), \"\" )")


one_type("Area net yield", "Net yield at the chosen settings.", 'IF ( ISBLANK ( [Net yield] ), "No data", FORMAT ( [Net yield], "0.00%" ) )')
one_type("Area cash needed", "Deposit plus stamp duty.", 'IF ( ISBLANK ( [Cash needed] ), "No data", "£" & FORMAT ( [Cash needed], "#,0" ) )')
for name, base in (("Area price, shown", "Area price, latest"), ("Area rent, shown", "Area rent, latest")):
    m(name, "6 Deep dive", None, f"{base}, as text. Empty when no area is chosen.", f'IF ( {ONE_AREA}, IF ( ISBLANK ( [{base}] ), "No data", "£" & FORMAT ( [{base}], "#,0" ) ), "" )')
for name in ("Median price", "Yearly rent", "Net yield", "Cash needed"):
    m(f"{name} heading", "6 Deep dive", None, "Card heading. A space when no area is chosen: without a text the card would show the name of the measure.", f'IF ( {ONE_AREA}, "{name}"' + (""" & IF ( NOT HASONEVALUE ( 'Home type'[property_type_key] ), " (needs one home type)" )""" if name in ("Net yield", "Cash needed") else "") + ', " " )')
m("Deep dive message", "6 Deep dive", None, "Shown when the page is opened without an area.", f'IF ( NOT {ONE_AREA}, "Open from the Screener: right-click an area, then Drill through" )')
m("Deep dive box", "6 Deep dive", None, "Box colour. See-through when no area is chosen.", f'IF ( {ONE_AREA}, "#FFFFFF", "#FFFFFF00" )')
m("Deep dive line", "6 Deep dive", None, "Box border colour. The page colour when no area is chosen.", f'IF ( {ONE_AREA}, "#E3E7ED", "#F3F5F8" )')
m("History row", "6 Deep dive", None, "Settled or Provisional, with the sample flag. A space when no area is chosen: a table with no rows ignores the colour rules that hide it.", f'IF ( {ONE_AREA}, [Area status], " " )')
m("Deep dive text", "6 Deep dive", None, "Table text colour. The page colour when no area is chosen.", f'IF ( {ONE_AREA}, "#1A2433", "#F3F5F8" )')
m("Deep dive grid", "6 Deep dive", None, "Table row line colour. The page colour when no area is chosen.", f'IF ( {ONE_AREA}, "#E8ECF1", "#F3F5F8" )')
m("Index base line", "6 Deep dive", "0", "The dashed line at 100. Nothing when no area is chosen.", f"IF ( {ONE_AREA}, 100 )")
m("Deep dive shadow", "6 Deep dive", None, "Box shadow colour. The page colour when no area is chosen.", f'IF ( {ONE_AREA}, "#0F1E33", "#F3F5F8" )')
m("Deep dive header", "6 Deep dive", None, "Table header colour. The page colour when no area is chosen.", f'IF ( {ONE_AREA}, "#3F4A5A", "#F3F5F8" )')
for name, text in (("Index title", '"Price, rent and inflation, 2015 = 100"'), ("Sales title", '"Registered sales"'), ("Sales subtitle", '"The last column is 12 months, not a year, and overlaps 2025. (p) = provisional, still filling up"'),
                   ("Deep dive subtitle", '"Median prices, 12 months to June 2026 against 2015, after CPIH inflation"'),
                   ("History title", '"Every period, with its flags"'),
                   ("Index subtitle", 'IF ( ISBLANK ( [Area price index, latest] ), "Price hidden: too few sales. ", "" ) & "Price above CPIH means real growth"')):
    m(name, "6 Deep dive", None, "Text shown only when an area is chosen.", f"IF ( {ONE_AREA}, {text} )")
m("Area panel", "6 Deep dive", None, "The whole left panel in one text, so that the page has one visual there. The lines about the area are left out when none is chosen.",
  f"""VAR _nl = UNICHAR ( 10 )
VAR _area = {ONE_AREA}
VAR _type = SELECTEDVALUE ( 'Home type'[Home type] )
VAR _y = IF ( _area && NOT ISBLANK ( _type ), [Net yield] )
VAR _need = [Net yield needed]
VAR _gap = ROUND ( 100 * ( _need - _y ), 6 )
VAR _size = IF ( ROUND ( ABS ( _gap ), 2 ) = 0, "<0.01pp", FORMAT ( ABS ( _gap ), "0.00" ) & "pp" )
VAR _cover = DIVIDE ( _y, [Set loan to value] / 100 * [Set mortgage rate] / 100 )
VAR _home = IF ( _area, "Home type: " & COALESCE ( _type, "all types" ) & _nl & "Region: " & SELECTEDVALUE ( 'Local authority'[Region] ) & _nl & _nl )
VAR _figures =
    IF (
        NOT ISBLANK ( _y ),
        "Net yield needed: " & FORMAT ( _need, "0.00%" ) & _nl & IF ( _gap > 0, "Gap to pass: ", "Clears by " ) & _size & _nl
            & "Interest cover: " & FORMAT ( _cover, "0.00" ) & IF ( _cover >= [Required cover] - 0.0000001, " pass", " fail" ) & _nl
            & "Stamp duty, non-resident: £" & FORMAT ( [Stamp duty], "#,0" ) & _nl & _nl
    )
RETURN
    _home & _figures & [Settings used, costs] & "." & _nl & [Settings used, loan] & "." & _nl & _nl
        & "Prices are hidden under 100 sales, and flagged at 100 to 199." & _nl
        & "Rent is the ONS average for all current tenancies, not new lets." & _nl
        & "Stamp duty and cash are for a non-resident who already owns a home.\"""")

for key in ("min_sales_shown", "min_sales_unflagged"):
    m(LABELS[key], "7 Trust", None, "Sample setting, from SQL.", f"\"{LABELS[key]}: \" & LOOKUPVALUE ( 'Default setting'[default_value], 'Default setting'[parameter_name], \"{key}\" )")
m("Trust title", "7 Trust", None, "Finding for the Trust page.",
  """VAR _all = COUNTROWS ( 'Validation check' )
VAR _pass = COUNTROWS ( FILTER ( 'Validation check', 'Validation check'[Status] = "Pass" ) ) + 0
VAR _open = COUNTROWS ( FILTER ( 'Validation check', 'Validation check'[Status] = "Fail-unexplained" ) ) + 0
RETURN
    "All " & _all & " checks run. " & _pass & " pass, " & ( _all - _pass - _open ) & " fail for a known or partly known reason, " & _open & " still open\"""")
PICK = "SWITCH ( SELECTEDVALUE ( 'Validation check'[Status] ), " + ", ".join(f'"{k}", "%s"' for k in STATUS) + " )"
m("Status colour", "7 Trust", None, "Text colour of a status. The words carry the meaning too.", PICK % tuple(c for c, _ in STATUS.values()))
m("Status, shown", "7 Trust", None, "Icon and word.", PICK % tuple(f"{icon} {k}" for k, (_, icon) in STATUS.items()))
m("Outside, shown", "7 Trust", None, "Cells outside the limit, out of all cells compared.",
  "FORMAT ( MAX ( 'Validation check'[Outside] ), \"#,0\" ) & \" of \" & FORMAT ( MAX ( 'Validation check'[Cells] ), \"#,0\" )")
for status in STATUS:
    m(f"Checks: {status}", "7 Trust", "0", f"Number of checks with the status {status}.", f"COUNTROWS ( FILTER ( ALL ( 'Validation check' ), 'Validation check'[Status] = \"{status}\" ) ) + 0")
m("Data as of", "7 Trust", None, "Footer text.",
  """"Data as of " & FORMAT ( MAXX ( ALL ( 'Period' ), 'Period'[last_day] ), "d mmm yyyy" ) & "  ·  Median sold prices: HM Land Registry  ·  Average rents of all current tenancies: ONS  ·  Not investment, tax or mortgage advice\"""")

# Headlines are shown on two lines: the finding, then the detail. The full sentences stay in the measures above and are the ones that are tested.
for name, folder in (("Screener title", "2 Screens"), ("Trade-offs title", "3 Trade-offs"), ("Naira title", "5 Naira")):
    cut = f"""VAR _t = SUBSTITUTE ( [{name}], "St. ", "St.~" )
VAR _stop = SEARCH ( ". ", _t, 1, 0 )
VAR _at = IF ( _stop > 125 || _stop = 0, SEARCH ( ", of which ", _t, 1, _stop ), _stop )
"""
    m(f"{name}, line 1", folder, None, f"First part of {name}.", cut + 'RETURN\n    SUBSTITUTE ( IF ( _at = 0, _t, LEFT ( _t, _at - 1 ) ), "St.~", "St. " )')
    m(f"{name}, line 2", folder, None, f"The rest of {name}.", cut + 'VAR _rest = MID ( _t, _at + 2, 300 )\nRETURN\n    IF ( _at > 0, SUBSTITUTE ( UPPER ( LEFT ( _rest, 1 ) ) & MID ( _rest, 2, 300 ), "St.~", "St. " ) )')
m("Headline, line 1", "4 Answer", None, "The finding: the first sentence of the headline.", 'VAR _t = [Headline]\nRETURN\n    LEFT ( _t, SEARCH ( ". ", _t ) - 1 )')
m("Headline, line 2", "4 Answer", None, "The rest of the headline.", 'VAR _t = [Headline]\nRETURN\n    MID ( _t, SEARCH ( ". ", _t ) + 2, 400 )')

# Answer: the bar chart of near misses, and the names on the map
m("Near miss yield", "4 Answer", "0.00%", "Net yield of a near miss at the defaults. From SQL.", "DIVIDE ( MAX ( 'Near miss default'[Net yield] ), 100 )")
m("Near miss label", "4 Answer", None, "Net yield and gap, as a bar label.",
  "FORMAT ( MAX ( 'Near miss default'[Net yield] ), \"0.00\" ) & \"%, \" & FORMAT ( MAX ( 'Near miss default'[Gap to pass] ), \"0.00\" ) & \"pp short\"")
m("Default threshold", "4 Answer", "0%", "Net yield threshold at the defaults.", "LOOKUPVALUE ( 'Default setting'[default_value], 'Default setting'[parameter_name], \"net_yield_threshold_pct\" ) / 100")
m("Yield trap names", "4 Answer", None, "The areas in orange on the map.",
  f"""VAR _rows = FILTER ( ALL ( 'Local authority'[Local authority] ), [Map colour] = "{BANDS['falling']}" )
RETURN
    "Yield traps: " & CONCATENATEX ( _rows, 'Local authority'[Local authority], ", ", 'Local authority'[Local authority], ASC )""")

# Screener: icons
m("Result, shown", "2 Screens", None, "Result with an icon.", "VAR _r = [Result]\nRETURN\n    SWITCH ( TRUE (), ISBLANK ( _r ), BLANK (), _r = \"Pass\", \"✓ Pass\", _r = \"No data\", _r, \"✕ \" & _r )")
SHORT = """VAR _y = [Net yield]
VAR _low_yield = _y < [Set net yield threshold] / 100 - 0.0000000001
VAR _low_cover = _y < [Required cover] * [Set loan to value] / 100 * [Set mortgage rate] / 100 - 0.0000000001
RETURN
    """
m("Shortlist result", "2 Screens", None, "Result with an icon, for the shortlist only. Its rows are within budget and growing, so only yield and cover can fail. The same as Result, and faster.",
  SHORT + 'IF ( NOT ISBLANK ( _y ), SWITCH ( TRUE (), _low_yield && _low_cover, "✕ Fails: yield, cover", _low_yield, "✕ Fails: yield", _low_cover, "✕ Fails: cover", "✓ Pass" ) )')
m("Shortlist colour", "2 Screens", None, "Text colour of the shortlist result.", SHORT + f"IF ( _low_yield || _low_cover, \"{STATUS['Fail-explained'][0]}\", \"{STATUS['Pass'][0]}\" )")

# Trade-offs: the ranked bar
m("Short of the winners box", "3 Trade-offs", '0.00"pp"', "Percentage points short on net yield plus percentage points short on real growth. Blank for winners.",
  VARS + f"""VAR _g = MAX ( {S}[real_growth_pct] )
RETURN
    IF (
        {ONE} && NOT ISBLANK ( _g ),
        VAR _short = 100 * MAX ( 0, _yield - DIVIDE ( SUMX ( {S}, {NET} ), MAX ( {PRICE} ) ) ) + MAX ( 0, - _g )
        RETURN IF ( _short > 0.0000001, _short )
    )""")
m("Winners box rank", "3 Trade-offs", "0", "Order by distance to the winners box, out of the areas within budget. 1 is nearest.",
  VARS + f"""VAR _mine = [Short of the winners box]
VAR _rows =
    ADDCOLUMNS (
        FILTER ( ALLSELECTED ( {S} ), {S}[has_data] = 1 && {PRICE} <= _budget && NOT ISBLANK ( {S}[real_growth_pct] ) ),
        "@short", 100 * MAX ( 0, _yield - DIVIDE ( {NET}, {PRICE} ) ) + MAX ( 0, - {S}[real_growth_pct] )
    )
RETURN
    IF ( NOT ISBLANK ( _mine ) && MAX ( {PRICE} ) <= _budget, COUNTROWS ( FILTER ( _rows, [@short] > 0.0000001 && [@short] < _mine - 0.0000001 ) ) + 1 )""")
NEAREST = VARS + f"""VAR _rows =
    ADDCOLUMNS (
        FILTER ( ALLSELECTED ( {S} ), {S}[has_data] = 1 && {PRICE} <= _budget && NOT ISBLANK ( {S}[real_growth_pct] ) ),
        "@short", 100 * MAX ( 0, _yield - DIVIDE ( {NET}, {PRICE} ) ) + MAX ( 0, - {S}[real_growth_pct] )
    )
VAR _last = MAXX ( TOPN ( 8, FILTER ( _rows, [@short] > 0.0000001 ), [@short], ASC ), [@short] )
"""
m("Nearest order", "3 Trade-offs", '0.00"pp"', "Distance to the winners box, for areas within budget only. Picks the eight bars first, so that their labels and colours are worked out for those eight only.",
  f"IF ( MAX ( {PRICE} ) <= [Set budget], [Short of the winners box] )")
m("Winners bar end", "3 Trade-offs", "0.00", "End of the axis of the ranked bars. Leaves room for the labels.", NEAREST + "RETURN\n    5 * _last")
m("Winners bar label", "3 Trade-offs", None, "Name and distance, written after the bar. A long name is cut, and the pop-up shows it in full.",
  '''VAR _name = SELECTEDVALUE ( 'Local authority'[Local authority] )
RETURN
    IF ( LEN ( _name ) > 24, LEFT ( _name, 21 ) & "...", _name ) & ", " & FORMAT ( [Short of the winners box], "0.00" ) & "pp"''')
m("Winners bar colour", "3 Trade-offs", None, "Orange for a yield trap.",
  VARS + f"RETURN\n    IF ( {ONE}, IF ( DIVIDE ( SUMX ( {S}, {NET} ), MAX ( {PRICE} ) ) >= _yield - 0.0000000001, \"{BANDS['falling']}\", \"#1D4F91\" ) )")

# Tooltip page: one area, and its home type or the one with the best net yield
TIP = VARS + f"""VAR _t = IF ( COUNTROWS ( {S} ) = 1, MAX ( {S}[property_type_key] ), MAXX ( TOPN ( 1, FILTER ( {S}, {S}[has_data] = 1 ), DIVIDE ( {NET}, {PRICE} ), DESC, {S}[property_type_key], ASC ), {S}[property_type_key] ) )
VAR _v = CALCULATE ( [%s], 'Home type'[property_type_key] = _t )
RETURN
    IF ( ISBLANK ( _t ) || ISBLANK ( _v ), "No figure", %s )"""
m("Tip area", "8 Tooltip", None, "Area under the pointer.", "SELECTEDVALUE ( 'Local authority'[Local authority], \"Several areas\" )")
for name, base, shown in (("Tip home type", "Median price", "LOOKUPVALUE ( 'Home type'[Home type], 'Home type'[property_type_key], _t )"), ("Tip price", "Median price", 'FORMAT ( _v, "£#,0" )'),
                          ("Tip gross yield", "Gross yield", 'FORMAT ( _v, "0.00%" )'),
                          ("Tip net yield", "Net yield", 'FORMAT ( _v, "0.00%" )'), ("Tip real growth", "Real growth", 'IF ( _v >= 0, "+", "-" ) & FORMAT ( ABS ( _v ), "0.0%" )'), ("Tip result", "Result, shown", "_v")):
    m(name, "8 Tooltip", None, f"{base} for the tooltip, as text.", TIP % (base, shown))
MEASURE_NAMES = {x[0] for x in MEASURES}


def table_sql(name: str) -> str:
    """The same rows and columns as the M query, as SQL. Used to load the test model without Power Query."""
    view, where, cols = TABLES[name]
    parts = [f"{(src[1] if isinstance(src, tuple) else '[' + (src or c) + ']')} AS [{c}]" for c, _, src, _ in cols]
    return f"SELECT {', '.join(parts)} FROM pbi.{view}" + (f" WHERE {where[1]}" if where else "")
