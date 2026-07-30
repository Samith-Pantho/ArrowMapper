# Planning: Wiring Up the 6 Unreachable-but-Needed Endpoints

Context: an audit of implementation.tex vs. the codebase found 20 backend endpoints with
no frontend production caller. 14 were redundant/duplicate and have been removed
(see git history / prior session). The 6 below are different: the backend logic and,
in most cases, the frontend API wrapper already exist — but nothing in the UI ever
calls them, so the thesis-stated capability (FR4, FR8, FR15, FR21) isn't actually
reachable in the running app. This file is a implementation plan for a future coding
session (Claude Code or otherwise) to close that gap. No .tex files should be edited
as part of implementing this plan — thesis updates are noted per item below for a
separate pass once the code is verified working.

General rule for every item: after wiring the UI, manually exercise the flow, then
update/extend the relevant frontend test file. Do not remove or weaken existing tests
for the routes touched.

---

## 1. `POST /mappings/{version_id}/validate-inline`

**Backend**: `backend/app/api/routes/mappings.py`, `MappingService` — route exists and
is untouched. Read the handler to confirm exactly what payload it expects (likely a
partial row: URI + data type) and what it returns (validation verdict per field).

**Frontend wiring**:
- Wrapper already exists: `validationAPI.validateInline` in `frontend-react/src/api/client.js:148`.
- Target component: the mapping table editor (likely `MappingTable`/`CascadingDropdowns`
  area under the document editor). Add an on-blur or debounced on-change handler per
  editable cell (URI field, data-type field) that calls `validateInline` with the
  current row's version_id and edited fields.
- Show the returned verdict inline (e.g., red border + tooltip on the cell) rather than
  waiting for the full `POST /validation/validate` pipeline run.
- Debounce (~400-600ms) to avoid firing on every keystroke.
- Handle the loading/error state per cell independently so one slow validation doesn't
  block editing other rows.

**Tests**:
- `frontend-react/src/tests/apiClient.test.js`: keep/restore a test asserting the
  wrapper posts to the right URL with the right payload shape (verify it still exists
  post-cleanup; re-add if it was inadvertently removed with the dead-endpoint pass).
- New component test: simulate editing a mapping row, assert `validateInline` is
  called (mock it) and that the UI reflects a returned error/success state.
- Backend: existing route tests should already cover request/response contract; add a
  case only if the payload shape needs to change to fit the UI's actual usage.

**Tex note (do not edit now)**: implementation.tex's FR16/FR17 bullet for this endpoint
currently just states its existence/purpose. Once wired, add a sentence to the frontend
section (editor components paragraph, ~line 419-424 area) describing inline validation
as a live UI behavior, and consider a screenshot/figure if the thesis uses figures for
other editor interactions.

---

## 4. `DELETE /documents/{id}`

**Backend**: `backend/app/api/routes/documents.py:190` — soft-delete/archive, exists
and untouched.

**Frontend wiring**:
- Wrapper already exists: `documentsAPI.deleteDocument` in `client.js:103`.
- Target: `frontend-react/src/pages/DocumentDashboard.jsx` (or wherever the document
  list/cards live). Add a delete/archive action (icon button or row menu item),
  gated to appropriate roles/ownership.
- Require a confirmation dialog before calling the API (check if the codebase already
  has a reusable confirm-dialog component, e.g. used for company deletion in
  `CompanyManagement.jsx` — reuse that pattern rather than building a new one).
- On success, remove/update the document from local list state (or refetch), and show
  a toast/notice.

**Tests**:
- Component test: click delete, confirm dialog, assert `deleteDocument` called with
  correct id, assert list updates.
- Backend: existing coverage for the soft-delete route should already exist; no change
  expected unless the response shape needs adjusting for the new UI.

**Tex note**: FR8 — once wired, confirm the thesis's document lifecycle description
(status states, archived handling) matches the actual UI flow, including whether
archived documents remain visible (filtered) or disappear from the dashboard.

---

## 5. `GET /comparison/export`

**Backend**: `backend/app/api/routes/comparison.py`, returns CSV. Exists and untouched.

**Frontend wiring**:
- Wrapper already exists: `exportComparison` in `client.js:166`.
- Target: `frontend-react/src/pages/CrossCompanyComparison.jsx`. Add an "Export CSV"
  button near the comparison view, wired to call the wrapper and trigger a browser
  file download (blob response handling — check how `documentsAPI.exportDocument` /
  its consumer handles file download today, likely already in this same file or in
  `DocumentWorkspace.jsx`, and reuse that pattern for consistency).
- Pass through whatever filter/company-selection state the comparison view already
  has, so the exported CSV matches what's on screen.

**Tests**:
- Component test: click export, assert the wrapper is called with the right params,
  mock and assert a download is triggered (or that a blob URL is created, depending on
  how the existing export pattern is tested elsewhere in the suite).

**Tex note**: FR21 — add a sentence to the comparison feature description confirming
CSV export is available from the UI, not just the API.

---

## 6. `GET /companies/{id}`

**Backend**: `backend/app/api/routes/company.py:83`. Exists and untouched.

**Frontend wiring**:
- Wrapper already exists: `companiesAPI.getCompany` in `client.js:77`.
- Target: `frontend-react/src/pages/CompanyManagement.jsx` (or wherever the company
  list currently lives, driven by `getCompanies`). Add a detail view — likely a modal
  or expandable row — triggered by clicking a company in the list, calling
  `getCompany(id)` for full details not present in the list payload (confirm what
  fields differ between list and detail response before designing the UI, so this
  isn't just a redundant re-render of data already in hand).

**Tests**:
- Component test: click a company row, assert `getCompany` called with correct id,
  assert detail view renders returned fields.

**Tex note**: FR4 — minor; note in the company management section that a detail view
exists, if the thesis currently implies management is list-only.

---

## Suggested implementation order

1 and 2 are the same subsystem (inline validation UI) — do together.
2 and 3 are the same workflow (status update needs a queue to review from) — do together.
4, 5, 6 are independent, low-risk, mostly-wrapper-already-exists wiring — good
first tasks to warm up on this codebase's patterns before tackling 1-3.

## Cross-cutting reminders

- Do not touch the 14 already-removed endpoints or their now-deleted routes/tests.
- 8 backend files were left as empty no-op stubs during the removal pass because the
  environment used to do that work could not delete files on this filesystem mount:
  `backend/app/api/routes/section.py`, `export.py`,
  `backend/app/services/section_service.py`, `export_service.py`,
  `backend/app/tests/test_routes_section.py`, `test_routes_export.py`,
  `test_section_service.py`, `test_export_service.py`.
  Delete these 8 files for real before or during this work.
- Re-run the full backend and frontend test suites after each item to confirm nothing
  in the mapping/validation/comparison/company areas regressed from the earlier
  dead-endpoint removal pass.
