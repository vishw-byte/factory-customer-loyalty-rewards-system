import axios, { AxiosError, InternalAxiosRequestConfig } from 'axios';
import { HealthResponse, TokenResponse } from '../types';

/**
 * AUTHENTICATION SECURITY ARCHITECTURE NOTE:
 * The backend REST API (/api/v1/auth/login, /api/v1/auth/refresh) implements RFC 6750
 * Bearer JWT authentication and does not support cookie-based sessions (HttpOnly, Secure, SameSite).
 *
 * Client-Side Hardening & Safeguards:
 * 1. Access tokens are short-lived (15 minutes expiry enforced by backend).
 * 2. Refresh tokens are single-use and rotated on every /auth/refresh call.
 * 3. Concurrency Lock: A mutex queue prevents race conditions on concurrent 401s, ensuring
 *    only one refresh request is dispatched and all concurrent requests are replayed with the new token.
 * 4. Token Privacy: Tokens are NEVER logged to console, error handlers, or telemetry.
 * 5. Clean Session Invalidation: On explicit logout or refresh failure, all tokens are
 *    purged from localStorage immediately and client session state is reset.
 */

export const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1';

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 15000,
});

// Storage keys
export const ACCESS_TOKEN_KEY = 'factory_rewards_admin_access_token';
export const REFRESH_TOKEN_KEY = 'factory_rewards_admin_refresh_token';

// Request interceptor to inject Bearer access token
apiClient.interceptors.request.use((config: InternalAxiosRequestConfig) => {
  const token = localStorage.getItem(ACCESS_TOKEN_KEY);
  if (token && config.headers) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Queued token refresh handling to prevent race conditions on concurrent 401s
let isRefreshing = false;
let failedQueue: Array<{
  resolve: (value?: unknown) => void;
  reject: (reason?: unknown) => void;
}> = [];

const processQueue = (error: unknown, token: string | null = null) => {
  failedQueue.forEach((prom) => {
    if (error) {
      prom.reject(error);
    } else {
      prom.resolve(token);
    }
  });
  failedQueue = [];
};

// Response interceptor for token rotation and error normalization
apiClient.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const originalRequest = error.config as InternalAxiosRequestConfig & {
      _retry?: boolean;
    };

    if (
      error.response?.status === 401 &&
      originalRequest &&
      !originalRequest._retry &&
      !originalRequest.url?.includes('/auth/login') &&
      !originalRequest.url?.includes('/auth/refresh')
    ) {
      if (isRefreshing) {
        return new Promise((resolve, reject) => {
          failedQueue.push({ resolve, reject });
        })
          .then((token) => {
            if (originalRequest.headers) {
              originalRequest.headers.Authorization = `Bearer ${token}`;
            }
            return apiClient(originalRequest);
          })
          .catch((err) => Promise.reject(err));
      }

      originalRequest._retry = true;
      isRefreshing = true;

      const refreshToken = localStorage.getItem(REFRESH_TOKEN_KEY);
      if (!refreshToken) {
        isRefreshing = false;
        localStorage.removeItem(ACCESS_TOKEN_KEY);
        localStorage.removeItem(REFRESH_TOKEN_KEY);
        window.location.href = '/login';
        return Promise.reject(error);
      }

      try {
        const response = await axios.post<TokenResponse>(
          `${API_BASE_URL}/auth/refresh`,
          { refresh_token: refreshToken }
        );

        const newAccessToken = response.data.access_token;
        const newRefreshToken = response.data.refresh_token;

        localStorage.setItem(ACCESS_TOKEN_KEY, newAccessToken);
        if (newRefreshToken) {
          localStorage.setItem(REFRESH_TOKEN_KEY, newRefreshToken);
        }

        if (originalRequest.headers) {
          originalRequest.headers.Authorization = `Bearer ${newAccessToken}`;
        }

        processQueue(null, newAccessToken);
        return apiClient(originalRequest);
      } catch (refreshErr) {
        processQueue(refreshErr, null);
        localStorage.removeItem(ACCESS_TOKEN_KEY);
        localStorage.removeItem(REFRESH_TOKEN_KEY);
        window.location.href = '/login';
        return Promise.reject(refreshErr);
      } finally {
        isRefreshing = false;
      }
    }

    return Promise.reject(error);
  }
);

// Helper to extract clean error message from backend responses
export const getErrorMessage = (error: unknown): string => {
  if (axios.isAxiosError(error)) {
    const data = error.response?.data;
    if (data) {
      if (typeof data.detail === 'string') {
        return data.detail;
      }
      if (Array.isArray(data.detail)) {
        return data.detail.map((d: { msg?: string }) => d.msg || '').join(', ');
      }
      if (data.message) {
        return data.message;
      }
    }
    if (error.response?.status === 403) {
      return 'Access forbidden. Administrator privileges required.';
    }
    if (error.response?.status === 404) {
      return 'Requested resource not found.';
    }
    if (error.response?.status === 429) {
      return 'Rate limit exceeded. Please wait before retrying.';
    }
    return error.message || 'An unexpected network error occurred.';
  }
  return error instanceof Error ? error.message : 'An unknown error occurred.';
};

export const checkHealth = async (): Promise<HealthResponse> => {
  const response = await apiClient.get<HealthResponse>('/health');
  return response.data;
};
