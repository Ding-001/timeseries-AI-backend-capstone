import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import {
  getToken,
  setToken,
  removeToken,
  getRememberedEmail,
  setRememberedEmail,
  removeRememberedEmail,
  loginAPI,
  registerAPI,
  testConnection,
  askQuestionAPI,
  uploadSensorData,
  getSensorDataAPI,
  getWeatherDataAPI,
  getComprehensiveDateInfoAPI,
  getChatHistoryAPI,
  getRealtimeForecastAPI,
  getAnomalySummaryAPI,
  updateUserInfoAPI,
  updatePasswordAPI,
} from './api';

const API_BASE = (import.meta.env?.VITE_API_URL) || 'http://localhost:8000/api/v1';

describe('api utilities', () => {
  const originalFetch = global.fetch;

  beforeEach(() => {
    vi.stubGlobal('fetch', vi.fn());
    localStorage.clear();
    sessionStorage.clear();
  });

  afterEach(() => {
    vi.restoreAllMocks();
    // @ts-ignore
    global.fetch = originalFetch;
  });

  it('setToken stores in sessionStorage and clears localStorage', () => {
    localStorage.setItem('access_token', 'old');
    setToken('abc');
    expect(sessionStorage.getItem('access_token')).toBe('abc');
    expect(localStorage.getItem('access_token')).toBeNull();
  });

  it('getToken prioritizes localStorage then sessionStorage', () => {
    expect(getToken()).toBeNull();
    sessionStorage.setItem('access_token', 's');
    expect(getToken()).toBe('s');
    localStorage.setItem('access_token', 'l');
    // localStorage overrides
    expect(getToken()).toBe('l');
  });

  it('removeToken clears both', () => {
    localStorage.setItem('access_token', 'l');
    sessionStorage.setItem('access_token', 's');
    removeToken();
    expect(localStorage.getItem('access_token')).toBeNull();
    expect(sessionStorage.getItem('access_token')).toBeNull();
  });

  it('remembered email helpers work', () => {
    expect(getRememberedEmail()).toBeNull();
    setRememberedEmail('a@b.com');
    expect(getRememberedEmail()).toBe('a@b.com');
    removeRememberedEmail();
    expect(getRememberedEmail()).toBeNull();
  });

  it('loginAPI success stores token', async () => {
    const tokenResponse = { access_token: 'tok' };
    vi.mocked(fetch).mockResolvedValueOnce(
      new Response(JSON.stringify(tokenResponse), { status: 200 }) as any
    );
    const data = await loginAPI('e@x.com', 'pw');
    expect(data).toEqual(tokenResponse);
    expect(sessionStorage.getItem('access_token')).toBe('tok');
  });

  it('loginAPI failure throws message from detail', async () => {
    vi.mocked(fetch).mockResolvedValueOnce(
      new Response(JSON.stringify({ detail: 'Login failed x' }), { status: 400 }) as any
    );
    await expect(loginAPI('e@x.com', 'pw')).rejects.toThrow('Login failed x');
  });

  it('registerAPI success returns json', async () => {
    const payload = { ok: true };
    vi.mocked(fetch).mockResolvedValueOnce(
      new Response(JSON.stringify(payload), { status: 200 }) as any
    );
    const res = await registerAPI('a@b.com', 'pw', 'name');
    expect(res).toEqual(payload);
  });

  it('testConnection true/false', async () => {
    vi.mocked(fetch).mockResolvedValueOnce(new Response('', { status: 200 }) as any);
    await expect(testConnection()).resolves.toBe(true);
    vi.mocked(fetch).mockRejectedValueOnce(new Error('net'));
    await expect(testConnection()).resolves.toBe(false);
  });

  it('askQuestionAPI requires token', async () => {
    await expect(askQuestionAPI('q', 'fid')).rejects.toThrow('Please login first');
    sessionStorage.setItem('access_token', 't');
    vi.mocked(fetch).mockResolvedValueOnce(
      new Response(JSON.stringify({ answer: 'ok' }), { status: 200 }) as any
    );
    const res = await askQuestionAPI('q', 'fid');
    expect(res).toEqual({ answer: 'ok' });
    const call = vi.mocked(fetch).mock.calls[0][0] as string;
    expect(call).toBe(`${API_BASE}/question/ask`);
  });

  it('uploadSensorData requires token and handles 401', async () => {
    await expect(uploadSensorData(new File(['a'], 'a.csv'))).rejects.toThrow('Please login first');
    sessionStorage.setItem('access_token', 'tok');
    vi.mocked(fetch).mockResolvedValueOnce(new Response('', { status: 401 }) as any);
    await expect(uploadSensorData(new File(['a'], 'a.csv'))).rejects.toThrow(/Authentication failed/);
  });

  it('getSensorDataAPI builds query string correctly', async () => {
    vi.mocked(fetch).mockResolvedValueOnce(new Response(JSON.stringify({ items: [] }), { status: 200 }) as any);
    await getSensorDataAPI({ space: 'A', metric: 'CO2', start_time: '2025-01-01', end_time: '2025-01-02', limit: 10 });
    const url = vi.mocked(fetch).mock.calls[0][0] as string;
    expect(url).toContain('/data/sensor-data?');
    expect(url).toContain('space=A');
    expect(url).toContain('metric=CO2');
    expect(url).toContain('start_time=2025-01-01');
    expect(url).toContain('end_time=2025-01-02');
    expect(url).toContain('limit=10');
  });

  it('getWeatherDataAPI and comprehensive date use provided date and handle server error detail', async () => {
    // weather happy
    vi.mocked(fetch).mockResolvedValueOnce(new Response(JSON.stringify({ ok: true }), { status: 200 }) as any);
    const w = await getWeatherDataAPI('2025-02-03');
    expect(w).toEqual({ ok: true });
    const url1 = vi.mocked(fetch).mock.calls[0][0] as string;
    expect(url1).toContain('date_str=2025-02-03');

    // comprehensive error with detail
    vi.mocked(fetch).mockResolvedValueOnce(
      new Response(JSON.stringify({ detail: 'bad date' }), { status: 400 }) as any
    );
    await expect(getComprehensiveDateInfoAPI('2025-02-03')).rejects.toThrow('bad date');
  });

  it('history 404 yields friendly Not Found error', async () => {
    vi.mocked(fetch).mockResolvedValueOnce(new Response('', { status: 404 }) as any);
    await expect(getChatHistoryAPI()).rejects.toThrow('Not Found');
  });

  it('getRealtimeForecastAPI and getAnomalySummaryAPI succeed', async () => {
    vi.mocked(fetch).mockResolvedValueOnce(new Response(JSON.stringify({ items: [1] }), { status: 200 }) as any);
    const a = await getRealtimeForecastAPI(2);
    expect(a).toEqual({ items: [1] });
    vi.mocked(fetch).mockResolvedValueOnce(new Response(JSON.stringify({ summary: true }), { status: 200 }) as any);
    const b = await getAnomalySummaryAPI();
    expect(b).toEqual({ summary: true });
  });

  it('updateUserInfoAPI sends bearer token and handles 401', async () => {
    sessionStorage.setItem('access_token', 'tok');
    // success
    vi.mocked(fetch).mockResolvedValueOnce(new Response(JSON.stringify({ ok: true }), { status: 200 }) as any);
    const res = await updateUserInfoAPI({ name: 'x' });
    expect(res).toEqual({ ok: true });
    const [, init] = vi.mocked(fetch).mock.calls[0] as [string, RequestInit];
    // @ts-ignore
    expect(init.headers.Authorization).toBe('Bearer tok');
    // 401
    vi.mocked(fetch).mockResolvedValueOnce(new Response(JSON.stringify({ detail: 'nope' }), { status: 401 }) as any);
    await expect(updateUserInfoAPI({ name: 'x' })).rejects.toThrow(/Authentication failed/);
  });

  it('updatePasswordAPI success and 403 handled', async () => {
    sessionStorage.setItem('access_token', 'tok');
    vi.mocked(fetch).mockResolvedValueOnce(new Response(JSON.stringify({ ok: true }), { status: 200 }) as any);
    const ok = await updatePasswordAPI('a', 'b');
    expect(ok).toEqual({ ok: true });
    vi.mocked(fetch).mockResolvedValueOnce(new Response(JSON.stringify({ detail: 'forbidden' }), { status: 403 }) as any);
    await expect(updatePasswordAPI('a', 'b')).rejects.toThrow(/Authentication failed/);
  });
});


