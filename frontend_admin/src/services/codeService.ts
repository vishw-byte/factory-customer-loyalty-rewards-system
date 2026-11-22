import { apiClient } from './api';
import {
  CodeResponse,
  CodeRevokeResponse,
  CodeStatus,
  PaginatedResponse,
} from '../types';

export const codeService = {
  listCodes: async (params?: {
    page?: number;
    page_size?: number;
    batch_id?: string;
    status?: CodeStatus | string;
    serial_number?: string;
  }): Promise<PaginatedResponse<CodeResponse>> => {
    const response = await apiClient.get<PaginatedResponse<CodeResponse>>(
      '/admin/codes',
      { params }
    );
    return response.data;
  },

  getCode: async (id: string): Promise<CodeResponse> => {
    const response = await apiClient.get<CodeResponse>(`/admin/codes/${id}`);
    return response.data;
  },

  revokeCode: async (
    id: string,
    reason?: string
  ): Promise<CodeRevokeResponse> => {
    const response = await apiClient.patch<CodeRevokeResponse>(
      `/admin/codes/${id}/revoke`,
      null,
      { params: reason ? { reason } : undefined }
    );
    return response.data;
  },
};
