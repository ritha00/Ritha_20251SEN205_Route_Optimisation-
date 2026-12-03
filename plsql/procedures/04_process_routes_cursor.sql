-- =========================================================
-- Name: MUNEZERO Isimbi Ritha
-- Student ID: 20251SEN205
-- Group: B
-- Script: 04_process_routes_cursor.sql
-- =========================================================

CREATE OR REPLACE PROCEDURE prc_process_routes_cursor (
    p_agency_id IN NUMBER
) IS
    -- 1. Explicit Cursor
    CURSOR c_routes IS 
        SELECT route_id, route_short_name FROM routes WHERE agency_id = p_agency_id;
    
    v_route_id routes.route_id%TYPE;
    v_short_name routes.route_short_name%TYPE;
    
    -- 2. Bulk Collect Variables
    TYPE t_route_table IS TABLE OF routes%ROWTYPE;
    v_routes t_route_table;
BEGIN
    DBMS_OUTPUT.PUT_LINE('--- Explicit Cursor Output ---');
    OPEN c_routes;
    LOOP
        FETCH c_routes INTO v_route_id, v_short_name;
        EXIT WHEN c_routes%NOTFOUND;
        DBMS_OUTPUT.PUT_LINE('Route ID: ' || v_route_id || ', Name: ' || v_short_name);
    END LOOP;
    CLOSE c_routes;

    DBMS_OUTPUT.PUT_LINE('--- Bulk Collect Output ---');
    SELECT * BULK COLLECT INTO v_routes FROM routes WHERE agency_id = p_agency_id;
    
    DBMS_OUTPUT.PUT_LINE('Total routes loaded: ' || v_routes.COUNT);
    FOR i IN 1..v_routes.COUNT LOOP
        DBMS_OUTPUT.PUT_LINE('Bulk Route: ' || v_routes(i).route_short_name);
    END LOOP;

EXCEPTION
    WHEN OTHERS THEN
        DBMS_OUTPUT.PUT_LINE('Error: ' || SQLERRM);
END;
/
