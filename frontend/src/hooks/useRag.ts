import { useState, useCallback, useEffect, useRef } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useAuth } from '@clerk/clerk-react';
import { ragApi } from '../api/client';
import type { Message, Source } from '../types/api';

// Generate unique IDs
const generateId = () => `${Date.now()}-${Math.random().toString(36).substr(2, 9)}`;

/**
 * Hook for managing chat messages with streaming responses
 */
export function useChat() {
    const [messages, setMessages] = useState<Message[]>([]);
    const [isLoading, setIsLoading] = useState(false);
    const [streamingContent, setStreamingContent] = useState('');
    const [error, setError] = useState<Error | null>(null);

    // Auth
    const { getToken, isLoaded, isSignedIn } = useAuth();
    const hasFetchedHistory = useRef(false);

    // Load history on mount
    useEffect(() => {
        if (!isLoaded || !isSignedIn || hasFetchedHistory.current) return;

        const loadHistory = async () => {
            try {
                const token = await getToken();
                if (!token) return;

                // Configure axios with token
                const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8005';

                // Fetch conversations
                const response = await fetch(`${API_URL}/conversations`, {
                    headers: { 'Authorization': `Bearer ${token}` }
                });

                if (response.ok) {
                    const conversations = await response.json();
                    if (conversations && conversations.length > 0) {
                        // Get the latest conversation
                        const latestId = conversations[0].id;

                        const detailResponse = await fetch(`${API_URL}/conversations/${latestId}`, {
                            headers: { 'Authorization': `Bearer ${token}` }
                        });

                        if (detailResponse.ok) {
                            const detail = await detailResponse.json();
                            // Map to Message type
                            const historyMessages: Message[] = detail.messages.map((msg: any) => ({
                                id: msg.id,
                                role: msg.role,
                                content: msg.content,
                                sources: msg.sources || [],
                                timestamp: new Date(msg.created_at)
                            }));
                            setMessages(historyMessages);
                        }
                    }
                }
            } catch (err) {
                console.error("Failed to load chat history:", err);
            } finally {
                hasFetchedHistory.current = true;
            }
        };

        loadHistory();
    }, [isLoaded, isSignedIn, getToken]);

    const sendMessage = useCallback(async (content: string) => {
        const userMessage: Message = {
            id: generateId(),
            role: 'user',
            content: content.trim(),
            timestamp: new Date(),
        };

        const assistantMessageId = generateId();

        setMessages(prev => [...prev, userMessage]);
        setIsLoading(true);
        setStreamingContent('');
        setError(null);

        try {
            let fullContent = '';
            let sources: Source[] = [];
            let latency_ms: number | undefined;

            for await (const chunk of ragApi.queryStream({ query: content.trim() })) {
                if (chunk.error) {
                    throw new Error(chunk.error);
                }

                if (chunk.chunk) {
                    fullContent += chunk.chunk;
                    setStreamingContent(fullContent);
                }

                if (chunk.done && chunk.sources) {
                    sources = chunk.sources;
                    latency_ms = chunk.latency_ms;
                }
            }

            const assistantMessage: Message = {
                id: assistantMessageId,
                role: 'assistant',
                content: fullContent,
                sources,
                latency_ms,
                timestamp: new Date(),
            };

            setMessages(prev => [...prev, assistantMessage]);
        } catch (e) {
            const errorMessage: Message = {
                id: assistantMessageId,
                role: 'assistant',
                content: `Sorry, I encountered an error: ${e instanceof Error ? e.message : 'Unknown error'}`,
                timestamp: new Date(),
            };
            setMessages(prev => [...prev, errorMessage]);
            setError(e instanceof Error ? e : new Error('Unknown error'));
        } finally {
            setIsLoading(false);
            setStreamingContent('');
        }
    }, []);

    const clearMessages = useCallback(() => {
        setMessages([]);
    }, []);

    return {
        messages,
        sendMessage,
        clearMessages,
        isLoading,
        streamingContent,
        error,
    };
}

/**
 * Hook for health check status
 */
export function useHealth() {
    return useQuery({
        queryKey: ['health'],
        queryFn: ragApi.health,
        retry: false,
        refetchInterval: 30000,
    });
}

/**
 * Hook for configuration
 */
export function useConfig() {
    return useQuery({
        queryKey: ['config'],
        queryFn: ragApi.config,
        retry: false,
    });
}

/**
 * Hook for file upload with direct Clerk token injection
 */
export function useUpload(onSuccess?: () => void) {
    const queryClient = useQueryClient();
    const { getToken } = useAuth();

    return useMutation({
        mutationFn: async (file: File) => {
            // Get fresh token directly from Clerk
            const token = await getToken();

            // Create form data
            const formData = new FormData();
            formData.append('file', file);
            formData.append('auto_index', 'true');

            // Build headers with auth token
            const headers: Record<string, string> = {};
            if (token) {
                headers['Authorization'] = `Bearer ${token}`;
            }

            // Make fetch call
            const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8005';
            const response = await fetch(`${API_URL}/upload`, {
                method: 'POST',
                headers,
                body: formData,
            });

            if (!response.ok) {
                const errorText = await response.text();
                throw new Error(`Upload failed: ${response.status} - ${errorText}`);
            }

            return response.json();
        },
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: ['health'] });
            onSuccess?.();
        },
    });
}

/**
 * Hook for rebuilding the index
 */
export function useRebuildIndex(onSuccess?: () => void) {
    const queryClient = useQueryClient();

    return useMutation({
        mutationFn: ragApi.rebuildIndex,
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: ['health'] });
            onSuccess?.();
        },
    });
}

/**
 * Hook for listing documents (with auth token)
 */
export function useDocuments() {
    const { getToken } = useAuth();

    return useQuery({
        queryKey: ['documents'],
        queryFn: async () => {
            const token = await getToken();
            const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8005';

            const headers: Record<string, string> = {
                'Content-Type': 'application/json',
            };
            if (token) {
                headers['Authorization'] = `Bearer ${token}`;
            }

            const response = await fetch(`${API_URL}/documents`, { headers });
            if (!response.ok) {
                throw new Error('Failed to fetch documents');
            }
            return response.json();
        },
        retry: false,
    });
}

/**
 * Hook for deleting a document (with auth token)
 */
export function useDeleteDocument(onSuccess?: () => void) {
    const queryClient = useQueryClient();
    const { getToken } = useAuth();

    return useMutation({
        mutationFn: async (filename: string) => {
            const token = await getToken();
            const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8005';

            const headers: Record<string, string> = {};
            if (token) {
                headers['Authorization'] = `Bearer ${token}`;
            }

            const response = await fetch(`${API_URL}/documents/${encodeURIComponent(filename)}`, {
                method: 'DELETE',
                headers,
            });

            if (!response.ok) {
                const errorText = await response.text();
                throw new Error(`Delete failed: ${response.status} - ${errorText}`);
            }
            return response.json();
        },
        onSuccess: () => {
            queryClient.invalidateQueries({ queryKey: ['documents'] });
            queryClient.invalidateQueries({ queryKey: ['health'] });
            onSuccess?.();
        },
    });
}
