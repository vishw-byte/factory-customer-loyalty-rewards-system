import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { RewardsPage } from '../features/rewards/RewardsPage';
import { ToastProvider } from '../components/ui/Toast';
import { rewardService } from '../services/rewardService';

vi.mock('../services/rewardService');

describe('Rewards Catalog Management Feature', () => {
  let queryClient: QueryClient;

  beforeEach(() => {
    vi.clearAllMocks();
    queryClient = new QueryClient({
      defaultOptions: { queries: { retry: false } },
    });

    vi.mocked(rewardService.listRewards).mockResolvedValue({
      items: [
        {
          id: 'rew-uuid-1',
          name: 'Factory Branded Work Gloves',
          description: 'Reinforced kevlar stitching work gloves.',
          points_required: 250,
          stock_quantity: 45,
          redeemed_count: 12,
          status: 'ACTIVE',
          created_at: new Date().toISOString(),
          updated_at: new Date().toISOString(),
        },
      ],
      total: 1,
      page: 1,
      page_size: 20,
      pages: 1,
    });
  });

  it('renders reward catalog items and stock metrics', async () => {
    render(
      <QueryClientProvider client={queryClient}>
        <ToastProvider>
          <MemoryRouter>
            <RewardsPage />
          </MemoryRouter>
        </ToastProvider>
      </QueryClientProvider>
    );

    await waitFor(() => {
      expect(
        screen.getByText('Factory Branded Work Gloves')
      ).toBeInTheDocument();
      expect(screen.getByText('250 pts')).toBeInTheDocument();
      expect(screen.getByText('45')).toBeInTheDocument();
      expect(screen.getByText('12')).toBeInTheDocument();
    });
  });
});
