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
| **Governance Gates** | **14 open decisions** (`D01`–`D14`) | Plus 6 proposed dependency links (`DP01`–`DP06`), supported by a `BULK-METHODOLOGY` card (`D05`–`D09`) in `FM_Decision_Log` |

---

## Key Highlights & Automation Breakdown

Under a Phase 1 **Microsoft 365-only** constraint (before Cloud CoE provisions Azure AI Foundry under a separate Entra ID identity):

| Classification | Tasks | Share | Scope & Delivery Mechanism |
|---|---:|---:|---|
| **Fully Automatable (M365)** | **3** | 6.4% | `T39`, `T41`, `T46` — Power Automate SharePoint-only 0–100 aggregation, optimistic-locked Evidence Register write & `ensureUser` Read-Only lock, Wave 2 Evidence refresh |
| **Partially Automatable (HITL + M365)** | **23** | 48.9% | `T02`, `T15`–`T25`, `T27`–`T31`, `T35`, `T40`, `T42`, `T43`, `T45`, `T47` — Copilot Studio (`FM_Prompt_Drafts`), Blind Power Apps Reviewer, Teams Bulk-Triage (`D05`–`D09`), Power Query clamped CIs |
| **Manual / Governance Gate** | **3** | 6.4% | `T01`, `T03`, `T06` — Scope sign-off, InfoSec synthetic data classification rule, Marketplace procurement approval |
| **Deferred to Phase 2 (Azure Foundry)** | **18** | 38.3% | `T04`, `T05`, `T07`–`T14`, `T26`, `T32`–`T34`, `T36`–`T38`, `T44` — Cloud CoE Azure landing zone, RBAC, deployments, Python harness, batch inference, Foundry evaluators |
| **Total** | **47** | **100.0%** | **26 of 47 tasks (55.3%) built/accelerated immediately in Phase 1**; relieves Risk `R09` (40/47 tasks on a single PIC) with **100% banking DLP compliance** |

---

## Architecture Summary: M365 Store Mirroring & Dual-Identity Bridge

Phase 1 mirrors **Store A (Inputs)**, **Store B (Raw Outputs)**, and **Store C (Results)** inside SharePoint Online (`FM-CQMA-Hub`) and connects to Cloud CoE's separate-identity Azure AI Foundry via an Upload-Last, size-and-hash-verified `Handoff_Staging` boundary.

```mermaid
flowchart LR
    subgraph Z1["Zone 1: M365 Inputs & Governance (Phase 1 Active)"]
        ML["FM_Metric_Library & Protocol_and_Rubrics"]
        SA["StoreA_Inputs (KB v1.0, Tabular, Fact Register, Prompts v1.0)"]
        PD["FM_Prompt_Drafts (Multi-SME Copilot Staging List)"]
        ISO["Isolated Subfolders: Artefact_Log_Restricted & Held_Out_10pct"]
        CS["Copilot Studio Agent (5 Topics, Web Search OFF)"]
        F12["Power Automate FM-01 & FM-02 (Bulk Triage D05-D09 & Freeze Lock)"]
    end

    subgraph Z2["Zone 2: Dual-Identity Bridge & Phase 2 Foundry"]
        OUT["Handoff_Staging / Outbound_To_Foundry (Bundle + SHA-256 manifest.json)"]
        FND["Phase 2: Cloud CoE Foundry + package_inbound_bundle.py"]
        INB["Handoff_Staging / Inbound_From_Foundry (Upload-Last manifest.json)"]
        QRN["Quarantine_Invalid (Failed Schema / Size / Version / Filter / D13)"]
    end

    subgraph Z3["Zone 3: Evaluation, Evidence & Publishing (Phase 1 Active)"]
        SB["StoreB_RawOutputs (ensureUser Read-Only Lock + Truncation/Filter Flags)"]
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
    F12 -->|Approved Freeze| OUT
    OUT -.->|"Cross-Identity Bundle Handoff"| FND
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

| Protocol Store | Phase 2 Azure Target | Phase 1 M365 Mirror (`FM-CQMA-Hub`) | Handoff / Bridge Mechanism |
|---|---|---|---|
| **Metric Library Repo** | Git metric definitions & scoring logic | SharePoint List `FM_Metric_Library` + `StoreA_Inputs/Protocol_and_Rubrics/` | Exported inside Outbound `manifest.json` |
| **Store A · Inputs** | Azure Blob / ADLS Gen2 + AI Search | `StoreA_Inputs` + `FM_Prompt_Drafts` (Major Versioning 500, Purview label, isolated `Artefact_Log_Restricted/` & `Held_Out_10pct/`) | `FM-02` compiles approved non-held-out `FM_Prompt_Drafts` + `KB v1.0` to `Outbound_To_Foundry/` |
| **Store B · Raw Outputs** | Immutable Blob / ADLS Gen2 (`model/metric/run`) | `StoreB_RawOutputs` (`Contribute without Delete` + `FM-03` `ensureUser` Read-Only REST lock + Purview Record label) | Cloud CoE runs `package_inbound_bundle.py`, uploads payloads first and `manifest.json` last to `Inbound_From_Foundry/` |
| **Store C · Results** | ADLS / SQL / Fabric + CSV/Excel | 8 Lists (`FM_Scoring_Results`, `FM_Evaluation_Runs`, `FM_Manual_Reviews`, `FM_Evidence_Register`, `FM_Catalogue_Findings`, etc.) + Power Query `Consolidated_Scorecard.xlsx` + Power BI | Power BI refreshes directly from SharePoint Lists; Excel Desktop refreshes via Power Query (Entra ID OAuth) with zero Flow file-locking |

---

## Repository Directory Tree

```text
FM-CQMA/
├── .gitignore                                                  # Excludes source .xlsx, .pptx, and Office lock files
├── README.md                                                   # Repository overview and quick-start guide
└── m365-automation-plan/
    ├── 00_AUTOMATION_ASSESSMENT.md                             # 47-task matrix, 8-step & M01-M08 mapping, D01-D14 & risks
    ├── 01_ARCHITECTURE_AND_HANDOFF.md                          # Store A/B/C mirroring, dual-identity Upload-Last contract & cutover
    ├── 02_IMPLEMENTATION_GUIDES/
    │   ├── 00_QUICKSTART_DAY1.md                               # Three 2-hour sprints to go live incrementally from Day 1
    │   ├── 01_SharePoint_Setup_Guide.md                        # Site FM-CQMA-Hub, 5 Entra groups (+ Object IDs), 4 libraries, 9 indexed lists
    │   ├── 02_Power_Automate_Flows_Guide.md                    # Solution FM-CQMA-Automation & 6 Cloud Flows (FM-01 to FM-06)
    │   ├── 03_Copilot_Studio_Workflow_Guide.md                 # Copilot Studio agent hardening, 5 topics (FM_Prompt_Drafts) & tools
    │   └── 04_Manual_Review_and_Publishing_Guide.md            # Blind Power Apps Reviewer, Power Query Scorecard & Power BI Catalogue
    └── 03_STARTER_ASSETS/
        ├── sharepoint-schemas/                                 # SHAREPOINT_LIST_SCHEMAS.md + 9 JSON list schemas (incl. FM_Prompt_Drafts)
        ├── excel-csv-templates/                                # Prompt set, raw output, scorecard, 16-model & 8-metric seeds, manifest JSON
        ├── foundry-handoff-tools/                              # package_inbound_bundle.py (Phase 2 Cloud CoE stdlib checksum/manifest packager)
        ├── power-automate-snippets/                            # 3 Parse JSON schemas, 4 Adaptive Cards v1.4 (incl. D05-D09 bulk triage), WDL/REST ref
        └── copilot-studio-specs/                               # System instructions, 5-topic I/O JSON & 2 structured output schemas
```

---

## Quick-Start Implementation Order (3-Sprint Day-1 Path)

Follow [`00_QUICKSTART_DAY1.md`](m365-automation-plan/02_IMPLEMENTATION_GUIDES/00_QUICKSTART_DAY1.md) to stand up the solution in three focused 2-hour sprints:

1. **Request 5 Entra ID Security Groups (`SG-FM-*`) & Record Object IDs:** Raise an IT ticket for `SG-FM-Governance`, `SG-FM-EvalTeam`, `SG-FM-Reviewers`, `SG-FM-CloudCoE`, and `SG-FM-CatalogueReaders`, capturing each group's Entra Object ID (GUID) for `_api/web/ensureuser` REST locks.
2. **Provision SharePoint Site `FM-CQMA-Hub`:** Follow [`01_SharePoint_Setup_Guide.md`](m365-automation-plan/02_IMPLEMENTATION_GUIDES/01_SharePoint_Setup_Guide.md) to create `Contribute without Delete`, 4 Libraries with broken-inheritance isolation on `Artefact_Log_Restricted/` and `Held_Out_10pct/`, and **9 Lists with Indexed Columns created before data load** (`FM_Prompt_Drafts` included).
3. **Build Power Automate Flows `FM-01` to `FM-06`:** Follow [`02_Power_Automate_Flows_Guide.md`](m365-automation-plan/02_IMPLEMENTATION_GUIDES/02_Power_Automate_Flows_Guide.md) using Standard M365 Business connectors only, `BULK-METHODOLOGY` triage for `D05`–`D09`, `FM-03` 30-second upload-last `byte_size` verification & SharePoint-only ingestion, `FM-04` deduplicated human-only review queue, and `FM-05` `Locking_Evidence` optimistic lock.
4. **Deploy `FM-CQMA Governance & Evaluation Copilot`:** Follow [`03_Copilot_Studio_Workflow_Guide.md`](m365-automation-plan/02_IMPLEMENTATION_GUIDES/03_Copilot_Studio_Workflow_Guide.md) with Entra ID auth, Web Search **OFF**, Content Moderation **High**, and Topic 3 writing directly to `FM_Prompt_Drafts` (zero multi-SME Excel lock conflicts).
5. **Configure Blind Power Apps Reviewer, Power Query Scorecard & Power BI Catalogue:** Follow [`04_Manual_Review_and_Publishing_Guide.md`](m365-automation-plan/02_IMPLEMENTATION_GUIDES/04_Manual_Review_and_Publishing_Guide.md) to deploy `FM-CQMA Blind Reviewer` (MS Forms fallback), connect `Consolidated_Scorecard.xlsx` to `FM_Scoring_Results` via Power Query (clamped `MAX(0,...)` / `MIN(100,...)` CIs + Phase 2 bootstrap preference), and publish `FM_Model_Catalogue` in Power BI.

---

## Security & Governance Guardrails

- **Standard M365 Business Connectors Only:** Zero Premium HTTP connectors, zero third-party connectors, zero internet webhooks, and zero local Python/admin scripts on Phase 1 corporate laptops (`package_inbound_bundle.py` runs strictly inside Cloud CoE's Phase 2 Foundry compute).
- **Entra Group REST Lock Safety:** All SharePoint REST permission locks check `HasUniqueRoleAssignments` and resolve Entra ID Security Groups via `POST _api/web/ensureuser` (never `sitegroups/getbyname`, which returns HTTP 404 on Entra groups).
- **Synthetic Data Only (`T03`):** Every KB document and prompt carries the `SYNTHETIC - NO REAL CUSTOMER OR BANK DATA` header and `Restricted - Synthetic` Purview sensitivity label.
- **Strict Asset Isolation:** `StoreA_Inputs/Artefact_Log_Restricted/` and `StoreA_Inputs/Held_Out_10pct/` use broken permission inheritance and are excluded from Copilot Studio knowledge and outbound Foundry bundles.
- **No Cross-Metric Averaging (`Step 8.1` / `T17`):** Report each of the 8 metrics (`M01`–`M08`) separately with clamped `[0, 100]` 95% CIs; `M08` cost and `p50`/`p95` latency are reported as raw values.
- **Advisory-Only Model Catalogue (`Step 8.2` / `T42`):** Catalogue findings guide selection without pass/fail gates and require an immutable `FM_Evidence_Register` ID (`T41` / `T46`) before publication.
- **Automated Inbound Quarantine (`FM-03`):** Inbound Foundry bundles missing `byte_size` sibling files, missing `model_version_pinned`, failing `D10` content-filter parity, reusing a candidate as `judge_model_id`, or targeting Wave 2 while `D13` is `Open` are quarantined into `Handoff_Staging/Quarantine_Invalid/`.
