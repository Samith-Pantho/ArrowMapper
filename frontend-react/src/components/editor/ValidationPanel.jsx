import React from 'react';
import {
  Box, Typography, Chip, IconButton, Divider, Paper,
  Alert, CircularProgress, ButtonBase, Tooltip,
} from '@mui/material';
import {
  ErrorOutline as ErrorIcon,
  WarningAmber as WarnIcon,
  CheckCircle as PassIcon,
  ChevronLeft as ChevronLeftIcon,
  ChevronRight as ChevronRightIcon,
  HelpOutline as UnavailableIcon,
} from '@mui/icons-material';

const LAYER_PALETTE = {
  error:       { border: '#fca5a5', bg: '#fef2f2', icon: <ErrorIcon color="error" sx={{ fontSize: 18 }} />,          chip: 'error' },
  warning:     { border: '#fcd34d', bg: '#fffbeb', icon: <WarnIcon color="warning" sx={{ fontSize: 18 }} />,          chip: 'warning' },
  pass:        { border: '#86efac', bg: '#f0fdf4', icon: <PassIcon color="success" sx={{ fontSize: 18 }} />,          chip: 'success' },
  unavailable: { border: '#cbd5e1', bg: '#f8fafc', icon: <UnavailableIcon color="disabled" sx={{ fontSize: 18 }} />, chip: 'default' },
};

const ViolationItem = ({ violation, onFocus, isLast }) => (
  <ButtonBase
    onClick={() => onFocus?.(violation)}
    sx={{
      display: 'block',
      width: '100%',
      textAlign: 'left',
      px: 2,
      py: 1,
      cursor: 'pointer',
      borderRadius: 1,
      '&:hover': { bgcolor: 'rgba(0,0,0,0.04)' },
    }}
  >
    <Typography variant="body2" fontWeight={600} sx={{ wordBreak: 'break-word', overflowWrap: 'anywhere' }}>
      {violation.title}
    </Typography>
    <Typography variant="caption" color="text.secondary" display="block" sx={{ wordBreak: 'break-word', overflowWrap: 'anywhere' }}>
      {violation.description}
    </Typography>
    {violation.uri && (
      <Typography
        variant="caption"
        display="block"
        sx={{ fontFamily: 'monospace', fontSize: '0.65rem', color: 'text.disabled', wordBreak: 'break-all', mt: 0.25 }}
      >
        {violation.uri}
      </Typography>
    )}
    {!isLast && <Divider sx={{ mt: 1 }} />}
  </ButtonBase>
);

const LayerCard = ({ title, status, violations = [], available = true, unavailableMessage = 'Service unavailable — this check was skipped.', onFocusViolation }) => {
  const p = LAYER_PALETTE[available ? status : 'unavailable'] || LAYER_PALETTE.pass;
  const chipLabel = !available
    ? 'Unavailable'
    : status === 'pass'
      ? 'Pass'
      : `${violations.length} ${status === 'error' ? 'error' : 'warning'}${violations.length !== 1 ? 's' : ''}`;

  return (
    <Paper variant="outlined" sx={{ mb: 2, borderColor: p.border, bgcolor: p.bg, borderRadius: 2 }}>
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, p: 1.5, pb: violations.length ? 0 : 1.5 }}>
        {p.icon}
        <Typography fontWeight={700} sx={{ flex: 1 }}>{title}</Typography>
        <Chip
          label={chipLabel}
          color={p.chip}
          size="small"
          sx={{ fontWeight: 700 }}
        />
      </Box>

      {!available && (
        <Box sx={{ px: 2, pb: 1.5 }}>
          <Typography variant="body2" color="text.secondary">
            {unavailableMessage}
          </Typography>
        </Box>
      )}

      {available && violations.map((v, i) => (
        <ViolationItem
          key={i}
          violation={v}
          onFocus={onFocusViolation}
          isLast={i === violations.length - 1}
        />
      ))}

      {available && status === 'pass' && (
        <Box sx={{ px: 2, pb: 1.5 }}>
          <Typography variant="body2" color="success.main" fontWeight={500}>All checks passed</Typography>
        </Box>
      )}
    </Paper>
  );
};

export const ValidationPanel = ({
  open,
  onClose,
  onOpen,
  loading = false,
  results = null,
  error = '',
  stale = false,
  onFocusViolation,
}) => {
  const buildLayer = (layerData, title, unavailableMessage) => {
    if (!layerData) return { title, status: 'pass', violations: [], available: true, unavailableMessage };
    const violations = Array.isArray(layerData.violations) ? layerData.violations : [];
    const available = layerData.available !== false;
    const rawStatus = layerData.status;
    const status = rawStatus === 'pass' ? 'pass'
      : rawStatus === 'warning' || rawStatus?.includes?.('warn') ? 'warning'
      : violations.length === 0 ? 'pass'
      : violations.some((v) => v.severity === 'error') ? 'error'
      : 'warning';
    return { title, status, violations, available, unavailableMessage };
  };

  const layers = [
    buildLayer(results?.completeness,   'Completeness'),
    buildLayer(results?.iri_syntax,     'IRI Syntax'),
    buildLayer(results?.term_existence, 'Term Existence',
               'GraphDB is unavailable — term existence could not be checked.'),
    buildLayer(results?.applicability,  'Class–Property Applicability',
               'GraphDB is unavailable — applicability could not be checked.'),
  ];

  const overallStatus = results?.overall_status || (results ? 'pass' : null);
  // 'incomplete' = no errors found, but GraphDB was unavailable so Term Existence /
  // Applicability could not run. It is neither a pass nor a failure.
  const OVERALL_CHIP_COLOR = { pass: 'success', warning: 'warning', incomplete: 'default' };
  const overallChipColor = OVERALL_CHIP_COLOR[overallStatus] || 'error';
  const unavailableLayers = layers.filter((l) => !l.available).map((l) => l.title);

  return (
    <Box
      sx={{
        width: open ? 380 : 40,
        transition: 'width 0.2s ease',
        flexShrink: 0,
        borderLeft: '1px solid',
        borderColor: 'divider',
        display: 'flex',
        flexDirection: 'column',
        bgcolor: 'background.paper',
        overflow: 'hidden',
      }}
    >
      {/* Header — always visible */}
      <Box
        sx={{
          px: open ? 2 : 0.5,
          py: 1.5,
          borderBottom: '1px solid',
          borderColor: 'divider',
          display: 'flex',
          alignItems: 'center',
          gap: 1,
          flexShrink: 0,
          justifyContent: open ? 'flex-start' : 'center',
        }}
      >
        {open ? (
          <>
            <Typography variant="subtitle1" fontWeight={700} sx={{ flex: 1 }} noWrap>
              Validation
              {overallStatus && (
                <Chip
                  label={overallStatus.toUpperCase()}
                  size="small"
                  color={overallChipColor}
                  sx={{ ml: 1, fontWeight: 700, fontSize: 11 }}
                />
              )}
            </Typography>
            <IconButton size="small" onClick={onClose}>
              <ChevronRightIcon fontSize="small" />
            </IconButton>
          </>
        ) : (
          <IconButton size="small" onClick={onOpen}>
            <ChevronLeftIcon fontSize="small" />
          </IconButton>
        )}
      </Box>

      {/* Body — only when expanded */}
      {open && (
        <Box sx={{ flex: 1, overflowY: 'auto', p: 2 }}>
          {loading ? (
            <Box sx={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 2, pt: 6 }}>
              <CircularProgress />
              <Typography variant="body2" color="text.secondary">Running validation pipeline…</Typography>
            </Box>
          ) : (
            <>
              {error && <Alert severity="error" sx={{ mb: 2, borderRadius: 2 }}>{error}</Alert>}
              {stale && (
                <Alert severity="warning" sx={{ mb: 2, borderRadius: 2 }}>
                  Sections have changed — run <strong>Validate</strong> again for updated results.
                </Alert>
              )}
              {overallStatus === 'incomplete' && (
                <Alert severity="info" sx={{ mb: 2, borderRadius: 2 }}>
                  Validation is <strong>incomplete</strong> — GraphDB was unavailable, so
                  {unavailableLayers.length ? ` ${unavailableLayers.join(' and ')}` : ' some checks'} could
                  not run. No errors were found in the checks that did run. Retry once GraphDB is back
                  before saving.
                </Alert>
              )}
              {results && layers.map((layer) => (
                <LayerCard
                  key={layer.title}
                  title={layer.title}
                  status={layer.status}
                  violations={layer.violations}
                  available={layer.available}
                  unavailableMessage={layer.unavailableMessage}
                  onFocusViolation={onFocusViolation}
                />
              ))}
            </>
          )}
        </Box>
      )}
    </Box>
  );
};
