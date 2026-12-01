# Phase V — PL/SQL Design Questions

## 1. Which business problem does each procedure/function solve, and why should it live in the database?
- **Procedures:** They handle data changes (e.g., recording a new delay, adding a route). This logic belongs in the database because it enforces business rules (like preventing negative delays) regardless of which application (web, mobile, APEX) is calling it.
- **Functions:** They calculate values (e.g., average waiting time, total stops on a route). This belongs in the database so that all applications get the same correct calculation.

## 2. How will your code keep working if the data type or size of a column changes?
We use **%TYPE** and **%ROWTYPE** in our variable declarations. For example, `v_price fares.price%TYPE`. If the `price` column changes from `NUMBER(10,2)` to `NUMBER(12,2)`, our code will still compile without changes.

## 3. Which values might change in the future, and how will you avoid hardcoding them?
Values like the minimum bus capacity or the maximum allowed delay time might change. We avoid hardcoding by using **constants** defined in the package specification (e.g., `c_min_capacity CONSTANT NUMBER := 10;`) or by storing them in a configuration table.

## 4. Which Oracle errors can each subprogram raise, and how will you turn them into user-friendly messages?
- **NO_DATA_FOUND:** When a route ID doesn't exist.
- **DUP_VAL_ON_INDEX:** When trying to insert a duplicate primary key.
- **ZERO_DIVIDE:** When calculating averages with empty tables.
We will catch these with `EXCEPTION WHEN NO_DATA_FOUND THEN RAISE_APPLICATION_ERROR(-20001, 'The route does not exist. Please check the ID.');`

## 5. Where should each COMMIT happen: inside the procedure or in the caller?
COMMIT should happen in the **calling program** (the application or test script), not inside the procedure. This allows the caller to group multiple procedure calls into one transaction. If a later step fails, the caller can `ROLLBACK` everything, ensuring data integrity.

## 6. What does each window function result tell you about your business?
- **RANK():** Ranks routes by the number of stops. Shows which routes are the longest.
- **LAG():** Compares today's delays with yesterday's. Shows if performance is improving or worsening.
- **SUM() OVER():** Shows a running total of all delays on a specific route over time. Helps identify if a route is consistently problematic.

## 7. How will you prove that every object compiled without errors?
We will run `SELECT object_name, status FROM user_objects WHERE object_type IN ('PROCEDURE', 'FUNCTION', 'PACKAGE');` and ensure all statuses are `VALID`. We will also check `SHOW ERRORS` after each compilation.

## 8. What naming convention will you use?
- **Procedures:** `prc_<action>_<object>` (e.g., `prc_add_route`)
- **Functions:** `fnc_<action>_<object>` (e.g., `fnc_get_average_wait`)
- **Packages:** `pkg_<module>` (e.g., `pkg_transport_mgmt`)
- **Variables:** `v_<name>` (e.g., `v_route_id`)
- **Parameters:** `p_<name>` (e.g., `p_route_id`)
- **Exceptions:** `e_<name>` (e.g., `e_route_not_found`)
- **Cursors:** `c_<name>` (e.g., `c_delayed_routes`)
A convention matters because it makes the code readable and predictable for other developers.
