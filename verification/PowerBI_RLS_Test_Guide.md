# Power BI: six-region RLS test guide

The 27 December 2026 role configuration capture confirms six roles: Central, East, North, North-East, South and West. Six separate `RLS_*_Executive.webp` captures now demonstrate each role filtering the Executive Dashboard to its assigned region. All 36 regional KPI cards agree with offline reference values at displayed precision. The remaining report pages and underlying tables still require verification. Older `Selection_*.webp` captures show chart interaction only.

## Reproduce the tests and complete the remaining pages in Power BI Desktop

1. Open the **latest saved PBIX**, clear all report slicers and chart selections, then select **Modeling > View as**.
2. Select exactly one regional role (do not combine roles), click **OK**, and leave every slicer on All. On Executive Dashboard, verify the viewing-as banner appears, the claims-by-region chart shows only the selected region, and total claims matches the expected count below. In Regional Manager, verify policy counts and only authorized customer/agent rows. Check each other report page for unrelated regional data; a correct visible chart alone does not prove that all tables are secured.
3. Capture the dashboard with the viewing-as banner and visible region/count. Name each capture by role, e.g. `RLS_Central_Executive.webp`. Enter actual observed RLS region and claim count, plus Passed/Failed, in `RLS_Regional_Checks.csv`; keep ordinary visual selections separate. Stop viewing as the role before testing the next one.
4. Repeat for all six regions, compare with the independently computed source counts, and save the PBIX. Save the original screenshot evidence alongside the two dashboard captures.
5. The Executive page check is Passed for all six roles. Mark the remaining report pages/full-model isolation check Passed only after testing each role across those pages and underlying data. A role-selection dialog alone proves configuration, not execution.

| Region | Expected policies | Expected claims | Role evidence |
|---|---:|---:|---|
| Central | 1379 | 744 | Executive page passed; other pages pending |
| East | 1355 | 695 | Executive page passed; other pages pending |
| North | 1914 | 950 | Executive page passed; other pages pending |
| North-East | 982 | 478 | Executive page passed; other pages pending |
| South | 1937 | 958 | Executive page passed; other pages pending |
| West | 1933 | 957 | Executive page passed; other pages pending |

**Capture requirements:** For the corrected Executive Dashboard and Regional Manager use the full report canvas (fit to page). For RLS capture the banner, the selected region and the claim/policy counts. Review connections, refresh results, DAX and SQL output separately.
