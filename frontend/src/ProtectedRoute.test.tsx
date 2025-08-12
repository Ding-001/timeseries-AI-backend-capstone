import { describe, it, expect, vi, beforeEach } from 'vitest';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { render, screen } from '@testing-library/react';
import ProtectedRoute from './ProtectedRoute';
import { UserProvider } from './UserContext';
import { getToken } from './api';

vi.mock('./api', async (orig) => {
  const mod = await orig();
  return {
    ...mod,
    getToken: vi.fn(() => null),
  };
});

const ProtectedPage = () => <div>Protected</div>;
const Login = () => <div>Login</div>;

function renderWithRouter(initialPath = '/protected') {
  return render(
    <UserProvider>
      <MemoryRouter initialEntries={[initialPath]}>
        <Routes>
          <Route path="/" element={<Login />} />
          <Route
            path="/protected"
            element={
              <ProtectedRoute>
                <ProtectedPage />
              </ProtectedRoute>
            }
          />
        </Routes>
      </MemoryRouter>
    </UserProvider>
  );
}

describe('ProtectedRoute', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('redirects to / when not authenticated', async () => {
    const { container } = renderWithRouter('/protected');
    expect(container.textContent).toContain('Login');
  });

  it('renders children when token exists', async () => {
    vi.mocked(getToken).mockReturnValueOnce('tok');
    render(
      <UserProvider>
        <MemoryRouter initialEntries={["/protected"]}>
          <Routes>
            <Route path="/" element={<Login />} />
            <Route path="/protected" element={<ProtectedRoute><ProtectedPage /></ProtectedRoute>} />
          </Routes>
        </MemoryRouter>
      </UserProvider>
    );
    expect(screen.getByText('Protected')).toBeInTheDocument();
  });

  it('renders children when currentUser exists without token', async () => {
    render(
      <UserProvider initialUser={{ id: 1 }}>
        <MemoryRouter initialEntries={["/protected"]}>
          <Routes>
            <Route path="/" element={<Login />} />
            <Route path="/protected" element={<ProtectedRoute><ProtectedPage /></ProtectedRoute>} />
          </Routes>
        </MemoryRouter>
      </UserProvider>
    );
    expect(screen.getByText('Protected')).toBeInTheDocument();
  });
});


