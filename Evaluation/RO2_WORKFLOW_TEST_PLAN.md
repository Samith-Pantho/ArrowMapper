# Implementation plan — `Evaluation/ro2_workflow_test.py`

Instrumented end-to-end browser walkthrough of the guided mapping workflow, to give
RO2 a measured result instead of screenshots only.

Addresses examiner finding **CH7-013**: *"RO2 is the only objective with no evaluation
section… supported only by screenshots. Give RO2 at least a lightweight measured result —
the number of clicks and API calls required to map one class end to end, versus the number
of ontology terms a user would otherwise have to locate by hand; or a cache hit-rate
measurement on `useOntologyCache`."*

---

## 1. Hard constraints

1. **Do not modify any application code.** No changes under `backend/` or
   `frontend-react/src/`. This script is additive: it only drives a browser and observes
   network traffic. If an element cannot be reached, add it to the selector map (§4) —
   do not add `data-testid` attributes to components.
2. **Playwright, sync API, headless Chromium.** Already a proven dependency:
   `Evaluation/responsive_test.py` uses the same toolchain against the same stack. Do not
   introduce Selenium or any other driver.
3. **No `sleep()`-based waiting.** Every wait must be a Playwright auto-wait, a
   `wait_for_selector`, or a `wait_for_response` on a named endpoint. Sleep-padded timings
   measure the sleeps, which destroys the point of the exercise. The one permitted
   exception is a short settle delay after a viewport change, as `responsive_test.py` does.
4. **Reproducible.** Seed the RNG (`RANDOM_SEED = 20260828`, overridable by env var) and
   record the seed in the output, so "3 random qualities" is repeatable.
5. **Clean up after itself.** Delete the document it creates, in a `finally` block.

---

## 2. Prerequisites and invocation

- Full stack running (`docker compose up -d`), frontend on `http://localhost:5000`,
  backend on `http://localhost:8000`.
- GraphDB `pca_rdl` repository populated — the walkthrough is meaningless against an empty
  triple store. Fail fast with a clear message if `GET /api/v1/ontology/status` reports no
  classes.
- `pip install playwright requests` and `playwright install chromium`.
- Run: `python ro2_workflow_test.py`
- Constants at the top of the file, overridable by environment variable:
  `FRONTEND_URL`, `BASE_URL`, `ADMIN_EMAIL`/`ADMIN_PASSWORD` (`admin@admin.com` / `admin`),
  `TARGET_CLASS` (default: Centrifugal Pump), `RANDOM_SEED`, `HEADLESS` (default true).

---

## 3. What must be measured

Timings alone would read as a third performance test duplicating NFR1 and NFR2. The
RO2 argument needs effort and coverage as well. Record all five groups:

| Group | Field | How |
|---|---|---|
| **Timing** | per step `started_at`, `finished_at`, `duration_s` | `time.perf_counter()` around each step |
| **Effort** | `interaction_count` | increment a counter on every click, fill, select, scroll the script performs |
| **Cost** | `api_calls_total`, `api_calls_by_endpoint` | `page.on("request")`, filtered to `/api/v1/` |
| **Coverage** | `qualities_offered`, `activities_offered` | length of the lists the UI renders for the chosen class |
| **Cache** | `ontology_requests_first_visit`, `ontology_requests_second_visit` | count `/api/v1/ontology/` requests per visit; second visit should be 0 |

The headline sentence this enables:

> *N interactions and M API calls produced a validated, saved mapping drawn from a
> vocabulary of Q quality terms and A activity terms that the user never had to look up.*

---

## 4. Selector map

Define one `SELECTORS` dict at the top of the file. All element addressing goes through
it, so a UI change is a one-line fix rather than a hunt through the script.

**Verified to exist in the current code:**

| Purpose | Selector | Source |
|---|---|---|
| Login email | `#signin-email` | `responsive_test.py` |
| Login password | `#signin-password` | `responsive_test.py` |
| Login submit | `#signin-submit` | `responsive_test.py` |
| Add a class section | `#add-section-btn` | `pages/DocumentWorkspace.jsx` |
| Editing tab | `#tab-editing` | `pages/DocumentWorkspace.jsx` |
| Validate | `#validate-btn` | `pages/DocumentWorkspace.jsx` |
| Save | `#save-btn` | `pages/DocumentWorkspace.jsx` |
| Class picker | `get_by_label("PCA RDL Class")` | `components/editor/CascadingDropdowns.jsx` |
| Add custom row | `get_by_role("button", name="+ Add custom row")` | `components/editor/MappingTable.jsx` |

**Needs discovery — inspect the running UI and add to the map:**

- The "new document" control on the Document Dashboard, and whatever dialog it opens
  (title field, confirm button).
- The container that distinguishes the quality table from the activity table. Both are
  rendered by the same `MappingTable` component with `type="quality"` / `type="activity"`.
  Distinguish them by their surrounding section heading text, or by column count — the
  quality table has 10 data columns plus a checkbox, the activity table 5 plus a checkbox.

**`MappingTable` structure (verified, `components/editor/MappingTable.jsx`).** No ids, no
`aria-label` — rows must be addressed positionally, by cell index within a `role="row"`.

Quality row, editable mode:

| Index | Cell | Editable |
|---|---|---|
| 0 | selection checkbox | ✓ |
| 1–6 | PCA RDL: Name, URL, Symbol, Unit, Unit Details, Unit URI | read-only |
| 7 | Internal **Name** — `TextField` | ✓ |
| 8 | Internal **URI** — `TextField` | ✓ |
| 9 | Internal **Unit** — `TextField` | ✓ |
| 10 | Internal **Data Type** — MUI `Select` | ✓ |

Activity row, editable mode:

| Index | Cell | Editable |
|---|---|---|
| 0 | selection checkbox | ✓ |
| 1–2 | PCA RDL: Name, URI | read-only |
| 3 | Internal **Name** — `TextField` | ✓ |
| 4 | Internal **URI** — `TextField` | ✓ |
| 5 | Internal **Return Type** | ✓ |

Notes that matter for the script:

- The `TableContainer` has `maxHeight: 360, overflow: 'auto'`, so rows below the fold
  need `scroll_into_view_if_needed()` before interaction. Count each scroll as an interaction.
- Every editable field fires `runValidation(row)` on **blur**, not on change. After filling
  a field, blur it (press `Tab` or click elsewhere) so inline validation actually runs, and
  expect a `POST /api/v1/validation/{version_id}/validate-inline` request.
- Data Type is a MUI `Select`, not a native `<select>`: click it, then click the
  `role="option"` in the popup. Options come from the `DATA_TYPES` constant in the same file.

---

## 5. Steps

Each step is a named entry in the results list with its own start time, end time, duration,
interaction count and API-call count. Implement as a small `@step("name")` decorator or a
`with step("name"):` context manager so nothing is timed by hand.

1. **`login`** — `goto(/login)`, fill the three fields, submit, wait for the path to stop
   starting with `/login` (same pattern as `responsive_test.py`).
2. **`create_document`** — from the dashboard, open the new-document control, give the
   document a unique title (`RO2 walkthrough <uuid4 hex[:8]>`), confirm. Wait on
   `POST /api/v1/documents`. Capture the returned `document_id` for cleanup.
3. **`open_editor`** — land on the document workspace, ensure the Editing tab is active.
4. **`load_classes`** — click `#add-section-btn`, open the PCA RDL Class picker, and
   **wait on the response** to `**/ontology/pca-rdl/classes` rather than on a spinner
   disappearing. Record `classes_offered` = number of options rendered.
5. **`select_class`** — choose `TARGET_CLASS` from the picker. Wait concurrently on
   `**/all-qualities` and `**/all-activities` (use two `expect_response` context managers,
   entered before the click). Record `qualities_offered` and `activities_offered` — these
   are the coverage numbers, and the manual baseline for the RO2 claim.
6. **`fill_qualities`** — pick 3 rows at random from the quality table (seeded RNG),
   scrolling each into view. For each: fill Internal Name (`ro2_quality_<n>`), Internal Unit
   (copy the PCA Unit cell's text so the value is plausible), and choose a Data Type from
   the Select. Blur after each field. Record which PCA quality names were chosen.
7. **`fill_activities`** — pick 2 rows at random the same way and fill Internal Name and
   Return Type. Then click **+ Add custom row** and fill the new row as a third,
   custom activity (`ro2_custom_activity`). Record the three names.
8. **`validate`** — click `#validate-btn`, wait on `POST /api/v1/validation/validate`,
   and read the result out of the response body **and** the on-screen validation panel.
   Record the aggregated verdict (pass / warning / error) and the per-layer counts. Do not
   assert the verdict is "pass" — record whatever it is; a warning on a deliberately
   sparse mapping is a legitimate outcome, and reporting it honestly is the point.
9. **`save`** — click `#save-btn`, handle the save-confirmation dialog
   (`components/editor/SaveConfirmationDialog.jsx`), wait on
   `PUT /api/v1/documents/{id}/versions`, confirm HTTP 2xx.
10. **`cache_revisit`** — navigate away (dashboard) and back into the same document,
    re-open the same class. Count `/api/v1/ontology/` requests during this visit. Expected: 0,
    demonstrating the `useOntologyCache` hit. **If it is not 0, report the real number** —
    a failed cache expectation is a finding, not something to hide.

---

## 6. Output

Write to `Evaluation/RO2_results/`, matching the conventions of the other scripts:

- **`RO2_Workflow_Results.json`**
  ```jsonc
  {
    "config": { "target_class": "...", "random_seed": 20260828, "frontend_url": "...",
                "headless": true, "started_at": "...", "finished_at": "..." },
    "steps": [ { "name": "login", "started_at": "...", "finished_at": "...",
                 "duration_s": 1.23, "interactions": 3, "api_calls": 2, "ok": true } ],
    "totals": { "duration_s": 0.0, "interaction_count": 0, "api_calls_total": 0,
                "api_calls_by_endpoint": {} },
    "coverage": { "classes_offered": 0, "qualities_offered": 0, "activities_offered": 0,
                  "qualities_mapped": 3, "activities_mapped": 3, "custom_activities": 1 },
    "cache": { "ontology_requests_first_visit": 0, "ontology_requests_second_visit": 0,
               "cache_hit": true },
    "validation": { "verdict": "...", "by_layer": {} },
    "overall_pass": true
  }
  ```
- **`RO2_Workflow_Results.md`** — a readable step table (step, duration, interactions,
  API calls) plus the coverage and cache summaries.
- **`RO2_Workflow_Chart.png`** — horizontal bar of per-step duration, matplotlib, same
  visual conventions as `module_coverage_test.py` (`Agg` backend, green `#0ca30c`,
  `dpi=150`, `bbox_inches="tight"`).
- On failure, save `RO2_failure_<step>.png` (full-page screenshot) and the console log, so a
  broken run is diagnosable without re-running.

`overall_pass` is true when every step completed and the document saved. The cache
expectation is **reported**, not required for a pass.

---

## 7. Cleanup

In a `finally`: delete the created document via
`DELETE /api/v1/documents/{id}` with the session's bearer token, close the browser context.
The walkthrough writes real rows to a real database — leaving debris behind would pollute
later evaluation runs.

---

## 8. Acceptance criteria

- No file under `backend/` or `frontend-react/src/` is modified.
- Two consecutive runs with the same seed choose the same qualities and activities.
- Every step's duration comes from an event-based wait, not a sleep.
- The JSON's own fields are internally consistent — `totals.interaction_count` equals the
  sum over steps, `api_calls_total` equals the sum of `api_calls_by_endpoint`. *(Two earlier
  evaluation scripts shipped with self-contradictory JSON, findings CH7-015 and CH7-016;
  assert this before writing the file.)*
- The document created by the run no longer exists afterwards.
- The script prints a one-line summary and exits non-zero if `overall_pass` is false.

---

## 9. What the thesis may and may not claim from this

**May:** that the guided workflow turns a mapping task over a vocabulary of Q quality and
A activity terms into N interactions and M API calls, with a validated, versioned result;
that the ontology cache eliminates repeat lookups within a session.

**May not:** any claim of measured effort *reduction* for real engineers. This measures the
workflow the tool affords, not what humans achieve with it. A user study remains Future
Work, and Chapter 7 should say so in the same paragraph that reports these numbers.
