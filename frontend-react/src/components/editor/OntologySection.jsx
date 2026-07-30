import React, { useEffect, useRef, useState } from 'react';
import {
  Accordion, AccordionSummary, AccordionDetails,
  Typography, Box, IconButton, Chip, CircularProgress,
} from '@mui/material';
import {
  ExpandMore as ExpandMoreIcon,
  DragIndicator as DragIndicatorIcon,
  Delete as DeleteIcon,
} from '@mui/icons-material';
import { MappingTable } from './MappingTable';
import { CascadingDropdowns } from './CascadingDropdowns';
import { ontologyAPI, validationAPI } from '../../api/client';

export const OntologySection = ({
  section,
  expanded,
  onAccordionChange,
  onChangeState,
  onDelete,
  dragHandleProps = {},
  selectedQualityIds = new Set(),
  onQualitySelectionChange,
  selectedActivityIds = new Set(),
  onActivitySelectionChange,
  focusedCell = null,
  excludedClassUris = [],
  readOnly = false,
  // Pre-loaded mapping data from the latest API (for lazy-load pre-population)
  apiMappings = null,
  // Called after lazy-load completes so parent can update store + baseline
  onSectionLoaded = null,
  // Document version id used as the URL segment for inline validation calls
  documentVersionId = null,
}) => {
  const [loadingMappings, setLoadingMappings] = useState(false);
  const [openTable, setOpenTable] = useState('quality');

  const isInitialMount = useRef(true);
  const prevClassUri = useRef(section.pcaClass?.classUri);
  const hasLoadedRef = useRef(false);
  const isLoadingRef = useRef(false);
  // Always-current reference to section so effects can read it without deps
  const sectionRef = useRef(section);
  sectionRef.current = section;
  // Always-current reference to apiMappings
  const apiMappingsRef = useRef(apiMappings);
  apiMappingsRef.current = apiMappings;

  const pcaLabel = section.pcaClass?.classLabel
    || section.pcaClass?.classUri
    || (typeof section.pcaClass === 'string' ? section.pcaClass : null)
    || 'New Section';

  const toggleTable = (table) =>
    setOpenTable((prev) => (prev === table ? null : table));

  const handleValidateRow = (!readOnly && documentVersionId)
    ? (payload) => validationAPI
        .validateInline(documentVersionId, [payload])
        .then((res) => res.data?.results?.[0] || null)
    : null;

  useEffect(() => {
    if (focusedCell?.rowType === 'quality') setOpenTable('quality');
    else if (focusedCell?.rowType === 'activity') setOpenTable('activity');
  }, [focusedCell]);

  const doLoadFromGraphDB = (classUri, preloadedApiMappings) => {
    if (isLoadingRef.current) return;
    isLoadingRef.current = true;
    setLoadingMappings(true);

    ontologyAPI.getClassMappings(classUri)
      .then((res) => {
        const { qualities = [], activities = [] } = res.data;

        // Build lookup maps from API data for pre-population
        const qualityApiMap = {};
        (preloadedApiMappings?.qualities || []).forEach((q) => {
          if (q.pcaUri) qualityApiMap[q.pcaUri] = q;
        });
        const activityApiMap = {};
        (preloadedApiMappings?.activities || []).forEach((a) => {
          if (a.pcaUri) activityApiMap[a.pcaUri] = a;
        });

        const loadedQualities = qualities.map((q, i) => {
          const saved = qualityApiMap[q.quality || ''];
          return {
            id: q.quality || `q-${i}`,
            pcaName: q.label || '',
            pcaUri: q.quality || '',
            symbol: q.symbol || '',
            uom: q.uom || '',
            uomLabel: q.uomLabel || '',
            uomSymbol: q.uomSymbol || '',
            internalName: saved?.internalName || '',
            internalUri: saved?.internalUri || '',
            internalUnit: saved?.internalUnit || '',
            dataType: saved?.dataType || '',
            isMapped: !!(saved?.internalName),
          };
        });

        const loadedActivities = activities.map((a, i) => {
          const saved = activityApiMap[a.activity || ''];
          return {
            id: a.activity || `a-${i}`,
            pcaName: a.label || '',
            pcaUri: a.activity || '',
            internalName: saved?.internalName || '',
            internalUri: saved?.internalUri || '',
            returnType: saved?.returnType || '',
            isMapped: !!(saved?.internalName),
          };
        });

        // Append custom items (pcaUri empty — saved with "-" sentinel) at the end
        if (preloadedApiMappings) {
          const customQualities = (preloadedApiMappings.qualities || [])
            .filter((q) => !q.pcaUri)
            .map((q, i) => ({
              id: `custom-q-${i}`,
              pcaName: '-',
              pcaUri: '-',
              symbol: '-',
              uom: '-',
              uomLabel: '-',
              uomSymbol: '-',
              internalName: q.internalName || '',
              internalUri: q.internalUri || '',
              internalUnit: q.internalUnit || '',
              dataType: q.dataType || '',
              isMapped: !!(q.internalName),
            }));
          loadedQualities.push(...customQualities);

          const customActivities = (preloadedApiMappings.activities || [])
            .filter((a) => !a.pcaUri)
            .map((a, i) => ({
              id: `custom-a-${i}`,
              pcaName: '-',
              pcaUri: '-',
              internalName: a.internalName || '',
              internalUri: a.internalUri || '',
              returnType: a.returnType || '',
              isMapped: !!(a.internalName),
            }));
          loadedActivities.push(...customActivities);
        }

        hasLoadedRef.current = true;

        // In read-only (previous version) mode, only show properties that were mapped
        const finalQualities = readOnly ? loadedQualities.filter((q) => q.isMapped) : loadedQualities;
        const finalActivities = readOnly ? loadedActivities.filter((a) => a.isMapped) : loadedActivities;

        // Compute auto-selected IDs before notifying parent so baseline can be set atomically
        const mappedQIds = new Set(finalQualities.filter((q) => q.isMapped).map((q) => q.id));
        const mappedAIds = new Set(finalActivities.filter((a) => a.isMapped).map((a) => a.id));

        if (onSectionLoaded && preloadedApiMappings !== null) {
          // Lazy-load path: parent handles store update + baseline (incl. selection baseline)
          onSectionLoaded(sectionRef.current.id, classUri, finalQualities, finalActivities, mappedQIds, mappedAIds);
        } else {
          // User-changed-class path: update directly (counts as a user change)
          onChangeState('qualities', finalQualities);
          onChangeState('activities', finalActivities);
        }

        if (mappedQIds.size > 0) onQualitySelectionChange?.(mappedQIds);
        if (mappedAIds.size > 0) onActivitySelectionChange?.(mappedAIds);
      })
      .catch((err) => console.error('Failed to load class mappings', err))
      .finally(() => {
        setLoadingMappings(false);
        isLoadingRef.current = false;
      });
  };

  // Effect 1: React to classUri changes (user selects a different class)
  useEffect(() => {
    const classUri = section.pcaClass?.classUri;

    if (isInitialMount.current) {
      isInitialMount.current = false;
      prevClassUri.current = classUri;
      return;
    }

    if (classUri === prevClassUri.current) return;
    prevClassUri.current = classUri;
    hasLoadedRef.current = false;

    if (!classUri) {
      onChangeState('qualities', []);
      onChangeState('activities', []);
      return;
    }

    // User changed the class — load from GraphDB without API pre-population
    doLoadFromGraphDB(classUri, null);
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [section.pcaClass?.classUri]);

  // Effect 2: Lazy-load on first expansion (for version > 1.0 stub sections)
  useEffect(() => {
    if (!expanded) return;
    if (hasLoadedRef.current) return;
    if (isLoadingRef.current) return;

    const classUri = sectionRef.current.pcaClass?.classUri;
    if (!classUri) return;

    const hasData =
      (sectionRef.current.qualities?.length ?? 0) > 0 ||
      (sectionRef.current.activities?.length ?? 0) > 0;

    if (hasData) {
      hasLoadedRef.current = true;
      return;
    }

    // Load from GraphDB with API pre-population
    doLoadFromGraphDB(classUri, apiMappingsRef.current);
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [expanded]);

  return (
    <Accordion
      expanded={expanded}
      onChange={onAccordionChange}
      sx={{ mb: 2, '&:before': { display: 'none' } }}
    >
      <AccordionSummary
        expandIcon={<ExpandMoreIcon />}
        sx={{ bgcolor: '#f8fafc', borderBottom: '1px solid #e2e8f0' }}
      >
        <Box sx={{ display: 'flex', alignItems: 'center', width: '100%' }}>
          <Box
            component="span"
            {...dragHandleProps}
            sx={{ display: 'inline-flex', alignItems: 'center', mr: 2, cursor: 'grab' }}
          >
            <DragIndicatorIcon sx={{ color: 'action.active' }} />
          </Box>

          <Box sx={{ flexGrow: 1 }}>
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
              <Typography fontWeight="bold">{pcaLabel}</Typography>
              {loadingMappings && <CircularProgress size={14} />}
            </Box>
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mt: 0.75, flexWrap: 'wrap' }}>
              {section.errorCount > 0 && (
                <Chip label={`${section.errorCount} ERROR`} size="small" color="error" variant="outlined" sx={{ fontWeight: 700 }} />
              )}
              {section.warningCount > 0 && (
                <Chip label={`${section.warningCount} WARNING`} size="small" color="warning" variant="outlined" sx={{ fontWeight: 700 }} />
              )}
            </Box>
          </Box>

          {!readOnly && (
            <IconButton size="small" color="error" onClick={(e) => { e.stopPropagation(); onDelete(); }}>
              <DeleteIcon fontSize="small" />
            </IconButton>
          )}
        </Box>
      </AccordionSummary>

      <AccordionDetails sx={{ p: 3 }}>
        <CascadingDropdowns
          pcaClass={section.pcaClass || null}
          setPcaClass={(val) => onChangeState('pcaClass', val)}
          excludedClassUris={excludedClassUris}
          disabled={readOnly}
        />

        <Accordion
          expanded={openTable === 'quality'}
          onChange={() => toggleTable('quality')}
          disableGutters
          elevation={0}
          sx={{ mb: 1, border: '1px solid #e2e8f0', borderRadius: '4px !important', '&:before': { display: 'none' } }}
        >
          <AccordionSummary expandIcon={<ExpandMoreIcon />} sx={{ bgcolor: '#f8fafc', minHeight: 40, '& .MuiAccordionSummary-content': { my: 0.5 } }}>
            <Typography variant="subtitle2" fontWeight="bold">
              Quality Properties
              {(section.qualities?.length > 0) && (
                <Typography component="span" variant="caption" color="text.secondary" sx={{ ml: 1 }}>
                  ({section.qualities.length})
                </Typography>
              )}
            </Typography>
          </AccordionSummary>
          <AccordionDetails sx={{ p: 2 }}>
            <MappingTable
              type="quality"
              rows={section.qualities || []}
              loading={loadingMappings}
              onRowsChange={(rows) => onChangeState('qualities', rows)}
              selectedIds={selectedQualityIds}
              onSelectionChange={onQualitySelectionChange}
              focusedRowId={focusedCell?.rowType === 'quality' ? focusedCell.rowId : null}
              focusedField={focusedCell?.rowType === 'quality' ? focusedCell.field : null}
              readOnly={readOnly}
              onValidateRow={handleValidateRow}
            />
          </AccordionDetails>
        </Accordion>

        <Accordion
          expanded={openTable === 'activity'}
          onChange={() => toggleTable('activity')}
          disableGutters
          elevation={0}
          sx={{ border: '1px solid #e2e8f0', borderRadius: '4px !important', '&:before': { display: 'none' } }}
        >
          <AccordionSummary expandIcon={<ExpandMoreIcon />} sx={{ bgcolor: '#f8fafc', minHeight: 40, '& .MuiAccordionSummary-content': { my: 0.5 } }}>
            <Typography variant="subtitle2" fontWeight="bold">
              Activities
              {(section.activities?.length > 0) && (
                <Typography component="span" variant="caption" color="text.secondary" sx={{ ml: 1 }}>
                  ({section.activities.length})
                </Typography>
              )}
            </Typography>
          </AccordionSummary>
          <AccordionDetails sx={{ p: 2 }}>
            <MappingTable
              type="activity"
              rows={section.activities || []}
              loading={loadingMappings}
              onRowsChange={(rows) => onChangeState('activities', rows)}
              selectedIds={selectedActivityIds}
              onSelectionChange={onActivitySelectionChange}
              focusedRowId={focusedCell?.rowType === 'activity' ? focusedCell.rowId : null}
              focusedField={focusedCell?.rowType === 'activity' ? focusedCell.field : null}
              readOnly={readOnly}
              onValidateRow={handleValidateRow}
            />
          </AccordionDetails>
        </Accordion>
      </AccordionDetails>
    </Accordion>
  );
};
