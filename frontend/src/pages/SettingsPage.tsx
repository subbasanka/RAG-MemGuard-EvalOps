import { Sliders, Cpu, Database, FileText } from 'lucide-react';
import { useConfig } from '../hooks/useRag';

export function SettingsPage() {
    const { data: config, isLoading } = useConfig();

    if (isLoading) {
        return (
            <div className="p-6 flex items-center justify-center h-full">
                <div className="animate-spin w-8 h-8 border-2 border-black dark:border-white border-t-transparent dark:border-t-transparent rounded-full"></div>
            </div>
        );
    }

    return (
        <div className="p-6 space-y-6 max-w-4xl">
            {/* Header */}
            <div>
                <h1 className="text-2xl font-bold text-slate-900 dark:text-white">Settings</h1>
                <p className="text-sm text-slate-500 dark:text-slate-400 mt-1">View and configure application settings</p>
            </div>

            {/* LLM Settings */}
            <div className="bg-slate-50 dark:bg-slate-900 rounded-2xl border border-slate-200 dark:border-slate-800">
                <div className="p-5 border-b border-slate-200 dark:border-slate-800 flex items-center gap-3">
                    <div className="w-10 h-10 rounded-xl bg-slate-200 dark:bg-slate-800 flex items-center justify-center">
                        <Cpu className="w-5 h-5 text-slate-600 dark:text-slate-400" />
                    </div>
                    <div>
                        <h2 className="text-lg font-semibold text-slate-900 dark:text-white">Language Model</h2>
                        <p className="text-sm text-slate-500">LLM configuration for response generation</p>
                    </div>
                </div>
                <div className="p-5 space-y-4">
                    <div className="flex items-center justify-between py-2">
                        <span className="text-slate-500 dark:text-slate-400">Model</span>
                        <span className="text-slate-900 dark:text-white font-mono text-sm bg-slate-100 dark:bg-slate-800 px-3 py-1 rounded-lg">
                            {config?.llm.model_name || 'Not configured'}
                        </span>
                    </div>
                    <div className="flex items-center justify-between py-2 border-t border-slate-200 dark:border-slate-800">
                        <span className="text-slate-500 dark:text-slate-400">Temperature</span>
                        <span className="text-slate-900 dark:text-white">{config?.llm.temperature || 0}</span>
                    </div>
                    <div className="flex items-center justify-between py-2 border-t border-slate-200 dark:border-slate-800">
                        <span className="text-slate-500 dark:text-slate-400">Max Tokens</span>
                        <span className="text-slate-900 dark:text-white">{config?.llm.max_tokens || 0}</span>
                    </div>
                </div>
            </div>

            {/* Retrieval Settings */}
            <div className="bg-slate-50 dark:bg-slate-900 rounded-2xl border border-slate-200 dark:border-slate-800">
                <div className="p-5 border-b border-slate-200 dark:border-slate-800 flex items-center gap-3">
                    <div className="w-10 h-10 rounded-xl bg-slate-200 dark:bg-slate-800 flex items-center justify-center">
                        <Database className="w-5 h-5 text-slate-600 dark:text-slate-400" />
                    </div>
                    <div>
                        <h2 className="text-lg font-semibold text-slate-900 dark:text-white">Retrieval</h2>
                        <p className="text-sm text-slate-500">Document search and retrieval settings</p>
                    </div>
                </div>
                <div className="p-5 space-y-4">
                    <div className="flex items-center justify-between py-2">
                        <span className="text-slate-500 dark:text-slate-400">Top-K Results</span>
                        <span className="text-slate-900 dark:text-white">{config?.retrieval.top_k || 5}</span>
                    </div>
                </div>
            </div>

            {/* Embeddings Settings */}
            <div className="bg-slate-50 dark:bg-slate-900 rounded-2xl border border-slate-200 dark:border-slate-800">
                <div className="p-5 border-b border-slate-200 dark:border-slate-800 flex items-center gap-3">
                    <div className="w-10 h-10 rounded-xl bg-slate-200 dark:bg-slate-800 flex items-center justify-center">
                        <FileText className="w-5 h-5 text-slate-600 dark:text-slate-400" />
                    </div>
                    <div>
                        <h2 className="text-lg font-semibold text-slate-900 dark:text-white">Embeddings</h2>
                        <p className="text-sm text-slate-500">Vector embedding configuration</p>
                    </div>
                </div>
                <div className="p-5 space-y-4">
                    <div className="flex items-center justify-between py-2">
                        <span className="text-slate-500 dark:text-slate-400">Provider</span>
                        <span className="text-slate-900 dark:text-white font-mono text-sm bg-slate-100 dark:bg-slate-800 px-3 py-1 rounded-lg">
                            {config?.embeddings.provider || 'Not configured'}
                        </span>
                    </div>
                    <div className="flex items-center justify-between py-2 border-t border-slate-200 dark:border-slate-800">
                        <span className="text-slate-500 dark:text-slate-400">Model</span>
                        <span className="text-slate-900 dark:text-white font-mono text-sm bg-slate-100 dark:bg-slate-800 px-3 py-1 rounded-lg">
                            {config?.embeddings.model || 'Not configured'}
                        </span>
                    </div>
                </div>
            </div>

            {/* Environment */}
            <div className="bg-slate-50 dark:bg-slate-900 rounded-2xl border border-slate-200 dark:border-slate-800">
                <div className="p-5 flex items-center justify-between">
                    <div className="flex items-center gap-3">
                        <div className="w-10 h-10 rounded-xl bg-slate-200 dark:bg-slate-800 flex items-center justify-center">
                            <Sliders className="w-5 h-5 text-slate-600 dark:text-slate-400" />
                        </div>
                        <div>
                            <h2 className="text-lg font-semibold text-slate-900 dark:text-white">Environment</h2>
                            <p className="text-sm text-slate-500">Current runtime environment</p>
                        </div>
                    </div>
                    <span className={`px-3 py-1 rounded-full text-sm font-medium ${config?.environment === 'production'
                            ? 'bg-emerald-100 dark:bg-emerald-500/10 text-emerald-700 dark:text-emerald-400'
                            : 'bg-amber-100 dark:bg-amber-500/10 text-amber-700 dark:text-amber-400'
                        }`}>
                        {config?.environment || 'development'}
                    </span>
                </div>
            </div>
        </div>
    );
}
