import React, { useState, useEffect, useMemo, useCallback } from 'react';
import {
  Accordion, AccordionDetails, AccordionSummary, Alert, Autocomplete,
  Box, Button, Chip, CircularProgress, IconButton, InputAdornment,
  Paper, Table, TableBody, TableCell, TableContainer, TableHead, TableRow,
  TextField, Tooltip, Typography,
} from '@mui/material';
import {
  Add as AddIcon, Delete as DeleteIcon, Download as DownloadIcon,
  ExpandMore as ExpandMoreIcon, Search as SearchIcon,
} from '@mui/icons-material';
import { authAPI, versionsAPI } from '../api/client';

// ─── helpers ─────────────────────────────────────────────────────────────────

const makeSlot = () => ({
  id: `slot-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`,
  company: null,
});

const truncUri = (uri) => {
  if (!uri) return '';
  if (uri.length <= 35) return uri;
  const parts = uri.split(/[/#]/);
  return '…/' + parts.slice(-2).join('/');
};

/**
 * Extract one company's quality/activity mappings from a canonical content_json.
 * Returns an array of classes, each with .qualities[] and .activities[].
 */
const extractSlotData = (contentJson, companyId) => {
  const classes = [];
  for (const item of (contentJson?.Ontologydata || [])) {
    const classUri = item.PCA_RDL_Class_URI;
    const classLabel = item.PCA_RDL_Class;
    if (!classUri) continue;

    const qualities = (item.Mapped_Data?.Quality || [])
      .filter((q) => q.pca_rdl_quality_uri && q.pca_rdl_quality_uri !== '-')
      .flatMap((q) => {
        const m = (q.company_mapping_quality || []).find((x) => x.company_id === companyId);
        if (!m?.company_mapping_quality_name) return [];
        return [{
          pcaName: q.pca_rdl_quality_name,
          pcaUri: q.pca_rdl_quality_uri,
          internalName: m.company_mapping_quality_name,
          internalUri: m.company_mapping_quality_uri || '',
          dataType: m.company_mapping_quality_data_type || '',
          internalUnit: m.company_mapping_quality_unit || '',
        }];
      });

    const activities = (item.Mapped_Data?.Activities || item.Mapped_Data?.Potential || [])
      .filter((a) => a.pca_rdl_function_uri && a.pca_rdl_function_uri !== '-')
      .flatMap((a) => {
        const m = (a.company_mapping_potential || []).find((x) => x.company_id === companyId);
        if (!m?.company_mapping_potential_name) return [];
        return [{
          pcaName: a.pca_rdl_function_name,
          pcaUri: a.pca_rdl_function_uri,
          internalName: m.company_mapping_potential_name,
          internalUri: m.company_mapping_potential_uri || '',
          returnType: m.company_mapping_potential_return_type || '',
        }];
      });

    if (qualities.length || activities.length) {
      classes.push({ classUri, classLabel, qualities, activities });
    }
  }
  return classes;
};

// ─── Compound-header table ─────────────────────────────────────────────────

const CELL = { fontSize: '0.8rem', py: 0.75, px: 1, border: '1px solid #e2e8f0' };
const HDR  = { ...CELL, fontWeight: 700, bgcolor: '#f8fafc', whiteSpace: 'nowrap' };
const SLOT_BORDER = { borderLeft: '2px solid #94a3b8' };

const NAME_W = 180;
const URI_W  = 140;

const Q_COLS = [
  { key: 'internalName', label: 'Internal Name' },
  { key: 'internalUri',  label: 'Internal URI'  },
  { key: 'dataType',     label: 'Data Type'     },
  { key: 'internalUnit', label: 'Unit'           },
];
const A_COLS = [
  { key: 'internalName', label: 'Internal Name' },
  { key: 'internalUri',  label: 'Internal URI'  },
  { key: 'returnType',   label: 'Return Type'   },
];

const uriLabel = (uri) => {
  if (!uri) return '';
  const parts = uri.split(/[/#]/);
  return parts[parts.length - 1] || uri;
};

const PropTable = ({ properties, slots, type }) => {
  if (!properties.length) return null;
  const cols = type === 'quality' ? Q_COLS : A_COLS;
  const n = cols.length;

  return (
    <TableContainer sx={{ overflowX: 'auto' }}>
      <Table size="small" sx={{ tableLayout: 'fixed', minWidth: NAME_W + URI_W + slots.length * n * 130 }}>
        <TableHead>
          {/* Row 1 — "PCA RDL Property" group header (spans Name + URI) + slot group headers */}
          <TableRow>
            <TableCell
              colSpan={2}
              align="center"
              sx={{ ...HDR, position: 'sticky', left: 0, zIndex: 3, width: NAME_W + URI_W }}
            >
              PCA RDL Property
            </TableCell>
            {slots.map((slot) => (
              <TableCell key={slot.id} colSpan={n} align="center" sx={{ ...HDR, ...SLOT_BORDER }}>
                <Typography variant="caption" fontWeight={700} display="block" noWrap>
                  {slot.company?.company_name}
                </Typography>
              </TableCell>
            ))}
          </TableRow>
          {/* Row 2 — Name | URI sub-headers + per-slot sub-column headers */}
          <TableRow>
            <TableCell sx={{ ...HDR, position: 'sticky', left: 0, zIndex: 3, width: NAME_W }}>
              Name
            </TableCell>
            <TableCell sx={{ ...HDR, position: 'sticky', left: (NAME_W-25), zIndex: 3, width: URI_W }}>
              URI
            </TableCell>
            {slots.map((slot) =>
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
              {/* PCA Name — sticky left col */}
              <TableCell sx={{ ...CELL, position: 'sticky', left: 0, zIndex: 1, bgcolor: 'background.paper', width: NAME_W }}>
                <Typography variant="body2" noWrap>{prop.pcaName}</Typography>
              </TableCell>
              {/* PCA URI — sticky second col, shows short ID as clickable link */}
              <TableCell sx={{ ...CELL, position: 'sticky', left: (NAME_W-25), zIndex: 1, bgcolor: 'background.paper', width: URI_W }}>
                {prop.pcaUri ? (
                  <Tooltip title={prop.pcaUri} placement="right" arrow>
                    <Typography
                      component="a"
                      href={prop.pcaUri}
                      target="_blank"
                      rel="noopener noreferrer"
                      variant="body2"
                      noWrap
                      sx={{ color: 'primary.main', textDecoration: 'none', cursor: 'pointer', '&:hover': { textDecoration: 'underline' } }}
                    >
                      {uriLabel(prop.pcaUri)}
                    </Typography>
                  </Tooltip>
                ) : (
                  <Typography variant="body2" color="text.disabled">—</Typography>
                )}
              </TableCell>
              {/* Per-slot data cells */}
              {slots.map((slot) => {
                const d = prop.slots[slot.id];
                return cols.map((col, ci) => {
                  const val = d?.[col.key] || '';
                  return (
                    <TableCell key={`${slot.id}-${col.key}`} sx={{ ...CELL, ...(ci === 0 ? SLOT_BORDER : {}), width: 130 }}>
                      {!d ? (
                        <Typography variant="body2" color="text.disabled" sx={{ fontStyle: 'italic' }}>N/A</Typography>
                      ) : col.key === 'internalUri' ? (
                        <Tooltip title={val} placement="top" arrow>
                          <Typography variant="body2" noWrap color={val ? 'text.primary' : 'text.disabled'}>
                            {val ? truncUri(val) : '—'}
                          </Typography>
                        </Tooltip>
                      ) : (
                        <Typography variant="body2" color={val ? 'text.primary' : 'text.disabled'} noWrap>
                          {val || '—'}
                        </Typography>
                      )}
                    </TableCell>
                  );
                });
              })}
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </TableContainer>
  );
};

// ─── Slot card (company picker only) ─────────────────────────────────────────

const SlotCard = ({ slot, availableCompanies, onCompanyChange, onRemove, canRemove }) => (
  <Paper sx={{ p: 2, width: 200, flexShrink: 0, position: 'relative' }} elevation={2}>
    {canRemove && (
      <IconButton size="small" onClick={onRemove} sx={{ position: 'absolute', top: 4, right: 4 }}>
        <DeleteIcon fontSize="small" />
      </IconButton>
    )}
    <Typography variant="subtitle2" fontWeight={700} sx={{ mb: 1.5, pr: 3 }}>Company</Typography>
    <Autocomplete
      options={availableCompanies}
      getOptionLabel={(o) => o.company_name}
      isOptionEqualToValue={(o, v) => o.company_id === v.company_id}
      value={slot.company}
      onChange={(_, v) => onCompanyChange(v)}
      size="small"
      renderInput={(params) => <TextField {...params} label="Select company" />}
    />
  </Paper>
);

// ─── Main page ────────────────────────────────────────────────────────────────

export const CrossCompanyComparison = ({ documentId, documentName }) => {
  const [companies, setCompanies] = useState([]);
  const [slots, setSlots] = useState(() => [makeSlot()]);
  const [contentJson, setContentJson] = useState(null);
  const [latestVersion, setLatestVersion] = useState(null);
  const [loadingContent, setLoadingContent] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [expandedClass, setExpandedClass] = useState(null);

  // Load all companies once
  useEffect(() => {
    authAPI.getCompaniesPublic()
      .then((res) => setCompanies(res.data || []))
      .catch(() => {});
  }, []);

  // Load latest version of the currently open document
  useEffect(() => {
    if (!documentId) {
      setContentJson(null);
      setLatestVersion(null);
      return;
    }
    setLoadingContent(true);
    setContentJson(null);
    setLatestVersion(null);
    versionsAPI.getLatestVersion(documentId)
      .then((res) => {
        setLatestVersion(res.data);
        setContentJson(res.data?.content_json || null);
      })
      .catch(() => {})
      .finally(() => setLoadingContent(false));
  }, [documentId]);

  const updateSlot = useCallback((slotId, updates) => {
    setSlots((prev) => prev.map((s) => (s.id === slotId ? { ...s, ...updates } : s)));
  }, []);

  const handleCompanyChange = useCallback((slotId, company) => {
    updateSlot(slotId, { company });
  }, [updateSlot]);

  const handleAddSlot = useCallback(() => {
    setSlots((prev) => [...prev, makeSlot()]);
  }, []);

  const handleRemoveSlot = useCallback((slotId) => {
    setSlots((prev) => prev.filter((s) => s.id !== slotId));
  }, []);

  // Set of company IDs already selected across all slots
  const selectedCompanyIds = useMemo(
    () => new Set(slots.map((s) => s.company?.company_id).filter(Boolean)),
    [slots],
  );

  // Available companies per slot — exclude companies picked in other slots
  const availableCompaniesFor = useCallback(
    (slot) => companies.filter(
      (c) => !selectedCompanyIds.has(c.company_id) || c.company_id === slot.company?.company_id,
    ),
    [companies, selectedCompanyIds],
  );

  // Extract each slot's data from the shared content_json
  const slotDataMap = useMemo(() => {
    if (!contentJson) return {};
    const map = {};
    slots.forEach((slot) => {
      if (slot.company) {
        map[slot.id] = extractSlotData(contentJson, slot.company.company_id);
      }
    });
    return map;
  }, [contentJson, slots]);

  // Build comparison matrix from all slots that have data
  const matrix = useMemo(() => {
    const loaded = slots.filter((s) => s.company && slotDataMap[s.id]?.length);
    if (!loaded.length) return [];
    const classMap = {};
    loaded.forEach((slot) => {
      (slotDataMap[slot.id] || []).forEach((cls) => {
        if (!classMap[cls.classUri]) {
          classMap[cls.classUri] = { classUri: cls.classUri, classLabel: cls.classLabel, qualities: {}, activities: {} };
        }
        const entry = classMap[cls.classUri];
        cls.qualities.forEach((q) => {
          if (!entry.qualities[q.pcaUri]) entry.qualities[q.pcaUri] = { pcaName: q.pcaName, pcaUri: q.pcaUri, slots: {} };
          entry.qualities[q.pcaUri].slots[slot.id] = { internalName: q.internalName, internalUri: q.internalUri, dataType: q.dataType, internalUnit: q.internalUnit };
        });
        cls.activities.forEach((a) => {
          if (!entry.activities[a.pcaUri]) entry.activities[a.pcaUri] = { pcaName: a.pcaName, pcaUri: a.pcaUri, slots: {} };
          entry.activities[a.pcaUri].slots[slot.id] = { internalName: a.internalName, internalUri: a.internalUri, returnType: a.returnType };
        });
      });
    });
    return Object.values(classMap);
  }, [slots, slotDataMap]);

  // Apply search filter
  const filteredMatrix = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    const withArrays = (cls) => ({
      ...cls,
      _qualities: Object.values(cls.qualities),
      _activities: Object.values(cls.activities),
    });
    if (!q) return matrix.map(withArrays);

    return matrix.flatMap((cls) => {
      const classMatches = cls.classLabel.toLowerCase().includes(q) || cls.classUri.toLowerCase().includes(q);
      const filterProps = (map) => {
        const all = Object.values(map);
        if (classMatches) return all;
        return all.filter((p) =>
          p.pcaName.toLowerCase().includes(q) ||
          (p.pcaUri || '').toLowerCase().includes(q) ||
          Object.values(p.slots).some((d) =>
            (d.internalName || '').toLowerCase().includes(q) ||
            (d.internalUri || '').toLowerCase().includes(q),
          ),
        );
      };
      const _qualities = filterProps(cls.qualities);
      const _activities = filterProps(cls.activities);
      if (!_qualities.length && !_activities.length) return [];
      return [{ ...cls, _qualities, _activities }];
    });
  }, [matrix, searchQuery]);

  // Slots to pass to PropTable (only those with a company + data)
  const loadedSlots = useMemo(
    () => slots.filter((s) => s.company && slotDataMap[s.id]),
    [slots, slotDataMap],
  );

  const hasData = filteredMatrix.length > 0;

  const handleExport = useCallback(() => {
    if (!hasData) return;
    const slotCols = loadedSlots.flatMap((s) => [
      `${s.company?.company_name} — Name`,
      `${s.company?.company_name} — URI`,
      `${s.company?.company_name} — Data Type`,
      `${s.company?.company_name} — Unit/Return`,
    ]);
    const rows = [['Class', 'PCA Property', 'PCA URI', 'Type', ...slotCols]];
    filteredMatrix.forEach((cls) => {
      cls._qualities.forEach((q) => {
        rows.push([cls.classLabel, q.pcaName, q.pcaUri, 'Quality',
          ...loadedSlots.flatMap((s) => { const d = q.slots[s.id]; return [d?.internalName || '', d?.internalUri || '', d?.dataType || '', d?.internalUnit || '']; })]);
      });
      cls._activities.forEach((a) => {
        rows.push([cls.classLabel, a.pcaName, a.pcaUri, 'Activity',
          ...loadedSlots.flatMap((s) => { const d = a.slots[s.id]; return [d?.internalName || '', d?.internalUri || '', '', d?.returnType || '']; })]);
      });
    });
    const csv = rows.map((r) => r.map((c) => `"${String(c).replace(/"/g, '""')}"`).join(',')).join('\n');
    const url = URL.createObjectURL(new Blob([csv], { type: 'text/csv' }));
    const link = window.document.createElement('a');
    link.href = url;
    link.download = 'cross_company_comparison.csv';
    window.document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
  }, [filteredMatrix, loadedSlots, hasData]);

  return (
    <Box sx={{ height: 'calc(100vh - 120px)', display: 'flex', flexDirection: 'column' }}>
      {/* Header */}
      <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 2 }}>
        <Box>
          <Typography variant="h4" fontWeight="bold">Cross-Company Comparison</Typography>
          {documentId && (
            <Typography variant="body2" color="text.secondary" sx={{ mt: 0.5 }}>
              {documentName}
              {latestVersion && (
                <> &nbsp;·&nbsp; <strong>v{latestVersion.version}</strong> (latest)</>
              )}
              {loadingContent && (
                <> &nbsp;<CircularProgress size={12} sx={{ verticalAlign: 'middle' }} /></>
              )}
            </Typography>
          )}
        </Box>
        <Button variant="outlined" startIcon={<DownloadIcon />} disabled={!hasData} onClick={handleExport}>
          Export CSV
        </Button>
      </Box>

      {/* No document open */}
      {!documentId && (
        <Alert severity="info" sx={{ mb: 2 }}>
          Open a document in the editor first — comparison uses the latest saved version of the active document.
        </Alert>
      )}

      {/* Slot cards + Add button */}
      {documentId && (
        <Box sx={{ display: 'flex', gap: 2, mb: 2, flexWrap: 'wrap', alignItems: 'flex-start' }}>
          {slots.map((slot) => (
            <SlotCard
              key={slot.id}
              slot={slot}
              availableCompanies={availableCompaniesFor(slot)}
              onCompanyChange={(company) => handleCompanyChange(slot.id, company)}
              onRemove={() => handleRemoveSlot(slot.id)}
              canRemove={slots.length > 1}
            />
          ))}
          {slots.length < 5 && (
            <Button
              variant="outlined"
              startIcon={<AddIcon />}
              onClick={handleAddSlot}
              sx={{ alignSelf: 'center' }}
            >
              Add Company
            </Button>
          )}
        </Box>
      )}

      {/* Search */}
      {documentId && (
        <TextField
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          placeholder="Filter by class, quality/activity name (PCA RDL or internal), or URI…"
          size="small"
          fullWidth
          sx={{ mb: 2 }}
          InputProps={{
            startAdornment: (
              <InputAdornment position="start"><SearchIcon fontSize="small" /></InputAdornment>
            ),
          }}
        />
      )}

      {/* Empty states */}
      {documentId && !loadingContent && !hasData && loadedSlots.length === 0 && (
        <Alert severity="info">
          Select companies above — comparison updates automatically.
        </Alert>
      )}
      {documentId && !loadingContent && !hasData && loadedSlots.length > 0 && (
        <Alert severity="info">
          No mapped properties found{searchQuery ? ' matching the search' : ' for the selected companies'}.
        </Alert>
      )}

      {/* Comparison results */}
      {hasData && (
        <Box sx={{ flex: 1, overflowY: 'auto' }}>
          {filteredMatrix.map((cls) => (
            <Accordion
              key={cls.classUri}
              expanded={expandedClass === cls.classUri}
              onChange={(_, open) => setExpandedClass(open ? cls.classUri : null)}
              sx={{ mb: 1, '&:before': { display: 'none' } }}
            >
              <AccordionSummary expandIcon={<ExpandMoreIcon />} sx={{ bgcolor: '#f8fafc', borderBottom: '1px solid #e2e8f0' }}>
                <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5 }}>
                  <Tooltip title={cls.classUri} placement="right" arrow>
                    <Typography fontWeight="bold">{cls.classLabel}</Typography>
                  </Tooltip>
                  {cls._qualities.length > 0 && (
                    <Chip label={`${cls._qualities.length} Q`} size="small" color="primary" variant="outlined" />
                  )}
                  {cls._activities.length > 0 && (
                    <Chip label={`${cls._activities.length} A`} size="small" color="secondary" variant="outlined" />
                  )}
                </Box>
              </AccordionSummary>

              <AccordionDetails sx={{ p: 0 }}>
                {cls._qualities.length > 0 && (
                  <>
                    <Box sx={{ px: 2, py: 0.75, bgcolor: '#eff6ff', borderBottom: '1px solid #e2e8f0' }}>
                      <Typography variant="caption" fontWeight={700} color="primary.main">
                        Quality Properties
                      </Typography>
                    </Box>
                    <PropTable properties={cls._qualities} slots={loadedSlots} type="quality" />
                  </>
                )}
                {cls._activities.length > 0 && (
                  <>
                    <Box sx={{ px: 2, py: 0.75, bgcolor: '#faf5ff', borderBottom: '1px solid #e2e8f0' }}>
                      <Typography variant="caption" fontWeight={700} color="secondary.main">
                        Activities
                      </Typography>
                    </Box>
                    <PropTable properties={cls._activities} slots={loadedSlots} type="activity" />
                  </>
                )}
              </AccordionDetails>
            </Accordion>
          ))}
        </Box>
      )}
    </Box>
  );
};
