# Day-1 Quickstart: Three 2-Hour Sprints to Go Live

Instead of reading every reference guide upfront, follow these three focused **2-hour sprints** to unblock governance sign-offs (`D01`–`D14`) on Day 1 while standing up asset authoring and Phase 2 readiness incrementally.

---

## Sprint 1: Governance & Backlog Live (~2 Hours)
**Goal:** Unblock `D01`–`D14` open decisions, triage overdue schedule dates (`R01`), and bring `FM_Model_Backlog` online.

1. **Raise IT Ticket for 5 Entra ID Security Groups** (`Guide 01` Step 1):
   - Request `SG-FM-Governance`, `SG-FM-EvalTeam`, `SG-FM-Reviewers`, `SG-FM-CloudCoE`, and `SG-FM-CatalogueReaders`.
   - **Record every group's Entra Object ID (GUID)** for `ensureUser` permission locks.
2. **Create SharePoint Site `FM-CQMA-Hub`** (`Guide 01` Steps 2–3):
   - Set Privacy = Private, Sensitivity = `Restricted - Synthetic`, and create the custom `Contribute without Delete` permission level.
3. **Create & Seed First 2 Lists** (`Guide 01` Steps 5–7):
   - `FM_Decision_Log` (index `DecisionID`, `Decision_Status`; seed `D01`–`D14`).
   - `FM_Model_Backlog` (index `ModelID`, `Wave`, `Eligibility_Status`; import `04_Model_Deployments_Backlog_Seed.csv`).
4. **Deploy Flow `FM-01-Intake-and-Decision-Gate`** (`Guide 02` Flow 1):
   - Trigger the **`BULK-METHODOLOGY` Adaptive Card** (`adaptive_card_methodology_bulk_triage.json`) to close `D05`–`D09` in one Model Governance + Zoltan Cseh submission, and route `D01`–`D04`, `D10`–`D14` individually.

**Sprint 1 Exit Check:** Governance team can approve `D05`–`D09` in Teams and track `D13` Wave 2 eligibility live.

---

## Sprint 2: Synthetic Asset Authoring Live (~2 Hours)
**Goal:** Unblock Business SMEs and Data Science to draft `KB v1.0` (`T21`–`T25`) and `prompts v1.0` (`T27`–`T31`).

1. **Create `StoreA_Inputs` Library & Isolated Subfolders** (`Guide 01` Step 4):
   - Configure Major Versioning (500), Content Approval, and Purview `Restricted - Synthetic` label.
   - **Break inheritance** immediately on `Artefact_Log_Restricted/` and `Held_Out_10pct/` (remove Reviewers, Cloud CoE, and Catalogue Readers).
2. **Create & Seed Metric & Prompt Lists**:
   - `FM_Metric_Library` (index `MetricID`; import `05_Metric_Library_Seed.csv` summing to `100` prompts).
   - `FM_Prompt_Drafts` (index `PromptID`, `MetricID`, `Review_Status`, `Author_Email`).
3. **Deploy `FM-CQMA Governance & Evaluation Copilot`** (`Guide 03`):
   - Enforce Entra ID tenant auth, **Web Search = OFF**, **Moderation = High**.
   - Attach **only** `Protocol_and_Rubrics/`, `KB_Blueprint/`, and `FM_Metric_Library` (verify blocklist excludes `Artefact_Log_Restricted/` and `Held_Out_10pct/`).
   - Enable Topics 1, 3 (`FM_Prompt_Drafts`), and 5; publish to Teams for `SG-FM-Governance`, `SG-FM-EvalTeam`, and `SG-FM-Reviewers`.

**Sprint 2 Exit Check:** SMEs draft `SYNTHETIC`-tagged prompts in Teams Copilot Studio directly into `FM_Prompt_Drafts` with zero Excel file locks.

---

## Sprint 3: Ingestion, Blind Review & Catalogue Live (~2 Hours)
**Goal:** Complete Phase 1 end-to-end readiness prior to Phase 2 Cloud CoE Foundry runs (`T34`–`T38`).

1. **Create Remaining Libraries & Lists** (`Guide 01`):
   - Libraries: `StoreB_RawOutputs`, `StoreC_Published_Reports`, `Handoff_Staging` (`Outbound_To_Foundry/`, `Inbound_From_Foundry/`, `Quarantine_Invalid/`).
   - Lists (with Indexed Columns created before load): `FM_Evaluation_Runs`, `FM_Scoring_Results`, `FM_Manual_Reviews`, `FM_Evidence_Register`, `FM_Catalogue_Findings`.
2. **Build Flows `FM-02` through `FM-06`** (`Guide 02`):
   - Verify `FM-03` uses 30s delay + `byte_size` check + SharePoint-only ingestion (no per-row Excel writes) and `ensureUser` Read-Only locks.
   - Verify `FM-05` uses `Trigger Condition` + Concurrency 1 + `Locking_Evidence`.
3. **Build Blind Reviewer Power App, Excel Scorecard & Power BI Catalogue** (`Guide 04`):
   - Build `FM-CQMA Blind Reviewer` Canvas App on `FM_Manual_Reviews` (with MS Forms fallback).
   - Connect `Consolidated_Scorecard.xlsx` to `FM_Scoring_Results` via Power Query (clamped `MAX(0,...)` / `MIN(100,...)` CI formulas).
   - Publish `FM_Model_Catalogue.pbix` Workspace App for `SG-FM-CatalogueReaders`.
4. **Hand Off Packager to Cloud CoE:** Share `03_STARTER_ASSETS/foundry-handoff-tools/package_inbound_bundle.py` for Cloud CoE's Phase 2 Foundry compute environment.

**Sprint 3 Exit Check:** Run a synthetic test manifest through `Inbound_From_Foundry/`, verify `FM-03` archives to `StoreB_RawOutputs` and populates `FM_Scoring_Results`, and confirm Blind Reviewer + Power BI refresh cleanly.
