# AegisLife | Risk Analytics & Claims Intelligence

**Data Analytics with GenAI — capstone portfolio | Aashish Yadav**

An end-to-end insurance analytics project covering data quality, relational database design, statistical investigation, insurance risk KPIs and interactive business intelligence reporting.

![Executive dashboard](verification/dashboard_screenshots/Executive_Dashboard.webp)

## Business objective

Evaluate claims volume and approval, estimated loss ratios, fraud flags, policy lapse, customer satisfaction and regional/product performance. Translate the findings into practical review priorities for an insurance analytics team.

## Tech stack and methodology

| Stage | Tools | Deliverable |
| --- | --- | --- |
| Data validation | Microsoft Excel | Five-table source validation, quality log and referential integrity checks |
| Database | MySQL | Relational schema, CSV ingestion, validation queries, KPI analysis and Power BI views |
| Analysis | Python, pandas, NumPy, SciPy, seaborn, matplotlib | EDA, five statistical tests, binomial fraud analysis and sensitivity checks |
| Reporting | Power BI, DAX | Six-page dashboard, regional role-based filtering and KPI reconciliation |
| Quality assurance | Python, SQLite | Independent offline reference calculations and validation checks |

## Scope and results

The loaded training snapshot contains **23,802 records** across five related tables: 6,000 customers, 320 agents, 9,500 policies, 4,782 claims and 3,200 feedback records. Eighteen claims without a matching policy were logged separately and excluded from linked analysis.

| KPI | Overall reference |
| --- | ---: |
| Total claims | 4,782 |
| Average claim | ₹1.50 million |
| Approval rate | 64.24% |
| Fraud-flag rate | 5.90% |
| Policy lapse rate | 15.95% |
| Premium sold | ₹310.52 million |
| Estimated loss ratio | 541.79% |
| Mean processing days | 20.44 |
| Mean satisfaction | 3.53 |

### Insights

- Term policies show the highest estimated loss ratio; North-East has the highest regional estimated loss ratio, while West has the highest fraud-flag rate.
- Claim sizes are strongly right-skewed, and product-level differences are larger than regional differences.
- Five hypothesis tests investigate smoking status versus claim amount, West versus East claim amount, West agent fraud associations versus overall average, claim type versus status, and risk score versus claim amount. Risk score has only weak positive correlation with claim size (Pearson r = 0.104).
- Offline validation reconciled source counts, joins and independently calculated KPIs. Missing amounts, date anomalies and referential exceptions are documented rather than silently discarded.

## Repository files

- [SQL workflow](Project_3_AEGIS.sql): schema, import, validation, analysis and Power BI views.
- [Python notebook](project_3_Aegis.ipynb): statistical investigation and analysis code. Outputs were cleared for privacy.
- [Python validation script](validation_checks.py): independent offline validation; requires authorized local workbook, CSVs and report files.
- [DAX reference measures](verification/PowerBI_Measures.dax) and [KPI checks](verification/PowerBI_KPI_Check.dax).
- [Aggregate regional/overall KPI reference](verification/expected_powerbi_kpis.csv) and [product KPI reference](verification/expected_product_kpis.csv).
- [Offline validation results](verification/Validation_Results.txt) and [regional RLS test guide](verification/PowerBI_RLS_Test_Guide.md).

### Regional role evidence

![Central role Executive page](verification/dashboard_screenshots/RLS_Central_Executive.webp)

The original project documentation records six regional Executive-page role tests; all 36 visible regional KPI cards matched the offline reference at displayed precision. This portfolio includes one representative aggregate role capture. The [regional checks table](verification/RLS_Regional_Checks.csv) retains historical evidence names; only the public-safe images are included here.

## Run locally with authorized data

1. Use a dedicated MySQL 8.0.16+ training instance and run Section 1 of the SQL script. Create a local account named `aegis` with privileges limited to `aegis_db`; choose a new password, not a published example.
2. Place your authorized cleaned CSV files in a directory named `cleaned/`. The five expected filenames are Customer_Master.csv, Agent_Info.csv, Policy_Details.csv, Claim_History.csv, and Customer_Feedback_Surveys.csv. They are **not distributed** here.
3. Install Python dependencies with `python -m pip install -r requirements.txt`. Set `AEGIS_DB_PASSWORD` locally; optionally set `AEGIS_DATA_DIR` to the authorized data directory.
4. Use either the notebook loading cell or SQL Section 2 (adapt the import path to your MySQL configuration). Both replace existing project-table rows; do not run on production data.
5. Run the remaining SQL analysis and Power BI views, review the notebook's analysis, and compare results with the aggregate references.
6. The original Excel workbook, PBIX, exclusion detail and cleaned files are required for the full validation script and are intentionally not public.

## Limitations and privacy

Loss ratio is approved claim amount / **estimated** earned premium through 31 October 2025; approvals are not verified payments, and earned premium is not accounting data. With a stricter treatment of invalid policy dates the loss ratio is 542.83%. Statistical relationships do not establish causation; review flags are not proof of fraud.

Offline checks and visible screenshot KPI/Executive-role comparisons were documented in the supplied project. Live MySQL refresh, independent DAX execution and full-model role isolation across the other five report pages were not independently confirmed.

This public portfolio version deliberately omits row-level insurance data, embedded-data PBIX and Excel files, reports with personal identifiers, individual-level dashboard captures, and database credentials. Original materials remain private.
