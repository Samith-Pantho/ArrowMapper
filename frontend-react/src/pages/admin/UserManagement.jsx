import React, { useState, useEffect, useCallback, useRef } from 'react';
import {
  Box, Typography, Paper, TextField, InputAdornment, FormControl, InputLabel, Select, MenuItem,
  Table, TableBody, TableCell, TableContainer, TableHead, TableRow, Collapse, IconButton, Tooltip,
  Chip, Switch, Button, CircularProgress, Alert,
} from '@mui/material';
import {
  SearchOutlined as SearchIcon,
  ContentCopy as CopyIcon,
  KeyboardArrowDown as ExpandMoreIcon,
  KeyboardArrowUp as ExpandLessIcon,
  AdminPanelSettingsOutlined as AdminIcon,
  PersonOutline as PersonIcon,
} from '@mui/icons-material';
import toast from 'react-hot-toast';
import { usersAPI, companiesAPI } from '../../api/client';
import { maskName } from '../../utils/maskName';

const SEARCH_DEBOUNCE_MS = 300;

const copyToClipboard = async (value, label) => {
  if (!value) return;
  try {
    await navigator.clipboard.writeText(value);
    toast.success(`${label} copied to clipboard`);
  } catch {
    toast.error(`Failed to copy ${label.toLowerCase()}`);
  }
};

const Detail = ({ label, value }) => (
  <Box>
    <Typography variant="caption" color="text.secondary" display="block">{label}</Typography>
    <Typography variant="body2">{value}</Typography>
  </Box>
);

const UserRow = ({ user, expanded, onToggleExpand, onRoleSaved }) => {
  const [pendingRole, setPendingRole] = useState(user.role);
  const [saving, setSaving] = useState(false);

  useEffect(() => { setPendingRole(user.role); }, [user.role]);

  const dirty = pendingRole !== user.role;

  const handleSave = async () => {
    setSaving(true);
    try {
      const res = await usersAPI.updateRole(user.user_id, pendingRole);
      onRoleSaved(user.user_id, res.data.role);
      toast.success(`Role updated to ${res.data.role}`);
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to update role.');
      setPendingRole(user.role);
    } finally {
      setSaving(false);
    }
  };

  return (
    <>
      <TableRow hover>
        <TableCell sx={{ width: 40 }}>
          <IconButton size="small" onClick={onToggleExpand}>
            {expanded ? <ExpandLessIcon fontSize="small" /> : <ExpandMoreIcon fontSize="small" />}
          </IconButton>
        </TableCell>
        <TableCell>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5 }}>
            <Typography variant="body2">{maskName(user.full_name) || '—'}</Typography>
            {user.full_name && (
              <Tooltip title="Copy name">
                <IconButton size="small" onClick={() => copyToClipboard(user.full_name, 'Name')}>
                  <CopyIcon sx={{ fontSize: 14 }} />
                </IconButton>
              </Tooltip>
            )}
          </Box>
        </TableCell>
        <TableCell>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5 }}>
            <Typography variant="body2">{maskName(user.email)}</Typography>
            <Tooltip title="Copy email">
              <IconButton size="small" onClick={() => copyToClipboard(user.email, 'Email')}>
                <CopyIcon sx={{ fontSize: 14 }} />
              </IconButton>
            </Tooltip>
          </Box>
        </TableCell>
        <TableCell>{user.company_name}</TableCell>
        <TableCell>
          <Chip
            size="small"
            label={user.role}
            color={user.role === 'admin' ? 'primary' : 'default'}
            sx={{ textTransform: 'capitalize' }}
          />
        </TableCell>
        <TableCell>
          <Chip
            size="small"
            label={user.status}
            color={user.status === 'active' ? 'success' : 'default'}
            variant="outlined"
            sx={{ textTransform: 'capitalize' }}
          />
        </TableCell>
      </TableRow>
      <TableRow>
        <TableCell colSpan={6} sx={{ py: 0, borderBottom: expanded ? undefined : 'none' }}>
          <Collapse in={expanded} timeout="auto" unmountOnExit>
            <Box sx={{ p: 2.5, bgcolor: 'grey.50' }}>
              <Box sx={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))', gap: 2, mb: 2.5 }}>
                <Detail label="Full Name" value={user.full_name || '—'} />
                <Detail label="Email" value={user.email} />
                <Detail label="Company" value={user.company_name} />
                <Detail label="Status" value={user.status} />
                <Detail label="Last Login" value={user.last_login ? new Date(user.last_login).toLocaleString() : 'Never'} />
                <Detail label="Joined" value={user.created_at ? new Date(user.created_at).toLocaleDateString() : '—'} />
              </Box>
              <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
                <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                  <PersonIcon fontSize="small" color={pendingRole === 'user' ? 'primary' : 'disabled'} />
                  <Switch
                    checked={pendingRole === 'admin'}
                    onChange={(e) => setPendingRole(e.target.checked ? 'admin' : 'user')}
                    disabled={saving}
                  />
                  <AdminIcon fontSize="small" color={pendingRole === 'admin' ? 'primary' : 'disabled'} />
                  <Typography variant="body2" fontWeight={600} sx={{ ml: 0.5 }}>
                    {pendingRole === 'admin' ? 'Admin' : 'User'}
                  </Typography>
                </Box>
                {dirty && (
                  <Button
                    size="small"
                    variant="contained"
                    onClick={handleSave}
                    disabled={saving}
                    startIcon={saving ? <CircularProgress size={14} /> : null}
                  >
                    Save
                  </Button>
                )}
              </Box>
            </Box>
          </Collapse>
        </TableCell>
      </TableRow>
    </>
  );
};

export const UserManagement = () => {
  const [rows, setRows] = useState([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [search, setSearch] = useState('');
  const [companyFilter, setCompanyFilter] = useState('');
  const [companies, setCompanies] = useState([]);
  const [expandedId, setExpandedId] = useState(null);
  const debounceRef = useRef(null);

  useEffect(() => {
    companiesAPI.getCompanies().then((res) => setCompanies(res.data || [])).catch(() => {});
  }, []);

  const loadUsers = useCallback(async (searchVal, companyVal) => {
    setLoading(true);
    setError(null);
    try {
      const res = await usersAPI.getUsers({
        search: searchVal || undefined,
        company_id: companyVal || undefined,
      });
      setRows(res.data.users || []);
      setTotal(res.data.total || 0);
    } catch (e) {
      setError('Failed to load users.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadUsers('', '');
    return () => clearTimeout(debounceRef.current);
  }, [loadUsers]);

  const handleSearchChange = (e) => {
    const value = e.target.value;
    setSearch(value);
    clearTimeout(debounceRef.current);
    debounceRef.current = setTimeout(() => loadUsers(value, companyFilter), SEARCH_DEBOUNCE_MS);
  };

  const handleCompanyChange = (e) => {
    const value = e.target.value;
    setCompanyFilter(value);
    loadUsers(search, value);
  };

  const handleRoleSaved = (userId, newRole) => {
    setRows((prev) => prev.map((u) => (u.user_id === userId ? { ...u, role: newRole } : u)));
  };

  return (
    <Box>
      <Box sx={{ mb: 3 }}>
        <Typography variant="h4" component="h1" fontWeight={700}>
          User Management
        </Typography>
        <Typography variant="body2" color="text.secondary" mt={0.5}>
          Search users across companies and manage their role.
        </Typography>
      </Box>

      <Paper sx={{ p: 2, mb: 2, display: 'flex', gap: 2, flexWrap: 'wrap', alignItems: 'center' }}>
        <TextField
          size="small"
          placeholder="Search by name or email..."
          value={search}
          onChange={handleSearchChange}
          sx={{ minWidth: 260 }}
          InputProps={{
            startAdornment: (
              <InputAdornment position="start">
                <SearchIcon fontSize="small" />
              </InputAdornment>
            ),
          }}
        />
        <FormControl size="small" sx={{ minWidth: 200 }}>
          <InputLabel id="user-mgmt-company-label">Company</InputLabel>
          <Select labelId="user-mgmt-company-label" label="Company" value={companyFilter} onChange={handleCompanyChange}>
            <MenuItem value="">All Companies</MenuItem>
            {companies.map((c) => (
              <MenuItem key={c.company_id} value={c.company_id}>{c.company_name}</MenuItem>
            ))}
          </Select>
        </FormControl>
        <Typography variant="body2" color="text.secondary" sx={{ ml: 'auto' }}>
          {total} user{total === 1 ? '' : 's'}
        </Typography>
      </Paper>

      {error && (
        <Alert severity="error" sx={{ mb: 2 }} onClose={() => setError(null)}>
          {error}
        </Alert>
      )}

      <Paper sx={{ width: '100%' }}>
        <TableContainer>
          <Table>
            <TableHead>
              <TableRow>
                <TableCell sx={{ width: 40 }} />
                <TableCell>Name</TableCell>
                <TableCell>Email</TableCell>
                <TableCell>Company</TableCell>
                <TableCell>Role</TableCell>
                <TableCell>Status</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {loading ? (
                <TableRow>
                  <TableCell colSpan={6} align="center" sx={{ py: 4 }}>
                    <CircularProgress size={24} />
                  </TableCell>
                </TableRow>
              ) : rows.length === 0 ? (
                <TableRow>
                  <TableCell colSpan={6} align="center" sx={{ py: 4 }}>
                    <Typography color="text.secondary">No users found.</Typography>
                  </TableCell>
                </TableRow>
              ) : (
                rows.map((u) => (
                  <UserRow
                    key={u.user_id}
                    user={u}
                    expanded={expandedId === u.user_id}
                    onToggleExpand={() => setExpandedId((prev) => (prev === u.user_id ? null : u.user_id))}
                    onRoleSaved={handleRoleSaved}
                  />
                ))
              )}
            </TableBody>
          </Table>
        </TableContainer>
      </Paper>
    </Box>
  );
};
