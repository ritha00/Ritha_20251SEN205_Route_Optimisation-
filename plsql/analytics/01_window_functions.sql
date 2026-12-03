-- =========================================================
-- Name: MUNEZERO Isimbi Ritha
-- Student ID: 20251SEN205
-- Group: B
-- Project: Public Transportation Management and Route Optimization System
-- Script: 01_window_functions.sql
-- =========================================================

-- =========================================================
-- QUESTION 1: Which routes have the most stops compared to other routes in the same agency?
-- BUSINESS VALUE: Helps management identify the longest, most complex routes for each operator.
-- =========================================================
SELECT 
    a.agency_name,
    r.route_short_name,
    COUNT(rs.stop_id) AS total_stops,
    RANK() OVER (PARTITION BY a.agency_name ORDER BY COUNT(rs.stop_id) DESC) AS rank_in_agency
FROM routes r
JOIN agencies a ON r.agency_id = a.agency_id
LEFT JOIN route_stops rs ON r.route_id = rs.route_id
GROUP BY a.agency_name, r.route_short_name
ORDER BY a.agency_name, rank_in_agency;

-- =========================================================
-- QUESTION 2: What is the running total of routes as we move down the list ordered by route ID?
-- BUSINESS VALUE: Helps track how the network has grown over time (if IDs are assigned sequentially).
-- =========================================================
SELECT 
    route_id,
    route_short_name,
    COUNT(*) OVER (ORDER BY route_id) AS running_total_of_routes
FROM routes
ORDER BY route_id;

-- =========================================================
-- QUESTION 3: What is the previous route ID in the list, and is the current one longer or shorter?
-- BUSINESS VALUE: Allows comparison between consecutive routes in the system.
-- =========================================================
SELECT 
    route_id,
    route_short_name,
    LAG(route_id, 1) OVER (ORDER BY route_id) AS previous_route_id,
    LEAD(route_id, 1) OVER (ORDER BY route_id) AS next_route_id
FROM routes
ORDER BY route_id;

-- =========================================================
-- QUESTION 4: What percentage of the total routes does each agency operate?
-- BUSINESS VALUE: Shows market share and helps with route allocation decisions.
-- =========================================================
SELECT 
    a.agency_name,
    COUNT(r.route_id) AS route_count,
    SUM(COUNT(r.route_id)) OVER () AS total_routes_in_system,
    ROUND(COUNT(r.route_id) * 100.0 / SUM(COUNT(r.route_id)) OVER (), 2) AS percentage_of_total
FROM agencies a
LEFT JOIN routes r ON a.agency_id = r.agency_id
GROUP BY a.agency_name
ORDER BY route_count DESC;
