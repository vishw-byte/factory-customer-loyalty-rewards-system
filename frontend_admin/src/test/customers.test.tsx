import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { CustomersPage } from '../features/customers/CustomersPage';
import { redemptionService } from '../services/redemptionService';

vi.mock('../services/redemptionService');

describe('Observed Customers (Redemption Activity) Feature', () => {
  let queryClient: QueryClient;

  beforeEach(() => {
    vi.clearAllMocks();
    queryClient = new QueryClient({
      defaultOptions: { queries: { retry: false } },
    });
  });

  it('renders observed customers header, limitation notice, and aggregated orders', async () => {
    vi.mocked(redemptionService.listRedemptions).mockResolvedValueOnce({
      items: [
        {
          id: 'red-1',
          customer_id: 'cust-1',
          customer_email: 'buyer@factory.com',
          reward_id: 'rew-1',
          reward_name: 'Precision Drill Bit',
          reward_type: 'PHYSICAL_GOOD',
          points_spent: 150,
          status: 'DELIVERED',
          created_at: '2026-11-20T10:00:00Z',
          updated_at: '2026-11-20T12:00:00Z',
        },
        {
          id: 'red-2',
          customer_id: 'cust-1',
          customer_email: 'buyer@factory.com',
          reward_id: 'rew-2',
          reward_name: 'Safety Goggles',
          reward_type: 'PHYSICAL_GOOD',
          points_spent: 50,
          status: 'PENDING',
          created_at: '2026-11-22T15:00:00Z',
          updated_at: '2026-11-22T15:00:00Z',
        },
      ],
      total: 2,
      page: 1,
      page_size: 100,
      pages: 1,
    });

    render(
      <QueryClientProvider client={queryClient}>
        <MemoryRouter>
          <CustomersPage />
        </MemoryRouter>
      </QueryClientProvider>
    );

    // Verify title and explicit enumeration disclaimer
    expect(
      screen.getByText('Observed Customers (Redemption Activity)')
    ).toBeInTheDocument();
    expect(
      screen.getByText(/Customer Enumeration Limitation & Data Minimization/i)
    ).toBeInTheDocument();
    expect(
      screen.getByText(/Registered customers who have not placed a redemption are not enumerated/i)
    ).toBeInTheDocument();

    // Verify aggregated customer order count and points
    await waitFor(() => {
      expect(screen.getByText('buyer@factory.com')).toBeInTheDocument();
      expect(screen.getByText('2')).toBeInTheDocument(); // 2 orders
      expect(screen.getByText('200 pts')).toBeInTheDocument(); // 150 + 50
    });
  });
});
