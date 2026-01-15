import axios from 'axios';
import type { QueryRequest, QueryResponse, HealthResponse, UploadResponse, ConfigResponse, StreamChunk, DocumentListResponse, Conversation, ConversationWithMessages } from '../types/api';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8005';

// Store for auth token (set by useAuthSetup hook, used for streaming)
let authToken: string | null = null;

/**
 * Set the auth token for API requests.
 * Call this from your auth provider when the token changes.
 */
export const setAuthToken = (token: string | null) => {
    authToken = token;
};

const api = axios.create({
    baseURL: API_BASE_URL,
    headers: {
        'Content-Type': 'application/json',
    },
});

// Add auth token to requests if available
api.interceptors.request.use((config) => {
    if (authToken) {
        config.headers.Authorization = `Bearer ${authToken}`;
    }
    return config;
});

export const ragApi = {
    // Health check
    health: async (): Promise<HealthResponse> => {
        const response = await api.get<HealthResponse>('/health');
        return response.data;
    },

    // Get configuration
    config: async (): Promise<ConfigResponse> => {
        const response = await api.get<ConfigResponse>('/config');
        return response.data;
    },

    // Conversations
    listConversations: async (): Promise<Conversation[]> => {
        const response = await api.get<Conversation[]>('/conversations');
        return response.data;
    },

    getConversation: async (id: string): Promise<ConversationWithMessages> => {
        const response = await api.get<ConversationWithMessages>(`/conversations/${id}`);
        return response.data;
    },

    // Query the RAG assistant
    query: async (request: QueryRequest): Promise<QueryResponse> => {
        const response = await api.post<QueryResponse>('/query', request);
        return response.data;
    },

    // Stream the RAG assistant response
    queryStream: async function* (request: QueryRequest): AsyncGenerator<StreamChunk> {
        const headers: Record<string, string> = {
            'Content-Type': 'application/json',
        };

        // Include auth token if available
        if (authToken) {
            headers['Authorization'] = `Bearer ${authToken}`;
        }

        const response = await fetch(`${API_BASE_URL}/query/stream`, {
            method: 'POST',
            headers,
            body: JSON.stringify(request),
        });

        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }

        const reader = response.body?.getReader();
        if (!reader) {
            throw new Error('No response body');
        }

        const decoder = new TextDecoder();
        let buffer = '';

        try {
            while (true) {
                const { done, value } = await reader.read();
                if (done) break;

                buffer += decoder.decode(value, { stream: true });
                const lines = buffer.split('\n');
                buffer = lines.pop() || '';

                for (const line of lines) {
                    if (line.startsWith('data: ')) {
                        const jsonStr = line.slice(6);
                        if (jsonStr.trim()) {
                            try {
                                const chunk: StreamChunk = JSON.parse(jsonStr);
                                yield chunk;
                            } catch (e) {
                                console.error('Failed to parse SSE data:', e);
                            }
                        }
                    }
                }
            }
        } finally {
            reader.releaseLock();
        }
    },

    // Rebuild index
    rebuildIndex: async (): Promise<{ status: string; message: string }> => {
        const response = await api.post('/index/rebuild');
        return response.data;
    },

    // Note: upload, listDocuments, and deleteDocument are now handled directly in hooks
    // with fresh Clerk tokens. These remain for backward compatibility.
    upload: async (file: File, autoIndex: boolean = true): Promise<UploadResponse> => {
        const formData = new FormData();
        formData.append('file', file);
        formData.append('auto_index', String(autoIndex));
        const response = await api.post<UploadResponse>('/upload', formData, {
            headers: { 'Content-Type': 'multipart/form-data' },
        });
        return response.data;
    },

    listDocuments: async (): Promise<DocumentListResponse> => {
        const response = await api.get<DocumentListResponse>('/documents');
        return response.data;
    },

    deleteDocument: async (filename: string): Promise<{ status: string; message: string }> => {
        const response = await api.delete(`/documents/${encodeURIComponent(filename)}`);
        return response.data;
    },
};

export interface DocumentInfo {
    filename: string;
    size_bytes: number;
    size_display: string;
    extension: string;
    uploaded_at: string;
}

export interface DocumentListResponse {
    documents: DocumentInfo[];
    total: number;
}

export default api;
