import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter, Routes, Route } from 'react-router-dom';
import { AuthProvider } from '../features/auth/AuthContext';
import { ProtectedRoute } from '../features/auth/ProtectedRoute';
import { LoginPage } from '../features/auth/LoginPage';
import { authService } from '../services/authService';
import { ACCESS_TOKEN_KEY } from '../services/api';

vi.mock('../services/authService', () => ({
  authService: {
    login: vi.fn(),
    getMe: vi.fn(),
    logout: vi.fn(),
  },
}));

describe('Admin Authentication & Protected Routes', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    localStorage.clear();
  });

  it('renders login form and rejects empty submissions', async () => {
    render(
      <AuthProvider>
        <MemoryRouter>
          <LoginPage />
        </MemoryRouter>
      </AuthProvider>
    );

    expect(screen.getByText('Factory Management Console')).toBeInTheDocument();
    expect(screen.getByPlaceholderText('admin@factory.com')).toBeInTheDocument();

    const submitBtn = screen.getByRole('button', { name: /Sign In to Console/i });
    fireEvent.click(submitBtn);

    await waitFor(() => {
      expect(
        screen.getByText(/Please enter both administrative email and password/i)
      ).toBeInTheDocument();
    });
  });

  it('authenticates admin successfully and sets tokens', async () => {
    vi.mocked(authService.login).mockResolvedValueOnce({
      access_token: 'fake-admin-access-token',
      refresh_token: 'fake-admin-refresh-token',
      token_type: 'bearer',
      expires_in: 900,
    });

    vi.mocked(authService.getMe).mockResolvedValueOnce({
      id: 'admin-123',
      email: 'admin@factory.com',
      full_name: 'Factory SuperAdmin',
      role: 'ADMIN',
      status: 'ACTIVE',
    });

    render(
      <AuthProvider>
        <MemoryRouter>
          <LoginPage />
        </MemoryRouter>
      </AuthProvider>
    );

    fireEvent.change(screen.getByPlaceholderText('admin@factory.com'), {
      target: { value: 'admin@factory.com' },
    });
    fireEvent.change(screen.getByPlaceholderText('••••••••••••'), {
      target: { value: 'AdminPassword123!' },
    });

    fireEvent.click(screen.getByRole('button', { name: /Sign In to Console/i }));

    await waitFor(() => {
      expect(authService.login).toHaveBeenCalledWith(
        'admin@factory.com',
        'AdminPassword123!'
      );
      expect(localStorage.getItem(ACCESS_TOKEN_KEY)).toBe('fake-admin-access-token');
    });
  });

  it('rejects login when customer role attempts admin console access', async () => {
    vi.mocked(authService.login).mockResolvedValueOnce({
      access_token: 'customer-token',
      refresh_token: 'customer-refresh',
      token_type: 'bearer',
      expires_in: 900,
    });

    vi.mocked(authService.getMe).mockResolvedValueOnce({
      id: 'cust-123',
      email: 'customer@test.com',
      full_name: 'Regular Customer',
      role: 'CUSTOMER',
      status: 'ACTIVE',
    });

    render(
      <AuthProvider>
        <MemoryRouter>
          <LoginPage />
        </MemoryRouter>
      </AuthProvider>
    );

    fireEvent.change(screen.getByPlaceholderText('admin@factory.com'), {
      target: { value: 'customer@test.com' },
    });
    fireEvent.change(screen.getByPlaceholderText('••••••••••••'), {
      target: { value: 'CustomerPassword123!' },
    });

    fireEvent.click(screen.getByRole('button', { name: /Sign In to Console/i }));

    await waitFor(() => {
      expect(
        screen.getByText(/strictly for factory administrators/i)
      ).toBeInTheDocument();
      expect(localStorage.getItem(ACCESS_TOKEN_KEY)).toBeNull();
    });
  });

  it('redirects unauthenticated users from protected routes to login', () => {
    render(
      <AuthProvider>
        <MemoryRouter initialEntries={['/']}>
          <Routes>
            <Route path="/login" element={<div>Login Page</div>} />
            <Route
              path="/"
              element={
                <ProtectedRoute>
                  <div>Secret Admin Dashboard</div>
                </ProtectedRoute>
              }
            />
          </Routes>
        </MemoryRouter>
      </AuthProvider>
    );

    expect(screen.getByText('Login Page')).toBeInTheDocument();
    expect(screen.queryByText('Secret Admin Dashboard')).not.toBeInTheDocument();
  });
});
