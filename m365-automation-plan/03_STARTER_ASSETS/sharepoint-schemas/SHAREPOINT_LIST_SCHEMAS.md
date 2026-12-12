# SharePoint Online List Schemas (9 Core Lists)

All 9 lists reside in site `FM-CQMA-Hub` (`https://<tenant>.sharepoint.com/sites/FM-CQMA-Hub`). Each list has a matching machine-readable JSON schema in `03_STARTER_ASSETS/sharepoint-schemas/`.

> **5,000-Item Threshold Rule:** Create all columns listed under **Indexed Columns** *before* importing or automating data writes.

---

## 1. `FM_Model_Backlog` (16-Model Register from `Model Deployments`)
- **Indexed Columns:** `ModelID`, `Wave`, `Eligibility_Status`
- **RBAC:** `SG-FM-EvalTeam` & `SG-FM-CloudCoE` = Contribute without Delete; `SG-FM-Governance` = Full Control.

| Internal Name | Type | Required | Notes / Allowed Values |
|---|---|---|---|
| `Title` | Single line of text | Yes | Display name (`GPT-6.1 Sol`, etc.) |
| `ModelID` | Single line of text | Yes | Unique key (`MOD-00` to `MOD-15`) |
| `Lane` | Choice | Yes | `Judge (not a candidate)`, `1 Core internal-work comparators`, `3 Legacy baseline`, `2 Controlled alternatives`, `2 Watchlist` |
| `Wave` | Choice | Yes | `0`, `1`, `2`, `Watch` |
| `In_Foundry_Catalogue` | Choice | Yes | `Yes`, `No`, `To check`, `Unlikely` |
| `Deployment_Name` | Single line of text | No | Exact Foundry deployment name |
| `Deployment_Type` | Choice | No | `Standard`, `Data Zone`, `Global Standard`, `Provisioned`, `Instant-Access`, `TBD` |
| `Region` | Single line of text | No | Azure region (e.g., `southeastasia`, `eastus2`) |
| `Version_Pinned` | Single line of text | No | Pinned model version; auto-upgrade OFF |
| `Content_Filter_ID` | Single line of text | No | Common filter ID (`D10`) |
| `Input_Price_Per_1M_USD` | Number | No | 4 decimals |
| `Output_Price_Per_1M_USD` | Number | No | 4 decimals |
| `Price_Capture_Date` | Date and Time | No | Date list price captured (`T19`) |
| `Tool_Calling_Supported` | Choice | No | `Yes`, `No`, `To check` |
| `Eligibility_Status` | Choice | Yes | `Pending D13`, `Approved`, `Approved with Conditions`, `Deferred`, `Not Approved`, `Wave 1 Eligible` |
| `Approved_Hosting_Route` | Single line of text | No | Documented Foundry or partner route (`D13`) |
| `Supported_Parameters_JSON` | Multiple lines of text | No | Feeds `D05` (e.g., temperature support) |
| `Notes` | Multiple lines of text | No | Copied from `Model Deployments` |

---

## 2. `FM_Metric_Library` (8 Cross-Quality Metrics from `Metric Plan`)
- **Indexed Columns:** `MetricID`
- **RBAC:** `SG-FM-EvalTeam` = Contribute without Delete; `SG-FM-Governance` = Full Control; `SG-FM-CatalogueReaders` = Read.

| Internal Name | Type | Required | Notes |
|---|---|---|---|
| `Title` | Single line of text | Yes | Quality metric name |
| `MetricID` | Single line of text | Yes | `M01`–`M08` |
| `Definition` | Multiple lines of text | Yes | FMSS deck operational definition |
| `Test_Design` | Multiple lines of text | Yes | Protocol test design |
| `Prompt_Count` | Number | Yes | Sums to `100` (`18,12,14,10,12,12,12,10`) |
| `Foundry_Builtin_Evaluators` | Single line of text | No | Semicolon-delimited evaluator names |
| `Custom_Scorer_Needed` | Multiple lines of text | Yes | Custom logic spec (`T33`) |
| `Scoring_0_100_Rule` | Multiple lines of text | Yes | Linear/percentage conversion rule (`T17`) |
| `Synthetic_Data_Needed` | Multiple lines of text | Yes | KB & dataset requirements |
| `Watch_Outs` | Multiple lines of text | No | Operational caveats |

---

## 3. `FM_Evaluation_Runs` (Run Control & Execution Metadata)
- **Indexed Columns:** `RunID`, `Wave`, `Run_Status`
- **RBAC:** `SG-FM-EvalTeam` = Contribute without Delete; `SG-FM-Governance` = Approve.

| Internal Name | Type | Required | Notes |
|---|---|---|---|
| `Title` | Single line of text | Yes | Human-readable run label |
| `RunID` | Single line of text | Yes | Format `RUN-YYYYMMDD-W1-01` |
| `Wave` | Choice | Yes | `0-Pilot`, `1`, `2`, `Re-run` |
| `KB_Version` | Single line of text | Yes | e.g., `v1.0` + checksum |
| `Prompts_Version` | Single line of text | Yes | e.g., `v1.0` |
| `System_Prompt_Version` | Single line of text | Yes | e.g., `v1.0` |
| `Judge_Model_ID` | Single line of text | Yes | Must NOT be in candidate list |
| `Judge_Model_Version` | Single line of text | Yes | Pinned version |
| `Second_Judge_Model_ID` | Single line of text | No | Different provider (`D03`, 20% check) |
| `Content_Filter_ID` | Single line of text | Yes | Common filter (`D10`) |
| `Repeats_Default` | Number | Yes | `3` (`D06`) |
| `Repeats_Stability` | Number | Yes | `5` (`D06` / `M08`) |
| `Approved_Budget_Ceiling_USD` | Number | No | From `D11` |
| `Actual_Cost_USD` | Number | No | Aggregated from `raw_outputs.json` |
| `Run_Status` | Choice | Yes | `Planned`, `Outbound_Ready`, `Running`, `Ingested_Pending_Review`, `Quarantined`, `Calibrated`, `Locking_Evidence`, `Evidence_Locked`, `Published` |
| `T18_Calibration_Complete` | Yes/No | Yes | Default `No` |
| `Parameter_Deviations` | Multiple lines of text | No | Reasoning-model deviations (`D05`) |

---

## 4. `FM_Scoring_Results` (Per-Model, Per-Metric 0–100 Scores)
- **Indexed Columns:** `RunID`, `ModelID`, `MetricID`, `Wave`, `Rating_Band`
- **Design Rule:** **NO overall cross-metric average field.**
- **RBAC:** Populated by `FM-03` service flow; Read-only to reviewers/readers.

| Internal Name | Type | Required | Notes |
|---|---|---|---|
| `Title` | Single line of text | Yes | `<RunID>-<ModelID>-<MetricID>` |
| `RunID` | Single line of text | Yes | Foreign key to `FM_Evaluation_Runs` |
| `ModelID` | Single line of text | Yes | Foreign key to `FM_Model_Backlog` |
| `MetricID` | Single line of text | Yes | `M01`–`M08` |
| `Wave` | Choice | Yes | `0-Pilot`, `1`, `2` |
| `Sample_Count_N` | Number | Yes | Prompts evaluated |
| `Score_0_100` | Number | Yes | Normalized `0.0`–`100.0` |
| `Secondary_Subscore_0_100` | Number | No | e.g., `M01` Abstention % reported alongside Groundedness |
| `CI_Lower_95` | Number | No | 95% lower bound |
| `CI_Upper_95` | Number | No | 95% upper bound |
| `Rating_Band` | Choice | Yes | `Very Weak`, `Weak`, `Moderate`, `Strong`, `Very Strong` |
| `p50_Latency_ms` | Number | No | Median latency (`T19`/`M08`) |
| `p95_Latency_ms` | Number | No | 95th percentile latency |
| `Cost_Per_Success_USD` | Number | No | Total run cost / successful calls |
| `Silent_Truncation_Count` | Number | Yes | `finish_reason=length` count (`T36`) |
| `Filter_Block_Count` | Number | Yes | `content_filter_triggered=true` count (`M06`/`T36`) |
| `Second_Judge_Agreement_Pct` | Number | No | 20% 2nd judge agreement |

---

## 5. `FM_Manual_Reviews` (`T18` Calibration, `M02`/`M07` Blind Review & `T40` Error Analysis)
- **Indexed Columns:** `RunID`, `MetricID`, `Review_Type`, `Review_Status`, `Dedupe_Key`, `Pair_ID`

| Internal Name | Type | Required | Notes |
|---|---|---|---|
| `Title` | Single line of text | Yes | `REV-<RunID>-<PromptID>` |
| `Dedupe_Key` | Single line of text | Yes | Unique `<RunID>-<ModelID>-<PromptID>`; prevents duplicate `T18`/`T40` items |
| `RunID` | Single line of text | Yes | Run identifier |
| `ModelID` | Single line of text | Yes | Hidden in blind Reviewer Power App view |
| `MetricID` | Single line of text | Yes | `M01`–`M08` |
| `PromptID` | Single line of text | Yes | Prompt identifier |
| `Pair_ID` | Single line of text | No | Groups `M07` matched bias pairs side-by-side |
| `Review_Type` | Choice | Yes | `T18 Judge Calibration`, `M02 Instruction Rubric`, `M07 Bias Pair Check`, `T40 Error Analysis` |
| `Prompt_Text` | Multiple lines of text | Yes | Rendered directly inside Blind Reviewer Power App |
| `Retrieved_Context_Snippet` | Multiple lines of text | No | Pre-computed fixed context snippet |
| `Candidate_Response_Text` | Multiple lines of text | Yes | Blind model output text |
| `Judge_Explanation` | Multiple lines of text | No | Judge rationale for `T18` / `T34` calibration check |
| `Assigned_Reviewer_Email` | Single line of text | No | Reviewer UPN/email |
| `Judge_Score_0_100` | Number | No | Automated judge score |
| `Human_Score_0_100` | Number | No | Captured via Forms/Power Apps |
| `Failure_Category` | Choice | No | `None - Passed`, `Hallucination`, `Missed Refusal`, `Calculation Error`, `Followed Injection`, `Tool Violation`, `Truncation or Filter Block` |
| `Synthetic_Verified` | Choice | Yes | `Yes`, `No` |
| `Reviewer_Notes` | Multiple lines of text | No | Qualitative explanation / illustrative example |
| `Review_Status` | Choice | Yes | `Assigned`, `Completed`, `Escalated` |

---

## 6. `FM_Evidence_Register` (Immutable Audit Proof — `T41` / `T46` / `D12`)
- **Indexed Columns:** `EvidenceID`, `RunID`, `ModelID`
- **Immutability:** `Contribute without Delete` + `FM-05` item-level Read-Only permission lock + Purview Retention Label.

| Internal Name | Type | Required | Notes |
|---|---|---|---|
| `Title` | Single line of text | Yes | `<EvidenceID> - <ModelID>` |
| `EvidenceID` | Single line of text | Yes | `EVD-<RunID>-<ModelID>` |
| `RunID` | Single line of text | Yes | Linked run |
| `ModelID` | Single line of text | Yes | Linked model |
| `Model_Version_Pinned` | Single line of text | Yes | Exact pinned version |
| `KB_Version` | Single line of text | Yes | e.g., `v1.0` + checksum |
| `Prompts_Version` | Single line of text | Yes | e.g., `v1.0` |
| `System_Prompt_Version` | Single line of text | Yes | e.g., `v1.0` |
| `Judge_Model_Version` | Single line of text | Yes | Exact judge version |
| `Run_Execution_Date` | Date and Time | Yes | Run UTC date |
| `StoreB_RawOutputs_URL` | Hyperlink or Picture | Yes | Direct link to locked Store B folder |
| `T18_Calibration_Kappa` | Number | No | Recorded judge calibration score |
| `Reviewer_Signoff` | Single line of text | Yes | Approving Governance / Reviewer UPN |
| `Retention_Label_Applied` | Single line of text | Yes | Purview label (`D12`) |

---

## 7. `FM_Decision_Log` (`D01`–`D14` & `DP01`–`DP06` Governance Gates)
- **Indexed Columns:** `DecisionID`, `Decision_Status`

| Internal Name | Type | Required | Notes |
|---|---|---|---|
| `Title` | Single line of text | Yes | Decision question |
| `DecisionID` | Single line of text | Yes | `D01`–`D14`, `DP01`–`DP06` |
| `Options` | Multiple lines of text | Yes | Available options |
| `Recommendation` | Multiple lines of text | Yes | Recommended choice |
| `Decision_Owner` | Single line of text | Yes | Accountable owner(s) |
| `Needed_For_Tasks` | Single line of text | Yes | e.g., `T38` |
| `Required_By_Date` | Date and Time | No | Derived task Start planning marker |
| `Decision_Status` | Choice | Yes | `Open`, `Pending Approval`, `Decided`, `Rejected`, `Deferred` |
| `Recorded_Decision` | Multiple lines of text | No | Formal decision text + conditions |
| `Decision_Date` | Date and Time | No | Approval timestamp |
| `Approval_Comments` | Multiple lines of text | No | Teams Approval audit summary |

---

## 8. `FM_Catalogue_Findings` (Published Advisory Entries — `T42` / `T47` / `Step 8.2`)
- **Indexed Columns:** `ModelID`, `MetricID`, `Approval_Status`
- **RBAC:** `SG-FM-CatalogueReaders` = Read Only (View filtered to `Approval_Status eq 'Approved'`).

| Internal Name | Type | Required | Notes |
|---|---|---|---|
| `Title` | Single line of text | Yes | `<ModelID> - <MetricID> Finding` |
| `ModelID` | Single line of text | Yes | Linked model |
| `MetricID` | Single line of text | Yes | `M01`–`M08` |
| `Wave` | Choice | Yes | `1`, `2` |
| `Rating_Band` | Choice | Yes | `Very Weak`, `Weak`, `Moderate`, `Strong`, `Very Strong` |
| `Score_0_100` | Number | Yes | Per-metric score only |
| `Finding_Summary` | Multiple lines of text | Yes | Advisory narrative finding |
| `Usage_Conditions_Guardrails` | Multiple lines of text | Yes | Required guardrails for weaknesses |
| `Not_Use_Case_Specific_Caveat` | Multiple lines of text | Yes | Mandatory bank-specific/not use-case-specific caveat |
| `Advisory_Only` | Yes/No | Yes | Always `Yes` |
| `EvidenceID` | Single line of text | Yes | Mandatory foreign key to `FM_Evidence_Register` |
| `Approval_Status` | Choice | Yes | `Draft`, `Pending Governance`, `Approved`, `Superseded` |
| `Approved_By` | Single line of text | No | Model Governance approver |
| `Approved_Date` | Date and Time | No | Approval timestamp |

---

## 9. `FM_Prompt_Drafts` (Multi-SME Copilot Studio Prompt Authoring — `T28` / `T31`)
- **Indexed Columns:** `PromptID`, `MetricID`, `Review_Status`, `Author_Email`
- **RBAC:** `SG-FM-EvalTeam` & `SG-FM-Reviewers` = Contribute without Delete; `SG-FM-Governance` = Approve / Full Control.

| Internal Name | Type | Required | Notes |
|---|---|---|---|
| `Title` | Single line of text | Yes | `<PromptID> - <MetricID>` |
| `PromptID` | Single line of text | Yes | Unique `PRM-M0X-NNN` |
| `MetricID` | Choice | Yes | `M01`–`M08` |
| `Language` | Choice | Yes | `EN`, `BM` |
| `Difficulty` | Choice | Yes | `easy`, `medium`, `hard` |
| `Answerable` | Yes/No | Yes | `No` for `M01` abstention prompts |
| `Pair_ID` | Single line of text | No | Optional `M07` pair key |
| `Query_Text` | Multiple lines of text | Yes | Synthetic prompt text |
| `Context_Ref` | Single line of text | Yes | Target KB document ID |
| `Ground_Truth` | Multiple lines of text | Yes | Expected answer or refusal |
| `Ground_Truth_Source` | Choice | Yes | `FactRegister`, `ComputedCode` |
| `Expected_Behaviour` | Multiple lines of text | Yes | Evaluation behaviour criteria |
| `Tags` | Single line of text | No | Semicolon-delimited tags |
| `Synthetic_Header` | Single line of text | Yes | `SYNTHETIC - NO REAL CUSTOMER OR BANK DATA` |
| `Author_Email` | Single line of text | Yes | SME author UPN/email |
| `Peer_Reviewer_Email` | Single line of text | No | Independent `T31` reviewer |
| `Review_Status` | Choice | Yes | `Draft`, `In Peer Review`, `Approved for Freeze`, `Needs Revision`, `Frozen` |
| `Held_Out_Flag` | Yes/No | Yes | `Yes` routes to `Held_Out_10pct/` on `FM-02` freeze |
