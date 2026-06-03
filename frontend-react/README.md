# ArrowMapper React Frontend

React 18 frontend for the ArrowMapper ontology-driven document template management system.

## Overview

The React frontend provides a role-split user interface:
- **Authentication**: Email/password login and self-registration with JWT token management
- **User Panel**: Create and manage ontology mapping documents, view personal audit logs
- **Admin Panel**: Load PCA RDL ontologies, build and generate custom ontology files, manage companies, view system-wide audit logs
- **Document Workspace**: Multi-section document editor with PCA RDL class selection, quality/activity property mapping, and 4-layer inline validation
- **Cross-Company Comparison**: Visual comparison of mappings across companies (available via `CrossCompanyComparison` page)
- **Real-time Validation**: Inline validation with per-row error/warning badges and violation details

## Technical Stack

- **React**: 18.2.0
- **React Router**: 6.20.0 (nested routes with lazy loading)
- **State Management**: Zustand 4.4.0 (4 stores)
- **HTTP Client**: Axios 1.6.0 with JWT interceptor and auto-refresh
- **UI Library**: Material UI (MUI) 5.15.0 + MUI Icons + MUI X DataGrid 6.19.0
- **Styling**: MUI `sx` prop + `@emotion/react` + `@emotion/styled`
- **Notifications**: react-hot-toast 2.4.0
- **Drag and Drop**: @hello-pangea/dnd 16.5.0
- **Icons**: react-icons 4.12.0
- **Date Utilities**: date-fns 2.30.0
- **Build Tool**: Create React App (react-scripts 5.0.1)

## Project Structure

```
frontend-react/
├── public/
│   └── index.html
├── src/
│   ├── api/
│   │   └── client.js                    # Axios client, interceptors, all API methods
│   ├── components/
│   │   ├── shared.jsx                   # PrivateRoute, AdminRoute, UserRoute guards
│   │   ├── AppShell.jsx                 # Permanent sidebar + top AppBar layout
│   │   └── editor/                      # Document editor sub-components
│   ├── hooks/
│   │   ├── index.js                     # Hook exports
│   │   └── useDebounce.js               # Debounce utility hook
│   ├── pages/
│   │   ├── Login.jsx                    # Login + signup page (LoginPage export)
│   │   ├── DocumentDashboard.jsx        # Document list, search, create
│   │   ├── DocumentWorkspace.jsx        # Full document editor workspace
│   │   ├── CrossCompanyComparison.jsx   # Multi-company mapping comparison
│   │   ├── UserAuditLog.jsx             # Per-user audit log viewer
│   │   ├── index.js                     # Page exports
│   │   └── admin/
│   │       ├── OntologyManagement.jsx   # Load PCA RDL .ttl file to GraphDB
│   │       ├── OntologyBuilder.jsx      # Build and generate custom ontology files
│   │       ├── AuditLogViewer.jsx       # System-wide audit log (admin)
│   │       ├── CompanyManagement.jsx    # Company CRUD (admin)
│   │       └── index.js                 # Admin page exports
│   ├── store/
│   │   └── index.js                     # Zustand stores (4 stores)
│   ├── App.jsx                          # Root with MUI theme, BrowserRouter, routes
│   ├── index.jsx                        # React DOM entry point
│   ├── index.css                        # Global CSS reset
│   └── theme.js                         # MUI theme configuration
├── package.json
└── README.md                            # This file
```

## Routing

```
/login                     → LoginPage          (public)

Authenticated shell (PrivateRoute → AppShell)
  User routes (UserRoute — redirects admins to /admin/ontology)
    /dashboard             → DocumentDashboard
    /documents/:documentId → DocumentWorkspace
    /audit-logs            → UserAuditLog

  Admin routes (AdminRoute — 403 redirect for non-admins)
    /admin/ontology         → OntologyManagement
    /admin/ontology-builder → OntologyBuilder
    /admin/audit            → AuditLogViewer
    /admin/companies        → CompanyManagement

  / or /*                  → redirect to /dashboard
```

Admin users are redirected away from user routes to `/admin/ontology` automatically via `UserRoute`.

## Features

### Authentication (`pages/Login.jsx`)
- Tab-switched Login / Signup forms
- Signup fetches public company list for a dropdown
- JWT access token kept in Zustand memory only (not persisted to storage)
- Refresh token in `sessionStorage` — auto-refresh on 401 via Axios interceptor
- `restoreAuth()` on app mount: reads `sessionStorage`, gets fresh access token silently
- Rate-limit error handled with user-facing toast

### Document Dashboard (`pages/DocumentDashboard.jsx`)
- Searchable, paginated document list
- Create, archive (soft-delete) documents
- Filter by status, date range
- Admins can view documents across companies

### Document Workspace (`pages/DocumentWorkspace.jsx`)
- Multi-section editor driven by `useDocumentStore`
- Each section selects a PCA RDL class, then maps quality and activity rows
- Inline validation panel showing per-layer (SHACL / OWL / URI / domain-range) violations
- Per-section and per-row error/warning badges
- Auto-save to `localStorage` every 60 seconds when dirty
- Version history viewer and restore
- Save new version to backend

### Admin: Ontology Management (`pages/admin/OntologyManagement.jsx`)
- Upload PCA RDL `.ttl` file to GraphDB with source metadata and named graph URI
- View current ontology load status
- List and download previously generated ontology files

### Admin: Ontology Builder (`pages/admin/OntologyBuilder.jsx`)
- Browse all PCA RDL classes
- Assign quality and activity properties to each class
- Generate a Turtle (`.ttl`) ontology file from the selection
- Download generated file

### Admin: Company Management (`pages/admin/CompanyManagement.jsx`)
- List, create, update, and soft-delete companies
- All changes logged to audit trail

### Admin: Audit Log Viewer (`pages/admin/AuditLogViewer.jsx`)
- Full system audit log with filters: user, action type, log type, date range
- Non-admin users view their own logs at `/audit-logs` (`pages/UserAuditLog.jsx`)

## State Management (Zustand)

### `useAuthStore`
Manages authentication state.

| State | Type | Description |
|---|---|---|
| `user` | object | `{user_id, email, full_name, company_id, company_name, role}` |
| `accessToken` | string | In-memory only — never written to storage |
| `isAuthenticated` | boolean | |
| `isAdmin` | boolean | `user.role === 'admin'` |
| `isRestoring` | boolean | True until `restoreAuth()` completes |
| `isLoading` | boolean | Login/signup in progress |
| `error` | string | Error message |

**Actions:** `login(email, password)`, `logout()`, `restoreAuth()`, `setSession(access, refresh, user)`, `setAccessToken(token)`

**sessionStorage keys:** `refresh_token`, `user`

### `useDocumentStore`
Manages the active document workspace.

| State | Type | Description |
|---|---|---|
| `document` | object | Document metadata |
| `currentVersion` | object | Active document version |
| `versions` | array | Version history |
| `sections` | array | Sections with quality/activity rows |
| `mappings` | array | Flat mapping list |
| `validationResults` | object | Latest validation response |
| `isDirty` | boolean | Unsaved local changes |
| `lastAutoSave` | string | ISO timestamp of last auto-save |

**Actions:** `setDocumentData`, `setSections`, `addSection`, `updateSection`, `removeSection`, `setMappings`, `updateMapping`, `setValidationResults`, `applyValidationResults`, `startAutoSave(docId)`, `stopAutoSave`, `clearAutoSave(docId)`

`applyValidationResults` annotates each section with `errorCount`/`warningCount` and each row with `status: 'error' | 'warning' | 'valid'` based on the violation layers returned by the backend.

Auto-save uses `localStorage` with key `autosave_{docId}`. The store interval fires every 60 seconds when `isDirty`.

### `useOntologyCache`
Simple in-memory Map-based cache for SPARQL query results.

| State | Description |
|---|---|
| `cache` | `Map<string, any>` |

**Actions:** `getOrFetch(key, fetcher)` — returns cached data or calls `fetcher()` and caches the result, `clearCache()`

### `useAdminStore`
Lightweight store for admin panel state.

| State | Description |
|---|---|
| `ontologyStatus` | Latest ontology status response |
| `auditLogs` | Array of audit log entries |
| `companies` | Array of company records |

**Actions:** `setOntologyStatus`, `setAuditLogs`, `setCompanies`

## API Client (`src/api/client.js`)

Base URL: `REACT_APP_API_URL` (default: `http://localhost:8000/api/v1`)

### Interceptors

**Request**: attaches `Authorization: Bearer {accessToken}` from `useAuthStore`.

**Response (401 handling)**:
1. Reads `refresh_token` from `sessionStorage`
2. Calls `POST /auth/refresh`
3. Stores new tokens and retries original request
4. If refresh fails: calls `logout()` and redirects to `/login`

**Response (429)**: shows `react-hot-toast` rate-limit error.

### API Modules

**`authAPI`**
```javascript
login(email, password)
signup(email, password, fullName, companyId)
refresh(refreshToken)
logout()
getMe()
getCompaniesPublic()
```

**`companiesAPI`** (admin)
```javascript
getCompanies()
getCompany(id)
createCompany(data)
updateCompany(id, data)
deleteCompany(id)
```

**`documentsAPI`**
```javascript
getDocuments(page, limit, status, search, fromDate, toDate, companyId)
getArchived()
getDocument(id)
createDocument(data)
deleteDocument(id)
exportDocument(docId, versionId)
```

**`versionsAPI`**
```javascript
getVersions(docId)
getVersion(docId, verId)
getLatestVersion(docId)
saveVersion(docId, data)
```

**`sectionsAPI`**
```javascript
getSections(docId)
createSection(docId, data)
updateSection(docId, secId, data)
deleteSection(docId, secId)
reorderSections(docId, data)
```

**`ontologyAPI`**
```javascript
loadOntology(formData, config)
getStatus()
getPcaClasses()
getPcaQualities(classUri)
getPcaActivities(classUri)
getAllQualities()
getAllActivities()
getNamedGraphs()
getCustomStatus(namedGraph, repository)
verifyUris(uris)
generateOntology(data)
downloadOntologyFile(fileId)
getMappedClasses()
getMappedClassesWithLabels()
getClassMappings(classUri)
listFiles(skip, limit)
getPcaRdlVersion()
```

**`mappingsAPI`**
```javascript
getMappings(docId)
saveMappings(docId, data)
addCustomRow(docId, data)
removeCustomRow(docId, mapId)
```

**`validationAPI`**
```javascript
validateAll(data)            // 4-layer pipeline
validateInline(data)
validateOwl(data)
validateShacl(data)
verifyUris(data)
autoCorrect(data)
getCorrections(docId)
```

**`comparisonAPI`**
```javascript
getComparison(companyIds, mappingType)
exportComparison(companyIds)
```

**`reviewQueueAPI`**
```javascript
getQueue(docId)
submitDecision(docId, reviewId, data)
```

**`auditAPI`**
```javascript
getLogs(params)
getActions()
getTypes()
getUsers()
```

## Route Guards (`components/shared.jsx`)

| Component | Behaviour |
|---|---|
| `PrivateRoute` | Renders children; redirects to `/login` if not authenticated; shows spinner while `isRestoring` |
| `AdminRoute` | `<Outlet>` for admins; redirects non-admins to `/dashboard` with toast |
| `UserRoute` | `<Outlet>` for users; redirects admins to `/admin/ontology` |

All guards render a full-screen `CircularProgress` spinner during auth restoration to prevent flash-of-wrong-page.

## App Shell (`components/AppShell.jsx`)

Permanent MUI `Drawer` sidebar (220 px) + top `AppBar`:
- **User nav**: Documents (`/dashboard`), Audit Logs (`/audit-logs`)
- **Admin nav**: Load Ontology, Ontology Builder, Audit Logs, Companies
- Active route highlighted with `primary.main` fill
- Footer shows user avatar, name, admin badge, and logout button

## Getting Started

### Prerequisites
- Node.js 18.x
- npm 6+
- Backend API running on http://localhost:8000

### Installation

```bash
cd frontend-react
npm install
```

### Configure environment

Create `.env.local`:
```
REACT_APP_API_URL=http://localhost:8000/api/v1
```

### Start development server

```bash
npm start
```

Opens at http://localhost:3000. Default admin credentials: `admin@admin.com` / `admin`.

### Build for production

```bash
npm run build
```

Outputs to `build/`. Serve with any static file host.

## Development

### Adding a new page
1. Create `src/pages/NewPage.jsx`
2. Export from `src/pages/index.js`
3. Add route in `src/App.jsx` inside the appropriate guard (`UserRoute` or `AdminRoute`)

### Adding a new API module
1. Add methods to `src/api/client.js` using `apiClient`
2. Export the new module object
3. Import in pages/components as needed

### Adding admin nav items
Edit `ADMIN_NAV` array in `src/components/AppShell.jsx`.

### Running tests

```bash
npm test
```

## Troubleshooting

### CORS Errors
Ensure backend `CORS_ORIGINS` includes `http://localhost:3000`.

### Token / Session Issues
Clear `sessionStorage` in browser DevTools and re-login. The access token is memory-only and will not survive a page refresh without the refresh-token restore cycle.

### API Connection Issues
```bash
curl http://localhost:8000/health
```
Check `REACT_APP_API_URL` in `.env.local`.

### Build Issues
```bash
npm cache clean --force
rm -rf node_modules package-lock.json
npm install
npm start
```

## License

Proprietary — ArrowMapper

## Support

For issues or questions, contact the development team.
