-- =========================================================
-- Name: MUNEZERO Isimbi Ritha
-- Student ID: 20251SEN205
-- Group: B
-- Script: 03_update_route_status.sql
-- =========================================================

CREATE OR REPLACE PROCEDURE prc_update_route_status (
    p_route_id      IN NUMBER,
    p_new_status    IN OUT VARCHAR2
) IS
    v_old_status VARCHAR2(50);
BEGIN
    SELECT route_desc INTO v_old_status FROM routes WHERE route_id = p_route_id;

    IF p_new_status NOT IN ('ACTIVE', 'INACTIVE', 'MAINTENANCE') THEN
        RAISE_APPLICATION_ERROR(-20005, 'Invalid status: ' || p_new_status);
    END IF;

    UPDATE routes SET route_desc = p_new_status WHERE route_id = p_route_id;

    p_new_status := 'Updated from: ' || v_old_status || ' to: ' || p_new_status;

EXCEPTION
    WHEN NO_DATA_FOUND THEN
        RAISE_APPLICATION_ERROR(-20006, 'Route ' || p_route_id || ' not found.');
    WHEN OTHERS THEN
        RAISE_APPLICATION_ERROR(-20007, 'Error updating route: ' || SQLERRM);
END;
/
