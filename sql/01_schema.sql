-- =============================================================================
-- 01_schema.sql
-- Last-Mile Delivery Analytics: star schema in PostgreSQL
--
-- Database : lastmile_analytics
-- Schema   : bi
--
-- Design
--   7 dimension tables  (who / where / when / why)
--   3 fact tables       (what happened)
--     fact_shipment          one row per shipment     (grain: tracking number)
--     fact_delivery_attempt  one row per attempt      (grain: tracking number + attempt no)
--     fact_cod_settlement    one row per delivered COD shipment
--
-- This project uses fictional data generated with Python.
-- It does not contain any real company data.
-- =============================================================================

DROP SCHEMA IF EXISTS bi CASCADE;
CREATE SCHEMA bi;
SET search_path TO bi;

-- -----------------------------------------------------------------------------
-- Dimensions
-- -----------------------------------------------------------------------------

-- Calendar: one row per day, Saudi working week (Sunday = 1), events and seasons
CREATE TABLE dim_date (
    date_key        INTEGER      PRIMARY KEY,          -- e.g. 20260315
    date            DATE         NOT NULL UNIQUE,
    year            SMALLINT     NOT NULL,
    quarter         VARCHAR(2)   NOT NULL,
    month_no        SMALLINT     NOT NULL,
    month_name      VARCHAR(3)   NOT NULL,
    year_month      VARCHAR(7)   NOT NULL,
    day_of_month    SMALLINT     NOT NULL,
    weekday_no      SMALLINT     NOT NULL,             -- Sunday = 1 ... Saturday = 7
    weekday_name    VARCHAR(3)   NOT NULL,
    is_weekend      BOOLEAN      NOT NULL,             -- Friday and Saturday
    month_period    VARCHAR(20)  NOT NULL,             -- Salary week (1-7) / Mid month / Month end
    event_name      VARCHAR(40),
    event_type      VARCHAR(10),                       -- Peak / Sale / Holiday
    is_ramadan      BOOLEAN      NOT NULL,
    season          VARCHAR(15)  NOT NULL              -- Ramadan / White Friday / Holiday / Normal
);

CREATE TABLE dim_city (
    city_name       VARCHAR(30)  PRIMARY KEY,
    region          VARCHAR(30)  NOT NULL,
    days_from_hub   SMALLINT     NOT NULL,             -- promised delivery days from the central hub
    city_code       VARCHAR(3)   NOT NULL UNIQUE
);

CREATE TABLE dim_station (
    station_code    VARCHAR(5)   PRIMARY KEY,          -- e.g. RUH03
    station_name    VARCHAR(40)  NOT NULL,
    city_name       VARCHAR(30)  NOT NULL REFERENCES dim_city (city_name),
    region          VARCHAR(30)  NOT NULL,
    station_type    VARCHAR(10)  NOT NULL CHECK (station_type IN ('Big', 'Small', 'Regional', 'Local')),
    districts       VARCHAR(200) NOT NULL,
    opened_date     DATE         NOT NULL
);

CREATE TABLE dim_merchant (
    merchant_id     VARCHAR(6)   PRIMARY KEY,
    merchant_name   VARCHAR(40)  NOT NULL,
    category        VARCHAR(30)  NOT NULL,
    segment         VARCHAR(15)  NOT NULL              -- Key Account / Large / Medium / Small
);

CREATE TABLE dim_vendor (
    vendor_id       VARCHAR(5)   PRIMARY KEY,
    vendor_name     VARCHAR(40)  NOT NULL UNIQUE
);

CREATE TABLE dim_driver (
    driver_id       VARCHAR(10)  PRIMARY KEY,
    driver_name     VARCHAR(60)  NOT NULL,
    driver_phone    VARCHAR(13),
    station_code    VARCHAR(5)   REFERENCES dim_station (station_code),
    driver_type     VARCHAR(10)  NOT NULL CHECK (driver_type IN ('Company', 'Outsourced', 'Unknown')),
    vendor_id       VARCHAR(5)   REFERENCES dim_vendor (vendor_id),   -- outsourced drivers only
    role            VARCHAR(15)  NOT NULL,                             -- Core / Peak support
    join_date       DATE,
    exit_date       DATE,
    is_active       BOOLEAN      NOT NULL
);

CREATE TABLE dim_failure_reason (
    reason_code     VARCHAR(4)   PRIMARY KEY,
    reason          VARCHAR(40)  NOT NULL UNIQUE,
    reason_group    VARCHAR(15)  NOT NULL              -- Customer / Address / Payment / Operations
);

-- -----------------------------------------------------------------------------
-- Facts
-- -----------------------------------------------------------------------------

CREATE TABLE fact_shipment (
    tracking_number         VARCHAR(12)   PRIMARY KEY,
    merchant_id             VARCHAR(6)    NOT NULL REFERENCES dim_merchant (merchant_id),
    station_code            VARCHAR(5)    NOT NULL REFERENCES dim_station (station_code),
    destination_city        VARCHAR(30)   NOT NULL REFERENCES dim_city (city_name),
    delivery_district       VARCHAR(40)   NOT NULL,
    customer_id             VARCHAR(14)   NOT NULL,
    customer_phone          VARCHAR(13),
    payment_type            VARCHAR(7)    NOT NULL CHECK (payment_type IN ('COD', 'Prepaid')),
    is_cod                  BOOLEAN       NOT NULL,
    cod_amount              NUMERIC(10,2),                -- 0 for prepaid; empty if unknown
    weight_kg               NUMERIC(6,2),
    created_at              TIMESTAMP     NOT NULL,
    hub_received_date       DATE          NOT NULL,
    promised_date           DATE          NOT NULL,
    station_received_date   DATE          NOT NULL,
    first_attempt_date      DATE,
    delivered_date          DATE,
    rts_date                DATE,
    final_status            VARCHAR(20)   NOT NULL,
    attempt_count           SMALLINT      NOT NULL,
    is_attempted_first_day  BOOLEAN       NOT NULL,
    is_first_day_delivery   BOOLEAN       NOT NULL,
    is_on_time              BOOLEAN       NOT NULL,
    days_hub_to_delivery    SMALLINT,
    -- Integer date keys for fast joins to dim_date (filled after loading)
    hub_date_key            INTEGER,
    delivered_date_key      INTEGER
);

CREATE TABLE fact_delivery_attempt (
    tracking_number     VARCHAR(12)   NOT NULL REFERENCES fact_shipment (tracking_number),
    attempt_no          SMALLINT      NOT NULL,
    attempt_datetime    TIMESTAMP     NOT NULL,
    attempt_date        DATE          NOT NULL,
    driver_id           VARCHAR(10)   NOT NULL REFERENCES dim_driver (driver_id),
    station_code        VARCHAR(5)    NOT NULL REFERENCES dim_station (station_code),
    calls_made          SMALLINT      NOT NULL CHECK (calls_made BETWEEN 1 AND 3),
    outcome             VARCHAR(10)   NOT NULL CHECK (outcome IN ('Delivered', 'Failed')),
    reason_code         VARCHAR(4)    REFERENCES dim_failure_reason (reason_code),
    attempt_date_key    INTEGER,
    PRIMARY KEY (tracking_number, attempt_no)
);

CREATE TABLE fact_cod_settlement (
    settlement_id       VARCHAR(11)   PRIMARY KEY,
    tracking_number     VARCHAR(12)   NOT NULL UNIQUE REFERENCES fact_shipment (tracking_number),
    driver_id           VARCHAR(10)   NOT NULL REFERENCES dim_driver (driver_id),
    station_code        VARCHAR(5)    NOT NULL REFERENCES dim_station (station_code),
    delivered_date      DATE          NOT NULL,
    payment_method      VARCHAR(4)    NOT NULL CHECK (payment_method IN ('Cash', 'POS')),
    cod_amount          NUMERIC(10,2) NOT NULL,
    amount_handed_over  NUMERIC(10,2) NOT NULL,
    pending_amount      NUMERIC(10,2) NOT NULL,     -- still owed by the driver at the data cut-off
    handover_date       DATE          NOT NULL,
    closed_date         DATE,                       -- empty while the order is still pending
    deposit_date        DATE,                       -- cash only: day the money reached the bank
    settlement_status   VARCHAR(10)   NOT NULL CHECK (settlement_status IN ('Closed', 'Pending')),
    delivered_date_key  INTEGER
);
