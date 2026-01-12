import { LineChart, Play, FileCheck, Target } from 'lucide-react';
import { Button } from '../components/ui';

export function EvalsPage() {
    return (
        <div className="p-6 space-y-6">
            {/* Header */}
            <div className="flex items-center justify-between">
                <div>
                    <h1 className="text-2xl font-bold text-white">Evaluations</h1>
                    <p className="text-sm text-slate-400 mt-1">Run and analyze RAG quality evaluations</p>
                </div>
                <Button className="bg-gradient-to-r from-indigo-600 to-purple-600">
                    <Play className="w-4 h-4 mr-2" />
                    New Eval Run
                </Button>
            </div>

            {/* Coming Soon */}
            <div className="bg-slate-900 rounded-2xl border border-slate-800 p-12 text-center">
                <div className="w-20 h-20 rounded-2xl bg-gradient-to-br from-amber-500/10 to-orange-500/10 flex items-center justify-center mx-auto mb-6">
                    <LineChart className="w-10 h-10 text-amber-400" />
                </div>
                <h2 className="text-xl font-semibold text-white mb-2">Evaluations Coming Soon</h2>
                <p className="text-slate-400 max-w-md mx-auto mb-6">
                    Measure retrieval quality, answer accuracy, and track improvements over time.
                </p>

                <div className="grid grid-cols-1 md:grid-cols-3 gap-4 max-w-2xl mx-auto mt-8">
                    <div className="bg-slate-800/50 rounded-xl p-4 border border-slate-700">
                        <Target className="w-6 h-6 text-amber-400 mb-2" />
                        <h3 className="text-sm font-medium text-white">Accuracy Metrics</h3>
                        <p className="text-xs text-slate-500 mt-1">Answer correctness</p>
                    </div>
                    <div className="bg-slate-800/50 rounded-xl p-4 border border-slate-700">
                        <FileCheck className="w-6 h-6 text-orange-400 mb-2" />
                        <h3 className="text-sm font-medium text-white">Retrieval Quality</h3>
                        <p className="text-xs text-slate-500 mt-1">Relevance scoring</p>
                    </div>
                    <div className="bg-slate-800/50 rounded-xl p-4 border border-slate-700">
                        <LineChart className="w-6 h-6 text-red-400 mb-2" />
                        <h3 className="text-sm font-medium text-white">Trend Analysis</h3>
                        <p className="text-xs text-slate-500 mt-1">Track over time</p>
                    </div>
                </div>
            </div>
        </div>
    );
}
