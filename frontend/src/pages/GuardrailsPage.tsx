import { Shield, Plus, AlertTriangle, CheckCircle } from 'lucide-react';
import { Button } from '../components/ui';

export function GuardrailsPage() {
    return (
        <div className="p-6 space-y-6">
            {/* Header */}
            <div className="flex items-center justify-between">
                <div>
                    <h1 className="text-2xl font-bold text-white">Guardrails</h1>
                    <p className="text-sm text-slate-400 mt-1">Configure content safety and output validation</p>
                </div>
                <Button className="bg-gradient-to-r from-indigo-600 to-purple-600">
                    <Plus className="w-4 h-4 mr-2" />
                    Add Guardrail
                </Button>
            </div>

            {/* Coming Soon */}
            <div className="bg-slate-900 rounded-2xl border border-slate-800 p-12 text-center">
                <div className="w-20 h-20 rounded-2xl bg-gradient-to-br from-indigo-500/10 to-purple-500/10 flex items-center justify-center mx-auto mb-6">
                    <Shield className="w-10 h-10 text-indigo-400" />
                </div>
                <h2 className="text-xl font-semibold text-white mb-2">Guardrails Coming Soon</h2>
                <p className="text-slate-400 max-w-md mx-auto mb-6">
                    Configure input validation, output filtering, PII detection, toxicity checks, and custom content policies.
                </p>

                <div className="grid grid-cols-1 md:grid-cols-3 gap-4 max-w-2xl mx-auto mt-8">
                    <div className="bg-slate-800/50 rounded-xl p-4 border border-slate-700">
                        <AlertTriangle className="w-6 h-6 text-amber-400 mb-2" />
                        <h3 className="text-sm font-medium text-white">Input Validation</h3>
                        <p className="text-xs text-slate-500 mt-1">Filter harmful prompts</p>
                    </div>
                    <div className="bg-slate-800/50 rounded-xl p-4 border border-slate-700">
                        <Shield className="w-6 h-6 text-emerald-400 mb-2" />
                        <h3 className="text-sm font-medium text-white">PII Detection</h3>
                        <p className="text-xs text-slate-500 mt-1">Mask sensitive data</p>
                    </div>
                    <div className="bg-slate-800/50 rounded-xl p-4 border border-slate-700">
                        <CheckCircle className="w-6 h-6 text-indigo-400 mb-2" />
                        <h3 className="text-sm font-medium text-white">Output Policies</h3>
                        <p className="text-xs text-slate-500 mt-1">Enforce response rules</p>
                    </div>
                </div>
            </div>
        </div>
    );
}
