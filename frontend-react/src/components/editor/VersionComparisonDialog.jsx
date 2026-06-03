import React, { useEffect, useMemo, useRef, useState } from 'react';
import {
  Box,
  Chip,
  CircularProgress,
  Dialog,
  DialogContent,
  DialogTitle,
  Divider,
  FormControl,
  IconButton,
  InputLabel,
  MenuItem,
  Select,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableRow,
  Tooltip,
  Typography,
} from '@mui/material';
import {
  Close as CloseIcon,
  OpenInFull as FullscreenIcon,
  FullscreenExit as ExitFullscreenIcon,
  ArrowBackIosNew as PrevIcon,
  ArrowForwardIos as NextIcon,
  CompareArrows as CompareIcon,
} from '@mui/icons-material';

// ─── Colour tokens ────────────────────────────────────────────────────────────
const DIFF = {
  added:     { bg: 'rgba(198,239,206,0.65)', border: '#43a047', text: '#1b5e20', label: 'Added' },
  removed:   { bg: 'rgba(255,199,206,0.65)', border: '#e53935', text: '#b71c1c', label: 'Removed' },
  modified:  { bg: 'rgba(255,249,196,0.75)', border: '#fb8c00', text: '#e65100', label: 'Modified' },
  unchanged: { bg: 'transparent',            border: '#e0e0e0', text: 'inherit', label: '' },
  empty:     { bg: '#f5f5f5', text: '#bdbdbd' },
};

// ─── Editable field columns (the ones that can differ between versions) ────────
const QUALITY_EDIT = [
  { key: 'internalName', label: 'Internal Name', w: '9%' },
  { key: 'internalUri',  label: 'URI',            w: '9%' },
  { key: 'internalUnit', label: 'Unit',            w: '7%' },
  { key: 'dataType',     label: 'Data Type',              w: '7%' },
];

const ACTIVITY_EDIT = [
  { key: 'internalName', label: 'Internal Name', w: '12%' },
  { key: 'internalUri',  label: 'URI',            w: '12%' },
  { key: 'returnType',   label: 'Return Type',    w: '10%' },
];

// ─── Helpers ──────────────────────────────────────────────────────────────────
const getPcaLabel = (pcaClass) => pcaClass?.classLabel || pcaClass?.classUri || null;
const getPcaUri   = (pcaClass) => (typeof pcaClass === 'string' ? pcaClass : pcaClass?.classUri) || '';

const rowsModified = (base, target, editCols) =>
  editCols.some((c) => (base[c.key] || '') !== (target[c.key] || ''));

const diffRowSet = (baseRows, targetRows, editCols) => {
  const baseByKey = new Map();
  baseRows.forEach((r, i) => baseByKey.set(r.pcaUri || `__pos_${i}`, r));

  const result = [];
  const usedKeys = new Set();

  targetRows.forEach((targetRow, i) => {
    const key = targetRow.pcaUri || `__pos_${i}`;
    const baseRow = baseByKey.get(key);
    if (!baseRow) {
      result.push({ status: 'added', base: null, target: targetRow });
    } else {
      usedKeys.add(key);
      result.push({ status: rowsModified(baseRow, targetRow, editCols) ? 'modified' : 'unchanged', base: baseRow, target: targetRow });
    }
  });

  baseRows.forEach((baseRow, i) => {
    const key = baseRow.pcaUri || `__pos_${i}`;
    if (!usedKeys.has(key)) result.push({ status: 'removed', base: baseRow, target: null });
  });

  return result;
};

const buildDiffs = (baseSections, targetSections) => {
  const baseByUri  = new Map(baseSections.map((s) => [getPcaUri(s.pcaClass) || s.id, s]));
  const targetByUri = new Map(targetSections.map((s) => [getPcaUri(s.pcaClass) || s.id, s]));

  const seen = new Set();
  const uris = [
    ...baseSections.map((s) => getPcaUri(s.pcaClass) || s.id),
    ...targetSections.map((s) => getPcaUri(s.pcaClass) || s.id).filter((u) => !baseByUri.has(u)),
  ];

  return uris.reduce((acc, uri) => {
    if (seen.has(uri)) return acc;
    seen.add(uri);

    const base   = baseByUri.get(uri);
    const target = targetByUri.get(uri);

    if (!base) {
      acc.push({
        classUri: uri, classLabel: getPcaLabel(target.pcaClass) || uri, status: 'added',
        qualityDiffs:  diffRowSet([], target.qualities  || [], QUALITY_EDIT),
        activityDiffs: diffRowSet([], target.activities || [], ACTIVITY_EDIT),
      });
    } else if (!target) {
      acc.push({
        classUri: uri, classLabel: getPcaLabel(base.pcaClass) || uri, status: 'removed',
        qualityDiffs:  diffRowSet(base.qualities  || [], [], QUALITY_EDIT),
        activityDiffs: diffRowSet(base.activities || [], [], ACTIVITY_EDIT),
      });
    } else {
      const qualityDiffs  = diffRowSet(base.qualities  || [], target.qualities  || [], QUALITY_EDIT);
      const activityDiffs = diffRowSet(base.activities || [], target.activities || [], ACTIVITY_EDIT);
      const hasChange = qualityDiffs.some((r) => r.status !== 'unchanged') || activityDiffs.some((r) => r.status !== 'unchanged');
      acc.push({
        classUri: uri, classLabel: getPcaLabel(base.pcaClass) || uri,
        status: hasChange ? 'modified' : 'unchanged',
        qualityDiffs, activityDiffs,
      });
    }
    return acc;
  }, []);
};

// ─── Side-by-side diff table ──────────────────────────────────────────────────
// One row per quality/activity; left-side fields on the left half, right-side fields on the right.
// isLeftNewer: when true, left=newer version and right=older version.
// In buildDiffs, base=older and target=newer regardless of display side.
const SideBySideTable = ({ rows, editCols, sectionStatus, baseLabel, targetLabel, isLeftNewer }) => {
  if (!rows.length) return null;

  // For fully-added / fully-removed sections, override each row's status
  const effectiveRowStatus = (row) =>
    (sectionStatus === 'added' || sectionStatus === 'removed') ? sectionStatus : row.status;

  // status: 'added' = exists only in newer (row.target); 'removed' = exists only in older (row.base)
  // isLeftNewer: left = newer (row.target), right = older (row.base)
  // !isLeftNewer: left = older (row.base), right = newer (row.target)

  const leftCellSx = (status, fieldKey, row) => {
    if (isLeftNewer) {
      // left = newer side
      if (status === 'removed') return { bgcolor: DIFF.empty.bg, color: DIFF.empty.text };
      if (status === 'added')   return { bgcolor: DIFF.added.bg, color: DIFF.added.text };
      if (status === 'modified') {
        const changed = (row.base?.[fieldKey] || '') !== (row.target?.[fieldKey] || '');
        return changed ? { bgcolor: DIFF.added.bg, color: DIFF.added.text } : {};
      }
    } else {
      // left = older side
      if (status === 'added')   return { bgcolor: DIFF.empty.bg, color: DIFF.empty.text };
      if (status === 'removed') return { bgcolor: DIFF.removed.bg, color: DIFF.removed.text, textDecoration: 'line-through' };
      if (status === 'modified') {
        const changed = (row.base?.[fieldKey] || '') !== (row.target?.[fieldKey] || '');
        return changed ? { bgcolor: DIFF.removed.bg, color: DIFF.removed.text, textDecoration: 'line-through' } : {};
      }
    }
    return {};
  };

  const rightCellSx = (status, fieldKey, row) => {
    if (isLeftNewer) {
      // right = older side
      if (status === 'added')   return { bgcolor: DIFF.empty.bg, color: DIFF.empty.text };
      if (status === 'removed') return { bgcolor: DIFF.removed.bg, color: DIFF.removed.text, textDecoration: 'line-through' };
      if (status === 'modified') {
        const changed = (row.base?.[fieldKey] || '') !== (row.target?.[fieldKey] || '');
        return changed ? { bgcolor: DIFF.removed.bg, color: DIFF.removed.text, textDecoration: 'line-through' } : {};
      }
    } else {
      // right = newer side
      if (status === 'removed') return { bgcolor: DIFF.empty.bg, color: DIFF.empty.text };
      if (status === 'added')   return { bgcolor: DIFF.added.bg, color: DIFF.added.text };
      if (status === 'modified') {
        const changed = (row.base?.[fieldKey] || '') !== (row.target?.[fieldKey] || '');
        return changed ? { bgcolor: DIFF.added.bg, color: DIFF.added.text } : {};
      }
    }
    return {};
  };

  const rowBg = (status) => {
    if (status === 'added')    return 'rgba(198,239,206,0.15)';
    if (status === 'removed')  return 'rgba(255,199,206,0.15)';
    if (status === 'modified') return 'rgba(255,249,196,0.2)';
    return 'transparent';
  };

  // Column header colours: newer side = green, older side = red
  const leftHeaderColor  = isLeftNewer ? DIFF.added.text   : DIFF.removed.text;
  const leftHeaderBg     = isLeftNewer ? 'rgba(198,239,206,0.25)' : 'rgba(255,199,206,0.25)';
  const rightHeaderColor = isLeftNewer ? DIFF.removed.text : DIFF.added.text;
  const rightHeaderBg    = isLeftNewer ? 'rgba(255,199,206,0.25)' : 'rgba(198,239,206,0.25)';

  // Left cell shows newer data when isLeftNewer, older data otherwise
  const leftVal  = (row, key) => isLeftNewer ? (row.target?.[key] || '—') : (row.base?.[key] || '—');
  const rightVal = (row, key) => isLeftNewer ? (row.base?.[key]   || '—') : (row.target?.[key] || '—');

  // Determine which statuses produce an empty placeholder on each side
  const leftIsEmpty  = (status) => isLeftNewer ? status === 'removed' : status === 'added';
  const rightIsEmpty = (status) => isLeftNewer ? status === 'added'   : status === 'removed';

  const sharedCell = { py: '3px', fontSize: '0.72rem', wordBreak: 'break-all', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' };

  return (
    <Box sx={{ overflowX: 'auto', border: '1px solid', borderColor: 'divider', borderRadius: 1, mt: 0.5 }}>
      <Table size="small" sx={{ tableLayout: 'fixed', minWidth: 700 }}>
        <TableHead>
          {/* Group row: left label | right label */}
          <TableRow sx={{ bgcolor: '#f0f0f0' }}>
            <TableCell rowSpan={2} sx={{ width: '18%', py: '4px', fontWeight: 700, fontSize: '0.68rem', color: 'text.secondary', textTransform: 'uppercase', borderRight: '1px solid #e0e0e0' }}>
              PCA Property
            </TableCell>
            <TableCell
              colSpan={editCols.length}
              sx={{ py: '3px', fontWeight: 700, fontSize: '0.67rem', color: leftHeaderColor, bgcolor: leftHeaderBg, textTransform: 'uppercase', letterSpacing: 0.3, borderRight: '2px solid #e0e0e0' }}
            >
              ← {baseLabel}
            </TableCell>
            <TableCell
              colSpan={editCols.length}
              sx={{ py: '3px', fontWeight: 700, fontSize: '0.67rem', color: rightHeaderColor, bgcolor: rightHeaderBg, textTransform: 'uppercase', letterSpacing: 0.3 }}
            >
              → {targetLabel}
            </TableCell>
          </TableRow>
          {/* Field label row */}
          <TableRow sx={{ bgcolor: '#f8fafc' }}>
            {editCols.map((c, i) => (
              <TableCell key={`lh-${c.key}`} sx={{ width: c.w, py: '3px', fontSize: '0.65rem', color: 'text.secondary', fontWeight: 600, borderRight: i === editCols.length - 1 ? '2px solid #e0e0e0' : undefined }}>
                {c.label}
              </TableCell>
            ))}
            {editCols.map((c) => (
              <TableCell key={`rh-${c.key}`} sx={{ width: c.w, py: '3px', fontSize: '0.65rem', color: 'text.secondary', fontWeight: 600 }}>
                {c.label}
              </TableCell>
            ))}
          </TableRow>
        </TableHead>

        <TableBody>
          {rows.map((row, i) => {
            const status = effectiveRowStatus(row);
            const pcaName = (row.target ?? row.base)?.pcaName || '—';
            return (
              <TableRow key={i} sx={{ bgcolor: rowBg(status) }}>
                {/* PCA Name (shared identifier) */}
                <TableCell sx={{ ...sharedCell, fontWeight: 500, color: 'text.secondary', borderRight: '1px solid #e0e0e0', maxWidth: 0 }}>
                  {pcaName}
                </TableCell>

                {/* Left side */}
                {editCols.map((c, ci) => (
                  <TableCell
                    key={`l-${c.key}`}
                    sx={{ ...sharedCell, ...leftCellSx(status, c.key, row), borderRight: ci === editCols.length - 1 ? '2px solid #e0e0e0' : undefined, maxWidth: 0 }}
                  >
                    {leftIsEmpty(status) ? '—' : leftVal(row, c.key)}
                  </TableCell>
                ))}

                {/* Right side */}
                {editCols.map((c) => (
                  <TableCell key={`r-${c.key}`} sx={{ ...sharedCell, ...rightCellSx(status, c.key, row), maxWidth: 0 }}>
                    {rightIsEmpty(status) ? '—' : rightVal(row, c.key)}
                  </TableCell>
                ))}
              </TableRow>
            );
          })}
        </TableBody>
      </Table>
    </Box>
  );
};

// ─── Section block ─────────────────────────────────────────────────────────────
// status: 'added' = section exists only in newer; 'removed' = exists only in older.
// isLeftNewer: left = newer, right = older.
const SectionBlock = ({ diff, sectionRef, baseLabel, targetLabel, isLeftNewer }) => {
  const { status, classLabel, qualityDiffs, activityDiffs } = diff;
  const style = DIFF[status];

  // Which display side is empty (no data) for added/removed sections?
  const leftIsEmpty  = isLeftNewer ? status === 'removed' : status === 'added';
  const rightIsEmpty = isLeftNewer ? status === 'added'   : status === 'removed';

  // Left header bg: green when left=newer+added, red when left=older+removed, empty when not present
  const leftHeaderBg = leftIsEmpty
    ? DIFF.empty.bg
    : (isLeftNewer && status === 'added') || (!isLeftNewer && status === 'removed')
      ? (isLeftNewer ? DIFF.added.bg : DIFF.removed.bg)
      : status === 'modified' ? DIFF.modified.bg : '#f8fafc';

  // Right header bg: green when right=newer+added, red when right=older+removed, empty when not present
  const rightHeaderBg = rightIsEmpty
    ? DIFF.empty.bg
    : (!isLeftNewer && status === 'added') || (isLeftNewer && status === 'removed')
      ? (!isLeftNewer ? DIFF.added.bg : DIFF.removed.bg)
      : status === 'modified' ? DIFF.modified.bg : '#f8fafc';

  // Text colour for the class label on each side
  const leftClassColor  = leftIsEmpty  ? DIFF.empty.text  : (isLeftNewer && status === 'added') ? DIFF.added.text   : (!isLeftNewer && status === 'removed') ? DIFF.removed.text : 'text.primary';
  const rightClassColor = rightIsEmpty ? DIFF.empty.text  : (!isLeftNewer && status === 'added') ? DIFF.added.text  : (isLeftNewer && status === 'removed')  ? DIFF.removed.text : 'text.primary';

  return (
    <Box ref={sectionRef} sx={{ mb: 2, border: '1px solid', borderColor: status === 'unchanged' ? 'divider' : style.border, borderRadius: 1, overflow: 'hidden' }}>
      {/* Side-by-side section header */}
      <Box sx={{ display: 'flex', borderBottom: '1px solid', borderColor: 'divider' }}>
        {/* Left side */}
        <Box sx={{ flex: 1, px: 2, py: 1, bgcolor: leftHeaderBg, borderRight: '1px solid', borderColor: 'divider', display: 'flex', alignItems: 'center', gap: 1 }}>
          <Typography variant="caption" fontWeight={700} color="text.secondary" sx={{ textTransform: 'uppercase', letterSpacing: 0.3, flexShrink: 0 }}>
            {baseLabel}
          </Typography>
          {leftIsEmpty ? (
            <Typography variant="body2" sx={{ color: DIFF.empty.text, fontStyle: 'italic' }}>Not present</Typography>
          ) : (
            <Typography variant="subtitle2" fontWeight={700} noWrap sx={{ color: leftClassColor }}>
              {classLabel}
            </Typography>
          )}
        </Box>

        {/* Right side */}
        <Box sx={{ flex: 1, px: 2, py: 1, bgcolor: rightHeaderBg, display: 'flex', alignItems: 'center', gap: 1 }}>
          <Typography variant="caption" fontWeight={700} color="text.secondary" sx={{ textTransform: 'uppercase', letterSpacing: 0.3, flexShrink: 0 }}>
            {targetLabel}
          </Typography>
          {rightIsEmpty ? (
            <Typography variant="body2" sx={{ color: DIFF.empty.text, fontStyle: 'italic' }}>Not present</Typography>
          ) : (
            <Typography variant="subtitle2" fontWeight={700} noWrap sx={{ color: rightClassColor }}>
              {classLabel}
            </Typography>
          )}
          {status !== 'unchanged' && (
            <Chip label={style.label} size="small" sx={{ ml: 'auto', bgcolor: style.border, color: '#fff', fontWeight: 700, height: 20, fontSize: '0.65rem', flexShrink: 0 }} />
          )}
        </Box>
      </Box>

      {/* Quality & activity tables */}
      <Box sx={{ p: 2, bgcolor: 'background.paper' }}>
        {qualityDiffs.length > 0 && (
          <>
            <Typography variant="caption" fontWeight={700} color="text.secondary" sx={{ textTransform: 'uppercase', letterSpacing: 0.4 }}>
              Quality Properties
            </Typography>
            <SideBySideTable rows={qualityDiffs} editCols={QUALITY_EDIT} sectionStatus={status} baseLabel={baseLabel} targetLabel={targetLabel} isLeftNewer={isLeftNewer} />
          </>
        )}

        {activityDiffs.length > 0 && (
          <Box sx={{ mt: qualityDiffs.length > 0 ? 2 : 0 }}>
            <Typography variant="caption" fontWeight={700} color="text.secondary" sx={{ textTransform: 'uppercase', letterSpacing: 0.4 }}>
              Activities
            </Typography>
            <SideBySideTable rows={activityDiffs} editCols={ACTIVITY_EDIT} sectionStatus={status} baseLabel={baseLabel} targetLabel={targetLabel} isLeftNewer={isLeftNewer} />
          </Box>
        )}

        {qualityDiffs.length === 0 && activityDiffs.length === 0 && (
          <Typography variant="body2" color="text.secondary" sx={{ fontStyle: 'italic' }}>
            No properties or activities.
          </Typography>
        )}
      </Box>
    </Box>
  );
};

// ─── Overview ruler (VS Code-style) ──────────────────────────────────────────
// allDiffs: full list (including unchanged) used to compute proportional positions.
// changedDiffs: only the changed sections shown in the content pane.
const OverviewRuler = ({ allDiffs, changedDiffs, onClickMarker, scrollAreaRef }) => {
  const [scrollPct, setScrollPct]     = useState(0);
  const [viewportPct, setViewportPct] = useState(1);

  useEffect(() => {
    const el = scrollAreaRef.current;
    if (!el) return;
    const update = () => {
      const maxScroll = el.scrollHeight - el.clientHeight;
      setScrollPct(maxScroll > 0 ? el.scrollTop / maxScroll : 0);
      setViewportPct(el.scrollHeight > 0 ? el.clientHeight / el.scrollHeight : 1);
    };
    const ro = new ResizeObserver(update);
    el.addEventListener('scroll', update, { passive: true });
    ro.observe(el);
    update();
    return () => { el.removeEventListener('scroll', update); ro.disconnect(); };
  }, [scrollAreaRef]);

  const total = Math.max(allDiffs.length, 1);

  return (
    <Box sx={{ width: 14, flexShrink: 0, position: 'relative', bgcolor: '#252526', borderLeft: '1px solid rgba(255,255,255,0.06)', userSelect: 'none', borderRadius: '0 4px 4px 0' }}>
      {changedDiffs.map((diff) => {
        const idx = allDiffs.findIndex((d) => d.classUri === diff.classUri);
        return (
          <Tooltip key={diff.classUri} title={`${diff.classLabel} — ${DIFF[diff.status].label}`} placement="left" arrow>
            <Box
              onClick={() => onClickMarker(diff.classUri)}
              sx={{
                position: 'absolute',
                top: `calc(${(idx / total) * 100}% + 2px)`,
                left: 2, right: 2, height: 3,
                bgcolor: DIFF[diff.status].border,
                cursor: 'pointer', borderRadius: '1px', opacity: 0.85,
                transition: 'all 0.1s',
                '&:hover': { opacity: 1, left: 1, right: 1, height: 4 },
              }}
            />
          </Tooltip>
        );
      })}
      {/* Viewport shadow */}
      <Box sx={{
        position: 'absolute',
        top: `${scrollPct * (1 - viewportPct) * 100}%`,
        left: 0, right: 0,
        height: `${Math.max(viewportPct * 100, 4)}%`,
        bgcolor: 'rgba(255,255,255,0.07)',
        pointerEvents: 'none',
      }} />
    </Box>
  );
};

// ─── Main export ──────────────────────────────────────────────────────────────
export const VersionComparisonDialog = ({
  open,
  onClose,
  baseLabel,
  targetLabel,
  versionOptions,
  targetType,
  targetVersionId,
  onTargetTypeChange,
  loading,
  baseSections,
  targetSections,
  isLeftNewer = false,
}) => {
  const [fullScreen, setFullScreen] = useState(false);
  const [activeChangeIndex, setActiveChangeIndex] = useState(0);
  const sectionRefs = useRef({});
  const scrollAreaRef = useRef(null);

  // Shorten labels for use inside the table column headers
  const shortBase   = useMemo(() => {
    if (!baseLabel) return 'Base';
    if (baseLabel.toLowerCase().includes('workspace') || baseLabel.toLowerCase().includes('draft')) return 'Live';
    return baseLabel.split('·')[0].trim();
  }, [baseLabel]);

  const shortTarget = useMemo(() => {
    if (!targetLabel) return 'Target';
    if (targetLabel.toLowerCase().includes('workspace') || targetLabel.toLowerCase().includes('draft')) return 'Live';
    return targetLabel.split('·')[0].trim();
  }, [targetLabel]);

  // Always pass (olderSections, newerSections) so 'added'/'removed' semantics are correct.
  const diffs = useMemo(() => {
    const olderSections = isLeftNewer ? targetSections : baseSections;
    const newerSections = isLeftNewer ? baseSections   : targetSections;
    return buildDiffs(olderSections, newerSections);
  }, [baseSections, targetSections, isLeftNewer]);

  const changedDiffs = useMemo(() => diffs.filter((d) => d.status !== 'unchanged'), [diffs]);

  // Count all items: classes + quality rows + activity rows
  const summary = useMemo(() => {
    let added = 0, removed = 0, modified = 0;
    diffs.forEach((d) => {
      if (d.status === 'added')   added++;
      if (d.status === 'removed') removed++;
      [...d.qualityDiffs, ...d.activityDiffs].forEach((row) => {
        if (row.status === 'added')    added++;
        if (row.status === 'removed')  removed++;
        if (row.status === 'modified') modified++;
      });
    });
    return { added, removed, modified };
  }, [diffs]);

  useEffect(() => {
    if (!open) { setFullScreen(false); setActiveChangeIndex(0); }
  }, [open]);

  useEffect(() => {
    setActiveChangeIndex((prev) => Math.min(prev, Math.max(0, changedDiffs.length - 1)));
  }, [changedDiffs.length]);

  const scrollToChange = (index) => {
    const diff = changedDiffs[index];
    if (!diff) return;
    const node = sectionRefs.current[diff.classUri];
    if (node) node.scrollIntoView({ behavior: 'smooth', block: 'center' });
  };

  const handlePrev = () => {
    const next = Math.max(0, activeChangeIndex - 1);
    setActiveChangeIndex(next);
    scrollToChange(next);
  };

  const handleNext = () => {
    const next = Math.min(changedDiffs.length - 1, activeChangeIndex + 1);
    setActiveChangeIndex(next);
    scrollToChange(next);
  };

  return (
    <Dialog open={open} onClose={onClose} fullWidth maxWidth="xl" fullScreen={fullScreen}>
      <DialogTitle sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 1, pb: 1 }}>
        <Box>
          <Typography variant="h6" component="div" sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
            <CompareIcon fontSize="small" /> Version comparison
          </Typography>
          <Typography variant="body2" color="text.secondary">
            {baseLabel} → {targetLabel}
          </Typography>
        </Box>

        <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5 }}>
          <Typography variant="caption" color="text.secondary" sx={{ mr: 0.5 }}>
            {changedDiffs.length ? `${activeChangeIndex + 1} / ${changedDiffs.length} sections` : 'No changed sections'}
          </Typography>
          <Tooltip title="Previous changed section">
            <span>
              <IconButton size="small" onClick={handlePrev} disabled={!changedDiffs.length || activeChangeIndex === 0}>
                <PrevIcon fontSize="small" />
              </IconButton>
            </span>
          </Tooltip>
          <Tooltip title="Next changed section">
            <span>
              <IconButton size="small" onClick={handleNext} disabled={!changedDiffs.length || activeChangeIndex >= changedDiffs.length - 1}>
                <NextIcon fontSize="small" />
              </IconButton>
            </span>
          </Tooltip>
          <Tooltip title="Toggle full screen">
            <IconButton size="small" onClick={() => setFullScreen((p) => !p)}>
              {fullScreen ? <ExitFullscreenIcon fontSize="small" /> : <FullscreenIcon fontSize="small" />}
            </IconButton>
          </Tooltip>
          <Tooltip title="Close">
            <IconButton size="small" onClick={onClose}>
              <CloseIcon fontSize="small" />
            </IconButton>
          </Tooltip>
        </Box>
      </DialogTitle>

      <DialogContent sx={{ display: 'flex', flexDirection: 'column', gap: 1.5, pb: 2, minHeight: fullScreen ? 'calc(100vh - 90px)' : 600 }}>
        {/* Controls row */}
        <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 2, alignItems: 'center' }}>
          <FormControl size="small" sx={{ minWidth: 240 }}>
            <InputLabel>Compare with</InputLabel>
            <Select
              value={targetType === 'workspace' ? 'workspace' : targetVersionId || ''}
              label="Compare with"
              onChange={(e) => {
                const v = e.target.value;
                v === 'workspace' ? onTargetTypeChange('workspace', null) : onTargetTypeChange('version', v);
              }}
            >
              <MenuItem value="workspace">Current workspace (latest + unsaved)</MenuItem>
              {versionOptions.filter((o) => o.id).map((o) => (
                <MenuItem key={o.id} value={o.id}>{o.label}</MenuItem>
              ))}
            </Select>
          </FormControl>

          <Box sx={{ display: 'flex', gap: 1, flexWrap: 'wrap' }}>
            <Chip
              label={`+ ${summary.added} added`}
              size="small"
              sx={{ bgcolor: DIFF.added.bg, color: DIFF.added.text, fontWeight: 700, border: `1px solid ${DIFF.added.border}` }}
            />
            <Chip
              label={`− ${summary.removed} removed`}
              size="small"
              sx={{ bgcolor: DIFF.removed.bg, color: DIFF.removed.text, fontWeight: 700, border: `1px solid ${DIFF.removed.border}` }}
            />
            <Chip
              label={`~ ${summary.modified} modified`}
              size="small"
              sx={{ bgcolor: DIFF.modified.bg, color: DIFF.modified.text, fontWeight: 700, border: `1px solid ${DIFF.modified.border}` }}
            />
          </Box>
        </Box>

        <Divider />

        {/* Diff area */}
        {loading ? (
          <Box sx={{ flex: 1, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
            <CircularProgress />
          </Box>
        ) : changedDiffs.length === 0 ? (
          <Box sx={{ flex: 1, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
            <Typography variant="body2" color="text.secondary">
              {diffs.length === 0 ? 'No sections to compare.' : 'No changes between these versions.'}
            </Typography>
          </Box>
        ) : (
          <Box sx={{ flex: 1, display: 'flex', overflow: 'hidden', gap: 0 }}>
            <Box ref={scrollAreaRef} sx={{ flex: 1, overflowY: 'auto', pr: 0.5 }}>
              {changedDiffs.map((diff) => (
                <SectionBlock
                  key={diff.classUri}
                  diff={diff}
                  sectionRef={(node) => { if (node) sectionRefs.current[diff.classUri] = node; }}
                  baseLabel={shortBase}
                  targetLabel={shortTarget}
                  isLeftNewer={isLeftNewer}
                />
              ))}
            </Box>
            <OverviewRuler
              allDiffs={diffs}
              changedDiffs={changedDiffs}
              scrollAreaRef={scrollAreaRef}
              onClickMarker={(classUri) => {
                const node = sectionRefs.current[classUri];
                if (node) node.scrollIntoView({ behavior: 'smooth', block: 'start' });
                const idx = changedDiffs.findIndex((d) => d.classUri === classUri);
                if (idx >= 0) setActiveChangeIndex(idx);
              }}
            />
          </Box>
        )}
      </DialogContent>
    </Dialog>
  );
};
