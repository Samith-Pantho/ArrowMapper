import React from 'react';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { CascadingDropdowns } from '../components/editor/CascadingDropdowns';
import { useOntologyCache } from '../store';
import { ontologyAPI } from '../api/client';

jest.mock('../api/client', () => ({
  ontologyAPI: {
    getMappedClassesWithLabels: jest.fn(),
  },
}));

const CLASSES = [
  { classUri: 'http://x/C1', classLabel: 'Class One' },
  { classUri: 'http://x/C2', classLabel: 'Class Two' },
  { classUri: 'http://x/C3', classLabel: 'Class Three' },
];

beforeEach(() => {
  jest.clearAllMocks();
  useOntologyCache.setState({ cache: new Map() });
  ontologyAPI.getMappedClassesWithLabels.mockResolvedValue({
    data: { mapped_classes: CLASSES },
  });
});

describe('CascadingDropdowns', () => {
  test('fetches mapped classes on mount and renders the PCA RDL Class field', async () => {
    render(<CascadingDropdowns pcaClass={null} setPcaClass={jest.fn()} />);

    expect(screen.getByLabelText(/pca rdl class/i)).toBeInTheDocument();
    await waitFor(() => expect(ontologyAPI.getMappedClassesWithLabels).toHaveBeenCalledTimes(1));
  });

  test('opening the dropdown lists the fetched class options', async () => {
    const user = userEvent.setup();
    render(<CascadingDropdowns pcaClass={null} setPcaClass={jest.fn()} />);

    await waitFor(() => expect(ontologyAPI.getMappedClassesWithLabels).toHaveBeenCalled());
    await user.click(screen.getByLabelText(/pca rdl class/i));

    expect(await screen.findByRole('option', { name: 'Class One' })).toBeInTheDocument();
    expect(screen.getByRole('option', { name: 'Class Two' })).toBeInTheDocument();
    expect(screen.getByRole('option', { name: 'Class Three' })).toBeInTheDocument();
  });

  test('selecting an option calls setPcaClass with the chosen class', async () => {
    const user = userEvent.setup();
    const setPcaClass = jest.fn();
    render(<CascadingDropdowns pcaClass={null} setPcaClass={setPcaClass} />);

    await waitFor(() => expect(ontologyAPI.getMappedClassesWithLabels).toHaveBeenCalled());
    await user.click(screen.getByLabelText(/pca rdl class/i));
    await user.click(await screen.findByRole('option', { name: 'Class Two' }));

    expect(setPcaClass).toHaveBeenCalledWith(CLASSES[1]);
  });

  test('excludedClassUris filters out matching options except the currently selected value', async () => {
    const user = userEvent.setup();
    render(
      <CascadingDropdowns
        pcaClass={CLASSES[1]}
        setPcaClass={jest.fn()}
        excludedClassUris={['http://x/C1', 'http://x/C2']}
      />
    );

    await waitFor(() => expect(ontologyAPI.getMappedClassesWithLabels).toHaveBeenCalled());
    await user.click(screen.getByLabelText(/pca rdl class/i));

    // C1 is excluded and not selected -> filtered out
    expect(screen.queryByRole('option', { name: 'Class One' })).not.toBeInTheDocument();
    // C2 is excluded but is the current value -> still shown
    expect(await screen.findByRole('option', { name: 'Class Two' })).toBeInTheDocument();
    // C3 is not excluded -> shown
    expect(screen.getByRole('option', { name: 'Class Three' })).toBeInTheDocument();
  });

  test('renders the current pcaClass as the field value', async () => {
    render(<CascadingDropdowns pcaClass={CLASSES[0]} setPcaClass={jest.fn()} />);

    await waitFor(() => expect(ontologyAPI.getMappedClassesWithLabels).toHaveBeenCalled());
    expect(screen.getByLabelText(/pca rdl class/i)).toHaveValue('Class One');
  });

  test('disabled prop disables the field', async () => {
    render(<CascadingDropdowns pcaClass={null} setPcaClass={jest.fn()} disabled />);

    await waitFor(() => expect(ontologyAPI.getMappedClassesWithLabels).toHaveBeenCalled());
    expect(screen.getByLabelText(/pca rdl class/i)).toBeDisabled();
  });

  test('falls back to an empty options list when the response omits mapped_classes', async () => {
    const user = userEvent.setup();
    ontologyAPI.getMappedClassesWithLabels.mockResolvedValue({ data: {} });
    render(<CascadingDropdowns pcaClass={null} setPcaClass={jest.fn()} />);

    await waitFor(() => expect(ontologyAPI.getMappedClassesWithLabels).toHaveBeenCalled());
    await user.click(screen.getByLabelText(/pca rdl class/i));

    expect(await screen.findByText(/no options/i)).toBeInTheDocument();
  });

  test('a fetch failure is caught and leaves the options list empty', async () => {
    const consoleErrorSpy = jest.spyOn(console, 'error').mockImplementation(() => {});
    ontologyAPI.getMappedClassesWithLabels.mockRejectedValue(new Error('network error'));

    const user = userEvent.setup();
    render(<CascadingDropdowns pcaClass={null} setPcaClass={jest.fn()} />);

    await waitFor(() => expect(ontologyAPI.getMappedClassesWithLabels).toHaveBeenCalled());
    await user.click(screen.getByLabelText(/pca rdl class/i));

    expect(await screen.findByText(/no options/i)).toBeInTheDocument();
    expect(consoleErrorSpy).toHaveBeenCalled();

    consoleErrorSpy.mockRestore();
  });

  test('falls back to the classUri as the option label when classLabel is missing', async () => {
    const user = userEvent.setup();
    ontologyAPI.getMappedClassesWithLabels.mockResolvedValue({
      data: { mapped_classes: [{ classUri: 'http://x/NoLabel' }] },
    });
    render(<CascadingDropdowns pcaClass={null} setPcaClass={jest.fn()} />);

    await waitFor(() => expect(ontologyAPI.getMappedClassesWithLabels).toHaveBeenCalled());
    await user.click(screen.getByLabelText(/pca rdl class/i));

    expect(await screen.findByRole('option', { name: 'http://x/NoLabel' })).toBeInTheDocument();
  });

  test('matches a plain string pcaClass value against an option\'s classUri', async () => {
    // isOptionEqualToValue falls back to comparing against the raw value itself
    // when it isn't an object with a classUri (value?.classUri ?? value) — cover
    // that fallback by passing a bare URI string instead of a class object.
    const user = userEvent.setup();
    render(<CascadingDropdowns pcaClass={'http://x/C2'} setPcaClass={jest.fn()} />);

    await waitFor(() => expect(ontologyAPI.getMappedClassesWithLabels).toHaveBeenCalled());
    await user.click(screen.getByLabelText(/pca rdl class/i));

    const option = await screen.findByRole('option', { name: 'Class Two' });
    expect(option).toHaveAttribute('aria-selected', 'true');
  });

  test('reuses the cache and does not refetch on a second mount for the same key', async () => {
    const { unmount } = render(<CascadingDropdowns pcaClass={null} setPcaClass={jest.fn()} />);
    await waitFor(() => expect(ontologyAPI.getMappedClassesWithLabels).toHaveBeenCalledTimes(1));
    unmount();

    render(<CascadingDropdowns pcaClass={null} setPcaClass={jest.fn()} />);
    await screen.findByLabelText(/pca rdl class/i);

    // give any stray effects a tick, then confirm no second fetch occurred
    await waitFor(() => expect(ontologyAPI.getMappedClassesWithLabels).toHaveBeenCalledTimes(1));
  });
});
