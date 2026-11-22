import { apiClient } from './api';
import {
  PaginatedResponse,
  Product,
  ProductCreate,
  ProductUpdate,
} from '../types';

export const productService = {
  listProducts: async (params?: {
    page?: number;
    page_size?: number;
    search?: string;
    is_active?: boolean;
  }): Promise<PaginatedResponse<Product>> => {
    const response = await apiClient.get<PaginatedResponse<Product>>(
      '/admin/products',
      { params }
    );
    return response.data;
  },

  getProduct: async (id: string): Promise<Product> => {
    const response = await apiClient.get<Product>(`/admin/products/${id}`);
    return response.data;
  },

  createProduct: async (payload: ProductCreate): Promise<Product> => {
    const response = await apiClient.post<Product>('/admin/products', payload);
    return response.data;
  },

  updateProduct: async (id: string, payload: ProductUpdate): Promise<Product> => {
    const response = await apiClient.put<Product>(
      `/admin/products/${id}`,
      payload
    );
    return response.data;
  },

  updateProductStatus: async (
    id: string,
    is_active: boolean
  ): Promise<Product> => {
    const response = await apiClient.patch<Product>(
      `/admin/products/${id}/status`,
      { is_active }
    );
    return response.data;
  },

  deleteProduct: async (id: string): Promise<void> => {
    await apiClient.delete(`/admin/products/${id}`);
  },
};
