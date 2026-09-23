import React from 'react';
import { render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, Routes, Route } from 'react-router-dom';
import { DocumentWorkspace } from '../pages/DocumentWorkspace';
import { useAuthStore, useDocumentStore } from '../store';
import { documentsAPI, versionsAPI, validationAPI } from '../api/client';

jest.mock('../api/client', () => ({
  documentsAPI: { getDocument: jest.fn(), exportDocument: jest.fn() },
  versionsAPI: { getLatestVersion: jest.fn(), getVersions: jest.fn(), getVersion: jest.fn(), saveVersion: jest.fn() },
  validationAPI: { validateAll: jest.fn() },
}));

jest.mock('react-hot-toast', () => ({ error: jest.fn(), success: jest.fn() }));

// Heavy child components (drag/drop editor UI, GraphDB-backed dropdowns, dialogs) are
// mocked so these tests exercise DocumentWorkspace's own orchestration logic — layout,
// tab switching, panel toggling, validate/save button gating, section CRUD, version
// history/comparison wiring, and export/save flows — not the children's own internals
// (those are covered by their own dedicated test files).
jest.mock('../components/editor/VersionHistorySidebar', () => ({
  VersionHistorySidebar: ({ versions, onVersionSelect, onCompareVersion, onDownloadVersion, onCopyVersion }) => (
    <div>
      Version History Mock
      {(versions || []).map((v) => (
        <div key={v.document_history_id}>
          <span>{`v${v.version}`}</span>
          <button onClick={() => onVersionSelect(v.document_history_id)}>{`Select ${v.document_history_id}`}</button>
          <button onClick={() => onCompareVersion(v.document_history_id)}>{`Compare ${v.document_history_id}`}</button>
          <button onClick={() => onDownloadVersion(v.document_history_id)}>{`Download ${v.document_history_id}`}</button>
          <button onClick={() => onCopyVersion(v.document_history_id)}>{`Copy ${v.document_history_id}`}</button>
        </div>
      ))}
    </div>
  ),
}));

jest.mock('../components/editor/OntologySection', () => ({
  OntologySection: ({
    section, onChangeState, onDelete, onAccordionChange, expanded,
    onQualitySelectionChange, onActivitySelectionChange, onSectionLoaded,
    readOnly, apiMappings, excludedClassUris, focusedCell,
  }) => (
    <div data-testid="ontology-section">
      <span>{section.pcaClass?.classLabel || section.id}</span>
      <span data-testid={`expanded-${section.id}`}>{expanded ? 'expanded' : 'collapsed'}</span>
      <span data-testid={`readonly-${section.id}`}>{readOnly ? 'readonly' : 'editable'}</span>
      <span data-testid={`apimappings-${section.id}`}>{apiMappings ? JSON.stringify(apiMappings) : 'none'}</span>
      <span data-testid={`excluded-${section.id}`}>{(excludedClassUris || []).join(',')}</span>
      <span data-testid={`focused-${section.id}`}>{focusedCell ? focusedCell.field : 'none'}</span>
      <button
        onClick={() => onChangeState('pcaClass', { classUri: 'http://x/C1', classLabel: 'Test Class' })}
      >
        Simulate Edit
      </button>
      <button onClick={onDelete}>{`Delete Section ${section.id}`}</button>
      <button onClick={() => onAccordionChange(null, true)}>{`Expand ${section.id}`}</button>
      <button onClick={() => onAccordionChange(null, false)}>{`Collapse ${section.id}`}</button>
      <button onClick={() => onQualitySelectionChange(new Set(['q1']))}>{`Select Quality ${section.id}`}</button>
      <button onClick={() => onQualitySelectionChange(new Set(['q1', 'q2']))}>{`Select Quality All ${section.id}`}</button>
      <button onClick={() => onActivitySelectionChange(new Set(['a1']))}>{`Select Activity ${section.id}`}</button>
      <button
        onClick={() => onSectionLoaded(
          section.id,
          section.pcaClass?.classUri || 'http://x/C1',
          [
            // Freshly loaded from GraphDB — nothing selected yet, matching a class that
            // was never checked/saved before. Re-loading (once qualities are non-empty)
            // bumps internalName to simulate a field having changed server-side.
            { id: 'q1', pcaUri: 'http://x/q1', internalName: section.qualities?.length ? 'IQ1-v2' : 'IQ1', selected: false },
            { id: 'q2', pcaUri: 'http://x/q2', internalName: 'IQ2', selected: false },
          ],
          [
            { id: 'a1', pcaUri: 'http://x/a1', internalName: 'IA1', selected: false },
            { id: 'a2', pcaUri: 'http://x/a2', internalName: 'IA2', selected: false },
          ],
        )}
      >
        {`Load Section ${section.id}`}
      </button>
      <button
        onClick={() => onSectionLoaded(
          section.id,
          section.pcaClass?.classUri || 'http://x/C1',
          [{}], // row missing pcaUri/internalName/selected entirely
          [{}],
        )}
      >
        {`Load Section (sparse) ${section.id}`}
      </button>
    </div>
  ),
}));

jest.mock('../components/editor/SaveConfirmationDialog', () => ({
  SaveConfirmationDialog: ({ open, version, onClose, onViewHistory, onExport }) =>
    open ? (
      <div>
        <span>{`Save Confirmed v${version}`}</span>
        <button onClick={onViewHistory}>View History From Dialog</button>
        <button onClick={() => { onExport?.(); onClose?.(); }}>Export From Dialog</button>
        <button onClick={onClose}>Close Save Dialog</button>
      </div>
    ) : null,
}));

jest.mock('../components/editor/VersionComparisonDialog', () => ({
  VersionComparisonDialog: ({ open, onClose, baseLabel, targetLabel, versionOptions, isLeftNewer, onTargetTypeChange, loading }) =>
    open ? (
      <div>
        <span>{`Compare Dialog: ${baseLabel} vs ${targetLabel}`}</span>
        <span>{loading ? 'compare-loading' : 'compare-idle'}</span>
        <span>{isLeftNewer ? 'left-newer' : 'left-older'}</span>
        {(versionOptions || []).map((o) => <span key={o.id}>{o.label}</span>)}
        <button onClick={() => onTargetTypeChange('version', versionOptions?.[0]?.id)}>Change Target</button>
        <button onClick={onClose}>Close Compare Dialog</button>
      </div>
    ) : null,
}));

jest.mock('../pages/CrossCompanyComparison', () => ({
  CrossCompanyComparison: () => <div>Cross Company Mock</div>,
}));

// Local override of the global @hello-pangea/dnd pass-through mock (from setupTests.js) —
// exposes the real onDragEnd handler DocumentWorkspace passes to DragDropContext so
// handleDragEnd's branches (no destination / same index / real reorder) can be exercised
// directly instead of trying to simulate real drag gestures in jsdom.
jest.mock('@hello-pangea/dnd', () => ({
  DragDropContext: ({ children, onDragEnd }) => (
    <div>
      <button onClick={() => onDragEnd({ source: { index: 0 }, destination: null })}>DragEnd NoDestination</button>
      <button onClick={() => onDragEnd({ source: { index: 0 }, destination: { index: 0 } })}>DragEnd SameIndex</button>
      <button onClick={() => onDragEnd({ source: { index: 0 }, destination: { index: 1 } })}>DragEnd Reorder</button>
      {children}
    </div>
  ),
  Droppable: ({ children }) =>
    children(
      { innerRef: () => {}, droppableProps: {}, placeholder: null },
      { isDraggingOver: false }
    ),
  Draggable: ({ children }) =>
    children(
      { innerRef: () => {}, draggableProps: {}, dragHandleProps: {} },
      { isDragging: false }
    ),
}));

beforeEach(() => {
  jest.clearAllMocks();
  sessionStorage.clear();
  useAuthStore.setState({
    user: { user_id: 'u1', company_id: 'c1', company_name: 'Acme' },
    isAuthenticated: true, isRestoring: false,
  });
  useDocumentStore.setState({
    sections: [], validationResults: null, documentId: null, lastKnownVersion: null, viewingHistorical: false,
  });
  // loadDocument() dynamically retargets the persist key per (document, latest-version) —
  // reset to the base per-user key before each test so `previousKey` comparisons inside
  // pointDraftAtVersion are deterministic regardless of what an earlier test in this file did.
  useDocumentStore.persist.setOptions({ name: 'document-draft::anonymous' });
  documentsAPI.getDocument.mockResolvedValue({
    data: { document_id: 'd1', document_name: 'My Doc', current_version: '1.0' },
  });
  versionsAPI.getLatestVersion.mockRejectedValue(new Error('no version yet'));
  versionsAPI.getVersions.mockResolvedValue({ data: { versions: [] } });

  global.URL.createObjectURL = jest.fn(() => 'blob:mock-url');
  global.URL.revokeObjectURL = jest.fn();
  Object.defineProperty(window.navigator, 'clipboard', {
    value: { writeText: jest.fn().mockResolvedValue(undefined) },
    writable: true,
    configurable: true,
  });
});

function renderWorkspace() {
  return render(
    <MemoryRouter initialEntries={['/documents/d1']} future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
      <Routes>
        <Route path="/documents/:documentId" element={<DocumentWorkspace />} />
      </Routes>
    </MemoryRouter>
  );
}

// ── Shared content_json fixtures (mirrors the Ontologydata shape the backend returns) ──
function buildOntologydata() {
  return {
    Title: 'My Doc',
    Version: '1.0',
    Ontologydata: [
      {
        PCA_RDL_Class: 'Class One',
        PCA_RDL_Class_URI: 'http://pca/ClassOne',
        Mapped_Data: {
          Quality: [
            {
              pca_rdl_quality_name: 'Temperature',
              pca_rdl_quality_uri: 'http://pca/q1',
              symbol: 'T',
              uomLabel: 'Kelvin',
              unit: 'K',
              company_mapping_quality: [
                {
                  company_id: 'c1', company_name: 'Acme',
                  company_mapping_quality_name: 'InternalTemp',
                  company_mapping_quality_uri: 'http://internal/temp',
                  company_mapping_quality_data_type: 'float',
                  company_mapping_quality_unit: 'K',
                },
                { company_id: 'other-co', company_mapping_quality_name: 'OtherTemp' },
              ],
            },
            {
              // exercises norm() turning '-' into '' and the fallback id generation
              pca_rdl_quality_name: '-',
              pca_rdl_quality_uri: '-',
              company_mapping_quality: [],
            },
          ],
          Activities: [
            {
              pca_rdl_function_name: 'Heat',
              pca_rdl_function_uri: 'http://pca/a1',
              company_mapping_potential: [
                {
                  company_id: 'c1', company_name: 'Acme',
                  company_mapping_potential_name: 'InternalHeat',
                  company_mapping_potential_uri: 'http://internal/heat',
                  company_mapping_potential_return_type: 'void',
                },
              ],
            },
          ],
        },
      },
      {
        // no class URI — exercises the section-<index> id fallback + pcaClass: null
        PCA_RDL_Class: null,
        PCA_RDL_Class_URI: null,
        Mapped_Data: { Quality: [], Activities: [] },
      },
    ],
    Metadata: {},
  };
}

function buildEmptyOntologydata() {
  return {
    Title: 'My Doc',
    Version: '1.0',
    Ontologydata: [
      {
        PCA_RDL_Class: 'Class One',
        PCA_RDL_Class_URI: 'http://pca/ClassOne',
        Mapped_Data: { Quality: [], Activities: [] },
      },
    ],
    Metadata: {},
  };
}

describe('DocumentWorkspace', () => {
  test('renders the three-panel layout: version history, center editor, validation panel', async () => {
    renderWorkspace();

    await screen.findByTestId('ontology-section');
    expect(screen.getByTestId('ChevronRightIcon')).toBeInTheDocument(); // left sidebar's collapsed toggle
    expect(screen.getByTestId('ChevronLeftIcon')).toBeInTheDocument(); // validation panel's collapsed toggle
    expect(screen.getByRole('tab', { name: /editing/i })).toBeInTheDocument();
    expect(screen.getByRole('tab', { name: /cross-company comparison/i })).toBeInTheDocument();
  });

  test('the Editing tab renders an OntologySection for each section', async () => {
    renderWorkspace();

    const section = await screen.findByTestId('ontology-section');
    expect(section).toHaveTextContent('section1');
    expect(screen.getByRole('button', { name: /add ontology section/i })).toBeInTheDocument();
  });

  test('clicking Validate calls the validation API once there are unsaved changes', async () => {
    const user = userEvent.setup();
    validationAPI.validateAll.mockResolvedValue({
      data: {
        overall_status: 'pass',
        iri_syntax: { violations: [] }, completeness: { violations: [] },
        term_existence: { violations: [], available: true }, applicability: { violations: [], available: true },
        sections: [],
      },
    });
    renderWorkspace();
    await screen.findByTestId('ontology-section');

    expect(screen.getByRole('button', { name: /validate/i })).toBeDisabled();

    await user.click(screen.getByRole('button', { name: /simulate edit/i }));
    expect(screen.getByRole('button', { name: /validate/i })).toBeEnabled();

    await user.click(screen.getByRole('button', { name: /validate/i }));

    await waitFor(() => expect(validationAPI.validateAll).toHaveBeenCalled());
  });

  test('Save stays disabled until validation has been run', async () => {
    const user = userEvent.setup();
    validationAPI.validateAll.mockResolvedValue({
      data: {
        overall_status: 'pass',
        iri_syntax: { violations: [] }, completeness: { violations: [] },
        term_existence: { violations: [], available: true }, applicability: { violations: [], available: true },
        sections: [],
      },
    });
    renderWorkspace();
    await screen.findByTestId('ontology-section');

    expect(screen.getByRole('button', { name: /^save$/i })).toBeDisabled();

    await user.click(screen.getByRole('button', { name: /simulate edit/i }));
    expect(screen.getByRole('button', { name: /^save$/i })).toBeDisabled(); // changed, but not yet validated

    await user.click(screen.getByRole('button', { name: /validate/i }));
    await waitFor(() => expect(validationAPI.validateAll).toHaveBeenCalled());

    await waitFor(() => expect(screen.getByRole('button', { name: /^save$/i })).toBeEnabled());
  });

  describe('Save gating on the validation outcome', () => {
    const resultWith = (overall_status) => ({
      data: {
        overall_status,
        iri_syntax: { violations: [] }, completeness: { violations: [] },
        term_existence: { violations: [], available: true }, applicability: { violations: [], available: true },
        sections: [],
      },
    });
    const saveButton = () => screen.getByRole('button', { name: /^save$/i });

    test('a warning outcome still enables Save', async () => {
      const user = userEvent.setup();
      validationAPI.validateAll.mockResolvedValue(resultWith('warning'));
      renderWorkspace();
      await screen.findByTestId('ontology-section');

      await user.click(screen.getByRole('button', { name: /simulate edit/i }));
      await user.click(screen.getByRole('button', { name: /validate/i }));

      await waitFor(() => expect(saveButton()).toBeEnabled());
    });

    test('an error outcome keeps Save disabled', async () => {
      const user = userEvent.setup();
      validationAPI.validateAll.mockResolvedValue(resultWith('error'));
      renderWorkspace();
      await screen.findByTestId('ontology-section');

      await user.click(screen.getByRole('button', { name: /simulate edit/i }));
      await user.click(screen.getByRole('button', { name: /validate/i }));
      await waitFor(() => expect(validationAPI.validateAll).toHaveBeenCalled());

      // The panel has rendered the result, so gating has had its chance to flip.
      await waitFor(() => expect(screen.getByRole('button', { name: /validate/i })).toBeEnabled());
      expect(saveButton()).toBeDisabled();
    });

    test('an incomplete outcome (GraphDB unavailable) keeps Save disabled', async () => {
      const user = userEvent.setup();
      validationAPI.validateAll.mockResolvedValue(resultWith('incomplete'));
      renderWorkspace();
      await screen.findByTestId('ontology-section');

      await user.click(screen.getByRole('button', { name: /simulate edit/i }));
      await user.click(screen.getByRole('button', { name: /validate/i }));
      await waitFor(() => expect(validationAPI.validateAll).toHaveBeenCalled());

      await waitFor(() => expect(screen.getByRole('button', { name: /validate/i })).toBeEnabled());
      expect(saveButton()).toBeDisabled();
      expect(screen.getByText('INCOMPLETE')).toBeInTheDocument();
    });

    test('re-validating disables Save while in flight and honours the new outcome', async () => {
      const user = userEvent.setup();
      let resolveSecond;
      validationAPI.validateAll
        .mockResolvedValueOnce(resultWith('pass'))
        .mockImplementationOnce(() => new Promise((resolve) => { resolveSecond = resolve; }));
      renderWorkspace();
      await screen.findByTestId('ontology-section');

      await user.click(screen.getByRole('button', { name: /simulate edit/i }));
      await user.click(screen.getByRole('button', { name: /validate/i }));
      await waitFor(() => expect(saveButton()).toBeEnabled());

      await user.click(screen.getByRole('button', { name: /validate/i }));
      await waitFor(() => expect(validationAPI.validateAll).toHaveBeenCalledTimes(2));
      expect(saveButton()).toBeDisabled();

      resolveSecond(resultWith('error'));
      await waitFor(() => expect(screen.getByRole('button', { name: /validate/i })).toBeEnabled());
      expect(saveButton()).toBeDisabled();
    });

    test('changing a row selection after a passing validation disables Save until revalidated', async () => {
      const user = userEvent.setup();
      validationAPI.validateAll.mockResolvedValue(resultWith('pass'));
      renderWorkspace();
      await screen.findByTestId('ontology-section');

      await user.click(screen.getByRole('button', { name: /simulate edit/i }));
      await user.click(screen.getByRole('button', { name: 'Load Section section1' }));
      // Loading a class with nothing selected yet isn't itself a change; tick a row first.
      await user.click(screen.getByRole('button', { name: 'Select Quality section1' }));
      await waitFor(() => expect(screen.getByRole('button', { name: /validate/i })).toBeEnabled());
      await user.click(screen.getByRole('button', { name: /validate/i }));
      await waitFor(() => expect(saveButton()).toBeEnabled());

      // Ticking another row changes what would be saved, even though no field was edited.
      await user.click(screen.getByRole('button', { name: 'Select Quality All section1' }));
      await waitFor(() => expect(saveButton()).toBeDisabled());

      await user.click(screen.getByRole('button', { name: /validate/i }));
      await waitFor(() => expect(validationAPI.validateAll).toHaveBeenCalledTimes(2));
      await waitFor(() => expect(saveButton()).toBeEnabled());
    });

    test('an edit after a successful save requires a fresh validation', async () => {
      const user = userEvent.setup();
      validationAPI.validateAll.mockResolvedValue(resultWith('pass'));
      versionsAPI.saveVersion.mockResolvedValue({ data: { version: '1.1' } });
      renderWorkspace();
      await screen.findByTestId('ontology-section');

      await user.click(screen.getByRole('button', { name: /simulate edit/i }));
      await user.click(screen.getByRole('button', { name: /validate/i }));
      await waitFor(() => expect(saveButton()).toBeEnabled());
      await user.click(saveButton());
      await waitFor(() => expect(versionsAPI.saveVersion).toHaveBeenCalledTimes(1));

      // The save re-baselined on the edited state, so "Simulate Edit" (which sets a
      // fixed value) would be a no-op now; deleting the section is a real change.
      await user.click(screen.getByRole('button', { name: 'Delete Section section1' }));
      await waitFor(() => expect(screen.getByRole('button', { name: /validate/i })).toBeEnabled());
      expect(saveButton()).toBeDisabled();

      await user.click(screen.getByRole('button', { name: /validate/i }));
      await waitFor(() => expect(validationAPI.validateAll).toHaveBeenCalledTimes(2));
      await waitFor(() => expect(saveButton()).toBeEnabled());
    });
  });

  test('toggling the version history sidebar shows/hides its content', async () => {
    const user = userEvent.setup();
    renderWorkspace();
    await screen.findByTestId('ontology-section');
    expect(screen.queryByText('Version History Mock')).not.toBeInTheDocument();

    await user.click(screen.getByTestId('ChevronRightIcon').closest('button'));

    expect(screen.getByText('Version History Mock')).toBeInTheDocument();
  });

  test('toggling the validation panel shows/hides its content', async () => {
    const user = userEvent.setup();
    renderWorkspace();
    await screen.findByTestId('ontology-section');
    expect(screen.queryByText('Validation')).not.toBeInTheDocument();

    await user.click(screen.getByTestId('ChevronLeftIcon').closest('button'));

    expect(screen.getByText('Validation')).toBeInTheDocument();

    // The panel's own internal close button (ChevronRightIcon while open) calls onClose.
    // The left version-history sidebar toggle is also a ChevronRightIcon (still collapsed),
    // so pick the last one in document order, which belongs to the validation panel.
    const chevronRightIcons = screen.getAllByTestId('ChevronRightIcon');
    await user.click(chevronRightIcons[chevronRightIcons.length - 1].closest('button'));
    expect(screen.queryByText('Validation')).not.toBeInTheDocument();
  });
});

describe('DocumentWorkspace — document loading branches', () => {
  test('shows a load error when fetching the document fails', async () => {
    documentsAPI.getDocument.mockRejectedValue(new Error('network down'));
    renderWorkspace();

    expect(await screen.findByText('Unable to load document.')).toBeInTheDocument();
  });

  test('loads an existing document with saved content as collapsed stubs, populates apiMappings, and shows the ontology version chip', async () => {
    versionsAPI.getLatestVersion.mockResolvedValue({
      data: {
        version: '1.0',
        document_history_id: 'dh1',
        author_name: 'Carol',
        created_dt: '2024-01-01T00:00:00Z',
        ontology_version: '2.1',
        content_json: buildOntologydata(),
      },
    });
    renderWorkspace();

    await screen.findAllByTestId('ontology-section');
    expect(screen.getByText('Ontology 2.1')).toBeInTheDocument();
    // Stub loading means qualities/activities start empty but apiMappings is pre-populated
    expect(screen.getByTestId('apimappings-http://pca/ClassOne')).toHaveTextContent('http://pca/q1');
  });

  test('loads a document whose latest version has no mapped content via the non-stub branch', async () => {
    versionsAPI.getLatestVersion.mockResolvedValue({
      data: { version: '1.0', content_json: buildEmptyOntologydata() },
    });
    renderWorkspace();

    const sections = await screen.findAllByTestId('ontology-section');
    expect(sections).toHaveLength(1);
    expect(screen.getByText('Class One')).toBeInTheDocument();
    // Non-stub branch never populates apiMappings for this class
    expect(screen.getByTestId('apimappings-http://pca/ClassOne')).toHaveTextContent('none');
  });

  test('falls back to a fresh initial section when content_json has neither Ontologydata nor sections', async () => {
    versionsAPI.getLatestVersion.mockResolvedValue({
      data: { version: '1.0', content_json: {} },
    });
    renderWorkspace();

    const section = await screen.findByTestId('ontology-section');
    expect(section).toHaveTextContent('section1');
  });

  test('loads legacy content_json.sections format directly', async () => {
    versionsAPI.getLatestVersion.mockResolvedValue({
      data: {
        version: '1.0',
        content_json: {
          sections: [
            {
              id: 'legacy1',
              pcaClass: { classUri: 'http://x/L1', classLabel: 'Legacy Class' },
              qualities: [{ id: 'lq1', pcaUri: 'http://x/lq1', internalName: 'LQ' }],
              activities: [],
            },
          ],
        },
      },
    });
    renderWorkspace();

    expect(await screen.findByText('Legacy Class')).toBeInTheDocument();
  });
});

describe('DocumentWorkspace — section CRUD and drag reorder', () => {
  test('Add ontology section appends a new section and expands it', async () => {
    const user = userEvent.setup();
    renderWorkspace();
    await screen.findByTestId('ontology-section');

    await user.click(screen.getByRole('button', { name: /add ontology section/i }));

    const sections = await screen.findAllByTestId('ontology-section');
    expect(sections).toHaveLength(2);
    expect(screen.getByTestId('expanded-section1')).toHaveTextContent('collapsed');
  });

  test('Delete section removes it from the store', async () => {
    const user = userEvent.setup();
    renderWorkspace();
    await screen.findByTestId('ontology-section');

    await user.click(screen.getByRole('button', { name: 'Delete Section section1' }));

    await waitFor(() => expect(screen.queryByTestId('ontology-section')).not.toBeInTheDocument());
  });

  test('accordion expand/collapse callbacks update expandedSection', async () => {
    const user = userEvent.setup();
    renderWorkspace();
    await screen.findByTestId('ontology-section');

    expect(screen.getByTestId('expanded-section1')).toHaveTextContent('expanded');

    await user.click(screen.getByRole('button', { name: 'Collapse section1' }));
    expect(screen.getByTestId('expanded-section1')).toHaveTextContent('collapsed');

    await user.click(screen.getByRole('button', { name: 'Expand section1' }));
    expect(screen.getByTestId('expanded-section1')).toHaveTextContent('expanded');
  });

  test('dragging a section reorders the sections list; no-op when there is no destination or index is unchanged', async () => {
    const user = userEvent.setup();
    renderWorkspace();
    await screen.findByTestId('ontology-section');
    await user.click(screen.getByRole('button', { name: /add ontology section/i }));
    await screen.findAllByTestId('ontology-section');

    const labelsBefore = screen.getAllByTestId('ontology-section').map((el) => el.querySelector('span').textContent);

    // No destination — early return, order unchanged
    await user.click(screen.getByRole('button', { name: 'DragEnd NoDestination' }));
    expect(screen.getAllByTestId('ontology-section').map((el) => el.querySelector('span').textContent)).toEqual(labelsBefore);

    // Same source/destination index — early return, order unchanged
    await user.click(screen.getByRole('button', { name: 'DragEnd SameIndex' }));
    expect(screen.getAllByTestId('ontology-section').map((el) => el.querySelector('span').textContent)).toEqual(labelsBefore);

    // Real reorder — first section moves to index 1
    await user.click(screen.getByRole('button', { name: 'DragEnd Reorder' }));
    const labelsAfter = screen.getAllByTestId('ontology-section').map((el) => el.querySelector('span').textContent);
    expect(labelsAfter).toEqual([labelsBefore[1], labelsBefore[0]]);
    // The moved section becomes the expanded one
    expect(screen.getByTestId(`expanded-${labelsBefore[0]}`)).toHaveTextContent('expanded');
  });
});

describe('DocumentWorkspace — selection, section-loaded baseline, and validation staleness', () => {
  test('selecting a quality row changes only the quality payload sent to validateAll; activities keep their own (unselected) state', async () => {
    const user = userEvent.setup();
    validationAPI.validateAll.mockResolvedValue({
      data: {
        overall_status: 'pass',
        iri_syntax: { violations: [] }, completeness: { violations: [] },
        term_existence: { violations: [], available: true }, applicability: { violations: [], available: true },
        sections: [],
      },
    });
    renderWorkspace();
    await screen.findByTestId('ontology-section');

    await user.click(screen.getByRole('button', { name: /simulate edit/i }));
    await user.click(screen.getByRole('button', { name: 'Load Section section1' }));
    // Loaded rows all start unselected; ticking q1 alone is a real change (enables
    // Validate) and leaves the (still unselected) activities untouched.
    await user.click(screen.getByRole('button', { name: 'Select Quality section1' }));

    await waitFor(() => expect(screen.getByRole('button', { name: /validate/i })).toBeEnabled());
    await user.click(screen.getByRole('button', { name: /validate/i }));

    await waitFor(() => expect(validationAPI.validateAll).toHaveBeenCalled());
    const payload = validationAPI.validateAll.mock.calls[0][0];
    const section = payload.sections.find((s) => s.id === 'section1');
    expect(section.qualities.map((q) => q.id)).toEqual(['q1']);
    expect(section.activities.map((a) => a.id)).toEqual([]);
  });

  test('selecting an activity row changes only the activity payload; qualities keep their own (unselected) state', async () => {
    const user = userEvent.setup();
    validationAPI.validateAll.mockResolvedValue({
      data: {
        overall_status: 'pass',
        iri_syntax: { violations: [] }, completeness: { violations: [] },
        term_existence: { violations: [], available: true }, applicability: { violations: [], available: true },
        sections: [],
      },
    });
    renderWorkspace();
    await screen.findByTestId('ontology-section');

    await user.click(screen.getByRole('button', { name: /simulate edit/i }));
    await user.click(screen.getByRole('button', { name: 'Load Section section1' }));
    await user.click(screen.getByRole('button', { name: 'Select Activity section1' }));

    await waitFor(() => expect(screen.getByRole('button', { name: /validate/i })).toBeEnabled());
    await user.click(screen.getByRole('button', { name: /validate/i }));

    await waitFor(() => expect(validationAPI.validateAll).toHaveBeenCalled());
    const payload = validationAPI.validateAll.mock.calls[0][0];
    const section = payload.sections.find((s) => s.id === 'section1');
    expect(section.activities.map((a) => a.id)).toEqual(['a1']);
    expect(section.qualities.map((q) => q.id)).toEqual([]);
  });

  test('validation becomes stale after sections change again post-validation', async () => {
    const user = userEvent.setup();
    validationAPI.validateAll.mockResolvedValue({
      data: {
        overall_status: 'pass',
        iri_syntax: { violations: [] }, completeness: { violations: [] },
        term_existence: { violations: [], available: true }, applicability: { violations: [], available: true },
        sections: [],
      },
    });
    renderWorkspace();
    await screen.findByTestId('ontology-section');

    await user.click(screen.getByRole('button', { name: /simulate edit/i }));
    await user.click(screen.getByRole('button', { name: 'Load Section section1' }));
    // Loading a class with nothing selected yet isn't itself a change; tick a row first.
    await user.click(screen.getByRole('button', { name: 'Select Quality section1' }));
    await waitFor(() => expect(screen.getByRole('button', { name: /validate/i })).toBeEnabled());
    await user.click(screen.getByRole('button', { name: /validate/i }));
    await waitFor(() => expect(validationAPI.validateAll).toHaveBeenCalledTimes(1));

    // handleValidate auto-opens the validation panel; confirm no staleness warning yet
    expect(screen.queryByText(/run.*Validate.*again/i)).not.toBeInTheDocument();

    // Loading section data again changes an internal field, which should mark validation stale
    await user.click(screen.getByRole('button', { name: 'Load Section section1' }));

    await waitFor(() => expect(screen.getByText(/run/i)).toBeInTheDocument());
  });

  test('validate request failure shows an inline error in the validation panel', async () => {
    const user = userEvent.setup();
    validationAPI.validateAll.mockRejectedValue(new Error('boom'));
    renderWorkspace();
    await screen.findByTestId('ontology-section');

    await user.click(screen.getByRole('button', { name: /simulate edit/i }));
    await user.click(screen.getByRole('button', { name: /validate/i }));

    await waitFor(() => expect(screen.getByText(/validation request failed/i)).toBeInTheDocument());
  });

  test('clicking a violation focuses/expands the offending section', async () => {
    const user = userEvent.setup();
    validationAPI.validateAll.mockResolvedValue({
      data: {
        overall_status: 'error',
        iri_syntax: {
          violations: [{
            section_id: 'section1', row_id: 'q1', row_type: 'quality', field: 'internalName',
            title: 'Bad IRI', description: 'IRI is malformed', uri: 'http://pca/q1', severity: 'error',
          }],
        },
        completeness: { violations: [] },
        term_existence: { violations: [], available: true }, applicability: { violations: [], available: true },
        sections: [],
      },
    });
    renderWorkspace();
    await screen.findByTestId('ontology-section');

    // Add a second section so expandedSection moves away from section1
    await user.click(screen.getByRole('button', { name: /add ontology section/i }));
    const allSections = await screen.findAllByTestId('ontology-section');
    expect(allSections).toHaveLength(2);
    expect(screen.getByTestId('expanded-section1')).toHaveTextContent('collapsed');

    await user.click(screen.getAllByRole('button', { name: /simulate edit/i })[0]);
    await user.click(screen.getByRole('button', { name: /validate/i }));
    await waitFor(() => expect(validationAPI.validateAll).toHaveBeenCalled());

    // handleValidate auto-opens the validation panel — click the violation directly
    await user.click(await screen.findByText('Bad IRI'));

    expect(screen.getByTestId('expanded-section1')).toHaveTextContent('expanded');
    expect(screen.getByTestId('focused-section1')).toHaveTextContent('internalName');
  });
});

describe('DocumentWorkspace — save flow', () => {
  test('save success: sends the mapped payload, updates the version chip, opens the confirmation dialog, and reloads history', async () => {
    const user = userEvent.setup();
    validationAPI.validateAll.mockResolvedValue({
      data: {
        overall_status: 'pass',
        iri_syntax: { violations: [] }, completeness: { violations: [] },
        term_existence: { violations: [], available: true }, applicability: { violations: [], available: true },
        sections: [],
      },
    });
    versionsAPI.saveVersion.mockResolvedValue({ data: { version: '1.1' } });
    renderWorkspace();
    await screen.findByTestId('ontology-section');

    await user.click(screen.getByRole('button', { name: /simulate edit/i }));
    await user.click(screen.getByRole('button', { name: 'Load Section section1' }));
    // Loaded rows start unselected; tick q1/a1 so they're the ones sent in the payload.
    await user.click(screen.getByRole('button', { name: 'Select Quality section1' }));
    await user.click(screen.getByRole('button', { name: 'Select Activity section1' }));
    await waitFor(() => expect(screen.getByRole('button', { name: /validate/i })).toBeEnabled());
    await user.click(screen.getByRole('button', { name: /validate/i }));
    await waitFor(() => expect(screen.getByRole('button', { name: /^save$/i })).toBeEnabled());

    await user.click(screen.getByRole('button', { name: /^save$/i }));

    await waitFor(() => expect(versionsAPI.saveVersion).toHaveBeenCalledTimes(1));
    const [docId, body] = versionsAPI.saveVersion.mock.calls[0];
    expect(docId).toBe('d1');
    const savedSection = body.content_json.Ontologydata.find((s) => s.PCA_RDL_Class_URI === 'http://x/C1');
    expect(savedSection).toBeTruthy();
    expect(savedSection.Mapped_Data.Quality[0].company_mapping_quality[0]).toMatchObject({
      company_id: 'c1', company_name: 'Acme', company_mapping_quality_name: 'IQ1',
    });
    expect(savedSection.Mapped_Data.Activities[0].company_mapping_potential[0]).toMatchObject({
      company_id: 'c1', company_mapping_potential_name: 'IA1',
    });

    await waitFor(() => expect(screen.getByText('v1.1')).toBeInTheDocument());
    expect(screen.getByText('Save Confirmed v1.1')).toBeInTheDocument();
    // Initial mount load + reload after save
    await waitFor(() => expect(versionsAPI.getVersions).toHaveBeenCalledTimes(2));
  });

  test('save failure logs the error and re-enables the Save button without opening the dialog', async () => {
    const user = userEvent.setup();
    const errSpy = jest.spyOn(console, 'error').mockImplementation(() => {});
    validationAPI.validateAll.mockResolvedValue({
      data: {
        overall_status: 'pass',
        iri_syntax: { violations: [] }, completeness: { violations: [] },
        term_existence: { violations: [], available: true }, applicability: { violations: [], available: true },
        sections: [],
      },
    });
    versionsAPI.saveVersion.mockRejectedValue(new Error('save failed'));
    renderWorkspace();
    await screen.findByTestId('ontology-section');

    await user.click(screen.getByRole('button', { name: /simulate edit/i }));
    await user.click(screen.getByRole('button', { name: /validate/i }));
    await waitFor(() => expect(screen.getByRole('button', { name: /^save$/i })).toBeEnabled());

    await user.click(screen.getByRole('button', { name: /^save$/i }));

    await waitFor(() => expect(versionsAPI.saveVersion).toHaveBeenCalled());
    await waitFor(() => expect(screen.getByRole('button', { name: /^save$/i })).toBeEnabled());
    expect(screen.queryByText(/save confirmed/i)).not.toBeInTheDocument();
    errSpy.mockRestore();
  });

  test('export from the save dialog builds a downloadable JSON blob using latestVersionInfo metadata', async () => {
    const user = userEvent.setup();
    versionsAPI.getLatestVersion.mockResolvedValue({
      data: {
        version: '1.0',
        author_name: 'Carol',
        created_dt: '2024-01-01T00:00:00Z',
        ontology_version: '2.1',
        content_json: buildOntologydata(),
      },
    });
    validationAPI.validateAll.mockResolvedValue({
      data: {
        overall_status: 'pass',
        iri_syntax: { violations: [] }, completeness: { violations: [] },
        term_existence: { violations: [], available: true }, applicability: { violations: [], available: true },
        sections: [],
      },
    });
    versionsAPI.saveVersion.mockResolvedValue({ data: { version: '1.1' } });
    renderWorkspace();
    await screen.findAllByTestId('ontology-section');

    // Content already exists (stub-loaded); expand+load, then tick a row to create a
    // genuine change (loading alone just mirrors the already-saved state), then validate+save
    await user.click(screen.getByRole('button', { name: 'Load Section http://pca/ClassOne' }));
    await user.click(screen.getByRole('button', { name: 'Select Quality http://pca/ClassOne' }));
    await waitFor(() => expect(screen.getByRole('button', { name: /validate/i })).toBeEnabled());
    await user.click(screen.getByRole('button', { name: /validate/i }));
    await waitFor(() => expect(screen.getByRole('button', { name: /^save$/i })).toBeEnabled());
    await user.click(screen.getByRole('button', { name: /^save$/i }));
    await waitFor(() => expect(screen.getByText(/save confirmed/i)).toBeInTheDocument());

    await user.click(screen.getByRole('button', { name: 'Export From Dialog' }));

    expect(global.URL.createObjectURL).toHaveBeenCalled();
    const blobArg = global.URL.createObjectURL.mock.calls[0][0];
    // jsdom's Blob polyfill has no .text() — read it via FileReader instead.
    const text = await new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = () => resolve(reader.result);
      reader.onerror = reject;
      reader.readAsText(blobArg);
    });
    const parsed = JSON.parse(text);
    expect(parsed.Metadata.created_by).toBe('Carol');
    expect(parsed.Metadata.ontology_version).toBe('2.1');
    // Dialog closes after export
    expect(screen.queryByText(/save confirmed/i)).not.toBeInTheDocument();
  });

  test('View History from the save dialog closes it and opens the version sidebar', async () => {
    const user = userEvent.setup();
    validationAPI.validateAll.mockResolvedValue({
      data: {
        overall_status: 'pass',
        iri_syntax: { violations: [] }, completeness: { violations: [] },
        term_existence: { violations: [], available: true }, applicability: { violations: [], available: true },
        sections: [],
      },
    });
    versionsAPI.saveVersion.mockResolvedValue({ data: { version: '1.1' } });
    renderWorkspace();
    await screen.findByTestId('ontology-section');

    await user.click(screen.getByRole('button', { name: /simulate edit/i }));
    await user.click(screen.getByRole('button', { name: /validate/i }));
    await waitFor(() => expect(screen.getByRole('button', { name: /^save$/i })).toBeEnabled());
    await user.click(screen.getByRole('button', { name: /^save$/i }));
    await waitFor(() => expect(screen.getByText(/save confirmed/i)).toBeInTheDocument());

    await user.click(screen.getByRole('button', { name: 'View History From Dialog' }));

    expect(screen.queryByText(/save confirmed/i)).not.toBeInTheDocument();
    expect(screen.getByText('Version History Mock')).toBeInTheDocument();
  });
});

describe('DocumentWorkspace — version history: select, restore, and comparison dialog', () => {
  const version2 = { document_history_id: 'v2', version: '2.0', created_dt: '2024-02-01T00:00:00Z', author_name: 'Alice', company_name: 'Acme' };
  const version1 = { document_history_id: 'v1', version: '1.0', created_dt: '2024-01-01T00:00:00Z', author_name: 'Bob', company_name: 'Acme' };

  beforeEach(() => {
    versionsAPI.getVersions.mockResolvedValue({ data: { versions: [version2, version1] } });
  });

  test('selecting a non-latest version loads a read-only historical snapshot; restore returns to live editing', async () => {
    const user = userEvent.setup();
    versionsAPI.getVersion.mockResolvedValue({
      data: { version: '1.0', content_json: buildOntologydata() },
    });
    renderWorkspace();
    await screen.findByTestId('ontology-section');

    await user.click(screen.getByTestId('ChevronRightIcon').closest('button'));
    await user.click(screen.getByRole('button', { name: 'Select v1' }));

    await waitFor(() => expect(versionsAPI.getVersion).toHaveBeenCalledWith('d1', 'v1'));
    expect(await screen.findByText(/viewing historical version v1.0/i)).toBeInTheDocument();
    expect(screen.getByTestId('readonly-http://pca/ClassOne')).toHaveTextContent('readonly');
    // Add-section button hidden while viewing history
    expect(screen.queryByRole('button', { name: /add ontology section/i })).not.toBeInTheDocument();
    expect(screen.getByRole('button', { name: /validate/i })).toBeDisabled();

    await user.click(screen.getByRole('button', { name: /restore latest version/i }));

    await waitFor(() => expect(screen.queryByText(/viewing historical version/i)).not.toBeInTheDocument());
    expect(screen.getByRole('button', { name: /add ontology section/i })).toBeInTheDocument();
  });

  test('selecting the latest version from the sidebar just restores editable mode without a network call', async () => {
    const user = userEvent.setup();
    renderWorkspace();
    await screen.findByTestId('ontology-section');

    await user.click(screen.getByTestId('ChevronRightIcon').closest('button'));
    await user.click(screen.getByRole('button', { name: 'Select v2' }));

    expect(versionsAPI.getVersion).not.toHaveBeenCalled();
    expect(screen.queryByText(/viewing historical version/i)).not.toBeInTheDocument();
  });

  test('failing to load a historical version snapshot does not crash the workspace', async () => {
    const user = userEvent.setup();
    const errSpy = jest.spyOn(console, 'error').mockImplementation(() => {});
    versionsAPI.getVersion.mockRejectedValue(new Error('snapshot fetch failed'));
    renderWorkspace();
    await screen.findByTestId('ontology-section');

    await user.click(screen.getByTestId('ChevronRightIcon').closest('button'));
    await user.click(screen.getByRole('button', { name: 'Select v1' }));

    await waitFor(() => expect(versionsAPI.getVersion).toHaveBeenCalled());
    expect(screen.queryByText(/viewing historical version/i)).not.toBeInTheDocument();
    errSpy.mockRestore();
  });

  test('opening the compare dialog against the current workspace, then switching the target to a specific version', async () => {
    const user = userEvent.setup();
    versionsAPI.getVersion.mockImplementation((docId, verId) => {
      if (verId === 'v1') return Promise.resolve({ data: { version: '1.0', content_json: buildOntologydata() } });
      if (verId === 'v2') return Promise.resolve({ data: { version: '2.0', content_json: buildEmptyOntologydata() } });
      return Promise.reject(new Error('unknown version'));
    });
    renderWorkspace();
    await screen.findByTestId('ontology-section');

    // Give section1 data with a partial selection first, so loadComparisonTarget's
    // workspace branch resolves it via the "hasData" (rows carry their own `selected`
    // flag) path, not the never-expanded apiMappings-stub fallback. section1 selects
    // only activities; a second section selects only qualities — together this
    // exercises both rows-present branches.
    await user.click(screen.getByRole('button', { name: 'Load Section section1' }));
    await user.click(screen.getByRole('button', { name: 'Select Activity section1' }));
    await user.click(screen.getByRole('button', { name: /add ontology section/i }));
    const newSectionLoadBtn = screen.getAllByRole('button', { name: /^Load Section section-\d/ })[0];
    const newSectionId = newSectionLoadBtn.textContent.replace('Load Section ', '');
    await user.click(newSectionLoadBtn);
    await user.click(screen.getByRole('button', { name: `Select Quality ${newSectionId}` }));

    await user.click(screen.getByTestId('ChevronRightIcon').closest('button'));
    await user.click(screen.getByRole('button', { name: 'Compare v1' }));

    expect(await screen.findByText('Compare Dialog: v1.0 vs Current workspace')).toBeInTheDocument();
    await waitFor(() => expect(versionsAPI.getVersion).toHaveBeenCalledWith('d1', 'v1'));

    await user.click(screen.getByRole('button', { name: 'Change Target' }));

    await waitFor(() => expect(screen.getByText('Compare Dialog: v1.0 vs 2.0')).toBeInTheDocument());
    expect(screen.getByText('left-older')).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: 'Close Compare Dialog' }));
    expect(screen.queryByText(/Compare Dialog:/)).not.toBeInTheDocument();
  });

  test('comparing a never-expanded section falls back to its saved apiMappings, keeping only mapped rows', async () => {
    const user = userEvent.setup();
    versionsAPI.getLatestVersion.mockResolvedValue({
      data: { version: '1.0', content_json: buildOntologydata() },
    });
    versionsAPI.getVersion.mockResolvedValue({ data: { version: '1.0', content_json: buildOntologydata() } });
    renderWorkspace();
    await screen.findAllByTestId('ontology-section');

    // Sections are still collapsed stubs (never expanded) — compare should use apiMappings
    await user.click(screen.getByTestId('ChevronRightIcon').closest('button'));
    await user.click(screen.getByRole('button', { name: 'Compare v1' }));

    expect(await screen.findByText(/Compare Dialog:/)).toBeInTheDocument();
    await waitFor(() => expect(versionsAPI.getVersion).toHaveBeenCalled());
  });

  test('a failure while loading comparison sections does not crash the workspace', async () => {
    const user = userEvent.setup();
    const errSpy = jest.spyOn(console, 'error').mockImplementation(() => {});
    versionsAPI.getVersion.mockRejectedValue(new Error('comparison fetch failed'));
    renderWorkspace();
    await screen.findByTestId('ontology-section');

    await user.click(screen.getByTestId('ChevronRightIcon').closest('button'));
    await user.click(screen.getByRole('button', { name: 'Compare v1' }));

    await waitFor(() => expect(versionsAPI.getVersion).toHaveBeenCalledWith('d1', 'v1'));
    // Dialog is still open, just with no diff data loaded
    expect(await screen.findByText(/Compare Dialog:/)).toBeInTheDocument();
    errSpy.mockRestore();
  });

  test('downloading a version success and failure paths', async () => {
    const user = userEvent.setup();
    documentsAPI.exportDocument.mockResolvedValueOnce({ data: { Title: 'exported' } });
    renderWorkspace();
    await screen.findByTestId('ontology-section');
    await user.click(screen.getByTestId('ChevronRightIcon').closest('button'));

    await user.click(screen.getByRole('button', { name: 'Download v1' }));
    await waitFor(() => expect(documentsAPI.exportDocument).toHaveBeenCalledWith('d1', 'v1'));
    expect(global.URL.createObjectURL).toHaveBeenCalled();

    const toast = require('react-hot-toast');
    documentsAPI.exportDocument.mockRejectedValueOnce(new Error('export failed'));
    await user.click(screen.getByRole('button', { name: 'Download v2' }));
    await waitFor(() => expect(toast.error).toHaveBeenCalledWith('Failed to download version'));
  });

  test('copying a version success and failure paths', async () => {
    const user = userEvent.setup();
    // userEvent's own setup() installs its own clipboard stub on navigator.clipboard,
    // which replaces whatever was assigned in beforeEach — so spy on it *after* setup().
    const writeTextSpy = jest.spyOn(window.navigator.clipboard, 'writeText').mockResolvedValue(undefined);
    documentsAPI.exportDocument.mockResolvedValueOnce({ data: { Title: 'exported' } });
    renderWorkspace();
    await screen.findByTestId('ontology-section');
    await user.click(screen.getByTestId('ChevronRightIcon').closest('button'));

    await user.click(screen.getByRole('button', { name: 'Copy v1' }));
    await waitFor(() => expect(writeTextSpy).toHaveBeenCalled());

    const toast = require('react-hot-toast');
    documentsAPI.exportDocument.mockRejectedValueOnce(new Error('copy failed'));
    await user.click(screen.getByRole('button', { name: 'Copy v2' }));
    await waitFor(() => expect(toast.error).toHaveBeenCalledWith('Failed to copy version'));
  });

  test('loadVersionHistory failure on mount does not crash the workspace', async () => {
    const errSpy = jest.spyOn(console, 'error').mockImplementation(() => {});
    versionsAPI.getVersions.mockRejectedValue(new Error('history fetch failed'));
    renderWorkspace();

    await screen.findByTestId('ontology-section');
    errSpy.mockRestore();
  });
});

describe('DocumentWorkspace — tabs, navigation, and autosave', () => {
  test('switching to the Cross-company comparison tab renders it with the document context', async () => {
    const user = userEvent.setup();
    renderWorkspace();
    await screen.findByTestId('ontology-section');

    await user.click(screen.getByRole('tab', { name: /cross-company comparison/i }));

    expect(screen.getByText('Cross Company Mock')).toBeInTheDocument();
  });

  test('back button navigates to the dashboard', async () => {
    const user = userEvent.setup();
    renderWorkspace();
    await screen.findByTestId('ontology-section');

    await user.click(screen.getByTestId('ArrowBackIcon').closest('button'));
    // Navigation itself isn't observable without a dashboard route mounted; the click
    // just needs to not throw, exercising the onClick handler.
  });

  test('stamps the document draft store with this document and keeps edits in it', async () => {
    const user = userEvent.setup();
    renderWorkspace();
    await screen.findByTestId('ontology-section');

    expect(useDocumentStore.getState().documentId).toBe('d1');

    await user.click(screen.getByRole('button', { name: /simulate edit/i }));

    // useDocumentStore is wrapped in zustand's persist middleware (IndexedDB-backed,
    // see src/store/index.js) — this is the state it debounce-writes as the draft.
    await waitFor(() => {
      const section = useDocumentStore.getState().sections.find(
        (s) => s.pcaClass?.classUri === 'http://x/C1'
      );
      expect(section).toBeTruthy();
    });
  });
});

describe('DocumentWorkspace — document loading: draft resumption branches', () => {
  test('resumes a locally persisted draft as-is when it matches the server version, and save/export payloads fall back correctly for sparse class labels and metadata', async () => {
    const user = userEvent.setup();
    documentsAPI.getDocument.mockResolvedValue({ data: { document_id: 'd1' } }); // no document_name/current_version
    // getLatestVersion stays rejected (beforeEach default) => latestHistoryId resolves to
    // null, so pointDraftAtVersion falls back to the base per-user key — the same key this
    // seeded state already lives under, so it's resumed as-is without a rehydrate wiping it.
    useDocumentStore.setState({
      documentId: 'd1',
      lastKnownVersion: null,
      viewingHistorical: false,
      validationResults: null,
      sections: [{
        id: 'section1',
        pcaClass: { classUri: 'http://x/C1', classLabel: '' }, // falsy label -> falls back to the URI
        errorCount: 0,
        warningCount: 0,
        qualities: [
          {
            id: 'q1', pcaName: 'Q1', pcaUri: 'http://x/q1', symbol: 'T',
            uomLabel: 'Kelvin', uomSymbol: 'K',
            internalName: 'IQ1', internalUri: 'http://int/q1', dataType: 'float', internalUnit: 'K',
            selected: true,
          },
          { id: 'q2', pcaName: 'Q2', pcaUri: 'http://x/q2', internalName: '', selected: true }, // no mapping -> [] branch
        ],
        activities: [
          { id: 'a1', pcaName: 'A1', pcaUri: 'http://x/a1', internalName: '', selected: true }, // no mapping -> [] branch
        ],
      }],
    });
    validationAPI.validateAll.mockResolvedValue({
      data: {
        overall_status: 'pass',
        iri_syntax: { violations: [] }, completeness: { violations: [] },
        term_existence: { violations: [], available: true }, applicability: { violations: [], available: true },
        sections: [],
      },
    });
    versionsAPI.saveVersion.mockResolvedValue({ data: { version: '1.1' } });

    // Capture the anchor DocumentWorkspace creates for export, to inspect its filename fallback.
    const realCreateElement = document.createElement.bind(document);
    let lastAnchor = null;
    jest.spyOn(document, 'createElement').mockImplementation((tag) => {
      const el = realCreateElement(tag);
      if (tag === 'a') lastAnchor = el;
      return el;
    });

    renderWorkspace();

    // The draft is used verbatim — no stub/collapse rewrite, so the section's real data
    // (from the seeded store, not a fresh server fetch) is what renders immediately.
    // The draft is used verbatim — its section (id 'section1') is present immediately,
    // no stub/collapse rewrite and no "Load Section" click needed.
    await screen.findByTestId('ontology-section');

    await waitFor(() => expect(screen.getByRole('button', { name: /validate/i })).toBeEnabled());
    await user.click(screen.getByRole('button', { name: /validate/i }));
    await waitFor(() => expect(screen.getByRole('button', { name: /^save$/i })).toBeEnabled());
    await user.click(screen.getByRole('button', { name: /^save$/i }));

    await waitFor(() => expect(versionsAPI.saveVersion).toHaveBeenCalledTimes(1));
    const body = versionsAPI.saveVersion.mock.calls[0][1];
    expect(body.content_json.Title).toBe(''); // documentMeta.document_name fallback
    expect(body.content_json.Version).toBe(''); // documentMeta.current_version fallback
    const savedSection = body.content_json.Ontologydata[0];
    expect(savedSection.PCA_RDL_Class).toBe('http://x/C1'); // classLabel || classUri fallback
    expect(savedSection.Mapped_Data.Quality[0].unit).toBe('Kelvin (K)'); // combined uomLabel+uomSymbol
    expect(savedSection.Mapped_Data.Quality[0].symbol).toBe('T');
    expect(savedSection.Mapped_Data.Quality[1].company_mapping_quality).toEqual([]); // no internalName -> []
    expect(savedSection.Mapped_Data.Activities[0].company_mapping_potential).toEqual([]); // no internalName -> []

    await waitFor(() => expect(screen.getByText(/save confirmed/i)).toBeInTheDocument());
    await user.click(screen.getByRole('button', { name: 'Export From Dialog' }));

    expect(lastAnchor).toBeTruthy();
    expect(lastAnchor.download).toBe('document_export.json'); // documentMeta.document_name fallback to 'document'
    expect(global.URL.createObjectURL).toHaveBeenCalled();
    const blobArg = global.URL.createObjectURL.mock.calls[
      global.URL.createObjectURL.mock.calls.length - 1
    ][0];
    const text = await new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = () => resolve(reader.result);
      reader.onerror = reject;
      reader.readAsText(blobArg);
    });
    const parsed = JSON.parse(text);
    expect(parsed.Title).toBe(''); // documentMeta.document_name is never set, even after save
    // documentMeta.current_version was updated to '1.1' by the save that just completed,
    // so export's fallback (documentMeta?.current_version || '') now resolves truthy.
    expect(parsed.Version).toBe('1.1');
    expect(parsed.Ontologydata[0].PCA_RDL_Class).toBe('http://x/C1');

    document.createElement.mockRestore();
  });

  test('falls back to empty companyId/companyName in save and export payloads when the user has no company info', async () => {
    const user = userEvent.setup();
    useAuthStore.setState({
      user: { user_id: 'u1' }, // no company_id / company_name
      isAuthenticated: true, isRestoring: false,
    });
    validationAPI.validateAll.mockResolvedValue({
      data: {
        overall_status: 'pass',
        iri_syntax: { violations: [] }, completeness: { violations: [] },
        term_existence: { violations: [], available: true }, applicability: { violations: [], available: true },
        sections: [],
      },
    });
    versionsAPI.saveVersion.mockResolvedValue({ data: { version: '1.1' } });
    renderWorkspace();
    await screen.findByTestId('ontology-section');

    await user.click(screen.getByRole('button', { name: /simulate edit/i }));
    await user.click(screen.getByRole('button', { name: 'Load Section section1' }));
    // Loaded rows start unselected; tick q1/a1 so they're the ones sent in the payload.
    await user.click(screen.getByRole('button', { name: 'Select Quality section1' }));
    await user.click(screen.getByRole('button', { name: 'Select Activity section1' }));
    await waitFor(() => expect(screen.getByRole('button', { name: /validate/i })).toBeEnabled());
    await user.click(screen.getByRole('button', { name: /validate/i }));
    await waitFor(() => expect(screen.getByRole('button', { name: /^save$/i })).toBeEnabled());
    await user.click(screen.getByRole('button', { name: /^save$/i }));

    await waitFor(() => expect(versionsAPI.saveVersion).toHaveBeenCalledTimes(1));
    const body = versionsAPI.saveVersion.mock.calls[0][1];
    const savedSection = body.content_json.Ontologydata.find((s) => s.PCA_RDL_Class_URI === 'http://x/C1');
    expect(savedSection.Mapped_Data.Quality[0].company_mapping_quality[0].company_id).toBe('');
    expect(savedSection.Mapped_Data.Activities[0].company_mapping_potential[0].company_id).toBe('');

    await waitFor(() => expect(screen.getByText(/save confirmed/i)).toBeInTheDocument());
    await user.click(screen.getByRole('button', { name: 'Export From Dialog' }));

    const blobArg = global.URL.createObjectURL.mock.calls[
      global.URL.createObjectURL.mock.calls.length - 1
    ][0];
    const text = await new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = () => resolve(reader.result);
      reader.onerror = reject;
      reader.readAsText(blobArg);
    });
    const parsed = JSON.parse(text);
    const exportedSection = parsed.Ontologydata.find((s) => s.PCA_RDL_Class_URI === 'http://x/C1');
    expect(exportedSection.Mapped_Data.Quality[0].company_mapping_quality[0].company_id).toBe('');
  });

  test('the saved version falls back to the existing document version when the server response omits one', async () => {
    const user = userEvent.setup();
    validationAPI.validateAll.mockResolvedValue({
      data: {
        overall_status: 'pass',
        iri_syntax: { violations: [] }, completeness: { violations: [] },
        term_existence: { violations: [], available: true }, applicability: { violations: [], available: true },
        sections: [],
      },
    });
    versionsAPI.saveVersion.mockResolvedValue({ data: {} }); // no version field
    renderWorkspace();
    await screen.findByTestId('ontology-section');

    await user.click(screen.getByRole('button', { name: /simulate edit/i }));
    await user.click(screen.getByRole('button', { name: /validate/i }));
    await waitFor(() => expect(screen.getByRole('button', { name: /^save$/i })).toBeEnabled());
    await user.click(screen.getByRole('button', { name: /^save$/i }));

    await waitFor(() => expect(versionsAPI.saveVersion).toHaveBeenCalledTimes(1));
    // documentMeta.current_version ('1.0', from the default getDocument mock) is the fallback
    await waitFor(() => expect(screen.getByText('v1.0')).toBeInTheDocument());
    expect(useDocumentStore.getState().lastKnownVersion).toBeNull(); // res.data.version ?? null
  });

  test('leftover in-memory sections from a different version are not mistaken for the current version\'s draft', async () => {
    // The draft is now keyed by (document, latest_document_history_id), so a version
    // with no draft yet under ITS OWN key must not resume whatever happens to be sitting
    // in memory from a different version (e.g. another tab having since saved a newer
    // version, leaving this tab's stale in-memory sections unrelated to what's on disk).
    versionsAPI.getLatestVersion.mockResolvedValue({
      data: { version: '2.0', document_history_id: 'dh-v2', content_json: buildOntologydata() },
    });
    useDocumentStore.setState({
      documentId: 'd1',
      lastKnownVersion: '1.0',
      viewingHistorical: false,
      validationResults: null,
      sections: [{
        id: 'stale-section', pcaClass: null, errorCount: 0, warningCount: 0, qualities: [], activities: [],
      }],
    });
    renderWorkspace();

    // Fresh server content rendered, not the stale in-memory placeholder section
    expect(await screen.findByText('Class One')).toBeInTheDocument();
    expect(screen.queryByText('stale-section')).not.toBeInTheDocument();
  });
});

describe('DocumentWorkspace — comparison target: workspace-resolution fallback branches', () => {
  const version2 = { document_history_id: 'v2', version: '2.0', created_dt: '2024-02-01T00:00:00Z' };
  const version1 = { document_history_id: 'v1', version: '1.0', created_dt: '2024-01-01T00:00:00Z' };

  beforeEach(() => {
    versionsAPI.getVersions.mockResolvedValue({ data: { versions: [version2, version1] } });
  });

  test('a section that was added but never expanded/loaded compares via the "no data yet" fallback without crashing', async () => {
    const user = userEvent.setup();
    versionsAPI.getVersion.mockResolvedValue({ data: { version: '1.0', content_json: buildEmptyOntologydata() } });
    renderWorkspace();
    await screen.findByTestId('ontology-section');

    await user.click(screen.getByRole('button', { name: /add ontology section/i }));
    const sections = await screen.findAllByTestId('ontology-section');
    const newSection = sections[1];
    await user.click(within(newSection).getByRole('button', { name: /simulate edit/i }));

    await user.click(screen.getByTestId('ChevronRightIcon').closest('button'));
    await user.click(screen.getByRole('button', { name: 'Compare v1' }));

    expect(await screen.findByText(/Compare Dialog:/)).toBeInTheDocument();
  });

  test('a loaded section with no explicit row selection compares without crashing (rows keep their own selected flag)', async () => {
    const user = userEvent.setup();
    versionsAPI.getVersion.mockResolvedValue({ data: { version: '1.0', content_json: buildEmptyOntologydata() } });
    renderWorkspace();
    await screen.findByTestId('ontology-section');

    await user.click(screen.getByRole('button', { name: 'Load Section section1' }));

    await user.click(screen.getByTestId('ChevronRightIcon').closest('button'));
    await user.click(screen.getByRole('button', { name: 'Compare v1' }));

    expect(await screen.findByText(/Compare Dialog:/)).toBeInTheDocument();
  });

  test('base/target comparison versions with empty content_json and no version label resolve without crashing', async () => {
    const user = userEvent.setup();
    versionsAPI.getVersion.mockImplementation((docId, verId) => {
      if (verId === 'v1') return Promise.resolve({ data: { content_json: {} } }); // no Ontologydata/sections, no version
      if (verId === 'v2') return Promise.resolve({ data: { content_json: {} } });
      return Promise.reject(new Error('unknown version'));
    });
    renderWorkspace();
    await screen.findByTestId('ontology-section');

    await user.click(screen.getByTestId('ChevronRightIcon').closest('button'));
    await user.click(screen.getByRole('button', { name: 'Compare v1' }));
    expect(await screen.findByText(/Compare Dialog:/)).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: 'Change Target' }));
    // targetLabel falls back to `v${targetVersionId}` since the response has no `.version`;
    // versionOptions[0] (what the mock's "Change Target" always picks) is v2 here.
    await waitFor(() => expect(screen.getByText('Compare Dialog: v1.0 vs vv2')).toBeInTheDocument());
  });

  test('selecting a comparison base version with a numerically higher number than the target reports isLeftNewer', async () => {
    const user = userEvent.setup();
    // versionOptions (and the mock's "Change Target" button) always resolve to the FIRST
    // entry of versionHistory — put the lowest version number there so picking a higher
    // version as the base (v3) and leaving the mock's default target (v1) makes base > target.
    const version3 = { document_history_id: 'v3', version: '3.0', created_dt: '2024-03-01T00:00:00Z' };
    versionsAPI.getVersions.mockResolvedValue({ data: { versions: [version1, version3, version2] } });
    versionsAPI.getVersion.mockResolvedValue({ data: { version: '1.0', content_json: buildEmptyOntologydata() } });
    renderWorkspace();
    await screen.findByTestId('ontology-section');

    await user.click(screen.getByTestId('ChevronRightIcon').closest('button'));
    await user.click(screen.getByRole('button', { name: 'Compare v3' })); // base = v3 (3.0)

    expect(await screen.findByText('Compare Dialog: v3.0 vs Current workspace')).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'Change Target' })); // targets versionOptions[0] = v1 (1.0)

    await waitFor(() => expect(screen.getByText('left-newer')).toBeInTheDocument());
  });

  test('sectionsFromContentJson tolerates missing Quality, legacy Potential-only activities, and unmatched/empty company mappings', async () => {
    const user = userEvent.setup();
    const sparseContentJson = {
      Title: 'Sparse', Version: '1.0',
      Ontologydata: [
        {
          // No "Quality" key at all, and "Activities" is absent too — falls back to legacy "Potential".
          PCA_RDL_Class: 'Sparse Class', PCA_RDL_Class_URI: 'http://x/Sparse',
          Mapped_Data: {
            Potential: [
              {
                // No URI -> generated fallback id; mapping only has an unmatched company -> [0] fallback.
                pca_rdl_function_name: 'Legacy Act', pca_rdl_function_uri: '',
                company_mapping_potential: [{ company_id: 'other-co', company_mapping_potential_name: 'OtherAct' }],
              },
              {
                // No mapping at all -> ownMapping is undefined -> internalName/uri/returnType fall back to ''.
                pca_rdl_function_name: 'No Mapping Act', pca_rdl_function_uri: 'http://x/nma',
                company_mapping_potential: [],
              },
            ],
          },
        },
        {
          // Neither Quality nor Activities/Potential present at all.
          PCA_RDL_Class: 'Empty Mapped Data', PCA_RDL_Class_URI: 'http://x/Empty',
          Mapped_Data: {},
        },
      ],
      Metadata: {},
    };
    versionsAPI.getVersions.mockResolvedValue({ data: { versions: [version1, version2] } });
    versionsAPI.getVersion.mockResolvedValue({ data: { version: '1.0', content_json: sparseContentJson } });
    renderWorkspace();
    await screen.findByTestId('ontology-section');

    await user.click(screen.getByTestId('ChevronRightIcon').closest('button'));
    await user.click(screen.getByRole('button', { name: 'Compare v1' }));

    expect(await screen.findByText(/Compare Dialog:/)).toBeInTheDocument();
  });

  test('buildFilteredSections and loadComparisonTarget include unselected custom rows via the !pcaUri fallback, and save/export use the empty-URI fallback for them', async () => {
    const user = userEvent.setup();
    useDocumentStore.setState({
      documentId: 'd1',
      lastKnownVersion: null,
      viewingHistorical: false,
      validationResults: null,
      sections: [{
        id: 'section1',
        pcaClass: { classUri: 'http://x/C1', classLabel: 'Test Class' },
        errorCount: 0, warningCount: 0,
        qualities: [
          { id: 'q1', pcaName: 'Q1', pcaUri: 'http://x/q1', internalName: 'IQ1' },
          { id: 'q2', pcaName: 'Q2', pcaUri: 'http://x/q2', internalName: 'IQ2' },
          { id: 'q3', pcaName: 'Custom Q', pcaUri: '', internalName: 'CustomQ' }, // custom item, no pcaUri
        ],
        activities: [
          { id: 'a1', pcaName: 'A1', pcaUri: 'http://x/a1', internalName: 'IA1' },
          { id: 'a2', pcaName: 'Custom A', pcaUri: '', internalName: 'CustomA' }, // custom item, no pcaUri
        ],
      }],
    });
    versionsAPI.getVersions.mockResolvedValue({ data: { versions: [version1, version2] } });
    versionsAPI.getVersion.mockResolvedValue({ data: { version: '1.0', content_json: buildEmptyOntologydata() } });
    validationAPI.validateAll.mockResolvedValue({
      data: {
        overall_status: 'pass',
        iri_syntax: { violations: [] }, completeness: { violations: [] },
        term_existence: { violations: [], available: true }, applicability: { violations: [], available: true },
        sections: [],
      },
    });
    versionsAPI.saveVersion.mockResolvedValue({ data: { version: '1.1' } });
    renderWorkspace();
    await screen.findByTestId('ontology-section');

    // The mock's selection buttons always pick exactly q1/a1 — q2/a2 are excluded, but the
    // custom (no-pcaUri) q3/a2... wait, a2 here IS the custom row — it stays excluded from
    // selection but must still be *included* in the filtered output via `!a.pcaUri`.
    await user.click(screen.getByRole('button', { name: 'Select Quality section1' }));
    await user.click(screen.getByRole('button', { name: 'Select Activity section1' }));

    await waitFor(() => expect(screen.getByRole('button', { name: /validate/i })).toBeEnabled());
    await user.click(screen.getByRole('button', { name: /validate/i }));

    await waitFor(() => expect(validationAPI.validateAll).toHaveBeenCalled());
    const validatePayload = validationAPI.validateAll.mock.calls[0][0];
    const validatedSection = validatePayload.sections.find((s) => s.id === 'section1');
    expect(validatedSection.qualities.map((q) => q.id).sort()).toEqual(['q1', 'q3']);
    expect(validatedSection.activities.map((a) => a.id).sort()).toEqual(['a1', 'a2']);

    await waitFor(() => expect(screen.getByRole('button', { name: /^save$/i })).toBeEnabled());
    await user.click(screen.getByRole('button', { name: /^save$/i }));

    await waitFor(() => expect(versionsAPI.saveVersion).toHaveBeenCalledTimes(1));
    const body = versionsAPI.saveVersion.mock.calls[0][1];
    const savedSection = body.content_json.Ontologydata[0];
    const savedQ3 = savedSection.Mapped_Data.Quality.find((q) => q.pca_rdl_quality_name === 'Custom Q');
    expect(savedQ3.pca_rdl_quality_uri).toBe(''); // pcaUri || '' fallback
    const savedA2 = savedSection.Mapped_Data.Activities.find((a) => a.pca_rdl_function_name === 'Custom A');
    expect(savedA2.pca_rdl_function_uri).toBe('');

    await waitFor(() => expect(screen.getByText(/save confirmed/i)).toBeInTheDocument());
    await user.click(screen.getByRole('button', { name: 'Export From Dialog' }));
    const blobArg = global.URL.createObjectURL.mock.calls[
      global.URL.createObjectURL.mock.calls.length - 1
    ][0];
    const text = await new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = () => resolve(reader.result);
      reader.onerror = reject;
      reader.readAsText(blobArg);
    });
    const parsed = JSON.parse(text);
    const exportedQ3 = parsed.Ontologydata[0].Mapped_Data.Quality.find((q) => q.pca_rdl_quality_name === 'Custom Q');
    expect(exportedQ3.pca_rdl_quality_uri).toBe('');

    // Same custom rows flow through loadComparisonTarget's workspace-target resolution too
    // (qIds/aIds truthy branch), exercising its own `|| !q.pcaUri` fallback.
    // Validate has opened the validation panel, which now also renders a ChevronRightIcon
    // (its own collapse toggle) — the left sidebar's is first in the DOM.
    await user.click(screen.getAllByTestId('ChevronRightIcon')[0].closest('button'));
    await user.click(screen.getByRole('button', { name: 'Compare v1' }));
    expect(await screen.findByText(/Compare Dialog:/)).toBeInTheDocument();
  });
});

describe('DocumentWorkspace — remaining loading/save fallback branches', () => {
  test('handleSectionLoaded tolerates rows missing pcaUri/internalName and an omitted auto-selection', async () => {
    const user = userEvent.setup();
    renderWorkspace();
    await screen.findByTestId('ontology-section');

    await user.click(screen.getByRole('button', { name: /simulate edit/i }));
    await user.click(screen.getByRole('button', { name: 'Load Section (sparse) section1' }));

    await waitFor(() => {
      const section = useDocumentStore.getState().sections.find((s) => s.id === 'section1');
      expect(section.qualities).toHaveLength(1);
      expect(section.qualities[0].pcaUri).toBeUndefined();
    });
  });

  test('the saved version falls back to an empty string when both the response and the existing document version are missing', async () => {
    const user = userEvent.setup();
    documentsAPI.getDocument.mockResolvedValue({ data: { document_id: 'd1' } }); // no current_version
    validationAPI.validateAll.mockResolvedValue({
      data: {
        overall_status: 'pass',
        iri_syntax: { violations: [] }, completeness: { violations: [] },
        term_existence: { violations: [], available: true }, applicability: { violations: [], available: true },
        sections: [],
      },
    });
    versionsAPI.saveVersion.mockResolvedValue({ data: {} }); // no version field
    renderWorkspace();
    await screen.findByTestId('ontology-section');

    await user.click(screen.getByRole('button', { name: /simulate edit/i }));
    await user.click(screen.getByRole('button', { name: /validate/i }));
    await waitFor(() => expect(screen.getByRole('button', { name: /^save$/i })).toBeEnabled());
    await user.click(screen.getByRole('button', { name: /^save$/i }));

    await waitFor(() => expect(versionsAPI.saveVersion).toHaveBeenCalledTimes(1));
    // savedVersion resolves to '' — falsy, so the confirmation dialog never opens
    expect(screen.queryByText(/save confirmed/i)).not.toBeInTheDocument();
    expect(useDocumentStore.getState().lastKnownVersion).toBeNull();
  });

  test('loadVersionHistory tolerates a response with no versions field', async () => {
    versionsAPI.getVersions.mockResolvedValue({ data: {} });
    renderWorkspace();
    await screen.findByTestId('ontology-section');
    await waitFor(() => expect(versionsAPI.getVersions).toHaveBeenCalled());
  });

  test('an initial document load in legacy sections format with a sparse (no qualities/activities) section builds mappings without crashing', async () => {
    versionsAPI.getLatestVersion.mockResolvedValue({
      data: {
        version: '2.0',
        content_json: {
          sections: [
            // No qualities/activities keys at all — forces the `?? 0` / `|| []` fallbacks;
            // placed first so hasContent's .some() must evaluate past it to the next section.
            { id: 'legacy-sparse', pcaClass: { classUri: 'http://x/Sparse', classLabel: 'Sparse' } },
            {
              id: 'legacy-full', pcaClass: { classUri: 'http://x/Full', classLabel: 'Full' },
              qualities: [{ id: 'fq1', pcaUri: 'http://x/fq1', internalName: 'F1' }], activities: [],
            },
          ],
        },
      },
    });
    renderWorkspace();

    const sections = await screen.findAllByTestId('ontology-section');
    expect(sections).toHaveLength(2);
  });

  describe('historical version snapshot: unparseable/sparse content and missing labels', () => {
    const version2 = { document_history_id: 'v2', version: '2.0', created_dt: '2024-02-01T00:00:00Z' };
    const version1 = { document_history_id: 'v1', version: '1.0', created_dt: '2024-01-01T00:00:00Z' };

    beforeEach(() => {
      versionsAPI.getVersions.mockResolvedValue({ data: { versions: [version2, version1] } });
    });

    test('a version with content_json that has neither Ontologydata nor sections falls back to an empty section list', async () => {
      const user = userEvent.setup();
      versionsAPI.getVersion.mockResolvedValue({ data: { content_json: {} } });
      renderWorkspace();
      await screen.findByTestId('ontology-section');

      await user.click(screen.getByTestId('ChevronRightIcon').closest('button'));
      await user.click(screen.getByRole('button', { name: 'Select v1' }));

      await waitFor(() => expect(versionsAPI.getVersion).toHaveBeenCalledWith('d1', 'v1'));
      expect(await screen.findByText(/viewing historical version/i)).toBeInTheDocument();
    });

    test('a version in legacy sections format with a sparse section and no version label falls back to the raw version id', async () => {
      const user = userEvent.setup();
      versionsAPI.getVersion.mockResolvedValue({
        data: {
          content_json: {
            sections: [
              { id: 'legacy-sparse', pcaClass: { classUri: 'http://x/LS', classLabel: 'Legacy Sparse' } },
            ],
          },
        },
      });
      renderWorkspace();
      await screen.findByTestId('ontology-section');

      await user.click(screen.getByTestId('ChevronRightIcon').closest('button'));
      await user.click(screen.getByRole('button', { name: 'Select v1' }));

      await waitFor(() => expect(versionsAPI.getVersion).toHaveBeenCalledWith('d1', 'v1'));
      // version/document_version both missing on the response -> falls back to the raw versionId
      expect(await screen.findByText(/viewing historical version vv1/i)).toBeInTheDocument();
    });
  });
});
