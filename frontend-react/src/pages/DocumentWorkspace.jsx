import React, { useEffect, useState, useRef, useCallback } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import {
  Box, Typography, Chip, Button, Tabs, Tab,
  AppBar, Toolbar, IconButton, Tooltip, CircularProgress, Alert
} from '@mui/material';
import {
  ArrowBack as BackIcon,
  Save as SaveIcon,
  FactCheck as ValidateIcon,
  EditOutlined as EditIcon,
  CompareArrows as CompareIcon,
  AccessTime as ClockIcon,
  ChevronLeft as ChevronLeftIcon,
  ChevronRight as ChevronRightIcon,
} from '@mui/icons-material';
import { DragDropContext, Droppable, Draggable } from '@hello-pangea/dnd';
import { VersionHistorySidebar } from '../components/editor/VersionHistorySidebar';
import { OntologySection } from '../components/editor/OntologySection';
import { ValidationPanel } from '../components/editor/ValidationPanel';
import { SaveConfirmationDialog } from '../components/editor/SaveConfirmationDialog';
import { VersionComparisonDialog } from '../components/editor/VersionComparisonDialog';
import { CrossCompanyComparison } from './CrossCompanyComparison';
import { documentsAPI, versionsAPI, validationAPI } from '../api/client';
import { useDocumentStore, useAuthStore, useDocumentDraftHydrated, pointDraftAtVersion } from '../store';
import toast from 'react-hot-toast';

function TabPanel({ children, value, index, ...rest }) {
  return (
    <Box
      role="tabpanel"
      hidden={value !== index}
      sx={{ flex: 1, overflowY: 'auto', display: value === index ? 'flex' : 'none', flexDirection: 'column' }}
      {...rest}
    >
      {value === index && children}
    </Box>
  );
}

export const DocumentWorkspace = () => {
  const navigate = useNavigate();
  const { documentId } = useParams();
  const [tab, setTab] = useState(0);
  const [versionSidebarOpen, setVersionSidebarOpen] = useState(false);
  const [saveDialogOpen, setSaveDialogOpen] = useState(false);
  const [validationOpen, setValidationOpen] = useState(false);
  const [expandedSection, setExpandedSection] = useState('section1');
  const [autoSaveTime, setAutoSaveTime] = useState('');
  const [documentMeta, setDocumentMeta] = useState(null);
  const [latestVersionInfo, setLatestVersionInfo] = useState(null);

  const user = useAuthStore((state) => state.user);
  const draftHydrated = useDocumentDraftHydrated();

  const sections = useDocumentStore((state) => state.sections);
  const setStoreSections = useDocumentStore((state) => state.setSections);
  const addStoreSection = useDocumentStore((state) => state.addSection);
  const updateStoreSection = useDocumentStore((state) => state.updateSection);
  const removeStoreSection = useDocumentStore((state) => state.removeSection);
  const validationResults = useDocumentStore((state) => state.validationResults);
  const applyValidationResults = useDocumentStore((state) => state.applyValidationResults);
  const openDocumentDraft = useDocumentStore((state) => state.openDocument);
  const setSavedDraftVersion = useDocumentStore((state) => state.setSavedVersion);
  const setDraftViewingHistorical = useDocumentStore((state) => state.setViewingHistorical);

  // `selected` lives directly on each quality/activity row (persisted with it), so the
  // checkbox Set MappingTable expects is just a derived view over the current rows —
  // no separate selection state to keep in sync.
  const getSelectedQualityIds = (section) =>
    new Set((section.qualities || []).filter((q) => q.selected).map((q) => q.id));
  const getSelectedActivityIds = (section) =>
    new Set((section.activities || []).filter((a) => a.selected).map((a) => a.id));

  // API mapping data per classUri — used for lazy-load pre-population
  const [apiMappings, setApiMappings] = useState({});
  // Baseline of internal mapping fields + selection (used for hasChanges)
  const baselineInternalRef = useRef(null);
  // Original apiMappings from latest version load — restored when leaving historical view
  const originalApiMappingsRef = useRef({});
  // Tracks viewingHistoricalVersion without needing it as a useCallback dep
  const viewingHistoricalVersionRef = useRef(false);

  // Currently focused violation cell: { sectionId, rowId, rowType, field } | null
  const [focusedCell, setFocusedCell] = useState(null);
  const focusClearTimer = useRef(null);

  const [selectedVersionId, setSelectedVersionId] = useState(null);
  const [selectedVersionLabel, setSelectedVersionLabel] = useState(null);
  const [versionDiff, setVersionDiff] = useState(null);
  const [viewingHistoricalVersion, setViewingHistoricalVersion] = useState(false);
  const [loadingDoc, setLoadingDoc] = useState(true);
  const [loadingSave, setLoadingSave] = useState(false);
  const [loadingVersion, setLoadingVersion] = useState(false);
  const [loadError, setLoadError] = useState('');
  const [validationLoading, setValidationLoading] = useState(false);
  const [validationError, setValidationError] = useState('');
  const [versionHistory, setVersionHistory] = useState([]);
  const [compareOpen, setCompareOpen] = useState(false);
  const [compareBaseVersionId, setCompareBaseVersionId] = useState(null);
  const [compareBaseVersionLabel, setCompareBaseVersionLabel] = useState('');
  const [compareTargetType, setCompareTargetType] = useState('workspace');
  const [compareTargetVersionId, setCompareTargetVersionId] = useState(null);
  const [compareTargetVersionLabel, setCompareTargetVersionLabel] = useState('Current workspace');
  const [compareBaseSections, setCompareBaseSections] = useState([]);
  const [compareTargetSections, setCompareTargetSections] = useState([]);
  const [compareLoading, setCompareLoading] = useState(false);
  const autoSaveTimer = useRef(null);
  const liveSectionsRef = useRef([]);
  const [validationStale, setValidationStale] = useState(false);
  // overall_status of the validation run in *this* session, or null when none has
  // completed since the last edit/save. Deliberately not the persisted store
  // result: a rehydrated draft must be re-validated before it can be saved.
  const [validationOutcome, setValidationOutcome] = useState(null);
  const validationPassed = validationOutcome === 'pass' || validationOutcome === 'warning';
  const validationSnapshotRef = useRef(null);
  const baselineRef = useRef(null);

  // Full content signature — strips validation-derived fields so they don't appear as user changes
  // Reconstruct internal sections format from either storage format:
  // - New: { Ontologydata: [...] }
  // - Legacy: { sections: [...] }
  const sectionsFromContentJson = useCallback((contentJson) => {
    if (!contentJson) return null;

    if (contentJson.Ontologydata?.length) {
      const norm = (v) => (!v || v === '-') ? '' : v;

      return contentJson.Ontologydata.map((item, index) => ({
        id: item.PCA_RDL_Class_URI || `section-${index}`,
        pcaClass: item.PCA_RDL_Class_URI
          ? { classUri: item.PCA_RDL_Class_URI, classLabel: item.PCA_RDL_Class }
          : null,
        errorCount: 0,
        warningCount: 0,
        qualities: (item.Mapped_Data?.Quality || []).map((q, qi) => {
          const ownMapping = q.company_mapping_quality?.find(
            (cm) => cm.company_id === String(user?.company_id)
          ) || q.company_mapping_quality?.[0];
          const pcaUri = norm(q.pca_rdl_quality_uri);
          const internalName = ownMapping?.company_mapping_quality_name || '';
          const internalUri = ownMapping?.company_mapping_quality_uri || '';
          const dataType = ownMapping?.company_mapping_quality_data_type || '';
          // A PCA-linked row's mere presence in Mapped_Data.Quality means it was checked
          // last save, regardless of whether internal fields ended up filled in. A custom
          // row (no real pcaUri) has no such presence signal — the row exists purely
          // because it was in the same array — so it counts as selected only if it
          // actually carries some internal data.
          const selected = pcaUri ? true : !!(internalName || internalUri || dataType);
          return {
            id: pcaUri || `q-${index}-${qi}`,
            pcaName: norm(q.pca_rdl_quality_name),
            pcaUri,
            symbol: q.symbol || '',
            uom: q.uom || '',
            uomLabel: q.uomLabel || '',
            uomSymbol: q.unit || '',
            internalName,
            internalUri,
            internalUnit: ownMapping?.company_mapping_quality_unit || '',
            dataType,
            selected,
          };
        }),
        activities: (item.Mapped_Data?.Activities || item.Mapped_Data?.Potential || []).map((p, pi) => {
          const ownMapping = p.company_mapping_potential?.find(
            (cm) => cm.company_id === String(user?.company_id)
          ) || p.company_mapping_potential?.[0];
          const pcaUri = norm(p.pca_rdl_function_uri);
          const internalName = ownMapping?.company_mapping_potential_name || '';
          const internalUri = ownMapping?.company_mapping_potential_uri || '';
          const returnType = ownMapping?.company_mapping_potential_return_type || '';
          const selected = pcaUri ? true : !!(internalName || internalUri || returnType);
          return {
            id: pcaUri || `a-${index}-${pi}`,
            pcaName: norm(p.pca_rdl_function_name),
            pcaUri,
            internalName,
            internalUri,
            returnType,
            selected,
          };
        }),
      }));
    }

    if (contentJson.sections?.length) {
      return contentJson.sections;
    }

    return null;
  }, []);


  // Captures the user-editable internal mapping fields AND selection state per section,
  // keyed by classUri. `selected` lives on each row now (not a separate selection map), so
  // folding it into this same snapshot is what makes hasChanges pick up checkbox toggles
  // without a second baseline to keep in sync.
  const computeInternalBaseline = useCallback((secs) => {
    const result = {};
    (secs || []).forEach((sec) => {
      const uri = sec.pcaClass?.classUri;
      if (!uri) return;
      result[uri] = {
        qualities: (sec.qualities || []).map((q) => ({
          pcaUri: q.pcaUri || '',
          internalName: q.internalName || '',
          internalUri: q.internalUri || '',
          internalUnit: q.internalUnit || '',
          dataType: q.dataType || '',
          selected: !!q.selected,
        })),
        activities: (sec.activities || []).map((a) => ({
          pcaUri: a.pcaUri || '',
          internalName: a.internalName || '',
          internalUri: a.internalUri || '',
          returnType: a.returnType || '',
          selected: !!a.selected,
        })),
      };
    });
    return result;
  }, []);

  // True when any internal mapping field or selection differs from the last loaded/saved state
  const hasChanges = baselineInternalRef.current !== null &&
    JSON.stringify(computeInternalBaseline(sections)) !== JSON.stringify(baselineInternalRef.current);

  // Build section payload with only selected rows; custom items (no pcaUri) always included.
  // No "nothing selected yet -> send everything" fallback: an untouched checkbox column
  // renders every row unchecked, so it must filter down to nothing (bar customs), same as
  // a column the user explicitly cleared.
  const buildFilteredSections = useCallback(() => {
    return sections.map((section) => ({
      ...section,
      qualities: (section.qualities || []).filter((q) => q.selected || !q.pcaUri),
      activities: (section.activities || []).filter((a) => a.selected || !a.pcaUri),
    }));
  }, [sections]);

  // What a validation run vouches for. `payload` is exactly what Validate sends and Save
  // persists (selection applied, validation-derived status/counts left out), so any
  // change that would reach the server — a field, a checkbox, a UoM, the section order —
  // invalidates the run. `content` additionally covers rows that are not selected, so an
  // edit anywhere in the document asks for a fresh validation.
  const validationSignature = useCallback(() => JSON.stringify({
    content: computeInternalBaseline(sections),
    payload: buildFilteredSections().map((s) => ({
      classUri: s.pcaClass?.classUri || '',
      classLabel: s.pcaClass?.classLabel || '',
      qualities: (s.qualities || []).map((q) => [
        q.pcaName || '', q.pcaUri || '', q.symbol || '', q.uom || '', q.uomLabel || '', q.uomSymbol || '',
        q.internalName || '', q.internalUri || '', q.internalUnit || '', q.dataType || '',
      ]),
      activities: (s.activities || []).map((a) => [
        a.pcaName || '', a.pcaUri || '', a.internalName || '', a.internalUri || '', a.returnType || '',
      ]),
    })),
  }), [sections, buildFilteredSections, computeInternalBaseline]);

  useEffect(() => {
    if (!validationSnapshotRef.current) return;
    if (validationSignature() !== validationSnapshotRef.current) {
      setValidationStale(true);
    }
  }, [validationSignature]);

  const handleValidate = async () => {
    if (!documentId) return;
    setValidationError('');
    setValidationLoading(true);
    setValidationOutcome(null);
    setValidationOpen(true);

    try {
      const payload = { document_id: documentId, sections: buildFilteredSections() };
      const validatedSignature = validationSignature();
      const response = await validationAPI.validateAll(payload);
      applyValidationResults(response.data);
      validationSnapshotRef.current = validatedSignature;
      setValidationStale(false);
      setValidationOutcome(response.data?.overall_status ?? null);
    } catch (err) {
      console.error('Validation failed', err);
      setValidationError('Validation request failed. Please try again.');
    } finally {
      setValidationLoading(false);
    }
  };

  // Called when a violation item is clicked in the ValidationPanel
  const handleFocusViolation = useCallback(({ section_id, row_id, row_type, field }) => {
    setExpandedSection(section_id);
    setFocusedCell({ sectionId: section_id, rowId: row_id, rowType: row_type, field });

    // Clear highlight after 3 seconds
    if (focusClearTimer.current) clearTimeout(focusClearTimer.current);
    focusClearTimer.current = setTimeout(() => setFocusedCell(null), 3000);
  }, []);

  // Selection handlers — MappingTable works in terms of a Set of selected row ids;
  // translate that back into each row's own `selected` flag, which is what's persisted.
  const handleQualitySelectionChange = useCallback((sectionId, ids) => {
    const section = sections.find((s) => s.id === sectionId);
    if (!section) return;
    updateStoreSection(sectionId, {
      qualities: (section.qualities || []).map((q) => ({ ...q, selected: ids.has(q.id) })),
    });
  }, [sections, updateStoreSection]);

  const handleActivitySelectionChange = useCallback((sectionId, ids) => {
    const section = sections.find((s) => s.id === sectionId);
    if (!section) return;
    updateStoreSection(sectionId, {
      activities: (section.activities || []).map((a) => ({ ...a, selected: ids.has(a.id) })),
    });
  }, [sections, updateStoreSection]);

  // Called by OntologySection after lazy-loading from GraphDB + pre-populating internal
  // fields and each row's `selected` flag. Updates the section in the store AND advances
  // the internal baseline so hasChanges stays false. Baseline is NOT updated when in
  // historical-view mode — avoids dirty-state bleed on restore.
  const handleSectionLoaded = useCallback((sectionId, classUri, qualities, activities) => {
    updateStoreSection(sectionId, { qualities, activities });
    if (viewingHistoricalVersionRef.current) return;
    baselineInternalRef.current = {
      ...(baselineInternalRef.current || {}),
      [classUri]: {
        qualities: (qualities || []).map((q) => ({
          pcaUri: q.pcaUri || '',
          internalName: q.internalName || '',
          internalUri: q.internalUri || '',
          internalUnit: q.internalUnit || '',
          dataType: q.dataType || '',
          selected: !!q.selected,
        })),
        activities: (activities || []).map((a) => ({
          pcaUri: a.pcaUri || '',
          internalName: a.internalName || '',
          internalUri: a.internalUri || '',
          returnType: a.returnType || '',
          selected: !!a.selected,
        })),
      },
    };
  }, [updateStoreSection]);

  const handleSave = async () => {
    if (!documentId) return;
    setLoadingSave(true);
    try {
      const filteredSections = buildFilteredSections();
      const companyId = String(user?.company_id || '');
      const companyName = user?.company_name || '';
      const res = await versionsAPI.saveVersion(documentId, {
        content_json: {
          Title: documentMeta?.document_name || '',
          Version: documentMeta?.current_version || '',
          Ontologydata: filteredSections
            .filter((s) => s.pcaClass?.classUri)
            .map((s) => ({
              PCA_RDL_Class: s.pcaClass.classLabel || s.pcaClass.classUri,
              PCA_RDL_Class_URI: s.pcaClass.classUri,
              Mapped_Data: {
                Quality: (s.qualities || []).map((q) => {
                  const unitStr = q.uomLabel && q.uomSymbol
                    ? `${q.uomLabel} (${q.uomSymbol})`
                    : (q.uomLabel || q.uomSymbol || '');
                  return {
                    pca_rdl_quality_name: q.pcaName || '',
                    pca_rdl_quality_uri: q.pcaUri || '',
                    unit: unitStr || null,
                    symbol: q.symbol || null,
                    company_mapping_quality: q.internalName ? [{
                      company_id: companyId,
                      company_name: companyName,
                      company_mapping_quality_name: q.internalName,
                      company_mapping_quality_uri: q.internalUri || null,
                      company_mapping_quality_data_type: q.dataType || null,
                      company_mapping_quality_unit: q.internalUnit || null,
                    }] : [],
                  };
                }),
                Activities: (s.activities || []).map((a) => ({
                  pca_rdl_function_name: a.pcaName || '',
                  pca_rdl_function_uri: a.pcaUri || '',
                  company_mapping_potential: a.internalName ? [{
                    company_id: companyId,
                    company_name: companyName,
                    company_mapping_potential_name: a.internalName,
                    company_mapping_potential_uri: a.internalUri || null,
                    company_mapping_potential_return_type: a.returnType || null,
                  }] : [],
                })),
              },
            })),
          Metadata: {},
        },
      });
      // After save, reset baselines to current state
      baselineInternalRef.current = computeInternalBaseline(sections);
      baselineRef.current = 'loaded';
      validationSnapshotRef.current = null;
      setValidationStale(false);
      setValidationOutcome(null);
      const savedVersion = res?.data?.version || documentMeta?.current_version || '';
      setDocumentMeta((prev) => ({ ...prev, current_version: savedVersion }));
      setSavedDraftVersion(res?.data?.version ?? null);
      // The server's latest_document_history_id just advanced — repoint the IndexedDB
      // draft at the new version's own slot. No rehydrate: the current in-memory sections
      // ARE the new latest version and must not be overwritten by whatever (nothing yet)
      // sits under that new key; the next edit persists them there.
      if (res?.data?.document_history_id) {
        pointDraftAtVersion(documentId, res.data.document_history_id, { rehydrate: false });
      }
      setAutoSaveTime(new Date().toLocaleTimeString());
      setSaveDialogOpen(savedVersion);
      await loadVersionHistory();
    } catch (err) {
      console.error('Save failed', err);
    } finally {
      setLoadingSave(false);
    }
  };

  const handleExport = () => {
    const companyId = String(user?.company_id || '');
    const companyName = user?.company_name || '';
    const data = {
      Title: documentMeta?.document_name || '',
      Version: documentMeta?.current_version || '',
      Ontologydata: sections
        .filter((s) => s.pcaClass?.classUri)
        .map((s) => ({
          PCA_RDL_Class: s.pcaClass.classLabel || s.pcaClass.classUri,
          PCA_RDL_Class_URI: s.pcaClass.classUri,
          Mapped_Data: {
            Quality: (s.qualities || []).map((q) => {
              const unitStr = q.uomLabel && q.uomSymbol
                ? `${q.uomLabel} (${q.uomSymbol})`
                : (q.uomLabel || q.uomSymbol || '');
              return {
                pca_rdl_quality_name: q.pcaName || '',
                pca_rdl_quality_uri: q.pcaUri || '',
                unit: unitStr || null,
                symbol: q.symbol || null,
                company_mapping_quality: q.internalName ? [{
                  company_id: companyId,
                  company_name: companyName,
                  company_mapping_quality_name: q.internalName,
                  company_mapping_quality_uri: q.internalUri || null,
                  company_mapping_quality_data_type: q.dataType || null,
                  company_mapping_quality_unit: q.internalUnit || null,
                }] : [],
              };
            }),
            Activities: (s.activities || []).map((a) => ({
              pca_rdl_function_name: a.pcaName || '',
              pca_rdl_function_uri: a.pcaUri || '',
              company_mapping_potential: a.internalName ? [{
                company_id: companyId,
                company_name: companyName,
                company_mapping_potential_name: a.internalName,
                company_mapping_potential_uri: a.internalUri || null,
                company_mapping_potential_return_type: a.returnType || null,
              }] : [],
            })),
          },
        })),
      Metadata: {
        created_by: latestVersionInfo?.author_name || null,
        created_date: latestVersionInfo?.created_dt || new Date().toISOString(),
        ontology_version: latestVersionInfo?.ontology_version || null,
        previous_version: null,
      },
    };
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${(documentMeta?.document_name || 'document').replace(/\s+/g, '_')}_export.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const loadVersionHistory = async () => {
    if (!documentId) return;
    try {
      const response = await versionsAPI.getVersions(documentId);
      setVersionHistory(response.data.versions || []);
    } catch (err) {
      console.error('Failed to load version history', err);
    }
  };

  const getWorkspaceSections = () =>
    liveSectionsRef.current.length ? liveSectionsRef.current : sections;

  const loadComparisonTarget = async (baseVersionId, targetType, targetVersionId = null) => {
    if (!documentId || !baseVersionId) return;
    setCompareLoading(true);
    try {
      const baseResponse = await versionsAPI.getVersion(documentId, baseVersionId);
      const baseSectionsPayload = sectionsFromContentJson(baseResponse.data.content_json) || [];
      let targetSectionsPayload = [];
      let targetLabel = 'Current workspace';

      if (targetType === 'version' && targetVersionId) {
        const targetResponse = await versionsAPI.getVersion(documentId, targetVersionId);
        targetSectionsPayload = sectionsFromContentJson(targetResponse.data.content_json) || [];
        targetLabel = targetResponse.data.version || `v${targetVersionId}`;
      } else {
        // For workspace: resolve each section to its current selected rows.
        // Expanded sections use their own rows' `selected` flag; stub sections (never
        // expanded) fall back to the saved apiMappings rows' `selected` flag.
        const currentSections = liveSectionsRef.current.length ? liveSectionsRef.current : sections;
        targetSectionsPayload = currentSections.map((s) => {
          const hasData = (s.qualities?.length ?? 0) > 0 || (s.activities?.length ?? 0) > 0;
          const source = hasData
            ? s
            : (s.pcaClass?.classUri ? (apiMappings[s.pcaClass.classUri] || {}) : {});
          return {
            ...s,
            qualities: (source.qualities || []).filter((q) => q.selected || !q.pcaUri),
            activities: (source.activities || []).filter((a) => a.selected || !a.pcaUri),
          };
        });
      }

      setCompareBaseSections(baseSectionsPayload);
      setCompareTargetSections(targetSectionsPayload);
      setCompareTargetVersionLabel(targetLabel);
    } catch (err) {
      console.error('Failed to load comparison sections', err);
    } finally {
      setCompareLoading(false);
    }
  };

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

  const handleDownloadVersion = async (versionHistoryId) => {
    try {
      const res = await documentsAPI.exportDocument(documentId, versionHistoryId);
      const vLabel = versionHistory.find((v) => v.document_history_id === versionHistoryId)?.version || versionHistoryId;
      triggerJsonDownload(res.data, `${documentMeta?.document_name || 'document'}_v${vLabel}.json`);
    } catch {
      toast.error('Failed to download version');
    }
  };

  const handleCopyVersion = async (versionHistoryId) => {
    try {
      const res = await documentsAPI.exportDocument(documentId, versionHistoryId);
      await navigator.clipboard.writeText(JSON.stringify(res.data, null, 2));
      toast.success('JSON copied to clipboard');
    } catch {
      toast.error('Failed to copy version');
    }
  };

  const openCompareDialog = async (versionId) => {
    const baseVersion = versionHistory.find((v) => v.document_history_id === versionId);
    setCompareBaseVersionId(versionId);
    setCompareBaseVersionLabel(baseVersion?.version ? `v${baseVersion.version}` : `v${versionId}`);
    setCompareTargetType('workspace');
    setCompareTargetVersionId(null);
    setCompareTargetVersionLabel('Current workspace');
    setCompareOpen(true);
    await loadComparisonTarget(versionId, 'workspace', null);
  };

  const handleCompareTargetChange = async (type, versionId) => {
    setCompareTargetType(type);
    setCompareTargetVersionId(versionId);
    await loadComparisonTarget(compareBaseVersionId, type, versionId);
  };

  const computeSectionDiff = (sourceSections, targetSections) => {
    const getLabel = (sec) => sec.pcaClass?.classLabel || sec.pcaClass?.classUri || sec.id;
    const getUri = (sec) => sec.pcaClass?.classUri || sec.id;
    const sourceByUri = Object.fromEntries(sourceSections.map((sec) => [getUri(sec), sec]));
    const targetByUri = Object.fromEntries(targetSections.map((sec) => [getUri(sec), sec]));
    const added = targetSections.filter((sec) => !sourceByUri[getUri(sec)]);
    const removed = sourceSections.filter((sec) => !targetByUri[getUri(sec)]);
    return {
      added: added.length,
      removed: removed.length,
      changed: 0,
      details: [
        ...added.map((sec) => `Added section: ${getLabel(sec)}`),
        ...removed.map((sec) => `Removed section: ${getLabel(sec)}`),
      ],
    };
  };

  const restoreLatestVersion = () => {
    setDraftViewingHistorical(false);
    if (liveSectionsRef.current?.length) setStoreSections(liveSectionsRef.current);
    setApiMappings(originalApiMappingsRef.current);
    viewingHistoricalVersionRef.current = false;
    setSelectedVersionId(null);
    setSelectedVersionLabel(null);
    setVersionDiff(null);
    setViewingHistoricalVersion(false);
  };

  const loadWorkspaceVersion = async (versionId) => {
    // If user clicks the latest version in the sidebar, just restore to editable mode
    if (versionId === versionHistory[0]?.document_history_id) {
      restoreLatestVersion();
      return;
    }

    if (!documentId) return;
    setLoadingVersion(true);
    try {
      const versionResponse = await versionsAPI.getVersion(documentId, versionId);
      const versionData = versionResponse.data;
      const versionSections = sectionsFromContentJson(versionData.content_json) || [];
      const baseSections = liveSectionsRef.current.length ? liveSectionsRef.current : sections;
      setVersionDiff(computeSectionDiff(baseSections, versionSections));

      // Create collapsed stubs — PCA columns load fresh from GraphDB on expand (fixes
      // unit/symbol data being read from stored content_json instead of GraphDB)
      const stubs = versionSections.map((s) => ({ ...s, qualities: [], activities: [] }));

      // Internal mapping data per classUri for lazy-load pre-population
      const mappingsMap = {};
      versionSections.forEach((s) => {
        if (s.pcaClass?.classUri) {
          mappingsMap[s.pcaClass.classUri] = {
            qualities: s.qualities || [],
            activities: s.activities || [],
          };
        }
      });
      setApiMappings(mappingsMap);
      setDraftViewingHistorical(true);
      setStoreSections(stubs);
      viewingHistoricalVersionRef.current = true;
      setSelectedVersionId(versionId);
      setSelectedVersionLabel(versionData.version || versionData.document_version || versionId);
      setViewingHistoricalVersion(true);
      setAutoSaveTime(`Loaded v${versionData.version || versionId}`);
    } catch (err) {
      console.error('Failed to load version snapshot', err);
    } finally {
      setLoadingVersion(false);
    }
  };

  const loadDocument = async () => {
    if (!documentId) return;
    setLoadingDoc(true);
    setLoadError('');
    try {
      const [metaRes, latestRes] = await Promise.all([
        documentsAPI.getDocument(documentId),
        versionsAPI.getLatestVersion(documentId).catch(() => null),
      ]);

      setDocumentMeta(metaRes.data);

      if (latestRes?.data) {
        const { content_json: _cj, ...versionMeta } = latestRes.data;
        setLatestVersionInfo(versionMeta);
      }

      const serverVersion = latestRes?.data?.version ?? null;
      const latestHistoryId = latestRes?.data?.document_history_id ?? null;
      const buildMappings = (secs) => {
        const mappingsMap = {};
        (secs || []).forEach((s) => {
          if (s.pcaClass?.classUri) {
            mappingsMap[s.pcaClass.classUri] = {
              qualities: s.qualities || [],
              activities: s.activities || [],
            };
          }
        });
        return mappingsMap;
      };

      // Point the IndexedDB draft at the slot for this exact (document, latest-version)
      // pair and wait for it to load. The key itself encodes the version, so a hit here
      // unambiguously means "unsaved edits made on top of exactly what's on the server
      // right now" — there's no separate version-matching heuristic needed.
      await pointDraftAtVersion(documentId, latestHistoryId);
      const draft = useDocumentStore.getState();
      const hasMatchingDraft = draft.documentId === documentId && (draft.sections?.length ?? 0) > 0;

      const serverSections = sectionsFromContentJson(latestRes?.data?.content_json);
      // Baseline is always the server's last-saved content for this version — comparing
      // the live sections against it (rather than against a resumed draft) is what lets a
      // genuine unsaved edit show up as a pending change instead of being masked on resume.
      baselineInternalRef.current = computeInternalBaseline(serverSections || []);

      if (hasMatchingDraft) {
        // Each row in the resumed draft already carries its own pca_rdl/internal info and
        // `selected` flag from the previous session — used as-is, no re-derivation needed.
        const mappingsMap = buildMappings(draft.sections);
        originalApiMappingsRef.current = mappingsMap;
        setApiMappings(mappingsMap);
        baselineRef.current = 'loaded';
        return;
      }

      const hasContent = serverSections?.some(
        (s) => (s.qualities?.length ?? 0) > 0 || (s.activities?.length ?? 0) > 0
      );

      if (serverSections?.length && hasContent) {
        // Existing document with saved content — show collapsed stubs, lazy-load on expand
        const stubs = serverSections.map((s) => ({ ...s, qualities: [], activities: [] }));
        const mappingsMap = buildMappings(serverSections);
        originalApiMappingsRef.current = mappingsMap;
        setApiMappings(mappingsMap);
        openDocumentDraft(documentId, stubs, serverVersion);
      } else if (serverSections?.length) {
        // Version 1.0 or no content — load normally
        openDocumentDraft(documentId, serverSections, serverVersion);
      } else {
        const initialSections = [{ id: 'section1', pcaClass: null, errorCount: 0, warningCount: 0, qualities: [], activities: [] }];
        openDocumentDraft(documentId, initialSections, serverVersion);
      }
      baselineRef.current = 'loaded'; // keep non-null so old checks don't break
    } catch (err) {
      console.error('Failed to load document', err);
      setLoadError('Unable to load document.');
    } finally {
      setLoadingDoc(false);
    }
  };

  const handleDragEnd = (result) => {
    if (!result.destination || result.source.index === result.destination.index) return;
    const reordered = Array.from(sections);
    const [moved] = reordered.splice(result.source.index, 1);
    reordered.splice(result.destination.index, 0, moved);
    setStoreSections(reordered);
    setExpandedSection(moved.id);
  };

  useEffect(() => {
    // Wait for the IndexedDB draft to finish loading before fetching — otherwise
    // rehydration could land after loadDocument() and silently overwrite what it just loaded.
    if (!draftHydrated) return;
    loadDocument();
    loadVersionHistory();
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [documentId, draftHydrated]);

  // The actual write now happens automatically (debounced, in useDocumentStore's
  // persist middleware) — this just mirrors that ~800ms cadence for the UI label.
  useEffect(() => {
    if (!documentId || viewingHistoricalVersion) return;
    liveSectionsRef.current = sections;
    if (autoSaveTimer.current) clearTimeout(autoSaveTimer.current);
    autoSaveTimer.current = setTimeout(() => {
      setAutoSaveTime(new Date().toLocaleTimeString());
    }, 800);
    return () => { if (autoSaveTimer.current) clearTimeout(autoSaveTimer.current); };
  }, [documentId, sections, viewingHistoricalVersion]);

  // Keep ref in sync with state for use inside callbacks without adding it as a dep
  useEffect(() => { viewingHistoricalVersionRef.current = viewingHistoricalVersion; }, [viewingHistoricalVersion]);

  // Clear focus timer on unmount
  useEffect(() => () => { if (focusClearTimer.current) clearTimeout(focusClearTimer.current); }, []);

  const handleAddSection = () => {
    const nextId = `section-${Date.now()}`;
    addStoreSection({ id: nextId, pcaClass: null, errorCount: 0, warningCount: 0 });
    setExpandedSection(nextId);
  };

  const handleSectionChange = (sectionId, field, value) => {
    updateStoreSection(sectionId, { [field]: value });
  };

  const handleDeleteSection = (sectionId) => {
    removeStoreSection(sectionId);
  };

  return (
    <Box sx={{ display: 'flex', height: 'calc(100vh - 56px)', mt: -3, mx: -3 }}>
      {/* ── Left Sidebar: Version History ── */}
      <Box
        sx={{
          width: versionSidebarOpen ? 240 : 40,
          transition: 'width 0.2s ease',
          borderRight: '1px solid',
          borderColor: 'divider',
          bgcolor: 'background.paper',
          display: 'flex',
          flexDirection: 'column',
          overflowY: 'auto',
          flexShrink: 0,
          overflow: 'hidden',
        }}
      >
        <Box sx={{ p: versionSidebarOpen ? 2 : 0.5, borderBottom: '1px solid', borderColor: 'divider', display: 'flex', justifyContent: versionSidebarOpen ? 'space-between' : 'center', alignItems: 'center', flexShrink: 0 }}>
          {versionSidebarOpen && (
            <Typography variant="body2" fontWeight={700} letterSpacing={0.5} color="text.secondary" noWrap>
              VERSION HISTORY
            </Typography>
          )}
          <IconButton size="small" onClick={() => setVersionSidebarOpen((o) => !o)}>
            {versionSidebarOpen ? <ChevronLeftIcon fontSize="small" /> : <ChevronRightIcon fontSize="small" />}
          </IconButton>
        </Box>
        {versionSidebarOpen && (
          <Box sx={{ p: 1.5, flex: 1 }}>
            <VersionHistorySidebar
              versions={versionHistory}
              selectedVersionId={selectedVersionId}
              onVersionSelect={loadWorkspaceVersion}
              onCompareVersion={openCompareDialog}
              onDownloadVersion={handleDownloadVersion}
              onCopyVersion={handleCopyVersion}
            />
          </Box>
        )}
      </Box>

      {/* ── Main Center Panel ── */}
      <Box sx={{ flex: 1, display: 'flex', flexDirection: 'column', overflow: 'hidden', minWidth: 0 }}>
        {/* Document Toolbar — sticky so it never scrolls away */}
        <AppBar
          position="sticky"
          color="inherit"
          elevation={1}
          sx={{ borderBottom: '1px solid', borderColor: 'divider', flexShrink: 0, top: 0, zIndex: 200 }}
        >
          <Toolbar variant="dense" sx={{ gap: 1, minHeight: 52 }}>
            <Tooltip title="Back to documents">
              <IconButton size="small" onClick={() => navigate('/dashboard')} sx={{ mr: 0.5 }}>
                <BackIcon fontSize="small" />
              </IconButton>
            </Tooltip>

            <Typography variant="subtitle1" fontWeight={700} sx={{ flex: 1 }} noWrap>
              {loadingDoc ? 'Loading document...' : documentMeta?.document_name || 'Untitled Document'}
            </Typography>

            <Chip
              label={loadingDoc ? '...' : `v${documentMeta?.current_version || '1.0'}`}
              size="small"
              color="primary"
              variant="outlined"
              sx={{ fontWeight: 700 }}
            />
            {latestVersionInfo?.ontology_version && (
              <Chip
                label={`Ontology ${latestVersionInfo.ontology_version}`}
                size="small"
                variant="outlined"
                sx={{ fontWeight: 600, fontSize: '0.69rem', color: 'text.secondary', borderColor: 'divider' }}
              />
            )}

            <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5, color: 'text.secondary' }}>
              <ClockIcon sx={{ fontSize: 15 }} />
              <Typography variant="caption">Auto-saved: {autoSaveTime || 'Not saved yet'}</Typography>
            </Box>

            <Tooltip title={viewingHistoricalVersion ? 'Viewing a historical version' : !hasChanges ? 'No changes to validate' : ''}>
              <span>
                <Button
                  id="validate-btn"
                  variant="contained"
                  size="small"
                  startIcon={<ValidateIcon />}
                  onClick={handleValidate}
                  disabled={viewingHistoricalVersion || !hasChanges || validationLoading}
                  sx={{ minWidth: 100 }}
                >
                  {validationLoading ? 'Validating...' : 'Validate'}
                </Button>
              </span>
            </Tooltip>

            <Tooltip title={
              viewingHistoricalVersion
                ? 'Viewing a historical version'
                : !hasChanges
                  ? 'No changes to save'
                  : validationLoading
                    ? 'Validation in progress'
                    : validationStale
                      ? 'Sections changed — revalidate before saving'
                      : validationOutcome === 'error'
                        ? 'Validation found errors — fix them and revalidate before saving'
                        : validationOutcome === 'incomplete'
                          ? 'Validation incomplete — GraphDB was unavailable; revalidate before saving'
                          : !validationPassed
                            ? 'Run validation before saving'
                            : ''
            }>
              <span>
                <Button
                  id="save-btn"
                  variant="outlined"
                  size="small"
                  startIcon={loadingSave ? <CircularProgress size={14} /> : <SaveIcon />}
                  onClick={handleSave}
                  disabled={viewingHistoricalVersion || !hasChanges || validationLoading || validationStale || !validationPassed || loadingSave}
                  sx={{ minWidth: 80 }}
                >
                  Save
                </Button>
              </span>
            </Tooltip>
          </Toolbar>

          <Tabs
            value={tab}
            onChange={(_, v) => setTab(v)}
            sx={{ px: 2, minHeight: 40, '& .MuiTab-root': { minHeight: 40, py: 0, fontWeight: 600 } }}
          >
            <Tab id="tab-editing" icon={<EditIcon fontSize="small" />} iconPosition="start" label="Editing" />
            <Tab id="tab-comparison" icon={<CompareIcon fontSize="small" />} iconPosition="start" label="Cross-company comparison" />
          </Tabs>
        </AppBar>

        {/* ── Editing Tab Content ── */}
        <TabPanel value={tab} index={0}>
          <Box sx={{ p: 3, flex: 1, bgcolor: 'grey.50', overflowY: 'auto' }}>
            {loadError ? (
              <Alert severity="error">{loadError}</Alert>
            ) : loadingDoc ? (
              <Box sx={{ display: 'flex', justifyContent: 'center', py: 8 }}>
                <CircularProgress />
              </Box>
            ) : (
              <>
                {selectedVersionId && (
                  <Box sx={{ mb: 2, p: 2, bgcolor: 'background.paper', border: '1px solid', borderColor: 'warning.light', borderRadius: 1 }}>
                    <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 1 }}>
                      <Box>
                        <Typography variant="subtitle2" fontWeight={700} color="warning.dark">
                          Viewing historical version v{selectedVersionLabel} (read-only)
                        </Typography>
                        <Typography variant="caption" color="text.secondary">
                          Expand a section to load its properties from GraphDB. Only mapped items are shown.
                        </Typography>
                      </Box>
                      <Button
                        size="small"
                        variant="contained"
                        color="warning"
                        onClick={restoreLatestVersion}
                      >
                        Restore latest version
                      </Button>
                    </Box>
                  </Box>
                )}
                {loadingVersion && (
                  <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 2 }}>
                    <CircularProgress size={18} />
                    <Typography variant="body2" color="text.secondary">Loading version snapshot...</Typography>
                  </Box>
                )}
                <DragDropContext onDragEnd={handleDragEnd}>
                  <Droppable droppableId="sections-droppable">
                    {(provided) => (
                      <Box ref={provided.innerRef} {...provided.droppableProps}>
                        {sections.map((section, index) => (
                          <Draggable key={section.id} draggableId={section.id} index={index}>
                            {(providedDraggable) => (
                              <Box ref={providedDraggable.innerRef} {...providedDraggable.draggableProps} sx={{ mb: 2 }}>
                                <OntologySection
                                  key={`${section.id}-${selectedVersionId ?? 'live'}`}
                                  section={section}
                                  expanded={expandedSection === section.id}
                                  onAccordionChange={(_, isExpanded) => setExpandedSection(isExpanded ? section.id : false)}
                                  onChangeState={(field, val) => handleSectionChange(section.id, field, val)}
                                  onDelete={() => handleDeleteSection(section.id)}
                                  dragHandleProps={providedDraggable.dragHandleProps}
                                  selectedQualityIds={getSelectedQualityIds(section)}
                                  onQualitySelectionChange={(ids) => handleQualitySelectionChange(section.id, ids)}
                                  selectedActivityIds={getSelectedActivityIds(section)}
                                  onActivitySelectionChange={(ids) => handleActivitySelectionChange(section.id, ids)}
                                  focusedCell={focusedCell?.sectionId === section.id ? focusedCell : null}
                                  excludedClassUris={sections
                                    .filter((s) => s.id !== section.id && s.pcaClass?.classUri)
                                    .map((s) => s.pcaClass.classUri)}
                                  readOnly={viewingHistoricalVersion}
                                  apiMappings={apiMappings[section.pcaClass?.classUri] || null}
                                  onSectionLoaded={handleSectionLoaded}
                                  documentVersionId={selectedVersionId || documentId}
                                />
                              </Box>
                            )}
                          </Draggable>
                        ))}
                        {provided.placeholder}
                      </Box>
                    )}
                  </Droppable>
                </DragDropContext>
              </>
            )}
            {!viewingHistoricalVersion && (
              <Button
                id="add-section-btn"
                variant="outlined"
                fullWidth
                sx={{ mt: 2, borderStyle: 'dashed', borderColor: 'primary.main', color: 'primary.main' }}
                onClick={handleAddSection}
              >
                + Add ontology section
              </Button>
            )}
          </Box>
        </TabPanel>

        {/* ── Cross-company Comparison Tab Content ── */}
        <TabPanel value={tab} index={1}>
          <Box sx={{ p: 3, flex: 1, bgcolor: 'grey.50', overflowY: 'auto' }}>
            <CrossCompanyComparison />
          </Box>
        </TabPanel>
      </Box>

      {/* ── Right: Validation side panel ── */}
      <ValidationPanel
        open={validationOpen}
        onClose={() => setValidationOpen(false)}
        onOpen={() => setValidationOpen(true)}
        loading={validationLoading}
        error={validationError}
        results={validationResults}
        stale={validationStale}
        onFocusViolation={handleFocusViolation}
      />

      <VersionComparisonDialog
        open={compareOpen}
        onClose={() => setCompareOpen(false)}
        baseLabel={compareBaseVersionLabel}
        targetLabel={compareTargetVersionLabel}
        versionOptions={versionHistory
          .map((v) => ({
            id: v.document_history_id,
            label: `v${v.version} · ${new Date(v.created_dt).toLocaleDateString()}`,
          }))}
        targetType={compareTargetType}
        targetVersionId={compareTargetVersionId}
        onTargetTypeChange={handleCompareTargetChange}
        loading={compareLoading}
        baseSections={compareBaseSections}
        targetSections={compareTargetSections}
        isLeftNewer={
          compareTargetType !== 'workspace' &&
          (versionHistory.find((v) => v.document_history_id === compareBaseVersionId)?.version ?? 0) >
          (versionHistory.find((v) => v.document_history_id === compareTargetVersionId)?.version ?? 0)
        }
      />

      <SaveConfirmationDialog
        open={!!saveDialogOpen}
        onClose={() => setSaveDialogOpen(false)}
        version={saveDialogOpen || ''}
        savedAt={autoSaveTime}
        onViewHistory={() => { setSaveDialogOpen(false); setVersionSidebarOpen(true); }}
        onExport={handleExport}
      />
    </Box>
  );
};
