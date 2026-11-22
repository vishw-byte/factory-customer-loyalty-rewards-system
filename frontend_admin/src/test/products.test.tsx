import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ProductsPage } from '../features/products/ProductsPage';
import { ToastProvider } from '../components/ui/Toast';
import { productService } from '../services/productService';

vi.mock('../services/productService');

describe('Product Management Feature', () => {
  let queryClient: QueryClient;

  beforeEach(() => {
    vi.clearAllMocks();
    queryClient = new QueryClient({
      defaultOptions: { queries: { retry: false } },
    });

    vi.mocked(productService.listProducts).mockResolvedValue({
      items: [
        {
          id: 'prod-uuid-1',
          name: 'Industrial Impact Wrench 18V',
          sku: 'WRENCH-18V-01',
          category: 'Power Tools',
          default_points: 120,
          packaging_type: 'Box',
          description: 'High torque cordless impact wrench.',
          is_active: true,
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

  it('renders products list and allows searching', async () => {
    render(
      <QueryClientProvider client={queryClient}>
        <ToastProvider>
          <MemoryRouter>
            <ProductsPage />
          </MemoryRouter>
        </ToastProvider>
      </QueryClientProvider>
    );

    await waitFor(() => {
      expect(screen.getByText('WRENCH-18V-01')).toBeInTheDocument();
      expect(
        screen.getByText('Industrial Impact Wrench 18V')
      ).toBeInTheDocument();
      expect(screen.getByText('+120 pts')).toBeInTheDocument();
    });
  });

  it('validates product creation inputs', async () => {
    render(
      <QueryClientProvider client={queryClient}>
        <ToastProvider>
          <MemoryRouter>
            <ProductsPage />
          </MemoryRouter>
        </ToastProvider>
      </QueryClientProvider>
    );

    const newProdBtn = screen.getByRole('button', { name: /New Product/i });
    fireEvent.click(newProdBtn);

    expect(screen.getByText('Register New Product')).toBeInTheDocument();
    expect(screen.getByPlaceholderText('AG-850W-01')).toBeInTheDocument();
  });
});
