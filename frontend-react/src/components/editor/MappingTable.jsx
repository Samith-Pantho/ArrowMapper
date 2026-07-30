import React, { useRef, useEffect, useState } from 'react';
import {
  Table, TableBody, TableCell, TableContainer, TableHead, TableRow,
  TextField, Select, MenuItem, Box, Button, Typography,
  CircularProgress, Link, Checkbox, Tooltip,
} from '@mui/material';
import { ErrorOutline as ErrorIcon, WarningAmber as WarningIcon } from '@mui/icons-material';

const DATA_TYPES = ['string', 'integer', 'float', 'boolean', 'date', 'dateTime', 'anyURI'];

const extractId = (uri) => {
  if (!uri) return '';
  return uri.split('/').pop() || uri;
};

const GH_BASE = { fontWeight: 700, fontSize: '0.72rem', textAlign: 'center', py: 0.75, borderBottom: '1px solid #cbd5e1' };
const PCA_GH = { ...GH_BASE, backgroundColor: '#f1f5f9', borderRight: '2px solid #cbd5e1' };
const INT_GH = { ...GH_BASE, backgroundColor: '#eff6ff' };

const CH_BASE = { fontWeight: 600, fontSize: '0.69rem', color: '#64748b', py: 0.5, whiteSpace: 'nowrap' };
const PCA_CH = { ...CH_BASE, backgroundColor: '#f8fafc' };
const PCA_CH_LAST = { ...PCA_CH, borderRight: '2px solid #cbd5e1' };
const INT_CH = { ...CH_BASE, backgroundColor: '#eff6ff' };
const INT_CH_LAST = { ...INT_CH };

const RO = { backgroundColor: '#f8fafc', fontSize: '0.8rem', py: 0.5, px: 1 };
const RO_LAST = { ...RO, borderRight: '2px solid #e2e8f0' };
const ED = { backgroundColor: '#fff', py: 0.25, px: 0.5 };
const ED_LAST = { ...ED, borderRight: '2px solid #e2e8f0' };

const inputSx = { fontSize: '0.8rem', padding: '2px 6px' };

const buildValidationPayload = (row, type) => {
  if (type === 'quality') {
    return {
      row_id: row.id,
      type: 'Quality',
      company_mapping_quality_name: row.internalName || '',
      company_mapping_quality_uri: row.internalUri || '',
      company_mapping_quality_data_type: row.dataType || '',
      company_mapping_quality_unit: row.internalUnit || '',
    };
  }
  return {
    row_id: row.id,
    type: 'Activity',
    company_mapping_potential_name: row.internalName || '',
    company_mapping_potential_uri: row.internalUri || '',
    company_mapping_potential_return_type: row.returnType || '',
  };
};

const ValidationBadge = ({ loading, errors = [], warnings = [] }) => {
  if (loading) return <CircularProgress size={12} sx={{ ml: 0.5 }} />;
  if (errors.length) {
    return (
      <Tooltip title={errors.map((e) => e.message).join('; ')}>
        <ErrorIcon color="error" sx={{ fontSize: 16, ml: 0.5 }} />
      </Tooltip>
    );
  }
  if (warnings.length) {
    return (
      <Tooltip title={warnings.map((w) => w.message).join('; ')}>
        <WarningIcon color="warning" sx={{ fontSize: 16, ml: 0.5 }} />
      </Tooltip>
    );
  }
  return null;
};

const FOCUS_ROW_BG = '#fef9c3';
const FOCUS_CELL_BG = '#fde68a';
const FOCUS_CELL_OUTLINE = 'inset 0 0 0 2px #f59e0b';
const MAPPED_ROW_BG = 'rgba(34, 197, 94, 0.07)';

export const MappingTable = ({
  type,
  rows = [],
  loading = false,
  onRowsChange,
  selectedIds = new Set(),
  onSelectionChange,
  focusedRowId = null,
  focusedField = null,
  readOnly = false,
  onValidateRow = null,
}) => {
  const focusedRowRef = useRef(null);
  const [validation, setValidation] = useState({});

  const runValidation = async (row) => {
    if (!onValidateRow) return;
    setValidation((v) => ({ ...v, [row.id]: { ...(v[row.id] || {}), loading: true } }));
    try {
      const result = await onValidateRow(buildValidationPayload(row, type));
      setValidation((v) => ({
        ...v,
        [row.id]: { loading: false, errors: result?.errors || [], warnings: result?.warnings || [] },
      }));
    } catch {
      setValidation((v) => ({ ...v, [row.id]: { loading: false, errors: [], warnings: [] } }));
    }
  };

  const fieldIssues = (rowId, field) => {
    const v = validation[rowId];
    return {
      loading: !!v?.loading,
      errors: (v?.errors || []).filter((e) => e.field === field),
      warnings: (v?.warnings || []).filter((w) => w.field === field),
    };
  };

  useEffect(() => {
    if (focusedRowId && focusedRowRef.current) {
      focusedRowRef.current.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }
  }, [focusedRowId]);

  const allSelected = rows.length > 0 && selectedIds.size === rows.length;
  const someSelected = selectedIds.size > 0 && !allSelected;

  const toggleSelect = (id) => {
    const next = new Set(selectedIds);
    if (next.has(id)) next.delete(id); else next.add(id);
    onSelectionChange?.(next);
  };

  const handleSelectAll = () =>
    onSelectionChange?.(allSelected ? new Set() : new Set(rows.map((r) => r.id)));

  const update = (id, field, val) =>
    onRowsChange?.(rows.map((r) => (r.id === id ? { ...r, [field]: val } : r)));

  const addRow = () => {
    const base = { id: `custom-${Date.now()}`, pcaName: '', pcaUri: '', confidence: null, status: '' };
    const extra =
      type === 'quality'
        ? { symbol: '', uom: '', uomLabel: '', uomSymbol: '', internalName: '', internalUri: '', internalUnit: '', dataType: '' }
        : { internalName: '', internalUri: '', returnType: '' };
    onRowsChange?.([...rows, { ...base, ...extra }]);
  };

  if (loading) {
    return (
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, py: 3, color: 'text.secondary' }}>
        <CircularProgress size={18} />
        <Typography variant="body2">Loading…</Typography>
      </Box>
    );
  }

  if (rows.length === 0) {
    return (
      <Box>
        <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>
          No {type === 'quality' ? 'quality' : 'activity'} properties found for this class.
        </Typography>
        {!readOnly && (
          <Button variant="text" sx={{ color: 'primary.main', fontWeight: 700, textTransform: 'none', p: 0 }} onClick={addRow}>
            + Add custom row
          </Button>
        )}
      </Box>
    );
  }

  const checkboxCellSx = {
    width: 36,
    px: 0.5,
    textAlign: 'center',
    backgroundColor: '#f8fafc',
    borderBottom: '1px solid #e2e8f0',
  };

  // In read-only mode: internal fields render as plain text using the RO style
  const InternalText = ({ value, sx }) => (
    <Typography variant="body2" sx={{ fontSize: '0.8rem', color: value ? 'text.primary' : 'text.disabled', ...sx }}>
      {value || '—'}
    </Typography>
  );

  return (
    <Box sx={{ mb: 1 }}>
      <TableContainer sx={{ maxHeight: 360, overflow: 'auto', border: '1px solid #e2e8f0', borderRadius: 1 }}>
        <Table size="small">
          <TableHead>
            <TableRow>
              {!readOnly && (
                <TableCell
                  rowSpan={2}
                  sx={{ ...checkboxCellSx, verticalAlign: 'middle', borderRight: '1px solid #e2e8f0' }}
                >
                  <Checkbox
                    size="small"
                    checked={allSelected}
                    indeterminate={someSelected}
                    onChange={handleSelectAll}
                  />
                </TableCell>
              )}
              <TableCell colSpan={type === 'quality' ? 6 : 2} sx={PCA_GH}>PCA RDL</TableCell>
              <TableCell colSpan={type === 'quality' ? 4 : 3} sx={INT_GH}>Internal</TableCell>
            </TableRow>
            <TableRow>
              {type === 'quality' ? (
                <>
                  <TableCell sx={PCA_CH}>Name</TableCell>
                  <TableCell sx={PCA_CH}>URL</TableCell>
                  <TableCell sx={PCA_CH}>Symbol</TableCell>
                  <TableCell sx={PCA_CH}>Unit</TableCell>
                  <TableCell sx={PCA_CH}>Unit Details</TableCell>
                  <TableCell sx={PCA_CH_LAST}>Unit URI</TableCell>
                  <TableCell sx={INT_CH}>Name</TableCell>
                  <TableCell sx={INT_CH}>URI</TableCell>
                  <TableCell sx={INT_CH}>Unit</TableCell>
                  <TableCell sx={INT_CH_LAST}>Data Type</TableCell>
                </>
              ) : (
                <>
                  <TableCell sx={PCA_CH}>Name</TableCell>
                  <TableCell sx={PCA_CH_LAST}>URI</TableCell>
                  <TableCell sx={INT_CH}>Name</TableCell>
                  <TableCell sx={INT_CH}>URI</TableCell>
                  <TableCell sx={INT_CH_LAST}>Return Type</TableCell>
                </>
              )}
            </TableRow>
          </TableHead>
          <TableBody>
            {rows.map((row) => {
              const isSelected = selectedIds.has(row.id);
              const isFocused = row.id === focusedRowId;

              const cellSx = (base, field) => {
                if (!isFocused) return base;
                if (field && field === focusedField) {
                  return { ...base, backgroundColor: `${FOCUS_CELL_BG} !important`, boxShadow: FOCUS_CELL_OUTLINE };
                }
                return { ...base, backgroundColor: `${FOCUS_ROW_BG} !important` };
              };

              return (
                <TableRow
                  key={row.id}
                  ref={isFocused ? focusedRowRef : null}
                  hover
                  selected={!readOnly && isSelected}
                  sx={row.isMapped && !isFocused ? { backgroundColor: `${MAPPED_ROW_BG} !important` } : undefined}
                >
                  {!readOnly && (
                    <TableCell sx={{ ...checkboxCellSx, borderRight: '1px solid #e2e8f0' }}>
                      <Checkbox
                        size="small"
                        checked={isSelected}
                        onChange={() => toggleSelect(row.id)}
                      />
                    </TableCell>
                  )}
                  {type === 'quality' ? (
                    <>
                      <TableCell sx={cellSx(RO, 'pcaName')}>{row.pcaName || '—'}</TableCell>
                      <TableCell sx={cellSx(RO, 'pcaUri')}>
                        {row.pcaUri ? (
                          <Link href={row.pcaUri} target="_blank" rel="noopener" underline="hover" fontSize="0.8rem">
                            {extractId(row.pcaUri)}
                          </Link>
                        ) : '—'}
                      </TableCell>
                      <TableCell sx={cellSx(RO, 'symbol')}>{row.symbol || '—'}</TableCell>
                      <TableCell sx={cellSx(RO, 'uomSymbol')}>{row.uomSymbol || '—'}</TableCell>
                      <TableCell sx={cellSx(RO, 'uomLabel')}>{row.uomLabel || '—'}</TableCell>
                      <TableCell sx={cellSx(RO_LAST, 'uom')}>
                        {row.uom ? (
                          <Link href={row.uom} target="_blank" rel="noopener" underline="hover" fontSize="0.8rem">
                            {extractId(row.uom)}
                          </Link>
                        ) : '—'}
                      </TableCell>
                      {readOnly ? (
                        <>
                          <TableCell sx={cellSx(RO, 'internalName')}><InternalText value={row.internalName} /></TableCell>
                          <TableCell sx={cellSx(RO, 'internalUri')}><InternalText value={row.internalUri} /></TableCell>
                          <TableCell sx={cellSx(RO, 'internalUnit')}><InternalText value={row.internalUnit} /></TableCell>
                          <TableCell sx={cellSx(RO_LAST, 'dataType')}><InternalText value={row.dataType} /></TableCell>
                        </>
                      ) : (
                        <>
                          <TableCell sx={cellSx(ED, 'internalName')}>
                            <Box sx={{ display: 'flex', alignItems: 'center' }}>
                              <TextField
                                size="small"
                                value={row.internalName || ''}
                                onChange={(e) => update(row.id, 'internalName', e.target.value)}
                                onBlur={() => runValidation(row)}
                                error={fieldIssues(row.id, 'name').errors.length > 0}
                                sx={{ width: 120 }}
                                inputProps={{ style: inputSx }}
                              />
                              <ValidationBadge {...fieldIssues(row.id, 'name')} />
                            </Box>
                          </TableCell>
                          <TableCell sx={cellSx(ED, 'internalUri')}>
                            <Box sx={{ display: 'flex', alignItems: 'center' }}>
                              <TextField
                                size="small"
                                value={row.internalUri || ''}
                                onChange={(e) => update(row.id, 'internalUri', e.target.value)}
                                onBlur={() => runValidation(row)}
                                error={fieldIssues(row.id, 'uri').errors.length > 0}
                                sx={{ width: 160 }}
                                inputProps={{ style: inputSx }}
                              />
                              <ValidationBadge {...fieldIssues(row.id, 'uri')} />
                            </Box>
                          </TableCell>
                          <TableCell sx={cellSx(ED, 'internalUnit')}>
                            <Box sx={{ display: 'flex', alignItems: 'center' }}>
                              <TextField
                                size="small"
                                value={row.internalUnit || ''}
                                onChange={(e) => update(row.id, 'internalUnit', e.target.value)}
                                onBlur={() => runValidation(row)}
                                sx={{ width: 90 }}
                                inputProps={{ style: inputSx }}
                              />
                              <ValidationBadge {...fieldIssues(row.id, 'unit')} />
                            </Box>
                          </TableCell>
                          <TableCell sx={cellSx(ED_LAST, 'dataType')}>
                            <Box sx={{ display: 'flex', alignItems: 'center' }}>
                              <Select
                                size="small"
                                value={row.dataType || ''}
                                onChange={(e) => update(row.id, 'dataType', e.target.value)}
                                onBlur={() => runValidation(row)}
                                error={fieldIssues(row.id, 'data_type').errors.length > 0}
                                displayEmpty
                                sx={{ width: 110, fontSize: '0.8rem', '& .MuiSelect-select': { py: '2px', px: '6px' } }}
                              >
                                <MenuItem value=""><em style={{ fontSize: '0.8rem' }}>— select —</em></MenuItem>
                                {DATA_TYPES.map((dt) => (
                                  <MenuItem key={dt} value={dt} sx={{ fontSize: '0.8rem' }}>{dt}</MenuItem>
                                ))}
                              </Select>
                              <ValidationBadge {...fieldIssues(row.id, 'data_type')} />
                            </Box>
                          </TableCell>
                        </>
                      )}
                    </>
                  ) : (
                    <>
                      <TableCell sx={cellSx(RO, 'pcaName')}>{row.pcaName || '—'}</TableCell>
                      <TableCell sx={cellSx(RO_LAST, 'pcaUri')}>
                        {row.pcaUri ? (
                          <Link href={row.pcaUri} target="_blank" rel="noopener" underline="hover" fontSize="0.8rem">
                            {extractId(row.pcaUri)}
                          </Link>
                        ) : '—'}
                      </TableCell>
                      {readOnly ? (
                        <>
                          <TableCell sx={cellSx(RO, 'internalName')}><InternalText value={row.internalName} /></TableCell>
                          <TableCell sx={cellSx(RO, 'internalUri')}><InternalText value={row.internalUri} /></TableCell>
                          <TableCell sx={cellSx(RO_LAST, 'returnType')}><InternalText value={row.returnType} /></TableCell>
                        </>
                      ) : (
                        <>
                          <TableCell sx={cellSx(ED, 'internalName')}>
                            <Box sx={{ display: 'flex', alignItems: 'center' }}>
                              <TextField
                                size="small"
                                value={row.internalName || ''}
                                onChange={(e) => update(row.id, 'internalName', e.target.value)}
                                onBlur={() => runValidation(row)}
                                error={fieldIssues(row.id, 'name').errors.length > 0}
                                sx={{ width: 120 }}
                                inputProps={{ style: inputSx }}
                              />
                              <ValidationBadge {...fieldIssues(row.id, 'name')} />
                            </Box>
                          </TableCell>
                          <TableCell sx={cellSx(ED, 'internalUri')}>
                            <Box sx={{ display: 'flex', alignItems: 'center' }}>
                              <TextField
                                size="small"
                                value={row.internalUri || ''}
                                onChange={(e) => update(row.id, 'internalUri', e.target.value)}
                                onBlur={() => runValidation(row)}
                                error={fieldIssues(row.id, 'uri').errors.length > 0}
                                sx={{ width: 160 }}
                                inputProps={{ style: inputSx }}
                              />
                              <ValidationBadge {...fieldIssues(row.id, 'uri')} />
                            </Box>
                          </TableCell>
                          <TableCell sx={cellSx(ED_LAST, 'returnType')}>
                            <Box sx={{ display: 'flex', alignItems: 'center' }}>
                              <TextField
                                size="small"
                                value={row.returnType || ''}
                                onChange={(e) => update(row.id, 'returnType', e.target.value)}
                                onBlur={() => runValidation(row)}
                                error={fieldIssues(row.id, 'return_type').errors.length > 0}
                                sx={{ width: 120 }}
                                inputProps={{ style: inputSx }}
                              />
                              <ValidationBadge {...fieldIssues(row.id, 'return_type')} />
                            </Box>
                          </TableCell>
                        </>
                      )}
                    </>
                  )}
                </TableRow>
              );
            })}
          </TableBody>
        </Table>
      </TableContainer>
      {!readOnly && (
        <Button variant="text" sx={{ mt: 0.5, color: 'primary.main', fontWeight: 700, textTransform: 'none' }} onClick={addRow}>
          + Add custom row
        </Button>
      )}
    </Box>
  );
};
