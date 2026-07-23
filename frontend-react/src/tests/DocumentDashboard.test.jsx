import React from 'react';
import { render, screen, waitFor, fireEvent } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, Routes, Route } from 'react-router-dom';
import { DocumentDashboard } from '../pages/DocumentDashboard';
import { useAuthStore } from '../store';
import { documentsAPI } from '../api/client';

// This suite runs many userEvent-driven interactions per test; give it headroom
// above the 5s default so it isn't flaky under a loaded CI machine.
jest.setTimeout(20000);

jest.mock('../api/client', () => ({
  documentsAPI: {
    getDocuments: jest.fn(),
    createDocument: jest.fn(),
    exportDocument: jest.fn(),
  },
}));

const AUTH_STATE = {
  user: { user_id: 'u1', full_name: 'Test User', company_name: 'Acme' },
  isAuthenticated: true,
  isAdmin: false,
  isSystemAdmin: false,
  isRestoring: false,
};

const ONE_DOC_RESPONSE = {
  data: {
    items: [
      {
        document_id: 'd1', document_name: 'Doc One', status: 'active',
        current_version: '1.0', last_modified: '2026-01-01T00:00:00Z',
        company_name: 'Acme', author_name: 'Test User',
      },
    ],
    total: 1,
  },
};

beforeEach(() => {
  jest.clearAllMocks();
  useAuthStore.setState(AUTH_STATE);
  documentsAPI.getDocuments.mockResolvedValue(ONE_DOC_RESPONSE);
});

function renderDashboard() {
  return render(
    <MemoryRouter initialEntries={['/documents']} future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
      <Routes>
        <Route path="/documents" element={<DocumentDashboard />} />
        <Route path="/documents/:id" element={<div>Document Detail Page</div>} />
      </Routes>
    </MemoryRouter>
  );
}

describe('DocumentDashboard', () => {
  test('renders the DataGrid with the expected columns', async () => {
    renderDashboard();

    await waitFor(() => expect(documentsAPI.getDocuments).toHaveBeenCalled());
    // jsdom has no real layout engine, so MUI DataGrid's column virtualization only
    // renders the columns that fit a 0-width viewport (the fixed-width ones); the
    // flex-based columns further right (Company, Author) never mount here. Assert on
    // the columns that reliably render plus the row data itself.
    expect(await screen.findByText('Doc One')).toBeInTheDocument();
    expect(screen.getByRole('columnheader', { name: 'Title' })).toBeInTheDocument();
    expect(screen.getByRole('columnheader', { name: 'Status' })).toBeInTheDocument();
    expect(screen.getByRole('columnheader', { name: 'Version' })).toBeInTheDocument();
  });

  test('renders the quick filter chips', async () => {
    renderDashboard();
    await waitFor(() => expect(documentsAPI.getDocuments).toHaveBeenCalled());

    expect(screen.getByText('All Documents')).toBeInTheDocument();
    expect(screen.getByText('My Documents')).toBeInTheDocument();
    expect(screen.getByText('Company Templates')).toBeInTheDocument();
    expect(screen.getByText('Recent')).toBeInTheDocument();
  });

  test('clicking New Document opens a dialog with a title field', async () => {
    const user = userEvent.setup();
    renderDashboard();
    await waitFor(() => expect(documentsAPI.getDocuments).toHaveBeenCalled());

    await user.click(screen.getByRole('button', { name: /new document/i }));

    expect(screen.getByRole('dialog')).toBeInTheDocument();
    expect(screen.getByLabelText(/document title/i)).toBeInTheDocument();
  });

  test('creating a document with a duplicate name shows a 409 error', async () => {
    const user = userEvent.setup();
    documentsAPI.createDocument.mockRejectedValue({
      response: { status: 409, data: { detail: 'A document with this name already exists.' } },
    });
    renderDashboard();
    await waitFor(() => expect(documentsAPI.getDocuments).toHaveBeenCalled());

    await user.click(screen.getByRole('button', { name: /new document/i }));
    await user.type(screen.getByLabelText(/document title/i), 'Doc One');
    await user.click(screen.getByRole('button', { name: /^create$/i }));

    expect(await screen.findByText('A document with this name already exists.')).toBeInTheDocument();
  });

  test('changing page triggers a new API call for that page', async () => {
    const user = userEvent.setup();
    documentsAPI.getDocuments.mockResolvedValue({
      data: { items: ONE_DOC_RESPONSE.data.items, total: 25 },
    });
    renderDashboard();
    expect(await screen.findByText('Doc One')).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: /go to next page/i }));

    await waitFor(() => expect(documentsAPI.getDocuments).toHaveBeenCalledTimes(2));
    expect(documentsAPI.getDocuments).toHaveBeenLastCalledWith(1, 20, undefined, undefined, undefined, undefined);
  });

  test('typing in the search box re-fetches with the query param', async () => {
    const user = userEvent.setup();
    renderDashboard();
    await waitFor(() => expect(documentsAPI.getDocuments).toHaveBeenCalledTimes(1));

    await user.type(screen.getByPlaceholderText(/search documents by title/i), 'Pump');

    await waitFor(() =>
      expect(documentsAPI.getDocuments).toHaveBeenLastCalledWith(0, 20, undefined, 'Pump', undefined, undefined)
    );
  });

  test('shows an error alert when the document list fails to load', async () => {
    documentsAPI.getDocuments.mockRejectedValueOnce(new Error('network down'));
    renderDashboard();

    expect(await screen.findByText('Unable to load documents.')).toBeInTheDocument();
  });

  test('clicking a document row navigates to its detail page', async () => {
    const user = userEvent.setup();
    renderDashboard();
    await screen.findByText('Doc One');

    await user.click(screen.getByText('Doc One'));

    expect(await screen.findByText('Document Detail Page')).toBeInTheDocument();
  });

  test('shows "Showing 0 documents" when the API reports a zero total', async () => {
    documentsAPI.getDocuments.mockResolvedValueOnce({
      data: { items: ONE_DOC_RESPONSE.data.items, total: 0 },
    });
    renderDashboard();

    expect(await screen.findByText('Showing 0 documents')).toBeInTheDocument();
  });

  test('clicking the Recent chip filters out documents older than 7 days', async () => {
    const user = userEvent.setup();
    const recentDoc = {
      document_id: 'd-recent', document_name: 'Recent Doc', status: 'active',
      current_version: '1.0', last_modified: new Date().toISOString(),
      company_name: 'Acme', author_name: 'Test User',
    };
    const oldDoc = {
      document_id: 'd-old', document_name: 'Old Doc', status: 'active',
      current_version: '1.0', last_modified: '2020-01-01T00:00:00Z',
      company_name: 'Acme', author_name: 'Test User',
    };
    documentsAPI.getDocuments.mockResolvedValueOnce({ data: { items: [recentDoc, oldDoc], total: 2 } });
    renderDashboard();
    await screen.findByText('Recent Doc');
    expect(screen.getByText('Old Doc')).toBeInTheDocument();

    await user.click(screen.getByText('Recent'));

    expect(screen.getByText('Recent Doc')).toBeInTheDocument();
    expect(screen.queryByText('Old Doc')).not.toBeInTheDocument();
  });

  test('selecting a status filter re-fetches documents scoped to that status', async () => {
    const user = userEvent.setup();
    renderDashboard();
    await waitFor(() => expect(documentsAPI.getDocuments).toHaveBeenCalledTimes(1));

    await user.click(screen.getByRole('button', { name: /filters/i }));
    await user.click(screen.getByRole('combobox', { name: 'Status' }));
    await user.click(await screen.findByRole('option', { name: 'Active' }));

    await waitFor(() =>
      expect(documentsAPI.getDocuments).toHaveBeenLastCalledWith(0, 20, 'active', undefined, undefined, undefined)
    );
  });

  test('selecting a company filter narrows the visible rows client-side', async () => {
    const user = userEvent.setup();
    const acmeDoc = {
      document_id: 'd-acme', document_name: 'Acme Doc', status: 'active',
      current_version: '1.0', last_modified: '2026-01-01T00:00:00Z',
      company_name: 'Acme', author_name: 'Test User',
    };
    const otherDoc = {
      document_id: 'd-other', document_name: 'Other Doc', status: 'active',
      current_version: '1.0', last_modified: '2026-01-01T00:00:00Z',
      company_name: 'OtherCo', author_name: 'Someone Else',
    };
    documentsAPI.getDocuments.mockResolvedValueOnce({ data: { items: [acmeDoc, otherDoc], total: 2 } });
    renderDashboard();
    await screen.findByText('Acme Doc');
    expect(screen.getByText('Other Doc')).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: /filters/i }));
    await user.click(screen.getByRole('combobox', { name: 'Company' }));
    await user.click(await screen.findByRole('option', { name: 'OtherCo' }));

    expect(screen.queryByText('Acme Doc')).not.toBeInTheDocument();
    expect(screen.getByText('Other Doc')).toBeInTheDocument();
  });

  test('setting date filters re-fetches with those dates, and Clear resets everything', async () => {
    const user = userEvent.setup();
    renderDashboard();
    await waitFor(() => expect(documentsAPI.getDocuments).toHaveBeenCalledTimes(1));

    await user.click(screen.getByRole('button', { name: /filters/i }));
    fireEvent.change(screen.getByLabelText('From'), { target: { value: '2026-01-01' } });
    await waitFor(() =>
      expect(documentsAPI.getDocuments).toHaveBeenLastCalledWith(0, 20, undefined, undefined, '2026-01-01', undefined)
    );

    fireEvent.change(screen.getByLabelText('To'), { target: { value: '2026-01-31' } });
    await waitFor(() =>
      expect(documentsAPI.getDocuments).toHaveBeenLastCalledWith(0, 20, undefined, undefined, '2026-01-01', '2026-01-31')
    );

    await user.click(screen.getByRole('button', { name: /^clear$/i }));

    // Clear also closes the filter popover (handleCloseFilters), so re-open it to
    // confirm the date fields were actually reset rather than just hidden.
    await waitFor(() =>
      expect(documentsAPI.getDocuments).toHaveBeenLastCalledWith(0, 20, undefined, undefined, undefined, undefined)
    );
    await user.click(screen.getByRole('button', { name: /filters/i }));
    expect(screen.getByLabelText('From')).toHaveValue('');
    expect(screen.getByLabelText('To')).toHaveValue('');
  });

  // Note: the "actions" column (Copy JSON / Download JSON buttons), and the
  // Last Modified / Company / Author columns, never mount in this jsdom test
  // environment. MUI DataGrid v6 sizes itself from `getComputedStyle(mainEl).width`
  // (see @mui/x-data-grid's useGridDimensions), and jsdom performs no real layout,
  // so that always resolves to 0 and only the few leftmost columns whose combined
  // width fits are virtualized in — matching the pre-existing comment on the first
  // test in this file. handleCopyDocument/handleDownloadDocument/triggerJsonDownload
  // are only reachable from those action buttons, so they can't be exercised via
  // real user interaction here without destabilizing the grid for every other test
  // (verified: forcing a wider getBoundingClientRect on .MuiDataGrid* elements does
  // not change the outcome, since sizing goes through getComputedStyle instead).

  test('Cancel resets the new document dialog fields', async () => {
    const user = userEvent.setup();
    renderDashboard();
    await waitFor(() => expect(documentsAPI.getDocuments).toHaveBeenCalled());

    await user.click(screen.getByRole('button', { name: /new document/i }));
    await user.type(screen.getByLabelText(/document title/i), 'Draft Name');
    await user.click(screen.getByRole('button', { name: /^cancel$/i }));

    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());

    await user.click(screen.getByRole('button', { name: /new document/i }));
    expect(screen.getByLabelText(/document title/i)).toHaveValue('');
  });

  test('pressing Escape closes the new document dialog via the Dialog onClose', async () => {
    const user = userEvent.setup();
    renderDashboard();
    await waitFor(() => expect(documentsAPI.getDocuments).toHaveBeenCalled());

    await user.click(screen.getByRole('button', { name: /new document/i }));
    expect(screen.getByRole('dialog')).toBeInTheDocument();

    await user.keyboard('{Escape}');

    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());
  });

  test('creating a document successfully navigates to its detail page', async () => {
    const user = userEvent.setup();
    documentsAPI.createDocument.mockResolvedValue({ data: { document_id: 'new-doc-1' } });
    renderDashboard();
    await waitFor(() => expect(documentsAPI.getDocuments).toHaveBeenCalled());

    await user.click(screen.getByRole('button', { name: /new document/i }));
    await user.type(screen.getByLabelText(/document title/i), 'Brand New Doc');
    await user.click(screen.getByRole('button', { name: /^create$/i }));

    await waitFor(() =>
      expect(documentsAPI.createDocument).toHaveBeenCalledWith({ document_name: 'Brand New Doc' })
    );
    expect(await screen.findByText('Document Detail Page')).toBeInTheDocument();
  });

  test('a non-409 create failure shows the API-provided error message', async () => {
    const user = userEvent.setup();
    documentsAPI.createDocument.mockRejectedValue({
      response: { status: 500, data: { detail: 'Server exploded' } },
    });
    renderDashboard();
    await waitFor(() => expect(documentsAPI.getDocuments).toHaveBeenCalled());

    await user.click(screen.getByRole('button', { name: /new document/i }));
    await user.type(screen.getByLabelText(/document title/i), 'Doc X');
    await user.click(screen.getByRole('button', { name: /^create$/i }));

    expect(await screen.findByText('Server exploded')).toBeInTheDocument();
  });

  test('a create failure with no detail falls back to a generic error message', async () => {
    const user = userEvent.setup();
    documentsAPI.createDocument.mockRejectedValue(new Error('boom'));
    renderDashboard();
    await waitFor(() => expect(documentsAPI.getDocuments).toHaveBeenCalled());

    await user.click(screen.getByRole('button', { name: /new document/i }));
    await user.type(screen.getByLabelText(/document title/i), 'Doc Y');
    await user.click(screen.getByRole('button', { name: /^create$/i }));

    expect(await screen.findByText('Failed to create document.')).toBeInTheDocument();
  });
});
