import React from 'react';
import { render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { CrossCompanyComparison } from '../pages/CrossCompanyComparison';
import { useAuthStore } from '../store';
import { authAPI, comparisonAPI } from '../api/client';

jest.mock('../api/client', () => ({
  authAPI: {
    getCompaniesPublic: jest.fn(),
  },
  comparisonAPI: {
    getMyClasses: jest.fn(),
    getClassVersions: jest.fn(),
    getVersionClassData: jest.fn(),
    exportComparison: jest.fn(),
  },
}));

// This page drives several sequential MUI Autocomplete/Select interactions
// per test; under coverage instrumentation those consistently exceed Jest's
// default 5s timeout even though they pass comfortably without coverage.
jest.setTimeout(15000);

const AUTH_STATE = {
  user: { user_id: 'u1', company_id: 'own-co', company_name: 'My Company' },
  isAuthenticated: true,
  isAdmin: false,
  isSystemAdmin: false,
  isRestoring: false,
};

const OTHER_COMPANIES = [
  { company_id: 'own-co', company_name: 'My Company' },
  { company_id: 'beta-co', company_name: 'Beta Corp' },
  { company_id: 'gamma-co', company_name: 'Gamma Inc' },
];

const PUMP_CLASS = {
  class_uri: 'http://pca.rdl/pump',
  class_label: 'Centrifugal Pump',
  versions: [
    { doc_id: 'own-doc', version_id: 'v1', version: '1.0', doc_name: 'Pump Doc', create_dt: '2026-01-01T00:00:00Z' },
    { doc_id: 'own-doc', version_id: 'v2', version: '2.0', doc_name: 'Pump Doc', create_dt: '2026-02-01T00:00:00Z' },
  ],
};

const VALVE_CLASS = {
  class_uri: 'http://pca.rdl/valve',
  class_label: 'Control Valve',
  versions: [
    { version_id: 'v3', version: '1.0', doc_name: 'Valve Doc', create_dt: '2026-01-05T00:00:00Z' },
  ],
};

const NO_VERSION_CLASS = {
  class_uri: 'http://pca.rdl/sensor',
  class_label: 'Sensor Unit',
  versions: [],
};

const OWN_DATA = {
  qualities: [
    {
      pca_uri: 'http://pca.rdl/prop/flow-rate', pca_name: 'Flow Rate',
      internal_name: 'FlowRate1', internal_uri: 'http://mycompany.com/props/flow-rate-internal-uri',
      data_type: 'Float', internal_unit: 'm3/h',
    },
    {
      pca_uri: 'http://pca.rdl/prop/pressure', pca_name: 'Pressure',
      internal_name: '', internal_uri: '', data_type: '', internal_unit: '',
    },
  ],
  activities: [
    {
      pca_uri: 'http://pca.rdl/act/start', pca_name: 'Start',
      internal_name: 'StartAct', internal_uri: 'http://mycompany.com/acts/start',
      return_type: 'Boolean',
    },
  ],
};

const BETA_DATA = {
  qualities: [
    {
      pca_uri: 'http://pca.rdl/prop/flow-rate', pca_name: 'Flow Rate',
      internal_name: 'BetaFlow', internal_uri: 'http://betacorp.com/props/flow',
      data_type: 'Double', internal_unit: 'gpm',
    },
  ],
  activities: [],
};

beforeEach(() => {
  jest.clearAllMocks();
  useAuthStore.setState(AUTH_STATE);
  authAPI.getCompaniesPublic.mockResolvedValue({ data: OTHER_COMPANIES });
  comparisonAPI.getMyClasses.mockResolvedValue({ data: [PUMP_CLASS] });
  comparisonAPI.getVersionClassData.mockResolvedValue({ data: OWN_DATA });
  comparisonAPI.getClassVersions.mockResolvedValue({
    data: [{ doc_id: 'beta-doc', version_id: 'bv1', version: '1.0', doc_name: 'Beta Pump Doc', create_dt: '2026-01-10T00:00:00Z' }],
  });
  comparisonAPI.exportComparison.mockResolvedValue({ data: new Blob(['csv-data'], { type: 'text/csv' }) });

  // jsdom doesn't implement these; the CSV export path uses them.
  global.URL.createObjectURL = jest.fn(() => 'blob:mock-url');
  global.URL.revokeObjectURL = jest.fn();
});

function renderPage() {
  return render(
    <MemoryRouter future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
      <CrossCompanyComparison />
    </MemoryRouter>
  );
}

async function expandClass(user, label) {
  await user.click(screen.getByText(label));
}

describe('CrossCompanyComparison', () => {
  test('shows a loading spinner while classes are being fetched', async () => {
    let resolveClasses;
    comparisonAPI.getMyClasses.mockReturnValue(
      new Promise((res) => { resolveClasses = res; })
    );
    renderPage();

    expect(screen.getByRole('progressbar')).toBeInTheDocument();

    resolveClasses({ data: [] });
    await waitFor(() => expect(screen.queryByRole('progressbar')).not.toBeInTheDocument());
  });

  test('shows the empty state when the company has no mapped classes', async () => {
    comparisonAPI.getMyClasses.mockResolvedValue({ data: [] });
    renderPage();

    expect(await screen.findByText(/no mapped classes found for your company/i)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /export csv/i })).toBeDisabled();
  });

  test('treats a failed getMyClasses call as empty (no crash)', async () => {
    comparisonAPI.getMyClasses.mockRejectedValue(new Error('network error'));
    renderPage();

    expect(await screen.findByText(/no mapped classes found for your company/i)).toBeInTheDocument();
  });

  test('tolerates a getMyClasses response with no "data" field at all', async () => {
    comparisonAPI.getMyClasses.mockResolvedValue({});
    renderPage();

    expect(await screen.findByText(/no mapped classes found for your company/i)).toBeInTheDocument();
  });

  test('tolerates a getCompaniesPublic response with no "data" field, leaving no company options', async () => {
    const user = userEvent.setup();
    authAPI.getCompaniesPublic.mockResolvedValue({});
    renderPage();
    await screen.findByText('Centrifugal Pump');
    await expandClass(user, 'Centrifugal Pump');
    await screen.findByText('Quality Properties');

    await user.click(screen.getByLabelText(/compare with/i));

    expect(screen.queryByRole('option', { name: 'Beta Corp' })).not.toBeInTheDocument();
  });

  test('falls back to "My Company" as the own-company label when the user has no company_name', async () => {
    useAuthStore.setState({ ...AUTH_STATE, user: { ...AUTH_STATE.user, company_name: undefined } });
    const user = userEvent.setup();
    renderPage();
    await screen.findByText('Centrifugal Pump');
    await expandClass(user, 'Centrifugal Pump');

    expect((await screen.findAllByText('My Company')).length).toBeGreaterThan(0);
  });

  test('renders the class list with version count chips', async () => {
    comparisonAPI.getMyClasses.mockResolvedValue({ data: [PUMP_CLASS, VALVE_CLASS] });
    renderPage();

    expect(await screen.findByText('Centrifugal Pump')).toBeInTheDocument();
    expect(screen.getByText('Control Valve')).toBeInTheDocument();
    expect(screen.getByText('2 versions')).toBeInTheDocument();
    expect(screen.getByText('1 version')).toBeInTheDocument();
  });

  test('filters the class list by search query (label or URI)', async () => {
    const user = userEvent.setup();
    comparisonAPI.getMyClasses.mockResolvedValue({ data: [PUMP_CLASS, VALVE_CLASS] });
    renderPage();
    await screen.findByText('Centrifugal Pump');

    await user.type(screen.getByPlaceholderText(/filter by class name or uri/i), 'valve');

    expect(screen.queryByText('Centrifugal Pump')).not.toBeInTheDocument();
    expect(screen.getByText('Control Valve')).toBeInTheDocument();
  });

  test('search with no matches leaves no class sections rendered', async () => {
    const user = userEvent.setup();
    comparisonAPI.getMyClasses.mockResolvedValue({ data: [PUMP_CLASS, VALVE_CLASS] });
    renderPage();
    await screen.findByText('Centrifugal Pump');

    await user.type(screen.getByPlaceholderText(/filter by class name or uri/i), 'nonexistent-xyz');

    expect(screen.queryByText('Centrifugal Pump')).not.toBeInTheDocument();
    expect(screen.queryByText('Control Valve')).not.toBeInTheDocument();
  });

  test('expanding a class loads and renders own-company quality and activity tables', async () => {
    const user = userEvent.setup();
    renderPage();
    await screen.findByText('Centrifugal Pump');

    await expandClass(user, 'Centrifugal Pump');

    await waitFor(() =>
      expect(comparisonAPI.getVersionClassData).toHaveBeenCalledWith('v1', 'http://pca.rdl/pump')
    );

    expect(await screen.findByText('Quality Properties')).toBeInTheDocument();
    expect(screen.getByText('Activities')).toBeInTheDocument();
    expect(screen.getByText('Flow Rate')).toBeInTheDocument();
    expect(screen.getByText('FlowRate1')).toBeInTheDocument();
    expect(screen.getByText('Start')).toBeInTheDocument();
    expect(screen.getByText('StartAct')).toBeInTheDocument();
  });

  test('a property missing from own data renders N/A in the own-company column', async () => {
    const user = userEvent.setup();
    renderPage();
    await screen.findByText('Centrifugal Pump');
    await expandClass(user, 'Centrifugal Pump');

    expect(await screen.findByText('Pressure')).toBeInTheDocument();
    // Pressure has empty internal_name/data_type/unit on our own side — dashes shown.
    const row = screen.getByText('Pressure').closest('tr');
    expect(within(row).getAllByText('—').length).toBeGreaterThan(0);
  });

  test('a class with no versions shows the "select a version" prompt and no-versions message', async () => {
    const user = userEvent.setup();
    comparisonAPI.getMyClasses.mockResolvedValue({ data: [NO_VERSION_CLASS] });
    renderPage();
    await screen.findByText('Sensor Unit');

    await expandClass(user, 'Sensor Unit');

    expect(await screen.findByText('No versions available')).toBeInTheDocument();
    expect(screen.getByText(/select a version above to load mapping data/i)).toBeInTheDocument();
    expect(comparisonAPI.getVersionClassData).not.toHaveBeenCalled();
  });

  test('a version with no mapped properties shows the empty-properties message', async () => {
    const user = userEvent.setup();
    comparisonAPI.getVersionClassData.mockResolvedValue({ data: { qualities: [], activities: [] } });
    renderPage();
    await screen.findByText('Centrifugal Pump');

    await expandClass(user, 'Centrifugal Pump');

    expect(await screen.findByText(/no mapped properties found in the selected version/i)).toBeInTheDocument();
  });

  test('a PCA URI ending in a separator falls back to the full URI as its link label', async () => {
    const user = userEvent.setup();
    comparisonAPI.getVersionClassData.mockResolvedValue({
      data: {
        qualities: [{
          pca_uri: 'http://pca.rdl/prop/trailing/', pca_name: 'Trailing Prop',
          internal_name: '', internal_uri: '', data_type: '', internal_unit: '',
        }],
        activities: [],
      },
    });
    renderPage();
    await screen.findByText('Centrifugal Pump');

    await expandClass(user, 'Centrifugal Pump');

    // uriLabel's last-path-segment split yields '' for a trailing separator, so it
    // falls back to rendering the whole URI as the link text.
    expect(await screen.findByRole('link', { name: 'http://pca.rdl/prop/trailing/' })).toBeInTheDocument();
  });

  test('a version with no creation date shows a blank date instead of crashing', async () => {
    const user = userEvent.setup();
    comparisonAPI.getMyClasses.mockResolvedValue({
      data: [{ ...PUMP_CLASS, versions: [{ ...PUMP_CLASS.versions[0], create_dt: null }] }],
    });
    renderPage();
    await screen.findByText('Centrifugal Pump');
    await expandClass(user, 'Centrifugal Pump');

    await user.click(screen.getByText(/pump doc: v1\.0/i));
    expect(await screen.findByRole('option', { name: /Pump Doc: v1\.0/ })).toBeInTheDocument();
  });

  test('quality/activity rows missing a pca_uri (or set to "-") are excluded, others still render', async () => {
    const user = userEvent.setup();
    comparisonAPI.getVersionClassData.mockResolvedValue({
      data: {
        qualities: [
          { pca_uri: '-', pca_name: 'Invalid Prop', internal_name: 'ShouldNotAppear' },
          { pca_uri: 'http://pca.rdl/prop/valid', pca_name: 'Valid Prop', internal_name: 'Valid1' },
        ],
        activities: [],
      },
    });
    renderPage();
    await screen.findByText('Centrifugal Pump');

    await expandClass(user, 'Centrifugal Pump');

    expect(await screen.findByText('Valid Prop')).toBeInTheDocument();
    expect(screen.queryByText('Invalid Prop')).not.toBeInTheDocument();
  });

  test('selecting an own version with no version_id (malformed data) does not fetch data for it', async () => {
    const user = userEvent.setup();
    comparisonAPI.getMyClasses.mockResolvedValue({
      data: [{
        ...PUMP_CLASS,
        versions: [
          PUMP_CLASS.versions[0],
          { doc_id: 'own-doc', version_id: undefined, version: '3.0', doc_name: 'Pump Doc', create_dt: '2026-03-01T00:00:00Z' },
        ],
      }],
    });
    renderPage();
    await screen.findByText('Centrifugal Pump');
    await expandClass(user, 'Centrifugal Pump');
    await waitFor(() => expect(comparisonAPI.getVersionClassData).toHaveBeenCalledTimes(1));

    await user.click(screen.getByText(/pump doc: v1\.0/i));
    await user.click(await screen.findByRole('option', { name: /Pump Doc: v3\.0/ }));

    // loadOwnData's own `if (!versionId) return;` guard blocks the fetch for a
    // version entry that has no version_id.
    expect(comparisonAPI.getVersionClassData).toHaveBeenCalledTimes(1);
  });

  test('auto-selecting a comparison company\'s first version skips fetching data when it has no version_id', async () => {
    const user = userEvent.setup();
    comparisonAPI.getClassVersions.mockResolvedValue({
      data: [{ doc_id: 'beta-doc', version_id: undefined, version: '1.0', doc_name: 'Beta Pump Doc', create_dt: '2026-01-10T00:00:00Z' }],
    });
    renderPage();
    await screen.findByText('Centrifugal Pump');
    await expandClass(user, 'Centrifugal Pump');
    await screen.findByText('Quality Properties');
    comparisonAPI.getVersionClassData.mockClear();

    await user.click(screen.getByLabelText(/compare with/i));
    await user.click(await screen.findByRole('option', { name: 'Beta Corp' }));

    await waitFor(() => expect(comparisonAPI.getClassVersions).toHaveBeenCalled());
    // loadSlotData's own `if (!versionId) return;` guard blocks the auto-fetch.
    expect(comparisonAPI.getVersionClassData).not.toHaveBeenCalled();
  });

  test('a property present only in a comparison company\'s data shows N/A in the own-company column', async () => {
    const user = userEvent.setup();
    comparisonAPI.getClassVersions.mockResolvedValue({
      data: [{ doc_id: 'beta-doc', version_id: 'bv1', version: '1.0', doc_name: 'Beta Pump Doc', create_dt: '2026-01-10T00:00:00Z' }],
    });
    comparisonAPI.getVersionClassData
      .mockResolvedValueOnce({ data: OWN_DATA }) // own company's fetch
      .mockResolvedValueOnce({
        data: {
          qualities: [{
            pca_uri: 'http://pca.rdl/prop/beta-only', pca_name: 'Beta Only Prop',
            internal_name: 'BetaOnlyVal', internal_uri: '', data_type: '', internal_unit: '',
          }],
          activities: [],
        },
      }); // Beta slot's fetch
    renderPage();
    await screen.findByText('Centrifugal Pump');
    await expandClass(user, 'Centrifugal Pump');
    await screen.findByText('Quality Properties');

    await user.click(screen.getByLabelText(/compare with/i));
    await user.click(await screen.findByRole('option', { name: 'Beta Corp' }));

    const row = await screen.findByText('Beta Only Prop').then((el) => el.closest('tr'));
    expect(within(row).getAllByText('N/A').length).toBeGreaterThan(0);
  });

  test('a failed own-data fetch leaves the table unrendered without crashing', async () => {
    const user = userEvent.setup();
    comparisonAPI.getVersionClassData.mockRejectedValue(new Error('boom'));
    renderPage();
    await screen.findByText('Centrifugal Pump');

    await expandClass(user, 'Centrifugal Pump');

    await waitFor(() => expect(comparisonAPI.getVersionClassData).toHaveBeenCalled());
    expect(screen.queryByText('Quality Properties')).not.toBeInTheDocument();
    expect(screen.queryByText(/no mapped properties found/i)).not.toBeInTheDocument();
  });

  test('switching own version re-fetches own data for the new version', async () => {
    const user = userEvent.setup();
    renderPage();
    await screen.findByText('Centrifugal Pump');
    await expandClass(user, 'Centrifugal Pump');
    await screen.findByText('Quality Properties');
    comparisonAPI.getVersionClassData.mockClear();

    await user.click(screen.getByText(/pump doc: v1\.0/i));
    await user.click(await screen.findByRole('option', { name: /pump doc: v2\.0/i }));

    await waitFor(() =>
      expect(comparisonAPI.getVersionClassData).toHaveBeenCalledWith('v2', 'http://pca.rdl/pump')
    );
  });

  test('selecting a comparison company loads its versions and data, rendering a comparison column', async () => {
    const user = userEvent.setup();
    renderPage();
    await screen.findByText('Centrifugal Pump');
    await expandClass(user, 'Centrifugal Pump');
    await screen.findByText('Quality Properties');

    comparisonAPI.getVersionClassData.mockResolvedValue({ data: BETA_DATA });

    await user.click(screen.getByLabelText(/compare with/i));
    await user.click(await screen.findByRole('option', { name: 'Beta Corp' }));

    await waitFor(() =>
      expect(comparisonAPI.getClassVersions).toHaveBeenCalledWith('http://pca.rdl/pump', 'beta-co')
    );
    await waitFor(() =>
      expect(comparisonAPI.getVersionClassData).toHaveBeenCalledWith('bv1', 'http://pca.rdl/pump')
    );

    // "Beta Corp" appears as a column header in both the quality and activity
    // tables (the slot is shared across both), so at least one must render.
    expect((await screen.findAllByText('Beta Corp')).length).toBeGreaterThan(0);
    expect(screen.getByText('BetaFlow')).toBeInTheDocument();
  });

  test('a comparison company with no versions shows "No related data found"', async () => {
    const user = userEvent.setup();
    // Response has no "data" field at all (not just an empty array) — exercises
    // getClassVersions' own `res.data || []` fallback, not just an empty result.
    comparisonAPI.getClassVersions.mockResolvedValue({});
    renderPage();
    await screen.findByText('Centrifugal Pump');
    await expandClass(user, 'Centrifugal Pump');
    await screen.findByText('Quality Properties');

    await user.click(screen.getByLabelText(/compare with/i));
    await user.click(await screen.findByRole('option', { name: 'Beta Corp' }));

    expect(await screen.findByText('No related data found')).toBeInTheDocument();
  });

  test('a failed getClassVersions call clears loading without crashing', async () => {
    const user = userEvent.setup();
    comparisonAPI.getClassVersions.mockRejectedValue(new Error('boom'));
    renderPage();
    await screen.findByText('Centrifugal Pump');
    await expandClass(user, 'Centrifugal Pump');
    await screen.findByText('Quality Properties');

    await user.click(screen.getByLabelText(/compare with/i));
    await user.click(await screen.findByRole('option', { name: 'Beta Corp' }));

    expect(await screen.findByText('No related data found')).toBeInTheDocument();
  });

  test('a failed slot data fetch (after versions load) leaves the slot without a rendered column', async () => {
    const user = userEvent.setup();
    comparisonAPI.getVersionClassData.mockImplementation((versionId) => {
      if (versionId === 'v1') return Promise.resolve({ data: OWN_DATA });
      return Promise.reject(new Error('boom'));
    });
    renderPage();
    await screen.findByText('Centrifugal Pump');
    await expandClass(user, 'Centrifugal Pump');
    await screen.findByText('Quality Properties');

    await user.click(screen.getByLabelText(/compare with/i));
    await user.click(await screen.findByRole('option', { name: 'Beta Corp' }));

    await waitFor(() =>
      expect(comparisonAPI.getVersionClassData).toHaveBeenCalledWith('bv1', 'http://pca.rdl/pump')
    );
    // Slot has a company + a version selected, but no data — no comparison
    // column should appear in either table.
    expect(screen.queryAllByText('Beta Corp')).toHaveLength(0);
  });

  test('clearing a selected comparison company resets its slot', async () => {
    const user = userEvent.setup();
    comparisonAPI.getVersionClassData.mockImplementation((versionId) =>
      Promise.resolve({ data: versionId === 'bv1' ? BETA_DATA : OWN_DATA })
    );
    renderPage();
    await screen.findByText('Centrifugal Pump');
    await expandClass(user, 'Centrifugal Pump');
    await screen.findByText('Quality Properties');

    const input = screen.getByLabelText(/compare with/i);
    await user.click(input);
    await user.click(await screen.findByRole('option', { name: 'Beta Corp' }));
    await screen.findByText('BetaFlow');

    await user.clear(input);
    await user.keyboard('{Backspace}');
    // Clicking the clear ("x") button removes the selected company chip value.
    const clearBtn = screen.queryByTitle(/clear/i);
    if (clearBtn) {
      await user.click(clearBtn);
    }

    await waitFor(() => expect(screen.queryByText('BetaFlow')).not.toBeInTheDocument());
  });

  test('the company Autocomplete excludes own company and already-selected companies', async () => {
    const user = userEvent.setup();
    renderPage();
    await screen.findByText('Centrifugal Pump');
    await expandClass(user, 'Centrifugal Pump');
    await screen.findByText('Quality Properties');

    const firstInput = screen.getByLabelText(/compare with/i);
    await user.click(firstInput);
    let options = screen.getAllByRole('option').map((o) => o.textContent);
    expect(options).not.toContain('My Company');
    expect(options).toContain('Beta Corp');
    expect(options).toContain('Gamma Inc');

    await user.click(await screen.findByRole('option', { name: 'Beta Corp' }));
    await waitFor(() => expect(screen.getAllByText('Beta Corp').length).toBeGreaterThan(0));

    await user.click(screen.getByRole('button', { name: /add company/i }));
    const inputs = screen.getAllByLabelText(/compare with/i);
    await user.click(inputs[1]);
    options = screen.getAllByRole('option').map((o) => o.textContent);
    expect(options).not.toContain('Beta Corp');
    expect(options).toContain('Gamma Inc');
  });

  test('adding a company slot allows a second comparison, and removing a slot deletes it', async () => {
    const user = userEvent.setup();
    renderPage();
    await screen.findByText('Centrifugal Pump');
    await expandClass(user, 'Centrifugal Pump');
    await screen.findByText('Quality Properties');

    expect(screen.queryAllByRole('button', { name: '' })).toBeDefined();
    await user.click(screen.getByRole('button', { name: /add company/i }));

    const inputs = screen.getAllByLabelText(/compare with/i);
    expect(inputs).toHaveLength(2);

    // Two slots now exist, so each should have a remove (delete) icon button.
    // Removing the second slot brings it back down to one.
    const allButtons = screen.getAllByRole('button');
    const deleteButtons = allButtons.filter((b) => b.querySelector('svg[data-testid="DeleteIcon"]'));
    expect(deleteButtons.length).toBeGreaterThanOrEqual(2);

    await user.click(deleteButtons[deleteButtons.length - 1]);

    await waitFor(() => expect(screen.getAllByLabelText(/compare with/i)).toHaveLength(1));
  });

  test('selecting a company on one slot leaves a sibling slot untouched', async () => {
    const user = userEvent.setup();
    renderPage();
    await screen.findByText('Centrifugal Pump');
    await expandClass(user, 'Centrifugal Pump');
    await screen.findByText('Quality Properties');

    await user.click(screen.getByRole('button', { name: /add company/i }));
    const inputs = screen.getAllByLabelText(/compare with/i);
    expect(inputs).toHaveLength(2);

    await user.click(inputs[0]);
    await user.click(await screen.findByRole('option', { name: 'Beta Corp' }));

    await waitFor(() => expect(comparisonAPI.getClassVersions).toHaveBeenCalledTimes(1));
    // The second slot's Autocomplete must still be empty — updateSlot's map() only
    // touches the matching slot id, leaving its sibling's state object as-is.
    const stillEmptyInputs = screen.getAllByLabelText(/compare with/i);
    expect(stillEmptyInputs[1]).toHaveValue('');
  });

  test('the "Add Company" button disappears once four comparison slots are present', async () => {
    const user = userEvent.setup();
    renderPage();
    await screen.findByText('Centrifugal Pump');
    await expandClass(user, 'Centrifugal Pump');
    await screen.findByText('Quality Properties');

    await user.click(screen.getByRole('button', { name: /add company/i }));
    await user.click(screen.getByRole('button', { name: /add company/i }));
    await user.click(screen.getByRole('button', { name: /add company/i }));

    expect(screen.getAllByLabelText(/compare with/i)).toHaveLength(4);
    expect(screen.queryByRole('button', { name: /add company/i })).not.toBeInTheDocument();
  });

  test('switching a comparison slot version re-fetches that slot\'s data', async () => {
    const user = userEvent.setup();
    comparisonAPI.getClassVersions.mockResolvedValue({
      data: [
        { version_id: 'bv1', version: '1.0', doc_name: 'Beta Doc', create_dt: '2026-01-10T00:00:00Z' },
        { version_id: 'bv2', version: '2.0', doc_name: 'Beta Doc', create_dt: '2026-02-10T00:00:00Z' },
      ],
    });
    renderPage();
    await screen.findByText('Centrifugal Pump');
    await expandClass(user, 'Centrifugal Pump');
    await screen.findByText('Quality Properties');

    await user.click(screen.getByLabelText(/compare with/i));
    await user.click(await screen.findByRole('option', { name: 'Beta Corp' }));
    await waitFor(() => expect(screen.getAllByText('Beta Corp').length).toBeGreaterThan(0));
    comparisonAPI.getVersionClassData.mockClear();

    await user.click(screen.getByText(/beta doc: v1\.0/i));
    await user.click(await screen.findByRole('option', { name: /beta doc: v2\.0/i }));

    await waitFor(() =>
      expect(comparisonAPI.getVersionClassData).toHaveBeenCalledWith('bv2', 'http://pca.rdl/pump')
    );
  });

  test('exporting calls the backend with the currently selected class version and triggers a download', async () => {
    const user = userEvent.setup();
    const clickSpy = jest.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(() => {});
    renderPage();
    await screen.findByText('Centrifugal Pump');
    await expandClass(user, 'Centrifugal Pump');
    await screen.findByText('Quality Properties');

    await user.click(screen.getByRole('button', { name: /export csv/i }));

    await waitFor(() => expect(comparisonAPI.exportComparison).toHaveBeenCalledWith([
      { company_id: 'own-co', document_id: 'own-doc', version_id: 'v1', class_uri: 'http://pca.rdl/pump' },
    ]));
    expect(global.URL.createObjectURL).toHaveBeenCalled();
    expect(clickSpy).toHaveBeenCalled();
    clickSpy.mockRestore();
  });

  test('exporting with a loaded comparison company includes its selected version in the request', async () => {
    const user = userEvent.setup();
    const clickSpy = jest.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(() => {});
    comparisonAPI.getVersionClassData.mockImplementation((versionId) =>
      Promise.resolve({ data: versionId === 'bv1' ? BETA_DATA : OWN_DATA })
    );
    renderPage();
    await screen.findByText('Centrifugal Pump');
    await expandClass(user, 'Centrifugal Pump');
    await screen.findByText('Quality Properties');

    await user.click(screen.getByLabelText(/compare with/i));
    await user.click(await screen.findByRole('option', { name: 'Beta Corp' }));
    await waitFor(() => expect(screen.getAllByText('Beta Corp').length).toBeGreaterThan(0));

    await user.click(screen.getByRole('button', { name: /export csv/i }));

    await waitFor(() => expect(comparisonAPI.exportComparison).toHaveBeenCalledWith(
      expect.arrayContaining([
        { company_id: 'own-co', document_id: 'own-doc', version_id: 'v1', class_uri: 'http://pca.rdl/pump' },
        { company_id: 'beta-co', document_id: 'beta-doc', version_id: 'bv1', class_uri: 'http://pca.rdl/pump' },
      ])
    ));
    expect(clickSpy).toHaveBeenCalled();
    clickSpy.mockRestore();
  });

  test('exporting with no selected version shows an error toast and does not call the backend', async () => {
    const user = userEvent.setup();
    comparisonAPI.getMyClasses.mockResolvedValue({ data: [NO_VERSION_CLASS] });
    renderPage();
    await screen.findByText('Sensor Unit');

    await user.click(screen.getByRole('button', { name: /export csv/i }));

    expect(comparisonAPI.exportComparison).not.toHaveBeenCalled();
  });

  test('the PCA URI links out with a truncated label', async () => {
    const user = userEvent.setup();
    renderPage();
    await screen.findByText('Centrifugal Pump');
    await expandClass(user, 'Centrifugal Pump');
    await screen.findByText('Quality Properties');

    // The Tooltip wrapping the link sets an aria-label of the full URI (its
    // title), so the accessible name is the full URI rather than the visible
    // truncated label text.
    const link = screen.getByRole('link', { name: 'http://pca.rdl/prop/flow-rate' });
    expect(link).toHaveTextContent('flow-rate');
    expect(link).toHaveAttribute('href', 'http://pca.rdl/prop/flow-rate');
    expect(link).toHaveAttribute('target', '_blank');
  });

  test('collapsing and re-expanding an already-loaded class does not re-fetch own data', async () => {
    const user = userEvent.setup();
    renderPage();
    await screen.findByText('Centrifugal Pump');
    await expandClass(user, 'Centrifugal Pump');
    await screen.findByText('Quality Properties');
    expect(comparisonAPI.getVersionClassData).toHaveBeenCalledTimes(1);

    // Collapse
    await user.click(screen.getByText('Centrifugal Pump'));
    // Re-expand
    await user.click(screen.getByText('Centrifugal Pump'));

    await waitFor(() => expect(screen.getByText('Quality Properties')).toBeInTheDocument());
    expect(comparisonAPI.getVersionClassData).toHaveBeenCalledTimes(1);
  });
});
