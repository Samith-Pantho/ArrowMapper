import React from 'react';
import { render, screen } from '@testing-library/react';
import { MemoryRouter, Routes, Route } from 'react-router-dom';
import { PrivateRoute, AdminRoute, SystemAdminRoute, UserRoute } from '../components/shared';
import { useAuthStore } from '../store/index';
import toast from 'react-hot-toast';

jest.mock('react-hot-toast', () => ({ error: jest.fn(), success: jest.fn() }));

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

beforeEach(() => {
  jest.clearAllMocks();
  useAuthStore.setState(AUTH_INITIAL_STATE);
});

function renderPrivateRoute(initialState) {
  useAuthStore.setState(initialState);
  return render(
    <MemoryRouter initialEntries={['/protected']} future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
      <Routes>
        <Route path="/protected" element={<PrivateRoute><div>Protected Content</div></PrivateRoute>} />
        <Route path="/login" element={<div>Login Page</div>} />
      </Routes>
    </MemoryRouter>
  );
}

function renderNestedGuard(GuardElement, initialState, { guardPath = '/admin', redirectPaths = ['/dashboard', '/login'] } = {}) {
  useAuthStore.setState(initialState);
  return render(
    <MemoryRouter initialEntries={[guardPath]} future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
      <Routes>
        <Route path={guardPath} element={GuardElement}>
          <Route index element={<div>Guarded Content</div>} />
        </Route>
        {redirectPaths.map((p) => (
          <Route key={p} path={p} element={<div>{p} Page</div>} />
        ))}
      </Routes>
    </MemoryRouter>
  );
}

describe('PrivateRoute', () => {
  test('renders children when authenticated', () => {
    renderPrivateRoute({ isAuthenticated: true, isRestoring: false });

    expect(screen.getByText('Protected Content')).toBeInTheDocument();
  });

  test('redirects to /login when unauthenticated', () => {
    renderPrivateRoute({ isAuthenticated: false, isRestoring: false });

    expect(screen.getByText('Login Page')).toBeInTheDocument();
  });

  test('shows a loading spinner while restoring the session', () => {
    const { container } = renderPrivateRoute({ isAuthenticated: false, isRestoring: true });

    expect(container.querySelector('.MuiCircularProgress-root')).toBeInTheDocument();
  });

  test('redirects to /login when unauthenticated', () => {
    renderNestedGuard(
      <UserRoute />,
      { isAuthenticated: false, isAdmin: false },
      { guardPath: '/dashboard', redirectPaths: ['/admin/ontology', '/login'] }
    );

    expect(screen.getByText('/login Page')).toBeInTheDocument();
  });
});

describe('AdminRoute', () => {
  test('renders the Outlet when isAdmin is true', () => {
    renderNestedGuard(<AdminRoute />, { isAuthenticated: true, isAdmin: true });

    expect(screen.getByText('Guarded Content')).toBeInTheDocument();
  });

  test('redirects to /dashboard and shows a toast when not admin', () => {
    renderNestedGuard(<AdminRoute />, { isAuthenticated: true, isAdmin: false });

    expect(screen.getByText('/dashboard Page')).toBeInTheDocument();
    expect(toast.error).toHaveBeenCalledWith('Admin access required to view this page.');
  });

  test('shows a loading spinner while restoring the session', () => {
    const { container } = renderNestedGuard(<AdminRoute />, { isAuthenticated: true, isAdmin: true, isRestoring: true });

    expect(container.querySelector('.MuiCircularProgress-root')).toBeInTheDocument();
  });

  test('redirects to /login when unauthenticated', () => {
    renderNestedGuard(<AdminRoute />, { isAuthenticated: false, isAdmin: false });

    expect(screen.getByText('/login Page')).toBeInTheDocument();
  });
});

describe('SystemAdminRoute', () => {
  test('renders the Outlet when isSystemAdmin is true', () => {
    renderNestedGuard(<SystemAdminRoute />, { isAuthenticated: true, isSystemAdmin: true });

    expect(screen.getByText('Guarded Content')).toBeInTheDocument();
  });

  test('redirects to /dashboard and shows a toast when not a system admin', () => {
    renderNestedGuard(<SystemAdminRoute />, { isAuthenticated: true, isSystemAdmin: false });

    expect(screen.getByText('/dashboard Page')).toBeInTheDocument();
    expect(toast.error).toHaveBeenCalledWith('System company administrator access required to view this page.');
  });

  test('shows a loading spinner while restoring the session', () => {
    const { container } = renderNestedGuard(<SystemAdminRoute />, { isAuthenticated: true, isSystemAdmin: true, isRestoring: true });

    expect(container.querySelector('.MuiCircularProgress-root')).toBeInTheDocument();
  });

  test('redirects to /login when unauthenticated', () => {
    renderNestedGuard(<SystemAdminRoute />, { isAuthenticated: false, isSystemAdmin: false });

    expect(screen.getByText('/login Page')).toBeInTheDocument();
  });
});

describe('UserRoute', () => {
  test('redirects an admin user to /admin/ontology instead of the Outlet', () => {
    renderNestedGuard(
      <UserRoute />,
      { isAuthenticated: true, isAdmin: true },
      { guardPath: '/dashboard', redirectPaths: ['/admin/ontology', '/login'] }
    );

    expect(screen.getByText('/admin/ontology Page')).toBeInTheDocument();
  });

  test('renders the Outlet for a non-admin authenticated user', () => {
    renderNestedGuard(
      <UserRoute />,
      { isAuthenticated: true, isAdmin: false },
      { guardPath: '/dashboard', redirectPaths: ['/admin/ontology', '/login'] }
    );

    expect(screen.getByText('Guarded Content')).toBeInTheDocument();
  });

  test('shows a loading spinner while restoring the session', () => {
    const { container } = renderNestedGuard(
      <UserRoute />,
      { isAuthenticated: true, isAdmin: false, isRestoring: true },
      { guardPath: '/dashboard', redirectPaths: ['/admin/ontology', '/login'] }
    );

    expect(container.querySelector('.MuiCircularProgress-root')).toBeInTheDocument();
  });
});
