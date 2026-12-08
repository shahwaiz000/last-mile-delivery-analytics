-- =============================================================================
-- 04_powerbi_prep.sql
-- Prepares the database for the Power BI report.
--
-- 1. City coordinates for the Azure Maps bubble layer
-- 2. v_attempt_summary: delivery attempts grouped to one row per
--    day / driver / station / attempt type / outcome / reason / hour band.
--    Same totals as fact_delivery_attempt, far fewer rows, so the report
--    stays fast on a laptop.
--
-- Safe to run more than once.
--
-- This project uses fictional data generated with Python.
-- It does not contain any real company data.
-- =============================================================================

SET search_path TO bi;

-- -----------------------------------------------------------------------------
-- 1. City coordinates (city centre, WGS84)
-- -----------------------------------------------------------------------------
ALTER TABLE dim_city ADD COLUMN IF NOT EXISTS latitude  NUMERIC(8,5);
ALTER TABLE dim_city ADD COLUMN IF NOT EXISTS longitude NUMERIC(8,5);
ALTER TABLE dim_city ADD COLUMN IF NOT EXISTS country   VARCHAR(20) DEFAULT 'Saudi Arabia';

UPDATE dim_city c
SET latitude = v.lat, longitude = v.lon, country = 'Saudi Arabia'
FROM (VALUES
    ('Riyadh',         24.71360, 46.67530),
    ('Jeddah',         21.48580, 39.19250),
    ('Makkah',         21.38910, 39.85790),
    ('Madinah',        24.46860, 39.61420),
    ('Dammam',         26.43440, 50.10330),
    ('Khobar',         26.21720, 50.19710),
    ('Jubail',         27.01740, 49.62250),
    ('Al Ahsa',        25.38330, 49.58330),
    ('Taif',           21.27030, 40.41580),
    ('Buraidah',       26.32600, 43.97500),
    ('Unaizah',        26.08430, 43.99350),
    ('Hail',           27.52190, 41.69070),
    ('Tabuk',          28.38380, 36.55500),
    ('Abha',           18.21640, 42.50530),
    ('Khamis Mushait', 18.30000, 42.73330),
    ('Najran',         17.49330, 44.12770),
    ('Jazan',          16.88920, 42.55110),
    ('Yanbu',          24.08910, 38.06370),
    ('Al Kharj',       24.15560, 47.33460),
    ('Hafr Al Batin',  28.43280, 45.97080),
    ('Arar',           30.97530, 41.03810),
    ('Sakaka',         29.96970, 40.20640),
    ('Al Baha',        20.01290, 41.46770)
) AS v(city, lat, lon)
WHERE c.city_name = v.city;

-- -----------------------------------------------------------------------------
-- 2. Attempt summary for Power BI
-- -----------------------------------------------------------------------------
DROP VIEW IF EXISTS v_attempt_summary CASCADE;   -- pbi_attempt is rebuilt below
CREATE VIEW v_attempt_summary AS
SELECT
    a.attempt_date,
    a.attempt_date_key,
    a.driver_id,
    a.station_code,
    CASE WHEN a.attempt_no = 1 THEN 'First attempt' ELSE 'Re-attempt' END   AS attempt_type,
    a.outcome,
    a.reason_code,
    CASE WHEN EXTRACT(HOUR FROM a.attempt_datetime) < 12 THEN '1. Morning (before 12)'
         WHEN EXTRACT(HOUR FROM a.attempt_datetime) < 17 THEN '2. Afternoon (12-17)'
         WHEN EXTRACT(HOUR FROM a.attempt_datetime) < 20 THEN '3. Evening (17-20)'
         ELSE '4. Night (20+)' END                                          AS time_band,
    COUNT(*)::INTEGER                                                       AS attempts,
    SUM(a.calls_made)::INTEGER                                              AS calls_made
FROM fact_delivery_attempt a
GROUP BY 1, 2, 3, 4, 5, 6, 7, 8;

-- Quick check: totals must match the detail table
SELECT
    (SELECT COUNT(*) FROM fact_delivery_attempt)        AS detail_attempts,
    (SELECT SUM(attempts) FROM v_attempt_summary)       AS summary_attempts,
    (SELECT COUNT(*) FROM v_attempt_summary)            AS summary_rows,
    (SELECT COUNT(*) FROM dim_city WHERE latitude IS NULL) AS cities_missing_coordinates;

-- -----------------------------------------------------------------------------
-- 3. Views that Power BI imports (one per table in the report model)
--    Only the columns the report needs, so the model stays small.
-- -----------------------------------------------------------------------------

-- Calendar up to the data cut-off, so "vs last year" compares the same days
CREATE OR REPLACE VIEW pbi_calendar AS
SELECT d.*,
       DATE_TRUNC('month', d.date)::DATE                 AS month_start,
       TO_CHAR(d.date, 'Mon YYYY')                       AS month_label
FROM dim_date d
WHERE d.date <= DATE '2026-11-30';

CREATE OR REPLACE VIEW pbi_station AS
SELECT s.station_code,
       s.station_name,
       s.station_code || ' ' || s.station_name           AS station_label,
       s.station_type,
       s.city_name,
       s.region,
       c.country,
       c.latitude,
       c.longitude,
       c.days_from_hub,
       CASE c.days_from_hub WHEN 1 THEN 'Riyadh (D+1)'
                            WHEN 2 THEN 'Near cities (D+2)'
                            ELSE 'Far cities (D+3)' END  AS delivery_promise
FROM dim_station s
JOIN dim_city c ON c.city_name = s.city_name;

CREATE OR REPLACE VIEW pbi_merchant AS
SELECT merchant_id, merchant_name, category, segment
FROM dim_merchant;

CREATE OR REPLACE VIEW pbi_driver AS
SELECT d.driver_id,
       d.driver_name,
       d.driver_id || ' ' || d.driver_name               AS driver_label,
       d.driver_type,
       COALESCE(v.vendor_name,
                CASE WHEN d.driver_type = 'Company' THEN 'Company drivers' ELSE 'Unknown' END) AS supplier,
       d.role,
       d.station_code                                    AS home_station,
       d.join_date,
       d.exit_date,
       d.is_active
FROM dim_driver d
LEFT JOIN dim_vendor v ON v.vendor_id = d.vendor_id;

CREATE OR REPLACE VIEW pbi_failure_reason AS
SELECT reason_code, reason, reason_group
FROM dim_failure_reason;

CREATE OR REPLACE VIEW pbi_shipment AS
SELECT merchant_id,
       station_code,
       payment_type,
       cod_amount,
       hub_received_date,
       station_received_date,
       delivered_date,
       final_status,
       (final_status IN ('Delivered', 'Returned to Sender')) AS is_completed,
       attempt_count,
       is_attempted_first_day,
       is_first_day_delivery,
       is_on_time,
       days_hub_to_delivery
FROM fact_shipment;

CREATE OR REPLACE VIEW pbi_attempt AS
SELECT attempt_date, driver_id, station_code, attempt_type, outcome,
       COALESCE(reason_code, 'NONE') AS reason_code, time_band, attempts, calls_made
FROM v_attempt_summary;

CREATE OR REPLACE VIEW pbi_settlement AS
SELECT driver_id,
       station_code,
       delivered_date,
       payment_method,
       cod_amount,
       amount_handed_over,
       pending_amount,
       settlement_status,
       (amount_handed_over < cod_amount)                          AS is_short,
       closed_date - delivered_date                               AS days_to_close,
       deposit_date,
       deposit_date - closed_date                                 AS days_to_deposit,
       -- next banking day: Thursday closings are deposited Sunday, Friday closings Sunday
       CASE WHEN deposit_date IS NULL THEN NULL
            ELSE deposit_date - closed_date <=
                 CASE EXTRACT(ISODOW FROM closed_date) WHEN 4 THEN 3 WHEN 5 THEN 2 ELSE 1 END
       END                                                        AS is_deposit_on_time
FROM fact_cod_settlement;

-- Failure reason row for successful attempts (keeps the relationship complete)
INSERT INTO dim_failure_reason (reason_code, reason, reason_group)
SELECT 'NONE', 'Delivered (no failure)', 'Delivered'
WHERE NOT EXISTS (SELECT 1 FROM dim_failure_reason WHERE reason_code = 'NONE');

SELECT 'pbi views ready' AS status,
       (SELECT COUNT(*) FROM pbi_calendar)   AS calendar_days,
       (SELECT COUNT(*) FROM pbi_station)    AS stations,
       (SELECT COUNT(*) FROM pbi_driver)     AS drivers;
