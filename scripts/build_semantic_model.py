"""
build_semantic_model.py
-----------------------
Writes the Power BI semantic model (TMDL files) for the Last-Mile report.

Model (star schema, import mode, PostgreSQL views in schema bi):
    Facts      : Shipment, Attempt, Settlement
    Dimensions : Calendar, Station, Merchant, Driver, Failure Reason
    Measures   : 'Key Measures' (display folders by page)

Output: powerbi/LastMile_Delivery.SemanticModel/definition/
        (tables/*.tmdl, relationships.tmdl, expressions.tmdl)

Re-running keeps lineage tags stable (they are derived from object names).

This project uses fictional data generated with Python.
It does not contain any real company data.
"""

import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "powerbi" / "LastMile_Delivery.SemanticModel" / "definition"
NS = uuid.UUID("6f1c2a52-6d0e-4f7e-9a51-2a1d7c0e9b11")


def tag(*parts):
    return str(uuid.uuid5(NS, "|".join(parts)))


# ---------------------------------------------------------------------------
# Tables: (table name, PostgreSQL view, [(column, type, format/None, summarize, hidden)])
# ---------------------------------------------------------------------------
S, I, D, B, N = "string", "int64", "dateTime", "boolean", "double"

TABLES = {
    "Calendar": ("pbi_calendar", [
        ("date", D, "dd mmm yyyy", "none", False),
        ("date_key", I, "0", "none", True),
        ("year", I, "0", "none", False),
        ("quarter", S, None, "none", False),
        ("month_no", I, "0", "none", True),
        ("month_name", S, None, "none", False),
        ("year_month", S, None, "none", False),
        ("month_start", D, "mmm yyyy", "none", False),
        ("month_label", S, None, "none", False),
        ("day_of_month", I, "0", "none", False),
        ("weekday_no", I, "0", "none", True),
        ("weekday_name", S, None, "none", False),
        ("is_weekend", B, None, "none", False),
        ("month_period", S, None, "none", False),
        ("month_period_short", S, None, "none", False),
        ("month_period_no", I, None, "none", True),
        ("event_name", S, None, "none", False),
        ("event_type", S, None, "none", False),
        ("is_ramadan", B, None, "none", False),
        ("season", S, None, "none", False),
    ]),
    "Station": ("pbi_station", [
        ("station_code", S, None, "none", False),
        ("station_name", S, None, "none", False),
        ("station_label", S, None, "none", False),
        ("station_type", S, None, "none", False),
        ("city_name", S, None, "none", False),
        ("region", S, None, "none", False),
        ("country", S, None, "none", False),
        ("latitude", N, "0.00000", "none", False),
        ("longitude", N, "0.00000", "none", False),
        ("days_from_hub", I, "0", "none", False),
        ("delivery_promise", S, None, "none", False),
    ]),
    "Merchant": ("pbi_merchant", [
        ("merchant_id", S, None, "none", True),
        ("merchant_name", S, None, "none", False),
        ("category", S, None, "none", False),
        ("segment", S, None, "none", False),
    ]),
    "Driver": ("pbi_driver", [
        ("driver_id", S, None, "none", False),
        ("driver_name", S, None, "none", False),
        ("driver_label", S, None, "none", False),
        ("driver_type", S, None, "none", False),
        ("supplier", S, None, "none", False),
        ("role", S, None, "none", False),
        ("home_station", S, None, "none", False),
        ("join_date", D, "dd mmm yyyy", "none", False),
        ("exit_date", D, "dd mmm yyyy", "none", False),
        ("is_active", B, None, "none", False),
    ]),
    "Failure Reason": ("pbi_failure_reason", [
        ("reason_code", S, None, "none", True),
        ("reason", S, None, "none", False),
        ("reason_group", S, None, "none", False),
        ("reason_short", S, None, "none", False),
    ]),
    "Shipment": ("pbi_shipment", [
        ("merchant_id", S, None, "none", True),
        ("station_code", S, None, "none", True),
        ("payment_type", S, None, "none", False),
        ("cod_amount", N, "#,0.00", "sum", False),
        ("hub_received_date", D, "dd mmm yyyy", "none", True),
        ("station_received_date", D, "dd mmm yyyy", "none", False),
        ("delivered_date", D, "dd mmm yyyy", "none", False),
        ("final_status", S, None, "none", False),
        ("is_completed", B, None, "none", True),
        ("attempt_count", I, "0", "none", True),
        ("is_attempted_first_day", B, None, "none", True),
        ("is_first_day_delivery", B, None, "none", True),
        ("is_on_time", B, None, "none", True),
        ("days_hub_to_delivery", I, "0", "none", False),
    ]),
    "Attempt": ("pbi_attempt", [
        ("attempt_date", D, "dd mmm yyyy", "none", True),
        ("driver_id", S, None, "none", True),
        ("station_code", S, None, "none", True),
        ("attempt_type", S, None, "none", False),
        ("outcome", S, None, "none", False),
        ("reason_code", S, None, "none", True),
        ("time_band", S, None, "none", True),
        ("time_band_label", S, None, "none", False),
        ("time_band_no", I, None, "none", True),
        ("attempts", I, "#,0", "sum", True),
        ("calls_made", I, "#,0", "sum", True),
    ]),
    "Settlement": ("pbi_settlement", [
        ("driver_id", S, None, "none", True),
        ("station_code", S, None, "none", True),
        ("delivered_date", D, "dd mmm yyyy", "none", True),
        ("payment_method", S, None, "none", False),
        ("cod_amount", N, "#,0.00", "sum", True),
        ("amount_handed_over", N, "#,0.00", "sum", True),
        ("pending_amount", N, "#,0.00", "sum", True),
        ("settlement_status", S, None, "none", False),
        ("is_short", B, None, "none", True),
        ("days_to_close", I, "0", "none", True),
        ("deposit_date", D, "dd mmm yyyy", "none", True),
        ("days_to_deposit", I, "0", "none", True),
        ("is_deposit_on_time", B, None, "none", True),
    ]),
}

DATA_CATEGORY = {("Station", "latitude"): "Latitude", ("Station", "longitude"): "Longitude",
                 ("Station", "city_name"): "City", ("Station", "region"): "StateOrProvince",
                 ("Station", "country"): "Country"}
SORT_BY = {("Attempt", "time_band_label"): "time_band_no",
           ("Calendar", "month_period_short"): "month_period_no",
           ("Calendar", "month_name"): "month_no", ("Calendar", "weekday_name"): "weekday_no",
           ("Calendar", "month_label"): "month_start"}

# many side -> one side
RELATIONSHIPS = [
    ("Shipment", "hub_received_date", "Calendar", "date"),
    ("Shipment", "station_code", "Station", "station_code"),
    ("Shipment", "merchant_id", "Merchant", "merchant_id"),
    ("Attempt", "attempt_date", "Calendar", "date"),
    ("Attempt", "station_code", "Station", "station_code"),
    ("Attempt", "driver_id", "Driver", "driver_id"),
    ("Attempt", "reason_code", "Failure Reason", "reason_code"),
    ("Settlement", "delivered_date", "Calendar", "date"),
    ("Settlement", "station_code", "Station", "station_code"),
    ("Settlement", "driver_id", "Driver", "driver_id"),
]

# ---------------------------------------------------------------------------
# Measures: (folder, name, DAX, format string)
# ---------------------------------------------------------------------------
PCT, PCT1, INT, SAR, DEC1, DEC2, TXT = "0.0%", "0.0%", "#,0", "#,0", "0.0", "0.00", None
LY = "SAMEPERIODLASTYEAR ( 'Calendar'[date] )"

MEASURES = [
    # ---- Shipments ---------------------------------------------------------
    ("1 Shipments", "Shipments", "COUNTROWS ( Shipment )", INT),
    ("1 Shipments", "Completed Shipments", "CALCULATE ( [Shipments], Shipment[is_completed] = TRUE () )", INT),
    ("1 Shipments", "Delivered", "CALCULATE ( [Shipments], Shipment[final_status] = \"Delivered\" )", INT),
    ("1 Shipments", "Returned to Sender", "CALCULATE ( [Shipments], Shipment[final_status] = \"Returned to Sender\" )", INT),
    ("1 Shipments", "Avg Shipments per Day", "DIVIDE ( [Shipments], DISTINCTCOUNT ( Shipment[hub_received_date] ) )", INT),
    ("1 Shipments", "Delivery Success %", "DIVIDE ( [Delivered], [Completed Shipments] )", PCT),
    ("1 Shipments", "RTS %", "DIVIDE ( [Returned to Sender], [Completed Shipments] )", PCT),
    ("1 Shipments", "First-Day Delivery %",
     "DIVIDE ( CALCULATE ( [Completed Shipments], Shipment[is_first_day_delivery] = TRUE () ), [Completed Shipments] )", PCT),
    ("1 Shipments", "COD First-Day %", "CALCULATE ( [First-Day Delivery %], Shipment[payment_type] = \"COD\" )", PCT),
    ("1 Shipments", "Prepaid First-Day %", "CALCULATE ( [First-Day Delivery %], Shipment[payment_type] = \"Prepaid\" )", PCT),
    ("1 Shipments", "On-Time %",
     "DIVIDE ( CALCULATE ( [Completed Shipments], Shipment[is_on_time] = TRUE () ), [Completed Shipments] )", PCT),
    ("1 Shipments", "Avg Attempts per Shipment",
     "DIVIDE ( CALCULATE ( SUM ( Shipment[attempt_count] ), Shipment[is_completed] = TRUE () ), [Completed Shipments] )", DEC2),
    ("1 Shipments", "Avg Days to Deliver", "AVERAGE ( Shipment[days_hub_to_delivery] )", DEC1),
    # ---- vs last year -------------------------------------------------------
    ("2 vs Last Year", "Shipments LY", f"CALCULATE ( [Shipments], {LY} )", INT),
    ("2 vs Last Year", "Shipments vs LY %", "DIVIDE ( [Shipments] - [Shipments LY], [Shipments LY] )", "+0.0%;-0.0%;0.0%"),
    ("2 vs Last Year", "Delivery Success % LY", f"CALCULATE ( [Delivery Success %], {LY} )", PCT),
    ("2 vs Last Year", "Delivery Success vs LY pts",
     "IF ( NOT ISBLANK ( [Delivery Success % LY] ), ( [Delivery Success %] - [Delivery Success % LY] ) * 100 )", "+0.0;-0.0;0.0"),
    ("2 vs Last Year", "First-Day % LY", f"CALCULATE ( [First-Day Delivery %], {LY} )", PCT),
    ("2 vs Last Year", "First-Day vs LY pts",
     "IF ( NOT ISBLANK ( [First-Day % LY] ), ( [First-Day Delivery %] - [First-Day % LY] ) * 100 )", "+0.0;-0.0;0.0"),
    ("2 vs Last Year", "RTS % LY", f"CALCULATE ( [RTS %], {LY} )", PCT),
    ("2 vs Last Year", "RTS vs LY pts",
     "IF ( NOT ISBLANK ( [RTS % LY] ), ( [RTS %] - [RTS % LY] ) * 100 )", "+0.0;-0.0;0.0"),
    ("2 vs Last Year", "On-Time % LY", f"CALCULATE ( [On-Time %], {LY} )", PCT),
    ("2 vs Last Year", "On-Time vs LY pts",
     "IF ( NOT ISBLANK ( [On-Time % LY] ), ( [On-Time %] - [On-Time % LY] ) * 100 )", "+0.0;-0.0;0.0"),
    ("2 vs Last Year", "Failed Attempts LY", f"CALCULATE ( [Failed Attempts], {LY} )", INT),
    ("2 vs Last Year", "Failed Attempts vs LY %",
     "DIVIDE ( [Failed Attempts] - [Failed Attempts LY], [Failed Attempts LY] )", "+0.0%;-0.0%;0.0%"),
    ("2 vs Last Year", "COD Collected LY", f"CALCULATE ( [COD Collected], {LY} )", SAR),
    ("2 vs Last Year", "COD Collected vs LY %", "DIVIDE ( [COD Collected] - [COD Collected LY], [COD Collected LY] )", "+0.0%;-0.0%;0.0%"),
    # ---- KPI card variance lines (text) and colours -------------------------
    # The comparison only makes sense for one year; otherwise show a grey hint.
] + [
    m
    for key, delta, fmt_txt, unit, good_when_up in [
        ("Shipments", "[Shipments vs LY %]", "0.0%", "", True),
        ("Delivery Success", "[Delivery Success vs LY pts]", "0.0", " pts", True),
        ("First-Day", "[First-Day vs LY pts]", "0.0", " pts", True),
        ("RTS", "[RTS vs LY pts]", "0.0", " pts", False),          # fewer returns is good
        ("On-Time", "[On-Time vs LY pts]", "0.0", " pts", True),
        ("Failed Attempts", "[Failed Attempts vs LY %]", "0.0%", "", False),   # fewer failures is good
        ("COD Collected", "[COD Collected vs LY %]", "0.0%", "", True),
    ]
    for m in [
        ("3 KPI Cards", f"{key} vs LY Text",
         f"VAR v = {delta} RETURN SWITCH ( TRUE (), NOT HASONEVALUE ( 'Calendar'[year] ), \"Select a year to compare\", "
         f"ISBLANK ( v ), \"No prior year to compare\", "
         f"IF ( v >= 0, \"▲ \", \"▼ \" ) & FORMAT ( ABS ( v ), \"{fmt_txt}\" ) & \"{unit} vs same period LY\" )", TXT),
        ("3 KPI Cards", f"{key} vs LY Color",
         f"VAR v = {delta} RETURN SWITCH ( TRUE (), NOT HASONEVALUE ( 'Calendar'[year] ) || ISBLANK ( v ), \"#657275\", "
         f"{'v >= 0' if good_when_up else 'v <= 0'}, \"#2E7D5B\", \"#C0392B\" )", TXT),
    ]
] + [
    ("3 KPI Cards", "Top 5 City Success %",
     "VAR r = RANKX ( ALLSELECTED ( Station[city_name] ), [Delivery Success %], , DESC, Dense ) "
     "RETURN IF ( HASONEVALUE ( Station[city_name] ) && r <= 5, [Delivery Success %] )", PCT),
    ("3 KPI Cards", "Bottom 5 City Success %",
     "VAR r = RANKX ( ALLSELECTED ( Station[city_name] ), [Delivery Success %], , ASC, Dense ) "
     "RETURN IF ( HASONEVALUE ( Station[city_name] ) && r <= 5, [Delivery Success %] )", PCT),
    ("6 Stations", "Active Stations", "DISTINCTCOUNT ( Shipment[station_code] )", INT),
    ("6 Stations", "Shipments per Station", "DIVIDE ( [Shipments], [Active Stations] )", INT),
    ("6 Stations", "Station Rank",
     "IF ( HASONEVALUE ( Station[station_label] ), "
     "RANKX ( ALLSELECTED ( Station[station_label], Station[city_name], Station[station_type] ), "
     "[Delivery Success %], , DESC, Dense ) )", INT),
    ("3 KPI Cards", "Success Bubble Color",
     "IF ( [Delivery Success %] < 0.93, \"#C0392B\", \"#3861AA\" )", TXT),
    ("3 KPI Cards", "Data As Of Text",
     "FORMAT ( CALCULATE ( MAX ( Attempt[attempt_date] ), REMOVEFILTERS () ), \"dd mmm yyyy\" )", TXT),
    ("3 KPI Cards", "Success Font Color",
     "IF ( [Delivery Success %] < 0.93, \"#C0392B\", \"#2B2F33\" )", TXT),
    ("1 Shipments", "Peak Day Shipments",
     "MAXX ( VALUES ( 'Calendar'[date] ), [Shipments] )", INT),
    ("6 Stations", "Top 5 Station Success %",
     "VAR r = RANKX ( ALLSELECTED ( Station[station_label] ), [Delivery Success %], , DESC, Dense ) "
     "RETURN IF ( HASONEVALUE ( Station[station_label] ) && r <= 5, [Delivery Success %] )", PCT),
    ("6 Stations", "Bottom 5 Station Success %",
     "VAR r = RANKX ( ALLSELECTED ( Station[station_label] ), [Delivery Success %], , ASC, Dense ) "
     "RETURN IF ( HASONEVALUE ( Station[station_label] ) && r <= 5, [Delivery Success %] )", PCT),
    ("1 Shipments", "Top 7 Merchant RTS %",
     "VAR r = RANKX ( ALLSELECTED ( Merchant[merchant_name] ), [RTS %], , DESC, Dense ) "
     "RETURN IF ( HASONEVALUE ( Merchant[merchant_name] ) && r <= 7, [RTS %] )", PCT),
    ("5 COD and Finance", "Top 7 Region COD",
     "VAR r = RANKX ( ALLSELECTED ( Station[region] ), [COD Collected], , DESC, Dense ) "
     "RETURN IF ( HASONEVALUE ( Station[region] ) && r <= 7, [COD Collected] )", SAR),
    # ---- Attempts and drivers ----------------------------------------------
    ("4 Attempts and Drivers", "Attempts", "SUM ( Attempt[attempts] )", INT),
    ("4 Attempts and Drivers", "Successful Attempts", "CALCULATE ( [Attempts], Attempt[outcome] = \"Delivered\" )", INT),
    ("4 Attempts and Drivers", "Failed Attempts", "CALCULATE ( [Attempts], Attempt[outcome] = \"Failed\" )", INT),
    ("4 Attempts and Drivers", "Attempt Success %", "DIVIDE ( [Successful Attempts], [Attempts] )", PCT),
    ("4 Attempts and Drivers", "First-Attempt Success %",
     "CALCULATE ( [Attempt Success %], Attempt[attempt_type] = \"First attempt\" )", PCT),
    ("4 Attempts and Drivers", "Failed Attempt Share %",
     "DIVIDE ( [Failed Attempts], CALCULATE ( [Failed Attempts], REMOVEFILTERS ( 'Failure Reason' ) ) )", PCT),
    ("4 Attempts and Drivers", "Wrong Address %",
     "DIVIDE ( CALCULATE ( [Failed Attempts], 'Failure Reason'[reason_code] = \"FR03\" ), [Failed Attempts] )", PCT),
    # ---- COD and finance ---------------------------------------------------
    ("5 COD and Finance", "COD Orders", "COUNTROWS ( Settlement )", INT),
    ("5 COD and Finance", "COD Collected", "SUM ( Settlement[cod_amount] )", SAR),
    ("5 COD and Finance", "Cash Collected", "CALCULATE ( [COD Collected], Settlement[payment_method] = \"Cash\" )", SAR),
    ("5 COD and Finance", "POS Collected", "CALCULATE ( [COD Collected], Settlement[payment_method] = \"POS\" )", SAR),
    ("5 COD and Finance", "POS Share %", "DIVIDE ( [POS Collected], [COD Collected] )", PCT),
    ("5 COD and Finance", "Avg COD Order", "DIVIDE ( [COD Collected], [COD Orders] )", DEC2),
    ("5 COD and Finance", "COD Pending", "SUM ( Settlement[pending_amount] )", SAR),
    ("5 COD and Finance", "Pending Orders", "CALCULATE ( [COD Orders], Settlement[settlement_status] = \"Pending\" )", INT),
    ("5 COD and Finance", "Short Handovers", "CALCULATE ( [COD Orders], Settlement[is_short] = TRUE () )", INT),
    ("5 COD and Finance", "Short Handover %",
     "DIVIDE ( [Short Handovers], CALCULATE ( [COD Orders], Settlement[payment_method] = \"Cash\" ) )", PCT),
    ("5 COD and Finance", "Avg Days to Clear Short",
     "CALCULATE ( AVERAGE ( Settlement[days_to_close] ), Settlement[is_short] = TRUE () )", DEC1),
    ("5 COD and Finance", "Next-Day Deposit %",
     "DIVIDE ( CALCULATE ( [COD Orders], Settlement[is_deposit_on_time] = TRUE () ), CALCULATE ( [COD Orders], NOT ISBLANK ( Settlement[deposit_date] ) ) )", PCT),
]


def column_block(table, col, dtype, fmt, summarize, hidden):
    lines = [f"\tcolumn {quote(col)}", f"\t\tdataType: {dtype}"]
    if fmt:
        lines.append(f"\t\tformatString: {fmt}")
    if hidden:
        lines.append("\t\tisHidden")
    if (table, col) in DATA_CATEGORY:
        lines.append(f"\t\tdataCategory: {DATA_CATEGORY[(table, col)]}")
    if table == "Calendar" and col == "date":
        lines.append("\t\tisKey")
    lines += [f"\t\tlineageTag: {tag(table, col)}", f"\t\tsummarizeBy: {summarize}", f"\t\tsourceColumn: {col}"]
    if (table, col) in SORT_BY:
        lines.append(f"\t\tsortByColumn: {SORT_BY[(table, col)]}")
    lines += ["", "\t\tannotation SummarizationSetBy = Automatic", ""]
    return "\n".join(lines)


def quote(name):
    return f"'{name}'" if any(ch in name for ch in " -%()") else name


# Extra Power Query steps: short labels so chart axes are not cut off.
EXTRA_STEPS = {
    "Failure Reason": (
        'Short = Table.AddColumn(View, "reason_short", each Record.FieldOrDefault('
        '[FR01 = "No answer", FR02 = "Not at home", FR03 = "Wrong address", FR04 = "Reschedule", '
        'FR05 = "Refused", FR06 = "Cash not ready", FR07 = "Other", FR08 = "Other"], '
        '[reason_code], [reason]), type text)'),
    "Attempt": (
        'Short = Table.AddColumn(Table.AddColumn(View, "time_band_label", each '
        'Text.AfterDelimiter([time_band], ". "), type text), '
        '"time_band_no", each Number.From(Text.Start([time_band], 1)), Int64.Type)'),
    "Calendar": (
        'Short = Table.AddColumn(Table.AddColumn(View, "month_period_short", each '
        'if Text.StartsWith([month_period], "Salary") then "1-7" '
        'else if Text.StartsWith([month_period], "Mid") then "8-20" else "21+", type text), '
        '"month_period_no", each if Text.StartsWith([month_period], "Salary") then 1 '
        'else if Text.StartsWith([month_period], "Mid") then 2 else 3, Int64.Type)'),
}


def write_table(name, view, columns):
    head = [f"table {quote(name)}"]
    if name == "Calendar":
        head.append("\tdataCategory: Time")
    head += [f"\tlineageTag: {tag(name)}", ""]
    body = [column_block(name, *c) for c in columns]
    partition = (
        f"\tpartition {quote(name)} = m\n"
        f"\t\tmode: import\n"
        f"\t\tsource =\n"
        f"\t\t\t\tlet\n"
        f"\t\t\t\t    Source = PostgreSQL.Database(PgServer, PgDatabase),\n"
        f"\t\t\t\t    View = Source{{[Schema = \"bi\", Item = \"{view}\"]}}[Data]"
        + (f",\n\t\t\t\t    {EXTRA_STEPS[name]}\n" if name in EXTRA_STEPS else "\n")
        + f"\t\t\t\tin\n"
        f"\t\t\t\t    {'Short' if name in EXTRA_STEPS else 'View'}\n\n"
        f"\tannotation PBI_ResultType = Table\n"
    )
    text = "\n".join(head) + "\n" + "\n".join(body) + "\n" + partition
    (OUT / "tables" / f"{name}.tmdl").write_text(text, encoding="utf-8")


def write_measures():
    lines = ["table 'Key Measures'", f"\tlineageTag: {tag('Key Measures')}", ""]
    for folder, name, dax, fmt in MEASURES:
        lines.append(f"\tmeasure {quote(name)} = {dax}")
        if fmt:
            lines.append(f"\t\tformatString: {fmt}")
        lines += [f"\t\tdisplayFolder: {folder}", f"\t\tlineageTag: {tag('measure', name)}", ""]
    lines += [
        "\tcolumn Value",
        "\t\tisHidden",
        f"\t\tlineageTag: {tag('Key Measures', 'Value')}",
        "\t\tsummarizeBy: none",
        "\t\tisNameInferred",
        "\t\tsourceColumn: [Value]",
        "",
        "\t\tannotation SummarizationSetBy = Automatic",
        "",
        "\tpartition 'Key Measures' = calculated",
        "\t\tmode: import",
        "\t\tsource = {BLANK()}",
        "",
    ]
    (OUT / "tables" / "Key Measures.tmdl").write_text("\n".join(lines), encoding="utf-8")


def write_relationships():
    lines = []
    for f_t, f_c, t_t, t_c in RELATIONSHIPS:
        lines += [f"relationship {tag('rel', f_t, f_c, t_t)}",
                  f"\tfromColumn: {quote(f_t)}.{quote(f_c)}",
                  f"\ttoColumn: {quote(t_t)}.{quote(t_c)}", ""]
    (OUT / "relationships.tmdl").write_text("\n".join(lines), encoding="utf-8")


def write_expressions():
    text = (
        f"expression PgServer = \"localhost\" meta [IsParameterQuery=true, Type=\"Text\", IsParameterQueryRequired=true]\n"
        f"\tlineageTag: {tag('param', 'PgServer')}\n\n"
        f"\tannotation PBI_ResultType = Text\n\n"
        f"expression PgDatabase = \"lastmile_analytics\" meta [IsParameterQuery=true, Type=\"Text\", IsParameterQueryRequired=true]\n"
        f"\tlineageTag: {tag('param', 'PgDatabase')}\n\n"
        f"\tannotation PBI_ResultType = Text\n"
    )
    (OUT / "expressions.tmdl").write_text(text, encoding="utf-8")


def main():
    (OUT / "tables").mkdir(parents=True, exist_ok=True)
    for name, (view, cols) in TABLES.items():
        write_table(name, view, cols)
    write_measures()
    write_relationships()
    write_expressions()
    print(f"Wrote {len(TABLES) + 1} tables, {len(RELATIONSHIPS)} relationships, {len(MEASURES)} measures to {OUT}")


if __name__ == "__main__":
    main()
