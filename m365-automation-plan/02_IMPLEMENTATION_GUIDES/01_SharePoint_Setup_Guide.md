# Guide 01: SharePoint Online Setup Guide (Stores A, B, C & Governance Lists)

**Audience:** Bank Evaluation Team / Site Owner building in a corporate browser (zero PowerShell or admin elevation required).  
**Target Site:** `https://<tenant>.sharepoint.com/sites/FM-CQMA-Hub`

---

## Step 1: Request Entra ID Security Groups (IT Ticket)

Before creating the site, raise an internal IT access request for **5 Entra ID Security Groups** (never assign individual users directly; see `T05` Watch-out):

| Security Group | Members | SharePoint Role |
|---|---|---|
| `SG-FM-Governance` | Model Governance team, InfoSec, Data Protection, Procurement | Site Owners / Approval Sign-off / Read `Held_Out_10pct` |
| `SG-FM-EvalTeam` | Zoltan Cseh, Data Science team | Members (`Contribute without Delete` on Store A, full run management) |
| `SG-FM-Reviewers` | Business SMEs, Human Calibration Reviewers | Contribute on `FM_Manual_Reviews` & Read on assigned review batches |
| `SG-FM-CloudCoE` | Cloud CoE Foundry Operators | Read on `Handoff_Staging/Outbound_To_Foundry`; Contribute without Delete on `Inbound_From_Foundry` |
| `SG-FM-CatalogueReaders` | General Bank AI / Use-Case Builders | Read-Only on `FM_Catalogue_Findings` & `StoreC_Published_Reports` |

**Step 1.1 — Record Entra ID Group Object IDs (GUIDs):** When IT provisions the 5 `SG-FM-*` Entra Security Groups, record each group's **Object ID (GUID)** from Entra ID / IT confirmation. Flows `FM-02`, `FM-03`, and `FM-05` require `c:0t.c|tenant|<OBJECT_ID>` with `_api/web/ensureuser` to assign item-level Read-Only permissions cleanly.

---

## Step 2: Create the SharePoint Communication / Team Site

1. Open Microsoft 365 App Launcher -> **SharePoint** -> **+ Create site**.
2. Choose **Team site** (or **Communication site** if your tenant restricts Team site M365 Group creation; choose **Standard team** template without public visibility).
3. Set **Site name**: `FM-CQMA-Hub`.
4. Set **Privacy settings**: **Private - only members can access this site**.
5. Set **Classification / Sensitivity label** (if enabled in tenant): `Restricted - Synthetic`.
6. Click **Finish**.

---

## Step 3: Create the Custom `Contribute without Delete` Permission Level

To mirror ADLS Gen2 immutability for raw outputs and evidence:
1. Click the **Settings gear** (top right) -> **Site permissions** -> **Advanced permissions settings**.
2. In the top ribbon, click **Permission Levels**.
3. Click **Contribute**.
4. Scroll to the bottom and click **Copy Permission Level**.
5. Name it: `Contribute without Delete`.
6. Under **List Permissions**, **uncheck** these two boxes:
   - `Delete Items`
   - `Delete Versions`
7. Click **Create**.

---

## Step 4: Create the 4 Document Libraries & Folder Hierarchy

In **Site contents** -> **+ New** -> **Document library**, create these 4 libraries:

| Library Name | Description | Versioning & Approval Settings |
|---|---|---|
| `StoreA_Inputs` | Mirrors Store A (KB, Prompts, Rubrics, Tabular, Fact Register) | Library settings -> Versioning: **Require content approval = Yes**, **Create major versions = Yes (keep 500)**, **Require Check Out = No**. |
| `StoreB_RawOutputs` | Mirrors Store B (Immutable raw outputs from Foundry) | Versioning: **Major versions = Yes (keep 500)**. Permissions: Break inheritance; grant `SG-FM-EvalTeam` & service account `Contribute without Delete`; **after ingestion `FM-03` locks items to Read-Only**. |
| `StoreC_Published_Reports` | Mirrors Store C (Approved scorecards, Power BI exports) | Versioning: **Major versions = Yes (keep 500)**, **Require content approval = Yes**. Grant `SG-FM-CatalogueReaders` **Read**. |
| `Handoff_Staging` | Dual-Identity Bridge between M365 and Phase 2 Foundry | Versioning: **Major versions = Yes (keep 100)**. Break inheritance on subfolders per Section 4.1 below. |

### 4.1 Exact Subfolder Trees & Permission Isolation

Create these folders inside `StoreA_Inputs`:
- `Protocol_and_Rubrics/` (Test Protocol v1, Scoring Specification, Smoke-test questions)
- `Governance_Signoffs/` (T03 InfoSec sign-off, T06 Marketplace provider terms)
- `KB_Blueprint/` (T21 100–200 doc inventory & EN/BM mix tracker)
- `KB_Documents_v0_9/` (Draft synthetic Maybank look-alike docs)
- `KB_Documents_v1_0/` (Frozen KB v1.0 — **Break inheritance** after `T25` freeze: Read-Only for all)
- `Tabular_Datasets/` (T23 XLSX/CSV loan book, P&L, FX tables + formula answer keys)
- `Fact_Register/` (T22 Fact ID -> Ground Truth register)
- `Prompt_Sets/` (`prompts_v0_9.csv`, `prompts_v1_0.json`, `system_prompts_v1_0.json`, `Mock_Tools/`)
- `Artefact_Log_Restricted/` (**CRITICAL ISOLATION:** Click `...` -> **Manage access** -> **Advanced** -> **Stop Inheriting Permissions** -> Remove everyone except `SG-FM-Governance` and `SG-FM-EvalTeam`!)
- `Held_Out_10pct/` (**CRITICAL ISOLATION:** Stop Inheriting Permissions -> Grant **Read/Edit ONLY** to `SG-FM-Governance` and `Zoltan Cseh`; remove `SG-FM-CloudCoE`, `SG-FM-Reviewers`, and `SG-FM-CatalogueReaders`!)

Create these folders inside `Handoff_Staging`:
- `Outbound_To_Foundry/` (Break inheritance: `SG-FM-EvalTeam` = Contribute without Delete; `SG-FM-CloudCoE` = **Read only**)
- `Inbound_From_Foundry/` (Break inheritance: `SG-FM-CloudCoE` = **Contribute without Delete**; `SG-FM-EvalTeam` = Contribute without Delete)
- `Quarantine_Invalid/` (Break inheritance: `SG-FM-EvalTeam` = Contribute without Delete; `SG-FM-CloudCoE` = **Read only**)

### 4.2 Add Required Custom Columns to Libraries

On `StoreA_Inputs`, `StoreB_RawOutputs`, and `Handoff_Staging`, add these columns (Library settings -> **Create column**):
- `Asset_Version` (Single line of text, e.g. `v1.0`)
- `Synthetic_Verified` (Choice: `Yes`, `No`, default `No`)
- `RunID` (Single line of text — **Index this column** on `StoreB_RawOutputs`!)
- `SHA256_Checksum` (Single line of text)

### 4.3 Apply Microsoft Purview Sensitivity & Retention Labels

1. Open `StoreA_Inputs` -> **Library settings** -> **Default sensitivity label** (if tenant-enabled) -> Select `Restricted - Synthetic`.
2. For `StoreB_RawOutputs` and `FM_Evidence_Register`, once `D12` retention duration is confirmed, go to **Library/List settings** -> **Apply label to items in this list or library** -> select the approved Purview Record Retention label (e.g., `Model-Governance-Evidence-7Y`).

---

## Step 5: Create the 9 SharePoint Lists

In **Site contents** -> **+ New** -> **List** -> **Blank list**, create all 9 lists using the exact internal/display column names and types defined in [`SHAREPOINT_LIST_SCHEMAS.md`](../03_STARTER_ASSETS/sharepoint-schemas/SHAREPOINT_LIST_SCHEMAS.md):

1. `FM_Model_Backlog` (16-model register from `Model Deployments`)
2. `FM_Metric_Library` (8 cross-quality metrics from `Metric Plan`)
3. `FM_Evaluation_Runs` (Run config, Wave, Judge ID, Filter ID, Budget, Status including `Locking_Evidence`)
4. `FM_Scoring_Results` (0–100 scores, CIs, rating bands, p50/p95 latency, cost — **NO cross-metric average column**)
5. `FM_Manual_Reviews` (T18 human calibration, M02/M07 blind scoring, T40 error analysis — includes `Dedupe_Key`, `Pair_ID`, and inline prompt/response text for the Blind Reviewer Power App)
6. `FM_Evidence_Register` (Immutable audit proof linking KB/Prompt/System/Judge versions & Store B paths — **Break inheritance: `Contribute without Delete` + Flow `FM-05` Read-Only item lock**)
7. `FM_Decision_Log` (`D01`–`D14` open decisions & `DP01`–`DP06` dependency gates)
8. `FM_Catalogue_Findings` (Published advisory ratings, caveats, guardrails — **Break inheritance: `SG-FM-CatalogueReaders` = Read only**, view filtered to `Approval_Status = Approved`)
9. `FM_Prompt_Drafts` (Multi-SME Copilot Studio prompt drafting & `T31` peer review queue — replaces Excel drafting locks)

---

## Step 6: Create Indexed Columns BEFORE Importing Data (5,000-Item Threshold Protection)

In `FM_Scoring_Results`, `FM_Manual_Reviews`, and `FM_Evaluation_Runs`, wave runs with 3x–5x repeats across 16 models will exceed 5,000 rows (`~320 x 16 = 5,120+` raw rows). **Create indexes BEFORE data load:**
1. Open List -> **Settings gear** -> **List settings**.
2. Scroll down and click **Indexed columns** -> **Create a new index**.
3. Create separate indexes on:
   - `FM_Scoring_Results`: `RunID`, `ModelID`, `MetricID`, `Wave`, `Rating_Band`
   - `FM_Manual_Reviews`: `RunID`, `MetricID`, `Review_Type`, `Review_Status`, `Dedupe_Key` (Enforce unique values), `Pair_ID`
   - `FM_Evaluation_Runs`: `RunID`, `Wave`, `Run_Status`
   - `FM_Evidence_Register`: `EvidenceID`, `RunID`, `ModelID`
   - `FM_Catalogue_Findings`: `ModelID`, `MetricID`, `Approval_Status`
   - `FM_Prompt_Drafts`: `PromptID` (Enforce unique values), `MetricID`, `Review_Status`, `Author_Email`

---

## Step 7: Seed Initial Data from Starter CSVs

1. Open `FM_Model_Backlog` -> **Edit in grid view** (or **+ New** -> **From Excel** when creating) and load the 16 rows from `03_STARTER_ASSETS/excel-csv-templates/04_Model_Deployments_Backlog_Seed.csv`.
2. Open `FM_Metric_Library` and load the 8 rows (`M01`–`M08`) from `03_STARTER_ASSETS/excel-csv-templates/05_Metric_Library_Seed.csv`.
3. Seed `FM_Decision_Log` with `D01`–`D14` (Status = `Open`) from `Decisions` sheet of `FM Cross-Quality Evaluation - Foundry Project Plan.xlsx`.
4. Upload `03_STARTER_ASSETS/excel-csv-templates/03_Consolidated_Scorecard_Template.csv` (converted to `.xlsx` in Excel Online with formatted Excel Tables) into `StoreC_Published_Reports/Consolidated_Scorecard.xlsx`.
