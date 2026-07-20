import React from 'react';
import { Navigate, Outlet } from 'react-router-dom';
import { Box, CircularProgress } from '@mui/material';
import toast from 'react-hot-toast';
import { useAuthStore } from '../store/index';

const AuthLoader = () => (
  <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: '100vh' }}>
    <CircularProgress />
  </Box>
);

export const PrivateRoute = ({ children }) => {
  const isAuthenticated = useAuthStore((state) => state.isAuthenticated);
  const isRestoring = useAuthStore((state) => state.isRestoring);

  if (isRestoring) return <AuthLoader />;
  if (!isAuthenticated) return <Navigate to="/login" replace />;

  return children;
};

export const AdminRoute = () => {
  const isAuthenticated = useAuthStore((state) => state.isAuthenticated);
  const isAdmin = useAuthStore((state) => state.isAdmin);
  const isRestoring = useAuthStore((state) => state.isRestoring);

  if (isRestoring) return <AuthLoader />;
  if (!isAuthenticated) return <Navigate to="/login" replace />;

  if (!isAdmin) {
    toast.error('Admin access required to view this page.');
    return <Navigate to="/dashboard" replace />;
  }

  return <Outlet />;
};

export const SystemAdminRoute = () => {
  const isAuthenticated = useAuthStore((state) => state.isAuthenticated);
  const isSystemAdmin = useAuthStore((state) => state.isSystemAdmin);
  const isRestoring = useAuthStore((state) => state.isRestoring);

  if (isRestoring) return <AuthLoader />;
  if (!isAuthenticated) return <Navigate to="/login" replace />;

  if (!isSystemAdmin) {
    toast.error('System company administrator access required to view this page.');
    return <Navigate to="/dashboard" replace />;
  }

  return <Outlet />;
};

export const UserRoute = () => {
  const isAuthenticated = useAuthStore((state) => state.isAuthenticated);
  const isAdmin = useAuthStore((state) => state.isAdmin);
  const isRestoring = useAuthStore((state) => state.isRestoring);

  if (isRestoring) return <AuthLoader />;
  if (!isAuthenticated) return <Navigate to="/login" replace />;

  if (isAdmin) return <Navigate to="/admin/ontology" replace />;

  return <Outlet />;
};
