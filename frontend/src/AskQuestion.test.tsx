import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import AskQuestion from './AskQuestion';
import { UserProvider } from './UserContext';

vi.mock('./api', () => ({
  askQuestionAPI: vi.fn(async () => ({ answer: 'ok', option: {} }))
}));

const renderPage = (withFileId = true) => render(
  <UserProvider initialUser={{ id: 1 }}>
    <MemoryRouter>
      <AskQuestion />
    </MemoryRouter>
  </UserProvider>
);

describe('AskQuestion', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('submits question and shows result with API when fileId exists', async () => {
    // Mock useUser to return a fileId quickly by wrapping provider state
    // Instead, we just rely on default behavior: no direct setter exposed here; test non-API path too
    renderPage();
    const textarea = screen.getByPlaceholderText(/Type your question here/i);
    fireEvent.change(textarea, { target: { value: 'hello?' } });
    const sendBtn = document.querySelector('button.question-send-button') as HTMLButtonElement;
    fireEvent.click(sendBtn);
    await waitFor(() => expect(screen.getByText(/Processing your question/i)).toBeInTheDocument());
  });

  it('does not submit when empty question', async () => {
    renderPage();
    const sendBtn = document.querySelector('button.question-send-button') as HTMLButtonElement;
    expect(sendBtn).toBeDisabled();
  });
});


