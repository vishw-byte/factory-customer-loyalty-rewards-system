import { apiClient } from './api';
import {
  AdminRedemptionDetailResponse,
  AdminRedemptionResponse,
  PaginatedResponse,
  RedemptionStatus,
  RedemptionStatusUpdate,
} from '../types';

export const redemptionService = {
  listRedemptions: async (params?: {
    page?: number;
    page_size?: number;
    status?: RedemptionStatus;
    search?: string;
  }): Promise<PaginatedResponse<AdminRedemptionResponse>> => {
    const response = await apiClient.get<
      PaginatedResponse<AdminRedemptionResponse>
    >('/admin/redemptions', { params });
    return response.data;
  },

  getRedemptionDetail: async (
    id: string
  ): Promise<AdminRedemptionDetailResponse> => {
    const response = await apiClient.get<AdminRedemptionDetailResponse>(
      `/admin/redemptions/${id}`
    );
    return response.data;
  },

  updateRedemptionStatus: async (
    id: string,
    payload: RedemptionStatusUpdate
  ): Promise<AdminRedemptionDetailResponse> => {
    const response = await apiClient.patch<AdminRedemptionDetailResponse>(
      `/admin/redemptions/${id}/status`,
      payload
    );
    return response.data;
  },
};
