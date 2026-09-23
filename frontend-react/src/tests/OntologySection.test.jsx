import React from 'react';
import { render, screen, waitFor, act } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { OntologySection } from '../components/editor/OntologySection';
import { ontologyAPI } from '../api/client';

// jsdom doesn't implement scrollIntoView; the nested MappingTable calls it when a
// row is focused (focusedCell prop).
Element.prototype.scrollIntoView = jest.fn();

jest.mock('../api/client', () => ({
  ontologyAPI: {
    getClassMappings: jest.fn(),
  },
}));

// CascadingDropdowns is a heavy GraphDB-backed Autocomplete (its own ontology cache
// fetch) that isn't the target of this test file — stub it so we can drive
// onChangeState('pcaClass', ...) directly without wiring the ontology cache store.
// The stub's own label text is prefixed so it never collides with the section
// header's rendering of the same classLabel.
jest.mock('../components/editor/CascadingDropdowns', () => ({
  CascadingDropdowns: ({ pcaClass, setPcaClass, disabled }) => (
    <div data-testid="cascading-dropdowns">
      <span>Dropdown selection: {pcaClass?.classLabel || 'no class selected'}</span>
      <button disabled={disabled} onClick={() => setPcaClass({ classUri: 'http://x/NewClass', classLabel: 'New Class' })}>
        Pick Class
      </button>
    </div>
  ),
}));

const baseSection = {
  id: 'sec-1',
  pcaClass: { classUri: 'http://example.org/pca/Widget', classLabel: 'Widget' },
  qualities: [
    // pcaUri's last segment ('T001') is deliberately distinct from pcaName so the
    // read-only link text and the plain-text name cell don't collide in RTL queries.
    { id: 'q1', pcaName: 'Temperature', pcaUri: 'http://example.org/pca/T001', internalName: '', internalUri: '', internalUnit: '', dataType: '', selected: false },
  ],
  activities: [
    { id: 'a1', pcaName: 'Measure', pcaUri: 'http://example.org/pca/M001', internalName: '', internalUri: '', returnType: '', selected: false },
  ],
  errorCount: 0,
  warningCount: 0,
};

function makeProps(overrides = {}) {
  return {
    section: baseSection,
    expanded: true,
    onAccordionChange: jest.fn(),
    onChangeState: jest.fn(),
    onDelete: jest.fn(),
    dragHandleProps: { 'data-testid': 'drag-handle' },
    ...overrides,
  };
}

beforeEach(() => {
  jest.clearAllMocks();
  // Default: resolve with no data so the lazy-load effect doesn't error unexpectedly.
  ontologyAPI.getClassMappings.mockResolvedValue({ data: { qualities: [], activities: [] } });
});

afterEach(async () => {
  // The component's fetch chain ends in a trailing .finally() that can still be
  // pending a microtask after a test's own waitFor()s resolve. Flush it here,
  // before RTL's automatic unmount, so its state update never lands outside act().
  await act(async () => {});
});

describe('OntologySection', () => {
  test('renders the section label from pcaClass.classLabel', () => {
    render(<OntologySection {...makeProps()} />);
    expect(screen.getByText('Widget')).toBeInTheDocument();
  });

  test('falls back to classUri when classLabel is missing', () => {
    const section = { ...baseSection, pcaClass: { classUri: 'http://example.org/pca/NoLabel' } };
    render(<OntologySection {...makeProps({ section })} />);
    expect(screen.getByText('http://example.org/pca/NoLabel')).toBeInTheDocument();
  });

  test('falls back to "New Section" when there is no pcaClass at all', () => {
    const section = { ...baseSection, pcaClass: null, qualities: [], activities: [] };
    render(<OntologySection {...makeProps({ section })} />);
    expect(screen.getByText('New Section')).toBeInTheDocument();
  });

  test('renders the label directly when pcaClass is itself a string', () => {
    const section = { ...baseSection, pcaClass: 'RawClassString', qualities: [], activities: [] };
    render(<OntologySection {...makeProps({ section })} />);
    expect(screen.getByText('RawClassString')).toBeInTheDocument();
  });

  test('renders the drag handle with the supplied dragHandleProps', () => {
    render(<OntologySection {...makeProps()} />);
    expect(screen.getByTestId('drag-handle')).toBeInTheDocument();
  });

  test('renders without error when dragHandleProps is omitted (defaults to {})', () => {
    const { dragHandleProps, ...rest } = makeProps();
    render(<OntologySection {...rest} />);
    expect(screen.getByTestId('DragIndicatorIcon')).toBeInTheDocument();
  });

  test('shows error and warning chips when counts are present', () => {
    const section = { ...baseSection, errorCount: 2, warningCount: 1 };
    render(<OntologySection {...makeProps({ section })} />);
    expect(screen.getByText('2 ERROR')).toBeInTheDocument();
    expect(screen.getByText('1 WARNING')).toBeInTheDocument();
  });

  test('does not show chips when there are no errors or warnings', () => {
    render(<OntologySection {...makeProps()} />);
    expect(screen.queryByText(/ERROR/)).not.toBeInTheDocument();
    expect(screen.queryByText(/WARNING/)).not.toBeInTheDocument();
  });

  test('clicking the delete icon calls onDelete', async () => {
    const user = userEvent.setup();
    const onDelete = jest.fn();
    render(<OntologySection {...makeProps({ onDelete })} />);

    const deleteButton = screen.getByTestId('DeleteIcon').closest('button');
    expect(deleteButton).toBeTruthy();
    await user.click(deleteButton);

    expect(onDelete).toHaveBeenCalledTimes(1);
  });

  test('hides the delete button when readOnly', () => {
    render(<OntologySection {...makeProps({ readOnly: true })} />);
    expect(screen.queryByTestId('DeleteIcon')).not.toBeInTheDocument();
  });

  test('renders quality and activity property counts', () => {
    render(<OntologySection {...makeProps()} />);
    expect(screen.getByText('Quality Properties')).toBeInTheDocument();
    expect(screen.getByText('Activities')).toBeInTheDocument();
    // One badge for the 1 quality, one for the 1 activity.
    expect(screen.getAllByText('(1)')).toHaveLength(2);
  });

  test('renders without crashing when qualities/activities are undefined (not just empty arrays)', async () => {
    const user = userEvent.setup();
    const section = { ...baseSection, qualities: undefined, activities: undefined };
    render(<OntologySection {...makeProps({ section })} />);

    await user.click(screen.getByText('Quality Properties'));
    expect(await screen.findByText(/no quality properties found/i)).toBeInTheDocument();

    await user.click(screen.getByText('Activities'));
    expect(await screen.findByText(/no activity properties found/i)).toBeInTheDocument();
  });

  test('does not render a count badge when there are no qualities', () => {
    const section = { ...baseSection, qualities: [], activities: [] };
    render(<OntologySection {...makeProps({ section })} />);
    expect(screen.queryByText('(0)')).not.toBeInTheDocument();
  });

  test('expanding the quality sub-accordion reveals its MappingTable rows', async () => {
    const user = userEvent.setup();
    render(<OntologySection {...makeProps()} />);

    await user.click(screen.getByText('Quality Properties'));

    expect(await screen.findByText('Temperature')).toBeInTheDocument();
  });

  test('quality and activity sub-tables are mutually exclusive (accordion collapses the other)', async () => {
    const user = userEvent.setup();
    render(<OntologySection {...makeProps()} />);

    // quality open by default
    expect(await screen.findByText('Temperature')).toBeInTheDocument();

    await user.click(screen.getByText('Activities'));
    expect(await screen.findByText('Measure')).toBeInTheDocument();
    // MUI's Collapse keeps the other sub-accordion's content mounted (for its
    // exit transition) and just hides it, rather than unmounting it.
    expect(screen.getByText('Temperature')).not.toBeVisible();
  });

  test('editing a quality row propagates the change via onChangeState', async () => {
    const user = userEvent.setup();
    const onChangeState = jest.fn();
    render(<OntologySection {...makeProps({ onChangeState })} />);

    await screen.findByText('Temperature');
    const nameInput = screen.getAllByRole('textbox')[0];
    await user.type(nameInput, 'x');

    expect(onChangeState).toHaveBeenCalledWith('qualities', expect.any(Array));
    const updatedRows = onChangeState.mock.calls.find((c) => c[0] === 'qualities')[1];
    expect(updatedRows[0].internalName).toBe('x');
  });

  test('editing an activity row propagates the change via onChangeState', async () => {
    const user = userEvent.setup();
    const onChangeState = jest.fn();
    render(<OntologySection {...makeProps({ onChangeState })} />);

    await user.click(screen.getByText('Activities'));
    await screen.findByText('Measure');
    const nameInput = screen.getAllByRole('textbox')[0];
    await user.type(nameInput, 'y');

    expect(onChangeState).toHaveBeenCalledWith('activities', expect.any(Array));
    const updatedRows = onChangeState.mock.calls.find((c) => c[0] === 'activities')[1];
    expect(updatedRows[0].internalName).toBe('y');
  });

  test('picking a new class via CascadingDropdowns calls onChangeState with pcaClass', async () => {
    const user = userEvent.setup();
    const onChangeState = jest.fn();
    render(<OntologySection {...makeProps({ onChangeState })} />);

    await user.click(screen.getByRole('button', { name: /pick class/i }));

    expect(onChangeState).toHaveBeenCalledWith('pcaClass', { classUri: 'http://x/NewClass', classLabel: 'New Class' });
  });

  test('disables CascadingDropdowns when readOnly', () => {
    render(<OntologySection {...makeProps({ readOnly: true })} />);
    expect(screen.getByRole('button', { name: /pick class/i })).toBeDisabled();
  });

  test('passes selection state and propagates quality selection changes upward', async () => {
    const user = userEvent.setup();
    const onQualitySelectionChange = jest.fn();
    render(
      <OntologySection
        {...makeProps({
          onQualitySelectionChange,
          selectedQualityIds: new Set(),
        })}
      />
    );

    await screen.findByText('Temperature');
    const checkboxes = screen.getAllByRole('checkbox');
    // First checkbox is select-all for the quality table.
    await user.click(checkboxes[0]);

    expect(onQualitySelectionChange).toHaveBeenCalledWith(new Set(['q1']));
  });

  test('propagates activity selection changes upward', async () => {
    const user = userEvent.setup();
    const onActivitySelectionChange = jest.fn();
    render(
      <OntologySection
        {...makeProps({
          onActivitySelectionChange,
          selectedActivityIds: new Set(),
        })}
      />
    );

    await user.click(screen.getByText('Activities'));
    await screen.findByText('Measure');
    const checkboxes = screen.getAllByRole('checkbox');
    await user.click(checkboxes[0]);

    expect(onActivitySelectionChange).toHaveBeenCalledWith(new Set(['a1']));
  });

  test('opens the quality table when focusedCell targets a quality row', async () => {
    const focusedCell = { sectionId: 'sec-1', rowType: 'quality', rowId: 'q1', field: 'pcaName' };
    render(<OntologySection {...makeProps({ focusedCell })} />);

    expect(await screen.findByText('Temperature')).toBeInTheDocument();
  });

  test('opens the activity table when focusedCell targets an activity row', async () => {
    const focusedCell = { sectionId: 'sec-1', rowType: 'activity', rowId: 'a1', field: 'pcaName' };
    render(<OntologySection {...makeProps({ focusedCell })} />);

    expect(await screen.findByText('Measure')).toBeInTheDocument();
    // Quality Properties starts open by default and only switches closed after the
    // focusedCell effect runs, so give the Collapse transition a moment to settle.
    await waitFor(() => expect(screen.getByText('Temperature')).not.toBeVisible());
  });

  test('calling the accordion onChange handler invokes onAccordionChange', async () => {
    const user = userEvent.setup();
    const onAccordionChange = jest.fn();
    render(<OntologySection {...makeProps({ onAccordionChange, expanded: false })} />);

    await user.click(screen.getByText('Widget'));

    expect(onAccordionChange).toHaveBeenCalled();
  });

  describe('lazy-loading from GraphDB on first expansion', () => {
    test('when expanded with an empty section (no qualities/activities), fetches class mappings and calls onSectionLoaded', async () => {
      ontologyAPI.getClassMappings.mockResolvedValue({
        data: {
          qualities: [{ quality: 'http://example.org/pca/Temperature', label: 'Temperature', symbol: 'T', uom: '', uomLabel: '', uomSymbol: '' }],
          activities: [],
        },
      });
      const onSectionLoaded = jest.fn();
      const section = { ...baseSection, qualities: [], activities: [] };

      // onSectionLoaded (the lazy-load path) is only taken when apiMappings is
      // non-null — an empty-but-present object still selects that path, matching
      // how DocumentWorkspace passes `apiMappings[classUri] || null`.
      render(
        <OntologySection
          {...makeProps({ section, expanded: true, onSectionLoaded, apiMappings: { qualities: [], activities: [] } })}
        />
      );

      await waitFor(() => expect(ontologyAPI.getClassMappings).toHaveBeenCalledWith('http://example.org/pca/Widget'));
      await waitFor(() => expect(onSectionLoaded).toHaveBeenCalled());
      const [sectionId, classUri, qualities] = onSectionLoaded.mock.calls[0];
      expect(sectionId).toBe('sec-1');
      expect(classUri).toBe('http://example.org/pca/Widget');
      expect(qualities[0].pcaName).toBe('Temperature');
    });

    test('does not fetch when the section already has quality/activity data', () => {
      render(<OntologySection {...makeProps({ expanded: true, onSectionLoaded: jest.fn() })} />);
      expect(ontologyAPI.getClassMappings).not.toHaveBeenCalled();
    });

    test('does not fetch when collapsed', () => {
      const section = { ...baseSection, qualities: [], activities: [] };
      render(<OntologySection {...makeProps({ section, expanded: false, onSectionLoaded: jest.fn() })} />);
      expect(ontologyAPI.getClassMappings).not.toHaveBeenCalled();
    });

    test('does not re-fetch on a collapse/re-expand once already loaded (hasLoadedRef guard)', async () => {
      ontologyAPI.getClassMappings.mockResolvedValue({ data: { qualities: [], activities: [] } });
      const section = { ...baseSection, qualities: [], activities: [] };
      const { rerender } = render(
        <OntologySection {...makeProps({ section, expanded: true, onSectionLoaded: jest.fn() })} />
      );
      await waitFor(() => expect(ontologyAPI.getClassMappings).toHaveBeenCalledTimes(1));

      rerender(<OntologySection {...makeProps({ section, expanded: false, onSectionLoaded: jest.fn() })} />);
      rerender(<OntologySection {...makeProps({ section, expanded: true, onSectionLoaded: jest.fn() })} />);

      expect(ontologyAPI.getClassMappings).toHaveBeenCalledTimes(1);
    });

    test('does not start a second fetch while one is already in flight (isLoadingRef guard)', async () => {
      let resolveFetch;
      ontologyAPI.getClassMappings.mockImplementation(
        () => new Promise((resolve) => { resolveFetch = resolve; })
      );
      const section = { ...baseSection, qualities: [], activities: [] };
      const { rerender } = render(
        <OntologySection {...makeProps({ section, expanded: true, onSectionLoaded: jest.fn() })} />
      );
      await waitFor(() => expect(ontologyAPI.getClassMappings).toHaveBeenCalledTimes(1));

      // Collapse then re-expand while the first fetch is still pending.
      rerender(<OntologySection {...makeProps({ section, expanded: false, onSectionLoaded: jest.fn() })} />);
      rerender(<OntologySection {...makeProps({ section, expanded: true, onSectionLoaded: jest.fn() })} />);

      expect(ontologyAPI.getClassMappings).toHaveBeenCalledTimes(1);
      resolveFetch({ data: { qualities: [], activities: [] } });
      await waitFor(() => {});
    });

    test('handles an API response missing the qualities/activities keys entirely', async () => {
      ontologyAPI.getClassMappings.mockResolvedValue({ data: {} });
      const onSectionLoaded = jest.fn();
      const section = { ...baseSection, qualities: [], activities: [] };

      render(
        <OntologySection
          {...makeProps({ section, expanded: true, onSectionLoaded, apiMappings: { qualities: [], activities: [] } })}
        />
      );

      await waitFor(() => expect(onSectionLoaded).toHaveBeenCalled());
      const [, , qualities, activities] = onSectionLoaded.mock.calls[0];
      expect(qualities).toEqual([]);
      expect(activities).toEqual([]);
    });

    test('falls back to safe defaults for API items missing label/uri/symbol/uom fields', async () => {
      ontologyAPI.getClassMappings.mockResolvedValue({
        data: {
          qualities: [{}], // no quality/label/symbol/uom/uomLabel/uomSymbol at all
          activities: [{}], // no activity/label at all
        },
      });
      const onSectionLoaded = jest.fn();
      const section = { ...baseSection, qualities: [], activities: [] };

      render(
        <OntologySection
          {...makeProps({ section, expanded: true, onSectionLoaded, apiMappings: { qualities: [], activities: [] } })}
        />
      );

      await waitFor(() => expect(onSectionLoaded).toHaveBeenCalled());
      const [, , qualities, activities] = onSectionLoaded.mock.calls[0];
      expect(qualities[0]).toMatchObject({ id: 'q-0', pcaName: '', pcaUri: '' });
      expect(activities[0]).toMatchObject({ id: 'a-0', pcaName: '', pcaUri: '' });
    });

    test('treats an apiMappings object missing qualities/activities arrays as empty (no crash)', async () => {
      ontologyAPI.getClassMappings.mockResolvedValue({
        data: { qualities: [{ quality: 'http://x/Q', label: 'Q' }], activities: [] },
      });
      const onSectionLoaded = jest.fn();
      const section = { ...baseSection, qualities: [], activities: [] };

      render(
        <OntologySection
          {...makeProps({ section, expanded: true, onSectionLoaded, apiMappings: {} })}
        />
      );

      await waitFor(() => expect(onSectionLoaded).toHaveBeenCalled());
      const [, , qualities] = onSectionLoaded.mock.calls[0];
      expect(qualities[0].selected).toBe(false);
    });

    test('custom appended rows fall back to empty strings for missing internal fields', async () => {
      ontologyAPI.getClassMappings.mockResolvedValue({ data: { qualities: [], activities: [] } });
      const onSectionLoaded = jest.fn();
      const section = { ...baseSection, qualities: [], activities: [] };
      const apiMappings = {
        qualities: [{ pcaUri: '' }], // custom quality with no internal* fields, no selected flag at all
        activities: [{ pcaUri: '' }], // custom activity with no internal* fields, no selected flag at all
      };

      render(
        <OntologySection
          {...makeProps({ section, expanded: true, onSectionLoaded, apiMappings })}
        />
      );

      await waitFor(() => expect(onSectionLoaded).toHaveBeenCalled());
      const [, , qualities, activities] = onSectionLoaded.mock.calls[0];
      expect(qualities[0]).toMatchObject({ internalName: '', internalUri: '', internalUnit: '', dataType: '', selected: false });
      expect(activities[0]).toMatchObject({ internalName: '', internalUri: '', returnType: '', selected: false });
    });

    test('pre-populates internal fields from apiMappings and carries through its selected flag', async () => {
      ontologyAPI.getClassMappings.mockResolvedValue({
        data: {
          qualities: [{ quality: 'http://example.org/pca/Temperature', label: 'Temperature' }],
          activities: [],
        },
      });
      const onSectionLoaded = jest.fn();
      const section = { ...baseSection, qualities: [], activities: [] };
      const apiMappings = {
        qualities: [{ pcaUri: 'http://example.org/pca/Temperature', internalName: 'preloaded_name', internalUri: 'u', internalUnit: 'C', dataType: 'float', selected: true }],
        activities: [],
      };

      render(
        <OntologySection
          {...makeProps({ section, expanded: true, onSectionLoaded, apiMappings })}
        />
      );

      await waitFor(() => expect(onSectionLoaded).toHaveBeenCalled());
      const [, , qualities] = onSectionLoaded.mock.calls[0];
      expect(qualities[0].internalName).toBe('preloaded_name');
      expect(qualities[0].selected).toBe(true);
    });

    test('pre-populates activity internal fields from apiMappings', async () => {
      ontologyAPI.getClassMappings.mockResolvedValue({
        data: {
          qualities: [],
          activities: [{ activity: 'http://example.org/pca/Measure', label: 'Measure' }],
        },
      });
      const onSectionLoaded = jest.fn();
      const section = { ...baseSection, qualities: [], activities: [] };
      const apiMappings = {
        qualities: [],
        activities: [{ pcaUri: 'http://example.org/pca/Measure', internalName: 'measure_impl', internalUri: 'u', returnType: 'float', selected: true }],
      };

      render(
        <OntologySection
          {...makeProps({ section, expanded: true, onSectionLoaded, apiMappings })}
        />
      );

      await waitFor(() => expect(onSectionLoaded).toHaveBeenCalled());
      const [, , , activities] = onSectionLoaded.mock.calls[0];
      expect(activities[0].internalName).toBe('measure_impl');
      expect(activities[0].selected).toBe(true);
    });

    test('a row present in apiMappings with selected true is marked selected even with a blank internalName (was checked but not yet named)', async () => {
      ontologyAPI.getClassMappings.mockResolvedValue({
        data: {
          qualities: [
            { quality: 'http://example.org/pca/Temperature', label: 'Temperature' },
            { quality: 'http://example.org/pca/Untouched', label: 'Untouched' },
          ],
          activities: [{ activity: 'http://example.org/pca/Measure', label: 'Measure' }],
        },
      });
      const onSectionLoaded = jest.fn();
      const section = { ...baseSection, qualities: [], activities: [] };
      // Selected on last save but internalName was left blank — the row still carries
      // selected: true (computed upstream from its presence in Mapped_Data), unlike
      // the never-selected "Untouched" quality which has no apiMappings entry at all.
      const apiMappings = {
        qualities: [{ pcaUri: 'http://example.org/pca/Temperature', internalName: '', internalUri: '', internalUnit: '', dataType: '', selected: true }],
        activities: [{ pcaUri: 'http://example.org/pca/Measure', internalName: '', internalUri: '', returnType: '', selected: true }],
      };

      render(
        <OntologySection
          {...makeProps({ section, expanded: true, onSectionLoaded, apiMappings })}
        />
      );

      await waitFor(() => expect(onSectionLoaded).toHaveBeenCalled());
      const [, , qualities, activities] = onSectionLoaded.mock.calls[0];
      const temperature = qualities.find((q) => q.pcaName === 'Temperature');
      const untouched = qualities.find((q) => q.pcaName === 'Untouched');
      expect(temperature.internalName).toBe('');
      expect(temperature.selected).toBe(true);
      expect(untouched.selected).toBe(false);
      expect(activities[0].selected).toBe(true);
    });

    test('a custom row carries through selected true even with no internalName', async () => {
      ontologyAPI.getClassMappings.mockResolvedValue({ data: { qualities: [], activities: [] } });
      const onSectionLoaded = jest.fn();
      const section = { ...baseSection, qualities: [], activities: [] };
      const apiMappings = {
        qualities: [{ pcaUri: '', internalName: '', internalUri: 'http://company.example.org/x', internalUnit: '', dataType: '', selected: true }],
        activities: [{ pcaUri: '', internalName: '', internalUri: '', returnType: 'bool', selected: true }],
      };

      render(
        <OntologySection
          {...makeProps({ section, expanded: true, onSectionLoaded, apiMappings })}
        />
      );

      await waitFor(() => expect(onSectionLoaded).toHaveBeenCalled());
      const [, , qualities, activities] = onSectionLoaded.mock.calls[0];
      expect(qualities[0]).toMatchObject({ internalName: '', internalUri: 'http://company.example.org/x', selected: true });
      expect(activities[0]).toMatchObject({ internalName: '', returnType: 'bool', selected: true });
    });

    test('appends custom quality/activity rows (empty pcaUri) from apiMappings after the loaded ones', async () => {
      ontologyAPI.getClassMappings.mockResolvedValue({
        data: { qualities: [], activities: [] },
      });
      const onSectionLoaded = jest.fn();
      const section = { ...baseSection, qualities: [], activities: [] };
      const apiMappings = {
        qualities: [{ pcaUri: '', internalName: 'custom_q_name', internalUri: 'u', internalUnit: 'C', dataType: 'float', selected: true }],
        activities: [{ pcaUri: '', internalName: 'custom_a_name', internalUri: 'u', returnType: 'int', selected: true }],
      };

      render(
        <OntologySection
          {...makeProps({ section, expanded: true, onSectionLoaded, apiMappings })}
        />
      );

      await waitFor(() => expect(onSectionLoaded).toHaveBeenCalled());
      const [, , qualities, activities] = onSectionLoaded.mock.calls[0];
      expect(qualities).toHaveLength(1);
      expect(qualities[0]).toMatchObject({ id: 'custom-q-0', pcaName: '-', internalName: 'custom_q_name' });
      expect(activities).toHaveLength(1);
      expect(activities[0]).toMatchObject({ id: 'custom-a-0', pcaName: '-', internalName: 'custom_a_name' });
    });

    test('logs an error and stops the loading indicator when the GraphDB fetch fails', async () => {
      const consoleErrorSpy = jest.spyOn(console, 'error').mockImplementation(() => {});
      ontologyAPI.getClassMappings.mockRejectedValue(new Error('network down'));
      const section = { ...baseSection, qualities: [], activities: [] };

      render(<OntologySection {...makeProps({ section, expanded: true, onSectionLoaded: jest.fn() })} />);

      await waitFor(() =>
        expect(consoleErrorSpy).toHaveBeenCalledWith('Failed to load class mappings', expect.any(Error))
      );
      consoleErrorSpy.mockRestore();
    });

    test('in read-only mode, only mapped rows are kept after lazy-load', async () => {
      ontologyAPI.getClassMappings.mockResolvedValue({
        data: {
          qualities: [
            { quality: 'http://example.org/pca/Temperature', label: 'Temperature' },
            { quality: 'http://example.org/pca/Unmapped', label: 'Unmapped' },
          ],
          activities: [],
        },
      });
      const onSectionLoaded = jest.fn();
      const section = { ...baseSection, qualities: [], activities: [] };
      const apiMappings = {
        qualities: [{ pcaUri: 'http://example.org/pca/Temperature', internalName: 'mapped_name', selected: true }],
        activities: [],
      };

      render(
        <OntologySection
          {...makeProps({ section, expanded: true, onSectionLoaded, apiMappings, readOnly: true })}
        />
      );

      await waitFor(() => expect(onSectionLoaded).toHaveBeenCalled());
      const [, , qualities] = onSectionLoaded.mock.calls[0];
      expect(qualities).toHaveLength(1);
      expect(qualities[0].pcaName).toBe('Temperature');
    });
  });

  describe('reacting to class changes after initial mount', () => {
    test('changing pcaClass to a new class triggers a fresh GraphDB load via onChangeState', async () => {
      ontologyAPI.getClassMappings.mockResolvedValue({
        data: { qualities: [{ quality: 'http://x/Q', label: 'Q' }], activities: [] },
      });
      const onChangeState = jest.fn();
      const section = { ...baseSection, qualities: [], activities: [] };
      const { rerender } = render(
        <OntologySection {...makeProps({ section, onChangeState, expanded: false })} />
      );

      const changedSection = {
        ...section,
        pcaClass: { classUri: 'http://example.org/pca/Other', classLabel: 'Other' },
      };
      rerender(
        <OntologySection {...makeProps({ section: changedSection, onChangeState, expanded: false })} />
      );

      await waitFor(() => expect(ontologyAPI.getClassMappings).toHaveBeenCalledWith('http://example.org/pca/Other'));
      await waitFor(() =>
        expect(onChangeState).toHaveBeenCalledWith('qualities', expect.any(Array))
      );
    });

    test('clearing pcaClass resets qualities and activities to empty arrays', async () => {
      const onChangeState = jest.fn();
      const { rerender } = render(
        <OntologySection {...makeProps({ onChangeState, expanded: false })} />
      );

      const clearedSection = { ...baseSection, pcaClass: null };
      rerender(<OntologySection {...makeProps({ section: clearedSection, onChangeState, expanded: false })} />);

      await waitFor(() => expect(onChangeState).toHaveBeenCalledWith('qualities', []));
      expect(onChangeState).toHaveBeenCalledWith('activities', []);
    });
  });
});
