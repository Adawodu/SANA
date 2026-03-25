import { useState } from "react";
import {
  BrowserRouter,
  Routes,
  Route,
  NavLink,
  Navigate,
} from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { Toaster } from "sonner";
import {
  LayoutDashboard,
  Eye,
  Database,
  Activity,
  Target,
  Zap,
  Briefcase,
  Settings,
  ChevronLeft,
  ChevronRight,
} from "lucide-react";

import ErrorBoundary from "./components/ErrorBoundary";
import Dashboard from "./pages/Dashboard";
import DataSources from "./pages/DataSources";
import Watchlist from "./pages/Watchlist";
import Indicators from "./pages/Indicators";
import Strategies from "./pages/Strategies";
import Signals from "./pages/Signals";
import SettingsPage from "./pages/Settings";

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 30_000,
      retry: 1,
      refetchOnWindowFocus: false,
    },
  },
});

interface NavItem {
  to: string;
  label: string;
  icon: React.ComponentType<{ size?: number }>;
  disabled?: boolean;
}

const navItems: NavItem[] = [
  { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { to: "/watchlist", label: "Watchlist", icon: Eye },
  { to: "/data-sources", label: "Data Sources", icon: Database },
  { to: "/indicators", label: "Indicators", icon: Activity },
  { to: "/strategies", label: "Strategies", icon: Target },
  { to: "/signals", label: "Signals", icon: Zap },
  { to: "/portfolio", label: "Portfolio", icon: Briefcase, disabled: true },
  { to: "/settings", label: "Settings", icon: Settings },
];

function Sidebar({
  collapsed,
  onToggle,
}: {
  collapsed: boolean;
  onToggle: () => void;
}) {
  return (
    <aside
      className={`transition-sidebar fixed top-0 left-0 z-40 h-screen flex flex-col bg-surface-800 border-r border-surface-700 ${
        collapsed ? "w-16" : "w-56"
      }`}
    >
      {/* Logo */}
      <div className="flex items-center h-14 px-4 border-b border-surface-700 shrink-0">
        <div className="flex items-center gap-2 overflow-hidden">
          <div className="w-8 h-8 rounded-lg bg-accent-500 flex items-center justify-center text-white font-bold text-sm shrink-0">
            S
          </div>
          {!collapsed && (
            <span className="text-lg font-bold tracking-wide text-white whitespace-nowrap">
              SANA
            </span>
          )}
        </div>
      </div>

      {/* Navigation */}
      <nav className="flex-1 py-3 px-2 space-y-0.5 overflow-y-auto">
        {navItems.map((item) => {
          const Icon = item.icon;

          if (item.disabled) {
            return (
              <div
                key={item.to}
                className={`flex items-center gap-3 rounded-lg px-3 py-2.5 text-surface-600 cursor-not-allowed ${
                  collapsed ? "justify-center" : ""
                }`}
                title={collapsed ? `${item.label} (Coming Soon)` : undefined}
              >
                <Icon size={20} />
                {!collapsed && (
                  <span className="text-sm whitespace-nowrap">
                    {item.label}
                    <span className="ml-1.5 text-[10px] uppercase tracking-wider opacity-60">
                      soon
                    </span>
                  </span>
                )}
              </div>
            );
          }

          return (
            <NavLink
              key={item.to}
              to={item.to}
              className={({ isActive }) =>
                `flex items-center gap-3 rounded-lg px-3 py-2.5 transition-colors ${
                  collapsed ? "justify-center" : ""
                } ${
                  isActive
                    ? "bg-accent-500/15 text-accent-400"
                    : "text-slate-400 hover:bg-surface-700 hover:text-slate-200"
                }`
              }
              title={collapsed ? item.label : undefined}
            >
              <Icon size={20} />
              {!collapsed && (
                <span className="text-sm whitespace-nowrap">{item.label}</span>
              )}
            </NavLink>
          );
        })}
      </nav>

      {/* Collapse toggle */}
      <button
        onClick={onToggle}
        className="flex items-center justify-center h-10 mx-2 mb-3 rounded-lg text-slate-400 hover:bg-surface-700 hover:text-slate-200 transition-colors"
      >
        {collapsed ? <ChevronRight size={18} /> : <ChevronLeft size={18} />}
      </button>
    </aside>
  );
}

export default function App() {
  const [collapsed, setCollapsed] = useState(false);

  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <div className="flex min-h-screen bg-surface-900">
          <Sidebar
            collapsed={collapsed}
            onToggle={() => setCollapsed((c) => !c)}
          />

          {/* Main content */}
          <main
            className={`transition-sidebar flex-1 ${
              collapsed ? "ml-16" : "ml-56"
            }`}
          >
            <div className="p-6 max-w-screen-2xl mx-auto">
              <ErrorBoundary>
                <Routes>
                  <Route path="/" element={<Navigate to="/dashboard" replace />} />
                  <Route path="/dashboard" element={<Dashboard />} />
                  <Route path="/watchlist" element={<Watchlist />} />
                  <Route path="/data-sources" element={<DataSources />} />
                  <Route path="/indicators" element={<Indicators />} />
                  <Route path="/strategies" element={<Strategies />} />
                  <Route path="/signals" element={<Signals />} />
                  <Route path="/settings" element={<SettingsPage />} />
                </Routes>
              </ErrorBoundary>
            </div>
          </main>
        </div>

        <Toaster
          theme="dark"
          position="bottom-right"
          toastOptions={{
            style: {
              background: "#1e293b",
              border: "1px solid #334155",
              color: "#e2e8f0",
            },
          }}
        />
      </BrowserRouter>
    </QueryClientProvider>
  );
}
