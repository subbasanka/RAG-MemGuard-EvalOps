import { BarChart3, Activity, Clock, AlertCircle } from 'lucide-react';

export function ObservabilityPage() {
    return (
        <div className="p-6 space-y-6">
            {/* Header */}
            <div>
                <h1 className="text-2xl font-bold text-white">Observability</h1>
                <p className="text-sm text-slate-400 mt-1">Monitor performance, logs, and system health</p>
            </div>

            {/* Coming Soon */}
            <div className="bg-slate-900 rounded-2xl border border-slate-800 p-12 text-center">
                <div className="w-20 h-20 rounded-2xl bg-gradient-to-br from-emerald-500/10 to-teal-500/10 flex items-center justify-center mx-auto mb-6">
                    <BarChart3 className="w-10 h-10 text-emerald-400" />
                </div>
                <h2 className="text-xl font-semibold text-white mb-2">Observability Coming Soon</h2>
                <p className="text-slate-400 max-w-md mx-auto mb-6">
                    Track query latency, token usage, retrieval performance, and system health metrics.
                </p>

                <div className="grid grid-cols-1 md:grid-cols-3 gap-4 max-w-2xl mx-auto mt-8">
                    <div className="bg-slate-800/50 rounded-xl p-4 border border-slate-700">
                        <Activity className="w-6 h-6 text-emerald-400 mb-2" />
                        <h3 className="text-sm font-medium text-white">Real-time Metrics</h3>
                        <p className="text-xs text-slate-500 mt-1">Live performance data</p>
                    </div>
                    <div className="bg-slate-800/50 rounded-xl p-4 border border-slate-700">
                        <Clock className="w-6 h-6 text-teal-400 mb-2" />
                        <h3 className="text-sm font-medium text-white">Latency Tracking</h3>
                        <p className="text-xs text-slate-500 mt-1">Response time analysis</p>
                    </div>
                    <div className="bg-slate-800/50 rounded-xl p-4 border border-slate-700">
                        <AlertCircle className="w-6 h-6 text-amber-400 mb-2" />
                        <h3 className="text-sm font-medium text-white">Error Logs</h3>
                        <p className="text-xs text-slate-500 mt-1">Debug and troubleshoot</p>
                    </div>
                </div>
            </div>
        </div>
    );
}
