import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter, Routes, Route } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { BatchDetailPage } from '../features/batches/BatchDetailPage';
import { ToastProvider } from '../components/ui/Toast';
import { batchService } from '../services/batchService';

vi.mock('../services/batchService');

describe('Batch Operations & Packaging Export', () => {
  let queryClient: QueryClient;

  beforeEach(() => {
    vi.clearAllMocks();
    queryClient = new QueryClient({
      defaultOptions: { queries: { retry: false } },
    });

    vi.mocked(batchService.getBatch).mockResolvedValue({
      id: 'batch-uuid-10',
      product_id: 'prod-uuid-1',
      batch_number: 'BATCH-2026-DRL-001',
      quantity: 5000,
      generated_count: 5000,
      claimed_count: 120,
      manufacturing_date: '2026-11-20',
      status: 'ACTIVE',
      product: {
        id: 'prod-uuid-1',
        name: 'Drill 20V',
        sku: 'DRL-20V-001',
        category: 'Power Tools',
        default_points: 100,
        packaging_type: 'Box',
        is_active: true,
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString(),
      },
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
    });

    vi.mocked(batchService.getExportStatus).mockResolvedValue({
      batch_id: 'batch-uuid-10',
      is_available: true,
      download_count: 1,
      max_downloads: 3,
      expires_at: new Date(Date.now() + 86400000).toISOString(),
      is_finalized: false,
      message: 'Export manifest ready for packaging printing.',
    });

    vi.mocked(batchService.listBatchCodes).mockResolvedValue({
      items: [
        {
          id: 'code-1',
          batch_id: 'batch-uuid-10',
          serial_number: 'SN-BATCH-2026-0001',
          status: 'ACTIVE',
          created_at: new Date().toISOString(),
        },
      ],
      total: 1,
      page: 1,
      page_size: 20,
      pages: 1,
    });
  });

  it('renders batch detail metrics and export status card', async () => {
    render(
      <QueryClientProvider client={queryClient}>
        <ToastProvider>
          <MemoryRouter initialEntries={['/batches/batch-uuid-10']}>
            <Routes>
              <Route path="/batches/:id" element={<BatchDetailPage />} />
            </Routes>
          </MemoryRouter>
        </ToastProvider>
      </QueryClientProvider>
    );

    await waitFor(() => {
      expect(screen.getByText('BATCH-2026-DRL-001')).toBeInTheDocument();
      expect(screen.getByText(/5,000 units/i)).toBeInTheDocument();
      expect(screen.getByText('Download Manifest CSV')).toBeInTheDocument();
      expect(screen.getByText(/Finalize & Burn/i)).toBeInTheDocument();
      expect(screen.getByText('SN-BATCH-2026-0001')).toBeInTheDocument();
    });
  });
});
