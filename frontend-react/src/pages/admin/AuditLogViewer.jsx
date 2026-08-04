import React, { useState, useEffect, useCallback, useMemo } from 'react';
import {
  Box, Typography, Paper, Button, Chip,
  MenuItem, Select, FormControl, InputLabel,
  TextField, InputAdornment, Alert, CircularProgress,
} from '@mui/material';
import { DataGrid } from '@mui/x-data-grid';
import {
  FilterAlt as FilterIcon,
  CalendarToday as CalIcon,
} from '@mui/icons-material';
import { auditAPI } from '../../api/client';
import { maskName } from '../../utils/maskName';
import toast from 'react-hot-toast';

const TYPE_COLORS = { success: 'success', error: 'error', info: 'info' };

const PAGE_SIZE = 50;

export const AuditLogViewer = () => {
  const [actionFilter, setActionFilter] = useState('');
  const [typeFilter, setTypeFilter] = useState('');
  const [userFilter, setUserFilter] = useState('');
  const [fromDate, setFromDate] = useState('2026-01-01');
  const [toDate, setToDate] = useState(new Date().toISOString().split('T')[0]);

  const [applied, setApplied] = useState({
    action: '', type: '', user: '',
    from: '2026-01-01', to: new Date().toISOString().split('T')[0],
  });

  const [rows, setRows] = useState([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const [actionOptions, setActionOptions] = useState([]);
  const [typeOptions, setTypeOptions] = useState([]);
  const [userOptions, setUserOptions] = useState([]);

  useEffect(() => {
    auditAPI.getActions().then((res) => setActionOptions(res.data.actions || [])).catch(() => {});
    auditAPI.getTypes().then((res) => setTypeOptions(res.data.types || [])).catch(() => {});
    auditAPI.getUsers().then((res) => setUserOptions(res.data || [])).catch(() => {});
  }, []);

  const fetchLogs = useCallback(async (filters, pageIndex) => {
    setLoading(true);
    setError(null);
    try {
      const params = { skip: pageIndex * PAGE_SIZE, limit: PAGE_SIZE };
      if (filters.action) params.action_type = filters.action;
      if (filters.type) params.log_type = filters.type;
      if (filters.user) params.user_id = filters.user;
      if (filters.from) params.from_date = filters.from;
      if (filters.to) params.to_date = filters.to;

      const res = await auditAPI.getLogs(params);
      setRows(res.data.logs || []);
      setTotal(res.data.total || 0);
    } catch (err) {
      setError('Failed to load audit logs.');
      toast.error(err?.response?.data?.detail || 'Unable to load audit logs.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { fetchLogs(applied, 0); }, [fetchLogs]); // eslint-disable-line react-hooks/exhaustive-deps

  const handleApply = () => {
    const next = { action: actionFilter, type: typeFilter, user: userFilter, from: fromDate, to: toDate };
    setApplied(next);
    setPage(0);
    fetchLogs(next, 0);
  };

  const handlePageChange = (newPage) => {
    if (newPage === page) return;
    setPage(newPage);
    fetchLogs(applied, newPage);
  };

  const paginationModel = useMemo(() => ({ page, pageSize: PAGE_SIZE }), [page]);

  const columns = [
    {
      field: 'timestamp',
      headerName: 'Timestamp',
      width: 180,
      renderCell: (p) => p.value ? new Date(p.value).toLocaleString() : '—',
    },
    {
      field: 'user_name',
      headerName: 'User',
      width: 160,
      renderCell: (p) => <strong>{p.value ? maskName(p.value) : '—'}</strong>,
    },
    {
      field: 'logType',
      headerName: 'Type',
      width: 100,
      renderCell: (p) => (
        <Chip
          label={p.value || 'info'}
          color={TYPE_COLORS[p.value] || 'default'}
          size="small"
          sx={{ fontWeight: 600, textTransform: 'capitalize' }}
        />
      ),
    },
    {
      field: 'actionType',
      headerName: 'Action',
      width: 180,
      renderCell: (p) => (
        <Typography variant="body2" sx={{ fontWeight: 500 }}>{p.value}</Typography>
      ),
    },
    {
      field: 'message',
      headerName: 'Details',
      flex: 1,
      sortable: false,
      renderCell: (p) => (
        <Typography variant="body2" color="text.secondary" noWrap title={p.value}>
          {p.value || '—'}
        </Typography>
      ),
    },
    { field: 'ipAddress', headerName: 'IP Address', width: 140, align: 'right', headerAlign: 'right' },
  ];

  return (
    <Box>
      <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 3 }}>
        <Typography variant="h4" component="h1" fontWeight={700}>
          Audit Logs
        </Typography>
        <Typography variant="body2" color="text.secondary">
          {total} total entries
        </Typography>
      </Box>

      <Paper sx={{ p: 2, mb: 3, display: 'flex', gap: 2, alignItems: 'flex-end', flexWrap: 'wrap' }}>
        <FormControl size="small" sx={{ minWidth: 140 }}>
          <InputLabel id="audit-user-label">User</InputLabel>
          <Select labelId="audit-user-label" label="User" value={userFilter} onChange={(e) => setUserFilter(e.target.value)}>
            <MenuItem value="">All Users</MenuItem>
            {userOptions.map((u) => (
              <MenuItem key={u.user_id} value={u.user_id}>{maskName(u.full_name)}</MenuItem>
            ))}
          </Select>
        </FormControl>

        <FormControl size="small" sx={{ minWidth: 180 }}>
          <InputLabel id="audit-action-label">Action</InputLabel>
          <Select labelId="audit-action-label" label="Action" value={actionFilter} onChange={(e) => setActionFilter(e.target.value)}>
            <MenuItem value="">All Actions</MenuItem>
            {actionOptions.map((a) => <MenuItem key={a} value={a}>{a}</MenuItem>)}
          </Select>
        </FormControl>

        <FormControl size="small" sx={{ minWidth: 120 }}>
          <InputLabel id="audit-type-label">Type</InputLabel>
          <Select labelId="audit-type-label" label="Type" value={typeFilter} onChange={(e) => setTypeFilter(e.target.value)}>
            <MenuItem value="">All Types</MenuItem>
            {typeOptions.map((t) => (
              <MenuItem key={t} value={t}>
                <Chip
                  label={t}
                  color={TYPE_COLORS[t] || 'default'}
                  size="small"
                  sx={{ fontWeight: 600, textTransform: 'capitalize' }}
                />
              </MenuItem>
            ))}
          </Select>
        </FormControl>

        <TextField
          label="From" type="date" size="small" value={fromDate}
          onChange={(e) => setFromDate(e.target.value)}
          InputProps={{ startAdornment: <InputAdornment position="start"><CalIcon fontSize="small" /></InputAdornment> }}
          InputLabelProps={{ shrink: true }}
        />
        <TextField
          label="To" type="date" size="small" value={toDate}
          onChange={(e) => setToDate(e.target.value)}
          InputProps={{ startAdornment: <InputAdornment position="start"><CalIcon fontSize="small" /></InputAdornment> }}
          InputLabelProps={{ shrink: true }}
        />

        <Button
          variant="contained"
          startIcon={loading ? <CircularProgress size={14} color="inherit" /> : <FilterIcon />}
          size="small" sx={{ height: 40 }} onClick={handleApply} disabled={loading}
        >
          Apply
        </Button>
      </Paper>

      {error && (
        <Alert severity="error" sx={{ mb: 2 }} onClose={() => setError(null)}>{error}</Alert>
      )}

      <Paper sx={{ height: 540, width: '100%' }}>
        <DataGrid
          rows={rows}
          columns={columns}
          loading={loading}
          getRowId={(row) => row.audit_log_id}
          rowCount={total}
          paginationMode="server"
          paginationModel={paginationModel}
          onPaginationModelChange={(model) => handlePageChange(model.page)}
          pageSizeOptions={[PAGE_SIZE]}
          disableRowSelectionOnClick
          sx={{ border: 'none' }}
        />
      </Paper>
    </Box>
  );
};
