import { Sun, Moon, Settings, RefreshCw, FileText, Upload, Sparkles } from 'lucide-react';
import { useTheme } from '../contexts/ThemeContext';
import { FileUpload } from './FileUpload';
import { Button } from './ui';
import { useState } from 'react';
import { useHealth, useConfig, useRebuildIndex } from '../hooks/useRag';

interface SidebarProps {
    onRebuildComplete?: () => void;
}

export function Sidebar({ onRebuildComplete }: SidebarProps) {
    const { theme, toggleTheme } = useTheme();
    const [activeTab, setActiveTab] = useState<'config' | 'upload'>('config');

    const { data: health, isSuccess: healthSuccess } = useHealth();
    const { data: config } = useConfig();
    const rebuildMutation = useRebuildIndex(onRebuildComplete);

    return (
        <aside className="w-72 h-screen sidebar-gradient border-r border-slate-200 dark:border-slate-700 flex flex-col">
            {/* Header */}
            <div className="p-5 border-b border-slate-200 dark:border-slate-700">
                <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                        <div className="w-8 h-8 gradient-bg rounded-lg flex items-center justify-center">
                            <Sparkles className="w-4 h-4 text-white" />
                        </div>
                        <div>
                            <h1 className="text-lg font-bold gradient-text">MemGuard</h1>
                            <p className="text-[10px] text-slate-500 dark:text-slate-400 -mt-0.5">RAG EvalOps</p>
                        </div>
                    </div>
                    <Button variant="ghost" size="sm" onClick={toggleTheme} className="rounded-full">
                        {theme === 'dark' ? (
                            <Sun className="w-4 h-4 text-amber-400" />
                        ) : (
                            <Moon className="w-4 h-4 text-slate-500" />
                        )}
                    </Button>
                </div>
            </div>

            {/* Tab Navigation */}
            <div className="flex border-b border-slate-200 dark:border-slate-700">
                <button
                    onClick={() => setActiveTab('config')}
                    className={`flex-1 py-3 text-sm font-medium transition-all duration-200 flex items-center justify-center gap-1.5 ${activeTab === 'config'
                        ? 'text-indigo-600 dark:text-indigo-400 border-b-2 border-indigo-600 dark:border-indigo-400 bg-indigo-50/50 dark:bg-indigo-950/30'
                        : 'text-slate-500 dark:text-slate-400 hover:text-slate-700 dark:hover:text-slate-300 hover:bg-slate-50 dark:hover:bg-slate-800/50'
                        }`}
                >
                    <Settings className="w-4 h-4" />
                    Config
                </button>
                <button
                    onClick={() => setActiveTab('upload')}
                    className={`flex-1 py-3 text-sm font-medium transition-all duration-200 flex items-center justify-center gap-1.5 ${activeTab === 'upload'
                        ? 'text-indigo-600 dark:text-indigo-400 border-b-2 border-indigo-600 dark:border-indigo-400 bg-indigo-50/50 dark:bg-indigo-950/30'
                        : 'text-slate-500 dark:text-slate-400 hover:text-slate-700 dark:hover:text-slate-300 hover:bg-slate-50 dark:hover:bg-slate-800/50'
                        }`}
                >
                    <Upload className="w-4 h-4" />
                    Upload
                </button>
            </div>

            {/* Content */}
            <div className="flex-1 overflow-y-auto p-4">
                {activeTab === 'upload' ? (
                    <FileUpload onUploadComplete={onRebuildComplete} />
                ) : (
                    <div className="space-y-5">
                        {/* Status Card */}
                        <div className="p-4 rounded-xl bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 shadow-sm">
                            <h3 className="text-xs font-semibold text-slate-500 dark:text-slate-400 uppercase tracking-wider mb-3">Status</h3>
                            <div className="flex items-center gap-3">
                                <div className={`relative flex items-center justify-center w-3 h-3`}>
                                    <span className={`absolute w-3 h-3 rounded-full ${healthSuccess ? 'bg-emerald-400' : 'bg-red-400'}`}></span>
                                    <span className={`absolute w-3 h-3 rounded-full animate-ping ${healthSuccess ? 'bg-emerald-400' : 'bg-red-400'} opacity-75`}></span>
                                </div>
                                <span className={`text-sm font-medium ${healthSuccess ? 'text-emerald-600 dark:text-emerald-400' : 'text-red-600 dark:text-red-400'}`}>
                                    {healthSuccess ? 'Connected' : 'Disconnected'}
                                </span>
                            </div>
                            {health?.index_loaded !== undefined && (
                                <div className="flex items-center gap-2 mt-3 text-sm text-slate-600 dark:text-slate-400">
                                    <FileText className="w-4 h-4" />
                                    <span>Index: <span className={health.index_loaded ? 'text-emerald-600 dark:text-emerald-400' : 'text-amber-600 dark:text-amber-400'}>{health.index_loaded ? 'Ready' : 'Not loaded'}</span></span>
                                </div>
                            )}
                        </div>

                        {/* Config Info Card */}
                        {config && (
                            <div className="p-4 rounded-xl bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 shadow-sm">
                                <h3 className="text-xs font-semibold text-slate-500 dark:text-slate-400 uppercase tracking-wider mb-3">Configuration</h3>
                                <div className="space-y-2">
                                    <div className="flex items-center justify-between text-sm">
                                        <span className="text-slate-500 dark:text-slate-400">Model</span>
                                        <span className="font-medium text-slate-700 dark:text-slate-300 text-xs bg-slate-100 dark:bg-slate-700 px-2 py-0.5 rounded">
                                            {config.llm.model_name.split('/').pop()}
                                        </span>
                                    </div>
                                    <div className="flex items-center justify-between text-sm">
                                        <span className="text-slate-500 dark:text-slate-400">Embeddings</span>
                                        <span className="font-medium text-slate-700 dark:text-slate-300 text-xs">{config.embeddings.provider}</span>
                                    </div>
                                    <div className="flex items-center justify-between text-sm">
                                        <span className="text-slate-500 dark:text-slate-400">Top-K</span>
                                        <span className="font-medium text-slate-700 dark:text-slate-300">{config.retrieval.top_k}</span>
                                    </div>
                                </div>
                            </div>
                        )}
                    </div>
                )}
            </div>

            {/* Footer Actions */}
            <div className="p-4 border-t border-slate-200 dark:border-slate-700">
                <Button
                    variant="secondary"
                    onClick={() => rebuildMutation.mutate()}
                    isLoading={rebuildMutation.isPending}
                    className="w-full gradient-bg text-white hover:opacity-90 border-0"
                >
                    <RefreshCw className={`w-4 h-4 mr-2 ${rebuildMutation.isPending ? 'animate-spin' : ''}`} />
                    Rebuild Index
                </Button>
            </div>
        </aside>
    );
}
