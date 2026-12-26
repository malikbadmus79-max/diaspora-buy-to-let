"""Writes powerbi/uk_naira.pbip: a TMDL model and a PBIR report. `python tools/gen_pbip.py`

Close Power BI Desktop first. Once the report has been edited in Desktop, do not run this again: it would overwrite those edits.
The model comes from pbip_model.py. The map file is made separately (see docs/report_spec.md) and is not touched.
"""
import json
import re
import shutil
import subprocess
import sys
import uuid
from pathlib import Path

from pbip_model import CALCULATED, LABELS, MEASURE_NAMES, MEASURES, QUADRANTS, RELATIONSHIPS, ROOT, SETTINGS, SLIDERS, TABLES, literal

PBI = ROOT / "powerbi"
NAME = "uk_naira"
SM, RP = PBI / f"{NAME}.SemanticModel", PBI / f"{NAME}.Report"
MAP = "lad_may_2023_ew_buc.json"
THEME = "theme_uk_naira.json"
NS = uuid.UUID("0c6a4a52-55f1-4f57-9a43-3f0e5b0a7e21")
SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item"


def tag(*parts) -> str:
    return str(uuid.uuid5(NS, "/".join(parts)))


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def wjson(path: Path, obj) -> None:
    write(path, json.dumps(obj, indent=2, ensure_ascii=False) + "\n")


# ------------------------------------------------------------------ model (TMDL)

def q(name: str) -> str:
    return name if name.replace("_", "").isalnum() and name.isascii() and not name[0].isdigit() else "'" + name.replace("'", "''") + "'"


def fmt_string(fmt: str) -> str:
    """TMDL quotes a value that starts with a quote mark, doubling the ones inside."""
    return '"' + fmt.replace('"', '""') + '"' if fmt.startswith('"') and fmt.endswith('"') else fmt


def tabs(text: str, n: int) -> str:
    return "\n".join("\t" * n + line if line.strip() else "" for line in text.splitlines())


def column(table, name, kind, source, options) -> str:
    out = [f"\tcolumn {q(name)}", f"\t\tdataType: {kind}"]
    if options.get("fmt"):
        out.append(f"\t\tformatString: {fmt_string(options['fmt'])}")
    if options.get("hidden"):
        out.append("\t\tisHidden")
    out += [f"\t\tlineageTag: {tag(table, 'col', name)}", "\t\tsummarizeBy: none", f"\t\tsourceColumn: {source}"]
    if options.get("sort"):
        out.append(f"\t\tsortByColumn: {q(options['sort'])}")
    if options.get("extra"):
        out += ["", options["extra"]]
    return "\n".join([*out, "", "\t\tannotation SummarizationSetBy = User", ""]) + "\n"


def table_file(name, body, description, hidden=False) -> None:
    head = f"/// {description}\ntable {q(name)}\n" + ("\tisHidden\n" if hidden else "") + f"\tlineageTag: {tag(name)}\n\n"
    write(SM / "definition" / "tables" / f"{name.replace('/', '-')}.tmdl", head + body)


def calculated(name, dax) -> str:
    return f"\tpartition {q(name)} = calculated\n\t\tmode: import\n\t\tsource =\n{tabs(dax, 4)}\n"


def write_model() -> None:
    if SM.exists():
        shutil.rmtree(SM)
    d = SM / "definition"
    wjson(SM / "definition.pbism", {"version": "4.2", "settings": {}})
    platform(SM, "SemanticModel")
    write(d / "database.tmdl", "database\n\tcompatibilityLevel: 1601\n")
    names = [*TABLES, *SLIDERS, "Quadrant", "_Measures"]
    write(d / "model.tmdl", "model Model\n\tculture: en-GB\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n\tdiscourageImplicitMeasures\n\tsourceQueryCulture: en-GB\n"
          "\tmaxParallelismPerRefresh: 1\n\tdataAccessOptions\n\t\tlegacyRedirects\n\t\treturnErrorValuesAsNull\n\nannotation __PBI_TimeIntelligenceEnabled = 0\n\n"
          "annotation PBI_ProTooling = [\"DevMode\"]\n\n" + "\n".join(f"ref table {q(n)}" for n in names) + "\n")
    write(d / "expressions.tmdl", "".join(
        f"/// {text}\nexpression {n} = \"{v}\" meta [IsParameterQuery=true, Type=\"Text\", IsParameterQueryRequired=true]\n\tlineageTag: {tag('expr', n)}\n\n\tannotation PBI_ResultType = Text\n\n"
        for n, v, text in (("Server", "localhost\\SQLEXPRESS", "SQL Server instance. Windows authentication only."), ("Database", "uk_lagos", "Database name."))))
    write(d / "relationships.tmdl", "\n".join(
        f"relationship {tag('rel', a, col)}\n\tfromColumn: {q(a)}.{q(col)}\n\ttoColumn: {q(b)}.{q(col)}\n" for a, col, b in RELATIONSHIPS))
    for name, (view, where, cols) in TABLES.items():
        steps = ["Source = Sql.Database(Server, Database, [CreateNavigationProperties = false])", f'Data = Source{{[Schema = "pbi", Item = "{view}"]}}[Data]']
        last = "Data"
        if where:
            steps.append(f"Kept = Table.SelectRows({last}, each {where[0]})")
            last = "Kept"
        source = {}
        for i, (c, kind, src, _) in enumerate(cols):
            if isinstance(src, tuple):
                mtype = {"string": "type text", "int64": "Int64.Type", "dateTime": "type date"}[kind]
                steps.append(f'Added{i} = Table.AddColumn({last}, "{c}", each {src[0]}, {mtype})')
                last, source[c] = f"Added{i}", c
            else:
                source[c] = src or c
        steps.append(f"Columns = Table.SelectColumns({last}, {{{', '.join(json.dumps(x) for x in source.values())}}})")
        m = "let\n" + ",\n".join("    " + s for s in steps) + "\nin\n    Columns"
        body = "".join(column(name, c, kind, source[c], o) + "\n" for c, kind, _, o in cols)
        for c, kind, dax in CALCULATED.get(name, []):
            body += f"\tcolumn {q(c)} =\n{tabs(dax, 4)}\n\t\tdataType: {kind}\n\t\tisHidden\n\t\tlineageTag: {tag(name, 'col', c)}\n\t\tsummarizeBy: none\n\n\t\tannotation SummarizationSetBy = User\n\n"
        table_file(name, body + f"\tpartition {q(name)} = m\n\t\tmode: import\n\t\tsource =\n{tabs(m, 4)}\n", f"pbi.{view}")
    for name, (key, fmt, _) in SLIDERS.items():
        p = SETTINGS[key]
        meta = "\t\textendedProperty ParameterMetadata =\n\t\t\t\t{\n\t\t\t\t  \"version\": 0\n\t\t\t\t}"
        body = column(name, name, "decimal", "[Value]", {"fmt": fmt, "extra": meta}) + "\n"
        series = ", ".join(f"CURRENCY ( {literal(p[k])} )" for k in ("min", "max", "step"))
        table_file(name, body + calculated(name, f"GENERATESERIES ( {series} )"), f"What-if slider. Default {literal(p['default'])}. Not related to any table.")
    body = column("Quadrant", "Quadrant", "string", "[Quadrant]", {"sort": "order"}) + "\n" + column("Quadrant", "order", "int64", "[order]", {"hidden": 1}) + "\n"
    rows = ", ".join(f'{{ {i}, "{n}" }}' for i, n in QUADRANTS)
    table_file("Quadrant", body + calculated("Quadrant", f'DATATABLE ( "order", INTEGER, "Quadrant", STRING, {{ {rows} }} )'), "The four quadrants of the Trade-offs chart. Not related to any table.")
    body = ""
    for name, folder, fmt, desc, dax, hidden in MEASURES:
        body += f"\t/// {desc}\n\tmeasure {q(name)} =\n{tabs(dax, 4)}\n" + (f"\t\tformatString: {fmt_string(fmt)}\n" if isinstance(fmt, str) else "") + ("\t\tisHidden\n" if hidden else "")
        body += f"\t\tdisplayFolder: {folder}\n\t\tlineageTag: {tag('_Measures', name)}\n\n" + (f"\t\tformatStringDefinition = {fmt[1]}\n\n" if isinstance(fmt, tuple) else "")
    body += column("_Measures", "Placeholder", "string", "Placeholder", {"hidden": 1}) + "\n"
    table_file("_Measures", body + "\tpartition _Measures = m\n\t\tmode: import\n\t\tsource =\n" + tabs("let\n    Source = #table(type table [Placeholder = text], {})\nin\n    Source", 4) + "\n",
               "Home of every measure. No data.")


def platform(folder: Path, kind: str) -> None:
    wjson(folder / ".platform", {"$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
                                 "metadata": {"type": kind, "displayName": NAME}, "config": {"version": "2.0", "logicalId": tag("platform", kind)}})


def visible_text() -> list[str]:
    """Every string a reader can see: names, text inside measures and columns, and all text on the pages."""
    quoted = lambda s: re.findall(r'"((?:[^"]|"")*)"', s)  # noqa: E731
    out = [*TABLES, *SLIDERS, *(q for _, q in QUADRANTS)]
    for name, _, _, _, dax, _ in MEASURES:
        out += [name, *quoted(dax)]
    for _, _, cols in TABLES.values():
        for column_name, _, source, _ in cols:
            out += [column_name, *(quoted(source[0]) if isinstance(source, tuple) else [])]

    def walk(x):
        if isinstance(x, dict):
            for key, value in x.items():
                if key in ("value", "displayName", "Value") and isinstance(value, str) and (key != "Value" or value.startswith("'")):
                    out.append(value.strip("'"))
                walk(value)
        elif isinstance(x, list):
            for value in x:
                walk(value)

    import pbip_report
    built = pbip_report.pages()
    for page in built:
        out.append(page.tab)
        walk(page.visuals)
        walk(page.extra)
    return out


def lint() -> None:
    """Stop the build if any visible text holds an asterisk, a semicolon or an em dash."""
    bad = sorted({s for s in visible_text() if re.search("[*;\u2014]", s)})
    if bad:
        sys.exit("Not built. These texts hold an asterisk, a semicolon or an em dash:\n" + "\n".join("  " + s for s in bad))


if __name__ == "__main__":
    if "PBIDesktop.exe" in subprocess.run(["tasklist"], capture_output=True, text=True, errors="ignore").stdout:
        sys.exit("Power BI Desktop is open. Close it first.")
    lint()
    write_model()
    if "--model-only" not in sys.argv:
        from pbip_report import write_report
        write_report()
    print("written to", PBI)
