# Power Automate WDL Expressions & Payload Reference

All expressions below are native Workflow Definition Language (WDL) expressions compatible with Standard M365 Power Automate Cloud Flows.

---

## 1. Per-Metric 0–100 Score Conversion (`FM-03`)

Convert `raw_score` according to `raw_scale_type` inside `Apply to each` (Concurrency = 1):

```text
if(
  equals(items('Apply_to_each')?['raw_scale_type'], 'likert_1_5'),
  mul(sub(float(items('Apply_to_each')?['raw_score']), 1.0), 25.0),
  if(
    equals(items('Apply_to_each')?['raw_scale_type'], 'proportion_0_1'),
    mul(float(items('Apply_to_each')?['raw_score']), 100.0),
    float(items('Apply_to_each')?['raw_score'])
  )
)
```

---

## 2. Rating Band Classification (`D08` Starter Quintiles)

Given numeric variable `varScore0to100`:

```text
if(greaterOrEquals(variables('varScore0to100'), 80), 'Very Strong',
  if(greaterOrEquals(variables('varScore0to100'), 60), 'Strong',
    if(greaterOrEquals(variables('varScore0to100'), 40), 'Moderate',
      if(greaterOrEquals(variables('varScore0to100'), 20), 'Weak', 'Very Weak')
    )
  )
)
```

---

## 3. Null-Safe Coalesce & Optional Fields (`FM-03`)

Avoid runtime errors when optional fields (`ci_lower_95`, `second_judge_agreement_pct`, `p95_latency_ms`) are `null`:

```text
coalesce(items('Apply_to_each')?['second_judge_agreement_pct'], 0)
```

For `Secondary_Subscore_0_100` (keep `null` when absent rather than inserting `0`):

```text
if(equals(items('Apply_to_each')?['secondary_subscore_0_100'], null), null, float(items('Apply_to_each')?['secondary_subscore_0_100']))
```

---

## 4. ISO 8601 UTC Timestamps & SLA Windows (`FM-06`)

- **Current UTC timestamp:** `utcNow('yyyy-MM-ddTHH:mm:ssZ')`
- **7-day decision deadline threshold:** `addDays(utcNow(), 7, 'yyyy-MM-ddTHH:mm:ssZ')`
- **Monday-only weekly digest guard:** `equals(dayOfWeek(utcNow()), 1)`
- **180-day scheduled re-run threshold:** `addDays(utcNow(), -180, 'yyyy-MM-ddTHH:mm:ssZ')`

---

## 5. Immutable Read-Only Permission Lock for Entra ID Groups (`FM-02`, `FM-03`, `FM-05`)

> **Important:** Never use `_api/web/sitegroups/getbyname(...)` on Entra ID Security Groups (`SG-FM-*`); `sitegroups` only resolves SharePoint Groups and returns HTTP 404 on Entra Security Groups. Use `_api/web/ensureuser` instead.

Use the standard **SharePoint — Send an HTTP request to SharePoint** action (zero Premium HTTP connector needed):

1. **Idempotency Check (`HasUniqueRoleAssignments`):**
   - **Method:** `GET`
   - **Uri:** `_api/web/lists/getbytitle('StoreB_RawOutputs')/items(@{outputs('Get_file_metadata')?['body/ItemId']})?$select=HasUniqueRoleAssignments`
   - **Headers:** `{"Accept": "application/json;odata=verbose"}`
   - **Condition:** Proceed with steps 2–4 only when `equals(body('Check_Unique_Perms')?['d']?['HasUniqueRoleAssignments'], false)` (prevents re-runs from wiping custom assignments).

2. **Resolve Entra Security Group Principal ID (`POST _api/web/ensureuser`):**
   - Pass the Entra Group Object ID (GUID) in the JSON body (avoids URL pipe-encoding issues):
   - **Method:** `POST`
   - **Uri:** `_api/web/ensureuser`
   - **Headers:** `{"Accept": "application/json;odata=verbose", "Content-Type": "application/json;odata=verbose"}`
   - **Body:** `{"logonName": "c:0t.c|tenant|<SG_FM_EVALTEAM_OBJECT_ID>"}`
   - Repeat for `SG-FM-Governance` (`Ensure_Governance_Group`).
   - *Fallback (only if the group is already assigned at site level):* `GET _api/web/siteusers?$filter=Title eq 'SG-FM-EvalTeam'&$select=Id`

3. **Break Inheritance (Clear Existing Edit Rights):**
   - **Method:** `POST`
   - **Uri:** `_api/web/lists/getbytitle('StoreB_RawOutputs')/items(@{outputs('Get_file_metadata')?['body/ItemId']})/breakroleinheritance(copyRoleAssignments=false,clearSubscopes=true)`
   - **Headers:** `{"Accept": "application/json;odata=verbose"}`

4. **Grant Read-Only (`roledefid=1073741826`) to Both Security Groups:**
   - **Method:** `POST`
   - **Uri:** `_api/web/lists/getbytitle('StoreB_RawOutputs')/items(@{outputs('Get_file_metadata')?['body/ItemId']})/roleassignments/addroleassignment(principalid=@{body('Ensure_EvalTeam_Group')?['d']?['Id']},roledefid=1073741826)`
   - Repeat `addroleassignment` using `body('Ensure_Governance_Group')?['d']?['Id']` so Model Governance retains read access.

---

## 6. Try / Catch Error Extractor (`Scope_Catch`)

Extract the exact failed action name and error message inside `Scope_Catch` (Run after `Scope_Try` failed/timed out):

```text
first(
  filter(
    result('Scope_Try'),
    equals(item()?['status'], 'Failed')
  )
)?['name']
```

Error message detail:

```text
coalesce(
  first(filter(result('Scope_Try'), equals(item()?['status'], 'Failed')))?['outputs']?['body']?['message'],
  first(filter(result('Scope_Try'), equals(item()?['status'], 'Failed')))?['error']?['message'],
  'Unknown failure in Scope_Try — inspect Power Automate run history.'
)
```

---

## 7. Run-ID & Evidence-ID Generators

- **Run ID:** `concat('RUN-', utcNow('yyyyMMdd'), '-W', variables('varWave'), '-', slice(guid(), 0, 4))`
- **Evidence ID (`T41`):** `concat('EVD-', triggerOutputs()?['body/RunID'], '-', items('Apply_to_each')?['ModelID'])`
- **Review Dedupe Key (`FM-04`):** `concat(items('Apply_to_each')?['RunID'], '-', items('Apply_to_each')?['ModelID'], '-', items('Apply_to_each')?['PromptID'])`

---

## 8. `FM-03` Nested Manifest Paths & Payload File Verification

`parse_json_handoff_manifest.schema.json` nests protocol and execution fields under `protocol_versions` and `execution_window`:

- **Judge Model ID:** `body('Parse_Manifest_JSON')?['protocol_versions']?['judge_model_id']`
- **Judge Model Version:** `body('Parse_Manifest_JSON')?['protocol_versions']?['judge_model_version']`
- **Content Filter ID:** `body('Parse_Manifest_JSON')?['protocol_versions']?['content_filter_id']`
- **Candidate Models Array:** `body('Parse_Manifest_JSON')?['execution_window']?['candidate_models']`
- **Judge != Candidate Guard (Boolean):** `not(contains(body('Parse_Manifest_JSON')?['execution_window']?['candidate_models'], body('Parse_Manifest_JSON')?['protocol_versions']?['judge_model_id']))`
- **Payload File Size Check inside `Apply to each` over `payload_files`:**
  `and(greater(length(body('Filter_Matching_SP_File')), 0), equals(int(first(body('Filter_Matching_SP_File'))?['{Size}']), int(items('Check_Payload_Files')?['byte_size'])))`

---

## 9. `FM-01` Bulk-Triage Atomic Update (`D05`–`D09`)

When `adaptive_card_methodology_bulk_triage.json` is submitted, map each item in `['D05','D06','D07','D08','D09']` using dynamic field lookup on `body('Post_Bulk_Card')?['data']`:

- **Per-Item Normalized Status (`Decided` or `Deferred`):**
  `if(equals(body('Post_Bulk_Card')?['data']?[concat(toLower(items('Loop_Bulk')), 'Status')], 'Deferred'), 'Deferred', 'Decided')`
- **Per-Item Recorded Decision (Preserves Default + Any Override Text):**
  `if(empty(trim(coalesce(body('Post_Bulk_Card')?['data']?[concat(toLower(items('Loop_Bulk')), 'Override')], ''))), items('Loop_Bulk_SP_Item')?['Recommendation'], concat('Override: ', trim(body('Post_Bulk_Card')?['data']?[concat(toLower(items('Loop_Bulk')), 'Override')])))`
