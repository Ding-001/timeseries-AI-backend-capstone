import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { UserProvider } from './UserContext';
import Login from './Login';

vi.mock('./api', async (orig) => {
  const mod = await orig();
  return {
    ...mod,
    testConnection: vi.fn(async () => true),
    loginAPI: vi.fn(async () => ({ access_token: 'tok' })),
    getCurrentUserAPI: vi.fn(async () => ({ id: 1, email: 'admin@example.com' })),
    getToken: vi.fn(() => null),
    getRememberedEmail: vi.fn(() => null),
  };
});

const renderPage = () =>
  render(
    <UserProvider>
      <MemoryRouter>
        <Login />
      </MemoryRouter>
    </UserProvider>
  );

describe('Login page', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('validates inputs and shows error for missing email', async () => {
    renderPage();
    const signInBtn = screen.getByRole('button', { name: /sign in/i });
    fireEvent.click(signInBtn);
    expect(await screen.findByText(/Email is required/i)).toBeInTheDocument();
  });

  it('shows invalid email format error', async () => {
    renderPage();
    fireEvent.change(screen.getAllByPlaceholderText(/Email/i)[0], { target: { value: 'bad' } });
    fireEvent.change(screen.getByPlaceholderText(/Password/i), { target: { value: 'x' } });
    fireEvent.click(screen.getByRole('button', { name: /sign in/i }));
    expect(await screen.findByText(/Invalid email format/i)).toBeInTheDocument();
  });

  it('shows missing password error', async () => {
    renderPage();
    fireEvent.change(screen.getAllByPlaceholderText(/Email/i)[0], { target: { value: 'a@b.com' } });
    fireEvent.click(screen.getByRole('button', { name: /sign in/i }));
    expect(await screen.findByText(/Password is required/i)).toBeInTheDocument();
  });

  it('submits and navigates on success', async () => {
    renderPage();
    fireEvent.change(screen.getAllByPlaceholderText(/Email/i)[0], { target: { value: 'admin@example.com' } });
    fireEvent.change(screen.getByPlaceholderText(/Password/i), { target: { value: 'secret' } });
    fireEvent.click(screen.getByRole('button', { name: /sign in/i }));
    await waitFor(() => expect(screen.getByText(/Connecting to backend/i)).toBeInTheDocument());
  });

  it('shows backend unreachable error', async () => {
    const { testConnection } = await import('./api');
    vi.mocked(testConnection).mockResolvedValueOnce(false as any);
    renderPage();
    fireEvent.change(screen.getAllByPlaceholderText(/Email/i)[0], { target: { value: 'admin@example.com' } });
    fireEvent.change(screen.getByPlaceholderText(/Password/i), { target: { value: 'secret' } });
    fireEvent.click(screen.getByRole('button', { name: /sign in/i }));
    expect(await screen.findByText(/Unable to connect to backend server/i)).toBeInTheDocument();
  });

  it('shows login failed message from API', async () => {
    const { loginAPI } = await import('./api');
    vi.mocked(loginAPI).mockRejectedValueOnce(new Error('Invalid credentials'));
    renderPage();
    fireEvent.change(screen.getAllByPlaceholderText(/Email/i)[0], { target: { value: 'admin@example.com' } });
    fireEvent.change(screen.getByPlaceholderText(/Password/i), { target: { value: 'bad' } });
    fireEvent.click(screen.getByRole('button', { name: /sign in/i }));
    expect(await screen.findByText(/Login failed: Invalid credentials/i)).toBeInTheDocument();
  });
});


