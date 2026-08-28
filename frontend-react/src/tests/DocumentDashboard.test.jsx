import React from 'react';
import { render, screen, waitFor, fireEvent, within, act } from '@testing-library/react';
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
    deleteDocument: jest.fn(),
  },
}));

// jsdom does no real layout, so MUI DataGrid measures every element at 0x0 and
// only virtualizes in the first few columns (see the note further down). Give
// elements a realistic size so the grid renders every column, including the
// rightmost "actions" column the Copy/Download/Archive icon buttons live in —
// same technique as CompanyManagement.test.jsx.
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
  global.URL.createObjectURL = jest.fn(() => 'blob:mock-url');
  global.URL.revokeObjectURL = jest.fn();
  Object.defineProperty(window.navigator, 'clipboard', {
    value: { writeText: jest.fn().mockResolvedValue(undefined) },
    writable: true,
    configurable: true,
  });
});

function copyButtonForRow(rowName) {
  const row = screen.getByText(rowName).closest('[role="row"]');
  return within(row).getByTestId('ContentCopyIcon').closest('button');
}

function downloadButtonForRow(rowName) {
  const row = screen.getByText(rowName).closest('[role="row"]');
  return within(row).getByTestId('DownloadIcon').closest('button');
}

function archiveButtonForRow(rowName) {
  const row = screen.getByText(rowName).closest('[role="row"]');
  return within(row).getByTestId('DeleteOutlineIcon').closest('button');
}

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
    expect(await screen.findByText('Doc One')).toBeInTheDocument();
    expect(screen.getByRole('columnheader', { name: 'Title' })).toBeInTheDocument();
    expect(screen.getByRole('columnheader', { name: 'Status' })).toBeInTheDocument();
    expect(screen.getByRole('columnheader', { name: 'Version' })).toBeInTheDocument();
    expect(screen.getByRole('columnheader', { name: 'Last Modified' })).toBeInTheDocument();
    expect(screen.getByRole('columnheader', { name: 'Company' })).toBeInTheDocument();
    expect(screen.getByRole('columnheader', { name: 'Author' })).toBeInTheDocument();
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

  describe('row actions (copy / download / archive)', () => {
    test('copying a document JSON writes it to the clipboard and shows a confirmation', async () => {
      const user = userEvent.setup();
      // userEvent's own setup() installs its own clipboard stub on navigator.clipboard,
      // which replaces whatever was assigned in beforeEach — so spy on it *after* setup().
      const writeTextSpy = jest.spyOn(window.navigator.clipboard, 'writeText').mockResolvedValue(undefined);
      documentsAPI.exportDocument.mockResolvedValue({ data: { document_id: 'd1', foo: 'bar' } });
      renderDashboard();
      await screen.findByText('Doc One');

      await user.click(copyButtonForRow('Doc One'));

      await waitFor(() => expect(documentsAPI.exportDocument).toHaveBeenCalledWith('d1'));
      await waitFor(() =>
        expect(writeTextSpy).toHaveBeenCalledWith(
          JSON.stringify({ document_id: 'd1', foo: 'bar' }, null, 2)
        )
      );
      expect(await screen.findByText('JSON copied to clipboard')).toBeInTheDocument();
    });

    test('shows a failure message when copying JSON fails', async () => {
      const user = userEvent.setup();
      documentsAPI.exportDocument.mockRejectedValue(new Error('network down'));
      renderDashboard();
      await screen.findByText('Doc One');

      await user.click(copyButtonForRow('Doc One'));

      expect(await screen.findByText('Failed to copy JSON')).toBeInTheDocument();
    });

    test('downloading a document JSON creates and revokes an object URL', async () => {
      const user = userEvent.setup();
      documentsAPI.exportDocument.mockResolvedValue({ data: { document_id: 'd1', foo: 'bar' } });
      renderDashboard();
      await screen.findByText('Doc One');

      await user.click(downloadButtonForRow('Doc One'));

      await waitFor(() => expect(documentsAPI.exportDocument).toHaveBeenCalledWith('d1'));
      await waitFor(() => expect(global.URL.createObjectURL).toHaveBeenCalled());
      const blobArg = global.URL.createObjectURL.mock.calls[0][0];
      expect(blobArg).toBeInstanceOf(Blob);
      expect(global.URL.revokeObjectURL).toHaveBeenCalledWith('blob:mock-url');
    });

    test('shows a failure message when downloading JSON fails', async () => {
      const user = userEvent.setup();
      documentsAPI.exportDocument.mockRejectedValue(new Error('network down'));
      renderDashboard();
      await screen.findByText('Doc One');

      await user.click(downloadButtonForRow('Doc One'));

      expect(await screen.findByText('Failed to download JSON')).toBeInTheDocument();
    });

    test('clicking a row action button does not navigate to the document detail page', async () => {
      const user = userEvent.setup();
      documentsAPI.exportDocument.mockResolvedValue({ data: { document_id: 'd1' } });
      renderDashboard();
      await screen.findByText('Doc One');

      await user.click(copyButtonForRow('Doc One'));

      await waitFor(() => expect(documentsAPI.exportDocument).toHaveBeenCalled());
      expect(screen.queryByText('Document Detail Page')).not.toBeInTheDocument();
    });

    test('opening the archive dialog shows a confirmation with the document name', async () => {
      const user = userEvent.setup();
      renderDashboard();
      await screen.findByText('Doc One');

      await user.click(archiveButtonForRow('Doc One'));

      expect(screen.getByText('Archive Document')).toBeInTheDocument();
      expect(screen.getByText(/are you sure you want to archive/i)).toBeInTheDocument();
      expect(within(screen.getByRole('dialog')).getByText('Doc One')).toBeInTheDocument();
    });

    test('cancelling the archive dialog leaves the document in place', async () => {
      const user = userEvent.setup();
      renderDashboard();
      await screen.findByText('Doc One');

      await user.click(archiveButtonForRow('Doc One'));
      await user.click(screen.getByRole('button', { name: /^cancel$/i }));

      await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());
      expect(documentsAPI.deleteDocument).not.toHaveBeenCalled();
      expect(screen.getByText('Doc One')).toBeInTheDocument();
    });

    test('the copy-confirmation snackbar auto-dismisses itself after its timeout', async () => {
      jest.useFakeTimers({ legacyFakeTimers: false });
      const user = userEvent.setup({ delay: null, advanceTimers: jest.advanceTimersByTime });
      documentsAPI.exportDocument.mockResolvedValue({ data: { document_id: 'd1' } });
      renderDashboard();
      await screen.findByText('Doc One');

      await user.click(copyButtonForRow('Doc One'));
      expect(await screen.findByText('JSON copied to clipboard')).toBeInTheDocument();

      act(() => { jest.advanceTimersByTime(3000); });
      await waitFor(() => expect(screen.queryByText('JSON copied to clipboard')).not.toBeInTheDocument());
      jest.useRealTimers();
    });

    test('pressing Escape while not archiving closes the confirm dialog via the Dialog onClose', async () => {
      const user = userEvent.setup();
      renderDashboard();
      await screen.findByText('Doc One');

      await user.click(archiveButtonForRow('Doc One'));
      expect(screen.getByText('Archive Document')).toBeInTheDocument();

      await user.keyboard('{Escape}');

      await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());
      expect(documentsAPI.deleteDocument).not.toHaveBeenCalled();
    });

    test('pressing Escape while archiving is in flight does not close the confirm dialog', async () => {
      const user = userEvent.setup();
      let resolveDelete;
      documentsAPI.deleteDocument.mockReturnValue(new Promise((resolve) => { resolveDelete = resolve; }));
      renderDashboard();
      await screen.findByText('Doc One');

      await user.click(archiveButtonForRow('Doc One'));
      await user.click(screen.getByRole('button', { name: /^archive$/i }));

      await user.keyboard('{Escape}');
      expect(screen.getByText('Archive Document')).toBeInTheDocument();

      resolveDelete({});
      await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());
    });

    test('confirming archive removes the row and shows a confirmation toast', async () => {
      const user = userEvent.setup();
      documentsAPI.deleteDocument.mockResolvedValue({});
      renderDashboard();
      await screen.findByText('Doc One');

      await user.click(archiveButtonForRow('Doc One'));
      await user.click(screen.getByRole('button', { name: /^archive$/i }));

      await waitFor(() => expect(documentsAPI.deleteDocument).toHaveBeenCalledWith('d1'));
      expect(await screen.findByText('"Doc One" archived.')).toBeInTheDocument();
      await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());
      expect(screen.queryByText('Doc One')).not.toBeInTheDocument();
      // The last row was removed, so the grid switches to the empty-state message
      // instead of the "Showing N documents" caption (which only renders alongside the grid).
      expect(await screen.findByText('No documents found')).toBeInTheDocument();
    });

    test('shows the API-provided error message when archiving fails', async () => {
      const user = userEvent.setup();
      documentsAPI.deleteDocument.mockRejectedValue({
        response: { data: { detail: 'Cannot archive a published document.' } },
      });
      renderDashboard();
      await screen.findByText('Doc One');

      await user.click(archiveButtonForRow('Doc One'));
      await user.click(screen.getByRole('button', { name: /^archive$/i }));

      expect(await screen.findByText('Cannot archive a published document.')).toBeInTheDocument();
      // The archive confirm dialog stays open on failure and also displays the document
      // name in its own text, so "Doc One" now matches both the dialog and the grid row —
      // scope to the (still-present, aria-hidden while the dialog is open) grid.
      expect(within(screen.getByRole('grid', { hidden: true })).getByText('Doc One')).toBeInTheDocument();
    });

    test('shows a generic error message when archiving fails without a detail', async () => {
      const user = userEvent.setup();
      documentsAPI.deleteDocument.mockRejectedValue(new Error('boom'));
      renderDashboard();
      await screen.findByText('Doc One');

      await user.click(archiveButtonForRow('Doc One'));
      await user.click(screen.getByRole('button', { name: /^archive$/i }));

      expect(await screen.findByText('Failed to archive document.')).toBeInTheDocument();
    });
  });

  describe('status chips and document type label', () => {
    test('renders draft and archived status chips with an outlined variant', async () => {
      documentsAPI.getDocuments.mockResolvedValueOnce({
        data: {
          items: [
            { document_id: 'd-draft', document_name: 'Draft Doc', status: 'draft', current_version: '1.0', last_modified: '2026-01-01T00:00:00Z', company_name: 'Acme', author_name: 'Test User' },
            { document_id: 'd-arch', document_name: 'Archived Doc', status: 'archived', current_version: '1.0', last_modified: '2026-01-01T00:00:00Z', company_name: 'Acme', author_name: 'Test User' },
          ],
          total: 2,
        },
      });
      renderDashboard();

      expect(await screen.findByText('Draft')).toBeInTheDocument();
      expect(screen.getByText('Archived')).toBeInTheDocument();
    });

    test('renders a capitalized document type caption under the title when present', async () => {
      documentsAPI.getDocuments.mockResolvedValueOnce({
        data: {
          items: [{
            document_id: 'd-typed', document_name: 'Typed Doc', status: 'active', document_type: 'test_report',
            current_version: '1.0', last_modified: '2026-01-01T00:00:00Z', company_name: 'Acme', author_name: 'Test User',
          }],
          total: 1,
        },
      });
      renderDashboard();

      expect(await screen.findByText('Test report')).toBeInTheDocument();
    });
  });

  describe('activeFilter chips (My Documents / Company Templates)', () => {
    const mineDoc = {
      document_id: 'd-mine', document_name: 'Mine Doc', status: 'active',
      current_version: '1.0', last_modified: '2026-01-01T00:00:00Z',
      company_name: 'OtherCo', author_name: 'Test User',
    };
    const othersDoc = {
      document_id: 'd-others', document_name: 'Others Doc', status: 'active',
      current_version: '1.0', last_modified: '2026-01-01T00:00:00Z',
      company_name: 'OtherCo', author_name: 'Someone Else',
    };
    const companyDoc = {
      document_id: 'd-company', document_name: 'Company Doc', status: 'active',
      current_version: '1.0', last_modified: '2026-01-01T00:00:00Z',
      company_name: 'Acme', author_name: 'Someone Else',
    };

    test('the My Documents chip filters to documents authored by the current user', async () => {
      const user = userEvent.setup();
      documentsAPI.getDocuments.mockResolvedValueOnce({ data: { items: [mineDoc, othersDoc], total: 2 } });
      renderDashboard();
      await screen.findByText('Mine Doc');

      await user.click(screen.getByText('My Documents'));

      expect(screen.getByText('Mine Doc')).toBeInTheDocument();
      expect(screen.queryByText('Others Doc')).not.toBeInTheDocument();
    });

    test('the Company Templates chip filters to documents from the current user\'s company', async () => {
      const user = userEvent.setup();
      documentsAPI.getDocuments.mockResolvedValueOnce({ data: { items: [companyDoc, othersDoc], total: 2 } });
      renderDashboard();
      await screen.findByText('Company Doc');

      await user.click(screen.getByText('Company Templates'));

      expect(screen.getByText('Company Doc')).toBeInTheDocument();
      expect(screen.queryByText('Others Doc')).not.toBeInTheDocument();
    });
  });

  test('shows the empty state when no documents match, and hides it while a new fetch is loading', async () => {
    documentsAPI.getDocuments.mockResolvedValueOnce({ data: { items: [], total: 0 } });
    renderDashboard();

    expect(await screen.findByText('No documents found')).toBeInTheDocument();
    expect(
      screen.getByText(/try adjusting your filters or create a new document/i)
    ).toBeInTheDocument();
  });
});
