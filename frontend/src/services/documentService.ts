import type { MessageResponse } from '../types/api';
import type {
  DocumentCapabilities,
  DocumentItem,
  DocumentListResponse,
  DocumentOCRTextResponse,
} from '../types/documents';
import { ApiError, apiRequest, ensureCsrfToken, notifyUnauthorized } from './apiClient';

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL ?? '').replace(/\/+$/, '');
const API_V1_BASE = `${API_BASE_URL}/api/v1`;

async function parseErrorResponse(response: Response): Promise<ApiError> {
  try {
    const data = (await response.json()) as {
      error?: { code?: string; message?: string; request_id?: string | null };
    };
    if (data.error?.message) {
      return new ApiError(response.status, {
        code: data.error.code ?? `http_${response.status}`,
        message: data.error.message,
        request_id: data.error.request_id ?? null,
      });
    }
  } catch {
    // Non-JSON response fallback
  }
  return new ApiError(response.status, {
    code: `http_${response.status}`,
    message: 'Unable to complete document request.',
    request_id: response.headers.get('X-Request-ID'),
  });
}

export const documentService = {
  async getCapabilities(signal?: AbortSignal): Promise<DocumentCapabilities> {
    return apiRequest<DocumentCapabilities>('/documents/capabilities', {
      method: 'GET',
      signal,
    });
  },

  async listDocuments(
    params: { page?: number; pageSize?: number } = {},
    signal?: AbortSignal,
  ): Promise<DocumentListResponse> {
    const search = new URLSearchParams();
    search.set('page', String(params.page ?? 1));
    search.set('page_size', String(params.pageSize ?? 10));
    return apiRequest<DocumentListResponse>(`/documents?${search.toString()}`, {
      method: 'GET',
      signal,
    });
  },

  async uploadDocument(file: File): Promise<DocumentItem> {
    const csrfToken = await ensureCsrfToken();
    const safeMime = file.type || 'application/octet-stream';
    const response = await fetch(`${API_V1_BASE}/documents`, {
      method: 'POST',
      credentials: 'include',
      headers: {
        Accept: 'application/json',
        'Content-Type': safeMime,
        'X-CSRF-Token': csrfToken,
        'X-Document-Filename': file.name,
      },
      body: file,
    });

    if (!response.ok) {
      const parsed = await parseErrorResponse(response);
      if (parsed.status === 401) {
        notifyUnauthorized();
      }
      throw parsed;
    }

    return (await response.json()) as DocumentItem;
  },

  async reprocessDocument(documentId: string): Promise<DocumentItem> {
    return apiRequest<DocumentItem>(`/documents/${encodeURIComponent(documentId)}/process`, {
      method: 'POST',
    });
  },

  async getOcrOutput(documentId: string): Promise<DocumentOCRTextResponse> {
    return apiRequest<DocumentOCRTextResponse>(`/documents/${encodeURIComponent(documentId)}/ocr`, {
      method: 'GET',
    });
  },

  async downloadDocument(documentId: string): Promise<Blob> {
    const response = await fetch(
      `${API_V1_BASE}/documents/${encodeURIComponent(documentId)}/download`,
      {
        method: 'GET',
        credentials: 'include',
      },
    );
    if (!response.ok) {
      const parsed = await parseErrorResponse(response);
      if (parsed.status === 401) {
        notifyUnauthorized();
      }
      throw parsed;
    }
    return response.blob();
  },

  async deleteDocument(documentId: string): Promise<MessageResponse> {
    return apiRequest<MessageResponse>(`/documents/${encodeURIComponent(documentId)}`, {
      method: 'DELETE',
    });
  },
};
