import React from 'react';
import { render, screen } from '@testing-library/react';
import App from '../App';
import { useAuthStore } from '../store';

jest.mock('../api/client', () => ({
  authAPI: {
    login: jest.fn(),
    signup: jest.fn(),
    logout: jest.fn(),
    refresh: jest.fn(),
    getMe: jest.fn(),
    getCompaniesPublic: jest.fn(),
  },
}));

jest.mock('../pages', () => ({
  LoginPage: () => <div>Login Page Mock</div>,
  DocumentDashboard: () => <div>Dashboard Mock</div>,
  DocumentWorkspace: () => <div>Workspace Mock</div>,
  CrossCompanyComparison: () => <div>Comparison Mock</div>,
  UserAuditLog: () => <div>UserAuditLog Mock</div>,
}));

jest.mock('../pages/admin', () => ({
  OntologyManagement: () => <div>OntologyManagement Mock</div>,
  OntologyBuilder: () => <div>OntologyBuilder Mock</div>,
  AuditLogViewer: () => <div>AuditLogViewer Mock</div>,
  CompanyManagement: () => <div>CompanyManagement Mock</div>,
  UserManagement: () => <div>UserManagement Mock</div>,
}));

// AppShell is the authenticated layout; keep its own Outlet so nested routes
// still render underneath it, without pulling in the real drawer/nav markup.
jest.mock('../components/AppShell', () => {
  const { Outlet } = require('react-router-dom');
  return {
    AppShell: () => (
      <div>
        AppShell Mock
        <Outlet />
      </div>
    ),
  };
});

const AUTH_INITIAL_STATE = {
  user: null,
  accessToken: null,
  isAuthenticated: false,
  isAdmin: false,
  isSystemAdmin: false,
  isRestoring: false,
  isLoading: false,
  error: null,
};

beforeAll(() => {
  // react-hot-toast's <Toaster/> (rendered by App) checks prefers-reduced-motion via
  // matchMedia, which jsdom does not implement — stub it so App can mount for real.
  if (!window.matchMedia) {
    window.matchMedia = (query) => ({
      matches: false,
      media: query,
      onchange: null,
      addListener: jest.fn(),
      removeListener: jest.fn(),
      addEventListener: jest.fn(),
      removeEventListener: jest.fn(),
      dispatchEvent: jest.fn(),
    });
  }
});

beforeEach(() => {
  jest.clearAllMocks();
  sessionStorage.clear();
  useAuthStore.setState(AUTH_INITIAL_STATE);
  window.history.pushState({}, '', '/');
});

describe('App', () => {
  test('calls restoreAuth once on mount', () => {
    const restoreAuthSpy = jest.spyOn(useAuthStore.getState(), 'restoreAuth').mockResolvedValue();

    render(<App />);

    expect(restoreAuthSpy).toHaveBeenCalledTimes(1);
    restoreAuthSpy.mockRestore();
  });

  test('redirects an unauthenticated visitor at "/" toward the login page', async () => {
    jest.spyOn(useAuthStore.getState(), 'restoreAuth').mockResolvedValue();

    render(<App />);

    expect(await screen.findByText('Login Page Mock')).toBeInTheDocument();
  });

  test('renders the login page directly when visiting /login', async () => {
    jest.spyOn(useAuthStore.getState(), 'restoreAuth').mockResolvedValue();
    window.history.pushState({}, '', '/login');

    render(<App />);

    expect(await screen.findByText('Login Page Mock')).toBeInTheDocument();
  });

  test('shows an auth loading state (not the login page) while restoring', () => {
    jest.spyOn(useAuthStore.getState(), 'restoreAuth').mockImplementation(() => new Promise(() => {}));
    useAuthStore.setState({ ...AUTH_INITIAL_STATE, isRestoring: true });

    render(<App />);

    expect(screen.getByRole('progressbar')).toBeInTheDocument();
    expect(screen.queryByText('Login Page Mock')).not.toBeInTheDocument();
    expect(screen.queryByText('Dashboard Mock')).not.toBeInTheDocument();
  });

  test('renders the authenticated shell and matched page instead of the login page', async () => {
    jest.spyOn(useAuthStore.getState(), 'restoreAuth').mockResolvedValue();
    useAuthStore.setState({
      ...AUTH_INITIAL_STATE,
      isAuthenticated: true,
      user: { user_id: 'u1', email: 'a@a.com', role: 'user', company_name: 'Acme' },
    });
    window.history.pushState({}, '', '/dashboard');

    render(<App />);

    expect(await screen.findByText('AppShell Mock')).toBeInTheDocument();
    expect(screen.getByText('Dashboard Mock')).toBeInTheDocument();
    expect(screen.queryByText('Login Page Mock')).not.toBeInTheDocument();
  });

  test('redirects the root path to the dashboard for an authenticated non-admin user', async () => {
    jest.spyOn(useAuthStore.getState(), 'restoreAuth').mockResolvedValue();
    useAuthStore.setState({
      ...AUTH_INITIAL_STATE,
      isAuthenticated: true,
      user: { user_id: 'u1', email: 'a@a.com', role: 'user', company_name: 'Acme' },
    });

    render(<App />);

    expect(await screen.findByText('Dashboard Mock')).toBeInTheDocument();
  });

  test('an authenticated admin visiting a user-only route is redirected to the admin area', async () => {
    jest.spyOn(useAuthStore.getState(), 'restoreAuth').mockResolvedValue();
    useAuthStore.setState({
      ...AUTH_INITIAL_STATE,
      isAuthenticated: true,
      isAdmin: true,
      user: { user_id: 'u1', email: 'admin@a.com', role: 'admin', company_name: 'Acme' },
    });
    window.history.pushState({}, '', '/dashboard');

    render(<App />);

    expect(await screen.findByText('OntologyManagement Mock')).toBeInTheDocument();
    expect(screen.queryByText('Dashboard Mock')).not.toBeInTheDocument();
  });

  test('an authenticated non-admin visiting an admin-only route is redirected to the dashboard', async () => {
    jest.spyOn(useAuthStore.getState(), 'restoreAuth').mockResolvedValue();
    useAuthStore.setState({
      ...AUTH_INITIAL_STATE,
      isAuthenticated: true,
      user: { user_id: 'u1', email: 'a@a.com', role: 'user', company_name: 'Acme' },
    });
    window.history.pushState({}, '', '/admin/companies');

    render(<App />);

    expect(await screen.findByText('Dashboard Mock')).toBeInTheDocument();
    expect(screen.queryByText('CompanyManagement Mock')).not.toBeInTheDocument();
  });

  test('an admin who is not a System-company admin is redirected away from /admin/users', async () => {
    jest.spyOn(useAuthStore.getState(), 'restoreAuth').mockResolvedValue();
    useAuthStore.setState({
      ...AUTH_INITIAL_STATE,
      isAuthenticated: true,
      isAdmin: true,
      isSystemAdmin: false,
      user: { user_id: 'u1', email: 'admin@a.com', role: 'admin', company_name: 'Acme' },
    });
    window.history.pushState({}, '', '/admin/users');

    render(<App />);

    expect(await screen.findByText('OntologyManagement Mock')).toBeInTheDocument();
    expect(screen.queryByText('UserManagement Mock')).not.toBeInTheDocument();
  });

  test('a System-company admin can reach /admin/users', async () => {
    jest.spyOn(useAuthStore.getState(), 'restoreAuth').mockResolvedValue();
    useAuthStore.setState({
      ...AUTH_INITIAL_STATE,
      isAuthenticated: true,
      isAdmin: true,
      isSystemAdmin: true,
      user: { user_id: 'u1', email: 'admin@a.com', role: 'admin', company_name: 'System' },
    });
    window.history.pushState({}, '', '/admin/users');

    render(<App />);

    expect(await screen.findByText('UserManagement Mock')).toBeInTheDocument();
  });

  test('an unknown path redirects an authenticated user to the dashboard', async () => {
    jest.spyOn(useAuthStore.getState(), 'restoreAuth').mockResolvedValue();
    useAuthStore.setState({
      ...AUTH_INITIAL_STATE,
      isAuthenticated: true,
      user: { user_id: 'u1', email: 'a@a.com', role: 'user', company_name: 'Acme' },
    });
    window.history.pushState({}, '', '/some/unknown/path');

    render(<App />);

    expect(await screen.findByText('Dashboard Mock')).toBeInTheDocument();
  });
});
