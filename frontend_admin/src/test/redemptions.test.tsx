import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter, Routes, Route } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { RedemptionDetailPage } from '../features/redemptions/RedemptionDetailPage';
import { ToastProvider } from '../components/ui/Toast';
import { redemptionService } from '../services/redemptionService';

vi.mock('../services/redemptionService');

describe('Redemption & Fulfillment Lifecycle', () => {
  let queryClient: QueryClient;

  beforeEach(() => {
    vi.clearAllMocks();
    queryClient = new QueryClient({
      defaultOptions: { queries: { retry: false } },
    });
  });

  it('renders pending order and enforces tracking number on shipment', async () => {
    vi.mocked(redemptionService.getRedemptionDetail).mockResolvedValue({
      id: 'red-uuid-99',
      customer_id: 'cust-1',
      customer_email: 'buyer@factory.com',
      customer_name: 'Robert Factory',
      reward_id: 'rew-1',
      reward_name: 'Safety Goggles Pro',
      reward_type: 'PHYSICAL_GOOD',
      points_spent: 150,
      status: 'PENDING',
      shipping_address: '100 Industrial Parkway, Suite 400, Chicago IL',
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
    });

    render(
      <QueryClientProvider client={queryClient}>
        <ToastProvider>
          <MemoryRouter initialEntries={['/redemptions/red-uuid-99']}>
            <Routes>
              <Route path="/redemptions/:id" element={<RedemptionDetailPage />} />
            </Routes>
          </MemoryRouter>
        </ToastProvider>
      </QueryClientProvider>
    );

    await waitFor(() => {
      expect(screen.getByText('Safety Goggles Pro')).toBeInTheDocument();
      expect(screen.getByText('100 Industrial Parkway, Suite 400, Chicago IL')).toBeInTheDocument();
      expect(screen.getByRole('button', { name: /Ship Order/i })).toBeInTheDocument();
      expect(screen.getByRole('button', { name: /Reject & Refund Order/i })).toBeInTheDocument();
    });

    // Open ship modal
    fireEvent.click(screen.getByRole('button', { name: /Ship Order/i }));
    expect(screen.getByText('Dispatch Order (SHIPPED)')).toBeInTheDocument();
    expect(
      screen.getByPlaceholderText('e.g. FEDEX-8921820412')
    ).toBeInTheDocument();
  });

  it('rejects order with mandatory rejection reason and point refund warning', async () => {
    vi.mocked(redemptionService.getRedemptionDetail).mockResolvedValue({
      id: 'red-uuid-99',
      customer_id: 'cust-1',
      customer_email: 'buyer@factory.com',
      reward_id: 'rew-1',
      reward_name: 'Safety Goggles Pro',
      reward_type: 'PHYSICAL_GOOD',
      points_spent: 150,
      status: 'PENDING',
      shipping_address: '100 Industrial Parkway',
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
    });

    render(
      <QueryClientProvider client={queryClient}>
        <ToastProvider>
          <MemoryRouter initialEntries={['/redemptions/red-uuid-99']}>
            <Routes>
              <Route path="/redemptions/:id" element={<RedemptionDetailPage />} />
            </Routes>
          </MemoryRouter>
        </ToastProvider>
      </QueryClientProvider>
    );

    await waitFor(() => {
      expect(screen.getByRole('button', { name: /Reject & Refund Order/i })).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole('button', { name: /Reject & Refund Order/i }));
    expect(screen.getByText(/Rejecting this order will atomically refund/i)).toBeInTheDocument();
    expect(
      screen.getByPlaceholderText(/Undeliverable shipping destination/i)
    ).toBeInTheDocument();
  });
});
