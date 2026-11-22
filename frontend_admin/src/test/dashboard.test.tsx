import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { DashboardPage } from '../features/dashboard/DashboardPage';
import { productService } from '../services/productService';
import { batchService } from '../services/batchService';
import { codeService } from '../services/codeService';
import { rewardService } from '../services/rewardService';
import { redemptionService } from '../services/redemptionService';
import { checkHealth } from '../services/api';

vi.mock('../services/productService');
vi.mock('../services/batchService');
vi.mock('../services/codeService');
vi.mock('../services/rewardService');
vi.mock('../services/redemptionService');
vi.mock('../services/api');

describe('Dashboard Page Rendering', () => {
  let queryClient: QueryClient;

  beforeEach(() => {
    vi.clearAllMocks();
    queryClient = new QueryClient({
      defaultOptions: { queries: { retry: false } },
    });

    vi.mocked(checkHealth).mockResolvedValue({
      status: 'healthy',
      environment: 'production',
      version: '1.0.0',
      timestamp: new Date().toISOString(),
    });

    vi.mocked(productService.listProducts).mockResolvedValue({
      items: [],
      total: 42,
      page: 1,
      page_size: 1,
      pages: 42,
    });

    vi.mocked(batchService.listBatches).mockResolvedValue({
      items: [],
      total: 15,
      page: 1,
      page_size: 1,
      pages: 15,
    });

    vi.mocked(codeService.listCodes).mockImplementation(async (params) => {
      if (params?.status === 'REDEEMED') {
        return { items: [], total: 350, page: 1, page_size: 1, pages: 350 };
      }
      return { items: [], total: 10000, page: 1, page_size: 1, pages: 10000 };
    });

    vi.mocked(rewardService.listRewards).mockResolvedValue({
      items: [],
      total: 8,
      page: 1,
      page_size: 1,
      pages: 8,
    });

    vi.mocked(redemptionService.listRedemptions).mockImplementation(async (params) => {
      if (params?.status === 'PENDING') {
        return { items: [], total: 3, page: 1, page_size: 1, pages: 3 };
      }
      if (params?.status === 'DELIVERED') {
        return { items: [], total: 25, page: 1, page_size: 1, pages: 25 };
      }
      return {
        items: [
          {
            id: 'red-uuid-1',
            customer_id: 'cust-1',
            customer_email: 'john@example.com',
            reward_id: 'rew-1',
            reward_name: 'Drill Bit Set',
            reward_type: 'PHYSICAL_GOOD',
            points_spent: 100,
            status: 'PENDING',
            created_at: new Date().toISOString(),
            updated_at: new Date().toISOString(),
          },
        ],
        total: 28,
        page: 1,
        page_size: 5,
        pages: 6,
      };
    });
  });

  it('renders all live backend KPI metric cards', async () => {
    render(
      <QueryClientProvider client={queryClient}>
        <MemoryRouter>
          <DashboardPage />
        </MemoryRouter>
      </QueryClientProvider>
    );

    expect(
      screen.getByText('Manufacturing & Loyalty Overview')
    ).toBeInTheDocument();

    await waitFor(() => {
      expect(screen.getByText('42')).toBeInTheDocument(); // Catalog Products
      expect(screen.getByText('15')).toBeInTheDocument(); // Batches
      expect(screen.getByText('10,000')).toBeInTheDocument(); // Generated Codes
      expect(screen.getByText('350')).toBeInTheDocument(); // Codes Claimed
      expect(screen.getByText('8')).toBeInTheDocument(); // Available Rewards
      expect(screen.getByText('28')).toBeInTheDocument(); // Total Redemptions
    });

    expect(screen.getByText('Drill Bit Set')).toBeInTheDocument();
    expect(screen.getByText('john@example.com')).toBeInTheDocument();
    expect(screen.getByText('100 pts')).toBeInTheDocument();
  });
});
