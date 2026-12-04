-- =========================================================
-- Name: MUNEZERO Isimbi Ritha
-- Student ID: 20251SEN205
-- Group: B
-- Script: audit_log_queries.sql
-- =========================================================

-- 1. View all audit logs
SELECT * FROM audit_log ORDER BY log_date DESC;

-- 2. View only denied attempts
SELECT * FROM audit_log WHERE result = 'DENIED';

-- 3. Count how many times each operation was blocked
SELECT operation, COUNT(*) AS times_denied
FROM audit_log
WHERE result = 'DENIED'
GROUP BY operation;
