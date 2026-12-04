# PUBLIC TRANSPORTATION MANAGEMENT AND ROUTE OPTIMIZATION SYSTEM

### Kigali, Rwanda

---

## PROJECT INFORMATION

**Student Name:** MUNEZERO Isimbi Ritha

**Student ID:** 20251SEN205

**Course:** INSY 8311 – Database Development with PL/SQL

**Instructor:** Eric Maniraguha

**Institution:** Adventist University of Central Africa (AUCA)

**Academic Year:** 2026–2027 (Semester I)

**Repository Name:** `Ritha_20251SEN205_Route_Optimisation`

---

## TABLE OF CONTENTS

1. [Problem Statement](#1-problem-statement)
2. [Project Objectives](#2-project-objectives)
3. [Business Process Modeling (Phase I)](#3-business-process-modeling-phase-i)
4. [Data Source and Collection Plan](#4-data-source-and-collection-plan)
5. [Planned Database Schema (3NF Target)](#5-planned-database-schema-3nf-target)
6. [PL/SQL Features](#6-plsql-features)
7. [Planned Innovation](#7-planned-innovation)
8. [GitHub Repository Structure](#8-github-repository-structure)
9. [Phase II Deliverables](#9-phase-ii-deliverables-data-sourcing-and-normalization)
10. [Phase III Deliverables](#10-phase-iii-deliverables-database-creation)
11. [Phase IV Deliverables](#11-phase-iv-deliverables-tables-data-loading-validation)
12. [Phase V Deliverables](#12-phase-v-deliverables-plsql-development)
13. [Phase VI Deliverables](#13-phase-vi-deliverables-advanced-programming-and-auditing)
14. [References](#14-references-apa-style)
15. [Project Goal](#15-project-goal)

---

## 1. PROBLEM STATEMENT

Public transportation plays an important role in the daily lives of people in Kigali, Rwanda. However, passengers frequently experience challenges such as long bus waiting times, traffic-related delays, inconvenient routes, multiple bus transfers and difficulties identifying the most suitable journeys to their destinations.

Additionally, limited access to organized transportation information makes it difficult for passengers to plan their journeys effectively and for transport managers to understand passenger demand, waiting times and common transportation problems.

This project aims to develop a **Public Transportation Management and Route Optimization System** using Oracle Database and PL/SQL. The system will centralize public transportation information, including bus routes, bus stops, schedules, passenger travel patterns and reported delays.

Through database management, data analysis and route recommendation mechanisms, the system will help passengers identify convenient journeys based on available transport information while providing useful reports to support better transportation planning and management in Kigali, Rwanda.

---

## 2. PROJECT OBJECTIVES

### 2.1 Main Objective

To design and develop a Public Transportation Management and Route Optimization System that improves journey planning and supports efficient public transportation management in Kigali, Rwanda.

### 2.2 Specific Objectives

1. **Database Architecture:** Design and implement a structured relational database using Third Normal Form (3NF) to manage passenger information, buses, routes, bus stops, schedules and transportation records.
2. **Passenger Data Analysis:** Collect and analyze passenger travel patterns, waiting times, journey durations and reported transportation delays.
3. **Route Management:** Develop database operations for registering, updating and managing bus routes, stops and schedules.
4. **Route Optimization:** Implement route recommendation mechanisms that compare available journeys using estimated travel duration, waiting time and the number of bus transfers.
5. **Transportation Reporting:** Generate reports that identify passenger demand, popular destinations, average waiting times and common causes of delays.
6. **PL/SQL Automation:** Implement stored procedures, functions, triggers, cursors and packages to automate transportation database operations.

---

## 3. BUSINESS PROCESS MODELING (PHASE I)

The system's operational flow is modeled using a BPMN swimlane diagram, detailing the interaction between the Passenger, the Transport Management System, the Transport Operator, and the Monitoring module.

### 3.1 Process Description

The process begins when a passenger submits a travel request by providing a pickup location, destination, and preferred departure time. The system gathers transportation data, including bus GPS locations, traffic conditions, and passenger demand. It then estimates bus arrival and journey times before optimizing available routes. Once a suitable route is identified, the Transport Operator checks vehicle availability, assigns a bus and driver, and dispatches the bus. During the journey, the Monitoring function tracks the bus and identifies delays or disruptions. If a disruption occurs, the system recalculates the route and updates the passenger. Finally, the system evaluates journey performance to improve future transportation services.

### 3.2 Actors and Responsibilities

- **Passenger:** Submits travel requests and receives journey estimates, notifications, and updates.
- **Transportation Management System:** Processes requests, gathers data, estimates travel times, and optimizes routes.
- **Transport Operator:** Checks vehicle availability, assigns buses and drivers, and dispatches vehicles.
- **Monitoring:** Tracks bus locations, detects delays, records journey performance, and reports disruptions.

### 3.3 Key Decisions in the Process

- **Is a suitable route available?** If yes, the system selects it; if not, it evaluates alternative routes.
- **Is a vehicle available?** If yes, a bus and driver are assigned; if not, the passenger is informed and given alternatives.
- **Is there a major delay or disruption?** If yes, the system recalculates the route and updates the passenger; if not, the journey continues as planned.

### 3.4 Business Process Files

The detailed business process diagram and its written explanation are stored in the repository under `docs/business_process/`.

- `business_process_diagram.png`
- `business_process_explanation.pdf`

---

## 4. DATA SOURCE AND COLLECTION PLAN

To build a robust database, this project utilizes **real-world GTFS (General Transit Feed Specification) data** for Kigali, supplemented by primary data collection.

### 4.1 Primary Data Source: Kigali GTFS Dataset

- **Source:** Mobility Database (Kigali Bus Services, dry conditions data collection)
- **Feed ID:** `mdb-1961`
- **Mobility Database Link:** `https://mobilitydatabase.org/feeds/gtfs/mdb-1961`
- **Original Producer URL (GitLab):** `https://gitlab.com/digitaltransport/data/africa/kigali/-/raw/main/GTFS%20Datasets/Kigali_GTFS.zip?ref_type=heads&inline=false`
- **Service Date Range:** February 25, 2019 – February 25, 2021 (dry conditions dataset)
- **Format:** GTFS (`.txt` files zipped as `Kigali_GTFS.zip`)
- **Contents:** This dataset contains real transit data for Kigali, including agencies (`agency.txt`), routes (`routes.txt`), shapes/geolocations (`shapes.txt`), schedules/frequencies (`frequencies.txt`), and fares (`fare_attributes.txt`, `fare_rules.txt`). Agencies included are Kigali Bus Services (KBS), Royal Express, and Rwanda Federation of Transport Cooperatives (RFTC).
- **Data Volume:** Thousands of records.
- **License:** Public use, suitable for educational purposes.
- **Data Privacy:** The dataset contains no personal identifying information (PII).

### 4.2 Supplementary Data Source: Kigali Public Transport Passenger Survey

- **Source:** Anonymous questionnaire for passengers in Kigali.
- **Target Size:** At least 300 valid responses.

---

## 5. PLANNED DATABASE SCHEMA (3NF TARGET)

The proposed Oracle database contains the following main tables:

| Table Name | Description |
| :--- | :--- |
| `AREAS` | Stores area names and districts. |
| `AGENCIES` | Stores transport operators (KBS, RFTC, Royal Express). |
| `PASSENGERS` | Stores optional anonymous passenger references. |
| `BUSES` | Stores bus identification, capacity, operator and status. |
| `BUS_STOPS` | Stores bus stop information and geographical coordinates. |
| `ROUTES` | Stores route information, origin, destination and estimated duration. |
| `ROUTE_STOPS` | Connects routes with bus stops and their sequence. |
| `BUS_SCHEDULES` | Stores bus departure and arrival schedules. |
| `FARES` | Stores fare prices, currency, and payment methods. |
| `SURVEY_RESPONSES` | Stores anonymous passenger survey responses. |
| `DELAY_REPORTS` | Stores reported transportation delays. |
| `ROUTE_RECOMMENDATIONS` | Stores recommended journeys and transfer information. |

---

## 6. PL/SQL FEATURES

### 6.1 Packages
- **pkg_route_management:** Groups route procedures and functions with a private logging procedure.

### 6.2 Stored Procedures
- `prc_add_route`, `prc_get_route_info`, `prc_update_route_status`, `prc_process_routes_cursor`.

### 6.3 Functions
- `fnc_get_average_wait`, `fnc_validate_agency`, `fnc_get_stop_count`, `fnc_is_weekday_or_holiday`.

### 6.4 Triggers
- `trg_block_weekday_update` (Simple Trigger), `trg_compound_insert` (Compound Trigger).

---

## 7. PLANNED INNOVATION

**Innovation Type:** Passenger-Based Transportation Analysis and Route Recommendation System.

**Technology Stack:** Oracle Database, PL/SQL, SQL, and a selected application interface.

### 7.1 Key Features
1. **Route Recommendations:** Compare available routes and recommend convenient journeys.
2. **Passenger Travel Analysis:** Analyze origins, destinations, and travel periods.
3. **Waiting-Time Analysis:** Calculate average passenger waiting times.
4. **Delay Monitoring:** Identify common reported causes of delays.
5. **Transportation Demand Analysis:** Identify frequently reported routes.
6. **Management Reports:** Generate reports to support decision-making.

### 7.2 Future Enhancements
Real-time traffic monitoring and live vehicle tracking.

---

## 8. GITHUB REPOSITORY STRUCTURE

```text
Ritha_20251SEN205_Route_Optimisation/
│
├── README.md
│
├── docs/
│   ├── research/
│   │   └── research_log.md
│   ├── proposal/
│   │   └── proposal.pdf
│   ├── presentation/
│   ├── architecture/
│   │   └── er_diagram.png
│   ├── design/
│   │   ├── normalization.md
│   │   ├── field_mapping.md
│   │   ├── data_dictionary.md
│   │   ├── erd.md
│   │   └── erd.png
│   ├── business_process/
│   │   ├── business_process_diagram.png
│   │   └── business_process_explanation.pdf
│   └── phase6_report.pdf
│
├── data/
│   ├── dataset_card.md
│   ├── raw/
│   │   ├── kigali_gtfs.zip
│   │   └── kigali_transport_survey.csv
│   └── processed/
│       └── cleaned_transport_survey.csv
│
├── database/
│   ├── setup/
│   │   └── 01 to 05 scripts
│   ├── ddl/
│   │   ├── 01_create_tables.sql
│   │   ├── 02_constraints.sql
│   │   ├── 03_indexes.sql
│   │   └── 04_views.sql
│   ├── dml/
│   │   ├── 05_staging_load.sql
│   │   ├── 06_clean.sql
│   │   └── 07_load_tables.sql
│   └── tests/
│       ├── 08_constraint_tests.sql
│       ├── 09_cascade_tests.sql
│       └── 10_validation.sql
│
├── plsql/
│   ├── README.md
│   ├── procedures/
│   │   ├── 01_add_route.sql
│   │   ├── 02_get_route_info.sql
│   │   ├── 03_update_route_status.sql
│   │   └── 04_process_routes_cursor.sql
│   ├── functions/
│   │   ├── 01_calculate_average_wait.sql
│   │   ├── 02_validate_agency.sql
│   │   └── 03_get_route_stop_count.sql
│   ├── packages/
│   │   └── 01_pkg_route_management.sql
│   ├── analytics/
│   │   └── 01_window_functions.sql
│   └── triggers/
│       ├── 01_audit_tables.sql
│       ├── 02_check_weekday.sql
│       └── 03_triggers.sql
│
├── queries/
│   └── audit_log_queries.sql
│
├── tests/
│   └── transaction_tests.sql
│
├── trace/
│   ├── trace1.txt
│   └── trace2.txt
│
└── screenshots/
    ├── task1_pdb_created.png
    ├── task2_user_login.png
    ├── task3_tablespaces.png
    ├── task3_constraint_tests.png
    ├── task4_archive_log.png
    ├── task4_cascade_test.png
    ├── task5_dashboard.png
    ├── task5_tablespaces_and_dashboard.png
    ├── task5_cursor_bulk.png
    ├── task5_functions_tests.png
    ├── task5_window_functions.png
    ├── task5_transactions.png
    ├── task6_1_pdb_open.png
    ├── task6_3_tablespace_details.png
    ├── task6_4_archive_log.png
    ├── task6_views.png
    ├── task6_audit_log.png
    ├── task6_tkprof.png
    ├── task6_sqli.png
    ├── task6_access_control.png
    └── task10_validation.png
```

---

## 9. PHASE II DELIVERABLES (DATA SOURCING AND NORMALIZATION)

- **Dataset Card:** `data/dataset_card.md`
- **Normalization:** `docs/design/normalization.md`
- **Field Mapping:** `docs/design/field_mapping.md`
- **Data Dictionary:** `docs/design/data_dictionary.md`
- **Logical ERD:** `docs/design/erd.png` and `docs/design/erd.md`

---

## 10. PHASE III DELIVERABLES (DATABASE CREATION)

- **SQL Scripts:** `database/setup/` (01 to 05 scripts)
- **PDB Name:** `B_20251SEN205_ritha_route_optimisation_db`
- **Admin User:** `Ritha`
- **Tablespaces:** `ROUTE_DATA` (100M), `ROUTE_IDX` (50M), `ROUTE_TEMP` (50M)
- **Screenshots:** `screenshots/` folder contains evidence.
- **EM Express / Task 5 Note:** SQL Developer was used to show the tablespace information, as permitted by the Phase III instructions.

---

## 11. PHASE IV DELIVERABLES (TABLES, DATA LOADING, VALIDATION)

- **DDL Scripts:** `database/ddl/` (01 to 04 scripts)
- **DML Scripts:** `database/dml/` (05 to 07 scripts)
- **Test Scripts:** `database/tests/` (08 to 10 scripts)
- **Screenshots:** Constraint tests, cascade tests, views, and data validation screenshots are in the `screenshots/` folder.

---

## 12. PHASE V DELIVERABLES (PL/SQL DEVELOPMENT)

- **Design Answers:** `plsql/README.md`
- **Procedures:** `plsql/procedures/` (01 to 04 scripts)
- **Functions:** `plsql/functions/` (01 to 03 scripts)
- **Packages:** `plsql/packages/01_pkg_route_management.sql`
- **Analytics (Window Functions):** `plsql/analytics/01_window_functions.sql`
- **Test Scripts:** `tests/` (`transaction_tests.sql`)

---

## 13. PHASE VI DELIVERABLES (ADVANCED PROGRAMMING AND AUDITING)

- **Triggers & Functions:** `plsql/triggers/` (01 to 03 scripts)
- **Audit Log Queries:** `queries/audit_log_queries.sql`
- **SQL Trace / TKPROF:** `trace/` folder (`trace1.txt` and `trace2.txt`)
- **Phase VI Report:** `docs/phase6_report.pdf`
- **Screenshots:** Evidence of weekday denial, weekend allowance, holiday denial, audit log, TKPROF comparison, SQL injection test, and access control denial are in the `screenshots/` folder.

---

## 14. REFERENCES (APA STYLE)

1. Mutambuka, A. (2022). *Queue and waiting time in public transport management: Case study: Rwanda Federation Transport Cooperative (RFTC)* [Master's dissertation, University of Rwanda].
2. Mizero, J. (2025). *Assessment of scheduled bus operations and its feasibility in the city of Kigali: Case study line 203* [Master's dissertation, University of Rwanda].
3. National Institute of Statistics of Rwanda. (2025). *EICV7 thematic report: Utilities and amenities 2023/24*.
4. Digital Transport for Africa. (2024). *GTFS: Kigali* [Dataset]. Mobility Database. https://mobilitydatabase.org/feeds/gtfs/mdb-1961
5. ECOFLEET SOLUTIONS. (n.d.). *Bisi* [Mobile application]. Google Play.
6. Rwanda Utilities Regulatory Authority. (2021). *Regulation No. 010/R/TLTPT/TRANS/RURA/2021 governing public transport bus services*.

---

## 15. PROJECT GOAL

The ultimate goal of this project is to develop a reliable, organized and data-driven public transportation management system that helps passengers make better travel decisions while supporting efficient transportation planning and management in Kigali, Rwanda.
