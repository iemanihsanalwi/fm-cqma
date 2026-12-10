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

## 5. Immutable Read-Only Permission Lock (`FM-02`, `FM-03`, `FM-05`)

Use the standard **SharePoint — Send an HTTP request to SharePoint** action (no Premium HTTP connector needed):

1. **Break Inheritance (Clear Existing Edit Rights):**
   - **Method:** `POST`
   - **Uri:** `_api/web/lists/getbytitle('StoreB_RawOutputs')/items(@{outputs('Get_file_metadata')?['body/ItemId']})/breakroleinheritance(copyRoleAssignments=false,clearSubscopes=true)`
   - **Headers:** `{"Accept": "application/json;odata=verbose"}`

2. **Grant Read-Only (`roleDefId=1073741826`) to Security Group Principal ID:**
   - First get Group Principal ID via `GET _api/web/sitegroups/getbyname('SG-FM-EvalTeam')?$select=Id`
   - **Method:** `POST`
   - **Uri:** `_api/web/lists/getbytitle('StoreB_RawOutputs')/items(@{outputs('Get_file_metadata')?['body/ItemId']})/roleassignments/addroleassignment(principalid=@{body('Get_EvalTeam_Principal')?['d']?['Id']},roledefid=1073741826)`
   - **Headers:** `{"Accept": "application/json;odata=verbose"}`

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
