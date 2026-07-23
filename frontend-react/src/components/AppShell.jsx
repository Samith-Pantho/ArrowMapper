import React, { useState } from 'react';
import { useNavigate, useLocation, Outlet } from 'react-router-dom';
import { useAuthStore } from '../store';
import { maskName } from '../utils/maskName';
import {
  Box, Drawer, List, ListItemButton, ListItemIcon, ListItemText,
  AppBar, Toolbar, Typography, Avatar, Chip, Divider, Tooltip, IconButton
} from '@mui/material';
import {
  DescriptionOutlined as DocumentsIcon,
  HistoryEduOutlined as AuditIcon,
  AccountTreeOutlined as OntologyIcon,
  CategoryOutlined as BuilderIcon,
  BusinessOutlined as CompanyIcon,
  LogoutOutlined as LogoutIcon,
  HubOutlined as LogoIcon,
  CompareArrowsOutlined as CompareIcon,
  ChevronLeftOutlined as CollapseIcon,
  ChevronRightOutlined as ExpandIcon,
  GroupOutlined as UsersIcon,
} from '@mui/icons-material';

const DRAWER_WIDTH = 220;
const COLLAPSED_WIDTH = 68;
const SIDEBAR_COLLAPSED_KEY = 'arrowmapper_sidebar_collapsed';

// Nav items per role
const USER_NAV = [
  { label: 'Documents',   path: '/dashboard',  icon: <DocumentsIcon /> },
  { label: 'Comparison',  path: '/comparison', icon: <CompareIcon /> },
  { label: 'Audit Logs',  path: '/audit-logs', icon: <AuditIcon /> },
];

const ADMIN_NAV = [
  { label: 'Load Ontology', path: '/admin/ontology', icon: <OntologyIcon /> },
  { label: 'Ontology Builder', path: '/admin/ontology-builder', icon: <BuilderIcon /> },
  { label: 'Audit Logs', path: '/admin/audit', icon: <AuditIcon /> },
  { label: 'Companies', path: '/admin/companies', icon: <CompanyIcon /> },
];

const SYSTEM_ADMIN_NAV_ITEM = { label: 'User Management', path: '/admin/users', icon: <UsersIcon /> };

export const AppShell = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const user = useAuthStore(s => s.user);
  const isAdmin = useAuthStore(s => s.isAdmin);
  const isSystemAdmin = useAuthStore(s => s.isSystemAdmin);
  const logout = useAuthStore(s => s.logout);

  const navItems = isAdmin
    ? (isSystemAdmin ? [...ADMIN_NAV, SYSTEM_ADMIN_NAV_ITEM] : ADMIN_NAV)
    : USER_NAV;

  const [collapsed, setCollapsed] = useState(() => {
    try {
      const stored = localStorage.getItem(SIDEBAR_COLLAPSED_KEY);
      return stored === null ? true : stored === 'true';
    } catch {
      return true;
    }
  });

  const toggleCollapsed = () => {
    setCollapsed((prev) => {
      const next = !prev;
      try {
        localStorage.setItem(SIDEBAR_COLLAPSED_KEY, String(next));
      } catch {
        // ignore storage errors
      }
      return next;
    });
  };

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  const isActive = (path) => location.pathname === path || location.pathname.startsWith(path + '/');

  const drawerWidth = collapsed ? COLLAPSED_WIDTH : DRAWER_WIDTH;

  return (
    <Box sx={{ display: 'flex', height: '100vh', overflow: 'hidden' }}>
      {/* ── Sidebar ── */}
      <Drawer
        variant="permanent"
        sx={{
          width: drawerWidth,
          flexShrink: 0,
          transition: (theme) => theme.transitions.create('width', {
            easing: theme.transitions.easing.sharp,
            duration: theme.transitions.duration.enteringScreen,
          }),
          '& .MuiDrawer-paper': {
            width: drawerWidth,
            overflowX: 'hidden',
            boxSizing: 'border-box',
            borderRight: '1px solid',
            borderColor: 'divider',
            display: 'flex',
            flexDirection: 'column',
            bgcolor: 'background.paper',
            transition: (theme) => theme.transitions.create('width', {
              easing: theme.transitions.easing.sharp,
              duration: theme.transitions.duration.enteringScreen,
            }),
          },
        }}
      >
        {/* Sidebar Header */}
        <Box sx={{ p: 2, display: 'flex', alignItems: 'center', gap: 1.5, borderBottom: '1px solid', borderColor: 'divider' }}>
          <Box sx={{ width: 32, height: 32, flexShrink: 0, bgcolor: 'primary.main', borderRadius: 1, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
            <LogoIcon sx={{ fontSize: 20, color: 'white' }} />
          </Box>
          {!collapsed && (
            <Box sx={{ overflow: 'hidden', flex: 1 }}>
              <Typography variant="body2" fontWeight={700} noWrap>ArrowMapper</Typography>
              <Typography variant="caption" color="text.secondary" noWrap>
                {isAdmin ? 'Admin Panel' : 'Document Manager'}
              </Typography>
            </Box>
          )}
        </Box>

        {/* Collapse / Expand Toggle */}
        <Box sx={{ display: 'flex', justifyContent: collapsed ? 'center' : 'flex-end', px: 1, py: 0.5, borderBottom: '1px solid', borderColor: 'divider' }}>
          <Tooltip title={collapsed ? 'Expand sidebar' : 'Collapse sidebar'} placement="right">
            <IconButton size="small" onClick={toggleCollapsed}>
              {collapsed ? <ExpandIcon fontSize="small" /> : <CollapseIcon fontSize="small" />}
            </IconButton>
          </Tooltip>
        </Box>

        {/* Nav Items */}
        <List sx={{ flex: 1, pt: 1, px: 1 }}>
          {navItems.map((item) => {
            const active = isActive(item.path);
            const button = (
              <ListItemButton
                key={item.path}
                onClick={() => navigate(item.path)}
                selected={active}
                sx={{
                  borderRadius: 1.5,
                  mb: 0.5,
                  justifyContent: collapsed ? 'center' : 'flex-start',
                  px: collapsed ? 1.5 : 2,
                  '&.Mui-selected': {
                    bgcolor: 'primary.main',
                    color: 'white',
                    '& .MuiListItemIcon-root': { color: 'white' },
                    '&:hover': { bgcolor: 'primary.dark' },
                  },
                }}
              >
                <ListItemIcon sx={{ minWidth: collapsed ? 0 : 36, color: active ? 'inherit' : 'text.secondary', justifyContent: 'center' }}>
                  {item.icon}
                </ListItemIcon>
                {!collapsed && (
                  <ListItemText
                    primary={item.label}
                    primaryTypographyProps={{ variant: 'body2', fontWeight: active ? 700 : 400 }}
                  />
                )}
              </ListItemButton>
            );
            return collapsed ? (
              <Tooltip key={item.path} title={item.label} placement="right">
                {button}
              </Tooltip>
            ) : button;
          })}
        </List>

        {/* Sidebar Footer — Logout */}
        <Divider />
        <Box sx={{ p: 1 }}>
          <Tooltip title={collapsed ? maskName(user?.full_name || user?.email) || '' : maskName(user?.email) || ''} placement="right">
            <Box sx={{ px: 1, py: 0.75, display: 'flex', alignItems: 'center', gap: 1, mb: 0.5, justifyContent: collapsed ? 'center' : 'flex-start' }}>
              <Avatar sx={{ width: 28, height: 28, fontSize: 13, bgcolor: 'primary.light', flexShrink: 0 }}>
                {(user?.full_name || user?.email || 'U')[0].toUpperCase()}
              </Avatar>
              {!collapsed && (
                <Box sx={{ overflow: 'hidden', flex: 1 }}>
                  <Typography variant="body2" fontWeight={600} noWrap>{maskName(user?.full_name || user?.email)}</Typography>
                  {isAdmin && <Chip label="Admin" size="small" color="primary" sx={{ height: 16, fontSize: 10 }} />}
                </Box>
              )}
            </Box>
          </Tooltip>
          {collapsed ? (
            <Tooltip title="Logout" placement="right">
              <ListItemButton
                onClick={handleLogout}
                sx={{ borderRadius: 1.5, color: 'text.secondary', justifyContent: 'center', px: 1.5, '&:hover': { color: 'error.main' } }}
              >
                <ListItemIcon sx={{ minWidth: 0, color: 'inherit', justifyContent: 'center' }}>
                  <LogoutIcon fontSize="small" />
                </ListItemIcon>
              </ListItemButton>
            </Tooltip>
          ) : (
            <ListItemButton
              onClick={handleLogout}
              sx={{ borderRadius: 1.5, color: 'text.secondary', '&:hover': { color: 'error.main' } }}
            >
              <ListItemIcon sx={{ minWidth: 36, color: 'inherit' }}>
                <LogoutIcon fontSize="small" />
              </ListItemIcon>
              <ListItemText primary="Logout" primaryTypographyProps={{ variant: 'body2' }} />
            </ListItemButton>
          )}
        </Box>
      </Drawer>

      {/* ── Main Content Area ── */}
      <Box sx={{ flex: 1, display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
        {/* Top AppBar */}
        <AppBar
          position="static"
          elevation={0}
          sx={{
            bgcolor: 'primary.main',
            borderBottom: '1px solid rgba(255,255,255,0.12)',
            zIndex: 1,
          }}
        >
          <Toolbar sx={{ minHeight: 56, px: 3 }}>
            <Typography variant="subtitle1" fontWeight={700} color="white" sx={{ flex: 1 }}>
              ArrowMapper — Ontology Template Manager
            </Typography>
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, ml: 'auto' }}>
            <Box sx={{ textAlign: 'right', minWidth: 140 }}>
              <Typography variant="body2" color="rgba(255,255,255,0.9)" fontWeight={600}>
                {user?.company_name || 'Company'}
              </Typography>
              <Typography variant="caption" color="rgba(255,255,255,0.65)">
                {maskName(user?.full_name || user?.email)}
              </Typography>
            </Box>
            <Chip
              label={isAdmin ? 'Admin' : 'User'}
              size="small"
              sx={{ bgcolor: 'rgba(255,255,255,0.16)', color: 'white', borderRadius: 1, fontWeight: 600 }}
            />
            <Avatar sx={{ width: 36, height: 36, bgcolor: 'rgba(255,255,255,0.2)', fontSize: 14, fontWeight: 700 }}>
              {(user?.full_name || user?.email || 'U')[0].toUpperCase()}
            </Avatar>
          </Box>
          </Toolbar>
        </AppBar>

        {/* Page Content */}
        <Box
          component="main"
          sx={{ flex: 1, overflowY: 'auto', p: 3, bgcolor: 'grey.50' }}
        >
          <Outlet />
        </Box>
      </Box>
    </Box>
  );
};
