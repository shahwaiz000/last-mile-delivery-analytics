# Last-Mile Delivery Analytics

**Python · PostgreSQL · SQL · Power BI (PBIP)**

An end-to-end analytics project for a Saudi last-mile delivery network: 50 delivery stations in 23 cities, about 2.7 million shipments, 3.2 million delivery attempts and 1.5 million COD settlements, from January 2025 to November 2026.

> **This project uses fictional data generated with Python. It does not contain any real company data.**
> The network, volumes and rules are modelled on how last-mile delivery works in Saudi Arabia, based on my experience in the industry. No company data, logo or branding is used.

---

## Business problem

A last-mile delivery company has to answer the same questions every day:

- Are we delivering on time, and where are we failing?
- How do peaks (salary week, Ramadan, White Friday, Eid) affect service?
- Which stations, drivers and vendors need attention?
- Why do deliveries fail, and why do shipments go back to the sender?
- Is the COD cash coming in, and is it reaching the bank on time?

This project builds the full pipeline to answer them, from raw data to a 5-page Power BI report.

## Pipeline

```
01_generate_data.py   →  data/raw/      (realistic data with planted quality issues)
02_clean_data.py      →  data/clean/    (cleaned, validated, cleaning log)
03_load_postgres.py   →  PostgreSQL     (star schema, schema "bi")
03_business_questions →  32 SQL queries (docs/query_results.md)
04_powerbi_prep.sql   →  views for Power BI
powerbi/*.pbip        →  5-page report
```

## Tech stack

| Layer | Tools |
|---|---|
| Data generation and cleaning | Python, pandas, NumPy |
| Database | PostgreSQL (star schema, indexes, views) |
| Analysis | SQL: CTEs, window functions (RANK, DENSE_RANK, NTILE, LAG, FIRST_VALUE, rolling 7-day), FILTER, PERCENTILE_CONT |
| Reporting | Power BI Desktop, PBIP project (TMDL model, PBIR report), DAX |

## How the data was modelled

- **Network:** 1 central sorting hub in Riyadh → line-haul trucks → 50 stations (Big, Small, Regional, Local) → customer.
- **Volume:** a salary-week spike (days 1–7), a quieter month end, Ramadan building up to the year's peak before Eid al-Fitr, then White Friday, 11.11 and 12.12, and sharp drops on Eid holidays. Real Hijri dates are used.
- **Delivery rules:** drivers attempt **COD shipments first**. A driver calls the customer up to 3 times per attempt. Re-attempts are allowed for 7 days, and then the shipment is **returned to sender**.
- **Drivers:** company drivers (company car, about 70–80 shipments a day) and outsourced drivers through 4 vendors (own car, about 40–45 deliveries a day).
- **COD:** about 60% of shipments are COD. Card (POS) payment grows from about 58% to 72%. An order is closed only when it's paid in full, and cash is deposited on the next banking day.
- **Scale:** the data is about a 1-in-20 sample of a full network, so it runs on an 8 GB laptop. Per-driver productivity stays realistic, so the driver roster is scaled down the same way.

## Data model

Star schema in PostgreSQL, schema `bi`:

| Facts | Grain |
|---|---|
| `fact_shipment` | one row per shipment (2.66M) |
| `fact_delivery_attempt` | one row per attempt (3.17M) |
| `fact_cod_settlement` | one row per delivered COD shipment (1.53M) |

| Dimensions |
|---|
| `dim_date` (Saudi week, salary week, Ramadan, events) · `dim_station` · `dim_city` (with latitude and longitude) · `dim_driver` · `dim_vendor` · `dim_merchant` · `dim_failure_reason` |

For Power BI, delivery attempts are summarised by day, driver, station, outcome, reason and time band in `v_attempt_summary`. That's 870K rows instead of 3.17M, with identical totals, so the report stays fast.

## Data cleaning

`02_clean_data.py` fixes 29 types of issue and runs 28 validation checks, all of which pass. The full list, with row counts, is in [`docs/cleaning_log.md`](docs/cleaning_log.md). Highlights:

- 28K duplicate rows removed across the three fact tables
- 148K city spellings standardised (Riyad, JEDDAH, Mecca, Al Hasa…), using the station's city as the trusted source
- 133K timestamps in two other date formats parsed
- Payment labels (cod, C.O.D, Pre-paid, mada, Card…) mapped to COD/Prepaid and Cash/POS
- "SAR 120.00" text and negative amounts fixed, and phone numbers standardised to +9665XXXXXXXX
- **Cross-table recovery:** 7,607 blank COD amounts and 6,220 missing driver IDs filled from the settlement table

## SQL analysis

`sql/03_business_questions.sql` answers 32 business questions in 6 groups: volume and seasonality, network, delivery performance, failures and returns, drivers and vendors, and COD and finance. `scripts/04_run_business_questions.py` runs them and saves the question, SQL and result to [`docs/query_results.md`](docs/query_results.md).

## Power BI report

Five pages, each answering one management question. The report opens on **2026 (Jan–Nov)** and compares it with the same period of 2025.

| Page | Question | What it shows |
|---|---|---|
| **Overview** | How is delivery performing? | 6 KPIs vs same period last year, city map (click to filter), monthly trend vs last year, top and bottom 5 cities, failure reasons |
| **Delivery** | Where and when do we deliver on time? | First-day and on-time rates, Saudi region map, COD vs prepaid, peak seasons, weakest stations, days to deliver, day of month, weekday |
| **Stations** | Which stations lead, and which fall behind? | Top and bottom 5 stations, first-day vs success for every station, ranked station scorecard, success by station type |
| **Returns** | Why do deliveries fail? | Failure reasons, merchants with the highest return rate, time of day, wrong-address stations, return rate vs last year |
| **COD Finance** | Is the cash coming in? | Cash vs card trend, COD by region, pending COD by driver, short cash handovers, next-day deposits |

**KPI definitions**

| KPI | Definition |
|---|---|
| Delivery success | Delivered ÷ completed shipments (delivered + returned to sender) |
| First-day delivery | Delivered on the same day the parcel reaches the station |
| On-time delivery | Delivered by the promised date (D+1 to D+3 depending on the city). It can be lower than first-day delivery, because a truck delay can bring a parcel to the station after its promised date |
| Returned to sender (RTS) | Returned ÷ completed shipments |
| Failed attempts | Delivery attempts that did not end in delivery |
| Short cash handovers | Cash COD orders where the driver handed over less than collected |

**Design notes**
- KPIs compare with **the same period last year** (Jan–Nov vs Jan–Nov), never a full year against a part year.
- The Year and Region slicers stay in step across all pages, and the buttons under the header move between pages.
- One colour rule across the report: **red = delivery success below 93%** (map bubbles, city and station bars, scorecard).
- **Click-to-filter maps:** the Overview map is a scatter chart that plots cities by latitude and longitude on a Saudi outline, so it needs no sign-in or internet. The region map uses Power BI's Shape Map with a custom TopoJSON file of the 13 Saudi regions (Natural Earth, public domain).
- Clicking any visual filters the rest of the page.

![Overview](images/01_overview.png)
![Delivery](images/02_delivery.png)
![Stations](images/03_stations.png)
![Returns](images/04_returns.png)
![COD Finance](images/05_cod_finance.png)

## Key insights

Full detail is in [`docs/insights.md`](docs/insights.md).

1. **Ramadan's last 10 days are the busiest of the year** (7,424 shipments a day in 2026), and first-day delivery falls to 70.4% across Ramadan, against 81.0% on normal days.
2. **The COD-first rule works, but prepaid shipments slip in salary week:** first-day delivery is 81.3% for COD and 70.5% for prepaid.
3. **Darb Logistics** is 5.6 points below the network on first-attempt success.
4. **One-driver stations** (Unaizah, Al Baha) return about **twice as many shipments** as average.
5. **Al Khumrah (Jeddah):** 33.9% of failures are wrong addresses, against 15.0% across the network.
6. **49% of failures** happen because the customer can't be reached.
7. **Card payment rose from 58% to 72%**, and 95% of cash is deposited the next banking day, but 9 drivers hand over cash short on about 18% of their cash orders.

## How to run

Requirements: Python 3.11+, PostgreSQL 15+ and Power BI Desktop (2026 or later).

```bash
pip install -r requirements.txt
python scripts/01_generate_data.py          # ~2 min, writes data/raw/
python scripts/02_clean_data.py             # ~2 min, writes data/clean/ and docs/cleaning_log.md
python scripts/03_load_postgres.py          # asks for the postgres password, builds lastmile_analytics
python scripts/04_run_business_questions.py # writes docs/query_results.md
```

Then open `powerbi/LastMile_Delivery.pbip` in Power BI Desktop and click **Refresh** (Database credentials, user `postgres`).

The data files are not stored in this repository because of their size. The scripts use a fixed seed, so they rebuild exactly the same data.

## Folder structure

```
├── scripts/        Python: generate, clean, load, run queries, build report files
├── sql/            schema, indexes and views, 32 business questions, Power BI views
├── docs/           cleaning log, query results, insights
├── powerbi/        PBIP project (model + report), Saudi map files
├── images/         report screenshots
└── data/           raw and clean CSVs (created by the scripts)
```
