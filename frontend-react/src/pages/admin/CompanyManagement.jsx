import React, { useState, useEffect, useCallback } from 'react';
import {
  Box, Typography, Paper, Button, IconButton, Tooltip,
  Dialog, DialogTitle, DialogContent, DialogActions, TextField,
  CircularProgress, Alert,
} from '@mui/material';
import { DataGrid } from '@mui/x-data-grid';
import {
  Add as AddIcon,
  Edit as EditIcon,
  Delete as DeleteIcon,
  OpenInNew as LinkIcon,
  Refresh as RefreshIcon,
  InfoOutlined as InfoIcon,
} from '@mui/icons-material';
import toast from 'react-hot-toast';
import { companiesAPI } from '../../api/client';

const EMPTY_FORM = { company_name: '', contact_email: '', contact_phone: '' };

export const CompanyManagement = () => {
  const [rows, setRows] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  // Register / Edit dialog
  const [dialog, setDialog] = useState({ open: false, mode: 'register', data: null });
  const [form, setForm] = useState(EMPTY_FORM);
  const [saving, setSaving] = useState(false);
  const [formError, setFormError] = useState(null);

  // Delete confirm dialog
  const [deleteTarget, setDeleteTarget] = useState(null);
  const [deleting, setDeleting] = useState(false);

  // Detail dialog
  const [detailTarget, setDetailTarget] = useState(null);
  const [detailData, setDetailData] = useState(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [detailError, setDetailError] = useState(null);

  const loadCompanies = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await companiesAPI.getCompanies();
      setRows(
        (res.data || []).map((c) => ({
          id: c.company_id,
          companyId: c.company_id,
          companyName: c.company_name,
          contactEmail: c.contact_email || '',
          contactPhone: c.contact_phone || '',
          status: c.status,
        }))
      );
    } catch (e) {
      setError('Failed to load companies.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { loadCompanies(); }, [loadCompanies]);

  // Open register dialog
  const openRegister = () => {
    setForm(EMPTY_FORM);
    setFormError(null);
    setDialog({ open: true, mode: 'register', data: null });
  };

  // Open edit dialog
  const openEdit = (row) => {
    setForm({
      company_name: row.companyName,
      contact_email: row.contactEmail,
      contact_phone: row.contactPhone,
    });
    setFormError(null);
    setDialog({ open: true, mode: 'edit', data: row });
  };

  const closeDialog = () => {
    if (saving) return;
    setDialog({ open: false, mode: 'register', data: null });
    setFormError(null);
  };

  const handleFormChange = (field) => (e) => setForm((f) => ({ ...f, [field]: e.target.value }));

  const handleSave = async () => {
    if (!form.company_name.trim()) {
      setFormError('Company name is required.');
      return;
    }
    setSaving(true);
    setFormError(null);
    try {
      if (dialog.mode === 'register') {
        const res = await companiesAPI.createCompany({
          company_name: form.company_name.trim(),
          contact_email: form.contact_email || null,
          contact_phone: form.contact_phone || null,
        });
        const c = res.data;
        setRows((prev) => [
          ...prev,
          {
            id: c.company_id,
            companyId: c.company_id,
            companyName: c.company_name,
            contactEmail: c.contact_email || '',
            contactPhone: c.contact_phone || '',
            status: c.status,
          },
        ]);
        toast.success('Company registered successfully.');
      } else {
        const res = await companiesAPI.updateCompany(dialog.data.companyId, {
          company_name: form.company_name.trim(),
          contact_email: form.contact_email || null,
          contact_phone: form.contact_phone || null,
        });
        const c = res.data;
        setRows((prev) =>
          prev.map((r) =>
            r.companyId === c.company_id
              ? { ...r, companyName: c.company_name, contactEmail: c.contact_email || '', contactPhone: c.contact_phone || '' }
              : r
          )
        );
        toast.success('Company updated successfully.');
      }
      closeDialog();
    } catch (e) {
      setFormError(e.response?.data?.detail || 'Failed to save. Please try again.');
    } finally {
      setSaving(false);
    }
  };

  const openDetail = (row) => {
    setDetailTarget(row);
    setDetailData(null);
    setDetailError(null);
    setDetailLoading(true);
    companiesAPI.getCompany(row.companyId)
      .then((res) => setDetailData(res.data))
      .catch((e) => setDetailError(e.response?.data?.detail || 'Failed to load company details.'))
      .finally(() => setDetailLoading(false));
  };

  const closeDetail = () => {
    setDetailTarget(null);
    setDetailData(null);
    setDetailError(null);
  };

  const handleDelete = async () => {
    if (!deleteTarget) return;
    setDeleting(true);
    try {
      await companiesAPI.deleteCompany(deleteTarget.companyId);
      setRows((prev) => prev.filter((r) => r.companyId !== deleteTarget.companyId));
      toast.success(`"${deleteTarget.companyName}" deleted.`);
      setDeleteTarget(null);
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Failed to delete company.');
    } finally {
      setDeleting(false);
    }
  };

  const columns = [
    {
      field: 'companyName',
      headerName: 'Company Name',
      flex: 1,
      renderCell: (p) => (
        <Box
          component="button"
          type="button"
          onClick={() => openDetail(p.row)}
          sx={{
            all: 'unset', cursor: 'pointer', fontWeight: 700, color: 'text.primary',
            '&:hover': { color: 'primary.main', textDecoration: 'underline' },
          }}
        >
          {p.value}
        </Box>
      ),
    },
    {
      field: 'contactEmail',
      headerName: 'Contact Email',
      flex: 1,
      renderCell: (p) =>
        p.value ? (
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5, color: 'primary.main' }}>
            {p.value}
            <LinkIcon sx={{ fontSize: 14 }} />
          </Box>
        ) : (
          <Typography variant="body2" color="text.disabled">—</Typography>
        ),
    },
    {
      field: 'contactPhone',
      headerName: 'Phone',
      width: 160,
      renderCell: (p) =>
        p.value || <Typography variant="body2" color="text.disabled">—</Typography>,
    },
    {
      field: 'actions',
      headerName: 'Actions',
      width: 130,
      sortable: false,
      renderCell: (params) => (
        <Box sx={{ display: 'flex', gap: 0.5 }}>
          <Tooltip title="View details">
            <IconButton size="small" onClick={() => openDetail(params.row)}>
              <InfoIcon fontSize="small" />
            </IconButton>
          </Tooltip>
          <Tooltip title="Edit">
            <IconButton size="small" onClick={() => openEdit(params.row)}>
              <EditIcon fontSize="small" />
            </IconButton>
          </Tooltip>
          <Tooltip title="Delete">
            <IconButton size="small" color="error" onClick={() => setDeleteTarget(params.row)}>
              <DeleteIcon fontSize="small" />
            </IconButton>
          </Tooltip>
        </Box>
      ),
    },
  ];

  return (
    <Box>
      <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', mb: 3 }}>
        <Box>
          <Typography variant="h4" component="h1" fontWeight={700}>
            Company Management
          </Typography>
          <Typography variant="body2" color="text.secondary" mt={0.5}>
            Administer registered partner companies and their access credentials.
          </Typography>
        </Box>
        <Box sx={{ display: 'flex', gap: 1 }}>
          <Tooltip title="Refresh">
            <IconButton onClick={loadCompanies} disabled={loading}>
              <RefreshIcon />
            </IconButton>
          </Tooltip>
          <Button variant="contained" startIcon={<AddIcon />} onClick={openRegister}>
            Register company
          </Button>
        </Box>
      </Box>

      {error && (
        <Alert severity="error" sx={{ mb: 2 }} onClose={() => setError(null)}>
          {error}
        </Alert>
      )}

      <Paper sx={{ width: '100%', height: 480 }}>
        <DataGrid
          rows={rows}
          columns={columns}
          loading={loading}
          initialState={{ pagination: { paginationModel: { page: 0, pageSize: 10 } } }}
          pageSizeOptions={[10, 25]}
          disableRowSelectionOnClick
          sx={{ border: 'none' }}
        />
      </Paper>

      {/* Register / Edit Dialog */}
      <Dialog open={dialog.open} onClose={closeDialog} maxWidth="sm" fullWidth>
        <DialogTitle>
          {dialog.mode === 'register' ? 'Register New Company' : 'Edit Company'}
        </DialogTitle>
        <DialogContent>
          {formError && (
            <Alert severity="error" sx={{ mb: 1 }}>
              {formError}
            </Alert>
          )}
          <TextField
            autoFocus
            margin="dense"
            label="Company Name *"
            fullWidth
            variant="outlined"
            value={form.company_name}
            onChange={handleFormChange('company_name')}
            disabled={saving}
          />
          <TextField
            margin="dense"
            label="Contact Email"
            type="email"
            fullWidth
            variant="outlined"
            value={form.contact_email}
            onChange={handleFormChange('contact_email')}
            disabled={saving}
          />
          <TextField
            margin="dense"
            label="Contact Phone"
            fullWidth
            variant="outlined"
            value={form.contact_phone}
            onChange={handleFormChange('contact_phone')}
            disabled={saving}
          />
        </DialogContent>
        <DialogActions>
          <Button onClick={closeDialog} disabled={saving}>
            Cancel
          </Button>
          <Button
            variant="contained"
            onClick={handleSave}
            disabled={saving}
            startIcon={saving ? <CircularProgress size={16} /> : null}
          >
            {dialog.mode === 'register' ? 'Register' : 'Save'}
          </Button>
        </DialogActions>
      </Dialog>

      {/* Delete Confirm Dialog */}
      <Dialog open={!!deleteTarget} onClose={() => !deleting && setDeleteTarget(null)} maxWidth="xs" fullWidth>
        <DialogTitle>Delete Company</DialogTitle>
        <DialogContent>
          <Typography>
            Are you sure you want to delete <strong>{deleteTarget?.companyName}</strong>? The company will be
            deactivated and hidden from all lists.
          </Typography>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setDeleteTarget(null)} disabled={deleting}>
            Cancel
          </Button>
          <Button
            variant="contained"
            color="error"
            onClick={handleDelete}
            disabled={deleting}
            startIcon={deleting ? <CircularProgress size={16} /> : null}
          >
            Delete
          </Button>
        </DialogActions>
      </Dialog>

      {/* Company Detail Dialog */}
      <Dialog open={!!detailTarget} onClose={closeDetail} maxWidth="sm" fullWidth>
        <DialogTitle>Company Details</DialogTitle>
        <DialogContent>
          {detailLoading ? (
            <Box sx={{ display: 'flex', justifyContent: 'center', py: 3 }}>
              <CircularProgress size={28} />
            </Box>
          ) : detailError ? (
            <Alert severity="error">{detailError}</Alert>
          ) : detailData ? (
            <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1.5, mt: 1 }}>
              <Box>
                <Typography variant="caption" color="text.secondary">Company Name</Typography>
                <Typography variant="body1" fontWeight={600}>{detailData.company_name}</Typography>
              </Box>
              <Box>
                <Typography variant="caption" color="text.secondary">Contact Email</Typography>
                <Typography variant="body1">{detailData.contact_email || '—'}</Typography>
              </Box>
              <Box>
                <Typography variant="caption" color="text.secondary">Contact Phone</Typography>
                <Typography variant="body1">{detailData.contact_phone || '—'}</Typography>
              </Box>
              <Box>
                <Typography variant="caption" color="text.secondary">Status</Typography>
                <Typography variant="body1" sx={{ textTransform: 'capitalize' }}>{detailData.status || '—'}</Typography>
              </Box>
              <Box>
                <Typography variant="caption" color="text.secondary">Registered On</Typography>
                <Typography variant="body1">
                  {detailData.created_at ? new Date(detailData.created_at).toLocaleString() : '—'}
                </Typography>
              </Box>
            </Box>
          ) : null}
        </DialogContent>
        <DialogActions>
          <Button onClick={closeDetail}>Close</Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
};
