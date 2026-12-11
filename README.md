# FM Cross-Quality Model Assessment (FM-CQMA) — M365 Automation & Foundry Handoff

Enterprise Microsoft 365 Phase 1 automation blueprint, implementation guides, and starter schemas for the Foundation Model (FM) Cross-Quality Evaluation protocol, designed inside strict banking DLP/network policies with a zero-rework Phase 2 bridge to Azure AI Foundry.

> **Note on source files:** Source planning workbooks (`.xlsx`) and architecture decks (`.pptx`) remain local and are excluded from version control via [`.gitignore`](.gitignore).

---

## Project Overview

The FM Cross-Quality Evaluation initiative establishes a bank-specific (not use-case-specific) capability baseline for Foundation Models prior to Model Catalogue publication:

| Scope Dimension | Count / Scale | Details |
|---|---|---|
| **Project Plan Tasks** | **47 tasks** (`T01`–`T47`) | Across 8 phases (`P0 Mobilise` through `P7 Analysis & evidence`), including proposed Wave 2 follow-through (`T45`–`T47`) |
| **Cross-Quality Metrics** | **8 metrics** (`M01`–`M08`) | 100 total prompts per model (`18+12+14+10+12+12+12+10`), repeated 3x (5x for `M08` stability subset) |
| **Model Backlog** | **16 models** | 1 Judge (`Wave 0`), 8 `Wave 1` candidates (Core + Legacy baselines), 5 `Wave 2` controlled alternatives (`D13`-gated), 2 Watchlist |
| **Governance Gates** | **14 open decisions** (`D01`–`D14`) | Plus 6 proposed dependency links (`DP01`–`DP06`) tracked in SharePoint `FM_Decision_Log` |

---

## Key Highlights & Automation Breakdown

Under a Phase 1 **Microsoft 365-only** constraint (before Cloud CoE provisions Azure AI Foundry under a separate Entra ID identity):

| Classification | Tasks | Share | Scope & Delivery Mechanism |
|---|---:|---:|---|
| **Fully Automatable (M365)** | **3** | 6.4% | `T39`, `T41`, `T46` — Power Automate 0–100 aggregation, immutable Evidence Register write & item-level read-only lock, Wave 2 Evidence refresh |
| **Partially Automatable (HITL + M365)** | **23** | 48.9% | `T02`, `T15`–`T25`, `T27`–`T31`, `T35`, `T40`, `T42`, `T43`, `T45`, `T47` — Copilot Studio drafting, MS Forms HITL review, Teams Adaptive Card approvals, SharePoint versioning, Excel CIs |
| **Manual / Governance Gate** | **3** | 6.4% | `T01`, `T03`, `T06` — Scope sign-off, InfoSec synthetic data classification rule, Marketplace procurement approval |
| **Deferred to Phase 2 (Azure Foundry)** | **18** | 38.3% | `T04`, `T05`, `T07`–`T14`, `T26`, `T32`–`T34`, `T36`–`T38`, `T44` — Cloud CoE Azure landing zone, RBAC, deployments, Python harness, batch inference, Foundry evaluators |
| **Total** | **47** | **100.0%** | **26 of 47 tasks (55.3%) built/accelerated immediately in Phase 1**; mitigates Risk `R09` (40/47 tasks on a single PIC) with **100% banking DLP compliance** |

---

## Architecture Summary: M365 Store Mirroring & Dual-Identity Bridge

Phase 1 mirrors **Store A (Inputs)**, **Store B (Raw Outputs)**, and **Store C (Results)** inside SharePoint Online (`FM-CQMA-Hub`) and connects to Cloud CoE's separate-identity Azure AI Foundry via a schema-validated `Handoff_Staging` boundary.

```mermaid
flowchart LR
    subgraph Z1["Zone 1: M365 Inputs & Governance (Phase 1 Active)"]
        ML["FM_Metric_Library & Protocol_and_Rubrics"]
        SA["StoreA_Inputs (KB v1.0, Tabular, Fact Register, Prompts v1.0)"]
        ISO["Isolated Subfolders: Artefact_Log_Restricted & Held_Out_10pct"]
        CS["Copilot Studio Agent (5 Topics, Web Search OFF)"]
        F12["Power Automate FM-01 & FM-02 (Decision Gates & Freeze Lock)"]
    end

    subgraph Z2["Zone 2: Dual-Identity Bridge & Phase 2 Foundry"]
        OUT["Handoff_Staging / Outbound_To_Foundry (Bundle + SHA-256 manifest.json)"]
        FND["Phase 2: Cloud CoE Azure AI Foundry (Separate Entra ID)"]
        INB["Handoff_Staging / Inbound_From_Foundry (JSON Outputs & Eval Scores)"]
        QRN["Quarantine_Invalid (Failed Schema / Version / Filter / D13)"]
    end

    subgraph Z3["Zone 3: Evaluation, Evidence & Publishing (Phase 1 Active)"]
        SB["StoreB_RawOutputs (Immutable Archival + Truncation/Filter Flags)"]
        F34["Power Automate FM-03 & FM-04 (Validate, Ingest, HITL Dispatch)"]
        HITL["MS Forms & Teams Cards -> FM_Manual_Reviews"]
        SC["StoreC_Published_Reports (Consolidated_Scorecard.xlsx, FM_Scoring_Results)"]
        EV["FM_Evidence_Register (Read-Only Lock + Purview Retention)"]
        PUB["FM_Catalogue_Findings & Power BI FM_Model_Catalogue (Advisory Only)"]
    end

    ML --> CS
    SA --> F12
    F12 -->|Approved Freeze| OUT
    OUT -.->|"Cross-Identity Bundle Handoff"| FND
    FND -.->|"Exported JSON + Manifest"| INB
    INB --> F34
    F34 -->|Validation Fail| QRN
    F34 -->|Valid| SB
    F34 --> HITL
    HITL --> SC
    SB --> EV
    SC --> EV
    EV -->|FM-05 Gate| PUB
```

| Protocol Store | Phase 2 Azure Target | Phase 1 M365 Mirror (`FM-CQMA-Hub`) | Handoff / Bridge Mechanism |
|---|---|---|---|
| **Metric Library Repo** | Git metric definitions & scoring logic | SharePoint List `FM_Metric_Library` + `StoreA_Inputs/Protocol_and_Rubrics/` | Exported inside Outbound `manifest.json` |
| **Store A · Inputs** | Azure Blob / ADLS Gen2 + AI Search | `StoreA_Inputs` (Major Versioning 500, Content Approval, Purview label, isolated `Artefact_Log_Restricted/` & `Held_Out_10pct/`) | `FM-02` exports frozen bundle (excluding isolated folders) to `Handoff_Staging/Outbound_To_Foundry/` |
| **Store B · Raw Outputs** | Immutable Blob / ADLS Gen2 (`model/metric/run`) | `StoreB_RawOutputs` (`Contribute without Delete` + `FM-03` Read-Only REST item lock + Purview Record label) | Cloud CoE drops JSON outputs + SHA-256 `manifest.json` into `Handoff_Staging/Inbound_From_Foundry/` |
| **Store C · Results** | ADLS / SQL / Fabric + CSV/Excel | Lists `FM_Scoring_Results`, `FM_Evaluation_Runs`, `FM_Manual_Reviews`, `FM_Evidence_Register`, `FM_Catalogue_Findings` + Excel & Power BI | Power BI reads SharePoint Lists & `Consolidated_Scorecard.xlsx` cleanly; Fabric union optional in Phase 2 |

---

## Repository Directory Tree

```text
FM-CQMA/
├── .gitignore                                                  # Excludes source .xlsx, .pptx, and Office lock files
├── README.md                                                   # Repository overview and quick-start guide
└── m365-automation-plan/
    ├── 00_AUTOMATION_ASSESSMENT.md                             # 47-task matrix, 8-step & M01-M08 mapping, D01-D14 & risks
    ├── 01_ARCHITECTURE_AND_HANDOFF.md                          # Store A/B/C mirroring, dual-identity contract & Phase 2 cutover
    ├── 02_IMPLEMENTATION_GUIDES/
    │   ├── 01_SharePoint_Setup_Guide.md                        # Site FM-CQMA-Hub, 5 Entra groups, 4 libraries, 8 indexed lists
    │   ├── 02_Power_Automate_Flows_Guide.md                    # Solution FM-CQMA-Automation & 6 Cloud Flows (FM-01 to FM-06)
    │   ├── 03_Copilot_Studio_Workflow_Guide.md                 # Copilot Studio agent hardening, 5 topics & Agent Flow tools
    │   └── 04_Manual_Review_and_Publishing_Guide.md            # MS Forms, Excel 0-100/CI/Kappa formulas & Power BI Catalogue
    └── 03_STARTER_ASSETS/
        ├── sharepoint-schemas/                                 # SHAREPOINT_LIST_SCHEMAS.md + 8 JSON list schemas
        ├── excel-csv-templates/                                # Prompt set, raw output, scorecard, 16-model & 8-metric seeds, manifest JSON
        ├── power-automate-snippets/                            # 3 Parse JSON schemas, 3 Adaptive Cards v1.4, WDL expressions guide
        └── copilot-studio-specs/                               # System instructions, 5-topic I/O JSON & 2 structured output schemas
```

---

## Quick-Start Implementation Order

1. **Request 5 Entra ID Security Groups (`SG-FM-*`):** Raise an IT access ticket for `SG-FM-Governance`, `SG-FM-EvalTeam`, `SG-FM-Reviewers`, `SG-FM-CloudCoE`, and `SG-FM-CatalogueReaders` (never assign individual users directly).
2. **Provision SharePoint Site `FM-CQMA-Hub`:** Follow [`01_SharePoint_Setup_Guide.md`](m365-automation-plan/02_IMPLEMENTATION_GUIDES/01_SharePoint_Setup_Guide.md) to create the custom `Contribute without Delete` permission level, 4 Document Libraries with broken-inheritance isolation on `Artefact_Log_Restricted/` and `Held_Out_10pct/`, 8 Lists with **Indexed Columns created before data load** (5,000-item threshold safety), and seed `FM_Model_Backlog`, `FM_Metric_Library`, and `FM_Decision_Log`.
3. **Build Power Automate Flows `FM-01` to `FM-06`:** Follow [`02_Power_Automate_Flows_Guide.md`](m365-automation-plan/02_IMPLEMENTATION_GUIDES/02_Power_Automate_Flows_Guide.md) inside Solution `FM-CQMA-Automation` using only Standard M365 Business connectors, Scope Try/Catch/Finally error handling, Excel `Concurrency = 1`, and Exponential Retry policies.
4. **Deploy `FM-CQMA Governance & Evaluation Copilot`:** Follow [`03_Copilot_Studio_Workflow_Guide.md`](m365-automation-plan/02_IMPLEMENTATION_GUIDES/03_Copilot_Studio_Workflow_Guide.md) to enable Entra ID authentication, turn Web Search **OFF**, set Content Moderation to **High**, attach only approved `StoreA_Inputs` paths, configure the 5 guided topics, and publish to Teams for `SG-FM-*` groups only.
5. **Set Up Forms, Excel Scorecard & Power BI Catalogue:** Follow [`04_Manual_Review_and_Publishing_Guide.md`](m365-automation-plan/02_IMPLEMENTATION_GUIDES/04_Manual_Review_and_Publishing_Guide.md) to build `FM-CQMA Manual Scoring & Calibration Form`, configure `Consolidated_Scorecard.xlsx` (0–100 mappings, 95% Wilson/t CIs, Cohen's Kappa, `p50`/`p95` latency), and publish `FM_Model_Catalogue` in Power BI.

---

## Security & Governance Guardrails

- **Standard M365 Business Connectors Only:** Zero Premium HTTP connectors, zero unapproved third-party connectors, zero open internet webhooks, and zero local Python/admin scripts required in Phase 1.
- **Synthetic Data Only (`T03`):** Every KB document and test prompt must carry the `SYNTHETIC - NO REAL CUSTOMER OR BANK DATA` header and `Restricted - Synthetic` Purview sensitivity label.
- **Strict Asset Isolation:** `StoreA_Inputs/Artefact_Log_Restricted/` (planted `M06` injections & `M05` buried fact keys) and `StoreA_Inputs/Held_Out_10pct/` (private contamination check set) use broken permission inheritance and are strictly excluded from both Copilot Studio knowledge and outbound Foundry bundles.
- **No Cross-Metric Averaging (`Step 8.1` / `T17`):** Report each of the 8 metrics (`M01`–`M08`) separately with 95% confidence intervals; `M08` cost and `p50`/`p95` latency are reported as raw values, never scored.
- **Advisory-Only Model Catalogue (`Step 8.2` / `T42`):** Catalogue findings guide selection without pass/fail gates, explicitly note the evaluation is bank-specific rather than use-case-specific, and require a valid `FM_Evidence_Register` ID (`T41` / `T46`) before publication.
- **Automated Inbound Quarantine (`FM-03`):** Inbound Foundry bundles missing `model_version_pinned`, failing common `D10` content-filter parity, reusing a candidate as `judge_model_id`, or targeting Wave 2 while `D13` is `Open` are automatically quarantined into `Handoff_Staging/Quarantine_Invalid/`.
