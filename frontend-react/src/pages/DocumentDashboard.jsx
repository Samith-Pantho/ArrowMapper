import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Box, Typography, Button, TextField, Paper, InputAdornment,
  Dialog, DialogTitle, DialogContent, DialogActions, Chip, Stack,
  FormControl, InputLabel, Select, MenuItem, Alert, CircularProgress,
  Popover, Skeleton, IconButton, Tooltip, Snackbar,
} from '@mui/material';
import { DataGrid } from '@mui/x-data-grid';
import {
  Search as SearchIcon,
  Add as AddIcon,
  DescriptionOutlined as DocIcon,
  FilterList as FilterListIcon,
  ContentCopy as CopyIcon,
  Download as DownloadIcon,
  DeleteOutline as DeleteIcon,
} from '@mui/icons-material';
import { useAuthStore } from '../store';
import { documentsAPI } from '../api/client';
import { maskName } from '../utils/maskName';

const STATUS_COLORS = { active: 'success', draft: 'primary', archived: 'warning' };
const STATUS_VARIANT = { active: 'filled', draft: 'outlined', archived: 'outlined' };

const FILTERS = ['All Documents', 'My Documents', 'Company Templates', 'Recent'];

export const DocumentDashboard = () => {
  const navigate = useNavigate();
  const user = useAuthStore((state) => state.user);
  const [openNewDialog, setOpenNewDialog] = useState(false);
  const [newDocName, setNewDocName] = useState('');
  const [newDocNameError, setNewDocNameError] = useState('');
  const [activeFilter, setActiveFilter] = useState('All Documents');
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [companyFilter, setCompanyFilter] = useState('');
  const [fromDate, setFromDate] = useState('');
  const [toDate, setToDate] = useState('');
  const [filterAnchor, setFilterAnchor] = useState(null);
  const [rows, setRows] = useState([]);
  const [totalRows, setTotalRows] = useState(0);
  const [page, setPage] = useState(0);
  const [pageSize, setPageSize] = useState(20);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [createLoading, setCreateLoading] = useState(false);
  const [createError, setCreateError] = useState('');
  const isInitialLoading = loading && rows.length === 0;
  const [snackbar, setSnackbar] = useState({ open: false, message: '' });
  const [deleteTarget, setDeleteTarget] = useState(null);
  const [deleting, setDeleting] = useState(false);

  const triggerJsonDownload = (data, filename) => {
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  };

  const handleCopyDocument = async (row) => {
    try {
      const res = await documentsAPI.exportDocument(row.document_id);
      await navigator.clipboard.writeText(JSON.stringify(res.data, null, 2));
      setSnackbar({ open: true, message: 'JSON copied to clipboard' });
    } catch {
      setSnackbar({ open: true, message: 'Failed to copy JSON' });
    }
  };

  const handleDownloadDocument = async (row) => {
    try {
      const res = await documentsAPI.exportDocument(row.document_id);
      triggerJsonDownload(res.data, `${row.document_name || row.document_id}.json`);
    } catch {
      setSnackbar({ open: true, message: 'Failed to download JSON' });
    }
  };

  const handleDeleteDocument = async () => {
    if (!deleteTarget) return;
    setDeleting(true);
    try {
      await documentsAPI.deleteDocument(deleteTarget.document_id);
      setRows((prev) => prev.filter((r) => r.document_id !== deleteTarget.document_id));
      setTotalRows((prev) => Math.max(0, prev - 1));
      setSnackbar({ open: true, message: `"${deleteTarget.document_name}" archived.` });
      setDeleteTarget(null);
    } catch (err) {
      setSnackbar({ open: true, message: err.response?.data?.detail || 'Failed to archive document.' });
    } finally {
      setDeleting(false);
    }
  };

  const fetchDocuments = async () => {
    setLoading(true);
    setError('');

    try {
      const response = await documentsAPI.getDocuments(
        page,
        pageSize,
        statusFilter || undefined,
        search || undefined,
        fromDate || undefined,
        toDate || undefined,
      );
      const items = response.data.items || [];
      setRows(items);
      setTotalRows(response.data.total ?? items.length);
    } catch (err) {
      console.error('Failed to load documents', err);
      setError('Unable to load documents.');
    } finally {
      setLoading(false);
    }
  };

  const handleOpenFilters = (event) => setFilterAnchor(event.currentTarget);
  const handleCloseFilters = () => setFilterAnchor(null);
  const openFilters = Boolean(filterAnchor);

  useEffect(() => {
    setPage(0);
  }, [search, statusFilter, fromDate, toDate]);

  useEffect(() => {
    fetchDocuments();
  }, [page, pageSize, statusFilter, search, fromDate, toDate]);

  const columns = [
    {
      field: 'document_name',
      headerName: 'Title',
      flex: 2,
      renderCell: (p) => {
        const typeLabel = p.row.document_type ? p.row.document_type.replace(/_/g, ' ') : null;
        return (
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
            <DocIcon sx={{ color: 'primary.main', fontSize: 18, flexShrink: 0 }} />
            <Box>
              <Typography variant="body2" fontWeight={500}>{p.value}</Typography>
              {typeLabel ? (
                <Typography variant="caption" color="text.secondary">
                  {typeLabel.charAt(0).toUpperCase() + typeLabel.slice(1)}
                </Typography>
              ) : null}
            </Box>
          </Box>
        );
      }
    },
    {
      field: 'status',
      headerName: 'Status',
      width: 120,
      renderCell: (p) => (
        <Chip
          label={p.value?.charAt(0).toUpperCase() + p.value?.slice(1)}
          color={STATUS_COLORS[p.value] || 'default'}
          size="small"
          variant={STATUS_VARIANT[p.value] || 'filled'}
          sx={{
            textTransform: 'capitalize',
            borderWidth: p.value === 'draft' || p.value === 'archived' ? 1 : undefined,
          }}
        />
      )
    },
    { field: 'current_version', headerName: 'Version', width: 90 },
    { field: 'last_modified', headerName: 'Last Modified', width: 150, valueGetter: (params) => new Date(params.value).toLocaleDateString() },
    { field: 'company_name', headerName: 'Company', flex: 1 },
    { field: 'author_name', headerName: 'Author', flex: 1, renderCell: (p) => maskName(p.value) },
    {
      field: 'actions',
      headerName: '',
      width: 110,
      sortable: false,
      disableColumnMenu: true,
      renderCell: (p) => (
        <Box sx={{ display: 'flex', gap: 0.5, alignItems: 'center' }}>
          <Tooltip title="Copy JSON">
            <IconButton
              size="small"
              onClick={(e) => { e.stopPropagation(); handleCopyDocument(p.row); }}
            >
              <CopyIcon sx={{ fontSize: 16 }} />
            </IconButton>
          </Tooltip>
          <Tooltip title="Download JSON">
            <IconButton
              size="small"
              onClick={(e) => { e.stopPropagation(); handleDownloadDocument(p.row); }}
            >
              <DownloadIcon sx={{ fontSize: 16 }} />
            </IconButton>
          </Tooltip>
          <Tooltip title="Archive document">
            <IconButton
              size="small"
              color="error"
              onClick={(e) => { e.stopPropagation(); setDeleteTarget(p.row); }}
            >
              <DeleteIcon sx={{ fontSize: 16 }} />
            </IconButton>
          </Tooltip>
        </Box>
      ),
    },
  ];

  const filtered = rows.filter((r) => {
    const matchSearch = r.document_name?.toLowerCase().includes(search.toLowerCase());

    const matchActiveFilter = activeFilter === 'All Documents'
      ? true
      : activeFilter === 'My Documents'
      ? r.author_name === user?.full_name
      : activeFilter === 'Company Templates'
      ? r.company_name === user?.company_name
      : activeFilter === 'Recent'
      ? (() => {
          const date = new Date(r.last_modified);
          const diff = Date.now() - date.getTime();
          return diff <= 1000 * 60 * 60 * 24 * 7;
        })()
      : true;

    const matchCompany = companyFilter ? r.company_name === companyFilter : true;
    const matchDateFrom = fromDate ? new Date(r.last_modified) >= new Date(fromDate) : true;
    const matchDateTo = toDate ? new Date(r.last_modified) <= new Date(toDate) : true;

    return matchSearch && matchActiveFilter && matchCompany && matchDateFrom && matchDateTo;
  });

  return (
    <Box>
      {/* Header */}
      <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', mb: 3 }}>
        <Box>
          <Typography variant="h4" component="h1" fontWeight={700}>
            Documents
          </Typography>
          <Typography variant="body2" color="text.secondary" mt={0.5}>
            Manage and organize your ontology templates and specification documents.
          </Typography>
        </Box>
        <Button
          id="new-document-btn"
          variant="contained"
          startIcon={<AddIcon />}
          onClick={() => setOpenNewDialog(true)}
          sx={{ height: 40, flexShrink: 0 }}
        >
          New Document
        </Button>
      </Box>

      {/* Search + Filter Chips */}
      <Paper sx={{ p: 2, mb: 2 }}>
        <Box sx={{ display: 'flex', gap: 1, mb: 2, flexWrap: 'wrap', alignItems: 'center' }}>
          <TextField
            id="document-search"
            fullWidth
            placeholder="Search documents by title..."
            variant="outlined"
            size="small"
            value={search}
            onChange={e => setSearch(e.target.value)}
            InputProps={{
              startAdornment: (
                <InputAdornment position="start">
                  <SearchIcon color="action" />
                </InputAdornment>
              ),
            }}
            sx={{ minWidth: 260, flex: 1 }}
          />
          <Button
            variant="outlined"
            size="small"
            startIcon={<FilterListIcon />}
            onClick={handleOpenFilters}
            sx={{ height: 40 }}
          >
            Filters
          </Button>
          <Popover
            id="document-filter-popover"
            open={openFilters}
            anchorEl={filterAnchor}
            onClose={handleCloseFilters}
            anchorOrigin={{ vertical: 'bottom', horizontal: 'left' }}
            transformOrigin={{ vertical: 'top', horizontal: 'left' }}
            PaperProps={{ sx: { p: 2, width: 320 } }}
          >
            <Stack spacing={2}>
              <FormControl size="small" fullWidth>
                <InputLabel id="status-filter-label">Status</InputLabel>
                <Select
                  labelId="status-filter-label"
                  id="status-filter"
                  value={statusFilter}
                  label="Status"
                  onChange={(e) => setStatusFilter(e.target.value)}
                >
                  <MenuItem value="">All Statuses</MenuItem>
                  {[...new Set(rows.map((r) => r.status || ''))].filter(Boolean).map((status) => (
                    <MenuItem key={status} value={status}>{status.charAt(0).toUpperCase() + status.slice(1)}</MenuItem>
                  ))}
                </Select>
              </FormControl>

              <FormControl size="small" fullWidth>
                <InputLabel id="company-filter-label">Company</InputLabel>
                <Select
                  labelId="company-filter-label"
                  id="company-filter"
                  value={companyFilter}
                  label="Company"
                  onChange={(e) => setCompanyFilter(e.target.value)}
                >
                  <MenuItem value="">All Companies</MenuItem>
                  {[...new Set(rows.map((r) => r.company_name || ''))].filter(Boolean).map((company) => (
                    <MenuItem key={company} value={company}>{company}</MenuItem>
                  ))}
                </Select>
              </FormControl>

              <TextField
                id="from-date"
                label="From"
                type="date"
                size="small"
                value={fromDate}
                onChange={(e) => setFromDate(e.target.value)}
                InputLabelProps={{ shrink: true }}
                fullWidth
              />
              <TextField
                id="to-date"
                label="To"
                type="date"
                size="small"
                value={toDate}
                onChange={(e) => setToDate(e.target.value)}
                InputLabelProps={{ shrink: true }}
                fullWidth
              />

              <Box sx={{ display: 'flex', justifyContent: 'space-between', gap: 1 }}>
                <Button
                  variant="outlined"
                  size="small"
                  onClick={() => {
                    setStatusFilter('');
                    setCompanyFilter('');
                    setFromDate('');
                    setToDate('');
                    setSearch('');
                    setActiveFilter('All Documents');
                    handleCloseFilters();
                  }}
                  sx={{ flex: 1 }}
                >
                  Clear
                </Button>
                <Button
                  variant="contained"
                  size="small"
                  onClick={handleCloseFilters}
                  sx={{ flex: 1 }}
                >
                  Apply
                </Button>
              </Box>
            </Stack>
          </Popover>
        </Box>
        <Stack direction="row" spacing={1} flexWrap="wrap">
          {FILTERS.map((f) => (
            <Chip
              key={f}
              label={f}
              onClick={() => setActiveFilter(f)}
              color={activeFilter === f ? 'primary' : 'default'}
              variant={activeFilter === f ? 'filled' : 'outlined'}
              size="small"
              clickable
            />
          ))}
        </Stack>
      </Paper>

      {error && (
        <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert>
      )}

      {filtered.length === 0 && !loading ? (
        <Paper sx={{ p: 6, textAlign: 'center', bgcolor: 'grey.50', mb: 2 }}>
          <Typography variant="h6" mb={1}>No documents found</Typography>
          <Typography variant="body2" color="text.secondary">
            Try adjusting your filters or create a new document to get started.
          </Typography>
        </Paper>
      ) : (
        <>
          <Paper sx={{ height: 480, width: '100%', position: 'relative' }}>
            {isInitialLoading ? (
              <Box sx={{ p: 2 }}>
                <Skeleton variant="rectangular" height={42} sx={{ mb: 2 }} />
                <Skeleton variant="rectangular" height={420} />
              </Box>
            ) : (
              <DataGrid
                rows={filtered}
                columns={columns}
                getRowId={(row) => row.document_id}
                rowCount={totalRows}
                paginationMode="server"
                paginationModel={{ page, pageSize }}
                onPaginationModelChange={(model) => {
                  setPage(model.page);
                  setPageSize(model.pageSize);
                }}
                loading={loading}
                pageSizeOptions={[20, 50]}
                disableRowSelectionOnClick
                onRowClick={(params) => navigate(`/documents/${params.id}`)}
                sx={{
                  border: 'none',
                  '& .MuiDataGrid-row:hover': { cursor: 'pointer', bgcolor: 'primary.50' },
                  '& .MuiDataGrid-columnHeaders': { bgcolor: 'grey.50' },
                }}
              />
            )}
          </Paper>

          <Typography variant="caption" color="text.secondary" sx={{ mt: 1, display: 'block' }}>
            {totalRows === 0 ? (
              'Showing 0 documents'
            ) : (
              `Showing ${page * pageSize + 1}–${Math.min((page + 1) * pageSize, totalRows)} of ${totalRows} documents`
            )}
          </Typography>
        </>
      )}

      <Snackbar
        open={snackbar.open}
        autoHideDuration={3000}
        onClose={() => setSnackbar((s) => ({ ...s, open: false }))}
        message={snackbar.message}
        anchorOrigin={{ vertical: 'bottom', horizontal: 'center' }}
      />

      {/* New Document Dialog */}
      <Dialog open={openNewDialog} onClose={() => setOpenNewDialog(false)} maxWidth="sm" fullWidth>
        <DialogTitle>Create New Document</DialogTitle>
        <DialogContent>
          {createError && !newDocNameError && (
            <Alert severity="error" sx={{ mb: 2 }}>{createError}</Alert>
          )}
          <TextField
            id="new-doc-title"
            autoFocus
            margin="dense"
            label="Document Title"
            fullWidth
            variant="outlined"
            value={newDocName}
            onChange={(e) => {
              setNewDocName(e.target.value);
              setNewDocNameError('');
              setCreateError('');
            }}
            placeholder="e.g. Centrifugal Pump Spec Template"
            error={Boolean(newDocNameError)}
            helperText={newDocNameError || 'Enter a unique document title.'}
          />
        </DialogContent>
        <DialogActions>
          <Button
            onClick={() => {
              setOpenNewDialog(false);
              setNewDocName('');
              setNewDocNameError('');
              setCreateError('');
            }}
          >
            Cancel
          </Button>
          <Button
            onClick={async () => {
              setCreateError('');
              setNewDocNameError('');
              if (!newDocName.trim()) {
                setNewDocNameError('Document title is required.');
                return;
              }

              setCreateLoading(true);
              try {
                const response = await documentsAPI.createDocument({ document_name: newDocName });
                setOpenNewDialog(false);
                setNewDocName('');
                setNewDocNameError('');
                navigate(`/documents/${response.data.document_id}`);
              } catch (err) {
                const statusCode = err.response?.status;
                const detail = err.response?.data?.detail;
                if (statusCode === 409 && detail?.includes('already exists')) {
                  setNewDocNameError('A document with this name already exists.');
                } else {
                  setCreateError(detail || 'Failed to create document.');
                }
              } finally {
                setCreateLoading(false);
              }
            }}
            variant="contained"
            disabled={!newDocName.trim() || createLoading}
          >
            {createLoading ? <CircularProgress size={20} color="inherit" /> : 'Create'}
          </Button>
        </DialogActions>
      </Dialog>

      {/* Delete/Archive Confirm Dialog */}
      <Dialog open={!!deleteTarget} onClose={() => !deleting && setDeleteTarget(null)} maxWidth="xs" fullWidth>
        <DialogTitle>Archive Document</DialogTitle>
        <DialogContent>
          <Typography>
            Are you sure you want to archive <strong>{deleteTarget?.document_name}</strong>? It will be removed
            from the active documents list.
          </Typography>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setDeleteTarget(null)} disabled={deleting}>
            Cancel
          </Button>
          <Button
            variant="contained"
            color="error"
            onClick={handleDeleteDocument}
            disabled={deleting}
            startIcon={deleting ? <CircularProgress size={16} /> : null}
          >
            Archive
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
};
