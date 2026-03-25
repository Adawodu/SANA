import { useQuery } from "@tanstack/react-query";
import {
  BarChart3,
  Database,
  Radio,
  TrendingUp,
  Target,
  ArrowUpCircle,
  ArrowDownCircle,
  MinusCircle,
} from "lucide-react";
import { getDashboardSummary, getRecentSignals, type Signal } from "../api/client";

function StatCard({
  label,
  value,
  icon: Icon,
  accent = "accent",
}: {
  label: string;
  value: string | number;
  icon: React.ComponentType<{ size?: number; className?: string }>;
  accent?: "accent" | "positive" | "negative" | "warning";
}) {
  const accentClasses = {
    accent: "text-accent-400 bg-accent-500/10 glow-accent",
    positive: "text-positive bg-positive/10 glow-positive",
    negative: "text-negative bg-negative/10 glow-negative",
    warning: "text-warning bg-warning/10",
  };

  return (
    <div className="bg-surface-800 border border-surface-700 rounded-xl p-5 hover:border-surface-600 transition-colors">
      <div className="flex items-center justify-between mb-3">
        <span className="text-sm text-slate-400">{label}</span>
        <div
          className={`w-9 h-9 rounded-lg flex items-center justify-center ${accentClasses[accent]}`}
        >
          <Icon size={18} />
        </div>
      </div>
      <div className="font-tabular text-2xl font-semibold text-white">
        {value}
      </div>
    </div>
  );
}

const SIGNAL_ICON: Record<string, typeof ArrowUpCircle> = {
  bullish: ArrowUpCircle,
  bearish: ArrowDownCircle,
  neutral: MinusCircle,
};

const SIGNAL_COLOR: Record<string, string> = {
  bullish: "text-positive",
  bearish: "text-negative",
  neutral: "text-slate-400",
};

function RecentSignals() {
  const { data: signals, isLoading } = useQuery({
    queryKey: ["recent-signals"],
    queryFn: () => getRecentSignals(8),
    refetchInterval: 60_000,
  });

  return (
    <div className="bg-surface-800 border border-surface-700 rounded-xl p-6">
      <h3 className="text-sm font-medium text-slate-300 mb-4">
        Recent Signals
      </h3>
      {isLoading ? (
        <div className="space-y-3">
          {[1, 2, 3].map((i) => (
            <div key={i} className="h-10 bg-surface-700 rounded-lg animate-pulse" />
          ))}
        </div>
      ) : signals && signals.length > 0 ? (
        <div className="space-y-2">
          {signals.map((sig: Signal) => {
            const Icon = SIGNAL_ICON[sig.signal_type] ?? MinusCircle;
            const color = SIGNAL_COLOR[sig.signal_type] ?? "text-slate-400";
            return (
              <div
                key={sig.id}
                className="flex items-center justify-between py-2 px-3 rounded-lg bg-surface-900/50"
              >
                <div className="flex items-center gap-3">
                  <Icon size={16} className={color} />
                  <span className="text-sm font-tabular font-medium text-accent-400">
                    {sig.ticker_symbol ?? `#${sig.ticker_id}`}
                  </span>
                  <span className="text-xs text-slate-500">
                    {sig.strategy_name}
                  </span>
                </div>
                <div className="flex items-center gap-3">
                  <span className="text-xs font-tabular text-slate-400">
                    {Math.round(sig.strength * 100)}%
                  </span>
                  <span className="text-xs text-slate-600 font-tabular">
                    {new Date(sig.generated_at).toLocaleTimeString([], {
                      hour: "2-digit",
                      minute: "2-digit",
                    })}
                  </span>
                </div>
              </div>
            );
          })}
        </div>
      ) : (
        <p className="text-sm text-slate-500 text-center py-8">
          No signals yet. Configure strategies and generate signals to see them here.
        </p>
      )}
    </div>
  );
}

function SystemStatus({ summary }: { summary: { active_strategies: number; bullish_signals: number; bearish_signals: number; last_update: string | null } }) {
  return (
    <div className="bg-surface-800 border border-surface-700 rounded-xl p-6">
      <h3 className="text-sm font-medium text-slate-300 mb-4">
        System Status
      </h3>
      <div className="space-y-4">
        <div className="flex items-center justify-between">
          <span className="text-sm text-slate-400">Active Strategies</span>
          <span className="text-sm font-tabular text-white">{summary.active_strategies}</span>
        </div>
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <ArrowUpCircle size={14} className="text-positive" />
            <span className="text-sm text-slate-400">Bullish (24h)</span>
          </div>
          <span className="text-sm font-tabular text-positive">{summary.bullish_signals}</span>
        </div>
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <ArrowDownCircle size={14} className="text-negative" />
            <span className="text-sm text-slate-400">Bearish (24h)</span>
          </div>
          <span className="text-sm font-tabular text-negative">{summary.bearish_signals}</span>
        </div>
        <div className="border-t border-surface-700 pt-4">
          <div className="flex items-center justify-between">
            <span className="text-sm text-slate-400">Latest Data</span>
            <span className="text-xs font-tabular text-slate-500">
              {summary.last_update
                ? new Date(summary.last_update).toLocaleDateString()
                : "No data"}
            </span>
          </div>
        </div>
      </div>
    </div>
  );
}

export default function Dashboard() {
  const { data: summary, isLoading, isError } = useQuery({
    queryKey: ["dashboard-summary"],
    queryFn: getDashboardSummary,
    refetchInterval: 60_000,
  });

  return (
    <div>
      {/* Header */}
      <div className="mb-6">
        <h1 className="text-2xl font-semibold text-white">Dashboard</h1>
        <p className="text-sm text-slate-400 mt-1">
          System overview and key metrics
        </p>
      </div>

      {/* Summary Cards */}
      {isLoading ? (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
          {[1, 2, 3, 4].map((i) => (
            <div
              key={i}
              className="bg-surface-800 border border-surface-700 rounded-xl p-5 animate-pulse"
            >
              <div className="h-4 w-24 bg-surface-700 rounded mb-4" />
              <div className="h-7 w-16 bg-surface-700 rounded" />
            </div>
          ))}
        </div>
      ) : isError ? (
        <div className="bg-negative/10 border border-negative/30 rounded-xl p-4 mb-6 text-sm text-negative">
          Failed to load dashboard data. Is the API server running?
        </div>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
          <StatCard
            label="Active Tickers"
            value={summary?.active_tickers ?? 0}
            icon={TrendingUp}
            accent="accent"
          />
          <StatCard
            label="Data Points"
            value={(summary?.total_data_points ?? 0).toLocaleString()}
            icon={BarChart3}
            accent="positive"
          />
          <StatCard
            label="Data Sources"
            value={summary?.active_data_sources ?? 0}
            icon={Database}
            accent="warning"
          />
          <StatCard
            label="Signals (24h)"
            value={summary?.open_signals ?? 0}
            icon={Radio}
            accent="negative"
          />
        </div>
      )}

      {/* Main content */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <RecentSignals />
        {summary && <SystemStatus summary={summary} />}
      </div>
    </div>
  );
}
