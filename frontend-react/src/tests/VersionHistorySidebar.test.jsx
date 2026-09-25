import React from 'react';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { VersionHistorySidebar } from '../components/editor/VersionHistorySidebar';

const VERSIONS = [
  {
    document_history_id: 'v1',
    version: '2.0',
    created_dt: '2026-07-20T10:00:00Z',
    author_name: 'Jonathan Smith',
    company_name: 'Acme',
    ontology_version: 'core:0.9.1, equipment:0.9.1, process:0.9.1, uom:0.9.1',
  },
  {
    document_history_id: 'v2',
    version: '1.0',
    created_dt: '2026-07-01T10:00:00Z',
    author_name: 'Alice',
    company_name: 'Acme',
    ontology_version: 'legacy-1.0',
  },
];

describe('VersionHistorySidebar', () => {
  test('renders a list item for each version with its author (masked) and company', () => {
    render(<VersionHistorySidebar versions={VERSIONS} onVersionSelect={jest.fn()} />);

    expect(screen.getByText('v2.0')).toBeInTheDocument();
    expect(screen.getByText('v1.0')).toBeInTheDocument();
    // maskName("Jonathan Smith") -> "Jo**********th", maskName("Alice") -> "Al*ce"
    expect(screen.getByText(/Jo\*+th • Acme/)).toBeInTheDocument();
    expect(screen.getByText(/Al\*ce • Acme/)).toBeInTheDocument();
  });

  test('renders one chip per module dynamically parsed from ontology_version', () => {
    render(<VersionHistorySidebar versions={VERSIONS} onVersionSelect={jest.fn()} />);

    expect(screen.getByText('core 0.9.1')).toBeInTheDocument();
    expect(screen.getByText('equipment 0.9.1')).toBeInTheDocument();
    expect(screen.getByText('process 0.9.1')).toBeInTheDocument();
    expect(screen.getByText('uom 0.9.1')).toBeInTheDocument();
  });

  test('falls back to a single raw ontology_version chip when it does not parse into modules', () => {
    render(<VersionHistorySidebar versions={VERSIONS} onVersionSelect={jest.fn()} />);

    expect(screen.getByText('legacy-1.0')).toBeInTheDocument();
  });

  test('clicking a version row calls onVersionSelect with its id', async () => {
    const user = userEvent.setup();
    const onVersionSelect = jest.fn();
    render(<VersionHistorySidebar versions={VERSIONS} onVersionSelect={onVersionSelect} />);

    await user.click(screen.getByText('v1.0'));

    expect(onVersionSelect).toHaveBeenCalledWith('v2');
  });

  test('defaults to marking the first version active when no selectedVersionId is given', () => {
    render(<VersionHistorySidebar versions={VERSIONS} onVersionSelect={jest.fn()} />);

    const firstVersionText = screen.getByText('v2.0');
    expect(firstVersionText).toHaveStyle({ fontWeight: 700 });
  });

  test('marks the version matching selectedVersionId as active instead of the first', () => {
    render(
      <VersionHistorySidebar versions={VERSIONS} selectedVersionId="v2" onVersionSelect={jest.fn()} />
    );

    expect(screen.getByText('v1.0')).toHaveStyle({ fontWeight: 700 });
    expect(screen.getByText('v2.0')).not.toHaveStyle({ fontWeight: 700 });
  });

  test('opening the per-row menu does not trigger onVersionSelect (stopPropagation)', async () => {
    const user = userEvent.setup();
    const onVersionSelect = jest.fn();
    render(<VersionHistorySidebar versions={VERSIONS} onVersionSelect={onVersionSelect} />);

    const menuButtons = screen.getAllByLabelText('More options');
    await user.click(menuButtons[0]);

    expect(await screen.findByRole('menuitem', { name: /download/i })).toBeInTheDocument();
    expect(onVersionSelect).not.toHaveBeenCalled();
  });

  test('choosing Download from the menu calls onDownloadVersion with the row version id', async () => {
    const user = userEvent.setup();
    const onDownloadVersion = jest.fn();
    render(
      <VersionHistorySidebar
        versions={VERSIONS}
        onVersionSelect={jest.fn()}
        onDownloadVersion={onDownloadVersion}
      />
    );

    const menuButtons = screen.getAllByLabelText('More options');
    await user.click(menuButtons[1]);
    await user.click(await screen.findByRole('menuitem', { name: /download/i }));

    expect(onDownloadVersion).toHaveBeenCalledWith('v2');
    expect(screen.queryByRole('menuitem', { name: /download/i })).not.toBeInTheDocument();
  });

  test('choosing Copy from the menu calls onCopyVersion with the row version id', async () => {
    const user = userEvent.setup();
    const onCopyVersion = jest.fn();
    render(
      <VersionHistorySidebar
        versions={VERSIONS}
        onVersionSelect={jest.fn()}
        onCopyVersion={onCopyVersion}
      />
    );

    const menuButtons = screen.getAllByLabelText('More options');
    await user.click(menuButtons[0]);
    await user.click(await screen.findByRole('menuitem', { name: /copy/i }));

    expect(onCopyVersion).toHaveBeenCalledWith('v1');
  });

  test('choosing Compare from the menu calls onCompareVersion with the row version id', async () => {
    const user = userEvent.setup();
    const onCompareVersion = jest.fn();
    render(
      <VersionHistorySidebar
        versions={VERSIONS}
        onVersionSelect={jest.fn()}
        onCompareVersion={onCompareVersion}
      />
    );

    const menuButtons = screen.getAllByLabelText('More options');
    await user.click(menuButtons[0]);
    await user.click(await screen.findByRole('menuitem', { name: /compare/i }));

    expect(onCompareVersion).toHaveBeenCalledWith('v1');
  });

  test('menu actions are safe to invoke when the corresponding callback prop is not provided', async () => {
    const user = userEvent.setup();
    render(<VersionHistorySidebar versions={VERSIONS} onVersionSelect={jest.fn()} />);

    const menuButtons = screen.getAllByLabelText('More options');
    await user.click(menuButtons[0]);
    await user.click(await screen.findByRole('menuitem', { name: /download/i }));

    // No error thrown, menu closed
    expect(screen.queryByRole('menuitem')).not.toBeInTheDocument();
  });

  test('renders an empty list gracefully when no versions are provided', () => {
    render(<VersionHistorySidebar onVersionSelect={jest.fn()} />);

    expect(screen.queryByRole('listitem')).not.toBeInTheDocument();
  });
});
