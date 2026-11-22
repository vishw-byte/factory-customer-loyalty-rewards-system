import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { CodesPage } from '../features/codes/CodesPage';
import { ToastProvider } from '../components/ui/Toast';
import { codeService } from '../services/codeService';
import { batchService } from '../services/batchService';

vi.mock('../services/codeService');
vi.mock('../services/batchService');

describe('Product Codes Explorer Feature', () => {
  let queryClient: QueryClient;

  beforeEach(() => {
    vi.clearAllMocks();
    queryClient = new QueryClient({
      defaultOptions: { queries: { retry: false } },
    });

    vi.mocked(batchService.listBatches).mockResolvedValue({
      items: [],
      total: 0,
      page: 1,
      page_size: 100,
      pages: 1,
    });

    vi.mocked(codeService.listCodes).mockResolvedValue({
      items: [
        {
          id: 'code-uuid-1',
          batch_id: 'batch-uuid-1',
          serial_number: 'SN-TEST-0001',
          status: 'ACTIVE',
          created_at: new Date().toISOString(),
        },
      ],
      total: 1,
      page: 1,
      page_size: 25,
      pages: 1,
    });
  });

  it('renders code explorer table and revocation trigger', async () => {
    render(
      <QueryClientProvider client={queryClient}>
        <ToastProvider>
          <MemoryRouter>
            <CodesPage />
          </MemoryRouter>
        </ToastProvider>
      </QueryClientProvider>
    );

    await waitFor(() => {
      expect(screen.getByText('SN-TEST-0001')).toBeInTheDocument();
      expect(screen.getByText('ACTIVE')).toBeInTheDocument();
      expect(screen.getByRole('button', { name: /Revoke/i })).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole('button', { name: /Revoke/i }));

    expect(
      screen.getByText('Revoke Unclaimed Product Code')
    ).toBeInTheDocument();
    expect(screen.getByText(/Irreversible Action/i)).toBeInTheDocument();
  });
});
