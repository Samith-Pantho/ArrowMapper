import React from 'react';
import { render, screen, waitFor, within, fireEvent } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { CompanyManagement } from '../pages/admin/CompanyManagement';
import { companiesAPI } from '../api/client';
import toast from 'react-hot-toast';

jest.mock('../api/client', () => ({
  companiesAPI: {
    getCompanies: jest.fn(),
    getCompany: jest.fn(),
    createCompany: jest.fn(),
    updateCompany: jest.fn(),
    deleteCompany: jest.fn(),
  },
}));

function infoButtonForRow(rowName) {
  const row = screen.getByText(rowName).closest('[role="row"]');
  return within(row).getByTestId('InfoOutlinedIcon').closest('button');
}

jest.mock('react-hot-toast', () => ({ error: jest.fn(), success: jest.fn() }));

// The enlarged layout dimensions below make the DataGrid render every column,
// which is more DOM work per render than the default 0x0 jsdom layout; give
// these interaction-heavy tests some headroom over the 5s default (and over a
// loaded machine running the full suite together).
jest.setTimeout(50000);

// jsdom does no real layout, so MUI DataGrid measures every element at 0x0 and
// only virtualizes in the first few columns (see DocumentDashboard.test.jsx).
// Give elements a realistic size so the grid renders every column, including
// the rightmost "Actions" column the Edit/Delete buttons live in.
beforeAll(() => {
  Object.defineProperty(HTMLElement.prototype, 'offsetWidth', {
    configurable: true,
    get() { return 1200; },
  });
  Object.defineProperty(HTMLElement.prototype, 'offsetHeight', {
    configurable: true,
    get() { return 800; },
  });
  Object.defineProperty(HTMLElement.prototype, 'clientWidth', {
    configurable: true,
    get() { return 1200; },
  });
  Object.defineProperty(HTMLElement.prototype, 'clientHeight', {
    configurable: true,
    get() { return 800; },
  });
});

const COMPANY_ONE = {
  company_id: 'c1',
  company_name: 'Acme Corp',
  contact_email: 'contact@acme.com',
  contact_phone: '555-1234',
  status: 'active',
};

const COMPANY_TWO = {
  company_id: 'c2',
  company_name: 'Beta LLC',
  contact_email: null,
  contact_phone: null,
  status: 'active',
};

function renderPage() {
  return render(<CompanyManagement />);
}

function editButtonForRow(rowName) {
  const row = screen.getByText(rowName).closest('[role="row"]');
  return within(row).getByTestId('EditIcon').closest('button');
}

function deleteButtonForRow(rowName) {
  const row = screen.getByText(rowName).closest('[role="row"]');
  return within(row).getByTestId('DeleteIcon').closest('button');
}

// MUI DataGrid's column headers carry an `aria-label` equal to their title
// (e.g. aria-label="Company Name" on the columnheader div), which makes
// screen.getByLabelText(/company name/i) ambiguous once the grid and a
// dialog are both on screen. Scope field lookups to the open dialog.
function dialogField(labelRe) {
  return within(screen.getByRole('dialog')).getByLabelText(labelRe);
}

beforeEach(() => {
  jest.clearAllMocks();
  companiesAPI.getCompanies.mockResolvedValue({ data: [COMPANY_ONE, COMPANY_TWO] });
});

describe('CompanyManagement', () => {
  test('fetches and renders companies on mount', async () => {
    renderPage();

    await waitFor(() => expect(companiesAPI.getCompanies).toHaveBeenCalledTimes(1));
    expect(await screen.findByText('Acme Corp')).toBeInTheDocument();
    expect(screen.getByText('Beta LLC')).toBeInTheDocument();
    expect(screen.getByText('contact@acme.com')).toBeInTheDocument();
    expect(screen.getByText('555-1234')).toBeInTheDocument();
  });

  test('renders placeholder dashes for missing contact email/phone', async () => {
    renderPage();

    await screen.findByText('Beta LLC');
    const row = screen.getByText('Beta LLC').closest('[role="row"]');
    expect(within(row).getAllByText('—').length).toBeGreaterThanOrEqual(2);
  });

  test('shows an error alert when the initial fetch fails', async () => {
    companiesAPI.getCompanies.mockRejectedValue(new Error('network down'));
    renderPage();

    expect(await screen.findByText('Failed to load companies.')).toBeInTheDocument();
  });

  test('shows an empty grid when there are no companies', async () => {
    companiesAPI.getCompanies.mockResolvedValue({ data: [] });
    renderPage();

    await waitFor(() => expect(companiesAPI.getCompanies).toHaveBeenCalled());
    expect(screen.queryByText('Acme Corp')).not.toBeInTheDocument();
  });

  test('tolerates a response with no data field', async () => {
    companiesAPI.getCompanies.mockResolvedValue({});
    renderPage();

    await waitFor(() => expect(companiesAPI.getCompanies).toHaveBeenCalled());
    expect(screen.queryByText('Acme Corp')).not.toBeInTheDocument();
  });

  test('dismissing the load-error alert clears it', async () => {
    const user = userEvent.setup();
    companiesAPI.getCompanies.mockRejectedValue(new Error('network down'));
    renderPage();
    await screen.findByText('Failed to load companies.');

    await user.click(screen.getByRole('button', { name: /close/i }));

    expect(screen.queryByText('Failed to load companies.')).not.toBeInTheDocument();
  });

  test('clicking refresh reloads the companies list', async () => {
    const user = userEvent.setup();
    renderPage();
    await screen.findByText('Acme Corp');

    await user.click(screen.getByRole('button', { name: /refresh/i }));

    await waitFor(() => expect(companiesAPI.getCompanies).toHaveBeenCalledTimes(2));
  });

  test('registers a new company successfully', async () => {
    const user = userEvent.setup();
    companiesAPI.createCompany.mockResolvedValue({
      data: { company_id: 'c3', company_name: 'Gamma Inc', contact_email: 'hi@gamma.com', contact_phone: '999', status: 'active' },
    });
    renderPage();
    await screen.findByText('Acme Corp');

    await user.click(screen.getByRole('button', { name: /register company/i }));
    expect(screen.getByRole('dialog')).toBeInTheDocument();
    expect(screen.getByText('Register New Company')).toBeInTheDocument();

    await user.type(dialogField(/company name/i), 'Gamma Inc');
    await user.type(dialogField(/contact email/i), 'hi@gamma.com');
    await user.type(dialogField(/contact phone/i), '999');
    await user.click(screen.getByRole('button', { name: /^register$/i }));

    await waitFor(() =>
      expect(companiesAPI.createCompany).toHaveBeenCalledWith({
        company_name: 'Gamma Inc',
        contact_email: 'hi@gamma.com',
        contact_phone: '999',
      })
    );
    expect(toast.success).toHaveBeenCalledWith('Company registered successfully.');
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());
    expect(await screen.findByText('Gamma Inc')).toBeInTheDocument();
  });

  test('shows a saving spinner and disables the dialog while the register request is in flight', async () => {
    const user = userEvent.setup();
    let resolveCreate;
    companiesAPI.createCompany.mockReturnValue(
      new Promise((resolve) => { resolveCreate = resolve; })
    );
    renderPage();
    await screen.findByText('Acme Corp');

    await user.click(screen.getByRole('button', { name: /register company/i }));
    await user.type(dialogField(/company name/i), 'Gamma Inc');
    await user.click(screen.getByRole('button', { name: /^register$/i }));

    expect(dialogField(/company name/i)).toBeDisabled();
    expect(screen.getByRole('button', { name: /cancel/i })).toBeDisabled();
    expect(screen.getByRole('button', { name: /^register$/i })).toBeDisabled();

    resolveCreate({
      data: { company_id: 'c3', company_name: 'Gamma Inc', contact_email: null, contact_phone: null, status: 'active' },
    });
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());
  });

  test('clicking the backdrop while saving does not close the register dialog', async () => {
    const user = userEvent.setup();
    let resolveCreate;
    companiesAPI.createCompany.mockReturnValue(
      new Promise((resolve) => { resolveCreate = resolve; })
    );
    renderPage();
    await screen.findByText('Acme Corp');

    await user.click(screen.getByRole('button', { name: /register company/i }));
    await user.type(dialogField(/company name/i), 'Gamma Inc');
    await user.click(screen.getByRole('button', { name: /^register$/i }));

    // Dispatch a click directly on the MUI backdrop to invoke the Dialog's
    // onClose handler (closeDialog) while `saving` is true, exercising its
    // "ignore close attempts mid-save" guard. userEvent's Escape-key path
    // doesn't reliably reach the modal's key handler once the button that
    // was clicked becomes disabled and loses focus.
    fireEvent.click(document.querySelector('.MuiBackdrop-root'));
    expect(screen.getByRole('dialog')).toBeInTheDocument();

    resolveCreate({
      data: { company_id: 'c3', company_name: 'Gamma Inc', contact_email: null, contact_phone: null, status: 'active' },
    });
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());
  });

  test('shows a deleting spinner and disables the confirm dialog while the delete request is in flight', async () => {
    const user = userEvent.setup();
    let resolveDelete;
    companiesAPI.deleteCompany.mockReturnValue(
      new Promise((resolve) => { resolveDelete = resolve; })
    );
    renderPage();
    await screen.findByText('Acme Corp');

    await user.click(deleteButtonForRow('Acme Corp'));
    await user.click(screen.getByRole('button', { name: /^delete$/i }));

    expect(screen.getByRole('button', { name: /cancel/i })).toBeDisabled();
    expect(screen.getByRole('button', { name: /^delete$/i })).toBeDisabled();

    resolveDelete({});
    await waitFor(() => expect(screen.queryByText('Delete Company')).not.toBeInTheDocument());
  });

  test('pressing Escape while deleting does not close the confirm dialog', async () => {
    const user = userEvent.setup();
    let resolveDelete;
    companiesAPI.deleteCompany.mockReturnValue(
      new Promise((resolve) => { resolveDelete = resolve; })
    );
    renderPage();
    await screen.findByText('Acme Corp');

    await user.click(deleteButtonForRow('Acme Corp'));
    await user.click(screen.getByRole('button', { name: /^delete$/i }));

    await user.keyboard('{Escape}');
    expect(screen.getByText('Delete Company')).toBeInTheDocument();

    resolveDelete({});
    await waitFor(() => expect(screen.queryByText('Delete Company')).not.toBeInTheDocument());
  });

  test('pressing Escape while not deleting closes the confirm dialog', async () => {
    const user = userEvent.setup();
    renderPage();
    await screen.findByText('Acme Corp');

    await user.click(deleteButtonForRow('Acme Corp'));
    expect(screen.getByText('Delete Company')).toBeInTheDocument();

    await user.keyboard('{Escape}');

    await waitFor(() => expect(screen.queryByText('Delete Company')).not.toBeInTheDocument());
    expect(companiesAPI.deleteCompany).not.toHaveBeenCalled();
  });

  test('shows a generic toast message when deletion fails without a detail', async () => {
    const user = userEvent.setup();
    companiesAPI.deleteCompany.mockRejectedValue(new Error('boom'));
    renderPage();
    await screen.findByText('Acme Corp');

    await user.click(deleteButtonForRow('Acme Corp'));
    await user.click(screen.getByRole('button', { name: /^delete$/i }));

    await waitFor(() => expect(toast.error).toHaveBeenCalledWith('Failed to delete company.'));
  });

  test('shows a validation error when registering without a company name', async () => {
    const user = userEvent.setup();
    renderPage();
    await screen.findByText('Acme Corp');

    await user.click(screen.getByRole('button', { name: /register company/i }));
    await user.click(screen.getByRole('button', { name: /^register$/i }));

    expect(await screen.findByText('Company name is required.')).toBeInTheDocument();
    expect(companiesAPI.createCompany).not.toHaveBeenCalled();
  });

  test('shows the API error message when registering fails', async () => {
    const user = userEvent.setup();
    companiesAPI.createCompany.mockRejectedValue({
      response: { data: { detail: 'A company with this name already exists.' } },
    });
    renderPage();
    await screen.findByText('Acme Corp');

    await user.click(screen.getByRole('button', { name: /register company/i }));
    await user.type(dialogField(/company name/i), 'Acme Corp');
    await user.click(screen.getByRole('button', { name: /^register$/i }));

    expect(await screen.findByText('A company with this name already exists.')).toBeInTheDocument();
    expect(screen.getByRole('dialog')).toBeInTheDocument();
  });

  test('cancelling the register dialog discards the form', async () => {
    const user = userEvent.setup();
    renderPage();
    await screen.findByText('Acme Corp');

    await user.click(screen.getByRole('button', { name: /register company/i }));
    await user.type(dialogField(/company name/i), 'Discarded Co');
    await user.click(screen.getByRole('button', { name: /cancel/i }));

    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());
    expect(companiesAPI.createCompany).not.toHaveBeenCalled();
  });

  test('edits an existing company successfully', async () => {
    const user = userEvent.setup();
    companiesAPI.updateCompany.mockResolvedValue({
      data: { company_id: 'c1', company_name: 'Acme Corporation', contact_email: 'contact@acme.com', contact_phone: '555-1234', status: 'active' },
    });
    renderPage();
    await screen.findByText('Acme Corp');

    await user.click(editButtonForRow('Acme Corp'));

    expect(screen.getByText('Edit Company')).toBeInTheDocument();
    const nameField = dialogField(/company name/i);
    expect(nameField).toHaveValue('Acme Corp');

    await user.clear(nameField);
    await user.type(nameField, 'Acme Corporation');
    await user.click(screen.getByRole('button', { name: /^save$/i }));

    await waitFor(() =>
      expect(companiesAPI.updateCompany).toHaveBeenCalledWith('c1', {
        company_name: 'Acme Corporation',
        contact_email: 'contact@acme.com',
        contact_phone: '555-1234',
      })
    );
    expect(toast.success).toHaveBeenCalledWith('Company updated successfully.');
    expect(await screen.findByText('Acme Corporation')).toBeInTheDocument();
  });

  test('clearing the contact fields on edit sends null and falls back to dashes in the row', async () => {
    const user = userEvent.setup();
    companiesAPI.updateCompany.mockResolvedValue({
      data: { company_id: 'c1', company_name: 'Acme Corp', contact_email: null, contact_phone: null, status: 'active' },
    });
    renderPage();
    await screen.findByText('Acme Corp');

    await user.click(editButtonForRow('Acme Corp'));
    await user.clear(dialogField(/contact email/i));
    await user.clear(dialogField(/contact phone/i));
    await user.click(screen.getByRole('button', { name: /^save$/i }));

    await waitFor(() =>
      expect(companiesAPI.updateCompany).toHaveBeenCalledWith('c1', {
        company_name: 'Acme Corp',
        contact_email: null,
        contact_phone: null,
      })
    );
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());
    const row = screen.getByText('Acme Corp').closest('[role="row"]');
    expect(within(row).getAllByText('—').length).toBeGreaterThanOrEqual(2);
  });

  test('shows the API error message when editing fails', async () => {
    const user = userEvent.setup();
    companiesAPI.updateCompany.mockRejectedValue({ response: { data: { detail: 'Update failed.' } } });
    renderPage();
    await screen.findByText('Acme Corp');

    await user.click(editButtonForRow('Acme Corp'));
    await user.click(screen.getByRole('button', { name: /^save$/i }));

    expect(await screen.findByText('Update failed.')).toBeInTheDocument();
  });

  test('shows a generic error message when saving fails without a detail', async () => {
    const user = userEvent.setup();
    companiesAPI.updateCompany.mockRejectedValue(new Error('boom'));
    renderPage();
    await screen.findByText('Acme Corp');

    await user.click(editButtonForRow('Acme Corp'));
    await user.click(screen.getByRole('button', { name: /^save$/i }));

    expect(await screen.findByText('Failed to save. Please try again.')).toBeInTheDocument();
  });

  test('deletes a company after confirming', async () => {
    const user = userEvent.setup();
    companiesAPI.deleteCompany.mockResolvedValue({});
    renderPage();
    await screen.findByText('Acme Corp');

    await user.click(deleteButtonForRow('Acme Corp'));

    expect(screen.getByText('Delete Company')).toBeInTheDocument();
    expect(screen.getByText(/are you sure you want to delete/i)).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: /^delete$/i }));

    await waitFor(() => expect(companiesAPI.deleteCompany).toHaveBeenCalledWith('c1'));
    expect(toast.success).toHaveBeenCalledWith('"Acme Corp" deleted.');
    await waitFor(() => expect(screen.queryByText('Acme Corp')).not.toBeInTheDocument());
  });

  test('cancelling the delete confirmation keeps the company', async () => {
    const user = userEvent.setup();
    renderPage();
    await screen.findByText('Acme Corp');

    await user.click(deleteButtonForRow('Acme Corp'));
    await user.click(screen.getByRole('button', { name: /cancel/i }));

    await waitFor(() => expect(screen.queryByText('Delete Company')).not.toBeInTheDocument());
    expect(companiesAPI.deleteCompany).not.toHaveBeenCalled();
    expect(screen.getByText('Acme Corp')).toBeInTheDocument();
  });

  test('shows a toast error when deletion fails and keeps the row', async () => {
    const user = userEvent.setup();
    companiesAPI.deleteCompany.mockRejectedValue({ response: { data: { detail: 'Cannot delete company with active documents.' } } });
    renderPage();
    await screen.findByText('Acme Corp');

    await user.click(deleteButtonForRow('Acme Corp'));
    await user.click(screen.getByRole('button', { name: /^delete$/i }));

    await waitFor(() =>
      expect(toast.error).toHaveBeenCalledWith('Cannot delete company with active documents.')
    );
    // The delete confirmation dialog stays open on failure (only success clears
    // deleteTarget), so "Acme Corp" now appears both in the dialog text and the
    // grid row. MUI marks the rest of the app aria-hidden while the dialog is
    // open, so pass `hidden: true` to still reach the (still-present) grid row.
    expect(within(screen.getByRole('grid', { hidden: true })).getByText('Acme Corp')).toBeInTheDocument();
  });

  describe('company detail dialog', () => {
    test('clicking the company name shows a loading spinner then the fetched details', async () => {
      const user = userEvent.setup();
      let resolveDetail;
      companiesAPI.getCompany.mockReturnValue(new Promise((resolve) => { resolveDetail = resolve; }));
      renderPage();
      await screen.findByText('Acme Corp');

      await user.click(screen.getByRole('button', { name: 'Acme Corp' }));

      expect(companiesAPI.getCompany).toHaveBeenCalledWith('c1');
      expect(screen.getByText('Company Details')).toBeInTheDocument();
      expect(screen.getByRole('progressbar')).toBeInTheDocument();

      resolveDetail({
        data: {
          company_name: 'Acme Corp', contact_email: 'contact@acme.com', contact_phone: '555-1234',
          status: 'active', created_at: '2026-01-05T10:00:00Z',
        },
      });

      await waitFor(() => expect(screen.queryByRole('progressbar')).not.toBeInTheDocument());
      const dialog = screen.getByRole('dialog');
      expect(within(dialog).getByText('active')).toBeInTheDocument();
      expect(within(dialog).getByText(new Date('2026-01-05T10:00:00Z').toLocaleString())).toBeInTheDocument();
    });

    test('opening details from the info icon button also fetches and shows them', async () => {
      const user = userEvent.setup();
      companiesAPI.getCompany.mockResolvedValue({
        data: { company_name: 'Beta LLC', contact_email: null, contact_phone: null, status: 'active', created_at: null },
      });
      renderPage();
      await screen.findByText('Beta LLC');

      await user.click(infoButtonForRow('Beta LLC'));

      expect(companiesAPI.getCompany).toHaveBeenCalledWith('c2');
      const dialog = await screen.findByRole('dialog');
      // Missing email/phone/created_at all fall back to an em dash.
      expect(within(dialog).getAllByText('—').length).toBeGreaterThanOrEqual(3);
    });

    test('shows the API-provided error message when loading details fails', async () => {
      const user = userEvent.setup();
      companiesAPI.getCompany.mockRejectedValue({ response: { data: { detail: 'Company not found.' } } });
      renderPage();
      await screen.findByText('Acme Corp');

      await user.click(screen.getByRole('button', { name: 'Acme Corp' }));

      expect(await screen.findByText('Company not found.')).toBeInTheDocument();
    });

    test('shows a generic error message when loading details fails without a detail', async () => {
      const user = userEvent.setup();
      companiesAPI.getCompany.mockRejectedValue(new Error('boom'));
      renderPage();
      await screen.findByText('Acme Corp');

      await user.click(screen.getByRole('button', { name: 'Acme Corp' }));

      expect(await screen.findByText('Failed to load company details.')).toBeInTheDocument();
    });

    test('closing the detail dialog clears its state', async () => {
      const user = userEvent.setup();
      companiesAPI.getCompany.mockResolvedValue({
        data: { company_name: 'Acme Corp', contact_email: 'contact@acme.com', contact_phone: '555-1234', status: 'active' },
      });
      renderPage();
      await screen.findByText('Acme Corp');

      await user.click(screen.getByRole('button', { name: 'Acme Corp' }));
      await screen.findByText('Company Details');

      await user.click(screen.getByRole('button', { name: /^close$/i }));

      await waitFor(() => expect(screen.queryByText('Company Details')).not.toBeInTheDocument());
    });
  });
});
