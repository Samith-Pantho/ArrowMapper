import React, { useEffect, useState, useCallback } from 'react';
import {
  Box, Typography, Paper, Button, TextField, Checkbox,
  Chip, Divider, Skeleton, Collapse, InputAdornment, IconButton, Tooltip,
  Dialog, DialogTitle, DialogContent, DialogActions, Alert,
  ListItemButton, ListItemText, CircularProgress,
  Table, TableBody, TableCell, TableContainer, TableHead, TableRow,
  Link as MuiLink,
} from '@mui/material';
import { DataGrid } from '@mui/x-data-grid';
import {
  SearchOutlined as SearchIcon,
  ExpandMore as ExpandMoreIcon,
  ChevronRight as ChevronRightIcon,
  ChevronRightOutlined as PanelOpenIcon,
  ChevronLeftOutlined as PanelCloseIcon,
  Delete as DeleteIcon,
  Download as DownloadIcon,
  CheckCircleOutline as MappedIcon,
  AutorenewOutlined as AutoSaveIcon,
  History as HistoryIcon,
} from '@mui/icons-material';
import toast from 'react-hot-toast';
import { ontologyAPI } from '../../api/client';
import { maskName } from '../../utils/maskName';

const STORAGE_KEY = 'arrowmapper_ontology_builder';
const AUTOSAVE_MS = 30000;

const PcaLink = ({ uri }) => {
  if (!uri) return <span style={{ color: '#bbb' }}>—</span>;
  const id = uri.split('/').pop();
  return (
    <MuiLink
      href={uri}
      target="_blank"
      rel="noopener noreferrer"
      onClick={(e) => e.stopPropagation()}
      sx={{ fontFamily: 'monospace', fontSize: '0.72rem', whiteSpace: 'nowrap' }}
    >
      {id}
    </MuiLink>
  );
};

const MappedClassRow = ({ mapping, expanded, onToggle, onRemove }) => {
  const [expandedQualities, setExpandedQualities] = useState({});
  const [expandedActivities, setExpandedActivities] = useState({});

  const toggleQ = (uri) => setExpandedQualities((p) => ({ ...p, [uri]: !p[uri] }));
  const toggleA = (uri) => setExpandedActivities((p) => ({ ...p, [uri]: !p[uri] }));

  return (
    <Box>
      <Box display="flex" alignItems="center" px={1.5} py={0.75}>
        <IconButton size="small" onClick={onToggle} sx={{ mr: 0.5, flexShrink: 0 }}>
          {expanded ? <ExpandMoreIcon fontSize="small" /> : <ChevronRightIcon fontSize="small" />}
        </IconButton>
        <Typography variant="body2" fontWeight={600} sx={{ flex: 1, overflow: 'hidden', textOverflow: 'ellipsis' }} noWrap>
          {mapping.classLabel}
        </Typography>
        <Chip size="small" label={`Q:${mapping.qualities.length}`} color="primary" variant="outlined"
          sx={{ mr: 0.5, fontSize: '0.65rem', height: 18 }} />
        <Chip size="small" label={`A:${mapping.activities.length}`} color="secondary" variant="outlined"
          sx={{ mr: 0.5, fontSize: '0.65rem', height: 18 }} />
        <IconButton size="small" color="error" onClick={() => onRemove(mapping.classUri)}>
          <DeleteIcon fontSize="small" />
        </IconButton>
      </Box>

      <Collapse in={expanded} unmountOnExit>
        <Box px={2} pb={1.5}>
          {mapping.qualities.length > 0 && (
            <Box mb={1}>
              <Typography variant="caption" color="text.secondary" fontWeight={700} display="block" mb={0.25}>
                QUALITIES ({mapping.qualities.length})
              </Typography>
              {mapping.qualities.map((q) => (
                <Box key={q.uri}>
                  <Box display="flex" alignItems="center">
                    <IconButton size="small" onClick={() => toggleQ(q.uri)} sx={{ p: 0.25, mr: 0.5 }}>
                      {expandedQualities[q.uri]
                        ? <ExpandMoreIcon sx={{ fontSize: 13 }} />
                        : <ChevronRightIcon sx={{ fontSize: 13 }} />}
                    </IconButton>
                    <Typography variant="caption" color="text.primary">{q.label}</Typography>
                  </Box>
                  <Collapse in={!!expandedQualities[q.uri]} unmountOnExit>
                    <Box pl={4} py={0.5} display="flex" gap={2} flexWrap="wrap">
                      {q.symbol && (
                        <Box><Typography variant="caption" color="text.secondary">Symbol: </Typography>
                          <Typography variant="caption" sx={{ fontFamily: 'monospace' }}>{q.symbol}</Typography></Box>
                      )}
                      <Box><Typography variant="caption" color="text.secondary">Quality ID: </Typography>
                        <PcaLink uri={q.uri} /></Box>
                      {q.uomLabel && (
                        <Box><Typography variant="caption" color="text.secondary">UOM: </Typography>
                          <Typography variant="caption">{q.uomLabel}</Typography></Box>
                      )}
                      {q.uomSymbol && (
                        <Box><Typography variant="caption" color="text.secondary">UOM Symbol: </Typography>
                          <Typography variant="caption" sx={{ fontFamily: 'monospace' }}>{q.uomSymbol}</Typography></Box>
                      )}
                      {q.uom && (
                        <Box><Typography variant="caption" color="text.secondary">UOM ID: </Typography>
                          <PcaLink uri={q.uom} /></Box>
                      )}
                    </Box>
                  </Collapse>
                </Box>
              ))}
            </Box>
          )}

          {mapping.activities.length > 0 && (
            <Box>
              <Typography variant="caption" color="text.secondary" fontWeight={700} display="block" mb={0.25}>
                ACTIVITIES ({mapping.activities.length})
              </Typography>
              {mapping.activities.map((a) => (
                <Box key={a.uri}>
                  <Box display="flex" alignItems="center">
                    <IconButton size="small" onClick={() => toggleA(a.uri)} sx={{ p: 0.25, mr: 0.5 }}>
                      {expandedActivities[a.uri]
                        ? <ExpandMoreIcon sx={{ fontSize: 13 }} />
                        : <ChevronRightIcon sx={{ fontSize: 13 }} />}
                    </IconButton>
                    <Typography variant="caption" color="text.primary">{a.label}</Typography>
                  </Box>
                  <Collapse in={!!expandedActivities[a.uri]} unmountOnExit>
                    <Box pl={4} py={0.5}>
                      <Typography variant="caption" color="text.secondary">Activity ID: </Typography>
                      <PcaLink uri={a.uri} />
                    </Box>
                  </Collapse>
                </Box>
              ))}
            </Box>
          )}

          {mapping.qualities.length === 0 && mapping.activities.length === 0 && (
            <Typography variant="caption" color="text.disabled">No properties mapped.</Typography>
          )}
        </Box>
      </Collapse>
      <Divider />
    </Box>
  );
};

const GenerateDialog = ({ open, onClose, mappedClasses, onSuccess }) => {
  const [ontologyName, setOntologyName] = useState('');
  const [processing, setProcessing] = useState(false);
  const [result, setResult] = useState(null); // { file_id, file_name, message } | null
  const [error, setError] = useState(null);

  const handleClose = () => {
    const wasSuccessful = !!result;
    setOntologyName('');
    setResult(null);
    setError(null);
    onClose();
    if (wasSuccessful) onSuccess?.();
  };

  const handleProcess = async () => {
    if (!ontologyName.trim()) return;
    setProcessing(true);
    setError(null);
    try {
      const res = await ontologyAPI.generateOntology({ name: ontologyName.trim(), mapped_classes: mappedClasses });
      setResult(res.data);
    } catch (err) {
      setError(err?.response?.data?.detail || 'Failed to generate ontology file.');
    } finally {
      setProcessing(false);
    }
  };

  const handleDownload = async () => {
    if (!result?.file_id) return;
    try {
      const res = await ontologyAPI.downloadOntologyFile(result.file_id);
      const blob = new Blob([res.data], { type: 'text/turtle' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = result.file_name;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
      toast.success('Ontology file downloaded.');
    } catch {
      toast.error('Download failed.');
    }
  };

  return (
    <Dialog open={open} onClose={handleClose} maxWidth="sm" fullWidth>
      <DialogTitle>Generate Ontology File</DialogTitle>
      <DialogContent>
        {!result ? (
          <>
            <Typography variant="body2" color="text.secondary" mb={2}>
              Enter a name for this ontology. The file will be saved on the server and you will get a download link.
              It includes <strong>{mappedClasses.length}</strong> class mapping{mappedClasses.length !== 1 ? 's' : ''}.
            </Typography>
            <TextField
              autoFocus
              fullWidth
              size="small"
              label="Ontology Name"
              placeholder="e.g. equipment_ontology_v1"
              value={ontologyName}
              onChange={(e) => setOntologyName(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && !processing && handleProcess()}
              disabled={processing}
            />
            {error && <Alert severity="error" sx={{ mt: 1.5 }}>{error}</Alert>}
          </>
        ) : (
          <>
            <Alert severity="success" sx={{ mb: 2 }}>{result.message}</Alert>
            <Typography variant="body2" color="text.secondary">
              File saved as <strong>{result.file_name}</strong>. Click below to download it to your machine.
            </Typography>
          </>
        )}
      </DialogContent>
      <DialogActions>
        <Button onClick={handleClose} disabled={processing}>
          {result ? 'Close' : 'Cancel'}
        </Button>
        {!result ? (
          <Button
            variant="contained"
            disabled={!ontologyName.trim() || processing}
            onClick={handleProcess}
            startIcon={processing ? <CircularProgress size={16} color="inherit" /> : null}
          >
            {processing ? 'Processing…' : 'Process'}
          </Button>
        ) : (
          <Button variant="contained" startIcon={<DownloadIcon />} onClick={handleDownload}>
            Download .ttl
          </Button>
        )}
      </DialogActions>
    </Dialog>
  );
};

const SectionAccordionHeader = ({ title, count, isActive, onActivate, search, onSearchChange, onSelectAll, onSelectNone }) => (
  <Box
    sx={{
      flexShrink: 0,
      display: 'flex',
      alignItems: 'center',
      gap: 1,
      px: 2,
      py: 0.75,
      borderBottom: '1px solid',
      borderColor: 'divider',
      bgcolor: 'grey.50',
      cursor: 'pointer',
      userSelect: 'none',
      '&:hover': { bgcolor: 'grey.100' },
    }}
    onClick={onActivate}
  >
    <IconButton size="small" sx={{ p: 0, pointerEvents: 'none' }}>
      {isActive ? <ExpandMoreIcon fontSize="small" /> : <ChevronRightIcon fontSize="small" />}
    </IconButton>
    <Typography variant="subtitle2" fontWeight={700} sx={{ flexShrink: 0 }}>{title}</Typography>
    <Chip size="small" label={count} sx={{ height: 18, fontSize: '0.65rem', flexShrink: 0 }} />
    <TextField
      size="small"
      placeholder={`Search ${title.toLowerCase()}...`}
      value={search}
      onChange={(e) => onSearchChange(e.target.value)}
      onClick={(e) => e.stopPropagation()}
      sx={{ flex: 1, minWidth: 0 }}
      InputProps={{
        startAdornment: (
          <InputAdornment position="start"><SearchIcon sx={{ fontSize: 16 }} /></InputAdornment>
        ),
      }}
    />
    <Box display="flex" gap={0.5} onClick={(e) => e.stopPropagation()}>
      <Button size="small" variant="text" sx={{ fontSize: '0.7rem', py: 0, minWidth: 0 }} onClick={onSelectAll}>All</Button>
      <Button size="small" variant="text" sx={{ fontSize: '0.7rem', py: 0, minWidth: 0 }} onClick={onSelectNone}>None</Button>
    </Box>
  </Box>
);

const cellSx = { fontSize: '0.8rem', py: 0.5 };
const headSx = { fontWeight: 700, fontSize: '0.75rem', py: 0.5, bgcolor: 'grey.50' };

const QualityTable = ({ items, checkedSet, onToggle, graphDbMappedSet = new Set() }) => (
  <TableContainer>
    <Table size="small" stickyHeader>
        <TableHead>
          <TableRow>
            <TableCell padding="checkbox" sx={{ ...headSx, width: 32 }} />
            <TableCell sx={headSx}>Label</TableCell>
            <TableCell sx={headSx}>Symbol</TableCell>
            <TableCell sx={headSx}>Quality ID</TableCell>
            <TableCell sx={headSx}>UOM</TableCell>
            <TableCell sx={headSx}>UOM Symbol</TableCell>
            <TableCell sx={headSx}>UOM ID</TableCell>
          </TableRow>
        </TableHead>
        <TableBody>
          {items.length === 0 ? (
            <TableRow>
              <TableCell colSpan={7} align="center" sx={{ color: 'text.secondary', py: 2 }}>No qualities found.</TableCell>
            </TableRow>
          ) : items.map((item) => {
            const isChecked = checkedSet.has(item.quality);
            const isDbMapped = graphDbMappedSet.has(item.quality);
            return (
              <TableRow
                key={item.quality}
                selected={isChecked}
                hover
                onClick={() => onToggle(item.quality, !isChecked)}
                sx={{
                  cursor: 'pointer',
                  ...(isDbMapped ? {
                    bgcolor: 'rgba(76,175,80,0.09)',
                    '&.Mui-selected': { bgcolor: 'rgba(76,175,80,0.20) !important' },
                    '&.Mui-selected:hover': { bgcolor: 'rgba(76,175,80,0.26) !important' },
                  } : {}),
                }}
              >
                <TableCell padding="checkbox">
                  <Checkbox size="small" checked={isChecked} onChange={() => {}} onClick={(e) => e.stopPropagation()} />
                </TableCell>
                <TableCell sx={cellSx}>{item.label}</TableCell>
                <TableCell sx={{ ...cellSx, fontFamily: 'monospace' }}>{item.symbol || '—'}</TableCell>
                <TableCell sx={cellSx}><PcaLink uri={item.quality} /></TableCell>
                <TableCell sx={cellSx}>{item.uomLabel || '—'}</TableCell>
                <TableCell sx={{ ...cellSx, fontFamily: 'monospace' }}>{item.uomSymbol || '—'}</TableCell>
                <TableCell sx={cellSx}><PcaLink uri={item.uom} /></TableCell>
              </TableRow>
            );
          })}
        </TableBody>
    </Table>
  </TableContainer>
);

const ActivityTable = ({ items, checkedSet, onToggle, graphDbMappedSet = new Set() }) => (
  <TableContainer>
    <Table size="small" stickyHeader>
        <TableHead>
          <TableRow>
            <TableCell padding="checkbox" sx={{ ...headSx, width: 32 }} />
            <TableCell sx={headSx}>Label</TableCell>
            <TableCell sx={headSx}>Activity ID</TableCell>
          </TableRow>
        </TableHead>
        <TableBody>
          {items.length === 0 ? (
            <TableRow>
              <TableCell colSpan={3} align="center" sx={{ color: 'text.secondary', py: 2 }}>No activities found.</TableCell>
            </TableRow>
          ) : items.map((item) => {
            const isChecked = checkedSet.has(item.activity);
            const isDbMapped = graphDbMappedSet.has(item.activity);
            return (
              <TableRow
                key={item.activity}
                selected={isChecked}
                hover
                onClick={() => onToggle(item.activity, !isChecked)}
                sx={{
                  cursor: 'pointer',
                  ...(isDbMapped ? {
                    bgcolor: 'rgba(76,175,80,0.09)',
                    '&.Mui-selected': { bgcolor: 'rgba(76,175,80,0.20) !important' },
                    '&.Mui-selected:hover': { bgcolor: 'rgba(76,175,80,0.26) !important' },
                  } : {}),
                }}
              >
                <TableCell padding="checkbox">
                  <Checkbox size="small" checked={isChecked} onChange={() => {}} onClick={(e) => e.stopPropagation()} />
                </TableCell>
                <TableCell sx={cellSx}>{item.label}</TableCell>
                <TableCell sx={cellSx}><PcaLink uri={item.activity} /></TableCell>
              </TableRow>
            );
          })}
        </TableBody>
    </Table>
  </TableContainer>
);

const FILE_PAGE_SIZE = 10;

const PreviousOntologiesDialog = ({ open, onClose }) => {
  const [rows, setRows] = useState([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(0);
  const [loading, setLoading] = useState(false);
  const [downloading, setDownloading] = useState(null);

  const fetchFiles = useCallback(async (p) => {
    setLoading(true);
    try {
      const res = await ontologyAPI.listFiles(p * FILE_PAGE_SIZE, FILE_PAGE_SIZE);
      setRows(res.data.files || []);
      setTotal(res.data.total || 0);
    } catch {
      toast.error('Failed to load ontology files.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (open) {
      setPage(0);
      fetchFiles(0);
    }
  }, [open, fetchFiles]);

  const handleDownload = async (fileId, fileName) => {
    setDownloading(fileId);
    try {
      const res = await ontologyAPI.downloadOntologyFile(fileId);
      const url = URL.createObjectURL(new Blob([res.data], { type: 'text/turtle' }));
      const a = document.createElement('a');
      a.href = url;
      a.download = fileName;
      a.click();
      URL.revokeObjectURL(url);
    } catch {
      toast.error('Download failed.');
    } finally {
      setDownloading(null);
    }
  };

  const columns = [
    {
      field: 'file_name',
      headerName: 'File Name',
      flex: 1,
      renderCell: (p) => (
        <Typography variant="body2" sx={{ fontFamily: 'monospace', fontSize: '0.75rem' }}>
          {p.value}
        </Typography>
      ),
    },
    {
      field: 'created_by_name',
      headerName: 'Created By',
      width: 150,
      renderCell: (p) => maskName(p.value),
    },
    {
      field: 'created_at',
      headerName: 'Created',
      width: 170,
      renderCell: (p) => p.value ? new Date(p.value).toLocaleString() : '—',
    },
    {
      field: 'actions',
      headerName: '',
      width: 120,
      sortable: false,
      renderCell: (p) => (
        <Button
          size="small"
          variant="outlined"
          startIcon={
            downloading === p.row.file_id
              ? <CircularProgress size={12} />
              : <DownloadIcon fontSize="small" />
          }
          disabled={downloading === p.row.file_id}
          onClick={() => handleDownload(p.row.file_id, p.row.file_name)}
        >
          Download
        </Button>
      ),
    },
  ];

  return (
    <Dialog open={open} onClose={onClose} maxWidth="md" fullWidth>
      <DialogTitle>Previous Ontologies</DialogTitle>
      <DialogContent sx={{ p: 0 }}>
        <Box sx={{ height: 440 }}>
          <DataGrid
            rows={rows}
            columns={columns}
            loading={loading}
            getRowId={(r) => r.file_id}
            rowCount={total}
            paginationMode="server"
            paginationModel={{ page, pageSize: FILE_PAGE_SIZE }}
            onPaginationModelChange={(m) => {
              setPage(m.page);
              fetchFiles(m.page);
            }}
            pageSizeOptions={[FILE_PAGE_SIZE]}
            disableRowSelectionOnClick
            sx={{ border: 'none' }}
          />
        </Box>
      </DialogContent>
      <DialogActions>
        <Button onClick={onClose}>Close</Button>
      </DialogActions>
    </Dialog>
  );
};

export const OntologyBuilder = () => {
  const [allClasses, setAllClasses] = useState([]);
  const [allQualities, setAllQualities] = useState([]);
  const [allActivities, setAllActivities] = useState([]);
  const [dataLoading, setDataLoading] = useState(true);

  const [classSearch, setClassSearch] = useState('');
  const [qualitySearch, setQualitySearch] = useState('');
  const [activitySearch, setActivitySearch] = useState('');
  const [selectedClass, setSelectedClass] = useState(null);
  const [checkedQualities, setCheckedQualities] = useState(new Set());
  const [checkedActivities, setCheckedActivities] = useState(new Set());

  const [mappedClasses, setMappedClasses] = useState([]);
  const [expandedClasses, setExpandedClasses] = useState({});

  const [alreadyMappedClassUris, setAlreadyMappedClassUris] = useState(new Set());
  const [graphDbMappedQualities, setGraphDbMappedQualities] = useState(new Set());
  const [graphDbMappedActivities, setGraphDbMappedActivities] = useState(new Set());
  const [mappingsLoading, setMappingsLoading] = useState(false);

  const [lastSaved, setLastSaved] = useState(null);
  const [generateDialogOpen, setGenerateDialogOpen] = useState(false);
  const [previousDialogOpen, setPreviousDialogOpen] = useState(false);
  const [rightPanelOpen, setRightPanelOpen] = useState(true);
  const [activeSection, setActiveSection] = useState('qualities');

  useEffect(() => {
    try {
      const saved = sessionStorage.getItem(STORAGE_KEY);
      if (saved) {
        const { mappedClasses: saved_mappings } = JSON.parse(saved);
        if (Array.isArray(saved_mappings)) setMappedClasses(saved_mappings);
      }
    } catch {}
    loadData();
  }, []);

  useEffect(() => {
    const interval = setInterval(() => {
      sessionStorage.setItem(STORAGE_KEY, JSON.stringify({ mappedClasses }));
      setLastSaved(new Date());
    }, AUTOSAVE_MS);
    return () => clearInterval(interval);
  }, [mappedClasses]);

  const loadData = async () => {
    setDataLoading(true);
    try {
      const [classesRes, qualitiesRes, activitiesRes] = await Promise.all([
        ontologyAPI.getPcaClasses(),
        ontologyAPI.getAllQualities(),
        ontologyAPI.getAllActivities(),
      ]);
      setAllClasses(classesRes.data.pca_classes || []);
      setAllQualities(qualitiesRes.data.qualities || []);
      setAllActivities(activitiesRes.data.activities || []);
    } catch (err) {
      toast.error(err?.response?.data?.detail || 'Failed to load ontology data.');
    } finally {
      setDataLoading(false);
    }
    try {
      const mappedRes = await ontologyAPI.getMappedClasses();
      setAlreadyMappedClassUris(new Set(mappedRes.data.mapped_classes || []));
    } catch {
      // non-critical
    }
  };

  const handleSelectClass = async (cls) => {
    setSelectedClass(cls);
    setGraphDbMappedQualities(new Set());
    setGraphDbMappedActivities(new Set());
    setQualitySearch('');
    setActivitySearch('');

    const existing = mappedClasses.find((m) => m.classUri === cls.uri);
    if (existing) {
      setCheckedQualities(new Set(existing.qualities.map((q) => q.uri)));
      setCheckedActivities(new Set(existing.activities.map((a) => a.uri)));
    } else {
      setCheckedQualities(new Set());
      setCheckedActivities(new Set());
      setMappingsLoading(true);
      try {
        const res = await ontologyAPI.getClassMappings(cls.uri);
        const qUris = new Set((res.data.qualities || []).map((q) => q.quality));
        const aUris = new Set((res.data.activities || []).map((a) => a.activity));
        setGraphDbMappedQualities(qUris);
        setGraphDbMappedActivities(aUris);
        if (qUris.size > 0 || aUris.size > 0) {
          setCheckedQualities(qUris);
          setCheckedActivities(aUris);
        }
      } catch {
        // non-critical
      } finally {
        setMappingsLoading(false);
      }
    }
  };

  const toggleQuality = (uri, checked) => {
    setCheckedQualities((prev) => {
      const next = new Set(prev);
      checked ? next.add(uri) : next.delete(uri);
      return next;
    });
  };

  const toggleActivity = (uri, checked) => {
    setCheckedActivities((prev) => {
      const next = new Set(prev);
      checked ? next.add(uri) : next.delete(uri);
      return next;
    });
  };

  const handleSaveMapping = () => {
    if (!selectedClass) return;
    const selQualities = allQualities
      .filter((q) => checkedQualities.has(q.quality))
      .map((q) => ({ uri: q.quality, label: q.label, symbol: q.symbol, uom: q.uom, uomLabel: q.uomLabel, uomSymbol: q.uomSymbol }));
    const selActivities = allActivities
      .filter((a) => checkedActivities.has(a.activity))
      .map((a) => ({ uri: a.activity, label: a.label }));

    setMappedClasses((prev) => {
      const exists = prev.find((m) => m.classUri === selectedClass.uri);
      if (exists) {
        return prev.map((m) =>
          m.classUri === selectedClass.uri
            ? { ...m, qualities: selQualities, activities: selActivities }
            : m
        );
      }
      return [...prev, {
        classUri: selectedClass.uri,
        classLabel: selectedClass.label,
        qualities: selQualities,
        activities: selActivities,
      }];
    });
    toast.success(`Mapped: ${selectedClass.label}`);
  };

  const handleRemoveMapping = (classUri) => {
    setMappedClasses((prev) => prev.filter((m) => m.classUri !== classUri));
  };

  const mappedUris = new Set(mappedClasses.map((m) => m.classUri));
  const filteredClasses = allClasses.filter((c) =>
    c.label?.toLowerCase().includes(classSearch.toLowerCase())
  );
  const filteredQualities = allQualities.filter((q) =>
    q.label?.toLowerCase().includes(qualitySearch.toLowerCase())
  );
  const filteredActivities = allActivities.filter((a) =>
    a.label?.toLowerCase().includes(activitySearch.toLowerCase())
  );

  const canSave = !!selectedClass && (checkedQualities.size + checkedActivities.size) > 0;

  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', height: 'calc(100vh - 105px)' }}>
      {/* Header */}
      <Box display="flex" alignItems="center" justifyContent="space-between" mb={2}>
        <Typography variant="h4" component="h1" fontWeight={700}>
          Ontology Builder
        </Typography>
        <Box display="flex" alignItems="center" gap={1.5}>
          {lastSaved && (
            <Box display="flex" alignItems="center" gap={0.5}>
              <AutoSaveIcon sx={{ fontSize: 14, color: 'text.disabled' }} />
              <Typography variant="caption" color="text.disabled">
                Auto-saved {lastSaved.toLocaleTimeString()}
              </Typography>
            </Box>
          )}
          <Button
            variant="outlined"
            size="small"
            startIcon={<HistoryIcon />}
            onClick={() => setPreviousDialogOpen(true)}
          >
            Previous Ontologies
          </Button>
        </Box>
      </Box>

      {/* Three-panel layout */}
      <Box sx={{ flex: 1, display: 'flex', gap: 2, overflow: 'hidden' }}>

        {/* ── Left: PCA Classes ── */}
        <Paper sx={{ width: 260, display: 'flex', flexDirection: 'column', overflow: 'hidden', borderRadius: 2 }}>
          <Box sx={{ p: 1.5, borderBottom: '1px solid', borderColor: 'divider' }}>
            <Typography variant="subtitle2" fontWeight={700} mb={1}>PCA RDL Classes</Typography>
            <TextField
              size="small"
              fullWidth
              placeholder="Search classes..."
              value={classSearch}
              onChange={(e) => setClassSearch(e.target.value)}
              InputProps={{
                startAdornment: (
                  <InputAdornment position="start">
                    <SearchIcon sx={{ fontSize: 18 }} />
                  </InputAdornment>
                ),
              }}
            />
          </Box>
          <Box sx={{ flex: 1, overflowY: 'auto' }}>
            {dataLoading ? (
              <Box p={1.5}>
                {[...Array(10)].map((_, i) => <Skeleton key={i} height={36} sx={{ mb: 0.25 }} />)}
              </Box>
            ) : filteredClasses.length === 0 ? (
              <Typography variant="body2" color="text.secondary" p={2}>No classes found.</Typography>
            ) : (
              filteredClasses.map((cls) => {
                const isMapped = mappedUris.has(cls.uri);
                const isSelected = selectedClass?.uri === cls.uri;
                const isDbMapped = alreadyMappedClassUris.has(cls.uri);
                return (
                  <ListItemButton
                    key={cls.uri}
                    selected={isSelected}
                    onClick={() => handleSelectClass(cls)}
                    sx={{
                      py: 0.75, px: 1.5,
                      ...(!isSelected && isDbMapped ? { bgcolor: 'rgba(76,175,80,0.10)' } : {}),
                      '&.Mui-selected': {
                        bgcolor: 'primary.main', color: 'white',
                        '& .MuiListItemText-primary': { color: 'white' },
                        '&:hover': { bgcolor: 'primary.dark' },
                      },
                    }}
                  >
                    <ListItemText
                      primary={cls.label}
                      primaryTypographyProps={{ variant: 'body2', noWrap: true, fontWeight: isSelected ? 700 : 400 }}
                    />
                    {isMapped && (
                      <MappedIcon sx={{
                        fontSize: 16, flexShrink: 0, ml: 0.5,
                        color: isSelected ? 'rgba(255,255,255,0.8)' : 'success.main',
                      }} />
                    )}
                  </ListItemButton>
                );
              })
            )}
          </Box>
          <Box sx={{ px: 1.5, py: 0.75, borderTop: '1px solid', borderColor: 'divider' }}>
            <Typography variant="caption" color="text.secondary">
              {filteredClasses.length} of {allClasses.length} classes
            </Typography>
          </Box>
        </Paper>

        {/* ── Middle: Properties ── */}
        <Paper sx={{ flex: 1, display: 'flex', flexDirection: 'column', overflow: 'hidden', borderRadius: 2 }}>
          {!selectedClass ? (
            <Box sx={{ flex: 1, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
              <Box textAlign="center" px={4}>
                <Typography variant="h6" color="text.secondary" gutterBottom>Select a class</Typography>
                <Typography variant="body2" color="text.disabled">
                  Choose a PCA RDL class from the left panel to configure its qualities and activities.
                </Typography>
              </Box>
            </Box>
          ) : (
            <>
              <Box sx={{ p: 2, borderBottom: '1px solid', borderColor: 'divider' }}>
                <Box display="flex" alignItems="flex-start" justifyContent="space-between" mb={1.5}>
                  <Box sx={{ minWidth: 0, mr: 1 }}>
                    <Typography variant="subtitle1" fontWeight={700}>{selectedClass.label}</Typography>
                    {selectedClass.description && (
                      <Typography variant="body2" color="text.secondary" sx={{ mt: 0.5, mb: 0.5 }}>
                        {selectedClass.description}
                      </Typography>
                    )}
                    <Typography variant="caption" color="text.disabled"
                      sx={{ fontFamily: 'monospace', fontSize: '0.7rem', wordBreak: 'break-all' }}>
                      {selectedClass.uri}
                    </Typography>
                  </Box>
                  <Box display="flex" alignItems="center" gap={0.5} flexShrink={0}>
                    {mappingsLoading && <CircularProgress size={14} color="success" />}
                    <Chip size="small" label={`${checkedQualities.size} Q`} color="primary" variant="outlined" sx={{ fontSize: '0.7rem' }} />
                    <Chip size="small" label={`${checkedActivities.size} A`} color="secondary" variant="outlined" sx={{ fontSize: '0.7rem' }} />
                  </Box>
                </Box>
              </Box>

              <Box sx={{ flex: 1, display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
                <SectionAccordionHeader
                  title="Qualities"
                  count={filteredQualities.length}
                  isActive={activeSection === 'qualities'}
                  onActivate={() => setActiveSection('qualities')}
                  search={qualitySearch}
                  onSearchChange={setQualitySearch}
                  onSelectAll={() => setCheckedQualities(new Set(allQualities.map((q) => q.quality)))}
                  onSelectNone={() => setCheckedQualities(new Set())}
                />
                <Box sx={{ flex: activeSection === 'qualities' ? 1 : 0, overflowY: 'auto', minHeight: 0 }}>
                  <QualityTable items={filteredQualities} checkedSet={checkedQualities} onToggle={toggleQuality} graphDbMappedSet={graphDbMappedQualities} />
                </Box>

                <SectionAccordionHeader
                  title="Activities"
                  count={filteredActivities.length}
                  isActive={activeSection === 'activities'}
                  onActivate={() => setActiveSection('activities')}
                  search={activitySearch}
                  onSearchChange={setActivitySearch}
                  onSelectAll={() => setCheckedActivities(new Set(allActivities.map((a) => a.activity)))}
                  onSelectNone={() => setCheckedActivities(new Set())}
                />
                <Box sx={{ flex: activeSection === 'activities' ? 1 : 0, overflowY: 'auto', minHeight: 0 }}>
                  <ActivityTable items={filteredActivities} checkedSet={checkedActivities} onToggle={toggleActivity} graphDbMappedSet={graphDbMappedActivities} />
                </Box>
              </Box>

              <Box sx={{ p: 2, borderTop: '1px solid', borderColor: 'divider', display: 'flex', justifyContent: 'flex-end' }}>
                <Button variant="contained" disabled={!canSave} onClick={handleSaveMapping}>
                  Save to Mapping
                </Button>
              </Box>
            </>
          )}
        </Paper>

        {/* ── Right: Mapped Classes (collapsible) ── */}
        <Paper sx={{
          width: rightPanelOpen ? 300 : 40,
          flexShrink: 0,
          display: 'flex',
          flexDirection: 'column',
          overflow: 'hidden',
          borderRadius: 2,
          transition: 'width 0.2s ease',
          bgcolor: 'grey.50',
        }}>
          {rightPanelOpen ? (
            <>
              <Box sx={{ p: 1.5, borderBottom: '1px solid', borderColor: 'divider', display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                <Box display="flex" alignItems="center" gap={1}>
                  <Typography variant="subtitle2" fontWeight={700}>Mapped Classes</Typography>
                  <Chip size="small" label={mappedClasses.length} color="primary" />
                </Box>
                <Tooltip title="Collapse panel">
                  <IconButton size="small" onClick={() => setRightPanelOpen(false)}>
                    <PanelCloseIcon fontSize="small" />
                  </IconButton>
                </Tooltip>
              </Box>

              <Box sx={{ flex: 1, overflowY: 'auto' }}>
                {mappedClasses.length === 0 ? (
                  <Box p={2} textAlign="center">
                    <Typography variant="body2" color="text.secondary">
                      No classes mapped yet. Select a class and save its properties.
                    </Typography>
                  </Box>
                ) : (
                  mappedClasses.map((mapping) => (
                    <MappedClassRow
                      key={mapping.classUri}
                      mapping={mapping}
                      expanded={!!expandedClasses[mapping.classUri]}
                      onToggle={() => setExpandedClasses((prev) => ({
                        ...prev,
                        [mapping.classUri]: !prev[mapping.classUri],
                      }))}
                      onRemove={handleRemoveMapping}
                    />
                  ))
                )}
              </Box>

              <Box sx={{ p: 1.5, borderTop: '1px solid', borderColor: 'divider' }}>
                <Button
                  fullWidth
                  variant="contained"
                  startIcon={<DownloadIcon />}
                  disabled={mappedClasses.length === 0}
                  onClick={() => setGenerateDialogOpen(true)}
                >
                  Generate Ontology
                </Button>
              </Box>
            </>
          ) : (
            <Box sx={{ display: 'flex', flexDirection: 'column', alignItems: 'center', pt: 1, gap: 1 }}>
              <Tooltip title="Expand mapped classes" placement="left">
                <IconButton size="small" onClick={() => setRightPanelOpen(true)}>
                  <PanelOpenIcon fontSize="small" />
                </IconButton>
              </Tooltip>
              {mappedClasses.length > 0 && (
                <Chip
                  size="small"
                  label={mappedClasses.length}
                  color="primary"
                  sx={{ fontSize: '0.65rem', height: 18 }}
                />
              )}
            </Box>
          )}
        </Paper>
      </Box>

      <GenerateDialog
        open={generateDialogOpen}
        onClose={() => setGenerateDialogOpen(false)}
        mappedClasses={mappedClasses}
        onSuccess={() => {
          setMappedClasses([]);
          setExpandedClasses({});
        }}
      />

      <PreviousOntologiesDialog
        open={previousDialogOpen}
        onClose={() => setPreviousDialogOpen(false)}
      />
    </Box>
  );
};
