-- =========================================================
-- Name: MUNEZERO Isimbi Ritha
-- Student ID: 20251SEN205
-- Group: B
-- Script: 02_check_weekday.sql
-- =========================================================

CREATE OR REPLACE FUNCTION fnc_is_weekday_or_holiday (
    p_date IN DATE DEFAULT SYSDATE
) RETURN VARCHAR2 IS
    v_day VARCHAR2(20);
    v_holiday_count NUMBER;
BEGIN
    -- Check if it is a weekend (Saturday = 7, Sunday = 1 in Oracle)
    v_day := TO_CHAR(p_date, 'DY', 'NLS_DATE_LANGUAGE=ENGLISH');
    
    IF v_day IN ('SAT', 'SUN') THEN
        RETURN 'WEEKEND';
    END IF;

    -- Check if it is a holiday
    SELECT COUNT(*) INTO v_holiday_count FROM holidays WHERE TRUNC(holiday_date) = TRUNC(p_date);
    
    IF v_holiday_count > 0 THEN
        RETURN 'HOLIDAY';
    END IF;

    -- If it is Monday-Friday and not a holiday, it is a working day
    RETURN 'WEEKDAY';

EXCEPTION
    WHEN OTHERS THEN
        RETURN 'ERROR: ' || SQLERRM;
END;
/
