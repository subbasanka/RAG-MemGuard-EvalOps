import { NavLink } from 'react-router-dom';
import {
    MessageSquare,
    FolderOpen,
    Settings,
    Sparkles,
    ChevronLeft,
    ChevronRight
} from 'lucide-react';

interface NavItemProps {
    to: string;
    icon: React.ReactNode;
    label: string;
    collapsed: boolean;
}

function NavItem({ to, icon, label, collapsed }: NavItemProps) {
    return (
        <NavLink
            to={to}
            className={({ isActive }) =>
                `flex items-center gap-3 px-3 py-2.5 rounded-xl transition-all duration-200 group ${isActive
                    ? 'bg-black text-white dark:bg-white dark:text-black shadow-lg'
                    : 'text-slate-600 dark:text-slate-400 hover:text-black dark:hover:text-white hover:bg-slate-100 dark:hover:bg-slate-800'
                } ${collapsed ? 'justify-center' : ''}`
            }
        >
            <span className="flex-shrink-0">{icon}</span>
            {!collapsed && <span className="text-sm font-medium">{label}</span>}
        </NavLink>
    );
}

interface NavProps {
    collapsed: boolean;
    onToggle: () => void;
}

export function Nav({ collapsed, onToggle }: NavProps) {
    const navItems = [
        { to: '/', icon: <MessageSquare className="w-5 h-5" />, label: 'Chat' },
        { to: '/documents', icon: <FolderOpen className="w-5 h-5" />, label: 'Documents' },
    ];

    return (
        <nav className={`h-screen bg-slate-50 dark:bg-slate-900 border-r border-slate-200 dark:border-slate-800 flex flex-col transition-all duration-300 ${collapsed ? 'w-16' : 'w-56'}`}>
            {/* Logo */}
            <div className={`p-4 border-b border-slate-200 dark:border-slate-800 ${collapsed ? 'px-3' : ''}`}>
                <div className={`flex items-center gap-2 ${collapsed ? 'justify-center' : ''}`}>
                    <div className="w-8 h-8 rounded-lg bg-black dark:bg-white flex items-center justify-center shadow-lg">
                        <Sparkles className="w-4 h-4 text-white dark:text-black" />
                    </div>
                    {!collapsed && (
                        <div>
                            <h1 className="text-base font-bold text-black dark:text-white">MemGuard</h1>
                            <p className="text-[10px] text-slate-500 dark:text-slate-400 -mt-0.5">EvalOps</p>
                        </div>
                    )}
                </div>
            </div>

            {/* Nav Items */}
            <div className="flex-1 p-3 space-y-1 overflow-y-auto">
                {navItems.map((item) => (
                    <NavItem key={item.to} {...item} collapsed={collapsed} />
                ))}
            </div>

            {/* Settings at bottom */}
            <div className="p-3 border-t border-slate-200 dark:border-slate-800 space-y-1">
                <NavItem
                    to="/settings"
                    icon={<Settings className="w-5 h-5" />}
                    label="Settings"
                    collapsed={collapsed}
                />

                {/* Collapse Toggle */}
                <button
                    onClick={onToggle}
                    className={`flex items-center gap-3 px-3 py-2.5 rounded-xl transition-all duration-200 text-slate-500 hover:text-slate-700 dark:hover:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 w-full ${collapsed ? 'justify-center' : ''}`}
                >
                    {collapsed ? <ChevronRight className="w-5 h-5" /> : <ChevronLeft className="w-5 h-5" />}
                    {!collapsed && <span className="text-sm">Collapse</span>}
                </button>
            </div>
        </nav>
    );
}
