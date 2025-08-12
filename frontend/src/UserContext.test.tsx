import { describe, it, expect, vi } from 'vitest';
import { renderHook, act } from '@testing-library/react';
import { UserProvider, useUser } from './UserContext';

vi.mock('./api', async (orig) => {
  const mod = await orig();
  return {
    ...mod,
    removeToken: vi.fn(),
  };
});

describe('UserContext', () => {
  it('toggleTheme flips isDarkMode', () => {
    const wrapper = ({ children }) => <UserProvider>{children}</UserProvider>;
    const { result } = renderHook(() => useUser(), { wrapper });
    const initial = result.current.isDarkMode;
    act(() => result.current.toggleTheme());
    expect(result.current.isDarkMode).toBe(!initial);
  });

  it('login and logout updates currentUser', () => {
    const wrapper = ({ children }) => <UserProvider>{children}</UserProvider>;
    const { result } = renderHook(() => useUser(), { wrapper });
    act(() => result.current.login({ email: 'a@b.com' }));
    expect(result.current.currentUser?.email).toBe('a@b.com');
    // avoid real navigation in test
    const oldHref = window.location.href;
    Object.defineProperty(window, 'location', { value: { href: oldHref }, writable: true });
    act(() => result.current.logout());
    expect(result.current.currentUser).toBeNull();
  });

  it('sidebar and fileId setters work', () => {
    const wrapper = ({ children }) => <UserProvider>{children}</UserProvider>;
    const { result } = renderHook(() => useUser(), { wrapper });
    const initial = result.current.sidebarOpen;
    act(() => result.current.toggleSidebar());
    expect(result.current.sidebarOpen).toBe(!initial);
    act(() => result.current.setFileId('fid123'));
    expect(result.current.fileId).toBe('fid123');
  });
});


