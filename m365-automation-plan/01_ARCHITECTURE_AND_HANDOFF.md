# Architecture & Dual-Identity Bridge: M365 Phase 1 to Azure Foundry Phase 2

**Purpose:** Define how Microsoft 365 mirrors Stores A, B, and C in Phase 1 under strict banking DLP controls, and establish the decoupled data contract and security boundary for plugging in Cloud CoE's separate-identity Azure AI Foundry environment in Phase 2 without re-architecting.

---

## 1. Phase 1 M365 Architecture (Mirroring `CQMA_-_flows.pptx` Slide 3)

In Phase 1, every governance, intake, asset-authoring, manual review, evidence-archival, and Catalogue publishing function runs inside the corporate M365 tenant (`FM-CQMA-Hub` SharePoint site + Teams + Copilot Studio + Power BI). Heavy model execution and Foundry evaluators plug cleanly into the center zone via `Handoff_Staging`.

```mermaid
flowchart LR
    subgraph Z1["Zone 1: M365 Inputs & Governance (Phase 1 Active)"]
        ML["FM_Metric_Library & Protocol_and_Rubrics"]
        SA["StoreA_Inputs (KB v1.0, Tabular, Fact Register, Prompts v1.0)"]
        PD["FM_Prompt_Drafts (Multi-SME Copilot Staging List)"]
        ISO["Isolated Subfolders: Artefact_Log_Restricted & Held_Out_10pct"]
        CS["Copilot Studio Agent (Drafting, Guidance, Findings)"]
        F12["Power Automate FM-01 & FM-02 (Bulk Triage & Freeze Lock)"]
    end

    subgraph Z2["Zone 2: Dual-Identity Bridge & Phase 2 Foundry Run"]
        OUT["Handoff_Staging / Outbound_To_Foundry (Bundle + Manifest JSON)"]
        FND["Phase 2: Cloud CoE Foundry + package_inbound_bundle.py"]
        INB["Handoff_Staging / Inbound_From_Foundry (Upload-Last Manifest)"]
        QRN["Quarantine_Invalid (Failed Schema / Size / Version / Filter Check)"]
    end

    subgraph Z3["Zone 3: Evaluation, Evidence & Publishing (Phase 1 Active)"]
        SB["StoreB_RawOutputs (Immutable Archival + Truncation/Filter Flags)"]
        F34["Power Automate FM-03 & FM-04 (SP-Only Ingest, Dedupe Dispatch)"]
        HITL["Blind Power Apps Reviewer + Forms Fallback -> FM_Manual_Reviews"]
        SC["FM_Scoring_Results -> Power Query Consolidated_Scorecard.xlsx"]
        EV["FM_Evidence_Register (Optimistic Lock + Purview Retention)"]
        PUB["FM_Catalogue_Findings & Power BI FM_Model_Catalogue (Advisory Only)"]
    end

    ML --> CS
    CS --> PD
    PD --> F12
    SA --> F12
    F12 -->|Approved Freeze + SHA-256| OUT
    OUT -.->|"Manual/CoE Transfer Across Entra ID Boundary"| FND
    FND -.->|"Payloads First, manifest.json Last"| INB
    INB --> F34
    F34 -->|Validation Fail| QRN
    F34 -->|Valid| SB
    F34 --> HITL
    HITL --> SC
    SB --> EV
    SC --> EV
    EV -->|FM-05 Optimistic Gate| PUB
```

---

## 2. Store A, Store B, Store C & Metric Library Mapping

| Architecture Store / Repo (`CQMA_-_flows.pptx`) | Phase 2 Target State (Cloud CoE Azure) | Phase 1 M365 Mirror (Immediate Build) | Phase 2 Integration / Cutover Path |
|---|---|---|---|
| **Metric Library Repo** (`Zone 1`) | Git repository holding metric definitions, methodology, scoring logic | SharePoint List `FM_Metric_Library` + Library `StoreA_Inputs/Protocol_and_Rubrics/` | Exported as `metric_definitions.json` inside Outbound Manifest; SharePoint remains governance source of truth. |
| **Store A · Inputs** (`Zone 1`) | Azure Blob / ADLS Gen2 + Git/versioned prompt repo + optional Azure AI Search (Private Endpoint, RBAC, versioning) | SharePoint Library `StoreA_Inputs` with Major Versioning (500), Content Approval, Purview `Restricted - Synthetic` label, and broken-inheritance isolation for `Artefact_Log_Restricted/` & `Held_Out_10pct/` | `FM-02` packages frozen `KB v1.0` + `prompts v1.0` (excluding isolated folders) into `Handoff_Staging/Outbound_To_Foundry/` for Cloud CoE upload to ADLS Gen2. |
| **Store B · Raw Outputs** (`Zone 2`) | Immutable Blob / ADLS Gen2 container partitioned by `model / metric / run` | SharePoint Library `StoreB_RawOutputs` partitioned by `RunID / ModelID / MetricID/` with `Contribute without Delete` + `FM-03` Read-Only item permission lock + Purview Record Retention | Phase 2 keeps full JSONL blobs in Azure ADLS Gen2; Cloud CoE drops JSON summary + output bundles into `Inbound_From_Foundry/` so M365 mirrors Store B for `T18`/`T40`/`T41` audit traceability. |
| **Store C · Results** (`Zone 3`) | Blob / ADLS or SQL / Microsoft Fabric table + CSV/Excel export | SharePoint Lists `FM_Scoring_Results`, `FM_Evaluation_Runs`, `FM_Manual_Reviews`, `FM_Evidence_Register`, `FM_Catalogue_Findings`, `FM_Prompt_Drafts` + Power Query `Consolidated_Scorecard.xlsx` + Power BI | Power BI refreshes directly from SharePoint Lists; Excel Desktop refreshes via Power Query (Entra ID OAuth) from `FM_Scoring_Results` with zero Flow file-locking. |

---

## 3. Dual-Identity Bridge & Security Boundary

Azure AI Foundry will be provisioned by Cloud CoE under a **separate Entra ID identity / privileged admin boundary** (`T04`, `T05`, `T08`). Phase 1 guarantees zero live API calls, zero shared secrets, and zero cross-tenant webhooks.

```mermaid
sequenceDiagram
    autonumber
    participant Bank as Bank Eval Team (Corp M365 Entra ID)
    participant SP as SharePoint Handoff_Staging (FM-CQMA-Hub)
    participant PA as Power Automate (FM-02 / FM-03)
    participant CoE as Cloud CoE Operator (Separate Foundry Entra ID)
    participant FND as Azure AI Foundry (Phase 2)

    Bank->>SP: Freeze KB v1.0 & Prompts v1.0 (T25, T31)
    PA->>PA: FM-02 validates Synthetic label & excludes Held_Out_10pct / Artefact_Log
    PA->>SP: Write Outbound Bundle + manifest.json (SHA-256, Run Config)
    PA->>Bank: Teams Dual-Control Approval to release Outbound Bundle
    Bank-->>CoE: Notify Release Ready (Teams / SharePoint link)
    CoE->>SP: Download signed Outbound Bundle (Read-Only SG-FM-CloudCoE)
    CoE->>FND: Upload Store A inputs, run T26/T34/T36/T37/T38 under Foundry Managed Identity
    FND-->>CoE: Export raw_outputs.json & eval_scores.json; run package_inbound_bundle.py
    CoE->>SP: Upload raw_outputs.json & eval_scores.json FIRST, then manifest.json LAST
    PA->>SP: FM-03 triggers on manifest.json -> waits 30s -> verifies payload byte_size
    PA->>PA: Validate schema, nested protocol_versions, D10 filter, judge != candidate
    alt Validation Fails
        PA->>SP: Move files to Quarantine_Invalid/ & alert Eval Team + CoE
    else Validation Passes
        PA->>SP: Archive to StoreB_RawOutputs (ensureUser Read-Only) + Write FM_Scoring_Results only
        PA->>Bank: Trigger FM-04 (Deduplicated T18/T40/M07 -> Blind Power Apps Reviewer)
    end
```

### 3.1 Outbound Data Contract (`StoreA_Export_Bundle` -> Foundry)

Folder path in `Handoff_Staging/Outbound_To_Foundry/<RunID>/`:
- `manifest.json` (conforms to `06_Foundry_Handoff_Manifest_Template.json`, `direction: "OUTBOUND_TO_FOUNDRY"`)
- `run_config.json` (frozen `D05` temperature/reasoning settings, `D06` 3x/5x repeat policy, `D10` required content-filter ID, `D03` designated judge ID)
- `prompts_v1_0.json` & `prompts_v1_0.csv` (from `01_Prompt_Set_Template.csv`, **excluding** `Held_Out_10pct/`)
- `system_prompts_v1_0.json` (standard Bank system prompt + `M02` instruction variants)
- `mock_tools_v1_0.json` (`M04` deterministic tool schemas & static responses)
- `kb_documents/` (frozen `KB v1.0` files & tabular CSV/XLSX datasets, **excluding** `Artefact_Log_Restricted/`)

**Mandatory Outbound Security Checks (`FM-02`):**
1. Purview sensitivity label on all files equals `Restricted - Synthetic`.
2. `excluded_paths_verified` equals `true` (`Artefact_Log_Restricted/` and `Held_Out_10pct/` are never copied).
3. Dual-control Teams approval recorded before `SG-FM-CloudCoE` receives read notification.

### 3.2 Inbound Data Contract (Foundry -> `StoreB_Import_Bundle`)

Folder path in `Handoff_Staging/Inbound_From_Foundry/<RunID>/`:
- `raw_outputs.json` (uploaded **first**; array matching `parse_json_raw_output_record.schema.json`; companion `raw_outputs.csv`)
- `eval_scores.json` (uploaded **second**; array matching `parse_json_eval_score_record.schema.json`, optionally carrying 1,000-resample bootstrap CIs & `second_judge_agreement_pct`)
- `manifest.json` (uploaded **LAST** — **Upload-Last Convention**; generated by `03_STARTER_ASSETS/foundry-handoff-tools/package_inbound_bundle.py` inside Cloud CoE's Phase 2 compute so SHA-256 digests, `byte_size`, and governance checks are pre-validated before upload)

**Mandatory Inbound Validation Rules (`FM-03`):**
If **any** check below fails, `FM-03` aborts ingestion, moves the folder to `Handoff_Staging/Quarantine_Invalid/<RunID>/`, logs a `Quarantined` status in `FM_Evaluation_Runs`, and sends a Teams alert:
1. **Upload Completeness & Size Guard:** After triggering on `manifest.json`, `FM-03` pauses 30 seconds and confirms every file in `payload_files` exists with matching SharePoint `byte_size`.
2. **Manifest Schema & Checksum Presence:** `manifest.json` passes `parse_json_handoff_manifest.schema.json` with non-empty SHA-256 strings and `byte_size` integers.
3. **Pinned Model Version Check (`T11` / `T32`):** Every output record includes non-empty `model_version_pinned`, `deployment_type`, and `region`.
4. **Common Content Filter Check (`D10`):** `protocol_versions.content_filter_id` and every candidate record match `FM_Evaluation_Runs.Content_Filter_ID`.
5. **Judge Integrity Check (`D03` / `T10`):** `protocol_versions.judge_model_id` is non-empty, matches the run's locked judge version, and is **not** in `execution_window.candidate_models`. Automated 20% 2nd-judge agreement (`second_judge_agreement_pct`) is validated directly in `FM-03`.
6. **Wave 2 Eligibility Gate (`D13` / `T38`):** If `wave == 2`, `FM_Decision_Log` item `D13` must have `Decision_Status == "Decided"` and an approved `Hosting_Route` matching the manifest.
7. **Completeness & Logging Integrity (`T36` / `T19`):** Records `input_tokens`, `output_tokens`, `latency_ms`, `finish_reason`, and `content_filter_triggered`. Silent truncations (`finish_reason == "length"`) and blocks (`content_filter_triggered == true`) are **ingested and flagged**, never dropped.

---

## 4. Banking Security, RBAC & Compliance Controls

| Control Domain | Phase 1 M365 Implementation | Risk Mitigated |
|---|---|---|
| **Entra ID RBAC (5 Security Groups)** | 1. `SG-FM-Governance` (Model Governance, InfoSec, Procurement)<br>2. `SG-FM-EvalTeam` (Zoltan Cseh, Data Science)<br>3. `SG-FM-Reviewers` (Business SMEs, Human Calibration Reviewers)<br>4. `SG-FM-CloudCoE` (Cloud CoE Foundry Operators — write to `Inbound_From_Foundry/` & read `Outbound_To_Foundry/` only)<br>5. `SG-FM-CatalogueReaders` (All Bank AI builders — read-only on `FM_Catalogue_Findings` & Power BI App) | Prevents privilege creep (`T05`), protects `Held_Out_10pct` & `Artefact_Log_Restricted`, isolates Cloud CoE staging surface. |
| **Connector DLP Allowlist** | Only M365 **Business** connectors: `SharePoint`, `Office 365 Outlook`, `Microsoft Teams`, `Approvals`, `Excel Online (Business)`, `Microsoft Forms`, `Office 365 Users`, `Data Operations`, `Control`. Zero HTTP/Custom/3rd-party connectors. | Guarantees flows run on restricted bank laptops without DLP policy blocks or data exfiltration paths. |
| **Immutability & Audit Trail** | Custom SharePoint permission level `Contribute without Delete`; Major Versioning (500 versions); Purview Record Retention Label (`D12`); Power Automate `Send an HTTP request to SharePoint` checking `HasUniqueRoleAssignments` and resolving Entra groups via `POST _api/web/ensureuser` to lock `StoreB_RawOutputs` & `FM_Evidence_Register` items Read-Only. | Mirrors ADLS Gen2 immutable blob storage; avoids HTTP 404 on Entra groups and prevents post-hoc tampering. |
| **Synthetic Data Isolation** | Mandatory `SYNTHETIC` header tag on KB/prompts, Purview `Restricted - Synthetic` sensitivity label, Copilot Studio public web search = OFF, and strict exclusion of `Artefact_Log_Restricted/` and `Held_Out_10pct/` from Copilot Studio knowledge sources. | Prevents real customer data leakage (`T03`) and prevents test answer keys from leaking into Copilot responses (`T24`). |

---

## 5. Phase 2 Plug-In Upgrade Path (Zero Re-Architecture)

When Cloud CoE provisions Azure AI Foundry (`T08`) and grants service-principal or approved Azure Logic Apps / Fabric access:
1. **Replace only the manual file-drop step between `Outbound_To_Foundry` and `Inbound_From_Foundry`** with a Cloud CoE Azure Data Factory / Logic Apps / Foundry pipeline that reads `Outbound_To_Foundry/manifest.json` from SharePoint (via Graph/SharePoint connector) and writes `Inbound_From_Foundry/` back upon completion.
2. **Keep 100% of Phase 1 assets intact:** All 9 SharePoint Lists, `FM-01` through `FM-06` Power Automate flows, Blind Power Apps Reviewer, Copilot Studio agent topics, Power Query `Consolidated_Scorecard.xlsx`, and Power BI `FM_Model_Catalogue` require **zero structural changes**.
3. **Optional Store B/C Offload:** Once Azure ADLS Gen2 / Fabric is live, `StoreB_RawOutputs` stores pointer URIs (`adls_blob_uri`) alongside summary JSONs, and Power BI can union DirectQuery Fabric tables with `FM_Catalogue_Findings`.
