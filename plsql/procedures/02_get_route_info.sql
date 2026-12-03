-- =========================================================
-- Name: MUNEZERO Isimbi Ritha
-- Student ID: 20251SEN205
-- Group: B
-- Script: 02_get_route_info.sql
-- =========================================================

CREATE OR REPLACE PROCEDURE prc_get_route_info (
    p_route_id      IN NUMBER,
    p_route_name    OUT VARCHAR2,
    p_agency_name   OUT VARCHAR2,
    p_total_stops   OUT NUMBER
) IS
BEGIN
    SELECT r.route_long_name, a.agency_name, COUNT(rs.stop_id)
    INTO p_route_name, p_agency_name, p_total_stops
    FROM routes r
    JOIN agencies a ON r.agency_id = a.agency_id
    LEFT JOIN route_stops rs ON r.route_id = rs.route_id
    WHERE r.route_id = p_route_id
    GROUP BY r.route_long_name, a.agency_name;

EXCEPTION
    WHEN NO_DATA_FOUND THEN
        RAISE_APPLICATION_ERROR(-20003, 'Route ' || p_route_id || ' not found.');
    WHEN OTHERS THEN
        RAISE_APPLICATION_ERROR(-20004, 'Error retrieving route info: ' || SQLERRM);
END;
/
