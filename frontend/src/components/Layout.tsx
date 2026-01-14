import { Outlet } from 'react-router-dom';
import { useState } from 'react';
import { Nav } from './Nav';
import { Sun, Moon } from 'lucide-react';
import { useTheme } from '../contexts/ThemeContext';
import { useHealth, useConfig } from '../hooks/useRag';
import { UserButton } from '@clerk/clerk-react';

export function Layout() {
    const [navCollapsed, setNavCollapsed] = useState(false);
    const { theme, toggleTheme } = useTheme();
    const { data: health, isSuccess: isConnected } = useHealth();
    const { data: config } = useConfig();

    return (
        <div className="flex h-screen bg-white dark:bg-slate-950">
            {/* Navigation Sidebar */}
            <Nav collapsed={navCollapsed} onToggle={() => setNavCollapsed(!navCollapsed)} />

            {/* Main Content */}
            <div className="flex-1 flex flex-col overflow-hidden">
                {/* Header */}
                <header className="h-14 bg-slate-50 dark:bg-slate-900 border-b border-slate-200 dark:border-slate-800 px-6 flex items-center justify-between">
                    <div className="text-sm text-slate-500 dark:text-slate-400">
                        {/* Breadcrumb or page title can go here */}
                    </div>

                    <div className="flex items-center gap-3">
                        {/* Theme Toggle */}
                        <button
                            onClick={toggleTheme}
                            className="p-2 rounded-lg text-slate-500 hover:text-black dark:hover:text-white hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
                        >
                            {theme === 'dark' ? <Sun className="w-5 h-5" /> : <Moon className="w-5 h-5" />}
                        </button>

                        {/* User Avatar/Button */}
                        <UserButton
                            afterSignOutUrl="/"
                            appearance={{
                                elements: {
                                    avatarBox: "w-8 h-8",
                                }
                            }}
                        />
                    </div>
                </header>

                {/* Page Content */}
                <main className="flex-1 overflow-auto bg-white dark:bg-slate-950">
                    <Outlet />
                </main>

                {/* Status Bar */}
                <footer className="h-8 bg-slate-50 dark:bg-slate-900 border-t border-slate-200 dark:border-slate-800 px-4 flex items-center justify-between text-xs">
                    <div className="flex items-center gap-4">
                        {/* Connection Status */}
                        <div className="flex items-center gap-1.5">
                            {isConnected ? (
                                <>
                                    <span className="relative flex h-2 w-2">
                                        <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
                                        <span className="relative inline-flex rounded-full h-2 w-2 bg-emerald-500"></span>
                                    </span>
                                    <span className="text-emerald-600 dark:text-emerald-400">Connected</span>
                                </>
                            ) : (
                                <>
                                    <span className="h-2 w-2 rounded-full bg-red-500"></span>
                                    <span className="text-red-600 dark:text-red-400">Disconnected</span>
                                </>
                            )}
                        </div>

                        {/* Model */}
                        {config && (
                            <div className="flex items-center gap-1.5 text-slate-500">
                                <span>Model:</span>
                                <span className="text-slate-700 dark:text-slate-300">{config.llm.model_name.split('/').pop()}</span>
                            </div>
                        )}

                        {/* Index Status */}
                        {health?.index_loaded !== undefined && (
                            <div className="flex items-center gap-1.5 text-slate-500">
                                <span>Index:</span>
                                <span className={health.index_loaded ? 'text-emerald-600 dark:text-emerald-400' : 'text-amber-600 dark:text-amber-400'}>
                                    {health.index_loaded ? 'Ready' : 'Not loaded'}
                                </span>
                            </div>
                        )}
                    </div>

                    <div className="text-slate-400 dark:text-slate-600">
                        MemGuard EvalOps v1.0
                    </div>
                </footer>
            </div>
        </div>
    );
}
