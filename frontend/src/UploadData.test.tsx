import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import UploadData from './UploadData';
import { UserProvider } from './UserContext';
import * as api from './api';

// Mock worker and file parsing
class MockWorker {
  onmessage = null as any;
  onerror = null as any;
  postMessage() {
    setTimeout(() => {
      // default: return simple headers and two rows
      this.onmessage && this.onmessage({ data: { headers: ['BuildingId','SpaceId','Level','Timeslot'], data: [{},{}] } });
    }, 0);
  }
  terminate() {}
}

vi.stubGlobal('Worker', MockWorker as any);

vi.mock('./api', () => ({
  getToken: vi.fn(() => 'tok'),
  uploadSensorData: vi.fn(async () => ({
    is_new_upload: true,
    filename: 'test.csv',
    rows: 2,
    columns: ['BuildingId','SpaceId','Level','Timeslot'],
    file_id: 'fid-1'
  }))
}));

const renderPage = () => render(
  <UserProvider>
    <MemoryRouter>
      <UploadData />
    </MemoryRouter>
  </UserProvider>
);

function createFile(name: string, type = 'text/csv', content = 'BuildingId,SpaceId,Level,Timeslot\na,b,1,2025-01-01\n') {
  return new File([content], name, { type });
}

describe('UploadData', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('shows login warning when no token', () => {
    // use mocked module export
    vi.mocked(api.getToken as any).mockReturnValueOnce(null as any);
    renderPage();
    expect(screen.getByText(/Please login before uploading files/i)).toBeInTheDocument();
  });

  it('select csv and preview appears', async () => {
    renderPage();
    fireEvent.click(screen.getByText('CSV'));
    const input = (document.querySelector('input[type="file"]') as HTMLInputElement);
    const file = createFile('test.csv');
    fireEvent.change(input, { target: { files: [file] } });
    await waitFor(() => expect(screen.getByText(/Preview \(Max 100 rows\)/i)).toBeInTheDocument());
  });

  it('shows missing required fields error before upload when headers incomplete', async () => {
    // override worker to return incomplete headers
    (globalThis as any).Worker = class extends MockWorker {
      postMessage() {
        setTimeout(() => {
          this.onmessage && this.onmessage({ data: { headers: ['OnlyHeader'], data: [{},{}] } });
        }, 0);
      }
    } as any;
    renderPage();
    fireEvent.click(screen.getByText('CSV'));
    const input = document.querySelector('input[type="file"]') as HTMLInputElement;
    fireEvent.change(input, { target: { files: [createFile('bad.csv')] } });
    await waitFor(() => screen.getByText(/Preview \(Max 100 rows\)/i));
    const uploadBtn = await waitFor(() => screen.getByRole('button', { name: /Upload/i }), { timeout: 3000 });
    await waitFor(() => expect(uploadBtn).toBeEnabled(), { timeout: 3000 });
    fireEvent.click(uploadBtn);
    expect(await screen.findByText(/Missing required fields/i)).toBeInTheDocument();
  });

  it('uploads successfully and shows Ask Question button', async () => {
    // restore worker normal behavior
    (globalThis as any).Worker = MockWorker as any;
    renderPage();
    fireEvent.click(screen.getByText('CSV'));
    const input = document.querySelector('input[type="file"]') as HTMLInputElement;
    fireEvent.change(input, { target: { files: [createFile('ok.csv')] } });
    await waitFor(() => screen.getByText(/Preview \(Max 100 rows\)/i));
    const uploadBtn = await waitFor(() => screen.getByRole('button', { name: /Upload/i }), { timeout: 3000 });
    await waitFor(() => expect(uploadBtn).toBeEnabled(), { timeout: 3000 });
    fireEvent.click(uploadBtn);
    await waitFor(() => expect(screen.getByText(/File uploaded successfully!/i)).toBeInTheDocument());
    const askButtons = screen.getAllByText(/Ask Question/i);
    // Second one is clickable button
    expect(askButtons.length).toBeGreaterThan(0);
  });
});


