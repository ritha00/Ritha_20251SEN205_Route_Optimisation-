-- =========================================================
-- Name: MUNEZERO Isimbi Ritha
-- Student ID: 20251SEN205
-- Group: B
-- Script: 01_pkg_route_management.sql
-- =========================================================

CREATE OR REPLACE PACKAGE pkg_route_management AS
    PROCEDURE prc_add_route_pkg(p_route_id IN NUMBER, p_agency_id IN NUMBER, p_short_name IN VARCHAR2);
    FUNCTION fnc_get_stop_count_pkg(p_route_id IN NUMBER) RETURN NUMBER;
    c_max_stops CONSTANT NUMBER := 100;
END pkg_route_management;
/

CREATE OR REPLACE PACKAGE BODY pkg_route_management AS

    -- PRIVATE Procedure
    PROCEDURE prc_log_action(p_message IN VARCHAR2) IS
    BEGIN
        DBMS_OUTPUT.PUT_LINE('[LOG] ' || TO_CHAR(SYSDATE, 'YYYY-MM-DD HH24:MI:SS') || ' - ' || p_message);
    END prc_log_action;

    -- PUBLIC Procedure
    PROCEDURE prc_add_route_pkg(p_route_id IN NUMBER, p_agency_id IN NUMBER, p_short_name IN VARCHAR2) IS
    BEGIN
        INSERT INTO routes (route_id, agency_id, route_short_name, route_type)
        VALUES (p_route_id, p_agency_id, p_short_name, 3);
        prc_log_action('Route ' || p_route_id || ' added via Package.');
    EXCEPTION
        WHEN DUP_VAL_ON_INDEX THEN
            RAISE_APPLICATION_ERROR(-20010, 'Route ID already exists.');
    END prc_add_route_pkg;

    -- PUBLIC Function
    FUNCTION fnc_get_stop_count_pkg(p_route_id IN NUMBER) RETURN NUMBER IS
        v_count NUMBER;
    BEGIN
        SELECT COUNT(*) INTO v_count FROM route_stops WHERE route_id = p_route_id;
        RETURN v_count;
    END fnc_get_stop_count_pkg;

END pkg_route_management;
/
