"""Reproduce offline data validation and dashboard reference metrics.

Run: python validation_checks.py
No database connection or Power BI Desktop is required. This does not certify
MySQL execution, DAX measure definitions or live row-level security.
"""
from pathlib import Path
import json
import sqlite3
import zipfile
import numpy as np
import pandas as pd
from scipy import stats

BASE = Path(__file__).resolve().parent
DATA = BASE / "cleaned"
OUT = BASE / "verification"
OUT.mkdir(exist_ok=True)
COUNTS = {"Customer_Master": 6000, "Agent_Info": 320,
          "Policy_Details": 9500, "Claim_History": 4782,
          "Customer_Feedback_Surveys": 3200}
frames = {n: pd.read_csv(DATA / f"{n}.csv") for n in COUNTS}
workbook = pd.read_excel(BASE / "AegisLife_Project_3.xlsx", sheet_name=None)
results = []

def check(condition, message):
    if not condition:
        raise AssertionError(message)
    results.append("PASS | " + message)

# Compare every exported field with the Excel source, including cleaned helpers.
for name, expected in COUNTS.items():
    actual = frames[name]
    source = workbook[name].copy()
    if name == "Customer_Master":
        for col in ("Age", "Gender", "Region", "Risk_Score"):
            source[col] = source[col + "_Clean"]
    if name == "Claim_History":
        source = source[source.Policy_ID.isin(workbook["Policy_Details"].Policy_ID)].copy()
        source["Claim_Status"] = source["Status_Clean"]
    if name == "Customer_Feedback_Surveys":
        source = source.rename(columns={"Feedback": "Feedback_Text"})
    source = source[actual.columns].reset_index(drop=True)
    check(len(actual) == expected, f"{name}: {expected:,} rows")
    check(actual.iloc[:, 0].notna().all() and actual.iloc[:, 0].is_unique,
          f"{name}: primary key present and unique")
    for col in actual:
        a, b = source[col], actual[col]
        if "Date" in col:
            a, b = pd.to_datetime(a), pd.to_datetime(b)
        if pd.api.types.is_numeric_dtype(a) and pd.api.types.is_numeric_dtype(b):
            equal = np.isclose(a, b, atol=1e-9, rtol=0, equal_nan=True).all()
        else:
            equal = (a.eq(b) | (a.isna() & b.isna())).all()
        check(equal, f"{name}.{col}: matches Excel export")

cust, pol, cl, ag, fb = [frames[n] for n in
    ("Customer_Master", "Policy_Details", "Claim_History", "Agent_Info",
     "Customer_Feedback_Surveys")]
check(pol.Customer_ID.isin(cust.Customer_ID).all(), "Every policy has a valid customer")
check(pol.Agent_ID.isin(ag.Agent_ID).all(), "Every policy has a valid agent")
check(cl.Policy_ID.isin(pol.Policy_ID).all(), "Every loaded claim has a valid policy")
check(fb.Customer_ID.dropna().isin(cust.Customer_ID).all(), "Every identified feedback has a valid customer")
check(fb.Customer_ID.isna().sum() == 260, "260 anonymous feedback records retained")
check(cl.Claim_Amount.isna().sum() == 35, "35 missing claim amounts retained as null")
check(pol.Validation_Status.eq("Review").sum() == 4101, "4,101 policy review flags retained")
excluded = pd.read_csv(OUT / "excluded_claims.csv")
raw_excluded = workbook["Claim_History"][~workbook["Claim_History"].Policy_ID.isin(pol.Policy_ID)]
check(len(excluded) == 18 and set(excluded.Claim_ID) == set(raw_excluded.Claim_ID), "18 excluded claim IDs match unmatched Excel records")

# Estimate earned premium at policy grain, using the SQL and notebook rule.
start = pd.to_datetime(pol.Policy_Start_Date)
end = pd.to_datetime(pol.Policy_End_Date)
cutoff = pd.Timestamp("2025-10-31")
renew = pol.Status.eq("Active") & pol.Product_Type.isin(["Health", "Vehicle", "Property"])
effective_end = end.clip(upper=cutoff).where(~renew, cutoff)
pol = pol.assign(Earned_Premium=pol.Annual_Premium * (effective_end-start).dt.days.clip(lower=0)/365.25)
pol["Earned_Premium_Strict"] = pol.Earned_Premium.where(end >= start, 0)
check((end < start).sum() == 25, "25 invalid policy date sequences retained and flagged")
pol = pol.merge(cust[["Customer_ID", "Region", "Smoking_Status", "Risk_Score", "Date_Joined"]], on="Customer_ID", validate="many_to_one")
joined = cl.merge(pol, on="Policy_ID", validate="many_to_one")

def metrics(p, c, f):
    approved = c.Claim_Status.eq("Approved")
    fraud = c.Fraud_Flag.eq("Yes")
    paid = c.loc[approved, "Claim_Amount"].sum()
    earned = p.Earned_Premium.sum()
    strict = p.Earned_Premium_Strict.sum()
    return dict(customers=int(p.Customer_ID.nunique()), policies=len(p), claims=len(c),
                average_claim_amount=round(c.Claim_Amount.mean(),2),
                approved_claims=int(approved.sum()), approval_rate=approved.mean(),
                fraud_claims=int(fraud.sum()), fraud_ratio=fraud.mean(),
                lapsed_policies=int(p.Status.eq("Lapsed").sum()),
                policy_lapse_rate=p.Status.eq("Lapsed").mean(),
                claim_frequency=len(c)/len(p),
                premium_sold=p.Annual_Premium.sum(), approved_claim_amount=paid,
                earned_premium=earned, earned_premium_strict=strict,
                loss_ratio=paid/earned, loss_ratio_strict=paid/strict,
                average_processing_days=c.Days_To_Process.mean(),
                average_satisfaction=f.Satisfaction_Score.mean())

rows = []
national = metrics(pol, joined, fb)
national["customers"] = len(cust)
rows.append(dict(scope="Overall", region="All", **national))
for region in sorted(cust.Region.unique()):
    p = pol[pol.Region == region]
    c = joined[joined.Region == region]
    f = fb[fb.Customer_ID.isin(cust.loc[cust.Region.eq(region), "Customer_ID"])]
    m = metrics(p, c, f)
    m["customers"] = int(cust.Region.eq(region).sum())
    rows.append(dict(scope="Region", region=region, **m))
reference = pd.DataFrame(rows)
reference.to_csv(OUT / "expected_powerbi_kpis.csv", index=False, float_format="%.10f")
prod = []
for name, p in pol.groupby("Product_Type"):
    c = joined[joined.Product_Type == name]
    prod.append(dict(product=name, **metrics(p, c, fb.iloc[0:0])))
pd.DataFrame(prod).drop(columns="average_satisfaction").to_csv(OUT/"expected_product_kpis.csv", index=False, float_format="%.10f")

# Independent SQL engine cross-check of key full-snapshot measures;
# use SQLite's julianday in place of the MySQL DATEDIFF function.
db = sqlite3.connect(":memory:")
for name, frame in frames.items():
    frame.to_sql(name.lower(), db, index=False, if_exists="replace")
query = """
WITH p AS (
  SELECT *, Annual_Premium * MAX(
     julianday(CASE WHEN Status='Active' AND Product_Type IN ('Health','Vehicle','Property')
                    THEN '2025-10-31' ELSE MIN(Policy_End_Date, '2025-10-31') END)
     - julianday(Policy_Start_Date), 0)/365.25 AS earned
  FROM policy_details
)
SELECT (SELECT COUNT(*) FROM p) policies,
       COUNT(*) claims, AVG(Claim_Amount) average_claim_amount,
       SUM(Claim_Status='Approved') approved_claims,
       AVG(Claim_Status='Approved') approval_rate,
       SUM(Fraud_Flag='Yes') fraud_claims, AVG(Fraud_Flag='Yes') fraud_ratio,
       (SELECT AVG(Status='Lapsed') FROM p) policy_lapse_rate,
       (SELECT SUM(earned) FROM p) earned_premium,
       SUM(CASE WHEN Claim_Status='Approved' THEN Claim_Amount ELSE 0 END) approved_claim_amount
FROM claim_history
"""
sql_row = pd.read_sql_query(query, db).iloc[0]
for k, v in sql_row.items():
    check(np.isclose(v, national[k], rtol=1e-10, atol=0.005), f"Independent SQLite vs pandas: {k}")
check(np.isclose(national["loss_ratio"] * 100, 541.79, atol=.02), "Baseline loss ratio rounds to 541.79%")
check(np.isclose(national["loss_ratio_strict"] * 100, 542.83, atol=.02), "Strict loss ratio rounds to 542.83%")

amount = joined.dropna(subset=["Claim_Amount"])
smokers = amount[amount.Smoking_Status.eq("Yes")].Claim_Amount
non = amount[amount.Smoking_Status.eq("No")].Claim_Amount
west = amount[amount.Region.eq("West")].Claim_Amount
east = amount[amount.Region.eq("East")].Claim_Amount
test1 = stats.ttest_ind(smokers, non, equal_var=False)
test2 = stats.ttest_ind(west, east, equal_var=False)
test3 = stats.ttest_1samp(ag.loc[ag.Region.eq("West"), "Fraud_Association"], ag.Fraud_Association.mean())
test4 = stats.chi2_contingency(pd.crosstab(joined.Claim_Type, joined.Claim_Status))
test5 = stats.pearsonr(amount.Risk_Score, amount.Claim_Amount)
check(test1.pvalue < 0.001 and .18 < test2.pvalue < .21 and test3.pvalue < .001 and test4.pvalue < .001 and test5.pvalue < .001, "Five hypothesis decisions match reported results")
flag_rate = national["fraud_ratio"]
prob_5 = stats.binom.pmf(5,100,flag_rate)
prob_10 = stats.binom.sf(9,100,flag_rate)
prob_11 = stats.binom.sf(10,100,flag_rate)
check(round(prob_5*100,1)==16.7 and round(prob_10*100,1)==7.1 and round(prob_11*100,1)==3.4, "Binomial probabilities match slide values")
linked_flags = int(cl.Fraud_Flag.eq("Yes").sum())
agent_flags = int(ag.Fraud_Association.sum())
check((agent_flags, linked_flags)==(284,282), "Documented agent-master vs linked fraud count discrepancy retained")

with zipfile.ZipFile(BASE / "AegisLife_Project_3.pbix") as z:
    check(z.testzip() is None, "PBIX archive integrity")
    layout = json.loads(z.read("Report/Layout").decode("utf-16-le"))
    sections = [s["displayName"] for s in layout["sections"]]
    check(len(sections)==6, "Six dashboard pages present: " + ", ".join(sections))
    exec_page = layout["sections"][0]
    refs = {v["queryRef"] for r in exec_page["visualContainers"]
            for group in json.loads(r["config"]).get("singleVisual", {}).get("projections",{}).values() for v in group}
    for name in ("Total Claims","Average Claim Amount","Approval Rate","Fraud Ratio","Policy Lapse Rate","Loss Ratio"):
        check("Claim_History."+name in refs, "Executive report layout has " + name + " reference")

notes = [
    "AegisLife offline validation results", "",
    *results, "", "Full-snapshot reference KPIs",
    *[f"{k}: {v}" for k,v in national.items()], "",
    "Hypothesis p-values: " + ", ".join(f"H{i+1}={t.pvalue:.8g}" for i,t in enumerate([test1,test2,test3,test4,test5])),
    f"Pearson r={test5.statistic:.6f}; binomial probabilities (5, >=10, >=11) = {prob_5:.6f}, {prob_10:.6f}, {prob_11:.6f}",
    "", "LIMITATION: SQLite and pandas match on offline source calculations. MySQL execution, live Power BI refresh, DAX evaluation and all regional RLS roles require the learner's environment.",
]
(OUT / "Validation_Results.txt").write_text("\n".join(notes)+"\n", encoding="utf-8")
print(f"{len(results)} checks passed. See verification/Validation_Results.txt.")
print(reference[["region","policies","claims","average_claim_amount","approval_rate","fraud_ratio","policy_lapse_rate","loss_ratio"]].to_string(index=False))
