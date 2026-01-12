import { Brain, MessageSquare, Clock, Database } from 'lucide-react';

export function MemoryPage() {
    return (
        <div className="p-6 space-y-6">
            {/* Header */}
            <div>
                <h1 className="text-2xl font-bold text-white">Memory</h1>
                <p className="text-sm text-slate-400 mt-1">Manage conversation memory and context</p>
            </div>

            {/* Coming Soon */}
            <div className="bg-slate-900 rounded-2xl border border-slate-800 p-12 text-center">
                <div className="w-20 h-20 rounded-2xl bg-gradient-to-br from-purple-500/10 to-pink-500/10 flex items-center justify-center mx-auto mb-6">
                    <Brain className="w-10 h-10 text-purple-400" />
                </div>
                <h2 className="text-xl font-semibold text-white mb-2">Memory Management Coming Soon</h2>
                <p className="text-slate-400 max-w-md mx-auto mb-6">
                    Configure conversation memory, context windows, and long-term knowledge retention.
                </p>

                <div className="grid grid-cols-1 md:grid-cols-3 gap-4 max-w-2xl mx-auto mt-8">
                    <div className="bg-slate-800/50 rounded-xl p-4 border border-slate-700">
                        <MessageSquare className="w-6 h-6 text-purple-400 mb-2" />
                        <h3 className="text-sm font-medium text-white">Chat History</h3>
                        <p className="text-xs text-slate-500 mt-1">Persistent conversations</p>
                    </div>
                    <div className="bg-slate-800/50 rounded-xl p-4 border border-slate-700">
                        <Clock className="w-6 h-6 text-pink-400 mb-2" />
                        <h3 className="text-sm font-medium text-white">Context Window</h3>
                        <p className="text-xs text-slate-500 mt-1">Sliding context management</p>
                    </div>
                    <div className="bg-slate-800/50 rounded-xl p-4 border border-slate-700">
                        <Database className="w-6 h-6 text-indigo-400 mb-2" />
                        <h3 className="text-sm font-medium text-white">Knowledge Base</h3>
                        <p className="text-xs text-slate-500 mt-1">Long-term memory storage</p>
                    </div>
                </div>
            </div>
        </div>
    );
}
