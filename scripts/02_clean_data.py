"""
02_clean_data.py
----------------
Cleans and validates the raw delivery data and writes analysis-ready tables.

Input : data/raw/*.csv      (output of 01_generate_data.py)
Output: data/clean/*.csv    (dimension and fact tables for PostgreSQL)
        docs/cleaning_log.md (every issue found, rows affected and the fix)

Steps
  1. Reference tables  : cities, stations, merchants, vendors, failure reasons
  2. Drivers           : names, driver type labels, phone numbers, vendor keys
  3. Shipments         : duplicates, city spellings, date formats, payment type,
                         COD amounts, weights, phone numbers, status labels
  4. Delivery attempts : duplicates, outcome labels, failure reasons, missing drivers
  5. COD settlements   : duplicates, payment method labels, text amounts
  6. Cross-table fixes : recover missing COD amounts and driver IDs from other tables
  7. Derived fields    : first-day delivery, on-time, delivery days
  8. Calendar table    : one row per day with salary week, Ramadan and sale events
  9. Validation checks : keys, date order, amounts, status consistency

All row counts in the log are calculated when the script runs - nothing is typed by hand.

This project uses fictional data generated with Python.
It does not contain any real company data.

Usage:
    python scripts/02_clean_data.py
"""

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
CLEAN = ROOT / "data" / "clean"
DOCS = ROOT / "docs"
AS_OF_DATE = pd.Timestamp("2026-11-30")

LOG = []          # one entry per issue: table, issue, rows, fix
CHECKS = []       # one entry per validation check: table, check, failing rows


def log(table, issue, rows, fix):
    """Record a cleaning step for the cleaning log."""
    LOG.append({"table": table, "issue": issue, "rows": int(rows), "fix": fix})
    print(f"  [{table}] {issue}: {int(rows):,} rows")


def check(table, name, failing_rows):
    """Record a validation check (0 failing rows = pass)."""
    CHECKS.append({"table": table, "check": name, "failing": int(failing_rows)})


# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------
CITY_MAP = {
    "riyad": "Riyadh", "ar riyadh": "Riyadh",
    "jedda": "Jeddah", "jiddah": "Jeddah",
    "mecca": "Makkah", "makkah al mukarramah": "Makkah",
    "medina": "Madinah", "al madinah": "Madinah",
    "damam": "Dammam", "ad dammam": "Dammam",
    "khamis mushayt": "Khamis Mushait", "khamis": "Khamis Mushait",
    "al hasa": "Al Ahsa", "hofuf": "Al Ahsa", "al-ahsa": "Al Ahsa",
    "buraydah": "Buraidah", "buraida": "Buraidah",
    "jizan": "Jazan", "gizan": "Jazan",
    "hafar al batin": "Hafr Al Batin",
    "al khobar": "Khobar", "al-khobar": "Khobar",
    "ta'if": "Taif", "at taif": "Taif",
}

REASON_MAP = {
    "no answer": "Customer not answering",
    "not available": "Customer not available",
    "wrong address": "Wrong or incomplete address",
    "incomplete address": "Wrong or incomplete address",
    "refused": "Customer refused",
}


def clean_phone(series):
    """Return Saudi mobile numbers in one format: +9665XXXXXXXX (invalid -> empty)."""
    digits = series.astype(str).str.replace(r"\D", "", regex=True)
    digits = digits.str.replace(r"^(966|0)", "", regex=True)
    valid = digits.str.fullmatch(r"5\d{8}")
    return ("+966" + digits).where(valid), (~valid).sum()


def to_number(series):
    """Turn text amounts like 'SAR 1,250.00' into numbers."""
    return pd.to_numeric(
        series.astype(str).str.replace("SAR", "", regex=False)
              .str.replace(",", "", regex=False).str.strip()
              .replace({"": np.nan, "nan": np.nan}),
        errors="coerce",
    )


# ---------------------------------------------------------------------------
# 1. Reference tables
# ---------------------------------------------------------------------------
def clean_reference():
    print("1. Reference tables")
    cities = pd.read_csv(RAW / "cities.csv")
    stations = pd.read_csv(RAW / "stations.csv")
    merchants = pd.read_csv(RAW / "merchants.csv")
    vendors = pd.read_csv(RAW / "vendors.csv")
    reasons = pd.read_csv(RAW / "failure_reasons.csv")

    stray = (merchants["category"] != merchants["category"].str.strip()).sum()
    merchants["category"] = merchants["category"].str.strip()
    log("merchants", "Extra spaces in category name", stray, "Trimmed spaces")

    stations = stations.merge(cities[["city_name", "region"]], on="city_name", how="left")
    check("stations", "Every station has a known city", stations["region"].isna().sum())
    return cities, stations, merchants, vendors, reasons


# ---------------------------------------------------------------------------
# 2. Drivers
# ---------------------------------------------------------------------------
def clean_drivers(vendors):
    print("2. Drivers")
    d = pd.read_csv(RAW / "drivers.csv", dtype=str)

    raw_names = d["driver_name"]
    d["driver_name"] = raw_names.str.strip().str.split().str.join(" ").str.title()
    log("drivers", "Names in capitals or with extra spaces", (raw_names != d["driver_name"]).sum(),
        "Trimmed spaces and used title case")

    type_map = {"company": "Company", "in-house": "Company", "outsourced": "Outsourced", "vendor": "Outsourced"}
    raw_type = d["driver_type"]
    d["driver_type"] = raw_type.str.strip().str.lower().map(type_map)
    log("drivers", "Driver type written in different ways (In-house, Vendor, lower case)",
        (raw_type != d["driver_type"]).sum(), "Mapped to Company / Outsourced")

    d["driver_phone"], bad = clean_phone(d["driver_phone"])
    log("drivers", "Phone numbers in 5 different formats", len(d), "Standardised to +9665XXXXXXXX")
    check("drivers", "Phone number is a valid Saudi mobile", bad)

    d = d.merge(vendors, on="vendor_name", how="left")
    d["vendor_id"] = d["vendor_id"].fillna("")
    check("drivers", "Outsourced drivers have a vendor", ((d["driver_type"] == "Outsourced") & (d["vendor_id"] == "")).sum())
    check("drivers", "Company drivers have no vendor", ((d["driver_type"] == "Company") & (d["vendor_id"] != "")).sum())

    d["join_date"] = pd.to_datetime(d["join_date"])
    d["exit_date"] = pd.to_datetime(d["exit_date"])
    d["is_active"] = d["exit_date"].isna() | (d["exit_date"] > AS_OF_DATE)
    check("drivers", "Exit date is after join date", (d["exit_date"] < d["join_date"]).sum())
    check("drivers", "Driver ID is unique", d["driver_id"].duplicated().sum())

    d = d[["driver_id", "driver_name", "driver_phone", "station_code", "driver_type",
           "vendor_id", "role", "join_date", "exit_date", "is_active"]]

    # Placeholder row for attempts whose driver could not be identified
    unassigned = pd.DataFrame([{
        "driver_id": "UNASSIGNED", "driver_name": "Unassigned", "driver_phone": None,
        "station_code": None, "driver_type": "Unknown", "vendor_id": "", "role": "Unknown",
        "join_date": pd.NaT, "exit_date": pd.NaT, "is_active": False}])
    return pd.concat([d, unassigned], ignore_index=True)


# ---------------------------------------------------------------------------
# 3. Shipments
# ---------------------------------------------------------------------------
def clean_shipments(stations):
    print("3. Shipments")
    s = pd.read_csv(RAW / "shipments.csv", dtype=str, keep_default_na=False)
    start_rows = len(s)

    # Duplicates
    exact = s.duplicated()
    s = s[~exact]
    log("shipments", "Exact duplicate rows (double export)", exact.sum(), "Removed, kept one copy")
    dup_key = s["tracking_number"].duplicated()
    s = s[~dup_key]
    log("shipments", "Same tracking number on more than one row", dup_key.sum(), "Kept the first row")

    # City spellings
    city_raw = s["destination_city"]
    city = city_raw.str.strip()
    city = city.str.lower().map(CITY_MAP).fillna(city.str.title())
    log("shipments", "City names with different spellings, cases or spaces (e.g. Riyad, JEDDAH, Mecca)",
        (city_raw != city).sum(), "Mapped every spelling to one standard city name")
    station_city = s["station_code"].map(stations.set_index("station_code")["city_name"])
    mismatch = (city != station_city)
    log("shipments", "Destination city does not match the station's city after mapping", mismatch.sum(),
        "Used the station's city (the station is the reliable source)")
    s["destination_city"] = station_city

    # Created timestamp in 3 formats
    c = s["created_at"]
    f1 = pd.to_datetime(c, format="%Y-%m-%d %H:%M:%S", errors="coerce")
    f2 = pd.to_datetime(c, format="%d/%m/%Y %H:%M", errors="coerce")
    f3 = pd.to_datetime(c, format="%Y/%m/%d", errors="coerce")
    log("shipments", "created_at in DD/MM/YYYY HH:MM format", f2.notna().sum(), "Parsed with the day-first format")
    log("shipments", "created_at in YYYY/MM/DD format (no time)", f3.notna().sum(), "Parsed as a date; time set to 00:00")
    s["created_at"] = f1.fillna(f2).fillna(f3)
    check("shipments", "created_at could be read", s["created_at"].isna().sum())

    # Payment type
    p_raw = s["payment_type"]
    p = p_raw.str.strip().str.lower()
    s["payment_type"] = np.where(p.str.startswith("pre"), "Prepaid", "COD")
    log("shipments", "Payment type labels (cod, C.O.D, Cash on Delivery, Pre-paid, PREPAID...)",
        (p_raw != s["payment_type"]).sum(), "Mapped to COD / Prepaid")
    s["is_cod"] = s["payment_type"] == "COD"

    # COD amount
    amt_raw = s["cod_amount"]
    text_sar = amt_raw.str.contains("SAR", na=False)
    log("shipments", "COD amount stored as text with 'SAR'", text_sar.sum(), "Removed the text, kept the number")
    amt = to_number(amt_raw)
    neg = amt < 0
    log("shipments", "Negative COD amounts (sign typo)", neg.sum(), "Converted to positive")
    amt = amt.abs()
    blank_cod = s["is_cod"] & amt.isna()
    log("shipments", "COD shipments with a blank COD amount", blank_cod.sum(),
        "Recovered from the COD settlement record where the shipment was delivered (step 6)")
    s["cod_amount"] = np.where(s["is_cod"], amt, 0.0)

    # Weight
    w = pd.to_numeric(s["weight_kg"], errors="coerce")
    bad_w = w.isna() | (w <= 0)
    log("shipments", "Missing or zero parcel weight", bad_w.sum(), "Set to empty (unknown); not used in KPIs")
    s["weight_kg"] = w.where(~bad_w)

    # Phone
    s["customer_phone"], bad_phone = clean_phone(s["customer_phone"])
    log("shipments", "Customer phone numbers in 5 different formats", len(s), "Standardised to +9665XXXXXXXX")
    check("shipments", "Customer phone is a valid Saudi mobile", bad_phone)

    # Status labels
    st_raw = s["final_status"]
    st = st_raw.str.strip().str.lower().map({
        "delivered": "Delivered", "rts": "Returned to Sender", "returned to sender": "Returned to Sender",
        "in transit": "In transit", "at station": "At station", "pending re-attempt": "Pending re-attempt"})
    log("shipments", "Status labels (RTS, delivered)", (st_raw != st).sum(), "Mapped to standard status names")
    s["final_status"] = st

    # Dates and numbers
    for col in ["hub_received_date", "promised_date", "station_received_date", "delivered_date", "rts_date"]:
        s[col] = pd.to_datetime(s[col].replace("", np.nan))
    s["attempt_count"] = s["attempt_count"].astype(int)

    print(f"  shipments: {start_rows:,} raw -> {len(s):,} clean")
    return s


# ---------------------------------------------------------------------------
# 4. Delivery attempts
# ---------------------------------------------------------------------------
def clean_attempts(reasons):
    print("4. Delivery attempts")
    a = pd.read_csv(RAW / "delivery_attempts.csv", dtype=str, keep_default_na=False)
    start_rows = len(a)

    exact = a.duplicated()
    a = a[~exact]
    log("delivery_attempts", "Exact duplicate rows", exact.sum(), "Removed, kept one copy")
    dup_key = a.duplicated(["tracking_number", "attempt_no"])
    a = a[~dup_key]
    log("delivery_attempts", "Same shipment and attempt number twice", dup_key.sum(), "Kept the first row")

    o_raw = a["outcome"]
    a["outcome"] = o_raw.str.strip().str.title()
    log("delivery_attempts", "Outcome in capitals or lower case", (o_raw != a["outcome"]).sum(),
        "Standardised to Delivered / Failed")

    r_raw = a["failure_reason"]
    r = r_raw.str.strip()
    r = r.str.lower().map(REASON_MAP).fillna(r)
    canon = dict(zip(reasons["reason"].str.lower(), reasons["reason"]))
    r = r.str.lower().map(canon).fillna(r)
    log("delivery_attempts", "Failure reason written differently (No answer, Refused, CUSTOMER REFUSED...)",
        (r_raw != r).sum(), "Mapped to the 8 standard reasons")
    a["failure_reason"] = r
    code_from_text = r.map(dict(zip(reasons["reason"], reasons["reason_code"])))
    check("delivery_attempts", "Failure reason code matches reason text",
          ((a["outcome"] == "Failed") & (code_from_text != a["failure_reason_code"])).sum())
    check("delivery_attempts", "Failed attempts have a reason", ((a["outcome"] == "Failed") & (a["failure_reason_code"] == "")).sum())

    missing_drv = a["driver_id"] == ""
    log("delivery_attempts", "Missing driver ID", missing_drv.sum(),
        "Recovered from the COD settlement where possible (step 6); rest marked UNASSIGNED")

    a["attempt_datetime"] = pd.to_datetime(a["attempt_datetime"], format="%Y-%m-%d %H:%M:%S")
    a["attempt_date"] = a["attempt_datetime"].dt.normalize()
    a["attempt_no"] = a["attempt_no"].astype(int)
    a["calls_made"] = a["calls_made"].astype(int)
    check("delivery_attempts", "Calls made between 1 and 3", (~a["calls_made"].between(1, 3)).sum())

    print(f"  attempts: {start_rows:,} raw -> {len(a):,} clean")
    return a


# ---------------------------------------------------------------------------
# 5. COD settlements
# ---------------------------------------------------------------------------
def clean_settlements():
    print("5. COD settlements")
    c = pd.read_csv(RAW / "cod_settlements.csv", dtype=str, keep_default_na=False)
    start_rows = len(c)

    exact = c.duplicated()
    c = c[~exact]
    log("cod_settlements", "Exact duplicate rows", exact.sum(), "Removed, kept one copy")

    pm_raw = c["payment_method"]
    c["payment_method"] = pm_raw.str.strip().str.lower().map(
        {"cash": "Cash", "pos": "POS", "card": "POS", "mada": "POS"})
    log("cod_settlements", "Payment method labels (CASH, cash, pos, Card, mada)",
        (pm_raw != c["payment_method"]).sum(), "Mapped to Cash / POS (card and mada are POS payments)")

    comma = c[["cod_amount", "amount_handed_over", "pending_amount"]].apply(
        lambda col: col.str.contains(",", regex=False)).any(axis=1)
    log("cod_settlements", "Amounts stored as text with thousands commas", comma.sum(), "Converted to numbers")
    for col in ["cod_amount", "amount_handed_over", "pending_amount"]:
        c[col] = to_number(c[col])

    for col in ["delivered_date", "handover_date", "closed_date", "deposit_date"]:
        c[col] = pd.to_datetime(c[col].replace("", np.nan))

    check("cod_settlements", "Settlement ID is unique", c["settlement_id"].duplicated().sum())
    check("cod_settlements", "One settlement per shipment", c["tracking_number"].duplicated().sum())
    check("cod_settlements", "Amount handed over is not more than COD amount",
          (c["amount_handed_over"] > c["cod_amount"] + 0.01).sum())
    check("cod_settlements", "Pending status matches a pending amount",
          ((c["settlement_status"] == "Pending") != (c["pending_amount"] > 0)).sum())
    check("cod_settlements", "Deposit date is after closed date", (c["deposit_date"] < c["closed_date"]).sum())
    check("cod_settlements", "Cash closed before the cut-off is deposited or within 3 banking days of it",
          ((c["payment_method"] == "Cash") & c["closed_date"].notna() & c["deposit_date"].isna()
           & (c["closed_date"] < AS_OF_DATE - pd.Timedelta(days=5))).sum())

    print(f"  settlements: {start_rows:,} raw -> {len(c):,} clean")
    return c


# ---------------------------------------------------------------------------
# 6-7. Cross-table fixes and derived fields
# ---------------------------------------------------------------------------
def cross_table_fixes(s, a, c):
    print("6. Cross-table fixes")

    # Recover blank COD amounts from the settlement record
    blank = s["is_cod"] & s["cod_amount"].isna()
    from_stl = s.loc[blank, "tracking_number"].map(c.set_index("tracking_number")["cod_amount"])
    s.loc[blank, "cod_amount"] = from_stl
    recovered = from_stl.notna().sum()
    log("shipments", "Blank COD amounts recovered from COD settlements", recovered,
        "Filled with the amount the driver collected")
    left = s["is_cod"] & s["cod_amount"].isna()
    log("shipments", "Blank COD amounts that could not be recovered (not delivered)", left.sum(),
        "Left empty; these shipments were returned or are still open, so no COD was collected")

    # Recover missing driver IDs on delivered attempts from the settlement record
    missing = a["driver_id"] == ""
    from_stl = a.loc[missing, "tracking_number"].map(c.set_index("tracking_number")["driver_id"])
    from_stl = from_stl.where(a.loc[missing, "outcome"] == "Delivered")
    a.loc[missing, "driver_id"] = from_stl.fillna("UNASSIGNED")
    log("delivery_attempts", "Missing driver IDs recovered from COD settlements", from_stl.notna().sum(),
        "Filled with the driver who handed over the COD")
    log("delivery_attempts", "Missing driver IDs that could not be recovered", from_stl.isna().sum(),
        "Set to UNASSIGNED (kept in shipment KPIs, excluded from driver rankings)")

    # Orphan checks
    check("delivery_attempts", "Every attempt belongs to a known shipment",
          (~a["tracking_number"].isin(s["tracking_number"])).sum())
    check("cod_settlements", "Every settlement belongs to a known shipment",
          (~c["tracking_number"].isin(s["tracking_number"])).sum())
    check("cod_settlements", "Settlement amount equals shipment COD amount",
          (c["cod_amount"] - c["tracking_number"].map(s.set_index("tracking_number")["cod_amount"])).abs().gt(0.01).sum())

    print("7. Derived fields")
    first = a[a["attempt_no"] == 1].set_index("tracking_number")["attempt_date"]
    s["first_attempt_date"] = s["tracking_number"].map(first)
    s["is_attempted_first_day"] = s["first_attempt_date"] == s["station_received_date"]
    s["is_first_day_delivery"] = s["delivered_date"].notna() & (s["delivered_date"] == s["station_received_date"])
    s["is_on_time"] = s["delivered_date"].notna() & (s["delivered_date"] <= s["promised_date"])
    s["days_hub_to_delivery"] = (s["delivered_date"] - s["hub_received_date"]).dt.days.astype("Int64")

    # Date-order and status checks
    check("shipments", "Tracking number is unique", s["tracking_number"].duplicated().sum())
    check("shipments", "Created date is not after hub date",
          (s["created_at"].dt.normalize() > s["hub_received_date"]).sum())
    check("shipments", "Station date is not before hub date", (s["station_received_date"] < s["hub_received_date"]).sum())
    check("shipments", "Delivered date is not before station date", (s["delivered_date"] < s["station_received_date"]).sum())
    check("shipments", "Delivered shipments have a delivered date",
          ((s["final_status"] == "Delivered") != s["delivered_date"].notna()).sum())
    check("shipments", "Returned shipments have a return date",
          ((s["final_status"] == "Returned to Sender") != s["rts_date"].notna()).sum())
    check("shipments", "COD shipments have a positive amount (delivered)",
          (s["is_cod"] & (s["final_status"] == "Delivered") & ~(s["cod_amount"] > 0)).sum())
    att_count = a.groupby("tracking_number").size()
    check("shipments", "Attempt count matches the attempts table",
          (s["attempt_count"] != s["tracking_number"].map(att_count).fillna(0).astype(int)).sum())
    return s, a


# ---------------------------------------------------------------------------
# 8. Calendar table
# ---------------------------------------------------------------------------
def build_dim_date():
    print("8. Calendar table")
    events = pd.read_csv(RAW / "calendar_events.csv", parse_dates=["start_date", "end_date"])
    d = pd.DataFrame({"date": pd.date_range("2025-01-01", "2026-12-31", freq="D")})
    d["date_key"] = d["date"].dt.strftime("%Y%m%d").astype(int)
    d["year"] = d["date"].dt.year
    d["quarter"] = "Q" + d["date"].dt.quarter.astype(str)
    d["month_no"] = d["date"].dt.month
    d["month_name"] = d["date"].dt.strftime("%b")
    d["year_month"] = d["date"].dt.strftime("%Y-%m")
    d["day_of_month"] = d["date"].dt.day
    d["weekday_no"] = (d["date"].dt.dayofweek + 1) % 7 + 1      # Sunday = 1 ... Saturday = 7 (Saudi week)
    d["weekday_name"] = d["date"].dt.strftime("%a")
    d["is_weekend"] = d["date"].dt.dayofweek.isin([4, 5])        # Friday, Saturday
    d["month_period"] = np.select([d["day_of_month"] <= 7, d["day_of_month"] <= 20],
                                  ["Salary week (1-7)", "Mid month (8-20)"], "Month end (21+)")
    d["event_name"] = ""
    d["event_type"] = ""
    for e in events.itertuples():
        m = d["date"].between(e.start_date, e.end_date) & (d["event_name"] == "")
        d.loc[m, "event_name"] = e.event_name
        d.loc[m, "event_type"] = e.event_type
    d["is_ramadan"] = d["event_name"] == "Ramadan"
    d["season"] = np.select(
        [d["is_ramadan"], d["event_name"] == "White Friday", d["event_type"] == "Holiday"],
        ["Ramadan", "White Friday", "Holiday"], "Normal")
    return d


# ---------------------------------------------------------------------------
# Write outputs and the cleaning log
# ---------------------------------------------------------------------------
def write_log(row_counts):
    DOCS.mkdir(exist_ok=True)
    lines = [
        "# Cleaning log",
        "",
        "Generated by `scripts/02_clean_data.py`. Every number below is counted when the script runs.",
        "",
        "This project uses fictional data generated with Python. It does not contain any real company data.",
        "",
        "## Row counts",
        "",
        "| Table | Raw rows | Clean rows | Removed |",
        "|---|---:|---:|---:|",
    ]
    for t, (raw, clean) in row_counts.items():
        lines.append(f"| {t} | {raw:,} | {clean:,} | {raw - clean:,} |")
    lines += ["", "## Issues found and how they were fixed", "",
              "| # | Table | Issue | Rows | Fix |", "|---:|---|---|---:|---|"]
    for i, e in enumerate(LOG, 1):
        lines.append(f"| {i} | {e['table']} | {e['issue']} | {e['rows']:,} | {e['fix']} |")
    lines += ["", "## Validation checks", "",
              "| Table | Check | Failing rows | Result |", "|---|---|---:|---|"]
    for c in CHECKS:
        lines.append(f"| {c['table']} | {c['check']} | {c['failing']:,} | {'Pass' if c['failing'] == 0 else 'Review'} |")
    (DOCS / "cleaning_log.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    CLEAN.mkdir(parents=True, exist_ok=True)

    cities, stations, merchants, vendors, reasons = clean_reference()
    drivers = clean_drivers(vendors)
    s = clean_shipments(stations)
    a = clean_attempts(reasons)
    c = clean_settlements()
    s, a = cross_table_fixes(s, a, c)
    dim_date = build_dim_date()

    raw_counts = {f: sum(1 for _ in open(RAW / f, encoding="utf-8")) - 1
                  for f in ["shipments.csv", "delivery_attempts.csv", "cod_settlements.csv", "drivers.csv"]}
    row_counts = {
        "shipments": (raw_counts["shipments.csv"], len(s)),
        "delivery_attempts": (raw_counts["delivery_attempts.csv"], len(a)),
        "cod_settlements": (raw_counts["cod_settlements.csv"], len(c)),
        "drivers (incl. 1 Unassigned row)": (raw_counts["drivers.csv"], len(drivers)),
    }

    print("9. Writing clean files")
    date_cols = lambda df: {col: df[col].dt.strftime("%Y-%m-%d") for col in df.columns
                            if pd.api.types.is_datetime64_any_dtype(df[col]) and col not in ("created_at", "attempt_datetime")}

    cities.to_csv(CLEAN / "dim_city.csv", index=False)
    stations[["station_code", "station_name", "city_name", "region", "station_type", "districts", "opened_date"]] \
        .to_csv(CLEAN / "dim_station.csv", index=False)
    merchants.to_csv(CLEAN / "dim_merchant.csv", index=False)
    vendors.to_csv(CLEAN / "dim_vendor.csv", index=False)
    reasons.to_csv(CLEAN / "dim_failure_reason.csv", index=False)
    drivers.assign(**date_cols(drivers)).to_csv(CLEAN / "dim_driver.csv", index=False)
    dim_date.assign(date=dim_date["date"].dt.strftime("%Y-%m-%d")).to_csv(CLEAN / "dim_date.csv", index=False)

    s_out = s[["tracking_number", "merchant_id", "station_code", "destination_city", "delivery_district",
               "customer_id", "customer_phone", "payment_type", "is_cod", "cod_amount", "weight_kg",
               "created_at", "hub_received_date", "promised_date", "station_received_date",
               "first_attempt_date", "delivered_date", "rts_date", "final_status", "attempt_count",
               "is_attempted_first_day", "is_first_day_delivery", "is_on_time", "days_hub_to_delivery"]]
    s_out = s_out.assign(**date_cols(s_out), created_at=s_out["created_at"].dt.strftime("%Y-%m-%d %H:%M:%S"))
    s_out.to_csv(CLEAN / "fact_shipment.csv", index=False)

    a_out = a[["tracking_number", "attempt_no", "attempt_datetime", "attempt_date", "driver_id", "station_code",
               "calls_made", "outcome", "failure_reason_code"]].rename(columns={"failure_reason_code": "reason_code"})
    a_out = a_out.assign(**date_cols(a_out), attempt_datetime=a_out["attempt_datetime"].dt.strftime("%Y-%m-%d %H:%M:%S"))
    a_out.to_csv(CLEAN / "fact_delivery_attempt.csv", index=False)

    c_out = c[["settlement_id", "tracking_number", "driver_id", "station_code", "delivered_date", "payment_method",
               "cod_amount", "amount_handed_over", "pending_amount", "handover_date", "closed_date",
               "deposit_date", "settlement_status"]]
    c_out.assign(**date_cols(c_out)).to_csv(CLEAN / "fact_cod_settlement.csv", index=False)

    write_log(row_counts)
    failing = [c for c in CHECKS if c["failing"] > 0]
    print(f"Done. {len(LOG)} issues logged, {len(CHECKS)} checks, {len(failing)} need review.")
    for f in failing:
        print(f"  REVIEW: [{f['table']}] {f['check']}: {f['failing']:,}")


if __name__ == "__main__":
    main()
