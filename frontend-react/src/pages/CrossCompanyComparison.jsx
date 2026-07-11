import React, { useState, useEffect, useMemo, useCallback, useRef } from 'react';
import {
  Accordion, AccordionDetails, AccordionSummary,
  Alert, Autocomplete, Box, Button, Chip, CircularProgress,
  IconButton, InputAdornment, MenuItem, Select,
  Table, TableBody, TableCell, TableContainer, TableHead, TableRow,
  TextField, Tooltip, Typography,
} from '@mui/material';
import {
  Add as AddIcon,
  Delete as DeleteIcon,
  Download as DownloadIcon,
  ExpandMore as ExpandMoreIcon,
  Search as SearchIcon,
} from '@mui/icons-material';
import { format } from 'date-fns';
import { authAPI, comparisonAPI } from '../api/client';
import { useAuthStore } from '../store';

// ─── Constants ────────────────────────────────────────────────────────────────

const CELL = { fontSize: '0.8rem', py: 0.75, px: 1, border: '1px solid #e2e8f0' };
const HDR  = { ...CELL, fontWeight: 700, bgcolor: '#f8fafc', whiteSpace: 'nowrap' };
const OWN_BORDER  = { borderLeft: '2px solid #3b82f6' };
const SLOT_BORDER = { borderLeft: '2px solid #94a3b8' };
const NAME_W = 180;
const URI_W  = 140;

const Q_COLS = [
  { key: 'internal_name', label: 'Internal Name' },
  { key: 'internal_uri',  label: 'Internal URI'  },
  { key: 'data_type',     label: 'Data Type'     },
  { key: 'internal_unit', label: 'Unit'           },
];
const A_COLS = [
  { key: 'internal_name', label: 'Internal Name' },
  { key: 'internal_uri',  label: 'Internal URI'  },
  { key: 'return_type',   label: 'Return Type'   },
];

// ─── Helpers ──────────────────────────────────────────────────────────────────

const makeSlot = () => ({
  id: `slot-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`,
  company: null,
  versions: [],
  selectedVersionId: null,
  data: null,
  loadingData: false,
  loadingVersions: false,
});

const truncUri = (uri) => {
  if (!uri || uri === '-') return '';
  if (uri.length <= 35) return uri;
  const parts = uri.split(/[/#]/);
  return '…/' + parts.slice(-2).join('/');
};

const uriLabel = (uri) => {
  if (!uri || uri === '-') return null;
  const parts = uri.split(/[/#]/);
  return parts[parts.length - 1] || uri;
};

const fmtDate = (dt) => {
  if (!dt) return '';
  try { return format(new Date(dt), 'dd MMM yyyy'); } catch { return String(dt); }
};

/**
 * Merges own-company data and all comparison slot data into a flat property
 * list keyed by PCA URI, suitable for PropTable rendering.
 */
const buildProperties = (ownData, slots, type) => {
  const propMap = new Map();

  const addItems = (items, mapKey) => {
    for (const item of items || []) {
      if (!item.pca_uri || item.pca_uri === '-') continue;
      if (!propMap.has(item.pca_uri)) {
        propMap.set(item.pca_uri, { pcaName: item.pca_name, pcaUri: item.pca_uri, own: null, slots: {} });
      }
      const entry = propMap.get(item.pca_uri);
      if (mapKey === '__own__') entry.own = item;
      else entry.slots[mapKey] = item;
    }
  };

  const ownList = type === 'quality' ? ownData?.qualities : ownData?.activities;
  addItems(ownList, '__own__');

  for (const slot of slots) {
    const slotList = type === 'quality' ? slot.data?.qualities : slot.data?.activities;
    addItems(slotList, slot.id);
  }

  return Array.from(propMap.values());
};

// ─── PropTable ────────────────────────────────────────────────────────────────

const PropTable = ({ properties, ownLabel, slots, type }) => {
  if (!properties.length) return null;
  const cols = type === 'quality' ? Q_COLS : A_COLS;
  const n = cols.length;
  const loadedSlots = slots.filter((s) => s.company && s.data);
  const minWidth = NAME_W + URI_W + n * 130 + loadedSlots.length * n * 130;

  return (
    <TableContainer sx={{ overflowX: 'auto' }}>
      <Table size="small" sx={{ tableLayout: 'fixed', minWidth }}>
        <TableHead>
          {/* Row 1 — group headers */}
          <TableRow>
            <TableCell
              colSpan={2}
              align="center"
              sx={{ ...HDR, position: 'sticky', left: 0, zIndex: 3, width: NAME_W + URI_W }}
            >
              PCA RDL Property
            </TableCell>
            <TableCell colSpan={n} align="center" sx={{ ...HDR, ...OWN_BORDER }}>
              <Typography variant="caption" fontWeight={700} color="primary.main" noWrap>
                {ownLabel}
              </Typography>
            </TableCell>
            {loadedSlots.map((slot) => (
              <TableCell key={slot.id} colSpan={n} align="center" sx={{ ...HDR, ...SLOT_BORDER }}>
                <Typography variant="caption" fontWeight={700} noWrap>
                  {slot.company.company_name}
                </Typography>
              </TableCell>
            ))}
          </TableRow>

          {/* Row 2 — sub-column headers */}
          <TableRow>
            <TableCell sx={{ ...HDR, position: 'sticky', left: 0, zIndex: 3, width: NAME_W }}>Name</TableCell>
            <TableCell sx={{ ...HDR, position: 'sticky', left: NAME_W - 25, zIndex: 3, width: URI_W }}>URI</TableCell>
            {cols.map((col, ci) => (
              <TableCell key={`own-${col.key}`} sx={{ ...HDR, ...(ci === 0 ? OWN_BORDER : {}), width: 130 }}>
                {col.label}
              </TableCell>
            ))}
            {loadedSlots.map((slot) =>
              cols.map((col, ci) => (
                <TableCell
                  key={`${slot.id}-${col.key}`}
                  sx={{ ...HDR, ...(ci === 0 ? SLOT_BORDER : {}), width: 130 }}
                >
                  {col.label}
                </TableCell>
              ))
            )}
          </TableRow>
        </TableHead>

        <TableBody>
          {properties.map((prop) => (
            <TableRow key={prop.pcaUri} hover>
              {/* PCA Name — sticky */}
              <TableCell
                sx={{ ...CELL, position: 'sticky', left: 0, zIndex: 1, bgcolor: 'background.paper', width: NAME_W }}
              >
                <Typography variant="body2">{prop.pcaName}</Typography>
              </TableCell>

              {/* PCA URI — sticky */}
              <TableCell
                sx={{ ...CELL, position: 'sticky', left: NAME_W - 25, zIndex: 1, bgcolor: 'background.paper', width: URI_W }}
              >
                {prop.pcaUri && prop.pcaUri !== '-' ? (
                  <Tooltip title={prop.pcaUri} placement="right" arrow>
                    <Typography
                      component="a"
                      href={prop.pcaUri}
                      target="_blank"
                      rel="noopener noreferrer"
                      variant="body2"
                      sx={{ color: 'primary.main', textDecoration: 'none', '&:hover': { textDecoration: 'underline' }, wordBreak: 'break-all' }}
                    >
                      {uriLabel(prop.pcaUri)}
                    </Typography>
                  </Tooltip>
                ) : (
                  <Typography variant="body2" color="text.disabled">—</Typography>
                )}
              </TableCell>

              {/* Own company data cells */}
              {cols.map((col, ci) => {
                const val = prop.own?.[col.key] || '';
                return (
                  <TableCell key={`own-${col.key}`} sx={{ ...CELL, ...(ci === 0 ? OWN_BORDER : {}), width: 130 }}>
                    {!prop.own ? (
                      <Typography variant="body2" color="text.disabled" sx={{ fontStyle: 'italic' }}>N/A</Typography>
                    ) : col.key === 'internal_uri' ? (
                      <Tooltip title={val} placement="top" arrow>
                        <Typography variant="body2" color={val ? 'text.primary' : 'text.disabled'} sx={{ wordBreak: 'break-all' }}>
                          {val ? truncUri(val) : '—'}
                        </Typography>
                      </Tooltip>
                    ) : (
                      <Typography variant="body2" color={val ? 'text.primary' : 'text.disabled'} sx={{ wordBreak: 'break-word' }}>
                        {val || '—'}
                      </Typography>
                    )}
                  </TableCell>
                );
              })}

              {/* Comparison slot data cells */}
              {loadedSlots.map((slot) =>
                cols.map((col, ci) => {
                  const d = prop.slots[slot.id];
                  const val = d?.[col.key] || '';
                  return (
                    <TableCell
                      key={`${slot.id}-${col.key}`}
                      sx={{ ...CELL, ...(ci === 0 ? SLOT_BORDER : {}), width: 130 }}
                    >
                      {!d ? (
                        <Typography variant="body2" color="text.disabled" sx={{ fontStyle: 'italic' }}>N/A</Typography>
                      ) : col.key === 'internal_uri' ? (
                        <Tooltip title={val} placement="top" arrow>
                          <Typography variant="body2" color={val ? 'text.primary' : 'text.disabled'} sx={{ wordBreak: 'break-all' }}>
                            {val ? truncUri(val) : '—'}
                          </Typography>
                        </Tooltip>
                      ) : (
                        <Typography variant="body2" color={val ? 'text.primary' : 'text.disabled'} sx={{ wordBreak: 'break-word' }}>
                          {val || '—'}
                        </Typography>
                      )}
                    </TableCell>
                  );
                })
              )}
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </TableContainer>
  );
};

// ─── VersionSelect ────────────────────────────────────────────────────────────

const VersionSelect = ({ versions, value, onChange, loading, placeholder, noDataMsg }) => {
  if (loading) return <CircularProgress size={20} sx={{ ml: 1 }} />;

  if (!versions.length) {
    return (
      <Typography variant="caption" color="text.disabled" sx={{ fontStyle: 'italic', ml: 1 }}>
        {noDataMsg}
      </Typography>
    );
  }

  return (
    <Select
      size="small"
      value={value || ''}
      onChange={(e) => onChange(e.target.value)}
      displayEmpty
      sx={{ minWidth: 230 }}
      renderValue={(v) => {
        if (!v) return <em style={{ color: '#999' }}>{placeholder}</em>;
        const ver = versions.find((x) => x.version_id === v);
        return ver ? `${ver.doc_name}: v${ver.version}` : v;
      }}
    >
      {versions.map((v) => (
        <MenuItem key={v.version_id} value={v.version_id}>
          <Box>
            <Typography variant="body2">{v.doc_name}: v{v.version}</Typography>
            <Typography variant="caption" color="text.secondary">{fmtDate(v.create_dt)}</Typography>
          </Box>
        </MenuItem>
      ))}
    </Select>
  );
};

// ─── ComparisonSlot ───────────────────────────────────────────────────────────

const ComparisonSlot = ({ slot, availableCompanies, onCompanyChange, onVersionChange, onRemove, canRemove }) => (
  <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5, flexWrap: 'wrap', mb: 0.75 }}>
    <Autocomplete
      options={availableCompanies}
      getOptionLabel={(o) => o.company_name}
      isOptionEqualToValue={(o, v) => o.company_id === v.company_id}
      value={slot.company}
      onChange={(_, v) => onCompanyChange(v)}
      size="small"
      sx={{ width: 200 }}
      renderInput={(params) => <TextField {...params} label="Compare with" />}
    />
    {slot.company && (
      <VersionSelect
        versions={slot.versions}
        value={slot.selectedVersionId}
        onChange={onVersionChange}
        loading={slot.loadingVersions}
        placeholder="Select version"
        noDataMsg="No related data found"
      />
    )}
    {slot.loadingData && <CircularProgress size={18} />}
    {canRemove && (
      <IconButton size="small" onClick={onRemove} color="error" sx={{ ml: 'auto' }}>
        <DeleteIcon fontSize="small" />
      </IconButton>
    )}
  </Box>
);

// ─── Main Page ────────────────────────────────────────────────────────────────

export const CrossCompanyComparison = () => {
  const user = useAuthStore((s) => s.user);
  const myCompanyId = user?.company_id;
  const myCompanyName = user?.company_name || 'My Company';

  const [companies, setCompanies] = useState([]);
  const [myClasses, setMyClasses] = useState([]);
  const [loadingClasses, setLoadingClasses] = useState(true);
  const [searchQuery, setSearchQuery] = useState('');
  const [expandedClass, setExpandedClass] = useState(null);
  const [classState, setClassState] = useState({});

  // Ref so accordion callbacks always read fresh classState without deps churn
  const classStateRef = useRef(classState);
  classStateRef.current = classState;

  // Load companies + own classes on mount
  useEffect(() => {
    authAPI.getCompaniesPublic().then((res) => setCompanies(res.data || [])).catch(() => {});

    setLoadingClasses(true);
    comparisonAPI.getMyClasses()
      .then((res) => {
        const classes = res.data || [];
        setMyClasses(classes);
        const init = {};
        for (const cls of classes) {
          init[cls.class_uri] = {
            ownVersionId: cls.versions[0]?.version_id || null,
            ownData: null,
            loadingOwn: false,
            slots: [makeSlot()],
          };
        }
        setClassState(init);
      })
      .catch(() => {})
      .finally(() => setLoadingClasses(false));
  }, []);

  // ── State updaters ─────────────────────────────────────────────────────────

  const updateClass = useCallback((classUri, updates) => {
    setClassState((prev) => ({
      ...prev,
      [classUri]: { ...prev[classUri], ...updates },
    }));
  }, []);

  const updateSlot = useCallback((classUri, slotId, updates) => {
    setClassState((prev) => ({
      ...prev,
      [classUri]: {
        ...prev[classUri],
        slots: prev[classUri].slots.map((s) => (s.id === slotId ? { ...s, ...updates } : s)),
      },
    }));
  }, []);

  // ── Data loaders ───────────────────────────────────────────────────────────

  const loadOwnData = useCallback(async (classUri, versionId) => {
    if (!versionId) return;
    updateClass(classUri, { loadingOwn: true, ownData: null });
    try {
      const res = await comparisonAPI.getVersionClassData(versionId, classUri);
      updateClass(classUri, { ownData: res.data, loadingOwn: false });
    } catch {
      updateClass(classUri, { ownData: null, loadingOwn: false });
    }
  }, [updateClass]);

  const loadSlotData = useCallback(async (classUri, slotId, versionId) => {
    if (!versionId) return;
    updateSlot(classUri, slotId, { loadingData: true, data: null });
    try {
      const res = await comparisonAPI.getVersionClassData(versionId, classUri);
      updateSlot(classUri, slotId, { data: res.data, loadingData: false });
    } catch {
      updateSlot(classUri, slotId, { data: null, loadingData: false });
    }
  }, [updateSlot]);

  // ── Interaction handlers ───────────────────────────────────────────────────

  const handleAccordionChange = useCallback((classUri) => async (_, isExpanded) => {
    setExpandedClass(isExpanded ? classUri : null);
    if (!isExpanded) return;
    const state = classStateRef.current[classUri];
    if (!state?.ownData && state?.ownVersionId && !state?.loadingOwn) {
      await loadOwnData(classUri, state.ownVersionId);
    }
  }, [loadOwnData]);

  const handleOwnVersionChange = useCallback(async (classUri, versionId) => {
    updateClass(classUri, { ownVersionId: versionId });
    await loadOwnData(classUri, versionId);
  }, [updateClass, loadOwnData]);

  const handleCompanyChange = useCallback(async (classUri, slotId, company) => {
    if (!company) {
      updateSlot(classUri, slotId, { company: null, versions: [], selectedVersionId: null, data: null });
      return;
    }
    updateSlot(classUri, slotId, {
      company, versions: [], selectedVersionId: null, data: null, loadingVersions: true,
    });
    try {
      const res = await comparisonAPI.getClassVersions(classUri, company.company_id);
      const versions = res.data || [];
      updateSlot(classUri, slotId, { versions, loadingVersions: false });
      if (versions.length > 0) {
        updateSlot(classUri, slotId, { selectedVersionId: versions[0].version_id });
        await loadSlotData(classUri, slotId, versions[0].version_id);
      }
    } catch {
      updateSlot(classUri, slotId, { versions: [], loadingVersions: false });
    }
  }, [updateSlot, loadSlotData]);

  const handleSlotVersionChange = useCallback(async (classUri, slotId, versionId) => {
    updateSlot(classUri, slotId, { selectedVersionId: versionId });
    await loadSlotData(classUri, slotId, versionId);
  }, [updateSlot, loadSlotData]);

  const handleAddSlot = useCallback((classUri) => {
    setClassState((prev) => ({
      ...prev,
      [classUri]: { ...prev[classUri], slots: [...prev[classUri].slots, makeSlot()] },
    }));
  }, []);

  const handleRemoveSlot = useCallback((classUri, slotId) => {
    setClassState((prev) => ({
      ...prev,
      [classUri]: {
        ...prev[classUri],
        slots: prev[classUri].slots.filter((s) => s.id !== slotId),
      },
    }));
  }, []);

  // Available companies for a slot (exclude own company + already-selected companies)
  const availableCompaniesFor = useCallback((classUri, slotId) => {
    const state = classStateRef.current[classUri];
    if (!state) return [];
    const taken = new Set(
      state.slots.filter((s) => s.id !== slotId && s.company).map((s) => s.company.company_id)
    );
    return companies.filter((c) => c.company_id !== myCompanyId && !taken.has(c.company_id));
  }, [companies, myCompanyId]);

  // ── Search filter ──────────────────────────────────────────────────────────

  const filteredClasses = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    if (!q) return myClasses;
    return myClasses.filter(
      (c) => c.class_label.toLowerCase().includes(q) || c.class_uri.toLowerCase().includes(q)
    );
  }, [myClasses, searchQuery]);

  // ── CSV export ─────────────────────────────────────────────────────────────

  const handleExport = useCallback(() => {
    const rows = [['Class', 'PCA Property', 'PCA URI', 'Type', 'Company', 'Internal Name', 'Internal URI', 'Data Type / Return Type', 'Unit']];
    for (const cls of filteredClasses) {
      const state = classState[cls.class_uri];
      if (!state?.ownData) continue;
      const addRows = (items, propType) => {
        for (const item of items || []) {
          if (!item.pca_uri || item.pca_uri === '-') continue;
          rows.push([
            cls.class_label, item.pca_name, item.pca_uri, propType, myCompanyName,
            item.internal_name || '', item.internal_uri || '',
            propType === 'Quality' ? (item.data_type || '') : (item.return_type || ''),
            item.internal_unit || '',
          ]);
          for (const slot of state.slots) {
            if (!slot.data || !slot.company) continue;
            const match = propType === 'Quality'
              ? slot.data.qualities?.find((q) => q.pca_uri === item.pca_uri)
              : slot.data.activities?.find((a) => a.pca_uri === item.pca_uri);
            if (match) {
              rows.push([
                cls.class_label, item.pca_name, item.pca_uri, propType,
                slot.company.company_name,
                match.internal_name || '', match.internal_uri || '',
                propType === 'Quality' ? (match.data_type || '') : (match.return_type || ''),
                match.internal_unit || '',
              ]);
            }
          }
        }
      };
      addRows(state.ownData.qualities, 'Quality');
      addRows(state.ownData.activities, 'Activity');
    }
    const csv = rows.map((r) => r.map((c) => `"${String(c).replace(/"/g, '""')}"`).join(',')).join('\n');
    const url = URL.createObjectURL(new Blob([csv], { type: 'text/csv' }));
    const a = document.createElement('a');
    a.href = url;
    a.download = 'cross_company_comparison.csv';
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  }, [filteredClasses, classState, myCompanyName]);

  // ── Render ─────────────────────────────────────────────────────────────────

  return (
    <Box sx={{ height: 'calc(100vh - 120px)', display: 'flex', flexDirection: 'column' }}>
      {/* Header */}
      <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', mb: 2 }}>
        <Box>
          <Typography variant="h4" fontWeight="bold">Cross-Company Comparison</Typography>
          <Typography variant="body2" color="text.secondary" sx={{ mt: 0.5 }}>
            Compare your PCA RDL mappings with other companies, class by class.
          </Typography>
        </Box>
        <Button
          variant="outlined"
          startIcon={<DownloadIcon />}
          onClick={handleExport}
          disabled={myClasses.length === 0}
        >
          Export CSV
        </Button>
      </Box>

      {/* Search */}
      <TextField
        value={searchQuery}
        onChange={(e) => setSearchQuery(e.target.value)}
        placeholder="Filter by class name or URI…"
        size="small"
        fullWidth
        sx={{ mb: 2 }}
        InputProps={{
          startAdornment: (
            <InputAdornment position="start"><SearchIcon fontSize="small" /></InputAdornment>
          ),
        }}
      />

      {/* Loading */}
      {loadingClasses && (
        <Box sx={{ display: 'flex', justifyContent: 'center', pt: 6 }}>
          <CircularProgress />
        </Box>
      )}

      {/* Empty state */}
      {!loadingClasses && myClasses.length === 0 && (
        <Alert severity="info">
          No mapped classes found for your company. Save a document with PCA RDL class mappings first.
        </Alert>
      )}

      {/* Class sections */}
      {!loadingClasses && filteredClasses.length > 0 && (
        <Box sx={{ flex: 1, overflowY: 'auto' }}>
          {filteredClasses.map((cls) => {
            const state = classState[cls.class_uri] ?? {
              ownVersionId: cls.versions[0]?.version_id || null,
              ownData: null,
              loadingOwn: false,
              slots: [],
            };
            const ownVersions = cls.versions || [];
            const qualities   = buildProperties(state.ownData, state.slots, 'quality');
            const activities  = buildProperties(state.ownData, state.slots, 'activity');
            const hasTable    = qualities.length > 0 || activities.length > 0;

            return (
              <Accordion
                key={cls.class_uri}
                expanded={expandedClass === cls.class_uri}
                onChange={handleAccordionChange(cls.class_uri)}
                sx={{ mb: 1, '&:before': { display: 'none' } }}
              >
                <AccordionSummary
                  expandIcon={<ExpandMoreIcon />}
                  sx={{ bgcolor: '#f8fafc', borderBottom: '1px solid #e2e8f0' }}
                >
                  <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5 }}>
                    <Tooltip title={cls.class_uri} placement="right" arrow>
                      <Typography fontWeight="bold">{cls.class_label}</Typography>
                    </Tooltip>
                    <Chip
                      label={`${ownVersions.length} version${ownVersions.length !== 1 ? 's' : ''}`}
                      size="small"
                      variant="outlined"
                    />
                  </Box>
                </AccordionSummary>

                <AccordionDetails sx={{ p: 0 }}>
                  {/* Own company version selector */}
                  <Box
                    sx={{
                      px: 2, py: 1.5,
                      bgcolor: '#eff6ff',
                      borderBottom: '1px solid #dbeafe',
                      display: 'flex',
                      alignItems: 'center',
                      gap: 2,
                      flexWrap: 'wrap',
                    }}
                  >
                    <Typography variant="body2" fontWeight={700} color="primary.main" sx={{ minWidth: 90 }}>
                      {myCompanyName}
                    </Typography>
                    <VersionSelect
                      versions={ownVersions}
                      value={state.ownVersionId}
                      onChange={(verId) => handleOwnVersionChange(cls.class_uri, verId)}
                      loading={false}
                      placeholder="Select your version"
                      noDataMsg="No versions available"
                    />
                    {state.loadingOwn && <CircularProgress size={18} />}
                  </Box>

                  {/* Comparison slots */}
                  <Box
                    sx={{
                      px: 2, py: 1.25,
                      bgcolor: '#fafafa',
                      borderBottom: '1px solid #e2e8f0',
                    }}
                  >
                    <Typography variant="caption" fontWeight={700} color="text.secondary" sx={{ display: 'block', mb: 0.75 }}>
                      COMPARE WITH
                    </Typography>
                    {(state.slots || []).map((slot) => (
                      <ComparisonSlot
                        key={slot.id}
                        slot={slot}
                        availableCompanies={availableCompaniesFor(cls.class_uri, slot.id)}
                        onCompanyChange={(company) => handleCompanyChange(cls.class_uri, slot.id, company)}
                        onVersionChange={(verId) => handleSlotVersionChange(cls.class_uri, slot.id, verId)}
                        onRemove={() => handleRemoveSlot(cls.class_uri, slot.id)}
                        canRemove={(state.slots || []).length > 1}
                      />
                    ))}
                    {(state.slots || []).length < 4 && (
                      <Button
                        size="small"
                        startIcon={<AddIcon />}
                        onClick={() => handleAddSlot(cls.class_uri)}
                        sx={{ mt: 0.5, color: 'text.secondary' }}
                      >
                        Add Company
                      </Button>
                    )}
                  </Box>

                  {/* Table loading */}
                  {state.loadingOwn && (
                    <Box sx={{ p: 3, display: 'flex', justifyContent: 'center' }}>
                      <CircularProgress size={24} />
                    </Box>
                  )}

                  {/* No own version selected */}
                  {!state.loadingOwn && !state.ownVersionId && (
                    <Box sx={{ px: 2, py: 2 }}>
                      <Typography variant="body2" color="text.secondary">
                        Select a version above to load mapping data.
                      </Typography>
                    </Box>
                  )}

                  {/* Own version selected but no mapped data in it */}
                  {!state.loadingOwn && state.ownData && !hasTable && (
                    <Box sx={{ px: 2, py: 2 }}>
                      <Typography variant="body2" color="text.secondary">
                        No mapped properties found in the selected version.
                      </Typography>
                    </Box>
                  )}

                  {/* Quality table */}
                  {!state.loadingOwn && qualities.length > 0 && (
                    <>
                      <Box sx={{ px: 2, py: 0.75, bgcolor: '#eff6ff', borderBottom: '1px solid #e2e8f0' }}>
                        <Typography variant="caption" fontWeight={700} color="primary.main">
                          Quality Properties
                        </Typography>
                      </Box>
                      <PropTable
                        properties={qualities}
                        ownLabel={myCompanyName}
                        slots={state.slots || []}
                        type="quality"
                      />
                    </>
                  )}

                  {/* Activity table */}
                  {!state.loadingOwn && activities.length > 0 && (
                    <>
                      <Box sx={{ px: 2, py: 0.75, bgcolor: '#faf5ff', borderBottom: '1px solid #e2e8f0' }}>
                        <Typography variant="caption" fontWeight={700} color="secondary.main">
                          Activities
                        </Typography>
                      </Box>
                      <PropTable
                        properties={activities}
                        ownLabel={myCompanyName}
                        slots={state.slots || []}
                        type="activity"
                      />
                    </>
                  )}
                </AccordionDetails>
              </Accordion>
            );
          })}
        </Box>
      )}
    </Box>
  );
};
