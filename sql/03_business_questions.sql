-- =============================================================================
-- 03_business_questions.sql
-- 32 business questions answered with SQL (CTEs, window functions, aggregates).
--
-- Definitions used throughout
--   Completed shipment   : final_status is Delivered or Returned to Sender
--   Delivery success %   : delivered / completed
--   RTS %                : returned to sender / completed
--   First-day delivery % : delivered on the day it reached the station / completed
--   On-time %            : delivered on or before the promised date / completed
--   Data as of           : 30 Nov 2026
--
-- Each query starts with "-- Qnn:" so scripts/04_run_business_questions.py can
-- run them one by one and save the results to docs/query_results.md.
--
-- This project uses fictional data generated with Python.
-- It does not contain any real company data.
-- =============================================================================

SET search_path TO bi;

-- =============================================================================
-- A. VOLUME AND SEASONALITY
-- =============================================================================

-- Q01: How is the network performing each year? (headline KPIs)
SELECT
    EXTRACT(YEAR FROM hub_received_date)::INT                          AS year,
    COUNT(*)                                                          AS shipments,
    ROUND(100.0 * AVG((final_status = 'Delivered')::INT), 1)          AS delivery_success_pct,
    ROUND(100.0 * AVG((final_status = 'Returned to Sender')::INT), 1) AS rts_pct,
    ROUND(100.0 * AVG(is_first_day_delivery::INT), 1)                 AS first_day_pct,
    ROUND(100.0 * AVG(is_on_time::INT), 1)                            AS on_time_pct,
    ROUND(AVG(attempt_count), 2)                                      AS avg_attempts
FROM fact_shipment
WHERE final_status IN ('Delivered', 'Returned to Sender')
GROUP BY 1
ORDER BY 1;

-- Q02: How did monthly volume grow compared with the same month last year?
WITH monthly AS (
    SELECT DATE_TRUNC('month', hub_received_date)::DATE AS month, COUNT(*) AS shipments
    FROM fact_shipment
    GROUP BY 1
)
SELECT
    month,
    shipments,
    LAG(shipments, 12) OVER (ORDER BY month)                                   AS same_month_last_year,
    ROUND(100.0 * (shipments - LAG(shipments, 12) OVER (ORDER BY month))
          / NULLIF(LAG(shipments, 12) OVER (ORDER BY month), 0), 1)            AS yoy_growth_pct
FROM monthly
ORDER BY month;

-- Q03: Is the salary week (days 1-7) really busier? Average shipments per day by month period
SELECT
    d.month_period,
    COUNT(*)                                   AS shipments,
    COUNT(DISTINCT s.hub_received_date)        AS days,
    ROUND(COUNT(*)::NUMERIC / COUNT(DISTINCT s.hub_received_date)) AS avg_shipments_per_day
FROM fact_shipment s
JOIN dim_date d ON d.date = s.hub_received_date
GROUP BY d.month_period
ORDER BY avg_shipments_per_day DESC;

-- Q04: Which season is the busiest, and does service quality drop?
SELECT
    d.season,
    COUNT(DISTINCT s.hub_received_date)                                   AS days,
    ROUND(COUNT(*)::NUMERIC / COUNT(DISTINCT s.hub_received_date))        AS avg_shipments_per_day,
    ROUND(100.0 * AVG(s.is_first_day_delivery::INT)
          FILTER (WHERE s.final_status IN ('Delivered', 'Returned to Sender')), 1) AS first_day_pct
FROM fact_shipment s
JOIN dim_date d ON d.date = s.hub_received_date
GROUP BY d.season
ORDER BY avg_shipments_per_day DESC;

-- Q05: How does volume build up through Ramadan? (first, middle and last 10 days)
WITH ramadan_days AS (
    SELECT date,
           year,
           ROW_NUMBER() OVER (PARTITION BY year ORDER BY date) AS ramadan_day
    FROM dim_date
    WHERE is_ramadan
),
daily AS (
    SELECT hub_received_date AS date, COUNT(*) AS shipments
    FROM fact_shipment
    GROUP BY 1
)
SELECT
    r.year,
    CASE WHEN r.ramadan_day <= 10 THEN '1. Days 1-10'
         WHEN r.ramadan_day <= 20 THEN '2. Days 11-20'
         ELSE '3. Days 21-end' END              AS ramadan_part,
    ROUND(AVG(dl.shipments))                    AS avg_shipments_per_day
FROM ramadan_days r
JOIN daily dl ON dl.date = r.date
GROUP BY 1, 2
ORDER BY 1, 2;

-- Q06: What were the 10 busiest days, and what was happening?
SELECT *
FROM (
    SELECT
        s.hub_received_date,
        d.weekday_name,
        COALESCE(NULLIF(d.event_name, ''), d.month_period) AS context,
        COUNT(*)                                           AS shipments,
        RANK() OVER (ORDER BY COUNT(*) DESC)               AS busiest_rank
    FROM fact_shipment s
    JOIN dim_date d ON d.date = s.hub_received_date
    GROUP BY s.hub_received_date, d.weekday_name, d.event_name, d.month_period
) ranked
WHERE busiest_rank <= 10
ORDER BY busiest_rank;

-- =============================================================================
-- B. NETWORK: CITIES AND STATIONS
-- =============================================================================

-- Q07: Which cities carry the most volume? (share of total)
SELECT
    destination_city                                         AS city,
    COUNT(*)                                                 AS shipments,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1)       AS share_pct,
    ROUND(100.0 * SUM(COUNT(*)) OVER (ORDER BY COUNT(*) DESC)
          / SUM(COUNT(*)) OVER (), 1)                        AS cumulative_share_pct
FROM fact_shipment
GROUP BY destination_city
ORDER BY shipments DESC
LIMIT 10;

-- Q08: How does each station rank on first-day delivery within its station type?
SELECT
    st.station_type,
    s.station_code,
    st.station_name,
    COUNT(*)                                                        AS completed,
    ROUND(100.0 * AVG(s.is_first_day_delivery::INT), 1)             AS first_day_pct,
    RANK() OVER (PARTITION BY st.station_type
                 ORDER BY AVG(s.is_first_day_delivery::INT) DESC)   AS rank_in_type
FROM fact_shipment s
JOIN dim_station st ON st.station_code = s.station_code
WHERE s.final_status IN ('Delivered', 'Returned to Sender')
  AND st.station_type IN ('Big', 'Small')
GROUP BY st.station_type, s.station_code, st.station_name
ORDER BY st.station_type, rank_in_type;

-- Q09: Which stations return the most shipments to the sender?
WITH station_rts AS (
    SELECT
        s.station_code,
        st.station_name,
        st.city_name,
        COUNT(*)                                                       AS completed,
        ROUND(100.0 * AVG((s.final_status = 'Returned to Sender')::INT), 2) AS rts_pct
    FROM fact_shipment s
    JOIN dim_station st ON st.station_code = s.station_code
    WHERE s.final_status IN ('Delivered', 'Returned to Sender')
    GROUP BY s.station_code, st.station_name, st.city_name
)
SELECT *, ROUND(rts_pct - AVG(rts_pct) OVER (), 2) AS vs_network_avg_pts
FROM station_rts
ORDER BY rts_pct DESC
LIMIT 5;

-- Q10: Are Riyadh shipments (D+1) more on time than shipments trucked to other cities?
SELECT
    c.days_from_hub                                        AS promised_days,
    CASE WHEN c.days_from_hub = 1 THEN 'Riyadh (D+1)'
         WHEN c.days_from_hub = 2 THEN 'Near cities (D+2)'
         ELSE 'Far cities (D+3)' END                       AS route,
    COUNT(*)                                               AS completed,
    ROUND(100.0 * AVG(s.is_on_time::INT), 1)               AS on_time_pct,
    ROUND(100.0 * AVG(s.is_first_day_delivery::INT), 1)    AS first_day_pct,
    ROUND(100.0 * AVG((s.station_received_date > s.promised_date)::INT), 1) AS linehaul_late_pct
FROM fact_shipment s
JOIN dim_city c ON c.city_name = s.destination_city
WHERE s.final_status IN ('Delivered', 'Returned to Sender')
GROUP BY c.days_from_hub
ORDER BY c.days_from_hub;

-- Q11: Running total of shipments through 2026 (year-to-date)
WITH monthly AS (
    SELECT DATE_TRUNC('month', hub_received_date)::DATE AS month, COUNT(*) AS shipments
    FROM fact_shipment
    WHERE hub_received_date >= DATE '2026-01-01'
    GROUP BY 1
)
SELECT
    month,
    shipments,
    SUM(shipments) OVER (ORDER BY month) AS ytd_shipments
FROM monthly
ORDER BY month;

-- =============================================================================
-- C. DELIVERY PERFORMANCE
-- =============================================================================

-- Q12: Do drivers really deliver COD first? First-day delivery by payment type and month period
SELECT
    d.month_period,
    ROUND(100.0 * AVG(s.is_first_day_delivery::INT) FILTER (WHERE s.is_cod), 1)     AS cod_first_day_pct,
    ROUND(100.0 * AVG(s.is_first_day_delivery::INT) FILTER (WHERE NOT s.is_cod), 1) AS prepaid_first_day_pct,
    ROUND(100.0 * AVG(s.is_attempted_first_day::INT) FILTER (WHERE s.is_cod), 1)    AS cod_attempted_day1_pct,
    ROUND(100.0 * AVG(s.is_attempted_first_day::INT) FILTER (WHERE NOT s.is_cod), 1) AS prepaid_attempted_day1_pct
FROM fact_shipment s
JOIN dim_date d ON d.date = s.station_received_date
WHERE s.final_status IN ('Delivered', 'Returned to Sender')
GROUP BY d.month_period
ORDER BY d.month_period DESC;

-- Q13: How much does each extra attempt help?
SELECT
    attempt_no,
    COUNT(*)                                                   AS attempts,
    ROUND(100.0 * AVG((outcome = 'Delivered')::INT), 1)        AS success_pct,
    ROUND(100.0 * COUNT(*) / FIRST_VALUE(COUNT(*)) OVER (ORDER BY attempt_no), 1) AS pct_of_first_attempts
FROM fact_delivery_attempt
GROUP BY attempt_no
ORDER BY attempt_no;

-- Q14: When are first attempts most successful? Hour of day, Ramadan vs normal
SELECT
    EXTRACT(HOUR FROM a.attempt_datetime)::INT                       AS hour,
    COUNT(*) FILTER (WHERE NOT d.is_ramadan)                         AS normal_attempts,
    ROUND(100.0 * AVG((a.outcome = 'Delivered')::INT) FILTER (WHERE NOT d.is_ramadan), 1) AS normal_success_pct,
    COUNT(*) FILTER (WHERE d.is_ramadan)                             AS ramadan_attempts,
    ROUND(100.0 * AVG((a.outcome = 'Delivered')::INT) FILTER (WHERE d.is_ramadan), 1)     AS ramadan_success_pct
FROM fact_delivery_attempt a
JOIN dim_date d ON d.date = a.attempt_date
WHERE a.attempt_no = 1
GROUP BY 1
ORDER BY 1;

-- Q15: How long does delivery take from the hub? (distribution)
SELECT
    days_hub_to_delivery,
    COUNT(*)                                                  AS delivered,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1)        AS share_pct,
    ROUND(100.0 * SUM(COUNT(*)) OVER (ORDER BY days_hub_to_delivery)
          / SUM(COUNT(*)) OVER (), 1)                         AS cumulative_pct
FROM fact_shipment
WHERE final_status = 'Delivered'
GROUP BY days_hub_to_delivery
ORDER BY days_hub_to_delivery;

-- Q16: 7-day rolling first-day delivery rate, 1-23 Nov 2026 (later days are still completing)
WITH daily AS (
    SELECT
        station_received_date                               AS day,
        COUNT(*)                                            AS completed,
        SUM(is_first_day_delivery::INT)                     AS first_day
    FROM fact_shipment
    WHERE final_status IN ('Delivered', 'Returned to Sender')
      AND station_received_date BETWEEN DATE '2026-10-26' AND DATE '2026-11-23'
    GROUP BY 1
)
SELECT
    day,
    ROUND(100.0 * first_day / completed, 1)                 AS first_day_pct,
    ROUND(100.0 * SUM(first_day) OVER w / SUM(completed) OVER w, 1) AS rolling_7d_pct
FROM daily
WINDOW w AS (ORDER BY day ROWS BETWEEN 6 PRECEDING AND CURRENT ROW)
ORDER BY day
OFFSET 6;

-- =============================================================================
-- D. FAILED DELIVERIES AND RETURNS
-- =============================================================================

-- Q17: Why do delivery attempts fail?
SELECT
    r.reason_group,
    r.reason,
    COUNT(*)                                             AS failed_attempts,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1)   AS share_pct
FROM fact_delivery_attempt a
JOIN dim_failure_reason r ON r.reason_code = a.reason_code
WHERE a.outcome = 'Failed'
GROUP BY r.reason_group, r.reason
ORDER BY failed_attempts DESC;

-- Q18: Which stations have an address problem? Share of failures caused by wrong address
WITH station_fail AS (
    SELECT
        a.station_code,
        COUNT(*)                                       AS failed_attempts,
        COUNT(*) FILTER (WHERE a.reason_code = 'FR03') AS wrong_address
    FROM fact_delivery_attempt a
    WHERE a.outcome = 'Failed'
    GROUP BY a.station_code
)
SELECT
    sf.station_code,
    st.station_name,
    st.city_name,
    sf.failed_attempts,
    ROUND(100.0 * sf.wrong_address / sf.failed_attempts, 1) AS wrong_address_pct,
    ROUND(100.0 * SUM(sf.wrong_address) OVER () / SUM(sf.failed_attempts) OVER (), 1) AS network_pct
FROM station_fail sf
JOIN dim_station st ON st.station_code = sf.station_code
ORDER BY wrong_address_pct DESC
LIMIT 5;

-- Q19: Which merchants have the highest return rate?
SELECT
    m.merchant_name,
    m.segment,
    COUNT(*)                                                           AS completed,
    ROUND(100.0 * AVG((s.final_status = 'Returned to Sender')::INT), 2) AS rts_pct,
    ROUND(100.0 * AVG(s.is_cod::INT), 1)                                AS cod_share_pct
FROM fact_shipment s
JOIN dim_merchant m ON m.merchant_id = s.merchant_id
WHERE s.final_status IN ('Delivered', 'Returned to Sender')
GROUP BY m.merchant_name, m.segment
ORDER BY rts_pct DESC
LIMIT 8;

-- Q20: Are COD shipments returned more often than prepaid?
SELECT
    payment_type,
    COUNT(*)                                                           AS completed,
    ROUND(100.0 * AVG((final_status = 'Returned to Sender')::INT), 2)  AS rts_pct,
    ROUND(AVG(attempt_count), 2)                                       AS avg_attempts
FROM fact_shipment
WHERE final_status IN ('Delivered', 'Returned to Sender')
GROUP BY payment_type;

-- Q21: How hard do drivers try before marking a failure? Calls per attempt
SELECT
    a.outcome,
    COALESCE(r.reason, '-')                     AS reason,
    COUNT(*)                                    AS attempts,
    ROUND(AVG(a.calls_made), 2)                 AS avg_calls,
    ROUND(100.0 * AVG((a.calls_made = 3)::INT), 1) AS three_calls_pct
FROM fact_delivery_attempt a
LEFT JOIN dim_failure_reason r ON r.reason_code = a.reason_code
GROUP BY a.outcome, r.reason
ORDER BY a.outcome, attempts DESC;

-- =============================================================================
-- E. DRIVERS AND VENDORS
-- =============================================================================

-- Q22: Company vs outsourced drivers: workload and results per working day
SELECT
    driver_type,
    COUNT(DISTINCT driver_id)                         AS drivers,
    ROUND(AVG(attempts), 1)                           AS avg_attempts_per_day,
    ROUND(AVG(delivered), 1)                          AS avg_delivered_per_day,
    ROUND(100.0 * SUM(delivered) / SUM(attempts), 1)  AS success_pct
FROM v_driver_day
GROUP BY driver_type;

-- Q23: Which outsourced vendor performs best on first attempts?
WITH vendor_perf AS (
    SELECT
        COALESCE(v.vendor_name, 'Company drivers')            AS supplier,
        COUNT(DISTINCT a.driver_id)                           AS drivers,
        COUNT(*)                                              AS first_attempts,
        AVG((a.outcome = 'Delivered')::INT)                   AS success_rate
    FROM fact_delivery_attempt a
    JOIN dim_driver dr     ON dr.driver_id = a.driver_id
    LEFT JOIN dim_vendor v ON v.vendor_id  = dr.vendor_id
    WHERE a.attempt_no = 1 AND a.driver_id <> 'UNASSIGNED'
    GROUP BY 1
)
SELECT
    supplier,
    drivers,
    first_attempts,
    ROUND(100.0 * success_rate, 1)                                        AS first_attempt_success_pct,
    ROUND(100.0 * (success_rate - SUM(success_rate * first_attempts) OVER ()
                   / SUM(first_attempts) OVER ()), 1)                     AS vs_network_pts
FROM vendor_perf
ORDER BY success_rate DESC;

-- Q24: Top 10 drivers by deliveries per working day (core drivers, at least 100 working days)
SELECT *
FROM (
    SELECT
        dd.driver_id,
        dd.driver_name,
        dd.driver_type,
        dd.station_code,
        COUNT(*)                                          AS working_days,
        ROUND(AVG(dd.delivered), 1)                       AS avg_delivered_per_day,
        ROUND(100.0 * SUM(dd.delivered) / SUM(dd.attempts), 1) AS success_pct,
        RANK() OVER (ORDER BY AVG(dd.delivered) DESC)     AS productivity_rank
    FROM v_driver_day dd
    JOIN dim_driver dr ON dr.driver_id = dd.driver_id
    WHERE dr.role = 'Core'
    GROUP BY dd.driver_id, dd.driver_name, dd.driver_type, dd.station_code
    HAVING COUNT(*) >= 100
) ranked
WHERE productivity_rank <= 10
ORDER BY productivity_rank;

-- Q25: Which drivers need coaching? Lowest first-attempt success, with quartile
WITH driver_perf AS (
    SELECT
        a.driver_id,
        dr.driver_name,
        dr.driver_type,
        COALESCE(v.vendor_name, '-')                       AS vendor,
        COUNT(*)                                           AS first_attempts,
        ROUND(100.0 * AVG((a.outcome = 'Delivered')::INT), 1) AS success_pct
    FROM fact_delivery_attempt a
    JOIN dim_driver dr     ON dr.driver_id = a.driver_id
    LEFT JOIN dim_vendor v ON v.vendor_id  = dr.vendor_id
    WHERE a.attempt_no = 1 AND dr.role = 'Core'
    GROUP BY a.driver_id, dr.driver_name, dr.driver_type, v.vendor_name
    HAVING COUNT(*) >= 1000
)
SELECT *, NTILE(4) OVER (ORDER BY success_pct DESC) AS quartile   -- 4 = weakest quarter
FROM driver_perf
ORDER BY success_pct
LIMIT 10;

-- Q26: Whose performance changed most? Last 3 months vs the 3 months before
WITH periods AS (
    SELECT
        a.driver_id,
        AVG((a.outcome = 'Delivered')::INT) FILTER (WHERE a.attempt_date >= DATE '2026-09-01') AS recent,
        AVG((a.outcome = 'Delivered')::INT) FILTER (WHERE a.attempt_date >= DATE '2026-06-01'
                                                      AND a.attempt_date <  DATE '2026-09-01') AS previous,
        COUNT(*) FILTER (WHERE a.attempt_date >= DATE '2026-09-01')                            AS recent_attempts
    FROM fact_delivery_attempt a
    WHERE a.attempt_no = 1 AND a.driver_id <> 'UNASSIGNED'
    GROUP BY a.driver_id
)
SELECT
    p.driver_id,
    dr.driver_name,
    dr.station_code,
    ROUND(100.0 * p.previous, 1)                AS jun_aug_success_pct,
    ROUND(100.0 * p.recent, 1)                  AS sep_nov_success_pct,
    ROUND(100.0 * (p.recent - p.previous), 1)   AS change_pts
FROM periods p
JOIN dim_driver dr ON dr.driver_id = p.driver_id
WHERE p.previous IS NOT NULL AND p.recent_attempts >= 500
ORDER BY ABS(p.recent - p.previous) DESC
LIMIT 10;

-- =============================================================================
-- F. COD AND FINANCE
-- =============================================================================

-- Q27: How much COD is collected each month, and how fast is POS (card) growing?
SELECT
    DATE_TRUNC('month', delivered_date)::DATE                               AS month,
    COUNT(*)                                                                AS cod_orders,
    ROUND(SUM(cod_amount))                                                  AS cod_collected_sar,
    ROUND(SUM(cod_amount) FILTER (WHERE payment_method = 'Cash'))           AS cash_sar,
    ROUND(SUM(cod_amount) FILTER (WHERE payment_method = 'POS'))            AS pos_sar,
    ROUND(100.0 * AVG((payment_method = 'POS')::INT), 1)                    AS pos_share_pct
FROM fact_cod_settlement
GROUP BY 1
ORDER BY 1;

-- Q28: Does cash reach the bank on time? Days from closing to deposit
WITH cash AS (
    SELECT
        closed_date,
        deposit_date,
        deposit_date - closed_date                               AS calendar_days,
        -- next banking day: Thu closings deposit on Sun, Fri on Sun, others next day
        CASE EXTRACT(ISODOW FROM closed_date)
             WHEN 4 THEN 3 WHEN 5 THEN 2 ELSE 1 END              AS expected_days
    FROM fact_cod_settlement
    WHERE payment_method = 'Cash' AND deposit_date IS NOT NULL
)
SELECT
    CASE WHEN calendar_days <= expected_days THEN 'Next banking day'
         WHEN calendar_days <= expected_days + 1 THEN '1 day late'
         ELSE '2+ days late' END                                 AS deposit_timing,
    COUNT(*)                                                     AS cash_orders,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1)           AS share_pct
FROM cash
GROUP BY 1
ORDER BY 1 DESC;

-- Q29: Who still owes COD at the cut-off (30 Nov 2026)?
SELECT
    driver_id,
    driver_name,
    driver_type,
    station_code,
    COUNT(*)                     AS pending_orders,
    ROUND(SUM(pending_amount))   AS pending_sar,
    MAX(days_pending)            AS oldest_days
FROM v_cod_pending
GROUP BY driver_id, driver_name, driver_type, station_code
ORDER BY pending_sar DESC
LIMIT 10;

-- Q30: Which drivers hand over cash short most often? (repeat shortfalls)
WITH cash AS (
    SELECT
        c.driver_id,
        COUNT(*)                                                         AS cash_orders,
        COUNT(*) FILTER (WHERE c.amount_handed_over < c.cod_amount)      AS short_handovers,
        AVG(c.closed_date - c.delivered_date)
            FILTER (WHERE c.amount_handed_over < c.cod_amount)           AS avg_days_to_clear
    FROM fact_cod_settlement c
    WHERE c.payment_method = 'Cash'
    GROUP BY c.driver_id
)
SELECT
    c.driver_id,
    dr.driver_name,
    dr.driver_type,
    dr.station_code,
    c.cash_orders,
    c.short_handovers,
    ROUND(100.0 * c.short_handovers / c.cash_orders, 1)   AS short_pct,
    ROUND(c.avg_days_to_clear, 1)                         AS avg_days_to_clear,
    DENSE_RANK() OVER (ORDER BY 1.0 * c.short_handovers / c.cash_orders DESC) AS risk_rank
FROM cash c
JOIN dim_driver dr ON dr.driver_id = c.driver_id
WHERE c.cash_orders >= 200
ORDER BY risk_rank
LIMIT 10;

-- Q31: How long do short handovers take to clear, company vs outsourced?
SELECT
    dr.driver_type,
    COUNT(*)                                                     AS short_handovers,
    ROUND(AVG(c.closed_date - c.delivered_date), 1)              AS avg_days_to_clear,
    PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY c.closed_date - c.delivered_date) AS median_days,
    MAX(c.closed_date - c.delivered_date)                        AS max_days
FROM fact_cod_settlement c
JOIN dim_driver dr ON dr.driver_id = c.driver_id
WHERE c.amount_handed_over < c.cod_amount AND c.closed_date IS NOT NULL
GROUP BY dr.driver_type;

-- Q32: What is a typical COD order worth in each merchant category?
SELECT
    m.category,
    COUNT(*)                                                               AS cod_orders,
    ROUND(AVG(c.cod_amount), 2)                                            AS avg_cod_sar,
    ROUND(PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY c.cod_amount)::NUMERIC, 2) AS median_cod_sar,
    ROUND(100.0 * SUM(c.cod_amount) / SUM(SUM(c.cod_amount)) OVER (), 1)   AS share_of_cod_value_pct
FROM fact_cod_settlement c
JOIN fact_shipment s ON s.tracking_number = c.tracking_number
JOIN dim_merchant m  ON m.merchant_id     = s.merchant_id
GROUP BY m.category
ORDER BY share_of_cod_value_pct DESC;
