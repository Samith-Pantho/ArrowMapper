import React from 'react';
import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { VersionComparisonDialog } from '../components/editor/VersionComparisonDialog';

// jsdom does not implement scrollIntoView; the component calls it when
// navigating between changed sections and when clicking overview-ruler markers.
beforeAll(() => {
  Element.prototype.scrollIntoView = jest.fn();
});

beforeEach(() => {
  jest.clearAllMocks();
});

// ─── Fixture helpers ──────────────────────────────────────────────────────────
const q = (pcaUri, pcaName, internalName = '', internalUri = '', internalUnit = '', dataType = '') => ({
  pcaUri, pcaName, internalName, internalUri, internalUnit, dataType,
});
const act = (pcaUri, pcaName, internalName = '', internalUri = '', returnType = '') => ({
  pcaUri, pcaName, internalName, internalUri, returnType,
});
const section = (id, classUri, classLabel, qualities = [], activities = []) => ({
  id, pcaClass: { classUri, classLabel }, qualities, activities,
});

const baseProps = {
  open: true,
  onClose: jest.fn(),
  baseLabel: 'Version 1.0',
  targetLabel: 'Version 2.0',
  versionOptions: [
    { id: 'v1', label: 'Version 1.0' },
    { id: 'v2', label: 'Version 2.0' },
    { label: 'No id — should be filtered' },
  ],
  targetType: 'version',
  targetVersionId: 'v2',
  onTargetTypeChange: jest.fn(),
  loading: false,
  baseSections: [],
  targetSections: [],
  isLeftNewer: false,
};

function renderDialog(overrides = {}) {
  const props = { ...baseProps, ...overrides };
  return render(<VersionComparisonDialog {...props} />);
}

// ─── Rendering & lifecycle ────────────────────────────────────────────────────
describe('VersionComparisonDialog — rendering & lifecycle', () => {
  test('renders nothing when open=false', () => {
    renderDialog({ open: false });
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
  });

  test('renders title and base/target label line when open', () => {
    renderDialog();
    expect(screen.getByRole('dialog')).toBeInTheDocument();
    expect(screen.getByText('Version comparison')).toBeInTheDocument();
    expect(screen.getByText('Version 1.0 → Version 2.0')).toBeInTheDocument();
  });

  test('close button calls onClose', async () => {
    const user = userEvent.setup();
    const onClose = jest.fn();
    renderDialog({ onClose });

    await user.click(screen.getByTestId('CloseIcon').closest('button'));

    expect(onClose).toHaveBeenCalledTimes(1);
  });

  test('fullscreen toggle swaps the icon and back again', async () => {
    const user = userEvent.setup();
    renderDialog();

    expect(screen.getByTestId('OpenInFullIcon')).toBeInTheDocument();
    expect(screen.queryByTestId('FullscreenExitIcon')).not.toBeInTheDocument();

    await user.click(screen.getByTestId('OpenInFullIcon').closest('button'));

    expect(screen.getByTestId('FullscreenExitIcon')).toBeInTheDocument();
    expect(screen.queryByTestId('OpenInFullIcon')).not.toBeInTheDocument();

    await user.click(screen.getByTestId('FullscreenExitIcon').closest('button'));

    expect(screen.getByTestId('OpenInFullIcon')).toBeInTheDocument();
  });

  test('resets fullscreen and active change index when the dialog is closed then reopened', async () => {
    const user = userEvent.setup();
    const target = [section('s1', 'http://x/C1', 'Class One', [q('q1', 'Temp', 'A')], [])];
    const base = [];
    const { rerender } = renderDialog({ baseSections: base, targetSections: target });

    await user.click(screen.getByTestId('OpenInFullIcon').closest('button'));
    expect(screen.getByTestId('FullscreenExitIcon')).toBeInTheDocument();

    // The reset effect runs off the `open` prop transitioning to false, regardless of
    // whether MUI's exit transition has finished unmounting the dialog yet.
    rerender(<VersionComparisonDialog {...baseProps} baseSections={base} targetSections={target} open={false} />);

    rerender(<VersionComparisonDialog {...baseProps} baseSections={base} targetSections={target} open />);
    expect(screen.getByTestId('OpenInFullIcon')).toBeInTheDocument();
  });
});

// ─── Loading & empty states ───────────────────────────────────────────────────
describe('VersionComparisonDialog — loading & empty states', () => {
  test('shows a spinner and hides diff content while loading', () => {
    const target = [section('s1', 'http://x/C1', 'Class One', [q('q1', 'Temp', 'A')], [])];
    renderDialog({ loading: true, targetSections: target });

    expect(screen.getByRole('progressbar')).toBeInTheDocument();
    expect(screen.queryByText('Class One')).not.toBeInTheDocument();
  });

  test('shows "No sections to compare." when both sides are empty', () => {
    renderDialog();
    expect(screen.getByText('No sections to compare.')).toBeInTheDocument();
  });

  test('shows "No changes between these versions." when sections are identical', () => {
    const sections = [section('s1', 'http://x/C1', 'Class One', [q('q1', 'Temp', 'Same')], [])];
    renderDialog({ baseSections: sections, targetSections: sections });

    expect(screen.getByText('No changes between these versions.')).toBeInTheDocument();
    expect(screen.getByText('No changed sections')).toBeInTheDocument();
  });
});

// ─── Section-level diff rendering ─────────────────────────────────────────────
describe('VersionComparisonDialog — section diffs', () => {
  test('a fully added section shows "Not present" on the base side and an Added chip', () => {
    const target = [section('s1', 'http://x/C1', 'Class One')];
    renderDialog({ baseSections: [], targetSections: target });

    expect(screen.getByText('Class One')).toBeInTheDocument();
    expect(screen.getByText('Not present')).toBeInTheDocument();
    expect(screen.getByText('Added')).toBeInTheDocument();
    expect(screen.getByText('No properties or activities.')).toBeInTheDocument();
  });

  test('a fully removed section shows "Not present" on the target side and a Removed chip', () => {
    const base = [section('s1', 'http://x/C1', 'Class One')];
    renderDialog({ baseSections: base, targetSections: [] });

    expect(screen.getByText('Class One')).toBeInTheDocument();
    expect(screen.getByText('Not present')).toBeInTheDocument();
    expect(screen.getByText('Removed')).toBeInTheDocument();
  });

  test('handles a string pcaClass by falling back the label to the URI', () => {
    const target = [{ id: 's1', pcaClass: 'http://x/StringClass', qualities: [], activities: [] }];
    renderDialog({ baseSections: [], targetSections: target });

    expect(screen.getByText('http://x/StringClass')).toBeInTheDocument();
  });

  test('a modified quality field renders old and new values plus a Modified chip, with unchanged/added/removed rows in the same table', () => {
    const base = [
      section('s1', 'http://x/C1', 'Class One', [
        q('q1', 'Temp', 'OldName'),
        q('q2', 'Pressure', 'SameVal'),
        q('q4', 'Flow', 'ToBeRemoved'),
      ], []),
    ];
    const target = [
      section('s1', 'http://x/C1', 'Class One', [
        q('q1', 'Temp', 'NewName'),
        q('q2', 'Pressure', 'SameVal'),
        q('q3', 'Humidity', 'BrandNew'),
      ], []),
    ];
    renderDialog({ baseSections: base, targetSections: target });

    expect(screen.getByText('Modified')).toBeInTheDocument();
    expect(screen.getByText('OldName')).toBeInTheDocument();
    expect(screen.getByText('NewName')).toBeInTheDocument();
    expect(screen.getAllByText('SameVal').length).toBeGreaterThanOrEqual(1);
    expect(screen.getByText('BrandNew')).toBeInTheDocument();
    expect(screen.getByText('ToBeRemoved')).toBeInTheDocument();
    expect(screen.getByText('Quality Properties')).toBeInTheDocument();
    expect(screen.queryByText('Activities')).not.toBeInTheDocument();
  });

  test('an activities-only modified section shows the Activities caption but not Quality Properties', () => {
    const base = [section('s1', 'http://x/C1', 'Class One', [], [act('a1', 'Run', 'Old')])];
    const target = [section('s1', 'http://x/C1', 'Class One', [], [act('a1', 'Run', 'New')])];
    renderDialog({ baseSections: base, targetSections: target });

    expect(screen.getByText('Activities')).toBeInTheDocument();
    expect(screen.queryByText('Quality Properties')).not.toBeInTheDocument();
    expect(screen.getByText('Old')).toBeInTheDocument();
    expect(screen.getByText('New')).toBeInTheDocument();
  });

  test('falls back to em dash for a row with no pcaName, without affecting fully-populated columns', () => {
    // Both sides carry an identical, fully-populated-but-nameless row (so only the
    // PCA-name cell is empty) plus a second, genuinely modified row so the section
    // still renders (a fully-unchanged section would be filtered out of view).
    const namelessRow = { pcaUri: 'q1', internalName: 'SameName', internalUri: 'uri1', internalUnit: 'unit1', dataType: 'type1' };
    // q2's non-name fields are fully populated and identical on both sides so it
    // contributes no dashes of its own — only its internalName differs.
    const base = [section('s1', 'http://x/C1', 'Class One', [namelessRow, q('q2', 'Q2', 'Old', 'uriX', 'unitX', 'typeX')], [])];
    const target = [section('s1', 'http://x/C1', 'Class One', [namelessRow, q('q2', 'Q2', 'New', 'uriX', 'unitX', 'typeX')], [])];
    renderDialog({ baseSections: base, targetSections: target });

    expect(screen.getByText('—')).toBeInTheDocument();
    // "SameName" is unchanged so it's shown on both the left and right side of the row.
    expect(screen.getAllByText('SameName').length).toBe(2);
  });

  test('with isLeftNewer=true, an added section shows "Not present" on the left (older/target-of-comparison) side', () => {
    // isLeftNewer=true means left displays "newer" data; buildDiffs treats
    // baseSections as the newer set and targetSections as the older set.
    const base = [section('s1', 'http://x/C1', 'Class One')];
    renderDialog({ baseSections: base, targetSections: [], isLeftNewer: true });

    expect(screen.getByText('Class One')).toBeInTheDocument();
    expect(screen.getByText('Added')).toBeInTheDocument();
    expect(screen.getByText('Not present')).toBeInTheDocument();
  });

  test('with isLeftNewer=true, a modified row still renders both values', () => {
    const base = [section('s1', 'http://x/C1', 'Class One', [q('q1', 'Temp', 'NewerVal')], [])];
    const target = [section('s1', 'http://x/C1', 'Class One', [q('q1', 'Temp', 'OlderVal')], [])];
    renderDialog({ baseSections: base, targetSections: target, isLeftNewer: true });

    expect(screen.getByText('Modified')).toBeInTheDocument();
    expect(screen.getByText('NewerVal')).toBeInTheDocument();
    expect(screen.getByText('OlderVal')).toBeInTheDocument();
  });

  test('with isLeftNewer=true, a fully removed section shows "Not present" on the right (older/target) side', () => {
    // Mirror of the isLeftNewer=true "added" case above, but for "removed": with
    // isLeftNewer=true, base is treated as newer — an empty base + populated
    // target means the section only exists in the older data, i.e. "removed".
    const target = [section('s1', 'http://x/C1', 'Class One')];
    renderDialog({ baseSections: [], targetSections: target, isLeftNewer: true });

    expect(screen.getByText('Class One')).toBeInTheDocument();
    expect(screen.getByText('Removed')).toBeInTheDocument();
    expect(screen.getByText('Not present')).toBeInTheDocument();
  });

  test('sections/rows with no pcaClass or pcaUri fall back to positional/id-based keys', () => {
    // pcaClass: null on both sides -> getPcaUri/getPcaLabel fall back to the
    // section's own id; rows with no pcaUri fall back to a positional key so
    // diffRowSet can still match/add/remove them by list position.
    const base = [{
      id: 'no-pca-section', pcaClass: null,
      qualities: [
        { pcaUri: '', pcaName: 'Q1', internalName: 'Old' },
        { pcaUri: '', pcaName: 'Q2ToRemove', internalName: 'X' },
      ],
      activities: [],
    }];
    const target = [{
      id: 'no-pca-section', pcaClass: null,
      qualities: [{ pcaUri: '', pcaName: 'Q1', internalName: 'New' }],
      activities: [],
    }];
    renderDialog({ baseSections: base, targetSections: target });

    expect(screen.getAllByText('no-pca-section').length).toBeGreaterThan(0);
    expect(screen.getByText('Modified')).toBeInTheDocument();
    expect(screen.getByText('Old')).toBeInTheDocument();
    expect(screen.getByText('New')).toBeInTheDocument();
    expect(screen.getByText('X')).toBeInTheDocument();
  });

  test('a removed section with a string pcaClass and no qualities/activities fields at all renders without crashing', () => {
    const base = [{ id: 's1', pcaClass: 'http://x/StringClassRemoved' }];
    renderDialog({ baseSections: base, targetSections: [] });

    expect(screen.getByText('http://x/StringClassRemoved')).toBeInTheDocument();
    expect(screen.getByText('Removed')).toBeInTheDocument();
    expect(screen.getByText('No properties or activities.')).toBeInTheDocument();
  });

  test('an unchanged section with no qualities/activities fields at all is filtered out of view', () => {
    const cls = { id: 's1', pcaClass: { classUri: 'http://x/C1', classLabel: 'Class One' } };
    renderDialog({ baseSections: [cls], targetSections: [{ ...cls }] });

    expect(screen.getByText('No changes between these versions.')).toBeInTheDocument();
    expect(screen.queryByText('Class One')).not.toBeInTheDocument();
  });

  test('with isLeftNewer=true, a section mixing added, removed, and modified rows renders all three correctly', () => {
    // isLeftNewer=true swaps which prop is "older" vs "newer" for diffing: base
    // becomes newer, target becomes older. q1 is modified on both sides, q2 only
    // exists in base (newer) -> added, q3 only exists in target (older) -> removed.
    const base = [section('s1', 'http://x/C1', 'Class One', [
      q('q1', 'Temp', 'NewerVal'), q('q2', 'OnlyInNewer', 'NewOnly'),
    ], [])];
    const target = [section('s1', 'http://x/C1', 'Class One', [
      q('q1', 'Temp', 'OlderVal'), q('q3', 'OnlyInOlder', 'OldOnly'),
    ], [])];
    renderDialog({ baseSections: base, targetSections: target, isLeftNewer: true });

    expect(screen.getByText('Modified')).toBeInTheDocument();
    expect(screen.getByText('NewerVal')).toBeInTheDocument();
    expect(screen.getByText('OlderVal')).toBeInTheDocument();
    expect(screen.getByText('NewOnly')).toBeInTheDocument();
    expect(screen.getByText('OldOnly')).toBeInTheDocument();
  });

  test('renders correctly when isLeftNewer is omitted (defaults to false)', () => {
    const { isLeftNewer, ...propsWithoutIsLeftNewer } = baseProps;
    const target = [section('s1', 'http://x/C1', 'Class One', [q('q1', 'Temp', 'v')], [])];
    render(<VersionComparisonDialog {...propsWithoutIsLeftNewer} targetSections={target} />);

    expect(screen.getByText('Class One')).toBeInTheDocument();
    expect(screen.getByText('Added')).toBeInTheDocument();
  });
});

// ─── Summary counts ────────────────────────────────────────────────────────────
describe('VersionComparisonDialog — summary counts', () => {
  test('the +added / -removed / ~modified chips reflect both section-level and row-level changes', () => {
    const base = [
      section('sRemoved', 'http://x/CRemoved', 'Removed Class', [q('q1', 'Q', 'v')], []),
      section('sMod', 'http://x/CMod', 'Modified Class', [q('qm', 'QM', 'OldVal')], []),
    ];
    const target = [
      section('sAdded', 'http://x/CAdded', 'Added Class', [], [act('a1', 'A', 'v')]),
      section('sMod', 'http://x/CMod', 'Modified Class', [q('qm', 'QM', 'NewVal')], []),
    ];
    renderDialog({ baseSections: base, targetSections: target });

    // added: 1 section + 1 activity row = 2
    // removed: 1 section + 1 quality row = 2
    // modified: 1 quality row = 1 (section-level 'modified' status is not itself counted)
    expect(screen.getByText('+ 2 added')).toBeInTheDocument();
    expect(screen.getByText('− 2 removed')).toBeInTheDocument();
    expect(screen.getByText('~ 1 modified')).toBeInTheDocument();
  });

  test('shows zero counts when there are no changes', () => {
    const sections = [section('s1', 'http://x/C1', 'Class One', [q('q1', 'Temp', 'X')], [])];
    renderDialog({ baseSections: sections, targetSections: sections });

    expect(screen.getByText('+ 0 added')).toBeInTheDocument();
    expect(screen.getByText('− 0 removed')).toBeInTheDocument();
    expect(screen.getByText('~ 0 modified')).toBeInTheDocument();
  });
});

// ─── Compare-with select ───────────────────────────────────────────────────────
describe('VersionComparisonDialog — compare-with select', () => {
  test('filters out version options with no id', async () => {
    const user = userEvent.setup();
    renderDialog();

    await user.click(screen.getByRole('combobox'));

    expect(await screen.findByRole('option', { name: 'Version 1.0' })).toBeInTheDocument();
    expect(screen.getByRole('option', { name: 'Version 2.0' })).toBeInTheDocument();
    expect(screen.queryByRole('option', { name: 'No id — should be filtered' })).not.toBeInTheDocument();
  });

  test('selecting "Current workspace" calls onTargetTypeChange("workspace", null)', async () => {
    const user = userEvent.setup();
    const onTargetTypeChange = jest.fn();
    renderDialog({ onTargetTypeChange });

    await user.click(screen.getByRole('combobox'));
    await user.click(await screen.findByRole('option', { name: /current workspace/i }));

    expect(onTargetTypeChange).toHaveBeenCalledWith('workspace', null);
  });

  test('selecting a specific version calls onTargetTypeChange("version", id)', async () => {
    const user = userEvent.setup();
    const onTargetTypeChange = jest.fn();
    renderDialog({ onTargetTypeChange, targetType: 'workspace', targetVersionId: null });

    await user.click(screen.getByRole('combobox'));
    await user.click(await screen.findByRole('option', { name: 'Version 1.0' }));

    expect(onTargetTypeChange).toHaveBeenCalledWith('version', 'v1');
  });

  test('shows "Current workspace" as the selected value when targetType is workspace', () => {
    renderDialog({ targetType: 'workspace', targetVersionId: null });
    expect(within(screen.getByRole('combobox')).getByText(/current workspace/i)).toBeInTheDocument();
  });

  test('shows the matching version label as the selected value when targetType is version', () => {
    renderDialog({ targetType: 'version', targetVersionId: 'v2' });
    expect(within(screen.getByRole('combobox')).getByText('Version 2.0')).toBeInTheDocument();
  });

  test('renders without crashing when targetType is version but no targetVersionId is selected yet', () => {
    renderDialog({ targetType: 'version', targetVersionId: null });
    expect(screen.getByRole('combobox')).toBeInTheDocument();
  });
});

describe('VersionComparisonDialog — shortened header labels', () => {
  test('falls back to "Base"/"Target" when the labels are empty', () => {
    const target = [section('s1', 'http://x/C1', 'Class One', [q('q1', 'Temp', 'v')], [])];
    renderDialog({ baseLabel: '', targetLabel: '', targetSections: target });

    // The column header group rows render "← {shortBase}" / "→ {shortTarget}".
    expect(screen.getByText(/← Base/)).toBeInTheDocument();
    expect(screen.getByText(/→ Target/)).toBeInTheDocument();
  });

  test('shortens a "workspace"/"draft" label to "Live" in the table headers', () => {
    const target = [section('s1', 'http://x/C1', 'Class One', [q('q1', 'Temp', 'v')], [])];
    renderDialog({
      baseLabel: 'Current workspace (latest + unsaved)',
      targetLabel: 'Local draft',
      targetSections: target,
    });

    expect(screen.getByText(/← Live/)).toBeInTheDocument();
    expect(screen.getByText(/→ Live/)).toBeInTheDocument();
  });
});

// ─── Prev/Next navigation & overview ruler ────────────────────────────────────
describe('VersionComparisonDialog — navigation', () => {
  test('prev/next are disabled and header reads "No changed sections" when there are no changes', () => {
    renderDialog();
    expect(screen.getByText('No changed sections')).toBeInTheDocument();
    expect(screen.getByTestId('ArrowBackIosNewIcon').closest('button')).toBeDisabled();
    expect(screen.getByTestId('ArrowForwardIosIcon').closest('button')).toBeDisabled();
  });

  test('navigates forward and back between changed sections, updating the counter and scrolling', async () => {
    const user = userEvent.setup();
    const base = [];
    const target = [
      section('s1', 'http://x/C1', 'Class One', [q('q1', 'A', 'v')], []),
      section('s2', 'http://x/C2', 'Class Two', [q('q2', 'B', 'v')], []),
    ];
    renderDialog({ baseSections: base, targetSections: target });

    expect(screen.getByText('1 / 2 sections')).toBeInTheDocument();
    const prevBtn = screen.getByTestId('ArrowBackIosNewIcon').closest('button');
    const nextBtn = screen.getByTestId('ArrowForwardIosIcon').closest('button');
    expect(prevBtn).toBeDisabled();
    expect(nextBtn).toBeEnabled();

    await user.click(nextBtn);
    expect(screen.getByText('2 / 2 sections')).toBeInTheDocument();
    expect(nextBtn).toBeDisabled();
    expect(prevBtn).toBeEnabled();
    expect(Element.prototype.scrollIntoView).toHaveBeenCalled();

    await user.click(prevBtn);
    expect(screen.getByText('1 / 2 sections')).toBeInTheDocument();
  });

  test('clicking an overview-ruler marker scrolls to and activates that section', async () => {
    const user = userEvent.setup();
    const target = [
      section('s1', 'http://x/C1', 'Class One', [q('q1', 'A', 'v')], []),
      section('s2', 'http://x/C2', 'Class Two', [q('q2', 'B', 'v')], []),
    ];
    renderDialog({ baseSections: [], targetSections: target });

    expect(screen.getByText('1 / 2 sections')).toBeInTheDocument();

    // MUI Tooltip applies the title as an aria-label on the child by default
    // (describeChild is false), not as a native `title` attribute.
    const marker = screen.getByLabelText('Class Two — Added');
    await user.click(marker);

    expect(screen.getByText('2 / 2 sections')).toBeInTheDocument();
    expect(Element.prototype.scrollIntoView).toHaveBeenCalled();
  });
});
