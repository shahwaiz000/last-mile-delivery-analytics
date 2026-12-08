-- =============================================================================
-- 02_indexes_and_views.sql
-- Runs after the data is loaded (indexes are faster to build on full tables).
--
-- 1. Date keys on fact tables (integer joins to dim_date)
-- 2. Indexes on foreign keys and dates
-- 3. Reusable views for analysis
--
-- This project uses fictional data generated with Python.
-- It does not contain any real company data.
-- =============================================================================

SET search_path TO bi;

-- -----------------------------------------------------------------------------
-- 1. Date keys
-- -----------------------------------------------------------------------------
UPDATE fact_shipment
SET hub_date_key       = TO_CHAR(hub_received_date, 'YYYYMMDD')::INTEGER,
    delivered_date_key = TO_CHAR(delivered_date, 'YYYYMMDD')::INTEGER;

UPDATE fact_delivery_attempt
SET attempt_date_key = TO_CHAR(attempt_date, 'YYYYMMDD')::INTEGER;

UPDATE fact_cod_settlement
SET delivered_date_key = TO_CHAR(delivered_date, 'YYYYMMDD')::INTEGER;

-- -----------------------------------------------------------------------------
-- 2. Indexes
-- -----------------------------------------------------------------------------
CREATE INDEX ix_shipment_station     ON fact_shipment (station_code);
CREATE INDEX ix_shipment_merchant    ON fact_shipment (merchant_id);
CREATE INDEX ix_shipment_hub_date    ON fact_shipment (hub_received_date);
CREATE INDEX ix_shipment_status      ON fact_shipment (final_status);

CREATE INDEX ix_attempt_driver       ON fact_delivery_attempt (driver_id);
CREATE INDEX ix_attempt_station      ON fact_delivery_attempt (station_code);
CREATE INDEX ix_attempt_date         ON fact_delivery_attempt (attempt_date);
CREATE INDEX ix_attempt_reason       ON fact_delivery_attempt (reason_code);

CREATE INDEX ix_settlement_driver    ON fact_cod_settlement (driver_id);
CREATE INDEX ix_settlement_station   ON fact_cod_settlement (station_code);
CREATE INDEX ix_settlement_date      ON fact_cod_settlement (delivered_date);
CREATE INDEX ix_settlement_status    ON fact_cod_settlement (settlement_status);

-- -----------------------------------------------------------------------------
-- 3. Views
-- -----------------------------------------------------------------------------

-- Shipments with station, city, merchant and calendar details in one place
CREATE OR REPLACE VIEW v_shipment AS
SELECT
    s.*,
    st.station_name,
    st.station_type,
    st.region,
    m.merchant_name,
    m.category        AS merchant_category,
    m.segment         AS merchant_segment,
    d.year,
    d.year_month,
    d.month_period,
    d.season,
    d.is_ramadan
FROM fact_shipment s
JOIN dim_station  st ON st.station_code = s.station_code
JOIN dim_merchant m  ON m.merchant_id   = s.merchant_id
JOIN dim_date     d  ON d.date          = s.hub_received_date;

-- One row per driver per working day: workload and results
CREATE OR REPLACE VIEW v_driver_day AS
SELECT
    a.driver_id,
    dr.driver_name,
    dr.driver_type,
    v.vendor_name,
    a.station_code,
    a.attempt_date,
    COUNT(*)                                          AS attempts,
    COUNT(*) FILTER (WHERE a.outcome = 'Delivered')   AS delivered,
    COUNT(*) FILTER (WHERE a.outcome = 'Failed')      AS failed,
    SUM(a.calls_made)                                 AS calls_made
FROM fact_delivery_attempt a
JOIN dim_driver dr     ON dr.driver_id = a.driver_id
LEFT JOIN dim_vendor v ON v.vendor_id  = dr.vendor_id
WHERE a.driver_id <> 'UNASSIGNED'
GROUP BY a.driver_id, dr.driver_name, dr.driver_type, v.vendor_name, a.station_code, a.attempt_date;

-- COD still owed by drivers at the data cut-off, with age in days
CREATE OR REPLACE VIEW v_cod_pending AS
SELECT
    c.settlement_id,
    c.tracking_number,
    c.driver_id,
    dr.driver_name,
    dr.driver_type,
    c.station_code,
    c.delivered_date,
    c.cod_amount,
    c.amount_handed_over,
    c.pending_amount,
    DATE '2026-11-30' - c.delivered_date AS days_pending
FROM fact_cod_settlement c
JOIN dim_driver dr ON dr.driver_id = c.driver_id
WHERE c.settlement_status = 'Pending';

ANALYZE;
