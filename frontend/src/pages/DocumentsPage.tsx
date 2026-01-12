import { Upload, RefreshCw, FolderOpen, CheckCircle, FileText } from 'lucide-react';
import { useState, useCallback } from 'react';
import { Button } from '../components/ui';
import { useUpload, useRebuildIndex, useHealth } from '../hooks/useRag';

export function DocumentsPage() {
    const [dragActive, setDragActive] = useState(false);
    const [uploadedFiles, setUploadedFiles] = useState<string[]>([]);
    const uploadMutation = useUpload(() => {
        // Callback on success - we don't have the filename here, handled separately
    });
    const rebuildMutation = useRebuildIndex();
    const { data: health, refetch: refetchHealth } = useHealth();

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
                    setUploadedFiles(prev => [...prev, file.name]);
                    refetchHealth();
                }
            });
        }
    }, [uploadMutation, refetchHealth]);

    const handleFileInput = (e: React.ChangeEvent<HTMLInputElement>) => {
        if (e.target.files && e.target.files[0]) {
            const file = e.target.files[0];
            uploadMutation.mutate(file, {
                onSuccess: () => {
                    setUploadedFiles(prev => [...prev, file.name]);
                    refetchHealth();
                }
            });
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
                                    ? 'Documents are indexed and ready for queries'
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

            {/* Uploaded Files List */}
            {uploadedFiles.length > 0 && (
                <div className="bg-slate-50 dark:bg-slate-900 rounded-2xl border border-slate-200 dark:border-slate-800">
                    <div className="p-4 border-b border-slate-200 dark:border-slate-800">
                        <h2 className="text-lg font-semibold text-slate-900 dark:text-white">Recently Uploaded</h2>
                    </div>
                    <div className="p-4 space-y-2">
                        {uploadedFiles.map((filename, idx) => (
                            <div key={idx} className="flex items-center gap-3 p-3 bg-white dark:bg-slate-800/50 rounded-lg border border-slate-200 dark:border-slate-700">
                                <FileText className="w-5 h-5 text-slate-400" />
                                <span className="text-slate-700 dark:text-slate-300">{filename}</span>
                                <CheckCircle className="w-4 h-4 text-emerald-500 ml-auto" />
                            </div>
                        ))}
                    </div>
                </div>
            )}
        </div>
    );
}
