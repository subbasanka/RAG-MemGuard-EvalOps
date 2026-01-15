import { Upload, RefreshCw, FolderOpen, CheckCircle, FileText, Trash2, File } from 'lucide-react';
import { useState, useCallback } from 'react';
import { Button } from '../components/ui';
import { useRebuildIndex, useHealth, useDocuments, useDeleteDocument } from '../hooks/useRag';
import { useQueryClient, useMutation } from '@tanstack/react-query';
import { useAuth } from '@clerk/clerk-react';
import type { DocumentInfo } from '../api/client';

export function DocumentsPage() {
    const [dragActive, setDragActive] = useState(false);
    const queryClient = useQueryClient();
    const { getToken } = useAuth();

    // Upload mutation with Clerk auth token
    const uploadMutation = useMutation({
        mutationFn: async (file: File) => {
            // Get token directly from Clerk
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
            queryClient.invalidateQueries({ queryKey: ['documents'] });
        },
    });

    const rebuildMutation = useRebuildIndex();
    const deleteMutation = useDeleteDocument();
    const { data: health, refetch: refetchHealth } = useHealth();
    const { data: documentsData, isLoading: isLoadingDocs } = useDocuments();

    const handleDrag = useCallback((e: React.DragEvent) => {
        e.preventDefault();
        e.stopPropagation();
        if (e.type === 'dragenter' || e.type === 'dragover') {
            setDragActive(true);
        } else if (e.type === 'dragleave') {
            setDragActive(false);
        }
    }, []);

    const handleDrop = useCallback((e: React.DragEvent) => {
        e.preventDefault();
        e.stopPropagation();
        setDragActive(false);

        if (e.dataTransfer.files && e.dataTransfer.files[0]) {
            const file = e.dataTransfer.files[0];
            uploadMutation.mutate(file, {
                onSuccess: () => {
                    refetchHealth();
                    queryClient.invalidateQueries({ queryKey: ['documents'] });
                }
            });
        }
    }, [uploadMutation, refetchHealth, queryClient]);

    const handleFileInput = (e: React.ChangeEvent<HTMLInputElement>) => {
        if (e.target.files && e.target.files[0]) {
            const file = e.target.files[0];
            uploadMutation.mutate(file, {
                onSuccess: () => {
                    refetchHealth();
                    queryClient.invalidateQueries({ queryKey: ['documents'] });
                }
            });
        }
    };

    const handleDelete = (filename: string) => {
        if (confirm(`Delete "${filename}"? This will also trigger an index rebuild.`)) {
            deleteMutation.mutate(filename);
        }
    };

    const getFileIcon = (extension: string) => {
        switch (extension) {
            case '.pdf':
                return <FileText className="w-5 h-5 text-red-500" />;
            case '.md':
                return <FileText className="w-5 h-5 text-blue-500" />;
            case '.txt':
                return <File className="w-5 h-5 text-slate-500" />;
            default:
                return <File className="w-5 h-5 text-slate-400" />;
        }
    };

    return (
        <div className="p-6 space-y-6">
            {/* Header */}
            <div className="flex items-center justify-between">
                <div>
                    <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Documents</h1>
                    <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">Upload and manage your document library</p>
                </div>
                <Button
                    onClick={() => rebuildMutation.mutate()}
                    disabled={rebuildMutation.isPending}
                >
                    <RefreshCw className={`w-4 h-4 mr-2 ${rebuildMutation.isPending ? 'animate-spin' : ''}`} />
                    Rebuild Index
                </Button>
            </div>

            {/* Upload Success Message */}
            {uploadMutation.isSuccess && (
                <div className="flex items-center gap-3 p-4 bg-emerald-50 dark:bg-emerald-500/10 border border-emerald-200 dark:border-emerald-500/30 rounded-xl">
                    <CheckCircle className="w-5 h-5 text-emerald-600 dark:text-emerald-400" />
                    <span className="text-emerald-700 dark:text-emerald-300">Document uploaded successfully! Index is being rebuilt...</span>
                </div>
            )}

            {/* Upload Error Message */}
            {uploadMutation.isError && (
                <div className="flex items-center gap-3 p-4 bg-red-50 dark:bg-red-500/10 border border-red-200 dark:border-red-500/30 rounded-xl">
                    <span className="text-red-700 dark:text-red-300">Upload failed: {(uploadMutation.error as Error)?.message}</span>
                </div>
            )}

            {/* Upload Zone */}
            <div
                onDragEnter={handleDrag}
                onDragLeave={handleDrag}
                onDragOver={handleDrag}
                onDrop={handleDrop}
                className={`relative border-2 border-dashed rounded-2xl p-12 text-center transition-all ${dragActive
                    ? 'border-black dark:border-white bg-slate-50 dark:bg-slate-800'
                    : uploadMutation.isPending
                        ? 'border-amber-400 bg-amber-50 dark:bg-amber-500/5'
                        : 'border-slate-300 dark:border-slate-700 hover:border-slate-400 dark:hover:border-slate-600'
                    }`}
            >
                <input
                    type="file"
                    accept=".pdf,.txt,.md"
                    onChange={handleFileInput}
                    className="absolute inset-0 w-full h-full opacity-0 cursor-pointer"
                    disabled={uploadMutation.isPending}
                />
                <div className="w-16 h-16 rounded-2xl bg-slate-100 dark:bg-slate-800 flex items-center justify-center mx-auto mb-4">
                    {uploadMutation.isPending ? (
                        <RefreshCw className="w-8 h-8 text-amber-500 animate-spin" />
                    ) : (
                        <Upload className="w-8 h-8 text-slate-400" />
                    )}
                </div>
                <p className="text-lg font-medium text-slate-900 dark:text-white mb-2">
                    {uploadMutation.isPending ? 'Uploading & Indexing...' : 'Drop files here or click to upload'}
                </p>
                <p className="text-sm text-slate-500">
                    Supports PDF, TXT, and Markdown files
                </p>
            </div>

            {/* Index Status Card */}
            <div className="bg-slate-50 dark:bg-slate-900 rounded-2xl border border-slate-200 dark:border-slate-800 p-6">
                <div className="flex items-center justify-between">
                    <div className="flex items-center gap-4">
                        <div className={`w-12 h-12 rounded-xl flex items-center justify-center ${health?.index_loaded
                            ? 'bg-emerald-100 dark:bg-emerald-500/10'
                            : 'bg-slate-100 dark:bg-slate-800'
                            }`}>
                            <FolderOpen className={`w-6 h-6 ${health?.index_loaded ? 'text-emerald-600 dark:text-emerald-400' : 'text-slate-400 dark:text-slate-500'
                                }`} />
                        </div>
                        <div>
                            <h2 className="text-lg font-semibold text-slate-900 dark:text-white">Index Status</h2>
                            <p className="text-sm text-slate-500 dark:text-slate-400">
                                {health?.index_loaded
                                    ? `${documentsData?.total || 0} document(s) indexed and ready for queries`
                                    : 'No documents indexed yet - upload a file to get started'}
                            </p>
                        </div>
                    </div>
                    <div className={`px-4 py-2 rounded-lg text-sm font-medium ${health?.index_loaded
                        ? 'bg-emerald-100 dark:bg-emerald-500/10 text-emerald-700 dark:text-emerald-400'
                        : 'bg-slate-100 dark:bg-slate-800 text-slate-500 dark:text-slate-400'
                        }`}>
                        {health?.index_loaded ? 'Ready' : 'Empty'}
                    </div>
                </div>
            </div>

            {/* Documents List */}
            <div className="bg-slate-50 dark:bg-slate-900 rounded-2xl border border-slate-200 dark:border-slate-800">
                <div className="p-4 border-b border-slate-200 dark:border-slate-800 flex items-center justify-between">
                    <h2 className="text-lg font-semibold text-slate-900 dark:text-white">
                        Uploaded Documents
                        {documentsData?.total ? ` (${documentsData.total})` : ''}
                    </h2>
                </div>
                <div className="p-4">
                    {isLoadingDocs ? (
                        <div className="flex items-center justify-center py-8">
                            <RefreshCw className="w-6 h-6 text-slate-400 animate-spin" />
                        </div>
                    ) : documentsData?.documents && documentsData.documents.length > 0 ? (
                        <div className="space-y-2">
                            {documentsData.documents.map((doc: DocumentInfo) => (
                                <div
                                    key={doc.filename}
                                    className="flex items-center gap-4 p-3 bg-white dark:bg-slate-800/50 rounded-lg border border-slate-200 dark:border-slate-700 group"
                                >
                                    {getFileIcon(doc.extension)}
                                    <div className="flex-1 min-w-0">
                                        <p className="text-sm font-medium text-slate-900 dark:text-white truncate">
                                            {doc.filename}
                                        </p>
                                        <p className="text-xs text-slate-500">
                                            {doc.size_display} • {new Date(doc.uploaded_at).toLocaleDateString()}
                                        </p>
                                    </div>
                                    <button
                                        onClick={() => handleDelete(doc.filename)}
                                        disabled={deleteMutation.isPending}
                                        className="p-2 rounded-lg text-slate-400 hover:text-red-500 hover:bg-red-50 dark:hover:bg-red-500/10 opacity-0 group-hover:opacity-100 transition-all disabled:opacity-50"
                                        title="Delete document"
                                    >
                                        <Trash2 className="w-4 h-4" />
                                    </button>
                                </div>
                            ))}
                        </div>
                    ) : (
                        <div className="text-center py-8 text-slate-500 dark:text-slate-400">
                            <FolderOpen className="w-12 h-12 mx-auto mb-3 opacity-50" />
                            <p>No documents uploaded yet</p>
                            <p className="text-sm mt-1">Upload a document to get started</p>
                        </div>
                    )}
                </div>
            </div>
        </div>
    );
}
