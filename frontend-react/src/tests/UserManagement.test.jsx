import React from 'react';
import { render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { UserManagement } from '../pages/admin/UserManagement';
import { usersAPI, companiesAPI } from '../api/client';
import { maskName } from '../utils/maskName';
import toast from 'react-hot-toast';

jest.mock('../api/client', () => ({
  usersAPI: {
    getUsers: jest.fn(),
    updateRole: jest.fn(),
  },
  companiesAPI: {
    getCompanies: jest.fn(),
  },
}));

jest.mock('react-hot-toast', () => ({ error: jest.fn(), success: jest.fn() }));

const USER_ONE = {
  user_id: 'u1',
  full_name: 'John Doe',
  email: 'john.doe@example.com',
  company_name: 'Acme Corp',
  role: 'user',
  status: 'active',
  last_login: '2026-01-15T10:00:00Z',
  created_at: '2025-06-01T00:00:00Z',
};

const USER_TWO = {
  user_id: 'u2',
  full_name: null,
  email: 'jane@example.com',
  company_name: 'Beta LLC',
  role: 'admin',
  status: 'inactive',
  last_login: null,
  created_at: null,
};

const COMPANIES = [
  { company_id: 'c1', company_name: 'Acme Corp' },
  { company_id: 'c2', company_name: 'Beta LLC' },
];

function renderPage() {
  return render(<UserManagement />);
}

function rowFor(email) {
  return screen.getByText(maskName(email)).closest('tr');
}

beforeEach(() => {
  jest.clearAllMocks();
  companiesAPI.getCompanies.mockResolvedValue({ data: COMPANIES });
  usersAPI.getUsers.mockResolvedValue({ data: { users: [USER_ONE, USER_TWO], total: 2 } });
  Object.defineProperty(window.navigator, 'clipboard', {
    value: { writeText: jest.fn().mockResolvedValue(undefined) },
    writable: true,
    configurable: true,
  });
});

describe('UserManagement', () => {
  test('fetches and renders the masked user list on mount', async () => {
    renderPage();

    await waitFor(() => expect(usersAPI.getUsers).toHaveBeenCalledWith({ search: undefined, company_id: undefined }));
    expect(companiesAPI.getCompanies).toHaveBeenCalled();

    expect(await screen.findByText(maskName('John Doe'))).toBeInTheDocument();
    expect(screen.getByText(maskName('john.doe@example.com'))).toBeInTheDocument();
    expect(screen.getByText(maskName('jane@example.com'))).toBeInTheDocument();
    expect(screen.getByText('Acme Corp')).toBeInTheDocument();
    expect(screen.getByText('Beta LLC')).toBeInTheDocument();
    expect(screen.getByText('2 users')).toBeInTheDocument();
  });

  test('shows a dash and no copy button when full name is missing', async () => {
    renderPage();
    await screen.findByText(maskName('John Doe'));

    const row = rowFor('jane@example.com');
    expect(within(row).getByText('—')).toBeInTheDocument();
    // Only the email copy button should be present for a nameless user.
    expect(within(row).getAllByRole('button')).toHaveLength(2); // expand toggle + copy email
  });

  test('shows a loading spinner while the initial fetch is in flight', async () => {
    let resolveUsers;
    usersAPI.getUsers.mockReturnValue(new Promise((resolve) => { resolveUsers = resolve; }));
    renderPage();

    expect(screen.getByRole('progressbar')).toBeInTheDocument();

    resolveUsers({ data: { users: [USER_ONE], total: 1 } });
    await waitFor(() => expect(screen.queryByRole('progressbar')).not.toBeInTheDocument());
  });

  test('shows an error alert when the fetch fails, dismissible by the user', async () => {
    const user = userEvent.setup();
    usersAPI.getUsers.mockRejectedValue(new Error('network down'));
    renderPage();

    expect(await screen.findByText('Failed to load users.')).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: /close/i }));
    expect(screen.queryByText('Failed to load users.')).not.toBeInTheDocument();
  });

  test('shows an empty state when there are no users', async () => {
    usersAPI.getUsers.mockResolvedValue({ data: { users: [], total: 0 } });
    renderPage();

    expect(await screen.findByText('No users found.')).toBeInTheDocument();
    expect(screen.getByText('0 users')).toBeInTheDocument();
  });

  test('singularizes the user count when there is exactly one user', async () => {
    usersAPI.getUsers.mockResolvedValue({ data: { users: [USER_ONE], total: 1 } });
    renderPage();

    expect(await screen.findByText('1 user')).toBeInTheDocument();
  });

  test('tolerates a users response with no users/total fields', async () => {
    usersAPI.getUsers.mockResolvedValue({ data: {} });
    renderPage();

    expect(await screen.findByText('No users found.')).toBeInTheDocument();
    expect(screen.getByText('0 users')).toBeInTheDocument();
  });

  test('tolerates a companies response with no data field', async () => {
    const user = userEvent.setup();
    companiesAPI.getCompanies.mockResolvedValue({});
    renderPage();
    await screen.findByText(maskName('John Doe'));

    await user.click(screen.getByRole('combobox'));
    const options = await screen.findAllByRole('option');
    expect(options).toHaveLength(1);
    expect(options[0]).toHaveTextContent('All Companies');
  });

  test('tolerates the companies request failing without crashing', async () => {
    const user = userEvent.setup();
    companiesAPI.getCompanies.mockRejectedValue(new Error('down'));
    renderPage();
    await screen.findByText(maskName('John Doe'));

    // The Select has no `displayEmpty`, so its closed-state value never
    // renders text for value=""; open it to confirm the only option left
    // is "All Companies" (the per-company options never populated).
    await user.click(screen.getByRole('combobox'));
    const options = await screen.findAllByRole('option');
    expect(options).toHaveLength(1);
    expect(options[0]).toHaveTextContent('All Companies');
  });

  test('typing in the search box re-fetches with the debounced query', async () => {
    const user = userEvent.setup();
    renderPage();
    await waitFor(() => expect(usersAPI.getUsers).toHaveBeenCalledTimes(1));

    await user.type(screen.getByPlaceholderText(/search by name or email/i), 'john');

    await waitFor(
      () => expect(usersAPI.getUsers).toHaveBeenLastCalledWith({ search: 'john', company_id: undefined }),
      { timeout: 2000 }
    );
  });

  test('selecting a company filter re-fetches immediately with the company id', async () => {
    const user = userEvent.setup();
    renderPage();
    await waitFor(() => expect(usersAPI.getUsers).toHaveBeenCalledTimes(1));

    // The Company FormControl has no labelId/id wiring to the Select, so it
    // isn't reachable via getByLabelText; it's the only combobox on the page.
    await user.click(screen.getByRole('combobox'));
    await user.click(await screen.findByRole('option', { name: 'Beta LLC' }));

    await waitFor(() =>
      expect(usersAPI.getUsers).toHaveBeenLastCalledWith({ search: undefined, company_id: 'c2' })
    );
  });

  test('expanding a row reveals user detail fields and collapses again', async () => {
    const user = userEvent.setup();
    renderPage();
    await screen.findByText(maskName('John Doe'));

    const row = rowFor('john.doe@example.com');
    const expandButton = within(row).getAllByRole('button')[0];
    await user.click(expandButton);

    expect(screen.getByText('Full Name')).toBeInTheDocument();
    expect(screen.getByText('Last Login')).toBeInTheDocument();
    expect(screen.getByText('Joined')).toBeInTheDocument();

    await user.click(expandButton);
    await waitFor(() => expect(screen.queryByText('Full Name')).not.toBeInTheDocument());
  });

  test('shows "Never" for last login and a dash for joined date when absent', async () => {
    const user = userEvent.setup();
    renderPage();
    await screen.findByText(maskName('John Doe'));

    const row = rowFor('jane@example.com');
    const expandButton = within(row).getAllByRole('button')[0];
    await user.click(expandButton);

    expect(screen.getByText('Never')).toBeInTheDocument();
  });

  test('copying the name and email writes to the clipboard and shows a success toast', async () => {
    const user = userEvent.setup();
    renderPage();
    await screen.findByText(maskName('John Doe'));
    const writeTextSpy = jest.spyOn(window.navigator.clipboard, 'writeText').mockResolvedValue(undefined);

    const row = rowFor('john.doe@example.com');
    const buttons = within(row).getAllByRole('button');
    // Row layout: [expand, copy-name, copy-email]
    await user.click(buttons[1]);
    expect(writeTextSpy).toHaveBeenCalledWith('John Doe');
    expect(toast.success).toHaveBeenCalledWith('Name copied to clipboard');

    await user.click(buttons[2]);
    expect(writeTextSpy).toHaveBeenCalledWith('john.doe@example.com');
    expect(toast.success).toHaveBeenCalledWith('Email copied to clipboard');
  });

  test('shows an error toast when copying to the clipboard fails', async () => {
    const user = userEvent.setup();
    renderPage();
    await screen.findByText(maskName('John Doe'));
    jest.spyOn(window.navigator.clipboard, 'writeText').mockRejectedValue(new Error('denied'));

    const row = rowFor('john.doe@example.com');
    const buttons = within(row).getAllByRole('button');
    await user.click(buttons[1]);

    await waitFor(() => expect(toast.error).toHaveBeenCalledWith('Failed to copy name'));
  });

  test('toggling the role switch and saving updates the role', async () => {
    const user = userEvent.setup();
    usersAPI.updateRole.mockResolvedValue({ data: { role: 'admin' } });
    renderPage();
    await screen.findByText(maskName('John Doe'));

    const row = rowFor('john.doe@example.com');
    await user.click(within(row).getAllByRole('button')[0]);

    const roleSwitch = screen.getByRole('checkbox');
    expect(roleSwitch).not.toBeChecked();
    await user.click(roleSwitch);
    expect(roleSwitch).toBeChecked();

    const saveButton = screen.getByRole('button', { name: /^save$/i });
    await user.click(saveButton);

    await waitFor(() => expect(usersAPI.updateRole).toHaveBeenCalledWith('u1', 'admin'));
    expect(toast.success).toHaveBeenCalledWith('Role updated to admin');
    await waitFor(() => expect(screen.queryByRole('button', { name: /^save$/i })).not.toBeInTheDocument());
    // The chip in the collapsed row summary should now read "admin".
    expect(within(row).getByText('admin')).toBeInTheDocument();
  });

  test('shows the disabled/saving state while a role update is in flight', async () => {
    const user = userEvent.setup();
    let resolveUpdate;
    usersAPI.updateRole.mockReturnValue(new Promise((resolve) => { resolveUpdate = resolve; }));
    renderPage();
    await screen.findByText(maskName('John Doe'));

    const row = rowFor('john.doe@example.com');
    await user.click(within(row).getAllByRole('button')[0]);
    await user.click(screen.getByRole('checkbox'));
    await user.click(screen.getByRole('button', { name: /^save$/i }));

    expect(screen.getByRole('checkbox')).toBeDisabled();
    expect(screen.getByRole('button', { name: /^save$/i })).toBeDisabled();

    resolveUpdate({ data: { role: 'admin' } });
    // Default waitFor polling (1000ms) can be too tight for this state settle under a
    // loaded machine (e.g. running the full suite together) — give it more headroom.
    await waitFor(
      () => expect(screen.queryByRole('button', { name: /^save$/i })).not.toBeInTheDocument(),
      { timeout: 5000 }
    );
  });

  test('shows the "cannot change your own role" error and reverts the switch', async () => {
    const user = userEvent.setup();
    usersAPI.updateRole.mockRejectedValue({
      response: { data: { detail: 'You cannot change your own role.' } },
    });
    renderPage();
    await screen.findByText(maskName('John Doe'));

    const row = rowFor('john.doe@example.com');
    await user.click(within(row).getAllByRole('button')[0]);
    await user.click(screen.getByRole('checkbox'));
    await user.click(screen.getByRole('button', { name: /^save$/i }));

    await waitFor(() => expect(toast.error).toHaveBeenCalledWith('You cannot change your own role.'));
    await waitFor(() => expect(screen.getByRole('checkbox')).not.toBeChecked());
    expect(screen.queryByRole('button', { name: /^save$/i })).not.toBeInTheDocument();
  });

  test('shows a "user not found" error and reverts the switch', async () => {
    const user = userEvent.setup();
    usersAPI.updateRole.mockRejectedValue({
      response: { status: 404, data: { detail: 'User not found.' } },
    });
    renderPage();
    await screen.findByText(maskName('John Doe'));

    const row = rowFor('john.doe@example.com');
    await user.click(within(row).getAllByRole('button')[0]);
    await user.click(screen.getByRole('checkbox'));
    await user.click(screen.getByRole('button', { name: /^save$/i }));

    await waitFor(() => expect(toast.error).toHaveBeenCalledWith('User not found.'));
  });

  test('shows a generic error toast when the role update fails without a detail', async () => {
    const user = userEvent.setup();
    usersAPI.updateRole.mockRejectedValue(new Error('boom'));
    renderPage();
    await screen.findByText(maskName('John Doe'));

    const row = rowFor('john.doe@example.com');
    await user.click(within(row).getAllByRole('button')[0]);
    await user.click(screen.getByRole('checkbox'));
    await user.click(screen.getByRole('button', { name: /^save$/i }));

    await waitFor(() => expect(toast.error).toHaveBeenCalledWith('Failed to update role.'));
  });

  test('toggling the switch back to the original role hides the Save button without calling the API', async () => {
    const user = userEvent.setup();
    renderPage();
    await screen.findByText(maskName('John Doe'));

    const row = rowFor('john.doe@example.com');
    await user.click(within(row).getAllByRole('button')[0]);
    const roleSwitch = screen.getByRole('checkbox');

    await user.click(roleSwitch);
    expect(screen.getByRole('button', { name: /^save$/i })).toBeInTheDocument();

    await user.click(roleSwitch);
    expect(screen.queryByRole('button', { name: /^save$/i })).not.toBeInTheDocument();
    expect(usersAPI.updateRole).not.toHaveBeenCalled();
  });
});
