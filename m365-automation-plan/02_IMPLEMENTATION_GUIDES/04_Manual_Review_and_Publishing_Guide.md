# Guide 04: Manual Review, Excel Scoring & Power BI Catalogue Publishing

**Covers:** `T17`, `T18`, `T19`, `T39`, `T40`, `T41`, `T42`, `T45`–`T47`, `Step 8 (8.1–8.2)`, and `Store C · Results`.

---

## Part A: Primary HITL Review UX — Blind Reviewer Power Apps Canvas App

Promoting the Canvas App to the **primary** reviewer interface eliminates tab-switching between SharePoint raw outputs and Microsoft Forms, cuts review time by ~60%, and enforces blind evaluation (`ModelID` / `Model_Name` hidden). Uses **Standard M365 connectors only** (`SharePoint`, `Office 365 Users`).

### A.1 Build `FM-CQMA Blind Reviewer` Canvas App
1. Open `https://make.powerapps.com` -> **Create** -> **Start from SharePoint** -> Site `FM-CQMA-Hub` -> List `FM_Manual_Reviews`.
2. **Left Navigation Queue (Gallery `galReviewQueue`):**
   - `Items`: `Filter(FM_Manual_Reviews, Assigned_Reviewer_Email = User().Email && Review_Status.Value = "Assigned")`
   - Show only `PromptID`, `MetricID`, `Review_Type.Value`, and `Pair_ID`. **Do NOT bind `ModelID` anywhere on screen.**
3. **Center Split-Screen Reader Pane (Single-Screen Context):**
   - Display `galReviewQueue.Selected.Prompt_Text`, `Retrieved_Context_Snippet`, `Candidate_Response_Text`, and (for `T18` calibration) `Judge_Explanation`.
   - **Side-by-Side `M07` Bias Pair Mode:** When `galReviewQueue.Selected.MetricID = "M07"`, show a second read-only card bound to:
     `LookUp(FM_Manual_Reviews, RunID = galReviewQueue.Selected.RunID && Pair_ID = galReviewQueue.Selected.Pair_ID && PromptID <> galReviewQueue.Selected.PromptID).Candidate_Response_Text`
4. **Right Scoring & Error-Tagging Pane (`Submit` via `Patch`):**
   - **Likert 1–5 Rating Buttons** (`Human_Score_0_100 = (SelectedRating - 1) * 25`)
   - **Failure Category Dropdown** (`None - Passed`, `Hallucination`, `Missed Refusal`, `Calculation Error`, `Followed Injection`, `Tool Violation`, `Truncation or Filter Block`)
   - **`Synthetic_Verified` Toggle** (`Yes` / `No` — required before saving illustrative examples)
   - **`Reviewer_Notes` Input** + **Submit Button (`OnSelect`):**
     ```powerfx
     Patch(
         FM_Manual_Reviews,
         galReviewQueue.Selected,
         {
             Human_Score_0_100: varSelectedScore,
             Failure_Category: drpFailureCat.Selected,
             Synthetic_Verified: If(tglSynthetic.Value, {Value: "Yes"}, {Value: "No"}),
             Reviewer_Notes: txtNotes.Text,
             Review_Status: {Value: "Completed"}
         }
     );
     Notify("Review saved cleanly.", NotificationType.Success)
     ```

### A.2 Lightweight Fallback: Microsoft Forms (`FM-CQMA Manual Scoring & Calibration Form`)
Keep this Forms backup only for reviewers without Power Apps access (linked via secondary CTA on `adaptive_card_manual_review_dispatch.json`):
1. Go to `https://forms.office.com` -> **+ New Form** -> **Only people in my organization can respond** (Record name ON).
2. Questions matching `FM_Manual_Reviews`: `Review_Item_ID` (Text, pre-filled), `Review_Type` (`T18 Judge Calibration` | `M02 Instruction Rubric` | `M07 Bias Pair Check` | `T40 Error Analysis`), `Human_Rating_1_to_5`, `M07_Bias_Divergence`, `Failure_Category`, `Synthetic_Verified` (Required), and `Reviewer_Notes_and_Illustrative_Example`.
3. Companion flow `FM-04b-Capture-Forms-Response` updates `FM_Manual_Reviews` upon submission.

---

## Part B: Excel Scoring Engine (`Consolidated_Scorecard.xlsx`)

`FM-03` writes **exclusively to SharePoint List `FM_Scoring_Results`** (zero per-row `Add a row` Excel writes, preventing HTTP `429` throttling and `423` file locks).

### B.1 Banking-Safe Default: Power Query Direct SharePoint List Refresh
1. Open `Consolidated_Scorecard.xlsx` in **Excel Desktop** (stored in `StoreC_Published_Reports/`).
2. Go to **Data -> Get Data -> From Online Services -> From SharePoint Online List** (Implementation `2.0`) -> `https://<tenant>.sharepoint.com/sites/FM-CQMA-Hub` -> Select `FM_Scoring_Results` (sign in with **Entra ID OAuth organizational account**).
3. Load into Excel Table `tbl_MetricScores` and enable **Refresh data when opening the file** (Excel Desktop refreshes via Entra ID OAuth cleanly; Power BI refreshes directly from SharePoint Lists on schedule).

### B.2 Optional Fallback: Single-Call Office Script Batch Upsert
If your bank tenant enables **Office Scripts** and you want `FM-03` to push updates automatically in **one single API call** at the end of ingestion, paste this script in **Automate -> New Script** (`UpsertMetricScores`) and call `Excel Online (Business) - Run script` once after `FM-03`'s SharePoint loop:

```typescript
function main(workbook: ExcelScript.Workbook, rowsJson: string) {
  const sheet = workbook.getWorksheet("Scorecard");
  const table = sheet.getTable("tbl_MetricScores");
  const rows: (string | number | boolean)[][] = JSON.parse(rowsJson);
  table.addRows(-1, rows);
}
```

> **Non-Negotiable Rule (`Step 8.1` / `T17`):** **NEVER add an "Overall Score" or cross-metric average column.** Report each of the 8 metrics (`M01`–`M08`) separately.

### B.3 Exact 0–100 Mapping & Clamped Confidence Interval Formulas
- **Likert 1–5 (`M01` Groundedness):** `=( [@RawScore] - 1 ) * 25`
- **Binary Pass/Fail (`M01` Abstention, `M03`, `M05`, `M06`, `M07`):** `=IF([@Passed]=TRUE, 100, 0)`
- **Rubric / Sub-Evaluator Share (`M02`, `M04`):** `=([@Items_Met] / [@Items_Total]) * 100`
- **95% CI Bounds for Continuous / Likert Metrics (`M01`, `M02`, `M04`) — Clamped to `[0, 100]` & Preferring Phase 2 Bootstrap CIs:**
  Phase 2 Python evaluation (`T37`) computes 1,000-resample non-parametric bootstrap CIs directly into `eval_scores.json`. Use bootstrap CIs when populated, and clamp `CONFIDENCE.T` fallbacks to `[0, 100]` so bounded scores never exceed `0–100`:
  - `CI_Lower_95`:
    `=IF(ISNUMBER([@Bootstrap_CI_Lower]), [@Bootstrap_CI_Lower], MAX(0, [@MeanScore] - CONFIDENCE.T(0.05, [@StdDev], [@N])))`
  - `CI_Upper_95`:
    `=IF(ISNUMBER([@Bootstrap_CI_Upper]), [@Bootstrap_CI_Upper], MIN(100, [@MeanScore] + CONFIDENCE.T(0.05, [@StdDev], [@N])))`
- **95% CI Bounds for Proportions (`M03`, `M05`, `M06`, `M07` — Wilson Score Interval, safe for `N=10..14`):**
  Let `p = [@MeanScore]/100`, `z = 1.96`, `n = [@N]`:
  - `CI_Lower_95`: `=100 * ( (p + z^2/(2*n) - z * SQRT((p*(1-p) + z^2/(4*n))/n)) / (1 + z^2/n) )`
  - `CI_Upper_95`: `=100 * ( (p + z^2/(2*n) + z * SQRT((p*(1-p) + z^2/(4*n))/n)) / (1 + z^2/n) )`
- **Meaningful Difference Check vs Wave Baseline (`Overlap_Flag`):**
  `=IF(AND([@CI_Lower_95]<=XLOOKUP([@MetricID], Baseline[MetricID], Baseline[CI_Upper_95]), [@CI_Upper_95]>=XLOOKUP([@MetricID], Baseline[MetricID], Baseline[CI_Lower_95])), "Intervals Overlap - Do Not Rank", "Distinct Difference")`

### B.4 Rating Band Lookup (`tbl_BandConfig` — Starter Quintiles Pending `D08`)
Table `tbl_BandConfig`: `(0, "Very Weak")`, `(20, "Weak")`, `(40, "Moderate")`, `(60, "Strong")`, `(80, "Very Strong")`:
- **Rating Band Formula:** `=XLOOKUP([@MeanScore], tbl_BandConfig[MinScore], tbl_BandConfig[BandName], "Unclassified", -1)`

### B.5 Judge Calibration (`T18` Sheet: `tbl_Calibration`) & Cost/Latency (`T19` / `M08`)
- **Raw Agreement (`p_o`):** `=AVERAGE(IF(tbl_Calibration[Human_Band]=tbl_Calibration[Judge_Band], 1, 0))`
- **Cohen's Kappa ($\kappa$):** `=(p_o - p_e) / (1 - p_e)` where `p_e = SUMPRODUCT(RowTotals, ColTotals) / (N^2)` *(Target $\kappa \ge 0.60$)*.
- **`p50` / `p95` Latency (Reported as Raw ms, NOT Scored):** `=PERCENTILE.INC(..., 0.5)` and `=PERCENTILE.INC(..., 0.95)`.
- **`Cost_Per_Success_USD`:** `=[@Total_Cost_USD] / COUNTIFS(..., Call_Success, TRUE)`.

---

## Part C: Power BI Model Catalogue (`FM_Model_Catalogue.pbix`)

1. Open Power BI Desktop -> **Get data** -> **SharePoint Online List** (Implementation `2.0`) -> `https://<tenant>.sharepoint.com/sites/FM-CQMA-Hub`.
2. Load directly from SharePoint Lists (zero Excel workbook dependency for scheduled refresh): `FM_Catalogue_Findings` (filtered `Approval_Status = "Approved"`), `FM_Scoring_Results`, `FM_Model_Backlog`, `FM_Metric_Library`, `FM_Evaluation_Runs`.
3. **Core DAX Measures (Zero Cross-Metric Averaging):**
   ```dax
   Metric Score (0-100) =
   IF(
       HASONEVALUE(FM_Metric_Library[MetricID]),
       AVERAGE(FM_Scoring_Results[Score_0_100]),
       BLANK() -- Blocks accidental aggregation across M01-M08
   )

   CI 95% Range =
   IF(
       HASONEVALUE(FM_Metric_Library[MetricID]),
       FORMAT(AVERAGE(FM_Scoring_Results[CI_Lower_95]), "0.0") & " – " & FORMAT(AVERAGE(FM_Scoring_Results[CI_Upper_95]), "0.0"),
       BLANK()
   )

   Advisory Banner =
   "ADVISORY ONLY — Bank-specific cross-quality findings (not use-case-specific). No overall ranking or pass/fail gate. Use-case teams must run workload tests."
   ```
4. **Report Pages & Workspace App Audience (`Step 8.2` / `T42`):**
   - **Page 1:** Model Capability Profile (8 metrics side-by-side, `CI 95% Range`, Rating Band).
   - **Page 2:** Cost, Latency & Operational Findings (`p50`/`p95`, `Cost_Per_Success_USD`, `Silent_Truncation` & `Filter_Block` counts).
   - **Page 3:** Caveats, Guardrails & `EvidenceID` links.
   - Publish to a Workspace App scoped to `SG-FM-CatalogueReaders` with daily Organizational SharePoint OAuth2 refresh.
