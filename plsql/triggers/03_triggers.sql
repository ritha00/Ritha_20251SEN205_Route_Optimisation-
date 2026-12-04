-- =========================================================
-- Name: MUNEZERO Isimbi Ritha
-- Student ID: 20251SEN205
-- Group: B
-- Script: 03_triggers.sql
-- =========================================================

-- 1. SIMPLE TRIGGER (Blocks UPDATE and DELETE)
CREATE OR REPLACE TRIGGER trg_block_weekday_update
BEFORE UPDATE OR DELETE ON routes
FOR EACH ROW
DECLARE
    v_day_type VARCHAR2(20);
BEGIN
    v_day_type := fnc_is_weekday_or_holiday(SYSDATE);
    
    IF v_day_type = 'WEEKDAY' OR v_day_type = 'HOLIDAY' THEN
        -- Log the DENIED attempt
        INSERT INTO audit_log (table_name, operation, result, message) 
        VALUES ('ROUTES', CASE WHEN UPDATING THEN 'UPDATE' ELSE 'DELETE' END, 'DENIED', 'Action blocked: Today is a ' || v_day_type);
        RAISE_APPLICATION_ERROR(-20020, 'Access Denied: You cannot modify data on a ' || v_day_type);
    ELSE
        -- Log the ALLOWED attempt
        INSERT INTO audit_log (table_name, operation, result, message) 
        VALUES ('ROUTES', CASE WHEN UPDATING THEN 'UPDATE' ELSE 'DELETE' END, 'ALLOWED', 'Action allowed on ' || v_day_type);
    END IF;
END;
/

-- 2. COMPOUND TRIGGER (Blocks INSERT)
CREATE OR REPLACE TRIGGER trg_compound_insert
FOR INSERT ON routes
COMPOUND TRIGGER

    v_day_type VARCHAR2(20); -- Declare variable at the top level

    BEFORE STATEMENT IS
    BEGIN
        v_day_type := fnc_is_weekday_or_holiday(SYSDATE);
        
        IF v_day_type = 'WEEKDAY' OR v_day_type = 'HOLIDAY' THEN
            INSERT INTO audit_log (table_name, operation, result, message) 
            VALUES ('ROUTES', 'INSERT', 'DENIED', 'Action blocked: Today is a ' || v_day_type);
            RAISE_APPLICATION_ERROR(-20021, 'Access Denied: You cannot insert data on a ' || v_day_type);
        END IF;
    END BEFORE STATEMENT;

    AFTER EACH ROW IS
    BEGIN
        -- Log the ALLOWED attempt (only if the statement was not blocked)
        INSERT INTO audit_log (table_name, operation, result, message) 
        VALUES ('ROUTES', 'INSERT', 'ALLOWED', 'Action allowed on ' || v_day_type);
    END AFTER EACH ROW;

END trg_compound_insert;
/
