"""
01_generate_data.py
-------------------
Generates the fictional dataset for the Last-Mile Delivery Analytics project.

The data models a Saudi last-mile delivery network:
  - 1 central sorting hub (Riyadh) feeding 50 delivery stations in 23 cities
  - company drivers (sponsored, company car) and outsourced drivers (through vendors)
  - merchants led by two large cross-border marketplaces
  - shipments, delivery attempts and COD settlements from Jan 2025 to Nov 2026

Business rules built in (from how a last-mile station actually runs):
  - Monthly salary-week spike (days 1-7), lower volume late in the month
  - Ramadan is the highest peak (strongest in the last 10 days), White Friday second,
    busy week before Eid al-Adha, 11.11 and 12.12 sales, sharp drops on Eid holidays
  - Drivers attempt COD shipments first; prepaid shipments slip when a station is full
  - Up to 3 calls per attempt; re-attempts allowed for 7 days, then Return to Sender
  - COD is closed only when paid in full; shortfalls stay pending against the driver;
    cash is deposited in the bank on the next banking day

Volumes are a scaled sample of a full network (about 1 in 20 shipments) so the
project runs on a normal laptop. Per-driver productivity is kept at realistic
levels, so the driver roster is scaled down in the same proportion.

Data-quality issues are added on purpose at the end (duplicates, inconsistent
city spellings, mixed date formats, missing values, mixed labels) so that
02_clean_data.py has real cleaning work to do.

This project uses fictional data generated with Python.
It does not contain any real company data.

Usage:
    python scripts/01_generate_data.py            # writes CSVs to data/raw/
"""

from pathlib import Path

import numpy as np
import pandas as pd

# ---------------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------------
SEED = 2025
START_DATE = pd.Timestamp("2025-01-01")
END_DATE = pd.Timestamp("2026-11-30")          # data "as of" date
RAW_DIR = Path(__file__).resolve().parents[1] / "data" / "raw"

rng = np.random.default_rng(SEED)

# Base daily shipments per station type (sample scale)
BASE_VOLUME = {"Big": 150, "Small": 100, "Regional": 42, "Local": 22}

# Daily capacity used to decide who gets attempted on the first day,
# and the weight used to share the day's shipments between drivers
DRIVER_MAX_CAPACITY = {"Company": 100, "Outsourced": 62}
DRIVER_SHARE_WEIGHT = {"Company": 75, "Outsourced": 42}

# ---------------------------------------------------------------------------
# 1. Reference data: regions, cities, stations
# ---------------------------------------------------------------------------
# city: (region, days from central hub to station, cluster for district names)
CITIES = {
    "Riyadh":          ("Riyadh",           1),
    "Al Kharj":        ("Riyadh",           2),
    "Buraidah":        ("Qassim",           2),
    "Unaizah":         ("Qassim",           2),
    "Dammam":          ("Eastern Province", 2),
    "Khobar":          ("Eastern Province", 2),
    "Jubail":          ("Eastern Province", 2),
    "Al Ahsa":         ("Eastern Province", 2),
    "Hafr Al Batin":   ("Eastern Province", 3),
    "Jeddah":          ("Makkah",           2),
    "Makkah":          ("Makkah",           2),
    "Taif":            ("Makkah",           2),
    "Madinah":         ("Madinah",          3),
    "Yanbu":           ("Madinah",          3),
    "Hail":            ("Hail",             3),
    "Tabuk":           ("Tabuk",            3),
    "Abha":            ("Asir",             3),
    "Khamis Mushait":  ("Asir",             3),
    "Najran":          ("Najran",           3),
    "Jazan":           ("Jazan",            3),
    "Al Baha":         ("Al Baha",          3),
    "Arar":            ("Northern Borders", 3),
    "Sakaka":          ("Al Jouf",          3),
}

CITY_CODES = {
    "Riyadh": "RUH", "Al Kharj": "KHJ", "Buraidah": "BUR", "Unaizah": "UNZ",
    "Dammam": "DMM", "Khobar": "KHB", "Jubail": "JUB", "Al Ahsa": "HOF",
    "Hafr Al Batin": "HFR", "Jeddah": "JED", "Makkah": "MKK", "Taif": "TIF",
    "Madinah": "MED", "Yanbu": "YNB", "Hail": "HAS", "Tabuk": "TUU",
    "Abha": "AHB", "Khamis Mushait": "KMX", "Najran": "EAM", "Jazan": "GIZ",
    "Al Baha": "ABT", "Arar": "RAE", "Sakaka": "AJF",
}

# (city, station name, station type, districts covered)
STATION_LIST = [
    ("Riyadh", "Al Sulay",       "Big",   ["Al Sulay", "Al Iskan", "Al Mansourah"]),
    ("Riyadh", "Al Naseem",      "Big",   ["Al Naseem", "Al Rawdah", "Al Nahdah"]),
    ("Riyadh", "Al Arid",        "Small", ["Al Arid", "Al Narjis"]),
    ("Riyadh", "Al Malaz",       "Small", ["Al Malaz", "Al Olaya", "Al Wurud"]),
    ("Riyadh", "Al Suwaidi",     "Small", ["Al Suwaidi", "Dhahrat Laban", "Irqah"]),
    ("Jeddah", "Al Safa",        "Big",   ["Al Safa", "Al Rabwah", "Al Faisaliyah"]),
    ("Jeddah", "Al Khumrah",     "Big",   ["Al Khumrah", "Al Waziriyah", "Briman"]),
    ("Jeddah", "Al Marwah",      "Small", ["Al Marwah", "Al Salamah"]),
    ("Jeddah", "Al Rawdah",      "Small", ["Al Rawdah", "Al Zahra", "Al Andalus"]),
    ("Jeddah", "Al Naeem",       "Small", ["Al Naeem", "Obhur", "Al Shati"]),
    ("Makkah", "Al Awali",       "Big",   ["Al Awali", "Al Shawqiyah", "Al Kakiyah"]),
    ("Makkah", "Al Aziziyah",    "Small", ["Al Aziziyah", "Al Nuzhah"]),
    ("Makkah", "Al Sharaie",     "Small", ["Al Sharaie", "Al Hamra"]),
    ("Dammam", "Al Faisaliyah",  "Big",   ["Al Faisaliyah", "Al Badiyah", "Al Mazruiyah"]),
    ("Dammam", "Al Shati",       "Small", ["Al Shati", "Al Hamra", "Al Nur"]),
    ("Madinah", "Quba",          "Small", ["Quba", "Al Awali", "Al Aqoul"]),
    ("Madinah", "Al Uyun",       "Small", ["Al Uyun", "Sultanah", "Al Khalidiyah"]),
]
for city, n_stations, s_type in [
    ("Taif", 3, "Regional"), ("Al Ahsa", 3, "Regional"),
    ("Buraidah", 2, "Regional"), ("Tabuk", 2, "Regional"), ("Hail", 2, "Regional"),
    ("Khobar", 2, "Regional"), ("Jubail", 2, "Regional"),
    ("Khamis Mushait", 2, "Regional"), ("Abha", 2, "Regional"),
    ("Najran", 2, "Regional"), ("Jazan", 2, "Regional"), ("Yanbu", 2, "Regional"),
    ("Al Kharj", 2, "Regional"),
    ("Unaizah", 1, "Local"), ("Hafr Al Batin", 1, "Local"), ("Arar", 1, "Local"),
    ("Sakaka", 1, "Local"), ("Al Baha", 1, "Local"),
]:
    names = {1: ["Central"], 2: ["North", "South"], 3: ["Central", "North", "South"]}[n_stations]
    for n in names:
        STATION_LIST.append((city, f"{city} {n}", s_type, [f"{city} {n}"]))


def build_reference_tables():
    """Return the cities and stations tables."""
    cities = pd.DataFrame(
        [(c, r, d, CITY_CODES[c]) for c, (r, d) in CITIES.items()],
        columns=["city_name", "region", "days_from_hub", "city_code"],
    )
    rows, counter = [], {}
    for city, name, s_type, districts in STATION_LIST:
        counter[city] = counter.get(city, 0) + 1
        code = f"{CITY_CODES[city]}{counter[city]:02d}"
        rows.append((code, name, city, s_type, "; ".join(districts)))
    stations = pd.DataFrame(
        rows, columns=["station_code", "station_name", "city_name", "station_type", "districts"]
    )
    stations["opened_date"] = START_DATE.date()
    return cities, stations


# ---------------------------------------------------------------------------
# 2. Calendar: events and daily volume multipliers
# ---------------------------------------------------------------------------
# Hijri-calendar dates follow the Umm Al-Qura calendar as announced in Saudi Arabia.
EVENTS = [
    # (event_name, event_type, start, end)
    ("Ramadan",               "Peak",    "2025-03-01", "2025-03-29"),
    ("Eid al-Fitr holiday",   "Holiday", "2025-03-30", "2025-04-02"),
    ("Pre Eid al-Adha",       "Peak",    "2025-05-29", "2025-06-04"),
    ("Eid al-Adha holiday",   "Holiday", "2025-06-05", "2025-06-09"),
    ("Founding Day",          "Holiday", "2025-02-22", "2025-02-22"),
    ("National Day",          "Holiday", "2025-09-23", "2025-09-23"),
    ("11.11 Sale",            "Sale",    "2025-11-12", "2025-11-16"),
    ("White Friday",          "Sale",    "2025-11-21", "2025-12-03"),
    ("12.12 Sale",            "Sale",    "2025-12-13", "2025-12-17"),
    ("Ramadan",               "Peak",    "2026-02-18", "2026-03-19"),
    ("Founding Day",          "Holiday", "2026-02-22", "2026-02-22"),
    ("Eid al-Fitr holiday",   "Holiday", "2026-03-20", "2026-03-23"),
    ("Pre Eid al-Adha",       "Peak",    "2026-05-19", "2026-05-25"),
    ("Eid al-Adha holiday",   "Holiday", "2026-05-26", "2026-05-29"),
    ("National Day",          "Holiday", "2026-09-23", "2026-09-23"),
    ("11.11 Sale",            "Sale",    "2026-11-12", "2026-11-16"),
    ("White Friday",          "Sale",    "2026-11-20", "2026-12-02"),
]


def build_calendar():
    """One row per day with the volume multiplier and event flags."""
    dates = pd.date_range(START_DATE, END_DATE + pd.Timedelta(days=12), freq="D")
    cal = pd.DataFrame({"date": dates})
    cal["event_name"] = ""
    cal["event_type"] = ""
    cal["ramadan_day"] = 0
    for name, etype, s, e in EVENTS:
        mask = cal["date"].between(pd.Timestamp(s), pd.Timestamp(e))
        cal.loc[mask & (cal["event_name"] == ""), "event_name"] = name
        cal.loc[mask & (cal["event_type"] == ""), "event_type"] = etype
        if name == "Ramadan":
            cal.loc[mask, "ramadan_day"] = np.arange(1, mask.sum() + 1)

    day = cal["date"].dt.day
    month = cal["date"].dt.month
    dow = cal["date"].dt.dayofweek          # Monday=0 ... Friday=4

    # Salary week spike and late-month dip (not applied inside Ramadan or sale events,
    # where the event itself drives the volume)
    rd = cal["ramadan_day"].to_numpy()
    ev = cal["event_name"].to_numpy()
    in_event = (rd > 0) | np.isin(ev, ["White Friday", "Pre Eid al-Adha", "11.11 Sale", "12.12 Sale"])
    month_effect = np.where(day <= 7, 1.45, np.where(day <= 20, 1.0, 0.82))
    mult = np.where(in_event, 1.0, month_effect)

    # Season: slightly lower summer, busier winter
    mult = mult * np.where(month.isin([6, 7, 8]), 0.88, 1.0)
    mult = mult * np.where(month.isin([11, 12, 1, 2]), 1.06, 1.0)

    # Ramadan builds up to the year's highest peak before Eid al-Fitr
    ramadan_mult = np.select([rd >= 21, rd >= 11, rd >= 1], [2.10, 1.65, 1.35], 1.0)
    mult = mult * ramadan_mult

    mult = mult * np.select(
        [ev == "White Friday", ev == "Pre Eid al-Adha",
         np.isin(ev, ["11.11 Sale", "12.12 Sale"]),
         np.isin(ev, ["Eid al-Fitr holiday", "Eid al-Adha holiday"]),
         np.isin(ev, ["National Day", "Founding Day"])],
        [1.75, 1.35, 1.30, 0.35, 0.60], 1.0,
    )

    # Friday is a short operating day
    mult = mult * np.where(dow == 4, 0.70, 1.0)

    # Business growth: about +18% across the period
    t = (cal["date"] - START_DATE).dt.days / (END_DATE - START_DATE).days
    mult = mult * (1 + 0.18 * t)

    cal["volume_multiplier"] = mult
    # Peak-support drivers are called in when volume is well above normal
    cal["peak_staffing"] = (mult / (1 + 0.18 * t)) >= 1.60
    cal["is_friday"] = dow == 4
    return cal


# ---------------------------------------------------------------------------
# 3. Merchants, vendors and failure reasons
# ---------------------------------------------------------------------------
MERCHANTS = [
    # name, category, segment, volume share, COD rate, median COD (SAR)
    ("Lumora Mart",          "Cross-border Marketplace", "Key Account", 0.320, 0.66, 95),
    ("Vexa Shop",            "Cross-border Marketplace", "Key Account", 0.250, 0.68, 80),
    ("Tawfeer Deals",        "General Marketplace",      "Large",       0.060, 0.62, 120),
    ("Souq Al Waha",         "General Marketplace",      "Large",       0.045, 0.60, 140),
    ("Qamar Fashion",        "Fashion",                  "Medium",      0.035, 0.58, 190),
    ("Layali Abayas",        "Fashion",                  "Medium",      0.030, 0.64, 230),
    ("Rimal Shoes",          "Fashion",                  "Medium",      0.022, 0.55, 210),
    ("Murjan Gadgets",       "Electronics",              "Medium",      0.030, 0.42, 420),
    ("Najd Electronics Hub", "Electronics",              "Medium",      0.025, 0.38, 650),
    ("Nujoom Watches",       "Electronics",              "Small",       0.012, 0.45, 380),
    ("Rawdah Beauty",        "Beauty",                   "Medium",      0.028, 0.57, 150),
    ("Ward Perfumes",        "Beauty",                   "Medium",      0.022, 0.55, 260),
    ("Areej Cosmetics",      "Beauty",                   "Small",       0.015, 0.60, 120),
    ("Dar Al Bait Home",     "Home",                     "Medium",      0.024, 0.50, 240),
    ("Ghaim Home Living",    "Home",                     "Small",       0.014, 0.48, 300),
    ("Bayt Kids",            "Home",                     "Small",       0.013, 0.55, 160),
    ("Shifa Care",           "Health",                   "Small",       0.015, 0.35, 130),
    ("Sanad Pharmacy Online","Health",                   "Small",       0.012, 0.30, 110),
    ("Nakheel Organics",     "Grocery",                  "Small",       0.010, 0.52, 90),
    ("Sahara Sports",        "Sports",                   "Small",       0.010, 0.50, 210),
    ("Diwan Books",          "Books and Gifts",          "Small",       0.007, 0.45, 85),
    ("Hijaz Gifts",          "Books and Gifts",          "Small",       0.006, 0.55, 140),
]

VENDORS = [
    # vendor name, share of outsourced drivers, success-rate effect
    ("Masar Fleet Services", 0.30, 0.00),
    ("Wasl Transport Co.",   0.28, 0.005),
    ("Rakib Partners",       0.20, -0.01),
    ("Darb Logistics",       0.22, -0.07),   # weakest vendor
]

FAILURE_REASONS = [
    # code, reason, group, base weight, ends delivery (return immediately) probability
    ("FR01", "Customer not answering",        "Customer",   0.30, 0.00),
    ("FR02", "Customer not available",        "Customer",   0.20, 0.00),
    ("FR03", "Wrong or incomplete address",   "Address",    0.14, 0.00),
    ("FR04", "Customer asked to reschedule",  "Customer",   0.13, 0.00),
    ("FR05", "Customer refused",              "Customer",   0.12, 0.80),
    ("FR06", "COD amount not ready",          "Payment",    0.07, 0.00),
    ("FR07", "Out of delivery area",          "Operations", 0.03, 1.00),
    ("FR08", "Damaged parcel",                "Operations", 0.02, 1.00),
]

# ---------------------------------------------------------------------------
# 4. Drivers
# ---------------------------------------------------------------------------
FIRST_NAMES = [
    "Mohammed", "Ahmed", "Abdullah", "Khalid", "Faisal", "Omar", "Yousef", "Saad",
    "Imran", "Bilal", "Hamza", "Usman", "Zubair", "Tariq", "Asif", "Naveed",
    "Rashid", "Salman", "Kamran", "Waqas", "Shahid", "Adnan", "Fahad", "Nasser",
    "Anwar", "Jamal", "Rizwan", "Sajid", "Hassan", "Ali", "Ibrahim", "Mustafa",
    "Arif", "Sohail", "Junaid", "Farhan", "Majid", "Rafiq", "Nadeem", "Zahid",
]
LAST_NAMES = [
    "Al-Harbi", "Al-Qahtani", "Al-Ghamdi", "Al-Zahrani", "Al-Shehri", "Al-Otaibi",
    "Khan", "Hussain", "Ahmed", "Iqbal", "Rehman", "Akhtar", "Siddiqui", "Malik",
    "Qureshi", "Butt", "Chaudhry", "Mirza", "Rahman", "Uddin", "Hossain", "Islam",
    "Nair", "Kumar", "Abbasi", "Farooq", "Javed", "Aslam", "Saleem", "Haider",
]


def build_drivers(stations, cal):
    """Driver roster with join/exit dates, plus a daily roster of who works where."""
    rows = []
    driver_no = 0

    def new_driver(station_code, d_type, join, exit_, role):
        nonlocal driver_no
        driver_no += 1
        vendor = ""
        if d_type == "Outsourced":
            vendor = rng.choice([v[0] for v in VENDORS], p=[v[1] for v in VENDORS])
        name = f"{rng.choice(FIRST_NAMES)} {rng.choice(LAST_NAMES)}"
        rows.append({
            "driver_id": f"DRV{driver_no:04d}",
            "driver_name": name,
            "station_code": station_code,
            "driver_type": d_type,
            "vendor_name": vendor,
            "role": role,
            "join_date": join,
            "exit_date": exit_,
        })

    core_mix = {"Big": ["Company", "Outsourced", "Outsourced"],
                "Small": ["Company", "Outsourced"],
                "Regional": ["Outsourced"],
                "Local": ["Outsourced"]}
    peak_mix = {"Big": 2, "Small": 1, "Regional": 1, "Local": 0}

    # Regional stations in larger cities have a company driver instead of an outsourced one
    company_regional = {"Taif", "Al Ahsa", "Khobar"}

    for st in stations.itertuples():
        mix = list(core_mix[st.station_type])
        if st.station_type == "Regional" and st.city_name in company_regional:
            mix = ["Company"]
        for d_type in mix:
            # Some drivers leave and are replaced (more turnover in outsourced drivers)
            leave_prob = 0.12 if d_type == "Company" else 0.35
            join = START_DATE - pd.Timedelta(days=int(rng.integers(30, 900)))
            if rng.random() < leave_prob:
                exit_ = START_DATE + pd.Timedelta(days=int(rng.integers(60, 640)))
                new_driver(st.station_code, d_type, join, exit_, "Core")
                new_driver(st.station_code, d_type, exit_ + pd.Timedelta(days=1), pd.NaT, "Core")
            else:
                new_driver(st.station_code, d_type, join, pd.NaT, "Core")
        for _ in range(peak_mix[st.station_type]):
            join = START_DATE - pd.Timedelta(days=int(rng.integers(30, 400)))
            new_driver(st.station_code, "Outsourced", join, pd.NaT, "Peak support")

    drivers = pd.DataFrame(rows)

    # Driver-level traits (kept for the simulation, not exported)
    drivers["skill_effect"] = rng.normal(0, 0.025, len(drivers)).clip(-0.06, 0.05)
    vendor_effect = {v[0]: v[2] for v in VENDORS}
    drivers["vendor_effect"] = drivers["vendor_name"].map(vendor_effect).fillna(0.0)
    # A small group of drivers often hand over COD short
    risky = rng.choice(drivers.index[drivers["role"] == "Core"], size=9, replace=False)
    drivers["cod_short_risk"] = False
    drivers.loc[risky, "cod_short_risk"] = True

    # Daily roster: which drivers work at each station on each day
    days = cal[["date", "peak_staffing"]]
    roster_parts = []
    for d in drivers.itertuples():
        start = max(d.join_date, START_DATE)
        end = d.exit_date if pd.notna(d.exit_date) else days["date"].max()
        active = days[(days["date"] >= start) & (days["date"] <= end)]
        if d.role == "Peak support":
            active = active[active["peak_staffing"]]
        roster_parts.append(pd.DataFrame({
            "driver_id": d.driver_id,
            "station_code": d.station_code,
            "date": active["date"].to_numpy(),
            "share_weight": DRIVER_SHARE_WEIGHT[d.driver_type],
            "max_capacity": DRIVER_MAX_CAPACITY[d.driver_type],
        }))
    roster = pd.concat(roster_parts, ignore_index=True)
    return drivers, roster


# ---------------------------------------------------------------------------
# 5. Shipments
# ---------------------------------------------------------------------------
def build_shipments(stations, cal, cities):
    """Expand station-day volumes into individual shipments."""
    hub_days = cal[cal["date"] <= END_DATE][["date", "volume_multiplier", "event_name"]]
    st = stations.merge(cities[["city_name", "days_from_hub"]], on="city_name")
    st["base"] = st["station_type"].map(BASE_VOLUME)

    grid = st[["station_code", "base"]].merge(hub_days, how="cross")
    noise = rng.lognormal(0, 0.07, len(grid))
    grid["n"] = rng.poisson(grid["base"] * grid["volume_multiplier"] * noise)

    idx = np.repeat(np.arange(len(grid)), grid["n"].to_numpy())
    shp = pd.DataFrame({
        "station_code": grid["station_code"].to_numpy()[idx],
        "hub_received_date": grid["date"].to_numpy()[idx],
    })
    n = len(shp)

    # Merchant and payment type
    m_share = np.array([m[3] for m in MERCHANTS])
    m_share = m_share / m_share.sum()
    m_idx = rng.choice(len(MERCHANTS), size=n, p=m_share)
    shp["merchant_id"] = [f"MER{i + 1:03d}" for i in m_idx]
    cod_rate = np.array([m[4] for m in MERCHANTS])[m_idx]
    shp["is_cod"] = rng.random(n) < cod_rate
    median_cod = np.array([m[5] for m in MERCHANTS])[m_idx]
    amount = np.round(rng.lognormal(np.log(median_cod), 0.55), 2)
    shp["cod_amount"] = np.where(shp["is_cod"], np.clip(amount, 15, 6000), 0.0)
    shp["weight_kg"] = np.round(np.clip(rng.lognormal(np.log(0.9), 0.7, n), 0.1, 30), 2)

    # Order created at the merchant 0-2 days before reaching the hub
    created_lag = rng.choice([0, 1, 2], size=n, p=[0.35, 0.5, 0.15])
    created_time = pd.to_timedelta(rng.integers(0, 24 * 3600, n), unit="s")
    shp["created_at"] = shp["hub_received_date"] - pd.to_timedelta(created_lag, unit="D") + created_time

    # Line-haul to the station; occasional one-day delays (more in peaks)
    shp = shp.merge(st[["station_code", "city_name", "days_from_hub", "districts"]], on="station_code")
    peak_day = shp["hub_received_date"].isin(cal.loc[cal["volume_multiplier"] >= 1.6, "date"])
    delay = (rng.random(len(shp)) < np.where(peak_day, 0.12, 0.04)).astype(int)
    shp["promised_date"] = shp["hub_received_date"] + pd.to_timedelta(shp["days_from_hub"], unit="D")
    shp["station_received_date"] = shp["promised_date"] + pd.to_timedelta(delay, unit="D")

    # Delivery district inside the station's coverage area
    district_lists = shp["districts"].str.split("; ")
    pick = rng.random(len(shp))
    shp["delivery_district"] = [lst[int(p * len(lst))] for lst, p in zip(district_lists, pick)]

    # Customers: a pool per station so some customers order repeatedly
    pool = shp["station_code"].map(stations.set_index("station_code")["station_type"].map(
        {"Big": 60000, "Small": 40000, "Regional": 15000, "Local": 8000}))
    shp["customer_id"] = shp["station_code"] + "-C" + (rng.random(len(shp)) * pool).astype(int).astype(str).str.zfill(5)

    shp = shp.drop(columns=["districts", "days_from_hub"])
    shp = shp.sort_values(["hub_received_date", "station_code"]).reset_index(drop=True)
    # Unique 10-digit tracking numbers
    draws = pd.unique(rng.integers(10**9, 10**10, int(len(shp) * 1.05)))[: len(shp)]
    shp["tracking_number"] = "SA" + pd.Series(draws).astype(str).to_numpy()
    return shp


# ---------------------------------------------------------------------------
# 6. Delivery attempts
# ---------------------------------------------------------------------------
def assign_drivers(att_station, att_date, roster):
    """Pick the driver for each attempt, weighted by driver share (company > outsourced)."""
    r = roster.sort_values(["station_code", "date", "driver_id"]).reset_index(drop=True)
    key = r["station_code"] + "|" + r["date"].dt.strftime("%Y%m%d")
    gid, uniq = pd.factorize(key)
    r["gid"] = gid
    r["cumw"] = r.groupby("gid")["share_weight"].cumsum()
    totals = r.groupby("gid")["share_weight"].sum().to_numpy()
    big = 10_000
    global_cum = r["gid"].to_numpy() * big + r["cumw"].to_numpy()

    a_key = pd.Series(att_station) + "|" + pd.Series(att_date).dt.strftime("%Y%m%d")
    a_gid = pd.Index(uniq).get_indexer(a_key)
    if (a_gid < 0).any():
        raise ValueError("Some attempts fall on a day with no active driver at the station")
    target = a_gid * big + rng.random(len(a_gid)) * totals[a_gid]
    pos = np.searchsorted(global_cum, target, side="left")
    return r["driver_id"].to_numpy()[pos]


def build_attempts(shp, cal, roster, drivers, stations):
    """Simulate delivery attempts for every shipment that reached its station."""
    cal_i = cal.set_index("date")

    # --- First attempt date: COD first, prepaid slips when the station is over capacity
    cap = roster.groupby(["station_code", "date"])["max_capacity"].sum().rename("capacity")
    eff = np.where(cal_i["ramadan_day"] > 0, 0.90, 1.0) * np.where(cal_i["is_friday"], 0.72, 1.0)
    eff = pd.Series(eff, index=cal_i.index, name="eff")

    s = shp[["station_code", "station_received_date", "is_cod"]].copy()
    s["rand"] = rng.random(len(s))
    s = s.sort_values(["station_code", "station_received_date", "is_cod", "rand"],
                      ascending=[True, True, False, True])
    s["rank_in_day"] = s.groupby(["station_code", "station_received_date"]).cumcount()
    s = s.join(cap, on=["station_code", "station_received_date"])
    s = s.join(eff, on="station_received_date")
    s["capacity"] = s["capacity"].fillna(0) * s["eff"].fillna(1)
    first_day = (s["rank_in_day"] < s["capacity"]) & (rng.random(len(s)) > 0.025)
    shp["first_attempt_date"] = shp["station_received_date"] + pd.to_timedelta(
        np.where(first_day.reindex(shp.index), 0, 1), unit="D")

    # --- Shipment-level effects used in success probability
    stype = shp["station_code"].map(stations.set_index("station_code")["station_type"])
    station_effect = np.where(shp["station_code"] == "JED02", -0.05, 0.0)
    station_effect = station_effect + np.where(stype == "Local", -0.02, 0.0)
    merchant_seg = shp["merchant_id"].map({f"MER{i + 1:03d}": m[2] for i, m in enumerate(MERCHANTS)})
    merchant_effect = np.where(merchant_seg == "Key Account", -0.015, 0.0)

    reasons = pd.DataFrame(FAILURE_REASONS, columns=["code", "reason", "group", "w", "end_prob"])
    drv = drivers.set_index("driver_id")

    open_idx = np.arange(len(shp))
    next_date = shp["first_attempt_date"].to_numpy().astype("datetime64[D]")
    station_day = shp["station_received_date"].to_numpy().astype("datetime64[D]")
    end_np = np.datetime64(END_DATE.date())

    delivered_date = np.full(len(shp), np.datetime64("NaT", "D"), dtype="datetime64[D]")
    rts_date = np.full(len(shp), np.datetime64("NaT", "D"), dtype="datetime64[D]")
    attempt_count = np.zeros(len(shp), dtype=int)
    parts = []

    for attempt_no in range(1, 6):
        # Only attempts that happen on or before the data cut-off
        sel = open_idx[next_date[open_idx] <= end_np]
        if len(sel) == 0:
            break
        a_date = pd.to_datetime(next_date[sel])
        a_station = shp["station_code"].to_numpy()[sel]
        a_driver = assign_drivers(a_station, a_date, roster)

        ramadan = cal_i.loc[a_date, "ramadan_day"].to_numpy() > 0
        mult = cal_i.loc[a_date, "volume_multiplier"].to_numpy()
        friday = cal_i.loc[a_date, "is_friday"].to_numpy()

        # Attempt time: daytime normally, evening shift in Ramadan
        hours_normal = rng.choice(np.arange(9, 22), size=len(sel),
                                  p=np.array([3, 6, 8, 9, 9, 10, 10, 10, 9, 8, 7, 6, 5]) / 100)
        hours_ramadan = rng.choice(np.arange(12, 24), size=len(sel),
                                   p=np.array([3, 4, 5, 6, 6, 5, 4, 12, 16, 16, 13, 10]) / 100)
        hour = np.where(ramadan, hours_ramadan, hours_normal)
        a_time = a_date + pd.to_timedelta(hour, unit="h") + pd.to_timedelta(rng.integers(0, 3600, len(sel)), unit="s")

        is_cod = shp["is_cod"].to_numpy()[sel]
        base = {1: None, 2: 0.60, 3: 0.50, 4: 0.42, 5: 0.38}[attempt_no]
        p = np.where(is_cod, 0.89, 0.905) if attempt_no == 1 else np.full(len(sel), base)
        p = p - 0.035 * ramadan - 0.045 * (ramadan & (hour < 15))
        p = p - 0.03 * (mult >= 1.6) - 0.02 * friday
        p = p + drv.loc[a_driver, "skill_effect"].to_numpy() + drv.loc[a_driver, "vendor_effect"].to_numpy()
        p = p - 0.02 * (drv.loc[a_driver, "driver_type"].to_numpy() == "Outsourced")
        p = p + station_effect[sel] + merchant_effect[sel]
        success = rng.random(len(sel)) < np.clip(p, 0.05, 0.99)

        # Failure reason (weights depend on the situation)
        w = np.tile(reasons["w"].to_numpy(), (len(sel), 1))
        w[:, 5] = np.where(is_cod, w[:, 5], 0)                                  # COD not ready: COD only
        w[:, 2] = np.where(a_station == "JED02", w[:, 2] * 3.2, w[:, 2])        # address issues
        w[:, 1] = np.where(ramadan, w[:, 1] * 1.4, w[:, 1])                     # not available in Ramadan
        w[:, 4] = np.where(attempt_no >= 2, w[:, 4] * 1.6, w[:, 4])              # refusals rise on re-attempts
        w = w / w.sum(axis=1, keepdims=True)
        r_idx = (rng.random((len(sel), 1)) < w.cumsum(axis=1)).argmax(axis=1)
        reason_code = np.where(success, "", reasons["code"].to_numpy()[r_idx])
        reason_text = np.where(success, "", reasons["reason"].to_numpy()[r_idx])
        ends = (~success) & (rng.random(len(sel)) < reasons["end_prob"].to_numpy()[r_idx])

        # Calls made by the driver on this attempt (max 3)
        calls_fail = np.where(np.isin(r_idx, [0, 1]), 3, rng.choice([1, 2, 3], size=len(sel), p=[0.3, 0.4, 0.3]))
        calls_ok = rng.choice([1, 2, 3], size=len(sel), p=[0.72, 0.20, 0.08])
        calls = np.where(success, calls_ok, calls_fail)

        parts.append(pd.DataFrame({
            "tracking_number": shp["tracking_number"].to_numpy()[sel],
            "attempt_no": attempt_no,
            "attempt_datetime": a_time,
            "driver_id": a_driver,
            "station_code": a_station,
            "calls_made": calls,
            "outcome": np.where(success, "Delivered", "Failed"),
            "failure_reason_code": reason_code,
            "failure_reason": reason_text,
        }))

        attempt_count[sel] += 1
        a_day = next_date[sel]
        delivered_date[sel[success]] = a_day[success]

        # Next step for failed shipments
        failed = sel[~success]
        f_day = a_day[~success]
        f_reason = r_idx[~success]
        gap = np.where(f_reason == 3, rng.choice([1, 2, 3], size=len(failed), p=[0.4, 0.4, 0.2]), 1)
        nxt = f_day + gap.astype("timedelta64[D]")
        window_over = (nxt - station_day[failed]).astype(int) > 6
        stop = ends[~success] | window_over | (attempt_no >= 4)
        # Returned shipments go back on the day after the last attempt
        rts_date[failed[stop]] = f_day[stop] + np.timedelta64(1, "D")
        next_date[failed[~stop]] = nxt[~stop]

        open_idx = np.concatenate([failed[~stop], open_idx[next_date[open_idx] > end_np]])
        open_idx = np.unique(open_idx)
        open_idx = open_idx[np.isnat(delivered_date[open_idx]) & np.isnat(rts_date[open_idx])]

    attempts = pd.concat(parts, ignore_index=True)

    # Final status as of the data cut-off
    shp["delivered_date"] = pd.to_datetime(delivered_date)
    shp["rts_date"] = pd.to_datetime(rts_date)
    shp.loc[shp["rts_date"] > END_DATE, "rts_date"] = END_DATE   # return booked on the last day
    shp["attempt_count"] = attempt_count
    status = np.select(
        [shp["delivered_date"].notna(), shp["rts_date"].notna(),
         shp["station_received_date"] > END_DATE, attempt_count == 0],
        ["Delivered", "Returned to Sender", "In transit", "At station"],
        "Pending re-attempt",
    )
    shp["final_status"] = status
    return shp, attempts


# ---------------------------------------------------------------------------
# 7. COD settlements
# ---------------------------------------------------------------------------
def next_banking_day(dates):
    """Banks are closed on Friday and Saturday: move to the next Sunday-Thursday day."""
    d = pd.Series(dates) + pd.Timedelta(days=1)
    dow = d.dt.dayofweek
    d = d + pd.to_timedelta(np.select([dow == 4, dow == 5], [2, 1], 0), unit="D")
    return d


def build_settlements(shp, attempts, drivers):
    """One row per delivered COD shipment: payment method, handover, pending, deposit."""
    last = attempts[attempts["outcome"] == "Delivered"][["tracking_number", "driver_id"]]
    cod = shp[(shp["final_status"] == "Delivered") & shp["is_cod"]][
        ["tracking_number", "station_code", "delivered_date", "cod_amount"]].merge(last, on="tracking_number")
    n = len(cod)

    # Card (POS) is the main method and grows over time
    t = (cod["delivered_date"] - START_DATE).dt.days / (END_DATE - START_DATE).days
    p_pos = 0.58 + 0.14 * t
    cod["payment_method"] = np.where(rng.random(n) < p_pos, "POS", "Cash")

    risky = cod["driver_id"].map(drivers.set_index("driver_id")["cod_short_risk"]).to_numpy()
    is_cash = (cod["payment_method"] == "Cash").to_numpy()
    short = is_cash & (rng.random(n) < np.where(risky, 0.18, 0.012))

    handed = np.where(short, np.round(cod["cod_amount"] * rng.uniform(0, 0.6, n), 2), cod["cod_amount"])
    clear_days = np.where(risky, rng.geometric(0.06, n), rng.integers(1, 4, n))
    closed = cod["delivered_date"] + pd.to_timedelta(np.where(short, clear_days, 0), unit="D")

    cod["handover_date"] = cod["delivered_date"]
    cod["amount_handed_over"] = handed
    still_pending = short & (closed > END_DATE).to_numpy()
    cod["pending_amount"] = np.where(still_pending, np.round(cod["cod_amount"] - handed, 2), 0.0)
    cod["closed_date"] = closed.where(~still_pending)
    cod["settlement_status"] = np.where(still_pending, "Pending", "Closed")

    # Cash goes to the bank on the next banking day; a few deposits run late
    dep = next_banking_day(cod["closed_date"])
    late = rng.random(n) < 0.05
    dep = dep + pd.to_timedelta(np.where(late, rng.integers(1, 3, n), 0), unit="D")
    dep = dep.where(is_cash & cod["closed_date"].notna())
    dep = dep.where(dep <= END_DATE)
    cod["deposit_date"] = dep

    cod = cod.sort_values("delivered_date").reset_index(drop=True)
    cod.insert(0, "settlement_id", [f"STL{i:08d}" for i in range(1, len(cod) + 1)])
    return cod


# ---------------------------------------------------------------------------
# 8. Add realistic data-quality issues to the raw export
# ---------------------------------------------------------------------------
CITY_VARIANTS = {
    "Riyadh": ["Riyad", "Ar Riyadh", "RIYADH", "riyadh "],
    "Jeddah": ["Jedda", "Jiddah", "JEDDAH", " Jeddah"],
    "Makkah": ["Mecca", "Makkah Al Mukarramah", "makkah"],
    "Madinah": ["Medina", "Al Madinah", "MADINAH"],
    "Dammam": ["Damam", "DAMMAM", "Ad Dammam"],
    "Khamis Mushait": ["Khamis Mushayt", "Khamis"],
    "Al Ahsa": ["Al Hasa", "Hofuf", "Al-Ahsa"],
    "Buraidah": ["Buraydah", "Buraida"],
    "Jazan": ["Jizan", "Gizan"],
    "Hafr Al Batin": ["Hafar Al Batin"],
    "Khobar": ["Al Khobar", "Al-Khobar"],
    "Taif": ["Ta'if", "At Taif"],
}

REASON_VARIANTS = {
    "Customer not answering": ["No answer", "CUSTOMER NOT ANSWERING", "customer not answering"],
    "Customer not available": ["Customer Not Available ", "Not available"],
    "Wrong or incomplete address": ["Wrong address", "Incomplete address"],
    "Customer refused": ["Refused", "CUSTOMER REFUSED"],
}


def make_phone(n):
    """Saudi mobile numbers written in the different ways people type them."""
    core = "5" + pd.Series(rng.integers(0, 10**8, n)).astype(str).str.zfill(8)
    fmt = rng.choice(["intl", "local", "nocode", "plain", "spaced"], size=n, p=[0.45, 0.35, 0.1, 0.05, 0.05])
    out = np.select(
        [fmt == "intl", fmt == "local", fmt == "nocode", fmt == "plain"],
        ["+966" + core, "0" + core, "966" + core, core],
        "+966 " + core.str[:2] + " " + core.str[2:5] + " " + core.str[5:],
    )
    return out


def mess_up_shipments(shp, payment_label):
    raw = shp.copy()
    n = len(raw)

    # City spellings typed differently
    city = raw["city_name"].to_numpy().astype(object)
    pick = rng.random(n) < 0.07
    for c, variants in CITY_VARIANTS.items():
        m = pick & (city == c)
        city[m] = rng.choice(variants, size=m.sum())
    raw["destination_city"] = city

    # Mixed date formats in the created timestamp
    created = raw["created_at"].dt.strftime("%Y-%m-%d %H:%M:%S").to_numpy().astype(object)
    f = rng.random(n)
    m1 = f < 0.04
    m2 = (f >= 0.04) & (f < 0.05)
    created[m1] = raw.loc[m1, "created_at"].dt.strftime("%d/%m/%Y %H:%M").to_numpy()
    created[m2] = raw.loc[m2, "created_at"].dt.strftime("%Y/%m/%d").to_numpy()
    raw["created_at"] = created

    # Payment type labels
    raw["payment_type"] = payment_label

    # COD amount issues: blanks, negatives, text with currency
    amt = raw["cod_amount"].map(lambda x: f"{x:.2f}").to_numpy().astype(object)
    cod_rows = raw["is_cod"].to_numpy()
    r = rng.random(n)
    amt[cod_rows & (r < 0.005)] = ""
    neg = cod_rows & (r >= 0.005) & (r < 0.007)
    amt[neg] = "-" + amt[neg]
    sar = cod_rows & (r >= 0.007) & (r < 0.017)
    amt[sar] = "SAR " + amt[sar]
    raw["cod_amount"] = amt

    # Missing / zero weights
    w = raw["weight_kg"].to_numpy().astype(object)
    r = rng.random(n)
    w[r < 0.003] = None
    w[(r >= 0.003) & (r < 0.004)] = 0
    raw["weight_kg"] = w

    raw["customer_phone"] = make_phone(n)

    # Status labels typed differently
    status = raw["final_status"].to_numpy().astype(object)
    r = rng.random(n)
    status[(status == "Returned to Sender") & (r < 0.3)] = "RTS"
    status[(status == "Delivered") & (r < 0.02)] = "delivered"
    raw["final_status"] = status

    # Duplicated rows from a double export
    dup = raw.sample(frac=0.006, random_state=SEED)
    raw = pd.concat([raw, dup], ignore_index=True).sample(frac=1, random_state=SEED).reset_index(drop=True)
    return raw


def payment_labels(is_cod):
    n = len(is_cod)
    cod_labels = rng.choice(["COD", "cod", "C.O.D", "Cash on Delivery"], size=n, p=[0.9, 0.04, 0.03, 0.03])
    pre_labels = rng.choice(["Prepaid", "PREPAID", "Pre-paid", "prepaid "], size=n, p=[0.9, 0.04, 0.03, 0.03])
    return np.where(is_cod, cod_labels, pre_labels)


def mess_up_attempts(att):
    raw = att.copy()
    n = len(raw)
    raw["attempt_datetime"] = raw["attempt_datetime"].dt.strftime("%Y-%m-%d %H:%M:%S")
    d = raw["driver_id"].to_numpy().astype(object)
    d[rng.random(n) < 0.004] = None
    raw["driver_id"] = d

    reason = raw["failure_reason"].to_numpy().astype(object)
    r = rng.random(n)
    for k, variants in REASON_VARIANTS.items():
        m = (reason == k) & (r < 0.08)
        reason[m] = rng.choice(variants, size=m.sum())
    raw["failure_reason"] = reason

    outcome = raw["outcome"].to_numpy().astype(object)
    r = rng.random(n)
    outcome[r < 0.01] = np.char.upper(outcome[r < 0.01].astype(str))
    outcome[(r >= 0.01) & (r < 0.015)] = np.char.lower(outcome[(r >= 0.01) & (r < 0.015)].astype(str))
    raw["outcome"] = outcome

    dup = raw.sample(frac=0.003, random_state=SEED + 1)
    return pd.concat([raw, dup], ignore_index=True).sample(frac=1, random_state=SEED + 1).reset_index(drop=True)


def mess_up_settlements(stl):
    raw = stl.copy()
    n = len(raw)
    pm = raw["payment_method"].to_numpy().astype(object)
    r = rng.random(n)
    pm[(pm == "Cash") & (r < 0.06)] = rng.choice(["CASH", "cash", "Cash "], size=((pm == "Cash") & (r < 0.06)).sum())
    pos_mask = (pm == "POS") & (r < 0.10)
    pm[pos_mask] = rng.choice(["pos", "Card", "mada", "POS "], size=pos_mask.sum())
    raw["payment_method"] = pm

    for col in ["cod_amount", "amount_handed_over", "pending_amount"]:
        vals = raw[col].map(lambda x: f"{x:.2f}").to_numpy().astype(object)
        m = (rng.random(n) < 0.03) & (raw[col].to_numpy() >= 1000)
        vals[m] = raw.loc[m, col].map(lambda x: f"{x:,.2f}").to_numpy()
        raw[col] = vals

    dup = raw.sample(frac=0.002, random_state=SEED + 2)
    return pd.concat([raw, dup], ignore_index=True).sample(frac=1, random_state=SEED + 2).reset_index(drop=True)


def mess_up_drivers(drv):
    raw = drv.copy()
    n = len(raw)
    names = raw["driver_name"].to_numpy().astype(object)
    r = rng.random(n)
    names[r < 0.08] = np.char.upper(names[r < 0.08].astype(str))
    names[(r >= 0.08) & (r < 0.14)] = np.char.add(np.char.add("  ", names[(r >= 0.08) & (r < 0.14)].astype(str)), " ")
    raw["driver_name"] = names
    dtype = raw["driver_type"].to_numpy().astype(object)
    r = rng.random(n)
    dtype[(dtype == "Company") & (r < 0.2)] = "In-house"
    dtype[(dtype == "Outsourced") & (r < 0.15)] = "Vendor"
    dtype[r > 0.95] = np.char.lower(dtype[r > 0.95].astype(str))
    raw["driver_type"] = dtype
    raw["driver_phone"] = make_phone(n)
    return raw


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    print("Building reference tables...")
    cities, stations = build_reference_tables()
    cal = build_calendar()

    print("Building drivers and daily roster...")
    drivers, roster = build_drivers(stations, cal)

    print("Building shipments...")
    shp = build_shipments(stations, cal, cities)
    print(f"  {len(shp):,} shipments")

    print("Simulating delivery attempts...")
    shp, attempts = build_attempts(shp, cal, roster, drivers, stations)
    print(f"  {len(attempts):,} attempts")

    print("Building COD settlements...")
    stl = build_settlements(shp, attempts, drivers)
    print(f"  {len(stl):,} COD settlements")

    print("Writing raw files with data-quality issues...")
    merchants = pd.DataFrame(
        [(f"MER{i + 1:03d}", m[0], m[1], m[2]) for i, m in enumerate(MERCHANTS)],
        columns=["merchant_id", "merchant_name", "category", "segment"],
    )
    merchants.loc[merchants.index % 5 == 0, "category"] += " "      # stray spaces
    vendors = pd.DataFrame(
        [(f"VEN{i + 1:02d}", v[0]) for i, v in enumerate(VENDORS)], columns=["vendor_id", "vendor_name"])
    reasons = pd.DataFrame(
        [(r[0], r[1], r[2]) for r in FAILURE_REASONS], columns=["reason_code", "reason", "reason_group"])
    events = pd.DataFrame(EVENTS, columns=["event_name", "event_type", "start_date", "end_date"])

    shipments_out = mess_up_shipments(shp, payment_labels(shp["is_cod"].to_numpy()))
    shipments_out = shipments_out[[
        "tracking_number", "merchant_id", "created_at", "hub_received_date", "station_code",
        "destination_city", "delivery_district", "customer_id", "customer_phone", "payment_type",
        "cod_amount", "weight_kg", "promised_date", "station_received_date", "final_status",
        "delivered_date", "rts_date", "attempt_count",
    ]]
    for col in ["hub_received_date", "promised_date", "station_received_date", "delivered_date", "rts_date"]:
        shipments_out[col] = pd.to_datetime(shipments_out[col]).dt.strftime("%Y-%m-%d")

    attempts_out = mess_up_attempts(attempts)
    stl_out = mess_up_settlements(stl)
    for col in ["delivered_date", "handover_date", "closed_date", "deposit_date"]:
        stl_out[col] = pd.to_datetime(stl_out[col]).dt.strftime("%Y-%m-%d")

    drivers_out = mess_up_drivers(drivers)[[
        "driver_id", "driver_name", "driver_phone", "station_code", "driver_type",
        "vendor_name", "role", "join_date", "exit_date"]]
    for col in ["join_date", "exit_date"]:
        drivers_out[col] = pd.to_datetime(drivers_out[col]).dt.strftime("%Y-%m-%d")

    cities.to_csv(RAW_DIR / "cities.csv", index=False)
    stations.to_csv(RAW_DIR / "stations.csv", index=False)
    merchants.to_csv(RAW_DIR / "merchants.csv", index=False)
    vendors.to_csv(RAW_DIR / "vendors.csv", index=False)
    reasons.to_csv(RAW_DIR / "failure_reasons.csv", index=False)
    events.to_csv(RAW_DIR / "calendar_events.csv", index=False)
    drivers_out.to_csv(RAW_DIR / "drivers.csv", index=False)
    shipments_out.to_csv(RAW_DIR / "shipments.csv", index=False)
    attempts_out.to_csv(RAW_DIR / "delivery_attempts.csv", index=False)
    stl_out.to_csv(RAW_DIR / "cod_settlements.csv", index=False)

    print("Done. Files written to", RAW_DIR)


if __name__ == "__main__":
    main()
