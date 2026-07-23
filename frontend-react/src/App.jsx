import React, { useEffect } from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { Toaster } from 'react-hot-toast';
import { ThemeProvider, CssBaseline } from '@mui/material';
import { useAuthStore } from './store';
import theme from './theme';

import { PrivateRoute, UserRoute, AdminRoute, SystemAdminRoute } from './components/shared';
import { AppShell } from './components/AppShell';

import {
  LoginPage,
  DocumentDashboard,
  DocumentWorkspace,
  CrossCompanyComparison,
  UserAuditLog,
} from './pages';
import { OntologyManagement, OntologyBuilder, AuditLogViewer, CompanyManagement, UserManagement } from './pages/admin';

function App() {
  const restoreAuth = useAuthStore((state) => state.restoreAuth);

  useEffect(() => {
    restoreAuth();
  }, [restoreAuth]);

  return (
    <ThemeProvider theme={theme}>
      <CssBaseline />
      <BrowserRouter future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
        <Routes>
          {/* Public */}
          <Route path="/login" element={<LoginPage />} />

          {/* Authenticated shell */}
          <Route element={<PrivateRoute><AppShell /></PrivateRoute>}>
            {/* User routes */}
            <Route element={<UserRoute />}>
              <Route path="/dashboard" element={<DocumentDashboard />} />
              <Route path="/documents/:documentId" element={<DocumentWorkspace />} />
              <Route path="/comparison" element={<CrossCompanyComparison />} />
              <Route path="/audit-logs" element={<UserAuditLog />} />
            </Route>

            {/* Admin-only routes */}
            <Route element={<AdminRoute />}>
              <Route path="/admin/ontology" element={<OntologyManagement />} />
              <Route path="/admin/ontology-builder" element={<OntologyBuilder />} />
              <Route path="/admin/audit" element={<AuditLogViewer />} />
              <Route path="/admin/companies" element={<CompanyManagement />} />
            </Route>

            {/* System company admin-only routes */}
            <Route element={<SystemAdminRoute />}>
              <Route path="/admin/users" element={<UserManagement />} />
            </Route>

            {/* Default redirect */}
            <Route path="/" element={<Navigate to="/dashboard" replace />} />
            <Route path="*" element={<Navigate to="/dashboard" replace />} />
          </Route>
        </Routes>
        <Toaster position="top-right" />
      </BrowserRouter>
    </ThemeProvider>
  );
}

export default App;
