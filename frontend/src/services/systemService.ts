import type { HealthResponse, ReadinessResponse } from '../types/api';
import { apiRequest } from './apiClient';

export const systemService = {
  async getHealth(signal?: AbortSignal): Promise<HealthResponse> {
    return apiRequest<HealthResponse>('/health', { method: 'GET', signal });
  },

  async getReadiness(signal?: AbortSignal): Promise<ReadinessResponse> {
    return apiRequest<ReadinessResponse>('/ready', { method: 'GET', signal });
  },
};
