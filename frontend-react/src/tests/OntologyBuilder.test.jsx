import React from 'react';
import { render, screen, waitFor, within, act } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { OntologyBuilder } from '../pages/admin/OntologyBuilder';
import { ontologyAPI } from '../api/client';

jest.mock('../api/client', () => ({
  ontologyAPI: {
    getPcaClasses: jest.fn(),
    getAllQualities: jest.fn(),
    getAllActivities: jest.fn(),
    getMappedClasses: jest.fn(),
    getClassMappings: jest.fn(),
    generateOntology: jest.fn(),
    downloadOntologyFile: jest.fn(),
    listFiles: jest.fn(),
  },
}));

jest.mock('react-hot-toast', () => ({ error: jest.fn(), success: jest.fn() }));

const toast = require('react-hot-toast');

const CLASSES = [
  { uri: 'http://pca/class/Pump', label: 'Pump', description: 'A pump class.' },
  { uri: 'http://pca/class/Valve', label: 'Valve', description: 'A valve class.' },
];

const QUALITIES = [
  {
    quality: 'http://pca/quality/Q1', label: 'Flow Rate', symbol: 'Q',
    uom: 'http://pca/uom/U1', uomLabel: 'Liters per second', uomSymbol: 'L/s',
  },
  {
    quality: 'http://pca/quality/Q2', label: 'Pressure', symbol: 'P',
    uom: null, uomLabel: null, uomSymbol: null,
  },
];

const ACTIVITIES = [
  { activity: 'http://pca/activity/A1', label: 'Start' },
  { activity: 'http://pca/activity/A2', label: 'Stop' },
];

function mockLoadDataDefaults() {
  ontologyAPI.getPcaClasses.mockResolvedValue({ data: { pca_classes: CLASSES } });
  ontologyAPI.getAllQualities.mockResolvedValue({ data: { qualities: QUALITIES } });
  ontologyAPI.getAllActivities.mockResolvedValue({ data: { activities: ACTIVITIES } });
  ontologyAPI.getMappedClasses.mockResolvedValue({ data: { mapped_classes: [] } });
  ontologyAPI.getClassMappings.mockResolvedValue({ data: { qualities: [], activities: [] } });
}

beforeEach(() => {
  jest.clearAllMocks();
  sessionStorage.clear();
  mockLoadDataDefaults();
  global.URL.createObjectURL = jest.fn(() => 'blob:mock-url');
  global.URL.revokeObjectURL = jest.fn();
});

// Safety net: if a test's own spy restoration is skipped by an early assertion
// failure, make sure global spies (getComputedStyle, getBoundingClientRect, timers)
// never leak into the next test.
afterEach(() => {
  jest.restoreAllMocks();
  jest.useRealTimers();
});

async function renderBuilder() {
  const utils = render(<OntologyBuilder />);
  await screen.findByText('Pump');
  return utils;
}

// The left class list repeats labels that can also appear in the middle panel's
// header and the right "Mapped Classes" panel once a class is saved, so scope
// lookups there to the left panel's own Paper container.
function classListPanel() {
  return screen.getByPlaceholderText('Search classes...').closest('.MuiPaper-root');
}

// Selects a class and waits for its class-mappings fetch to resolve.
async function selectClass(user, label) {
  await user.click(within(classListPanel()).getByText(label));
  await waitFor(() => expect(ontologyAPI.getClassMappings).toHaveBeenCalled());
}

// The quality/activity tables ignore direct checkbox clicks (they stopPropagation);
// toggling happens by clicking anywhere else on the row, e.g. the label cell.
async function toggleRowByText(user, text) {
  await user.click(screen.getByText(text));
}

// The "Mapped Classes" panel repeats class labels that also appear in the left
// class list and the middle panel's selected-class header, so all right-panel
// lookups are scoped to that panel's own Paper container.
function rightPanel() {
  return screen.getByText('Mapped Classes').closest('.MuiPaper-root');
}

function mappedRowButtons(label) {
  const labelEl = within(rightPanel()).getByText(label);
  const row = labelEl.closest('div');
  return within(row).getAllByRole('button');
}

describe('OntologyBuilder - initial load & class browsing', () => {
  test('loads classes, qualities and activities on mount and renders the class list', async () => {
    await renderBuilder();

    expect(ontologyAPI.getPcaClasses).toHaveBeenCalledTimes(1);
    expect(ontologyAPI.getAllQualities).toHaveBeenCalledTimes(1);
    expect(ontologyAPI.getAllActivities).toHaveBeenCalledTimes(1);
    expect(ontologyAPI.getMappedClasses).toHaveBeenCalledTimes(1);

    expect(screen.getByText('Pump')).toBeInTheDocument();
    expect(screen.getByText('Valve')).toBeInTheDocument();
    expect(screen.getByText('2 of 2 classes')).toBeInTheDocument();
  });

  test('shows a placeholder in the middle panel until a class is selected', async () => {
    await renderBuilder();
    expect(screen.getByText('Select a class')).toBeInTheDocument();
  });

  test('shows loading skeletons while class data is in flight', async () => {
    let resolveClasses;
    ontologyAPI.getPcaClasses.mockImplementation(
      () => new Promise((resolve) => { resolveClasses = resolve; })
    );
    const { container } = render(<OntologyBuilder />);

    expect(container.querySelectorAll('.MuiSkeleton-root').length).toBeGreaterThan(0);

    await act(async () => {
      resolveClasses({ data: { pca_classes: CLASSES } });
    });
    expect(await screen.findByText('Pump')).toBeInTheDocument();
  });

  test('shows an empty state when there are no PCA classes', async () => {
    ontologyAPI.getPcaClasses.mockResolvedValue({ data: { pca_classes: [] } });
    render(<OntologyBuilder />);
    expect(await screen.findByText('No classes found.')).toBeInTheDocument();
    expect(screen.getByText('0 of 0 classes')).toBeInTheDocument();
  });

  test('filters classes by the search box', async () => {
    const user = userEvent.setup();
    await renderBuilder();

    await user.type(screen.getByPlaceholderText('Search classes...'), 'Pum');

    expect(screen.getByText('Pump')).toBeInTheDocument();
    expect(screen.queryByText('Valve')).not.toBeInTheDocument();
    expect(screen.getByText('1 of 2 classes')).toBeInTheDocument();
  });

  test('a failed initial load shows a toast with the server error detail', async () => {
    ontologyAPI.getPcaClasses.mockRejectedValue({ response: { data: { detail: 'GraphDB unavailable.' } } });
    render(<OntologyBuilder />);

    await waitFor(() => expect(toast.error).toHaveBeenCalledWith('GraphDB unavailable.'));
  });

  test('a failed initial load without a detail message falls back to a generic toast', async () => {
    ontologyAPI.getPcaClasses.mockRejectedValue(new Error('network down'));
    render(<OntologyBuilder />);

    await waitFor(() => expect(toast.error).toHaveBeenCalledWith('Failed to load ontology data.'));
  });

  test('a failed getMappedClasses call is non-critical and does not break the page', async () => {
    ontologyAPI.getMappedClasses.mockRejectedValue(new Error('boom'));
    await renderBuilder();

    expect(screen.getByText('Pump')).toBeInTheDocument();
    expect(toast.error).not.toHaveBeenCalled();
  });

  test('highlights an unselected class that is already mapped in GraphDB', async () => {
    ontologyAPI.getMappedClasses.mockResolvedValue({ data: { mapped_classes: ['http://pca/class/Valve'] } });
    await renderBuilder();

    const valveItem = within(classListPanel()).getByText('Valve').closest('.MuiListItemButton-root');
    expect(valveItem).toHaveStyle({ backgroundColor: 'rgba(76,175,80,0.10)' });
  });

  test('tolerates classes/qualities/activities/mapped-classes responses missing their expected fields', async () => {
    ontologyAPI.getPcaClasses.mockResolvedValue({ data: {} });
    ontologyAPI.getAllQualities.mockResolvedValue({ data: {} });
    ontologyAPI.getAllActivities.mockResolvedValue({ data: {} });
    ontologyAPI.getMappedClasses.mockResolvedValue({ data: {} });
    render(<OntologyBuilder />);

    expect(await screen.findByText('No classes found.')).toBeInTheDocument();
    expect(toast.error).not.toHaveBeenCalled();
  });
});

describe('OntologyBuilder - selecting a class & property tables', () => {
  test('selecting a class fetches its existing GraphDB mappings and shows qualities/activities', async () => {
    const user = userEvent.setup();
    await renderBuilder();

    await selectClass(user, 'Pump');

    expect(ontologyAPI.getClassMappings).toHaveBeenCalledWith('http://pca/class/Pump');
    expect(screen.getByText('A pump class.')).toBeInTheDocument();
    expect(screen.getByText('Flow Rate')).toBeInTheDocument();
    expect(screen.getByText('Pressure')).toBeInTheDocument();
    expect(screen.getByText('0 Q')).toBeInTheDocument();
    expect(screen.getByText('0 A')).toBeInTheDocument();
  });

  test('pre-checks qualities/activities that are already mapped in GraphDB for this class', async () => {
    const user = userEvent.setup();
    ontologyAPI.getClassMappings.mockResolvedValue({
      data: {
        qualities: [{ quality: 'http://pca/quality/Q1' }],
        activities: [{ activity: 'http://pca/activity/A1' }],
      },
    });
    await renderBuilder();

    await selectClass(user, 'Pump');

    expect(screen.getByText('1 Q')).toBeInTheDocument();
    expect(screen.getByText('1 A')).toBeInTheDocument();
  });

  test('empty quality/activity lists render "not found" placeholders', async () => {
    const user = userEvent.setup();
    ontologyAPI.getAllQualities.mockResolvedValue({ data: { qualities: [] } });
    ontologyAPI.getAllActivities.mockResolvedValue({ data: { activities: [] } });
    await renderBuilder();

    await selectClass(user, 'Pump');

    expect(screen.getByText('No qualities found.')).toBeInTheDocument();
    expect(screen.getByText('No activities found.')).toBeInTheDocument();
  });

  test('a quality with no symbol renders an em dash in the Symbol column', async () => {
    const user = userEvent.setup();
    ontologyAPI.getAllQualities.mockResolvedValue({
      data: { qualities: [{ quality: 'http://pca/quality/Q3', label: 'Torque', symbol: null, uom: null, uomLabel: null, uomSymbol: null }] },
    });
    await renderBuilder();

    await selectClass(user, 'Pump');

    const row = screen.getByText('Torque').closest('tr');
    expect(within(row).getAllByText('—').length).toBeGreaterThan(0);
  });

  test('clicking a quality row toggles its checked state and the Q count', async () => {
    const user = userEvent.setup();
    await renderBuilder();
    await selectClass(user, 'Pump');

    await toggleRowByText(user, 'Flow Rate');
    expect(screen.getByText('1 Q')).toBeInTheDocument();

    await toggleRowByText(user, 'Flow Rate');
    expect(screen.getByText('0 Q')).toBeInTheDocument();
  });

  test('clicking directly on the checkbox does not toggle the row (stopPropagation)', async () => {
    const user = userEvent.setup();
    await renderBuilder();
    await selectClass(user, 'Pump');

    const row = screen.getByText('Flow Rate').closest('tr');
    const checkbox = within(row).getByRole('checkbox');
    await user.click(checkbox);

    expect(screen.getByText('0 Q')).toBeInTheDocument();
  });

  test('clicking directly on an activity checkbox does not toggle the row (stopPropagation)', async () => {
    const user = userEvent.setup();
    await renderBuilder();
    await selectClass(user, 'Pump');

    const row = screen.getByText('Start').closest('tr');
    const checkbox = within(row).getByRole('checkbox');
    await user.click(checkbox);

    expect(screen.getByText('0 A')).toBeInTheDocument();
  });

  test('clicking directly on a PCA link (Quality ID) does not toggle the row (stopPropagation)', async () => {
    const user = userEvent.setup();
    await renderBuilder();
    await selectClass(user, 'Pump');

    const row = screen.getByText('Flow Rate').closest('tr');
    // The Quality ID cell renders a PcaLink whose id text is the URI's last path segment.
    const idLink = within(row).getByRole('link', { name: 'Q1' });
    await user.click(idLink);

    expect(screen.getByText('0 Q')).toBeInTheDocument();
  });

  test('clicking an activity row toggles its checked state and the A count', async () => {
    const user = userEvent.setup();
    await renderBuilder();
    await selectClass(user, 'Pump');

    await toggleRowByText(user, 'Start');
    expect(screen.getByText('1 A')).toBeInTheDocument();

    // Click again to uncheck it — exercises toggleActivity's delete branch.
    await toggleRowByText(user, 'Start');
    expect(screen.getByText('0 A')).toBeInTheDocument();
  });

  test('Select All / None in the Qualities section header selects/clears every quality', async () => {
    const user = userEvent.setup();
    await renderBuilder();
    await selectClass(user, 'Pump');

    // Two "All"/"None" button pairs exist (Qualities section first, Activities second).
    const [qualitiesAll] = screen.getAllByRole('button', { name: 'All' });
    await user.click(qualitiesAll);
    expect(screen.getByText('2 Q')).toBeInTheDocument();

    const [qualitiesNone] = screen.getAllByRole('button', { name: 'None' });
    await user.click(qualitiesNone);
    expect(screen.getByText('0 Q')).toBeInTheDocument();
  });

  test('Select All / None in the Activities section header selects/clears every activity', async () => {
    const user = userEvent.setup();
    await renderBuilder();
    await selectClass(user, 'Pump');

    const [, activitiesAll] = screen.getAllByRole('button', { name: 'All' });
    await user.click(activitiesAll);
    expect(screen.getByText('2 A')).toBeInTheDocument();

    const [, activitiesNone] = screen.getAllByRole('button', { name: 'None' });
    await user.click(activitiesNone);
    expect(screen.getByText('0 A')).toBeInTheDocument();
  });

  test('filters qualities and activities via their section search boxes', async () => {
    const user = userEvent.setup();
    await renderBuilder();
    await selectClass(user, 'Pump');

    await user.type(screen.getByPlaceholderText('Search qualities...'), 'Flow');
    expect(screen.getByText('Flow Rate')).toBeInTheDocument();
    expect(screen.queryByText('Pressure')).not.toBeInTheDocument();

    await user.type(screen.getByPlaceholderText('Search activities...'), 'Stop');
    expect(screen.getByText('Stop')).toBeInTheDocument();
    expect(screen.queryByText('Start')).not.toBeInTheDocument();
  });

  test('switching the active accordion section is reflected by the section header state', async () => {
    const user = userEvent.setup();
    await renderBuilder();
    await selectClass(user, 'Pump');

    const activitiesHeaderText = screen.getByText('Activities');
    await user.click(activitiesHeaderText);
    // No crash / still renders both sections' content after switching active section.
    expect(screen.getByText('Start')).toBeInTheDocument();
    expect(screen.getByText('Flow Rate')).toBeInTheDocument();

    // Switching back to Qualities exercises its own onActivate handler.
    await user.click(screen.getByText('Qualities'));
    expect(screen.getByText('Flow Rate')).toBeInTheDocument();
  });

  test('tolerates a getClassMappings response missing its qualities/activities fields', async () => {
    const user = userEvent.setup();
    ontologyAPI.getClassMappings.mockResolvedValue({ data: {} });
    await renderBuilder();

    await selectClass(user, 'Pump');
    expect(screen.getByText('0 Q')).toBeInTheDocument();
    expect(screen.getByText('0 A')).toBeInTheDocument();
  });

  test('a failed getClassMappings call is non-critical', async () => {
    const user = userEvent.setup();
    ontologyAPI.getClassMappings.mockRejectedValue(new Error('boom'));
    await renderBuilder();

    await selectClass(user, 'Pump');
    expect(screen.getByText('0 Q')).toBeInTheDocument();
  });

  test('Save to Mapping is disabled until at least one quality/activity is checked', async () => {
    const user = userEvent.setup();
    await renderBuilder();
    await selectClass(user, 'Pump');

    expect(screen.getByRole('button', { name: 'Save to Mapping' })).toBeDisabled();

    await toggleRowByText(user, 'Flow Rate');
    expect(screen.getByRole('button', { name: 'Save to Mapping' })).toBeEnabled();
  });
});

describe('OntologyBuilder - saving and managing mapped classes', () => {
  test('Save to Mapping adds the class to the right panel with correct counts and toasts success', async () => {
    const user = userEvent.setup();
    await renderBuilder();
    await selectClass(user, 'Pump');

    await toggleRowByText(user, 'Flow Rate');
    await toggleRowByText(user, 'Start');
    await user.click(screen.getByRole('button', { name: 'Save to Mapping' }));

    expect(toast.success).toHaveBeenCalledWith('Mapped: Pump');
    expect(screen.getByText('Mapped Classes')).toBeInTheDocument();
    const rowButtons = mappedRowButtons('Pump');
    expect(rowButtons.length).toBe(2); // toggle + delete
    expect(screen.getByText('Q:1')).toBeInTheDocument();
    expect(screen.getByText('A:1')).toBeInTheDocument();
  });

  test('re-selecting an already-mapped class restores its saved selection without re-querying GraphDB', async () => {
    const user = userEvent.setup();
    await renderBuilder();
    await selectClass(user, 'Pump');
    await toggleRowByText(user, 'Flow Rate');
    await user.click(screen.getByRole('button', { name: 'Save to Mapping' }));

    await selectClass(user, 'Valve');
    expect(ontologyAPI.getClassMappings).toHaveBeenCalledTimes(2);

    ontologyAPI.getClassMappings.mockClear();
    await user.click(within(classListPanel()).getByText('Pump'));

    expect(ontologyAPI.getClassMappings).not.toHaveBeenCalled();
    expect(screen.getByText('1 Q')).toBeInTheDocument();
  });

  test('saving a mapping again for the same class updates it in place rather than duplicating', async () => {
    const user = userEvent.setup();
    await renderBuilder();
    await selectClass(user, 'Pump');
    await toggleRowByText(user, 'Flow Rate');
    await user.click(screen.getByRole('button', { name: 'Save to Mapping' }));
    expect(screen.getByText('Q:1')).toBeInTheDocument();

    await toggleRowByText(user, 'Pressure');
    await user.click(screen.getByRole('button', { name: 'Save to Mapping' }));

    expect(within(rightPanel()).getByText('Pump')).toBeInTheDocument();
    expect(screen.getByText('Q:2')).toBeInTheDocument();
    expect(within(rightPanel()).getByText('1')).toBeInTheDocument(); // Mapped Classes count chip stays at 1
  });

  test('re-saving one mapped class leaves a sibling mapped class untouched', async () => {
    const user = userEvent.setup();
    await renderBuilder();
    await selectClass(user, 'Pump');
    await toggleRowByText(user, 'Flow Rate');
    await user.click(screen.getByRole('button', { name: 'Save to Mapping' }));

    await selectClass(user, 'Valve');
    await toggleRowByText(user, 'Start');
    await user.click(screen.getByRole('button', { name: 'Save to Mapping' }));
    expect(within(rightPanel()).getByText('Valve')).toBeInTheDocument();

    // Re-select and re-save Pump with an extra property — Valve's mapping
    // (the sibling) must survive the update-in-place .map() untouched.
    await selectClass(user, 'Pump');
    await toggleRowByText(user, 'Pressure');
    await user.click(screen.getByRole('button', { name: 'Save to Mapping' }));

    const valveRow = within(rightPanel()).getByText('Valve').closest('div');
    expect(within(valveRow).getByText('A:1')).toBeInTheDocument();
    expect(within(valveRow).getByText('Q:0')).toBeInTheDocument();
  });

  test('expanding a mapped class row reveals its quality/activity details', async () => {
    const user = userEvent.setup();
    await renderBuilder();
    await selectClass(user, 'Pump');
    await toggleRowByText(user, 'Flow Rate');
    await user.click(screen.getByRole('button', { name: 'Save to Mapping' }));

    const [toggleBtn] = mappedRowButtons('Pump');
    await user.click(toggleBtn);

    expect(screen.getByText('QUALITIES (1)')).toBeInTheDocument();
    expect(screen.getAllByText('Flow Rate').length).toBeGreaterThan(0);
  });

  test('expanding a quality inside a mapped row reveals its symbol/UOM details', async () => {
    const user = userEvent.setup();
    await renderBuilder();
    await selectClass(user, 'Pump');
    await toggleRowByText(user, 'Flow Rate');
    await user.click(screen.getByRole('button', { name: 'Save to Mapping' }));

    const [toggleBtn] = mappedRowButtons('Pump');
    await user.click(toggleBtn);

    const detailLabel = within(rightPanel()).getByText('Flow Rate');
    const qualityToggle = detailLabel.closest('div').querySelector('button');
    await user.click(qualityToggle);

    // "L/s" and "Liters per second" also appear in the middle panel's quality table,
    // so scope these assertions to the right panel's expanded detail.
    expect(within(rightPanel()).getByText('L/s')).toBeInTheDocument();
    expect(within(rightPanel()).getByText('Liters per second')).toBeInTheDocument();
  });

  test('expanding an activity inside a mapped row reveals its Activity ID link', async () => {
    const user = userEvent.setup();
    await renderBuilder();
    await selectClass(user, 'Pump');
    await toggleRowByText(user, 'Start');
    await user.click(screen.getByRole('button', { name: 'Save to Mapping' }));

    const [toggleBtn] = mappedRowButtons('Pump');
    await user.click(toggleBtn);

    const detailLabel = within(rightPanel()).getByText('Start');
    const activityToggle = detailLabel.closest('div').querySelector('button');
    await user.click(activityToggle);

    expect(within(rightPanel()).getByText('Activity ID:')).toBeInTheDocument();
    // The id text is the URI's last path segment, e.g. "A1" from .../activity/A1.
    expect(within(rightPanel()).getByRole('link', { name: 'A1' })).toBeInTheDocument();
  });

  test('removing a mapped class deletes it from the right panel', async () => {
    const user = userEvent.setup();
    await renderBuilder();
    await selectClass(user, 'Pump');
    await toggleRowByText(user, 'Flow Rate');
    await user.click(screen.getByRole('button', { name: 'Save to Mapping' }));

    const [, deleteBtn] = mappedRowButtons('Pump');
    await user.click(deleteBtn);

    expect(screen.getByText('No classes mapped yet. Select a class and save its properties.')).toBeInTheDocument();
  });

  test('right panel can be collapsed and re-expanded', async () => {
    const user = userEvent.setup();
    await renderBuilder();

    expect(screen.getByText('Mapped Classes')).toBeInTheDocument();
    await user.click(screen.getByTestId('ChevronLeftOutlinedIcon').closest('button'));
    expect(screen.queryByText('Mapped Classes')).not.toBeInTheDocument();

    await user.click(screen.getByTestId('ChevronRightOutlinedIcon').closest('button'));
    expect(screen.getByText('Mapped Classes')).toBeInTheDocument();
  });

  test('the collapsed right panel still shows a count chip once classes are mapped', async () => {
    const user = userEvent.setup();
    await renderBuilder();
    await selectClass(user, 'Pump');
    await toggleRowByText(user, 'Flow Rate');
    await user.click(screen.getByRole('button', { name: 'Save to Mapping' }));

    await user.click(screen.getByTestId('ChevronLeftOutlinedIcon').closest('button'));

    expect(screen.queryByText('Mapped Classes')).not.toBeInTheDocument();
    expect(screen.getByText('1')).toBeInTheDocument();
  });

  test('Generate Ontology button is disabled while no classes are mapped', async () => {
    await renderBuilder();
    expect(screen.getByRole('button', { name: /generate ontology/i })).toBeDisabled();
  });

  test('sessionStorage-restored mappings populate the right panel on mount', async () => {
    sessionStorage.setItem(
      'arrowmapper_ontology_builder',
      JSON.stringify({ mappedClasses: [{ classUri: 'http://pca/class/Pump', classLabel: 'Pump', qualities: [], activities: [] }] })
    );
    await renderBuilder();

    expect(screen.getByText('Q:0')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /generate ontology/i })).toBeEnabled();
  });

  test('autosaves mapped classes to sessionStorage on the autosave interval', async () => {
    jest.useFakeTimers();
    ontologyAPI.getPcaClasses.mockResolvedValue({ data: { pca_classes: CLASSES } });
    render(<OntologyBuilder />);
    await act(async () => { await Promise.resolve(); });

    await act(async () => { jest.advanceTimersByTime(30000); });

    const stored = JSON.parse(sessionStorage.getItem('arrowmapper_ontology_builder'));
    expect(stored.mappedClasses).toEqual([]);
    expect(screen.getByText(/Auto-saved/i)).toBeInTheDocument();
    jest.useRealTimers();
  });
});

describe('OntologyBuilder - Generate Ontology dialog', () => {
  async function saveOneMapping(user) {
    await selectClass(user, 'Pump');
    await toggleRowByText(user, 'Flow Rate');
    await user.click(screen.getByRole('button', { name: 'Save to Mapping' }));
  }

  test('opens with the Process button disabled until a name is entered', async () => {
    const user = userEvent.setup();
    await renderBuilder();
    await saveOneMapping(user);

    await user.click(screen.getByRole('button', { name: /generate ontology/i }));

    expect(screen.getByRole('dialog')).toBeInTheDocument();
    expect(screen.getByText(/includes/i)).toHaveTextContent('1');
    expect(screen.getByRole('button', { name: 'Process' })).toBeDisabled();
  });

  test('Process calls generateOntology with the trimmed name and mapped classes, then shows success + download', async () => {
    const user = userEvent.setup();
    ontologyAPI.generateOntology.mockResolvedValue({
      data: { file_id: 'f1', file_name: 'pump_ontology.ttl', message: 'Ontology generated successfully.' },
    });
    await renderBuilder();
    await saveOneMapping(user);
    await user.click(screen.getByRole('button', { name: /generate ontology/i }));

    await user.type(screen.getByLabelText('Ontology Name'), '  pump_ontology  ');
    await user.click(screen.getByRole('button', { name: 'Process' }));

    await waitFor(() => expect(ontologyAPI.generateOntology).toHaveBeenCalledWith({
      name: 'pump_ontology',
      mapped_classes: [{
        classUri: 'http://pca/class/Pump',
        classLabel: 'Pump',
        qualities: [{ uri: 'http://pca/quality/Q1', label: 'Flow Rate', symbol: 'Q', uom: 'http://pca/uom/U1', uomLabel: 'Liters per second', uomSymbol: 'L/s' }],
        activities: [],
      }],
    }));

    expect(await screen.findByText('Ontology generated successfully.')).toBeInTheDocument();
    expect(screen.getByText('pump_ontology.ttl')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /download \.ttl/i })).toBeInTheDocument();
  });

  test('pressing Enter in the name field triggers Process', async () => {
    const user = userEvent.setup();
    ontologyAPI.generateOntology.mockResolvedValue({
      data: { file_id: 'f1', file_name: 'pump.ttl', message: 'Done.' },
    });
    await renderBuilder();
    await saveOneMapping(user);
    await user.click(screen.getByRole('button', { name: /generate ontology/i }));

    await user.type(screen.getByLabelText('Ontology Name'), 'pump{Enter}');

    expect(await screen.findByText('Done.')).toBeInTheDocument();
  });

  test('pressing Enter with a blank name does not call generateOntology', async () => {
    const user = userEvent.setup();
    await renderBuilder();
    await saveOneMapping(user);
    await user.click(screen.getByRole('button', { name: /generate ontology/i }));

    // Enter is handled by the field's own onKeyDown, independent of the (disabled)
    // Process button, so this exercises handleProcess's own blank-name guard directly.
    await user.click(screen.getByLabelText('Ontology Name'));
    await user.keyboard('{Enter}');

    expect(ontologyAPI.generateOntology).not.toHaveBeenCalled();
  });

  test('a failed generate shows the server error inside the dialog and re-enables Process', async () => {
    const user = userEvent.setup();
    ontologyAPI.generateOntology.mockRejectedValue({ response: { data: { detail: 'Name already exists.' } } });
    await renderBuilder();
    await saveOneMapping(user);
    await user.click(screen.getByRole('button', { name: /generate ontology/i }));

    await user.type(screen.getByLabelText('Ontology Name'), 'dup_name');
    await user.click(screen.getByRole('button', { name: 'Process' }));

    expect(await screen.findByText('Name already exists.')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Process' })).toBeEnabled();
  });

  test('a failed generate without a detail falls back to a generic message', async () => {
    const user = userEvent.setup();
    ontologyAPI.generateOntology.mockRejectedValue(new Error('network'));
    await renderBuilder();
    await saveOneMapping(user);
    await user.click(screen.getByRole('button', { name: /generate ontology/i }));

    await user.type(screen.getByLabelText('Ontology Name'), 'x');
    await user.click(screen.getByRole('button', { name: 'Process' }));

    expect(await screen.findByText('Failed to generate ontology file.')).toBeInTheDocument();
  });

  test('Download triggers a blob download and a success toast', async () => {
    const user = userEvent.setup();
    ontologyAPI.generateOntology.mockResolvedValue({
      data: { file_id: 'f1', file_name: 'pump.ttl', message: 'Done.' },
    });
    ontologyAPI.downloadOntologyFile.mockResolvedValue({ data: 'ttl-content' });
    await renderBuilder();
    await saveOneMapping(user);
    await user.click(screen.getByRole('button', { name: /generate ontology/i }));
    await user.type(screen.getByLabelText('Ontology Name'), 'pump');
    await user.click(screen.getByRole('button', { name: 'Process' }));
    await screen.findByText('Done.');

    await user.click(screen.getByRole('button', { name: /download \.ttl/i }));

    await waitFor(() => expect(ontologyAPI.downloadOntologyFile).toHaveBeenCalledWith('f1'));
    expect(global.URL.createObjectURL).toHaveBeenCalled();
    expect(toast.success).toHaveBeenCalledWith('Ontology file downloaded.');
  });

  test('a failed download shows an error toast', async () => {
    const user = userEvent.setup();
    ontologyAPI.generateOntology.mockResolvedValue({
      data: { file_id: 'f1', file_name: 'pump.ttl', message: 'Done.' },
    });
    ontologyAPI.downloadOntologyFile.mockRejectedValue(new Error('boom'));
    await renderBuilder();
    await saveOneMapping(user);
    await user.click(screen.getByRole('button', { name: /generate ontology/i }));
    await user.type(screen.getByLabelText('Ontology Name'), 'pump');
    await user.click(screen.getByRole('button', { name: 'Process' }));
    await screen.findByText('Done.');

    await user.click(screen.getByRole('button', { name: /download \.ttl/i }));

    await waitFor(() => expect(toast.error).toHaveBeenCalledWith('Download failed.'));
  });

  test('Download is a no-op when the generate response has no file_id', async () => {
    const user = userEvent.setup();
    ontologyAPI.generateOntology.mockResolvedValue({
      data: { file_name: 'pump.ttl', message: 'Done.' }, // no file_id
    });
    await renderBuilder();
    await saveOneMapping(user);
    await user.click(screen.getByRole('button', { name: /generate ontology/i }));
    await user.type(screen.getByLabelText('Ontology Name'), 'pump');
    await user.click(screen.getByRole('button', { name: 'Process' }));
    await screen.findByText('Done.');

    await user.click(screen.getByRole('button', { name: /download \.ttl/i }));

    expect(ontologyAPI.downloadOntologyFile).not.toHaveBeenCalled();
  });

  test('Cancel closes the dialog without side effects when no file was generated', async () => {
    const user = userEvent.setup();
    await renderBuilder();
    await saveOneMapping(user);
    await user.click(screen.getByRole('button', { name: /generate ontology/i }));

    await user.click(screen.getByRole('button', { name: 'Cancel' }));

    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());
    // still mapped since generation never succeeded
    expect(screen.getByText('Q:1')).toBeInTheDocument();
  });

  test('closing after a successful generation clears the mapped classes list', async () => {
    const user = userEvent.setup();
    ontologyAPI.generateOntology.mockResolvedValue({
      data: { file_id: 'f1', file_name: 'pump.ttl', message: 'Done.' },
    });
    await renderBuilder();
    await saveOneMapping(user);
    await user.click(screen.getByRole('button', { name: /generate ontology/i }));
    await user.type(screen.getByLabelText('Ontology Name'), 'pump');
    await user.click(screen.getByRole('button', { name: 'Process' }));
    await screen.findByText('Done.');

    await user.click(screen.getByRole('button', { name: 'Close' }));

    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());
    expect(screen.getByText('No classes mapped yet. Select a class and save its properties.')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /generate ontology/i })).toBeDisabled();
  });
});

describe('OntologyBuilder - Previous Ontologies dialog', () => {
  // jsdom does no real layout, so MUI DataGrid measures every element at 0x0 and
  // only virtualizes in the first few columns. Give elements a realistic size so
  // the grid renders every column, including the rightmost "actions" column the
  // per-row Download button lives in — same technique as CompanyManagement.test.jsx.
  beforeAll(() => {
    Object.defineProperty(HTMLElement.prototype, 'offsetWidth', {
      configurable: true,
      get() { return 3000; },
    });
    Object.defineProperty(HTMLElement.prototype, 'offsetHeight', {
      configurable: true,
      get() { return 800; },
    });
    Object.defineProperty(HTMLElement.prototype, 'clientWidth', {
      configurable: true,
      get() { return 3000; },
    });
    Object.defineProperty(HTMLElement.prototype, 'clientHeight', {
      configurable: true,
      get() { return 800; },
    });
  });

  test('opens, fetches the first page of files, and lists them', async () => {
    const user = userEvent.setup();
    ontologyAPI.listFiles.mockResolvedValue({
      data: {
        files: [
          { file_id: 'f1', file_name: 'ontology_v1.ttl', created_by_name: 'Samith Pantho', created_at: '2026-01-01T10:00:00Z' },
        ],
        total: 1,
      },
    });
    await renderBuilder();

    await user.click(screen.getByRole('button', { name: /previous ontologies/i }));

    await waitFor(() => expect(ontologyAPI.listFiles).toHaveBeenCalledWith(0, 10));
    expect(await screen.findByText('ontology_v1.ttl')).toBeInTheDocument();
  });

  test('a failed file listing shows an error toast', async () => {
    const user = userEvent.setup();
    ontologyAPI.listFiles.mockRejectedValue(new Error('boom'));
    await renderBuilder();

    await user.click(screen.getByRole('button', { name: /previous ontologies/i }));

    await waitFor(() => expect(toast.error).toHaveBeenCalledWith('Failed to load ontology files.'));
  });

  test('tolerates a listFiles response with no files/total fields', async () => {
    const user = userEvent.setup();
    ontologyAPI.listFiles.mockResolvedValue({ data: {} });
    await renderBuilder();

    await user.click(screen.getByRole('button', { name: /previous ontologies/i }));

    await waitFor(() => expect(ontologyAPI.listFiles).toHaveBeenCalled());
    expect(screen.queryByText('ontology_v1.ttl')).not.toBeInTheDocument();
  });

  test('clicking a row Download button downloads that file, showing a spinner while in flight', async () => {
    const user = userEvent.setup();
    ontologyAPI.listFiles.mockResolvedValue({
      data: {
        files: [{ file_id: 'f1', file_name: 'ontology_v1.ttl', created_by_name: 'Samith Pantho', created_at: '2026-01-01T10:00:00Z' }],
        total: 1,
      },
    });
    let resolveDownload;
    ontologyAPI.downloadOntologyFile.mockReturnValue(new Promise((resolve) => { resolveDownload = resolve; }));
    await renderBuilder();

    await user.click(screen.getByRole('button', { name: /previous ontologies/i }));
    await screen.findByText('ontology_v1.ttl');

    const downloadBtn = screen.getByRole('button', { name: /^download$/i });
    await user.click(downloadBtn);

    expect(ontologyAPI.downloadOntologyFile).toHaveBeenCalledWith('f1');
    expect(downloadBtn).toBeDisabled();
    expect(within(downloadBtn).getByRole('progressbar')).toBeInTheDocument();

    resolveDownload({ data: 'ttl-content' });
    await waitFor(() => expect(downloadBtn).toBeEnabled());
    expect(global.URL.createObjectURL).toHaveBeenCalled();
  });

  test('lists multiple pages of files by reflecting the row/created-by data for each file', async () => {
    ontologyAPI.listFiles.mockResolvedValue({
      data: {
        files: [
          { file_id: 'f1', file_name: 'ontology_v1.ttl', created_by_name: 'Samith Pantho', created_at: '2026-01-01T10:00:00Z' },
          { file_id: 'f2', file_name: 'ontology_v2.ttl', created_by_name: null, created_at: null },
        ],
        total: 2,
      },
    });
    const user = userEvent.setup();
    await renderBuilder();

    await user.click(screen.getByRole('button', { name: /previous ontologies/i }));

    expect(await screen.findByText('ontology_v1.ttl')).toBeInTheDocument();
    expect(await screen.findByText('ontology_v2.ttl')).toBeInTheDocument();
  });

  test('closing the dialog hides it', async () => {
    const user = userEvent.setup();
    ontologyAPI.listFiles.mockResolvedValue({ data: { files: [], total: 0 } });
    await renderBuilder();

    await user.click(screen.getByRole('button', { name: /previous ontologies/i }));
    expect(await screen.findByRole('heading', { name: 'Previous Ontologies' })).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: 'Close' }));
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());
  });

  test('going to the next page re-fetches with the next page offset', async () => {
    const user = userEvent.setup();
    ontologyAPI.listFiles.mockResolvedValue({
      data: {
        files: [{ file_id: 'f1', file_name: 'ontology_v1.ttl', created_by_name: 'Samith Pantho', created_at: '2026-01-01T10:00:00Z' }],
        total: 15,
      },
    });
    await renderBuilder();

    await user.click(screen.getByRole('button', { name: /previous ontologies/i }));
    await waitFor(() => expect(ontologyAPI.listFiles).toHaveBeenCalledWith(0, 10));

    await user.click(screen.getByRole('button', { name: /go to next page/i }));

    await waitFor(() => expect(ontologyAPI.listFiles).toHaveBeenCalledWith(10, 10));
  });
});
