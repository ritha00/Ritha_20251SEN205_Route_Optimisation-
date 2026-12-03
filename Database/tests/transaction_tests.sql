-- =========================================================
-- Name: MUNEZERO Isimbi Ritha
-- Student ID: 20251SEN205
-- Group: B
-- Script: transaction_tests.sql
-- =========================================================

INSERT INTO routes (route_id, agency_id, route_short_name, route_type) 
VALUES (700, 1, '700', 3);

SAVEPOINT before_update;

UPDATE routes SET route_short_name = '700-UPDATED' WHERE route_id = 700;

SELECT route_id, route_short_name FROM routes WHERE route_id = 700;

ROLLBACK TO before_update;

SELECT route_id, route_short_name FROM routes WHERE route_id = 700;

ROLLBACK;

SELECT COUNT(*) AS route_700_count FROM routes WHERE route_id = 700;
