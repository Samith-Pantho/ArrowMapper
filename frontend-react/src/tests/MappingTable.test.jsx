import React from 'react';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MappingTable } from '../components/editor/MappingTable';

// jsdom doesn't implement scrollIntoView; MappingTable calls it when a row is focused.
Element.prototype.scrollIntoView = jest.fn();

const qualityRows = [
  {
    id: 'q1',
    pcaName: 'Temperature',
    // Deliberately distinct from pcaName's last URI segment so link text and
    // cell text don't collide in RTL queries (extractId() takes the last segment).
    pcaUri: 'http://example.org/pca/T001',
    symbol: 'T',
    uom: 'http://example.org/uom/Celsius',
    uomLabel: 'degree Celsius',
    uomSymbol: '°C',
    internalName: 'temp_internal',
    internalUri: 'http://internal/temp',
    internalUnit: 'C',
    dataType: 'float',
    isMapped: true,
  },
  {
    id: 'q2',
    pcaName: 'Pressure',
    pcaUri: '',
    symbol: '',
    uom: '',
    uomLabel: '',
    uomSymbol: '',
    internalName: '',
    internalUri: '',
    internalUnit: '',
    dataType: '',
    isMapped: false,
  },
];

const activityRows = [
  {
    id: 'a1',
    pcaName: 'Measure',
    pcaUri: 'http://example.org/pca/M001',
    internalName: 'measure_internal',
    internalUri: 'http://internal/measure',
    returnType: 'float',
    isMapped: true,
  },
  {
    id: 'a2',
    pcaName: 'Calibrate',
    pcaUri: '',
    internalName: '',
    internalUri: '',
    returnType: '',
    isMapped: false,
  },
];

describe('MappingTable', () => {
  describe('loading and empty states', () => {
    test('shows a loading indicator when loading is true', () => {
      render(<MappingTable type="quality" rows={[]} loading onRowsChange={jest.fn()} />);
      expect(screen.getByText(/loading/i)).toBeInTheDocument();
    });

    test('shows an empty-state message for quality rows with an add-custom-row button', () => {
      render(<MappingTable type="quality" rows={[]} onRowsChange={jest.fn()} />);
      expect(screen.getByText(/no quality properties found/i)).toBeInTheDocument();
      expect(screen.getByRole('button', { name: /add custom row/i })).toBeInTheDocument();
    });

    test('shows an empty-state message for activity rows', () => {
      render(<MappingTable type="activity" rows={[]} onRowsChange={jest.fn()} />);
      expect(screen.getByText(/no activity properties found/i)).toBeInTheDocument();
    });

    test('hides the add-custom-row button in the empty state when readOnly', () => {
      render(<MappingTable type="quality" rows={[]} onRowsChange={jest.fn()} readOnly />);
      expect(screen.queryByRole('button', { name: /add custom row/i })).not.toBeInTheDocument();
    });

    test('clicking add-custom-row in the empty state appends a blank quality row', async () => {
      const user = userEvent.setup();
      const onRowsChange = jest.fn();
      render(<MappingTable type="quality" rows={[]} onRowsChange={onRowsChange} />);

      await user.click(screen.getByRole('button', { name: /add custom row/i }));

      expect(onRowsChange).toHaveBeenCalledTimes(1);
      const newRows = onRowsChange.mock.calls[0][0];
      expect(newRows).toHaveLength(1);
      expect(newRows[0]).toMatchObject({ pcaName: '', symbol: '', uom: '', dataType: '' });
    });

    test('renders with only the required "type" prop, falling back to all other defaults', () => {
      // No rows/loading/selectedIds/etc supplied — exercises the component's own
      // default parameter values rather than test-supplied ones.
      render(<MappingTable type="quality" />);
      expect(screen.getByText(/no quality properties found/i)).toBeInTheDocument();
    });
  });

  describe('quality table rendering', () => {
    test('renders column headers grouped under PCA RDL and Internal', () => {
      render(<MappingTable type="quality" rows={qualityRows} onRowsChange={jest.fn()} />);
      expect(screen.getByText('PCA RDL')).toBeInTheDocument();
      expect(screen.getByText('Internal')).toBeInTheDocument();
      // "Unit" appears twice: once under PCA RDL, once under Internal.
      expect(screen.getAllByText('Unit')).toHaveLength(2);
      expect(screen.getByText('Unit Details')).toBeInTheDocument();
      expect(screen.getByText('Unit URI')).toBeInTheDocument();
      expect(screen.getByText('Data Type')).toBeInTheDocument();
    });

    test('renders read-only PCA cells with name, symbol and a link for the URI', () => {
      render(<MappingTable type="quality" rows={qualityRows} onRowsChange={jest.fn()} />);
      expect(screen.getByText('Temperature')).toBeInTheDocument();
      expect(screen.getByText('T')).toBeInTheDocument();
      const pcaLink = screen.getByRole('link', { name: 'T001' });
      expect(pcaLink).toHaveAttribute('href', 'http://example.org/pca/T001');
      const uomLink = screen.getByRole('link', { name: 'Celsius' });
      expect(uomLink).toHaveAttribute('href', 'http://example.org/uom/Celsius');
    });

    test('renders an em dash placeholder for empty PCA fields', () => {
      render(<MappingTable type="quality" rows={[qualityRows[1]]} onRowsChange={jest.fn()} />);
      // pcaUri, symbol, uomSymbol, uomLabel, uom all empty -> multiple dashes
      const dashes = screen.getAllByText('—');
      expect(dashes.length).toBeGreaterThan(0);
    });

    test('renders an em dash when pcaName itself is empty', () => {
      const row = { ...qualityRows[1], pcaName: '' };
      render(<MappingTable type="quality" rows={[row]} onRowsChange={jest.fn()} />);
      expect(screen.getAllByText('—').length).toBeGreaterThan(0);
    });

    test('editing one row does not change the sibling row (ternary false branch)', async () => {
      const user = userEvent.setup();
      const onRowsChange = jest.fn();
      render(<MappingTable type="quality" rows={qualityRows} onRowsChange={onRowsChange} />);

      // qualityRows has two rows; type into row q2's (the second row's) internal name.
      const inputs = screen.getAllByRole('textbox');
      // Row 1 (q1) has 3 pre-filled inputs (name/uri/unit) before row 2's start.
      await user.type(inputs[3], 'z');

      const lastCallRows = onRowsChange.mock.calls[onRowsChange.mock.calls.length - 1][0];
      expect(lastCallRows[0]).toEqual(qualityRows[0]); // untouched sibling row
      expect(lastCallRows[1].internalName).toBe('z');
    });

    test('editable internal cells render text fields seeded with row values', () => {
      render(<MappingTable type="quality" rows={qualityRows} onRowsChange={jest.fn()} />);
      expect(screen.getByDisplayValue('temp_internal')).toBeInTheDocument();
      expect(screen.getByDisplayValue('http://internal/temp')).toBeInTheDocument();
      expect(screen.getByDisplayValue('C')).toBeInTheDocument();
    });

    test('typing into the internal name field calls onRowsChange with the updated row', async () => {
      const user = userEvent.setup();
      const onRowsChange = jest.fn();
      render(<MappingTable type="quality" rows={[qualityRows[1]]} onRowsChange={onRowsChange} />);

      // Multiple blank textboxes exist (internalName, internalUri, internalUnit); the
      // first one in DOM order is internalName.
      const inputs = screen.getAllByRole('textbox');
      await user.type(inputs[0], 'x');

      expect(onRowsChange).toHaveBeenCalled();
      const lastCallRows = onRowsChange.mock.calls[onRowsChange.mock.calls.length - 1][0];
      expect(lastCallRows[0].id).toBe('q2');
    });

    test('typing into the internal URI field calls onRowsChange with the updated row', async () => {
      const user = userEvent.setup();
      const onRowsChange = jest.fn();
      render(<MappingTable type="quality" rows={[qualityRows[1]]} onRowsChange={onRowsChange} />);

      const inputs = screen.getAllByRole('textbox');
      await user.type(inputs[1], 'u'); // internalUri is the second editable text field

      const lastCallRows = onRowsChange.mock.calls[onRowsChange.mock.calls.length - 1][0];
      expect(lastCallRows[0].internalUri).toBe('u');
    });

    test('typing into the internal unit field calls onRowsChange with the updated row', async () => {
      const user = userEvent.setup();
      const onRowsChange = jest.fn();
      render(<MappingTable type="quality" rows={[qualityRows[1]]} onRowsChange={onRowsChange} />);

      const inputs = screen.getAllByRole('textbox');
      await user.type(inputs[2], 'c'); // internalUnit is the third editable text field

      const lastCallRows = onRowsChange.mock.calls[onRowsChange.mock.calls.length - 1][0];
      expect(lastCallRows[0].internalUnit).toBe('c');
    });

    test('changing the data type select calls onRowsChange with the new value', async () => {
      const user = userEvent.setup();
      const onRowsChange = jest.fn();
      render(<MappingTable type="quality" rows={[qualityRows[1]]} onRowsChange={onRowsChange} />);

      await user.click(screen.getByText('— select —'));
      const option = await screen.findByRole('option', { name: 'integer' });
      await user.click(option);

      expect(onRowsChange).toHaveBeenCalled();
      const lastCallRows = onRowsChange.mock.calls[onRowsChange.mock.calls.length - 1][0];
      expect(lastCallRows[0].dataType).toBe('integer');
    });

    test('read-only mode renders internal values as plain text, not inputs', () => {
      render(<MappingTable type="quality" rows={qualityRows} onRowsChange={jest.fn()} readOnly />);
      expect(screen.queryByRole('textbox')).not.toBeInTheDocument();
      expect(screen.getByText('temp_internal')).toBeInTheDocument();
      expect(screen.getByText('float')).toBeInTheDocument();
    });

    test('read-only mode shows an em dash for missing internal values', () => {
      render(<MappingTable type="quality" rows={[qualityRows[1]]} onRowsChange={jest.fn()} readOnly />);
      const dashes = screen.getAllByText('—');
      expect(dashes.length).toBeGreaterThan(0);
    });

    test('read-only mode hides the selection checkboxes', () => {
      render(<MappingTable type="quality" rows={qualityRows} onRowsChange={jest.fn()} readOnly />);
      expect(screen.queryByRole('checkbox')).not.toBeInTheDocument();
    });

    test('read-only mode hides the add-custom-row button below the table', () => {
      render(<MappingTable type="quality" rows={qualityRows} onRowsChange={jest.fn()} readOnly />);
      expect(screen.queryByRole('button', { name: /add custom row/i })).not.toBeInTheDocument();
    });
  });

  describe('activity table rendering', () => {
    test('renders an em dash when an activity pcaName is empty', () => {
      const row = { ...activityRows[1], pcaName: '' };
      render(<MappingTable type="activity" rows={[row]} onRowsChange={jest.fn()} />);
      expect(screen.getAllByText('—').length).toBeGreaterThan(0);
    });

    test('renders activity-specific columns', () => {
      render(<MappingTable type="activity" rows={activityRows} onRowsChange={jest.fn()} />);
      expect(screen.getByText('Return Type')).toBeInTheDocument();
      expect(screen.queryByText('Unit')).not.toBeInTheDocument();
    });

    test('renders read-only PCA link and editable internal fields', () => {
      render(<MappingTable type="activity" rows={activityRows} onRowsChange={jest.fn()} />);
      const link = screen.getByRole('link', { name: 'M001' });
      expect(link).toHaveAttribute('href', 'http://example.org/pca/M001');
      expect(screen.getByDisplayValue('measure_internal')).toBeInTheDocument();
      expect(screen.getByDisplayValue('float')).toBeInTheDocument();
    });

    test('typing into the return type field calls onRowsChange', async () => {
      const user = userEvent.setup();
      const onRowsChange = jest.fn();
      render(<MappingTable type="activity" rows={[activityRows[1]]} onRowsChange={onRowsChange} />);

      const inputs = screen.getAllByRole('textbox');
      const returnTypeInput = inputs[inputs.length - 1];
      // Row values are controlled by the (unchanged) prop, so each keystroke's
      // onChange sees only that single new character — type one char at a time.
      await user.type(returnTypeInput, 'i');

      expect(onRowsChange).toHaveBeenCalled();
      const lastCallRows = onRowsChange.mock.calls[onRowsChange.mock.calls.length - 1][0];
      expect(lastCallRows[0].returnType).toBe('i');
    });

    test('typing into the internal URI field calls onRowsChange', async () => {
      const user = userEvent.setup();
      const onRowsChange = jest.fn();
      render(<MappingTable type="activity" rows={[activityRows[1]]} onRowsChange={onRowsChange} />);

      const inputs = screen.getAllByRole('textbox');
      await user.type(inputs[1], 'u'); // internalUri is the second editable text field

      const lastCallRows = onRowsChange.mock.calls[onRowsChange.mock.calls.length - 1][0];
      expect(lastCallRows[0].internalUri).toBe('u');
    });

    test('read-only mode renders return type as plain text', () => {
      render(<MappingTable type="activity" rows={activityRows} onRowsChange={jest.fn()} readOnly />);
      expect(screen.getByText('float')).toBeInTheDocument();
      expect(screen.queryByRole('textbox')).not.toBeInTheDocument();
    });

    test('clicking add-custom-row below the table appends a blank activity row', async () => {
      const user = userEvent.setup();
      const onRowsChange = jest.fn();
      render(<MappingTable type="activity" rows={activityRows} onRowsChange={onRowsChange} />);

      await user.click(screen.getByRole('button', { name: /add custom row/i }));

      const newRows = onRowsChange.mock.calls[0][0];
      expect(newRows).toHaveLength(3);
      expect(newRows[2]).toMatchObject({ pcaName: '', internalName: '', returnType: '' });
    });
  });

  describe('selection', () => {
    test('renders a select-all checkbox unchecked when nothing is selected', () => {
      render(<MappingTable type="quality" rows={qualityRows} onRowsChange={jest.fn()} />);
      const checkboxes = screen.getAllByRole('checkbox');
      expect(checkboxes[0]).not.toBeChecked();
    });

    test('select-all checkbox is checked when every row is selected', () => {
      const selectedIds = new Set(qualityRows.map((r) => r.id));
      render(
        <MappingTable type="quality" rows={qualityRows} onRowsChange={jest.fn()} selectedIds={selectedIds} />
      );
      const checkboxes = screen.getAllByRole('checkbox');
      expect(checkboxes[0]).toBeChecked();
    });

    test('select-all checkbox is indeterminate when some rows are selected', () => {
      const selectedIds = new Set([qualityRows[0].id]);
      render(
        <MappingTable type="quality" rows={qualityRows} onRowsChange={jest.fn()} selectedIds={selectedIds} />
      );
      const checkboxes = screen.getAllByRole('checkbox');
      expect(checkboxes[0]).toHaveAttribute('data-indeterminate', 'true');
    });

    test('clicking select-all with none selected selects every row id', async () => {
      const user = userEvent.setup();
      const onSelectionChange = jest.fn();
      render(
        <MappingTable
          type="quality"
          rows={qualityRows}
          onRowsChange={jest.fn()}
          onSelectionChange={onSelectionChange}
        />
      );
      const checkboxes = screen.getAllByRole('checkbox');
      await user.click(checkboxes[0]);

      expect(onSelectionChange).toHaveBeenCalledWith(new Set(['q1', 'q2']));
    });

    test('clicking select-all when all are selected clears the selection', async () => {
      const user = userEvent.setup();
      const onSelectionChange = jest.fn();
      const selectedIds = new Set(qualityRows.map((r) => r.id));
      render(
        <MappingTable
          type="quality"
          rows={qualityRows}
          onRowsChange={jest.fn()}
          selectedIds={selectedIds}
          onSelectionChange={onSelectionChange}
        />
      );
      const checkboxes = screen.getAllByRole('checkbox');
      await user.click(checkboxes[0]);

      expect(onSelectionChange).toHaveBeenCalledWith(new Set());
    });

    test('toggling an individual row checkbox adds it to the selection', async () => {
      const user = userEvent.setup();
      const onSelectionChange = jest.fn();
      render(
        <MappingTable
          type="quality"
          rows={qualityRows}
          onRowsChange={jest.fn()}
          onSelectionChange={onSelectionChange}
        />
      );
      const checkboxes = screen.getAllByRole('checkbox');
      // checkboxes[0] is select-all, [1] is row q1, [2] is row q2
      await user.click(checkboxes[1]);

      expect(onSelectionChange).toHaveBeenCalledWith(new Set(['q1']));
    });

    test('toggling a selected row checkbox removes it from the selection', async () => {
      const user = userEvent.setup();
      const onSelectionChange = jest.fn();
      const selectedIds = new Set(['q1']);
      render(
        <MappingTable
          type="quality"
          rows={qualityRows}
          onRowsChange={jest.fn()}
          selectedIds={selectedIds}
          onSelectionChange={onSelectionChange}
        />
      );
      const checkboxes = screen.getAllByRole('checkbox');
      await user.click(checkboxes[1]);

      expect(onSelectionChange).toHaveBeenCalledWith(new Set());
    });
  });

  describe('focus and mapped-row highlighting', () => {
    test('applies mapped-row styling for rows with isMapped true', () => {
      render(<MappingTable type="quality" rows={qualityRows} onRowsChange={jest.fn()} />);
      const row = screen.getByText('Temperature').closest('tr');
      expect(row).toHaveStyle({ backgroundColor: 'rgba(34, 197, 94, 0.07)' });
    });

    test('does not apply mapped-row styling to unmapped rows', () => {
      render(<MappingTable type="quality" rows={qualityRows} onRowsChange={jest.fn()} />);
      const row = screen.getByText('Pressure').closest('tr');
      expect(row).not.toHaveStyle({ backgroundColor: 'rgba(34, 197, 94, 0.07)' });
    });

    test('highlights the focused field cell distinctly from the rest of the focused row', () => {
      render(
        <MappingTable
          type="quality"
          rows={qualityRows}
          onRowsChange={jest.fn()}
          focusedRowId="q1"
          focusedField="pcaName"
        />
      );
      const focusedCell = screen.getByText('Temperature').closest('td');
      expect(focusedCell).toHaveStyle({ backgroundColor: '#fde68a !important' });

      const otherCellInFocusedRow = screen.getByText('T').closest('td');
      expect(otherCellInFocusedRow).toHaveStyle({ backgroundColor: '#fef9c3 !important' });
    });
  });
});
