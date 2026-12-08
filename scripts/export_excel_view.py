"""
export_excel_view.py
--------------------
Builds one Excel workbook with every clean table on its own sheet, so the data
can be browsed in Excel.

Excel holds about 1 million rows per sheet, so:
  - the 7 dimension tables are included in full
  - the 3 fact tables include one month (November 2026, the latest month)

Output: data/LastMile_Delivery_Clean_Data.xlsx

This project uses fictional data generated with Python.
It does not contain any real company data.

Usage:
    python scripts/export_excel_view.py
"""

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CLEAN = ROOT / "data" / "clean"
OUT = ROOT / "data" / "LastMile_Delivery_Clean_Data.xlsx"
MONTH_START, MONTH_END = "2026-11-01", "2026-11-30"

SHEETS = [
    # sheet name, file, description
    ("dim_station", "dim_station.csv", "50 delivery stations: city, region, type and districts covered"),
    ("dim_city", "dim_city.csv", "23 cities with region and promised delivery days from the hub"),
    ("dim_driver", "dim_driver.csv", "Drivers: company or outsourced, vendor, station, join and exit dates"),
    ("dim_vendor", "dim_vendor.csv", "Outsourcing vendors that supply drivers"),
    ("dim_merchant", "dim_merchant.csv", "22 merchants (senders) with category and segment"),
    ("dim_failure_reason", "dim_failure_reason.csv", "8 reasons a delivery attempt can fail"),
    ("dim_date", "dim_date.csv", "Calendar: salary week, weekends, Ramadan, Eid and sale events"),
    ("fact_shipment", "fact_shipment.csv", "One row per shipment (November 2026 only in this workbook)"),
    ("fact_delivery_attempt", "fact_delivery_attempt.csv", "One row per delivery attempt for those shipments"),
    ("fact_cod_settlement", "fact_cod_settlement.csv", "One row per delivered COD shipment: cash/POS, pending, deposit"),
]


def main():
    print("Reading clean tables...")
    data = {name: pd.read_csv(CLEAN / f, dtype=str, keep_default_na=False) for name, f, _ in SHEETS}

    # Keep one month of facts so each sheet fits in Excel
    shp = data["fact_shipment"]
    shp = shp[shp["hub_received_date"].between(MONTH_START, MONTH_END)]
    keep = set(shp["tracking_number"])
    data["fact_shipment"] = shp
    data["fact_delivery_attempt"] = data["fact_delivery_attempt"][data["fact_delivery_attempt"]["tracking_number"].isin(keep)]
    data["fact_cod_settlement"] = data["fact_cod_settlement"][data["fact_cod_settlement"]["tracking_number"].isin(keep)]

    # Turn number columns back into numbers so Excel can sum them
    numeric = {"cod_amount", "weight_kg", "amount_handed_over", "pending_amount", "attempt_count",
               "attempt_no", "calls_made", "days_hub_to_delivery", "days_from_hub", "year", "month_no",
               "day_of_month", "weekday_no", "date_key"}
    for df in data.values():
        for col in df.columns:
            if col in numeric:
                df[col] = pd.to_numeric(df[col], errors="coerce")

    print("Writing workbook...")
    with pd.ExcelWriter(OUT, engine="xlsxwriter") as xw:
        wb = xw.book
        header = wb.add_format({"bold": True, "font_color": "#FFFFFF", "bg_color": "#0F2A4A", "border": 0})
        title = wb.add_format({"bold": True, "font_size": 16, "font_color": "#0F2A4A"})
        bold = wb.add_format({"bold": True})

        # Contents sheet
        ws = wb.add_worksheet("About")
        ws.write(0, 0, "Last-Mile Delivery Analytics - clean data", title)
        ws.write(1, 0, "This project uses fictional data generated with Python. It does not contain any real company data.")
        ws.write(2, 0, "Dimension tables are complete. Fact tables show November 2026 only (full data is in PostgreSQL).")
        ws.write_row(4, 0, ["Sheet", "Rows", "What it holds"], header)
        for i, (name, _, desc) in enumerate(SHEETS, start=5):
            ws.write_url(i, 0, f"internal:'{name}'!A1", string=name)
            ws.write(i, 1, len(data[name]))
            ws.write(i, 2, desc)
        ws.set_column(0, 0, 24)
        ws.set_column(1, 1, 10)
        ws.set_column(2, 2, 80)

        # One sheet per table
        for name, _, _ in SHEETS:
            df = data[name]
            df.to_excel(xw, sheet_name=name, index=False)
            sh = xw.sheets[name]
            for j, col in enumerate(df.columns):
                sh.write(0, j, col, header)
                width = max(len(col), int(df[col].astype(str).str.len().head(500).max() or 0)) + 2
                sh.set_column(j, j, min(width, 40))
            sh.freeze_panes(1, 0)
            sh.autofilter(0, 0, len(df), len(df.columns) - 1)
            print(f"  {name}: {len(df):,} rows")

    print("Done:", OUT)


if __name__ == "__main__":
    main()
