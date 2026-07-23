import React from 'react';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, Routes, Route } from 'react-router-dom';
import { LoginPage } from '../pages/Login';
import { useAuthStore } from '../store';
import { authAPI } from '../api/client';

jest.mock('../api/client', () => ({
  authAPI: {
    login: jest.fn(),
    signup: jest.fn(),
    getCompaniesPublic: jest.fn(),
    logout: jest.fn(),
    refresh: jest.fn(),
    getMe: jest.fn(),
  },
}));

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
  sessionStorage.clear();
  useAuthStore.setState(AUTH_INITIAL_STATE);
  authAPI.getCompaniesPublic.mockResolvedValue({ data: [{ company_id: 'c1', company_name: 'Acme' }] });
});

function renderLogin() {
  return render(
    <MemoryRouter initialEntries={['/login']} future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/dashboard" element={<div>Dashboard Page</div>} />
      </Routes>
    </MemoryRouter>
  );
}

async function switchToSignUp(user) {
  await user.click(screen.getByRole('tab', { name: /sign up/i }));
}

async function selectCompany(user, name) {
  await user.click(screen.getByLabelText(/company/i));
  await user.click(await screen.findByRole('option', { name }));
}

describe('LoginPage', () => {
  test('renders the Sign In tab by default with email and password fields', () => {
    renderLogin();

    expect(screen.getByRole('tab', { name: /sign in/i })).toHaveAttribute('aria-selected', 'true');
    expect(screen.getByLabelText(/email address/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/^password/i)).toBeInTheDocument();
    expect(screen.queryByLabelText(/full name/i)).not.toBeInTheDocument();
  });

  test('switches to the Sign Up tab, revealing full name/email/password/company fields', async () => {
    const user = userEvent.setup();
    renderLogin();

    await switchToSignUp(user);

    expect(screen.getByLabelText(/full name/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/email address/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/^password/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/company/i)).toBeInTheDocument();
  });

  test('submitting Sign In calls the store login with the entered email/password', async () => {
    const user = userEvent.setup();
    authAPI.login.mockResolvedValue({
      data: {
        access_token: 'a', refresh_token: 'r',
        user: { user_id: 'u1', email: 'user@example.com', role: 'user' },
      },
    });
    renderLogin();

    await user.type(screen.getByLabelText(/email address/i), 'user@example.com');
    await user.type(screen.getByLabelText(/^password/i), 'secret123');
    await user.click(screen.getByRole('button', { name: /sign in/i }));

    await waitFor(() => expect(authAPI.login).toHaveBeenCalledWith('user@example.com', 'secret123'));
    expect(await screen.findByText('Dashboard Page')).toBeInTheDocument();
  });

  test('a failed Sign In shows the error in an Alert', async () => {
    const user = userEvent.setup();
    authAPI.login.mockRejectedValue({
      response: { status: 401, data: { detail: 'Incorrect email or password.' } },
    });
    renderLogin();

    await user.type(screen.getByLabelText(/email address/i), 'user@example.com');
    await user.type(screen.getByLabelText(/^password/i), 'wrong');
    await user.click(screen.getByRole('button', { name: /sign in/i }));

    expect(await screen.findByRole('alert')).toHaveTextContent('Incorrect email or password.');
  });

  test('switching to Sign Up fetches the public companies list', async () => {
    const user = userEvent.setup();
    renderLogin();

    await switchToSignUp(user);

    await waitFor(() => expect(authAPI.getCompaniesPublic).toHaveBeenCalled());
  });

  test('submitting Sign Up calls the signup API with the entered fields', async () => {
    const user = userEvent.setup();
    authAPI.signup.mockResolvedValue({
      data: {
        access_token: 'a', refresh_token: 'r',
        user: { user_id: 'u1', email: 'new@example.com', role: 'user' },
      },
    });
    renderLogin();
    await switchToSignUp(user);

    await user.type(screen.getByLabelText(/full name/i), 'New User');
    await user.type(screen.getByLabelText(/email address/i), 'new@example.com');
    await user.type(screen.getByLabelText(/^password/i), 'secret123');
    await selectCompany(user, 'Acme');
    await user.click(screen.getByRole('button', { name: /create account/i }));

    await waitFor(() =>
      expect(authAPI.signup).toHaveBeenCalledWith('new@example.com', 'secret123', 'New User', 'c1')
    );
  });

  test('a 429 from the signup API shows the rate-limit message', async () => {
    const user = userEvent.setup();
    authAPI.signup.mockRejectedValue({ response: { status: 429 } });
    renderLogin();
    await switchToSignUp(user);

    await user.type(screen.getByLabelText(/full name/i), 'New User');
    await user.type(screen.getByLabelText(/email address/i), 'new@example.com');
    await user.type(screen.getByLabelText(/^password/i), 'secret123');
    await selectCompany(user, 'Acme');
    await user.click(screen.getByRole('button', { name: /create account/i }));

    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Too many signup attempts. Please wait a moment and try again.'
    );
  });

  test('submitting Sign Up without selecting a company shows a validation error', async () => {
    const user = userEvent.setup();
    renderLogin();
    await switchToSignUp(user);

    await user.type(screen.getByLabelText(/full name/i), 'New User');
    await user.type(screen.getByLabelText(/email address/i), 'new@example.com');
    await user.type(screen.getByLabelText(/^password/i), 'secret123');
    await user.click(screen.getByRole('button', { name: /create account/i }));

    expect(await screen.findByRole('alert')).toHaveTextContent('Please select a company.');
    expect(authAPI.signup).not.toHaveBeenCalled();
  });

  test('a failed public companies fetch leaves the company list empty', async () => {
    const user = userEvent.setup();
    authAPI.getCompaniesPublic.mockRejectedValueOnce(new Error('network down'));
    renderLogin();

    await switchToSignUp(user);
    await waitFor(() => expect(authAPI.getCompaniesPublic).toHaveBeenCalled());

    await user.click(screen.getByLabelText(/company/i));
    expect(await screen.findByText('Loading companies...')).toBeInTheDocument();
  });

  test('a successful companies fetch with no data payload falls back to an empty list', async () => {
    const user = userEvent.setup();
    authAPI.getCompaniesPublic.mockResolvedValueOnce({});
    renderLogin();

    await switchToSignUp(user);
    await waitFor(() => expect(authAPI.getCompaniesPublic).toHaveBeenCalled());

    await user.click(screen.getByLabelText(/company/i));
    expect(await screen.findByText('Loading companies...')).toBeInTheDocument();
  });

  test('a signup failure with no response detail shows the generic failure message', async () => {
    const user = userEvent.setup();
    authAPI.signup.mockRejectedValue(new Error('network down'));
    renderLogin();
    await switchToSignUp(user);

    await user.type(screen.getByLabelText(/full name/i), 'New User');
    await user.type(screen.getByLabelText(/email address/i), 'new@example.com');
    await user.type(screen.getByLabelText(/^password/i), 'secret123');
    await selectCompany(user, 'Acme');
    await user.click(screen.getByRole('button', { name: /create account/i }));

    expect(await screen.findByRole('alert')).toHaveTextContent('Signup failed. Please try again.');
  });

  test('toggling the sign-in password visibility icon shows/hides the password', async () => {
    const user = userEvent.setup();
    renderLogin();

    const passwordInput = screen.getByLabelText(/^password/i);
    expect(passwordInput).toHaveAttribute('type', 'password');

    const toggleButton = screen.getByTestId('VisibilityIcon').closest('button');
    await user.click(toggleButton);

    expect(passwordInput).toHaveAttribute('type', 'text');
    expect(screen.getByTestId('VisibilityOffIcon')).toBeInTheDocument();

    await user.click(screen.getByTestId('VisibilityOffIcon').closest('button'));
    expect(passwordInput).toHaveAttribute('type', 'password');
  });

  test('the "Create one here" link on Sign In switches to the Sign Up tab', async () => {
    const user = userEvent.setup();
    renderLogin();

    await user.click(screen.getByRole('button', { name: /create one here/i }));

    expect(screen.getByRole('tab', { name: /sign up/i })).toHaveAttribute('aria-selected', 'true');
    expect(screen.getByLabelText(/full name/i)).toBeInTheDocument();
  });

  test('toggling the sign-up password visibility icon shows/hides the password', async () => {
    const user = userEvent.setup();
    renderLogin();
    await switchToSignUp(user);

    const passwordInput = screen.getByLabelText(/^password/i);
    expect(passwordInput).toHaveAttribute('type', 'password');

    const toggleButton = screen.getByTestId('VisibilityIcon').closest('button');
    await user.click(toggleButton);

    expect(passwordInput).toHaveAttribute('type', 'text');
    expect(screen.getByTestId('VisibilityOffIcon')).toBeInTheDocument();
  });

  test('the "Sign in here" link on Sign Up switches back to the Sign In tab', async () => {
    const user = userEvent.setup();
    renderLogin();
    await switchToSignUp(user);

    await user.click(screen.getByRole('button', { name: /sign in here/i }));

    expect(screen.getByRole('tab', { name: /sign in/i })).toHaveAttribute('aria-selected', 'true');
    expect(screen.queryByLabelText(/full name/i)).not.toBeInTheDocument();
  });
});
