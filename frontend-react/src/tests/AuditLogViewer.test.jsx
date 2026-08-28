import React from 'react';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, Routes, Route } from 'react-router-dom';
import { AuditLogViewer } from '../pages/admin/AuditLogViewer';
import { auditAPI } from '../api/client';

jest.mock('../api/client', () => ({
  auditAPI: {
    getLogs: jest.fn(),
    getActions: jest.fn(),
    getTypes: jest.fn(),
    getUsers: jest.fn(),
  },
}));

// jsdom does no real layout, so MUI DataGrid measures every element at 0x0 and
// only virtualizes in the first few columns (see the note further down). Give
// elements a realistic size so the grid renders every column, including
// Action, Details/message, and IP Address — same technique as CompanyManagement.test.jsx.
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

const ONE_LOG_RESPONSE = {
  data: {
    logs: [
      {
        audit_log_id: 'a1',
        timestamp: '2026-01-05T10:00:00Z',
        user_name: 'Jonathan Doe',
        logType: 'success',
        actionType: 'LOGIN',
        message: 'User logged in',
        ipAddress: '10.0.0.1',
      },
    ],
    total: 1,
  },
};

const USER_OPTIONS = {
  data: [
    { user_id: 'u1', full_name: 'Jonathan Doe' },
    { user_id: 'u2', full_name: 'Alice Smith' },
  ],
};

beforeEach(() => {
  jest.clearAllMocks();
  auditAPI.getLogs.mockResolvedValue(ONE_LOG_RESPONSE);
  auditAPI.getActions.mockResolvedValue({ data: { actions: ['LOGIN', 'LOGOUT'] } });
  auditAPI.getTypes.mockResolvedValue({ data: { types: ['success', 'error', 'info'] } });
  auditAPI.getUsers.mockResolvedValue(USER_OPTIONS);
});

function renderPage() {
  return render(
    <MemoryRouter initialEntries={['/admin/audit']} future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
      <Routes>
        <Route path="/admin/audit" element={<AuditLogViewer />} />
      </Routes>
    </MemoryRouter>
  );
}

// Filter dropdown queries use getByRole('combobox', { name }) rather than
// getByLabelText because the DataGrid's own column headers share the same visible
// text ("Action", "Type", "User") as the filter labels, which makes plain
// label-text queries ambiguous.

describe('AuditLogViewer', () => {
  test('fetches logs, actions, types, and users on mount and renders the grid', async () => {
    renderPage();

    await waitFor(() => expect(auditAPI.getLogs).toHaveBeenCalled());
    expect(auditAPI.getActions).toHaveBeenCalled();
    expect(auditAPI.getTypes).toHaveBeenCalled();
    expect(auditAPI.getUsers).toHaveBeenCalled();

    expect(await screen.findByText('success')).toBeInTheDocument();
    expect(screen.getByText('Jo********oe')).toBeInTheDocument();
    expect(screen.getByText('1 total entries')).toBeInTheDocument();
    expect(screen.getByRole('columnheader', { name: 'Timestamp' })).toBeInTheDocument();
    expect(screen.getByRole('columnheader', { name: 'User' })).toBeInTheDocument();
    expect(screen.getByRole('columnheader', { name: 'Type' })).toBeInTheDocument();
  });

  test('calls getLogs unscoped (no user_id) with the default date range on first load', async () => {
    renderPage();

    await waitFor(() =>
      expect(auditAPI.getLogs).toHaveBeenCalledWith({
        skip: 0,
        limit: 50,
        from_date: '2026-01-01',
        to_date: expect.any(String),
      })
    );
  });

  test('renders the masked user name in the User column', async () => {
    renderPage();

    // "Jonathan Doe" (12 chars) -> first 2 + 8 asterisks + last 2
    expect(await screen.findByText('Jo********oe')).toBeInTheDocument();
  });

  test('renders masked user options in the User filter dropdown', async () => {
    const user = userEvent.setup();
    renderPage();
    await waitFor(() => expect(auditAPI.getUsers).toHaveBeenCalled());

    await user.click(screen.getByRole('combobox', { name: 'User' }));
    expect(await screen.findByRole('option', { name: 'All Users' })).toBeInTheDocument();
    expect(screen.getByRole('option', { name: 'Jo********oe' })).toBeInTheDocument();
    expect(screen.getByRole('option', { name: 'Al*******th' })).toBeInTheDocument();
  });

  test('renders the action and type filter options fetched from the API', async () => {
    const user = userEvent.setup();
    renderPage();
    await waitFor(() => expect(auditAPI.getActions).toHaveBeenCalled());

    await user.click(screen.getByRole('combobox', { name: 'Action' }));
    expect(await screen.findByRole('option', { name: 'LOGIN' })).toBeInTheDocument();
    expect(screen.getByRole('option', { name: 'LOGOUT' })).toBeInTheDocument();
    await user.click(screen.getByRole('option', { name: 'LOGIN' }));

    await user.click(screen.getByRole('combobox', { name: 'Type' }));
    expect(await screen.findByRole('option', { name: 'success' })).toBeInTheDocument();
    expect(screen.getByRole('option', { name: 'error' })).toBeInTheDocument();
    expect(screen.getByRole('option', { name: 'info' })).toBeInTheDocument();
  });

  test('applying filters re-fetches logs with the selected user, action, type, and dates', async () => {
    const user = userEvent.setup();
    renderPage();
    await waitFor(() => expect(auditAPI.getLogs).toHaveBeenCalledTimes(1));

    await user.click(screen.getByRole('combobox', { name: 'User' }));
    await user.click(await screen.findByRole('option', { name: 'Al*******th' }));

    await user.click(screen.getByRole('combobox', { name: 'Action' }));
    await user.click(await screen.findByRole('option', { name: 'LOGIN' }));

    await user.click(screen.getByRole('combobox', { name: 'Type' }));
    await user.click(await screen.findByRole('option', { name: 'error' }));

    const fromInput = screen.getByLabelText('From');
    await user.clear(fromInput);
    await user.type(fromInput, '2026-02-01');

    const toInput = screen.getByLabelText('To');
    await user.clear(toInput);
    await user.type(toInput, '2026-02-15');

    await user.click(screen.getByRole('button', { name: /apply/i }));

    await waitFor(() => expect(auditAPI.getLogs).toHaveBeenCalledTimes(2));
    expect(auditAPI.getLogs).toHaveBeenLastCalledWith({
      skip: 0,
      limit: 50,
      action_type: 'LOGIN',
      log_type: 'error',
      user_id: 'u2',
      from_date: '2026-02-01',
      to_date: '2026-02-15',
    });
  });

  test('changing page triggers a new API call for that page', async () => {
    const user = userEvent.setup();
    auditAPI.getLogs.mockResolvedValue({
      data: { logs: ONE_LOG_RESPONSE.data.logs, total: 200 },
    });
    renderPage();
    expect(await screen.findByText('success')).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: /go to next page/i }));

    await waitFor(() => expect(auditAPI.getLogs).toHaveBeenCalledTimes(2));
    expect(auditAPI.getLogs).toHaveBeenLastCalledWith(
      expect.objectContaining({ skip: 50, limit: 50 })
    );
  });

  test('shows an error alert and toast when the logs request fails', async () => {
    auditAPI.getLogs.mockRejectedValue({
      response: { data: { detail: 'Server exploded.' } },
    });
    renderPage();

    expect(await screen.findByRole('alert')).toHaveTextContent('Failed to load audit logs.');
  });

  test('dismissing the error alert clears it', async () => {
    const user = userEvent.setup();
    auditAPI.getLogs.mockRejectedValue({ response: { data: { detail: 'Server exploded.' } } });
    renderPage();

    const alert = await screen.findByRole('alert');
    expect(alert).toBeInTheDocument();

    const closeButton = screen.getByRole('button', { name: /close/i });
    await user.click(closeButton);

    await waitFor(() => expect(screen.queryByRole('alert')).not.toBeInTheDocument());
  });

  test('renders an empty state when there are no logs', async () => {
    auditAPI.getLogs.mockResolvedValue({ data: { logs: [], total: 0 } });
    renderPage();

    await waitFor(() => expect(auditAPI.getLogs).toHaveBeenCalled());
    expect(await screen.findByText('0 total entries')).toBeInTheDocument();
    expect(screen.queryByText('success')).not.toBeInTheDocument();
  });

  test('gracefully handles failures fetching filter options', async () => {
    auditAPI.getActions.mockRejectedValue(new Error('boom'));
    auditAPI.getTypes.mockRejectedValue(new Error('boom'));
    auditAPI.getUsers.mockRejectedValue(new Error('boom'));
    renderPage();

    await waitFor(() => expect(auditAPI.getLogs).toHaveBeenCalled());
    expect(await screen.findByText('success')).toBeInTheDocument();
  });

  test('renders a dash fallback for a missing user name and an unmapped log type', async () => {
    auditAPI.getLogs.mockResolvedValue({
      data: {
        logs: [
          {
            audit_log_id: 'a2',
            timestamp: null,
            user_name: null,
            logType: 'unknown-type',
            actionType: 'DELETE',
            message: '',
            ipAddress: '192.168.1.1',
          },
        ],
        total: 1,
      },
    });
    renderPage();

    expect(await screen.findByText('unknown-type')).toBeInTheDocument();
    expect(screen.getAllByText('—').length).toBeGreaterThan(0);
  });

  test('falls back to an "info" chip label when logType is falsy', async () => {
    auditAPI.getLogs.mockResolvedValue({
      data: {
        logs: [{
          audit_log_id: 'a3', timestamp: '2026-01-05T10:00:00Z', user_name: 'Jonathan Doe', logType: '',
          actionType: 'LOGIN', message: 'ok', ipAddress: '10.0.0.1',
        }],
        total: 1,
      },
    });
    renderPage();

    expect(await screen.findByText('info')).toBeInTheDocument();
  });

  test('tolerates responses that resolve without the expected actions/types/users fields', async () => {
    auditAPI.getActions.mockResolvedValue({ data: {} });
    auditAPI.getTypes.mockResolvedValue({ data: {} });
    auditAPI.getUsers.mockResolvedValue({ data: undefined });
    renderPage();

    await waitFor(() => expect(auditAPI.getLogs).toHaveBeenCalled());
    expect(await screen.findByText('success')).toBeInTheDocument();
  });

  test('clearing the From/To date filters and applying omits from_date/to_date from the request', async () => {
    const user = userEvent.setup();
    renderPage();
    await waitFor(() => expect(auditAPI.getLogs).toHaveBeenCalledTimes(1));

    await user.clear(screen.getByLabelText('From'));
    await user.clear(screen.getByLabelText('To'));
    await user.click(screen.getByRole('button', { name: /apply/i }));

    await waitFor(() => expect(auditAPI.getLogs).toHaveBeenCalledTimes(2));
    const lastCallParams = auditAPI.getLogs.mock.calls[1][0];
    expect(lastCallParams).not.toHaveProperty('from_date');
    expect(lastCallParams).not.toHaveProperty('to_date');
  });

  test('the type filter dropdown falls back to a default-colored chip for an unmapped type', async () => {
    const user = userEvent.setup();
    auditAPI.getTypes.mockResolvedValue({ data: { types: ['success', 'other'] } });
    renderPage();
    await waitFor(() => expect(auditAPI.getTypes).toHaveBeenCalled());

    await user.click(screen.getByRole('combobox', { name: 'Type' }));

    expect(await screen.findByRole('option', { name: 'other' })).toBeInTheDocument();
  });
});
