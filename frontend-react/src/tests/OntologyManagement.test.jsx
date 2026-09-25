import React from 'react';
import { render, screen, waitFor, fireEvent, within, act } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import toast from 'react-hot-toast';
import { OntologyManagement } from '../pages/admin/OntologyManagement';
import { ontologyAPI } from '../api/client';

jest.mock('../api/client', () => ({
  ontologyAPI: {
    loadOntology: jest.fn(),
    getStatus: jest.fn(),
    getCustomStatus: jest.fn(),
    getNamedGraphs: jest.fn(),
  },
}));

jest.mock('react-hot-toast', () => ({ error: jest.fn(), success: jest.fn() }));

const NAMED_GRAPHS_RESPONSE = {
  data: {
    named_graphs: [
      { named_graph: 'http://example.com/pca-rdl', type: 'core' },
      { named_graph: 'http://example.com/custom-1', type: 'custom' },
    ],
  },
};

const CORE_STATUS_RESPONSE = {
  data: {
    pca_rdl_version: '2.1', pca_class_count: 1200, qualities_count: 340, activities_count: 58,
  },
};

const CUSTOM_STATUS_RESPONSE = {
  data: { classes_count: 12, qualities_count: 3, activities_count: 1 },
};

beforeEach(() => {
  jest.clearAllMocks();
  ontologyAPI.getNamedGraphs.mockResolvedValue(NAMED_GRAPHS_RESPONSE);
  ontologyAPI.getStatus.mockResolvedValue(CORE_STATUS_RESPONSE);
  ontologyAPI.getCustomStatus.mockResolvedValue(CUSTOM_STATUS_RESPONSE);
});

function renderPage() {
  return render(
    <MemoryRouter future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
      <OntologyManagement />
    </MemoryRouter>
  );
}

function getFileInput(container) {
  return container.querySelector('#upload-pca');
}

function makeFile(name = 'ontology.ttl', type = 'text/turtle') {
  return new File(['@prefix ex: <http://example.com/> .'], name, { type });
}

describe('OntologyManagement', () => {
  test('fetches and renders named graphs grouped by Core/Custom on mount', async () => {
    renderPage();

    await waitFor(() => expect(ontologyAPI.getNamedGraphs).toHaveBeenCalledTimes(1));

    expect(await screen.findByText('http://example.com/pca-rdl')).toBeInTheDocument();
    expect(screen.getByText('http://example.com/custom-1')).toBeInTheDocument();
    expect(screen.getByText('Core')).toBeInTheDocument();
    expect(screen.getByText('Custom')).toBeInTheDocument();
    expect(screen.getAllByText('1 graph')).toHaveLength(2);
  });

  test('defaults to an empty graph list when the response omits named_graphs', async () => {
    ontologyAPI.getNamedGraphs.mockResolvedValue({ data: {} });
    renderPage();

    expect(await screen.findByText('No named graphs found. Upload an ontology to get started.')).toBeInTheDocument();
  });

  test('shows a "No custom named graphs" message and pluralizes counts when a group is empty or has multiple graphs', async () => {
    ontologyAPI.getNamedGraphs.mockResolvedValue({
      data: {
        named_graphs: [
          { named_graph: 'http://example.com/pca-rdl-1', type: 'core' },
          { named_graph: 'http://example.com/pca-rdl-2', type: 'core' },
        ],
      },
    });
    renderPage();

    expect(await screen.findByText('2 graphs')).toBeInTheDocument();
    expect(screen.getByText('0 graphs')).toBeInTheDocument();
    expect(screen.getByText('No custom named graphs.')).toBeInTheDocument();
    expect(screen.getByText('http://example.com/pca-rdl-1')).toBeInTheDocument();
    expect(screen.getByText('http://example.com/pca-rdl-2')).toBeInTheDocument();
  });

  test('shows an info alert when there are no named graphs', async () => {
    ontologyAPI.getNamedGraphs.mockResolvedValue({ data: { named_graphs: [] } });
    renderPage();

    expect(await screen.findByText('No named graphs found. Upload an ontology to get started.')).toBeInTheDocument();
  });

  test('shows an error alert when fetching named graphs fails', async () => {
    ontologyAPI.getNamedGraphs.mockRejectedValue({
      response: { data: { detail: 'GraphDB is unreachable.' } },
    });
    renderPage();

    expect(await screen.findByText('GraphDB is unreachable.')).toBeInTheDocument();
  });

  test('shows a default error message when fetching named graphs fails without a detail', async () => {
    ontologyAPI.getNamedGraphs.mockRejectedValue(new Error('network down'));
    renderPage();

    expect(await screen.findByText('Failed to load named graphs.')).toBeInTheDocument();
  });

  test('clicking the Refresh button re-fetches named graphs', async () => {
    const user = userEvent.setup();
    renderPage();
    await waitFor(() => expect(ontologyAPI.getNamedGraphs).toHaveBeenCalledTimes(1));

    await user.click(screen.getByRole('button', { name: /refresh/i }));

    await waitFor(() => expect(ontologyAPI.getNamedGraphs).toHaveBeenCalledTimes(2));
  });

  test('expanding a core graph fetches and displays its status fields', async () => {
    const user = userEvent.setup();
    renderPage();
    await screen.findByText('http://example.com/pca-rdl');

    await user.click(screen.getByText('http://example.com/pca-rdl'));

    await waitFor(() => expect(ontologyAPI.getStatus).toHaveBeenCalledTimes(1));
    expect(await screen.findByText('2.1')).toBeInTheDocument();
    expect(screen.getByText('1,200')).toBeInTheDocument();
    expect(screen.getByText('340')).toBeInTheDocument();
    expect(screen.getByText('58')).toBeInTheDocument();
    expect(screen.getByText('Version')).toBeInTheDocument();
  });

  test('renders one version chip per module when pca_rdl_version is a comma-separated multi-module string', async () => {
    ontologyAPI.getStatus.mockResolvedValue({
      data: {
        pca_rdl_version: 'core:0.9.1, equipment:0.9.1, process:0.9.1, uom:0.9.1',
        pca_class_count: 1200, qualities_count: 340, activities_count: 58,
      },
    });
    const user = userEvent.setup();
    renderPage();
    await screen.findByText('http://example.com/pca-rdl');

    await user.click(screen.getByText('http://example.com/pca-rdl'));

    expect(await screen.findByText('core: 0.9.1')).toBeInTheDocument();
    expect(screen.getByText('equipment: 0.9.1')).toBeInTheDocument();
    expect(screen.getByText('process: 0.9.1')).toBeInTheDocument();
    expect(screen.getByText('uom: 0.9.1')).toBeInTheDocument();
  });

  test('expanding a custom graph fetches its status via getCustomStatus with the graph name', async () => {
    const user = userEvent.setup();
    renderPage();
    await screen.findByText('http://example.com/custom-1');

    await user.click(screen.getByText('http://example.com/custom-1'));

    await waitFor(() =>
      expect(ontologyAPI.getCustomStatus).toHaveBeenCalledWith('http://example.com/custom-1')
    );
    expect(await screen.findByText('12')).toBeInTheDocument();
    expect(screen.queryByText('Version')).not.toBeInTheDocument();
  });

  test('collapsing and re-expanding a graph does not re-fetch its status', async () => {
    const user = userEvent.setup();
    renderPage();
    await screen.findByText('http://example.com/pca-rdl');

    const row = screen.getByText('http://example.com/pca-rdl');
    await user.click(row);
    await waitFor(() => expect(ontologyAPI.getStatus).toHaveBeenCalledTimes(1));
    await user.click(row);
    await user.click(row);

    await waitFor(() => expect(ontologyAPI.getStatus).toHaveBeenCalledTimes(1));
  });

  test('shows an error alert inside the row when fetching status fails', async () => {
    ontologyAPI.getStatus.mockRejectedValue({ response: { data: { detail: 'Status lookup failed.' } } });
    const user = userEvent.setup();
    renderPage();
    await screen.findByText('http://example.com/pca-rdl');

    await user.click(screen.getByText('http://example.com/pca-rdl'));

    expect(await screen.findByText('Status lookup failed.')).toBeInTheDocument();
  });

  test('shows a default error message inside the row when the status error has no detail', async () => {
    ontologyAPI.getCustomStatus.mockRejectedValue(new Error('boom'));
    const user = userEvent.setup();
    renderPage();
    await screen.findByText('http://example.com/custom-1');

    await user.click(screen.getByText('http://example.com/custom-1'));

    expect(await screen.findByText('Failed to load status.')).toBeInTheDocument();
  });

  test('selecting a file with an invalid extension shows an error and does not open the dialog', async () => {
    renderPage();
    await screen.findByText('http://example.com/pca-rdl');
    const input = getFileInput(document);

    fireEvent.change(input, { target: { files: [makeFile('notes.txt', 'text/plain')] } });

    expect(await screen.findByText(
      'Invalid file type. Please upload a valid PCA RDL ontology file (.rdf, .ttl, or .owl).'
    )).toBeInTheDocument();
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
  });

  test('selecting no file (dialog cancelled) leaves the page unchanged', async () => {
    renderPage();
    await screen.findByText('http://example.com/pca-rdl');
    const input = getFileInput(document);

    fireEvent.change(input, { target: { files: [] } });

    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
    expect(screen.queryByRole('alert')).not.toBeInTheDocument();
  });

  test('selecting a valid file opens the metadata dialog and shows the file in the drop zone', async () => {
    renderPage();
    await screen.findByText('http://example.com/pca-rdl');
    const input = getFileInput(document);

    fireEvent.change(input, { target: { files: [makeFile('ontology.ttl')] } });

    expect(await screen.findByRole('dialog')).toBeInTheDocument();
    expect(within(screen.getByRole('dialog')).getByText('ontology.ttl')).toBeInTheDocument();
    expect(screen.getByText('✓ ontology.ttl')).toBeInTheDocument();
  });

  test('dropping a valid file onto the drop zone opens the metadata dialog', async () => {
    renderPage();
    await screen.findByText('http://example.com/pca-rdl');
    const dropZone = screen.getByText('Drop PCA RDL file here').parentElement;

    fireEvent.dragOver(dropZone);
    fireEvent.dragLeave(dropZone);
    fireEvent.drop(dropZone, { dataTransfer: { files: [makeFile('dropped.owl')] } });

    expect(await screen.findByRole('dialog')).toBeInTheDocument();
    expect(screen.getByText('✓ dropped.owl')).toBeInTheDocument();
  });

  test('dropping with no file on the drop zone does nothing', async () => {
    renderPage();
    await screen.findByText('http://example.com/pca-rdl');
    const dropZone = screen.getByText('Drop PCA RDL file here').parentElement;

    fireEvent.drop(dropZone, { dataTransfer: { files: [] } });

    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
  });

  test('clicking the drop zone opens the native file picker', async () => {
    const user = userEvent.setup();
    renderPage();
    await screen.findByText('http://example.com/pca-rdl');
    const dropZone = screen.getByText('Drop PCA RDL file here').parentElement;
    const input = getFileInput(document);
    const clickSpy = jest.spyOn(input, 'click');

    await user.click(dropZone);

    expect(clickSpy).toHaveBeenCalled();
  });

  test('the Load Ontology button stays disabled until both Source and Named Graph are filled', async () => {
    const user = userEvent.setup();
    renderPage();
    await screen.findByText('http://example.com/pca-rdl');
    const input = getFileInput(document);
    fireEvent.change(input, { target: { files: [makeFile()] } });
    await screen.findByRole('dialog');

    const submitButton = screen.getByRole('button', { name: /load ontology/i });
    expect(submitButton).toBeDisabled();

    await user.type(screen.getByLabelText('Source'), 'POSCCAESAR');
    expect(submitButton).toBeDisabled();

    await user.type(screen.getByLabelText('Named Graph'), 'http://example.com/pca-rdl');
    expect(submitButton).toBeEnabled();
  });

  test('the Remove button clears the selected file from the drop zone', async () => {
    renderPage();
    await screen.findByText('http://example.com/pca-rdl');
    const input = getFileInput(document);
    fireEvent.change(input, { target: { files: [makeFile()] } });
    await screen.findByText('✓ ontology.ttl');

    fireEvent.click(screen.getByRole('button', { name: /remove/i, hidden: true }));

    await waitFor(() => expect(screen.queryByText('✓ ontology.ttl')).not.toBeInTheDocument());
  });

  test('cancelling the dialog closes it and clears the selected file', async () => {
    const user = userEvent.setup();
    renderPage();
    await screen.findByText('http://example.com/pca-rdl');
    const input = getFileInput(document);
    fireEvent.change(input, { target: { files: [makeFile()] } });
    await screen.findByRole('dialog');

    await user.click(screen.getByRole('button', { name: /cancel/i }));

    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());
    expect(screen.queryByText('✓ ontology.ttl')).not.toBeInTheDocument();
  });

  test('submitting a valid load sends multipart form data and shows a success message', async () => {
    jest.useFakeTimers({ legacyFakeTimers: false });
    const user = userEvent.setup({ delay: null, advanceTimers: jest.advanceTimersByTime });
    let progressCallback;
    ontologyAPI.loadOntology.mockImplementation((data, config) => {
      progressCallback = config.onUploadProgress;
      return Promise.resolve({
        data: { message: 'Ontology loaded.', replaced_classes: 3, checked_graphs: 2 },
      });
    });
    renderPage();
    await screen.findByText('http://example.com/pca-rdl');
    const input = getFileInput(document);
    const file = makeFile();
    fireEvent.change(input, { target: { files: [file] } });
    await screen.findByRole('dialog');

    await user.type(screen.getByLabelText('Source'), 'POSCCAESAR');
    await user.type(screen.getByLabelText('Named Graph'), 'http://example.com/pca-rdl');
    await user.click(screen.getByRole('button', { name: /load ontology/i }));

    await waitFor(() => expect(ontologyAPI.loadOntology).toHaveBeenCalledTimes(1));
    const [formData] = ontologyAPI.loadOntology.mock.calls[0];
    expect(formData.get('pca_file')).toBeInstanceOf(File);
    expect(formData.get('pca_file').name).toBe('ontology.ttl');
    expect(formData.get('source')).toBe('POSCCAESAR');
    expect(formData.get('named_graph')).toBe('http://example.com/pca-rdl');

    act(() => {
      progressCallback({ loaded: 50, total: 100 });
    });

    expect(await screen.findByText(
      'Ontology loaded. Cleaned 3 class(es) from 2 custom graph(s).'
    )).toBeInTheDocument();
    expect(toast.success).toHaveBeenCalledWith('Ontology loaded successfully!');

    ontologyAPI.getNamedGraphs.mockClear();
    await act(async () => {
      jest.advanceTimersByTime(1500);
    });

    await waitFor(() => expect(ontologyAPI.getNamedGraphs).toHaveBeenCalledTimes(1));
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());

    jest.useRealTimers();
  });

  test('a successful load without replaced classes shows the plain success message', async () => {
    jest.useFakeTimers({ legacyFakeTimers: false });
    const user = userEvent.setup({ delay: null, advanceTimers: jest.advanceTimersByTime });
    ontologyAPI.loadOntology.mockResolvedValue({
      data: { message: 'Ontology loaded.', replaced_classes: 0, checked_graphs: 0 },
    });
    renderPage();
    await screen.findByText('http://example.com/pca-rdl');
    const input = getFileInput(document);
    fireEvent.change(input, { target: { files: [makeFile()] } });
    await screen.findByRole('dialog');

    await user.type(screen.getByLabelText('Source'), 'POSCCAESAR');
    await user.type(screen.getByLabelText('Named Graph'), 'http://example.com/pca-rdl');
    await user.click(screen.getByRole('button', { name: /load ontology/i }));

    expect(await screen.findByText('Ontology loaded.')).toBeInTheDocument();

    jest.useRealTimers();
  });

  test('a failed load shows the error message from the API and re-enables the form', async () => {
    const user = userEvent.setup();
    ontologyAPI.loadOntology.mockRejectedValue({
      response: { data: { detail: 'GraphDB rejected the file.' } },
    });
    renderPage();
    await screen.findByText('http://example.com/pca-rdl');
    const input = getFileInput(document);
    fireEvent.change(input, { target: { files: [makeFile()] } });
    await screen.findByRole('dialog');

    await user.type(screen.getByLabelText('Source'), 'POSCCAESAR');
    await user.type(screen.getByLabelText('Named Graph'), 'http://example.com/pca-rdl');
    await user.click(screen.getByRole('button', { name: /load ontology/i }));

    expect(await screen.findByText('GraphDB rejected the file.')).toBeInTheDocument();
    expect(toast.error).toHaveBeenCalledWith('GraphDB rejected the file.');
    expect(screen.getByRole('dialog')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /load ontology/i })).toBeEnabled();
  });

  test('a failed load without a detail message shows the default error text', async () => {
    const user = userEvent.setup();
    ontologyAPI.loadOntology.mockRejectedValue(new Error('network error'));
    renderPage();
    await screen.findByText('http://example.com/pca-rdl');
    const input = getFileInput(document);
    fireEvent.change(input, { target: { files: [makeFile()] } });
    await screen.findByRole('dialog');

    await user.type(screen.getByLabelText('Source'), 'POSCCAESAR');
    await user.type(screen.getByLabelText('Named Graph'), 'http://example.com/pca-rdl');
    await user.click(screen.getByRole('button', { name: /load ontology/i }));

    expect(await screen.findByText('Failed to load ontology. Please try again.')).toBeInTheDocument();
    expect(toast.error).toHaveBeenCalledWith('Failed to load ontology. Please try again.');
  });

  test('pressing Escape while a load is in progress does not close the dialog', async () => {
    let resolveLoad;
    ontologyAPI.loadOntology.mockImplementation(() => new Promise((resolve) => { resolveLoad = resolve; }));
    const user = userEvent.setup();
    renderPage();
    await screen.findByText('http://example.com/pca-rdl');
    const input = getFileInput(document);
    fireEvent.change(input, { target: { files: [makeFile()] } });
    await screen.findByRole('dialog');

    await user.type(screen.getByLabelText('Source'), 'POSCCAESAR');
    await user.type(screen.getByLabelText('Named Graph'), 'http://example.com/pca-rdl');
    await user.click(screen.getByRole('button', { name: /load ontology/i }));
    await screen.findByText('PROCESSING');

    await user.keyboard('{Escape}');

    expect(screen.getByRole('dialog')).toBeInTheDocument();

    resolveLoad({ data: { message: 'Ontology loaded.', replaced_classes: 0, checked_graphs: 0 } });
    await screen.findByText('Ontology loaded.');
  });

  test('shows an upload progress bar while loading', async () => {
    let resolveLoad;
    ontologyAPI.loadOntology.mockImplementation(() => new Promise((resolve) => { resolveLoad = resolve; }));
    const user = userEvent.setup();
    renderPage();
    await screen.findByText('http://example.com/pca-rdl');
    const input = getFileInput(document);
    fireEvent.change(input, { target: { files: [makeFile()] } });
    await screen.findByRole('dialog');

    await user.type(screen.getByLabelText('Source'), 'POSCCAESAR');
    await user.type(screen.getByLabelText('Named Graph'), 'http://example.com/pca-rdl');
    await user.click(screen.getByRole('button', { name: /load ontology/i }));

    expect(await screen.findByText('PROCESSING')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /loading/i })).toBeDisabled();

    resolveLoad({ data: { message: 'Ontology loaded.', replaced_classes: 0, checked_graphs: 0 } });
    await screen.findByText('Ontology loaded.');
  });
});
