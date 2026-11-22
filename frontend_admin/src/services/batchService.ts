import { apiClient } from './api';
import {
  Batch,
  BatchCreate,
  BatchStatus,
  BatchUpdate,
  CodeGenerateRequest,
  CodeGenerateResponse,
  CodeResponse,
  ExportFinalizeResponse,
  ExportStatusResponse,
  PaginatedResponse,
} from '../types';

export const batchService = {
  listBatches: async (params?: {
    page?: number;
    page_size?: number;
    product_id?: string;
    status?: BatchStatus;
    search?: string;
  }): Promise<PaginatedResponse<Batch>> => {
    const response = await apiClient.get<PaginatedResponse<Batch>>(
      '/admin/batches',
      { params }
    );
    return response.data;
  },

  getBatch: async (id: string): Promise<Batch> => {
    const response = await apiClient.get<Batch>(`/admin/batches/${id}`);
    return response.data;
  },

  createBatch: async (payload: BatchCreate): Promise<Batch> => {
    const response = await apiClient.post<Batch>('/admin/batches', payload);
    return response.data;
  },

  updateBatch: async (id: string, payload: BatchUpdate): Promise<Batch> => {
    const response = await apiClient.put<Batch>(`/admin/batches/${id}`, payload);
    return response.data;
  },

  updateBatchStatus: async (
    id: string,
    status: BatchStatus
  ): Promise<Batch> => {
    const response = await apiClient.patch<Batch>(
      `/admin/batches/${id}/status`,
      { status }
    );
    return response.data;
  },

  deleteBatch: async (id: string): Promise<void> => {
    await apiClient.delete(`/admin/batches/${id}`);
  },

  generateCodes: async (
    batchId: string,
    payload: CodeGenerateRequest
  ): Promise<CodeGenerateResponse> => {
    const response = await apiClient.post<CodeGenerateResponse>(
      `/admin/batches/${batchId}/generate-codes`,
      payload
    );
    return response.data;
  },

  getExportStatus: async (batchId: string): Promise<ExportStatusResponse> => {
    const response = await apiClient.get<ExportStatusResponse>(
      `/admin/batches/${batchId}/codes/export/status`
    );
    return response.data;
  },

  downloadManifest: async (batchId: string, batchNumber: string): Promise<void> => {
    const response = await apiClient.get(
      `/admin/batches/${batchId}/codes/export`,
      {
        responseType: 'blob',
      }
    );

    // Controlled browser file download without exposing plaintext in storage
    const blob = new Blob([response.data], { type: 'text/csv' });
    const url = window.URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.setAttribute('download', `batch_${batchNumber}_manifest.csv`);
    document.body.appendChild(link);
    link.click();
    link.parentNode?.removeChild(link);
    window.URL.revokeObjectURL(url);
  },

  finalizeExport: async (batchId: string): Promise<ExportFinalizeResponse> => {
    const response = await apiClient.post<ExportFinalizeResponse>(
      `/admin/batches/${batchId}/codes/export/finalize`
    );
    return response.data;
  },

  listBatchCodes: async (
    batchId: string,
    params?: { page?: number; page_size?: number }
  ): Promise<PaginatedResponse<CodeResponse>> => {
    const response = await apiClient.get<PaginatedResponse<CodeResponse>>(
      `/admin/batches/${batchId}/codes`,
      { params }
    );
    return response.data;
  },
};
