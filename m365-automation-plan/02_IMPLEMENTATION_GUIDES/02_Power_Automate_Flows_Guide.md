# Guide 02: Power Automate Cloud Flows Implementation Guide

**Audience:** Citizen Developer / Solutions Engineer working in the browser at `https://make.powerautomate.com`.  
**DLP Constraint:** Use **ONLY Standard M365 Business connectors** (`SharePoint`, `Microsoft Teams`, `Approvals`, `Office 365 Outlook`, `Excel Online (Business)`, `Microsoft Forms`, `Office 365 Users`, `Data Operations`, `Control`). Zero HTTP/Premium/3rd-party connectors.

---

## Pre-Flight: Solution Setup & DLP Verification

1. Go to `make.powerautomate.com` -> Select your corporate **Environment** (top-right).
2. Click **Solutions** -> **+ New solution** -> Display name: `FM-CQMA-Automation`, Publisher: your Bank CoE publisher (or Default Publisher), Version: `1.0.0.0`.
3. Verify your tenant DLP policy allows `SharePoint`, `Teams`, `Approvals`, `Excel Online (Business)`, `Forms`, and `Outlook` in the same **Business** data group before building.
4. For every **Scope** action used in Error Handling below, apply this standard **Try / Catch / Finally** pattern:
   - `Scope_Try`: Main business logic.
   - `Scope_Catch`: Click `...` -> **Configure run after** -> Check **has failed**, **is skipped**, **has timed out**. Inside `Scope_Catch`, post an error Adaptive Card/message to the Eval Team Teams channel using `result('Scope_Try')` (exact expression in `power_automate_expressions_reference.md`) and terminate with **Failed**.
   - `Scope_Finally`: Click `...` -> **Configure run after** -> Check all 4 statuses (**is successful**, **has failed**, **is skipped**, **has timed out**). Write audit log status to `FM_Evaluation_Runs` or `FM_Decision_Log`.

---

## Flow 1: `FM-01-Intake-and-Decision-Gate`

**Covers Tasks:** `T01`, `T02`, `T03`, `T04`, `T06`, `T10`, `T11`, `T15`, `T16`, `T17`, `T35`, `T38` (Gates `D01`–`D14`).

1. Inside Solution `FM-CQMA-Automation`, click **+ New** -> **Automation** -> **Cloud flow** -> **Automated**.
2. **Trigger:** `SharePoint - When an item is created or modified` -> Site: `FM-CQMA-Hub`, List: `FM_Decision_Log`.
3. **Trigger Condition** (Settings -> Trigger conditions):
   `@equals(triggerOutputs()?['body/Decision_Status/Value'],'Pending Approval')`
   *(Prevents infinite loop when the flow updates items back to `Decided`, `Deferred`, or `Rejected`.)*
4. **Action 1 (`Switch` on `DecisionID`):**
   - **Case `BULK-METHODOLOGY` (Fast-Track Methodology Baseline `D05`–`D09`):**
     - **Action:** `Teams - Post adaptive card and wait for a response` using `03_STARTER_ASSETS/power-automate-snippets/adaptive_card_methodology_bulk_triage.json` assigned to **Model Governance Lead** & **Zoltan Cseh**.
     - **Atomic Update Loop (`Apply to each` over `['D05','D06','D07','D08','D09']`, Concurrency = 1):**
       - `SharePoint - Get items` on `FM_Decision_Log` (`DecisionID eq '<item>'`).
       - `SharePoint - Update item` setting each individual decision's `Decision_Status` (`Decided` or `Deferred`), `Recorded_Decision` (recommended default OR custom override text from `d05Override`–`d09Override`), and `Decision_Date = utcNow()`.
       - *(A minor adjustment or deferral on one item such as `D08` band cutoffs updates that item cleanly without blocking the remaining 4 items in the bundle.)*
   - **Case `D13` (Wave 2 Eligibility & Hosting Route — `T38`):**
     - **Action:** `Approvals - Start and wait for an approval` -> Approval type: **Approve/Reject - Everyone must approve** -> Assigned to: Model Governance Lead; InfoSec Lead; Procurement Lead; Cloud CoE Lead.
     - **Parallel/Follow-up Card:** `Teams - Post card in a chat or channel` using `03_STARTER_ASSETS/power-automate-snippets/adaptive_card_decision_gate_approval.json`.
   - **Case `D11` (Budget Ceiling — `T35`):** Assign to `Finance Lead; Zoltan Cseh`.
   - **Default Case (Standalone Gates `D01`–`D04`, `D10`, `D12`, `D14`):** Assign to `Decision_Owner` column from `FM_Decision_Log`.
5. **Action 2 (`Condition` on standalone `Outcome eq 'Approve'`):**
   - **If Yes:** `SharePoint - Update item` on `FM_Decision_Log` setting `Decision_Status = 'Decided'`, `Decision_Date = utcNow()`, `Approval_Comments = body('Start_and_wait_for_an_approval')?['responseSummary']`.
   - **If Yes AND `DecisionID eq 'D13'`:** `SharePoint - Get items` on `FM_Model_Backlog` with Filter Query `Wave eq '2'` -> `Apply to each` -> Update `Eligibility_Status = 'Approved'` and `Approved_Hosting_Route`.
   - **If No:** Update `Decision_Status = 'Rejected'` and notify `Zoltan Cseh` via Teams.

---

## Flow 2: `FM-02-KB-and-Prompt-Freeze-Approval`

**Covers Tasks:** `T20`, `T25`, `T28`, `T29`, `T31` (Store A Freeze & Outbound Handoff Generation).

1. **Trigger:** `SharePoint - For a selected file` (or `When a file is created or modified (properties only)` on `StoreA_Inputs` where `Freeze_Requested eq true`).
2. **Action 1 (`Scope_Try` - Pre-Freeze Validation & Prompt Compilation):**
   - `SharePoint - Get files (properties only)` on `StoreA_Inputs` with Filter Query `FSObjType eq 0 and Asset_Status eq 'Ready_For_Freeze'`.
   - `Filter array`: Verify every file has `Synthetic_Verified eq true` AND path does **not** contain `Artefact_Log_Restricted` and does **not** contain `Held_Out_10pct`.
   - `SharePoint - Get items` on `FM_Prompt_Drafts` (`Review_Status eq 'Approved for Freeze'`). Split into:
     - Active prompts (`Held_Out_Flag eq false`) -> Compose `prompts_v1_0.json` for `Outbound_To_Foundry/`.
     - Held-out prompts (`Held_Out_Flag eq true`) -> Archive exclusively to `StoreA_Inputs/Held_Out_10pct/`.
   - `Condition`: If any file fails `Synthetic_Verified`, terminate with `Cancelled` and post Teams warning to `Zoltan Cseh`.
3. **Action 2 (Dual-Control Approval):**
   - `Approvals - Start and wait for an approval` (Everyone must approve: **Business SME / Peer Reviewer** + **Model Governance Lead**).
4. **Action 3 (Copy to Frozen Folder & Generate Outbound Manifest):**
   - `Apply to each` (Concurrency = ON, Degree of Parallelism = **4**): `SharePoint - Copy file` into `StoreA_Inputs/KB_Documents_v1_0/` or `Prompt_Sets/v1_0/` AND copy safe bundle into `Handoff_Staging/Outbound_To_Foundry/<RunID>/`.
   - Write `prompts_v1_0.json` and `manifest.json` (matching `06_Foundry_Handoff_Manifest_Template.json` with `direction: "OUTBOUND_TO_FOUNDRY"`, `excluded_paths_verified: true`, and `byte_size` on each payload).
   - Mark frozen rows in `FM_Prompt_Drafts` as `Review_Status = 'Frozen'`.
5. **Action 4 (Idempotent Immutable Read-Only Lock via Entra `ensureUser`):**
   - Check `HasUniqueRoleAssignments` (`GET ...?$select=HasUniqueRoleAssignments`). If `false`:
   - Resolve principal IDs via `POST _api/web/ensureuser` with JSON body `{"logonName": "c:0t.c|tenant|<GROUP_OBJECT_ID>"}` for `SG-FM-Governance` and `SG-FM-EvalTeam` (see Section 5 of `power_automate_expressions_reference.md`).
   - Break inheritance (`copyRoleAssignments=false, clearSubscopes=true`) and assign Role Definition ID `1073741826` (Read) to both groups.
6. **Action 5 (Notify Cloud CoE):**
   - `Teams - Post message in a chat or channel` notifying `SG-FM-CloudCoE` that `<RunID>` Outbound Bundle is ready for Phase 2 pickup.

---

## Flow 3: `FM-03-Foundry-Inbound-Ingest-and-Validate`

**Covers Tasks:** `T19`, `T34`, `T36`, `T37`, `T39`, `T45` (Inbound Foundry Bridge, Store B Immutability & SharePoint-Only Ingestion).

1. **Trigger:** `SharePoint - When a file is created (properties only)` in `Handoff_Staging` where `Folder path` contains `Inbound_From_Foundry/` AND `File name with extension` equals `manifest.json` *(Cloud CoE follows the Upload-Last convention: upload `raw_outputs.json` and `eval_scores.json` first, then `manifest.json` last)*.
   - **Concurrency Control:** Trigger Settings -> Concurrency Control = **ON**, Degree of Parallelism = **1**.
2. **Action 0 (Multi-File Upload Race-Condition Guard):**
   - Immediately add `Schedule - Delay` for **30 seconds** (`PT30S`) so SharePoint finishes indexing sibling files.
   - `SharePoint - Get files (properties only)` in `<RunID>` folder (`Include Nested Items = Yes`).
   - Parse `manifest.json` (`Parse_Manifest_JSON`) using `03_STARTER_ASSETS/power-automate-snippets/parse_json_handoff_manifest.schema.json`.
   - Loop through `body('Parse_Manifest_JSON')?['payload_files']` and verify every listed `file_name` exists in the folder AND its SharePoint `{Size}` equals `byte_size`. If any file is missing or size-mismatched, delay one more `PT30S` and re-check; if still incomplete, Quarantine immediately.
3. **Action 1 (`Scope_Try` - Security & Methodology Gate Checks with Exact Nested Paths):**
   - `SharePoint - Get item` on `FM_Evaluation_Runs` matching `body('Parse_Manifest_JSON')?['run_id']`.
   - If `wave eq 2`: `SharePoint - Get items` on `FM_Decision_Log` (`DecisionID eq 'D13'`) -> Assert `Decision_Status eq 'Decided'`.
   - Assert `body('Parse_Manifest_JSON')?['protocol_versions']?['judge_model_id']` is non-empty, matches `FM_Evaluation_Runs.Judge_Model_ID`, and `not(contains(body('Parse_Manifest_JSON')?['execution_window']?['candidate_models'], body('Parse_Manifest_JSON')?['protocol_versions']?['judge_model_id']))`.
   - Assert `body('Parse_Manifest_JSON')?['protocol_versions']?['content_filter_id']` equals `FM_Evaluation_Runs.Content_Filter_ID`.
   - **If ANY check fails:** Call `Scope_Quarantine` -> `SharePoint - Move file` for all files in folder to `Handoff_Staging/Quarantine_Invalid/<RunID>/`, update `FM_Evaluation_Runs.Run_Status = 'Quarantined'`, alert Eval Team + Cloud CoE, and Terminate (`Failed`).
4. **Action 2 (Ingest `raw_outputs.json` & Lock Store B via `ensureUser`):**
   - `SharePoint - Get file content` (`raw_outputs.json`) -> `Parse JSON` using `parse_json_raw_output_record.schema.json`.
   - `SharePoint - Copy file` (`raw_outputs.json` & `manifest.json`) to `StoreB_RawOutputs/<RunID>/<ModelID>/`.
   - Run the idempotent `HasUniqueRoleAssignments` + `POST _api/web/ensureuser` Read-Only lock (`1073741826`) for `SG-FM-EvalTeam` and `SG-FM-Governance`.
   - Check each record for `finish_reason eq 'length'` (Silent Truncation) or `content_filter_triggered eq true` (Filter Block) -> Increment `Truncation_Count` and `Filter_Block_Count` variables (logged as findings, never errors!).
5. **Action 3 (Ingest `eval_scores.json` to SharePoint Only — Zero Per-Row Excel Writes):**
   - `SharePoint - Get file content` (`eval_scores.json`) -> `Parse JSON` using `parse_json_eval_score_record.schema.json`.
   - Validate automated 2nd-judge agreement (`second_judge_agreement_pct` from Step 7.3) directly here and flag any metric below governance agreement threshold (`< 75%`).
   - `Apply to each` (**Concurrency = ON, Degree of Parallelism = 4** — safe against SharePoint Lists, zero Excel lock risk):
     - Convert raw score to 0–100 using exact WDL expression (`power_automate_expressions_reference.md` Section 1).
     - `SharePoint - Create item` in `FM_Scoring_Results` (Retry Policy: **Exponential**, Count: **4**, Interval: `PT10S`, Max Interval: `PT5M`), writing `CI_Lower_95` and `CI_Upper_95` when pre-computed in `eval_scores.json`.
   - *(Workbook Sync: `Consolidated_Scorecard.xlsx` refreshes directly from `FM_Scoring_Results` via **Power Query**, or via an optional single-call `Excel Online (Business) - Run script` batch upsert — never per-row `Add a row`.)*
6. **Action 4 (Chain to Manual Review):**
   - Update `FM_Evaluation_Runs.Run_Status = 'Ingested_Pending_Review'`.

---

## Flow 4: `FM-04-Manual-Review-and-Calibration-Dispatch`

**Covers Tasks:** `T18` (30-item human calibration), `M02`/`M07` blind manual checks, `T40` (Error analysis). *(Automated 20% 2nd LLM judge runs in Foundry and is validated inside `FM-03` — never duplicated into human queues.)*

1. **Trigger:** `SharePoint - When an item is created or modified` on `FM_Evaluation_Runs` with Trigger Condition `@equals(triggerOutputs()?['body/Run_Status/Value'],'Ingested_Pending_Review')`.
2. **Action 1 (Select & Deduplicate Human-Only Review Samples):**
   - `SharePoint - Get items` on `FM_Scoring_Results` (`RunID eq '<RunID>'`, Pagination = ON, Threshold = 5000) and parse `raw_outputs.json` from `StoreB_RawOutputs` to retrieve `Prompt_Text`, `Retrieved_Context_Snippet`, `Candidate_Response_Text`, `Pair_ID`, and `Judge_Explanation`.
   - **Branch A (`T40` Error Analysis):** Low-scoring/failed items (`Score_0_100 lt 60` or `Silent_Truncation eq true` or `Filter_Blocked eq true`).
   - **Branch B (`T18` Human Calibration + `M02`/`M07` Blind Checks):** First 30 AI-judged items per metric (sorted deterministically by `PromptID`) plus `M07` matched pairs.
   - **Deduplication (`union`):** Merge Branch A and Branch B on unique `Dedupe_Key = concat(RunID,'-',ModelID,'-',PromptID)` so overlapping items create **exactly one** review task.
3. **Action 2 (Populate Blind Review Queue & Dispatch Teams Adaptive Card):**
   - `Apply to each` (Concurrency = 4): `SharePoint - Create item` in `FM_Manual_Reviews` setting `Dedupe_Key`, `Prompt_Text`, `Retrieved_Context_Snippet`, `Candidate_Response_Text`, `Pair_ID`, `Judge_Explanation`, and `Review_Status = 'Assigned'`.
   - `Teams - Post card in a chat or channel` using `03_STARTER_ASSETS/power-automate-snippets/adaptive_card_manual_review_dispatch.json` linking directly to the **Blind Reviewer Power Apps Canvas App** (`${PowerAppsReviewerURL}`).
4. **Companion Fallback Sub-Flow (`FM-04b-Capture-Forms-Response` — Optional Backup Only):**
   - Triggered only if a reviewer uses the fallback Microsoft Form: `Microsoft Forms - When a new response is submitted` -> `Get response details` -> `SharePoint - Update item` on `FM_Manual_Reviews`.

---

## Flow 5: `FM-05-Evidence-Register-and-Catalogue-Publish`

**Covers Tasks:** `T41`, `T42`, `T46`, `T47` (Immutable Evidence Register + Advisory-Only Catalogue Gate).

1. **Trigger:** `SharePoint - When an item is created or modified` on `FM_Evaluation_Runs`.
   - **Trigger Condition (Mandatory):** `@and(equals(triggerOutputs()?['body/Run_Status/Value'],'Calibrated'), equals(triggerOutputs()?['body/T18_Calibration_Complete'], true))`
   - **Concurrency Control:** **ON**, Degree of Parallelism = **1** (prevents duplicate Evidence Register writes when reviewers submit simultaneously).
2. **Action 0 (`Scope_Try` — Optimistic Lock):**
   - Immediately run `SharePoint - Update item` on `FM_Evaluation_Runs` setting `Run_Status = 'Locking_Evidence'` (prevents re-entry).
3. **Action 1 (Mandatory Completeness Validation — `T41`/`T46`):**
   - Verify non-empty: `KB_Version`, `Prompts_Version`, `System_Prompt_Version`, `Judge_Model_Version`, `StoreB_Folder_URI`, `T18_Calibration_Complete eq true`.
   - If any field is missing, post Teams error card and Terminate (`Failed`).
4. **Action 2 (Write Immutable Evidence Register Record via `ensureUser`):**
   - `SharePoint - Create item` in `FM_Evidence_Register`.
   - Run the idempotent `HasUniqueRoleAssignments` + `POST _api/web/ensureuser` Read-Only lock (`1073741826`) for `SG-FM-Governance` and `SG-FM-EvalTeam`.
5. **Action 3 (Model Governance Catalogue Sign-off — `T42`/`T47`):**
   - `Teams - Post adaptive card and wait for a response` using `adaptive_card_catalogue_publish_signoff.json` assigned to `SG-FM-Governance`.
   - Verify the payload explicitly contains `Advisory_Only = true` and `Not_Use_Case_Specific_Caveat` is non-empty, and **no overall cross-metric average** is present.
6. **Action 4 (Publish to Catalogue & Close Run):**
   - `Apply to each` over the 8 per-metric findings: `SharePoint - Create item` / `Update item` in `FM_Catalogue_Findings` with `Approval_Status = 'Approved'`, `EvidenceID = <new ID>`.
   - Update `FM_Evaluation_Runs.Run_Status = 'Published'` (wrapped with `Scope_Catch` & `Scope_Finally`).

---

## Flow 6: `FM-06-Rerun-Triggers-and-SLA-Monitor`

**Covers Tasks:** `T02`, `T43`, `T44` (Re-run Triggers, Overdue Decisions `R01`, Spend Alerts `D11`).

1. **Trigger:** `Schedule - Recurrence` -> Interval: `1`, Frequency: `Day` (run at `08:00` local time; weekly summary branch runs on Mondays using `equals(dayOfWeek(utcNow()), 1)`).
2. **Branch 1 (Re-run Trigger Detection — `T43`):**
   - `SharePoint - Get items` on `FM_Model_Backlog` (`Wave ne 'Watch'`) and `FM_Evidence_Register`.
   - Check for: (a) `Model_Version_Pinned` changed vs last Evidence Register entry, (b) `Judge_Version` changed (flags **ALL** historical models for re-scoring!), (c) `KB_Version` or `Prompts_Version` incremented, (d) `Deprecation_Date` within 30 days, or (e) `Last_Eval_Date` > 180 days ago.
   - If triggered: Post Re-Run Alert to Teams with estimated token cost from `FM_Model_Backlog`.
3. **Branch 2 (Open Decision & Overdue Task Escalation — `R01` / `R02`):**
   - `SharePoint - Get items` on `FM_Decision_Log` where `Decision_Status eq 'Open'` and `Required_By_Date le addDays(utcNow(), 7)`.
   - Post digest Adaptive Card to `SG-FM-Governance` and `SG-FM-CloudCoE` channels (prompting `BULK-METHODOLOGY` triage for `D05`–`D09` if still Open).
4. **Branch 3 (Budget Ceiling Monitor — `T44` / `D11`):**
   - `SharePoint - Get items` on `FM_Evaluation_Runs` where `Run_Status eq 'Running' or Run_Status eq 'Ingested_Pending_Review'`.
   - Sum `Actual_Cost_USD` against `Approved_Budget_Ceiling_USD`; if >= 80%, email Finance + `Zoltan Cseh` immediately via `Office 365 Outlook - Send an email (V2)`.
