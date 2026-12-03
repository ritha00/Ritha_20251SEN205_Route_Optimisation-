-- =========================================================
-- Name: MUNEZERO Isimbi Ritha
-- Student ID: 20251SEN205
-- Group: B
-- Script: 01_audit_tables.sql
-- =========================================================

-- 1. HOLIDAYS Table
CREATE TABLE holidays (
    holiday_date DATE PRIMARY KEY,
    holiday_name VARCHAR2(100) NOT NULL
);

-- Insert some Rwandan public holidays (for testing)
INSERT INTO holidays (holiday_date, holiday_name) VALUES (TO_DATE('2026-07-01', 'YYYY-MM-DD'), 'Independence Day');
INSERT INTO holidays (holiday_date, holiday_name) VALUES (TO_DATE('2026-07-04', 'YYYY-MM-DD'), 'Liberation Day');
INSERT INTO holidays (holiday_date, holiday_name) VALUES (TO_DATE('2026-08-15', 'YYYY-MM-DD'), 'Assumption Day');
COMMIT;

-- 2. AUDIT_LOG Table
CREATE TABLE audit_log (
    log_id NUMBER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    username VARCHAR2(50) DEFAULT USER,
    log_date TIMESTAMP DEFAULT SYSTIMESTAMP,
    table_name VARCHAR2(50),
    operation VARCHAR2(50),
    result VARCHAR2(20) CHECK (result IN ('ALLOWED', 'DENIED')),
    message VARCHAR2(200)
);
