import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import DataPreviewTable from './DataPreviewTable';
import { UserProvider } from '../UserContext';

const renderWithProvider = (ui) => render(<UserProvider>{ui}</UserProvider>);

describe('DataPreviewTable', () => {
  it('renders upload prompt when no data', () => {
    renderWithProvider(<DataPreviewTable headers={[]} data={[]} hasFileSelected={false} />);
    expect(screen.getByText(/Please upload CSV or Excel file to preview/i)).toBeInTheDocument();
  });

  it('renders processing state when hasFileSelected but no data', () => {
    renderWithProvider(<DataPreviewTable headers={[]} data={[]} hasFileSelected={true} />);
    expect(screen.getByText(/Processing file/i)).toBeInTheDocument();
  });

  it('renders grid and counter when data provided', () => {
    const headers = ['a', 'b', 'c'];
    const data = [{ a: '1', b: '2', c: '9' }, { a: '3', b: '4', c: '10' }];
    renderWithProvider(<DataPreviewTable headers={headers} data={data} hasFileSelected={false} />);
    // counter is split across nodes; assert parts
    expect(screen.getByText(/2\s*rows/i)).toBeInTheDocument();
    expect(screen.getByText(/3\s*columns/i)).toBeInTheDocument();
    // DataGrid is virtualized; not all headers render simultaneously. Assert ARIA columns count.
    const grid = screen.getByRole('grid');
    expect(grid.getAttribute('aria-colcount')).toBe('4'); // # + a,b,c
  });
});


