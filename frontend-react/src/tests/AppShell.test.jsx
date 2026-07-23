import React from 'react';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, Routes, Route } from 'react-router-dom';
import { AppShell } from '../components/AppShell';
import { useAuthStore } from '../store';
import { authAPI } from '../api/client';

jest.mock('../api/client', () => ({
  authAPI: {
    logout: jest.fn(),
  },
}));

const SIDEBAR_COLLAPSED_KEY = 'arrowmapper_sidebar_collapsed';

const AUTH_INITIAL_STATE = {
  user: null,
  accessToken: null,
  isAuthenticated: true,
  isAdmin: false,
  isSystemAdmin: false,
  isRestoring: false,
  isLoading: false,
  error: null,
};

beforeEach(() => {
  jest.clearAllMocks();
  localStorage.clear();
  // Most tests here care about nav items, not the collapse behavior itself —
  // start expanded so they don't need to interact with the toggle first.
  // The "sidebar collapse" describe block below overrides this per-test.
  localStorage.setItem(SIDEBAR_COLLAPSED_KEY, 'false');
  authAPI.logout.mockResolvedValue({});
  useAuthStore.setState(AUTH_INITIAL_STATE);
});

function renderAppShell(initialState, { initialEntries = ['/dashboard'] } = {}) {
  useAuthStore.setState(initialState);
  return render(
    <MemoryRouter initialEntries={initialEntries} future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
      <Routes>
        <Route element={<AppShell />}>
          <Route path="/dashboard" element={<div>Dashboard Content</div>} />
          <Route path="/comparison" element={<div>Comparison Content</div>} />
          <Route path="/audit-logs" element={<div>Audit Content</div>} />
          <Route path="/admin/ontology" element={<div>Ontology Content</div>} />
          <Route path="/admin/ontology-builder" element={<div>Builder Content</div>} />
          <Route path="/admin/audit" element={<div>Admin Audit Content</div>} />
          <Route path="/admin/companies" element={<div>Companies Content</div>} />
          <Route path="/admin/users" element={<div>Users Content</div>} />
        </Route>
        <Route path="/login" element={<div>Login Page</div>} />
      </Routes>
    </MemoryRouter>
  );
}

describe('AppShell — role-based navigation', () => {
  test('shows the user nav items for a non-admin user', () => {
    renderAppShell({ isAdmin: false, isSystemAdmin: false, user: { email: 'user@example.com', role: 'user' } });

    expect(screen.getByRole('button', { name: 'Documents' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Comparison' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Audit Logs' })).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Load Ontology' })).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'User Management' })).not.toBeInTheDocument();
  });

  test('shows the admin nav items (without User Management) for an admin who is not a system admin', () => {
    renderAppShell(
      { isAdmin: true, isSystemAdmin: false, user: { email: 'admin@example.com', role: 'admin', company_name: 'Acme' } },
      { initialEntries: ['/admin/ontology'] }
    );

    expect(screen.getByRole('button', { name: 'Load Ontology' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Ontology Builder' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Audit Logs' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Companies' })).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'User Management' })).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Documents' })).not.toBeInTheDocument();
  });

  test('shows the User Management item for a system admin', () => {
    renderAppShell(
      { isAdmin: true, isSystemAdmin: true, user: { email: 'sysadmin@example.com', role: 'admin', company_name: 'System' } },
      { initialEntries: ['/admin/ontology'] }
    );

    expect(screen.getByRole('button', { name: 'User Management' })).toBeInTheDocument();
  });

  test('highlights the nav item matching the current location', () => {
    renderAppShell(
      { isAdmin: false, isSystemAdmin: false, user: { email: 'user@example.com', role: 'user' } },
      { initialEntries: ['/audit-logs'] }
    );

    expect(screen.getByRole('button', { name: 'Audit Logs' })).toHaveClass('Mui-selected');
    expect(screen.getByRole('button', { name: 'Documents' })).not.toHaveClass('Mui-selected');
  });

  test('clicking a nav item navigates to the matching route', async () => {
    const user = userEvent.setup();
    renderAppShell({ isAdmin: false, isSystemAdmin: false, user: { email: 'user@example.com', role: 'user' } });

    expect(screen.getByText('Dashboard Content')).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: 'Comparison' }));

    expect(screen.getByText('Comparison Content')).toBeInTheDocument();
  });
});

describe('AppShell — user info display', () => {
  test('shows masked name, company name, and an Admin chip for admins', () => {
    renderAppShell(
      { isAdmin: true, isSystemAdmin: false, user: { full_name: 'Jane Doe', email: 'jane@example.com', company_name: 'Acme Corp', role: 'admin' } },
      { initialEntries: ['/admin/ontology'] }
    );

    // maskName('Jane Doe') -> 'Ja****oe'
    expect(screen.getAllByText('Ja****oe').length).toBeGreaterThan(0);
    expect(screen.getByText('Acme Corp')).toBeInTheDocument();
    // "Admin" appears both as the top-bar role chip and the sidebar admin badge chip.
    expect(screen.getAllByText('Admin').length).toBeGreaterThanOrEqual(2);
  });

  test('shows a User chip and default company label for non-admins without a company name', () => {
    renderAppShell({ isAdmin: false, isSystemAdmin: false, user: { email: 'user@example.com', role: 'user' } });

    expect(screen.getByText('User')).toBeInTheDocument();
    expect(screen.getByText('Company')).toBeInTheDocument();
  });

  test('falls back to "U" for the avatar initials when there is no user', () => {
    renderAppShell({ isAdmin: false, isSystemAdmin: false, user: null });

    expect(screen.getAllByText('U').length).toBeGreaterThan(0);
  });
});

describe('AppShell — sidebar collapse', () => {
  test('toggling the sidebar hides labels and persists the choice to localStorage', async () => {
    const user = userEvent.setup();
    renderAppShell({ isAdmin: false, isSystemAdmin: false, user: { email: 'user@example.com', role: 'user' } });

    expect(screen.getByText('Documents')).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: /collapse sidebar/i }));

    expect(screen.queryByText('Documents')).not.toBeInTheDocument();
    expect(localStorage.getItem(SIDEBAR_COLLAPSED_KEY)).toBe('true');
    expect(screen.getByRole('button', { name: /expand sidebar/i })).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: /expand sidebar/i }));

    expect(screen.getByText('Documents')).toBeInTheDocument();
    expect(localStorage.getItem(SIDEBAR_COLLAPSED_KEY)).toBe('false');
  });

  test('initializes as collapsed when localStorage has the collapsed flag set', () => {
    localStorage.setItem(SIDEBAR_COLLAPSED_KEY, 'true');
    renderAppShell({ isAdmin: false, isSystemAdmin: false, user: { email: 'user@example.com', role: 'user' } });

    expect(screen.queryByText('Documents')).not.toBeInTheDocument();
    expect(screen.getByRole('button', { name: /expand sidebar/i })).toBeInTheDocument();
  });

  test('initializes as collapsed by default when no preference has been stored yet', () => {
    localStorage.removeItem(SIDEBAR_COLLAPSED_KEY);
    renderAppShell({ isAdmin: false, isSystemAdmin: false, user: { email: 'user@example.com', role: 'user' } });

    expect(screen.queryByText('Documents')).not.toBeInTheDocument();
    expect(screen.getByRole('button', { name: /expand sidebar/i })).toBeInTheDocument();
  });

  test('remembers an explicit "expanded" choice across visits', () => {
    localStorage.setItem(SIDEBAR_COLLAPSED_KEY, 'false');
    renderAppShell({ isAdmin: false, isSystemAdmin: false, user: { email: 'user@example.com', role: 'user' } });

    expect(screen.getByText('Documents')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /collapse sidebar/i })).toBeInTheDocument();
  });

  test('falls back to collapsed when reading localStorage throws', () => {
    const getItemSpy = jest.spyOn(window.localStorage.__proto__, 'getItem').mockImplementation(() => {
      throw new Error('boom');
    });

    renderAppShell({ isAdmin: false, isSystemAdmin: false, user: { email: 'user@example.com', role: 'user' } });

    expect(screen.queryByText('Documents')).not.toBeInTheDocument();

    getItemSpy.mockRestore();
  });

  test('still collapses without crashing when writing to localStorage throws', async () => {
    const user = userEvent.setup();
    const setItemSpy = jest.spyOn(window.localStorage.__proto__, 'setItem').mockImplementation(() => {
      throw new Error('boom');
    });

    renderAppShell({ isAdmin: false, isSystemAdmin: false, user: { email: 'user@example.com', role: 'user' } });

    await user.click(screen.getByRole('button', { name: /collapse sidebar/i }));

    expect(screen.queryByText('Documents')).not.toBeInTheDocument();

    setItemSpy.mockRestore();
  });
});

describe('AppShell — logout', () => {
  test('clicking logout calls the store logout action and navigates to /login', async () => {
    const user = userEvent.setup();
    renderAppShell({ isAdmin: false, isSystemAdmin: false, user: { email: 'user@example.com', role: 'user' } });

    await user.click(screen.getByRole('button', { name: /logout/i }));

    await waitFor(() => expect(authAPI.logout).toHaveBeenCalled());
    expect(await screen.findByText('Login Page')).toBeInTheDocument();
  });

  test('clicking logout while collapsed still logs out via the icon-only button', async () => {
    const user = userEvent.setup();
    renderAppShell({ isAdmin: false, isSystemAdmin: false, user: { email: 'user@example.com', role: 'user' } });

    await user.click(screen.getByRole('button', { name: /collapse sidebar/i }));
    await user.click(screen.getByRole('button', { name: /logout/i }));

    await waitFor(() => expect(authAPI.logout).toHaveBeenCalled());
    expect(await screen.findByText('Login Page')).toBeInTheDocument();
  });
});
