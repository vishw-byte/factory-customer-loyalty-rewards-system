import { apiClient } from './api';
import {
  PaginatedResponse,
  Reward,
  RewardCreate,
  RewardStatus,
  RewardUpdate,
} from '../types';

export const rewardService = {
  listRewards: async (params?: {
    page?: number;
    page_size?: number;
    search?: string;
    status?: RewardStatus;
  }): Promise<PaginatedResponse<Reward>> => {
    const response = await apiClient.get<PaginatedResponse<Reward>>(
      '/admin/rewards',
      { params }
    );
    return response.data;
  },

  getReward: async (id: string): Promise<Reward> => {
    const response = await apiClient.get<Reward>(`/admin/rewards/${id}`);
    return response.data;
  },

  createReward: async (payload: RewardCreate): Promise<Reward> => {
    const response = await apiClient.post<Reward>('/admin/rewards', payload);
    return response.data;
  },

  updateReward: async (id: string, payload: RewardUpdate): Promise<Reward> => {
    const response = await apiClient.put<Reward>(
      `/admin/rewards/${id}`,
      payload
    );
    return response.data;
  },

  updateRewardStatus: async (
    id: string,
    status: RewardStatus
  ): Promise<Reward> => {
    const response = await apiClient.patch<Reward>(
      `/admin/rewards/${id}/status`,
      { status }
    );
    return response.data;
  },
};
