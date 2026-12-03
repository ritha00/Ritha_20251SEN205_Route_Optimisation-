-- =========================================================
-- Name: MUNEZERO Isimbi Ritha
-- Student ID: 20251SEN205
-- Group: B
-- Script: 01_add_route.sql
-- =========================================================

CREATE OR REPLACE PROCEDURE prc_add_route (
    p_route_id      IN NUMBER,
    p_agency_id     IN NUMBER,
    p_short_name    IN VARCHAR2,
    p_long_name     IN VARCHAR2,
    p_route_type    IN NUMBER DEFAULT 3,
    p_route_desc    IN VARCHAR2 DEFAULT NULL
) IS
    v_count NUMBER;
BEGIN
    SELECT COUNT(*) INTO v_count FROM routes WHERE route_id = p_route_id;
    IF v_count > 0 THEN
        RAISE_APPLICATION_ERROR(-20001, 'Route ID ' || p_route_id || ' already exists.');
    END IF;

    INSERT INTO routes (route_id, agency_id, route_short_name, route_long_name, route_type, route_desc)
    VALUES (p_route_id, p_agency_id, p_short_name, p_long_name, p_route_type, p_route_desc);

EXCEPTION
    WHEN OTHERS THEN
        RAISE_APPLICATION_ERROR(-20002, 'Error adding route: ' || SQLERRM);
END;
/
