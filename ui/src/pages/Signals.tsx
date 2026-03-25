import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { Zap, Loader2, ArrowUpCircle, ArrowDownCircle, MinusCircle, ChevronLeft, ChevronRight } from "lucide-react";
import {
  listSignals,
  generateSignals,
  listStrategies,
  listTickers,
  type Signal,
  type Ticker,
} from "../api/client";

const SIGNAL_STYLES: Record<string, { icon: typeof ArrowUpCircle; color: string; bg: string }> = {
  bullish: {
    icon: ArrowUpCircle,
    color: "text-positive",
    bg: "bg-positive/10",
  },
  bearish: {
    icon: ArrowDownCircle,
    color: "text-negative",
    bg: "bg-negative/10",
  },
  neutral: {
    icon: MinusCircle,
    color: "text-slate-400",
    bg: "bg-surface-700",
  },
};

function StrengthBar({ strength }: { strength: number }) {
  const pct = Math.round(strength * 100);
  const color =
    pct >= 70 ? "bg-positive" : pct >= 40 ? "bg-amber-400" : "bg-slate-500";

  return (
    <div className="flex items-center gap-2">
      <div className="w-20 h-1.5 bg-surface-700 rounded-full overflow-hidden">
        <div
          className={`h-full rounded-full ${color}`}
          style={{ width: `${pct}%` }}
        />
      </div>
      <span className="text-xs font-tabular text-slate-400">{pct}%</span>
    </div>
  );
}

function SignalRow({ signal }: { signal: Signal }) {
  const style = SIGNAL_STYLES[signal.signal_type] ?? SIGNAL_STYLES.neutral;
  const Icon = style.icon;
  const [showDetails, setShowDetails] = useState(false);

  let details: Record<string, unknown> | null = null;
  if (signal.details_json) {
    try {
      details = JSON.parse(signal.details_json);
    } catch {
      /* ignore */
    }
  }

  return (
    <>
      <tr
        className="border-b border-surface-700/50 hover:bg-surface-700/20 transition-colors cursor-pointer"
        onClick={() => setShowDetails(!showDetails)}
      >
        <td className="px-4 py-3">
          <span className="font-tabular font-semibold text-accent-400">
            {signal.ticker_symbol ?? `#${signal.ticker_id}`}
          </span>
        </td>
        <td className="px-4 py-3 text-sm text-slate-300">
          {signal.strategy_name ?? `#${signal.strategy_id}`}
        </td>
        <td className="px-4 py-3">
          <span
            className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium ${style.bg} ${style.color}`}
          >
            <Icon size={13} />
            {signal.signal_type.charAt(0).toUpperCase() +
              signal.signal_type.slice(1)}
          </span>
        </td>
        <td className="px-4 py-3">
          <StrengthBar strength={signal.strength} />
        </td>
        <td className="px-4 py-3 text-xs text-slate-500 font-tabular">
          {new Date(signal.generated_at).toLocaleString()}
        </td>
      </tr>
      {showDetails && details && (
        <tr className="border-b border-surface-700/50 bg-surface-900/30">
          <td colSpan={5} className="px-8 py-3">
            <div className="grid grid-cols-3 gap-4 text-sm">
              {details.entry_score !== undefined && (
                <div>
                  <span className="text-slate-500">Entry Score: </span>
                  <span className="text-white font-tabular">
                    {Math.round(Number(details.entry_score) * 100)}%
                  </span>
                </div>
              )}
              {details.exit_score !== undefined && (
                <div>
                  <span className="text-slate-500">Exit Score: </span>
                  <span className="text-white font-tabular">
                    {Math.round(Number(details.exit_score) * 100)}%
                  </span>
                </div>
              )}
              {Array.isArray(details.fired_rules) && (
                <div>
                  <span className="text-slate-500">Rules Fired: </span>
                  <span className="text-white font-tabular">
                    {details.fired_rules.length}
                  </span>
                </div>
              )}
            </div>
          </td>
        </tr>
      )}
    </>
  );
}

const PAGE_SIZE = 25;

export default function Signals() {
  const queryClient = useQueryClient();
  const [filterType, setFilterType] = useState<string>("");
  const [filterTicker, setFilterTicker] = useState<string>("");
  const [filterStrategy, setFilterStrategy] = useState<string>("");
  const [page, setPage] = useState(0);

  const filters: Record<string, string | number> = { limit: PAGE_SIZE, offset: page * PAGE_SIZE };
  if (filterType) filters.signal_type = filterType;
  if (filterTicker) filters.ticker_id = Number(filterTicker);
  if (filterStrategy) filters.strategy_id = Number(filterStrategy);

  const { data, isLoading } = useQuery({
    queryKey: ["signals", filters],
    queryFn: () => listSignals(filters),
  });

  const signals = data?.items;
  const total = data?.total ?? 0;
  const totalPages = Math.ceil(total / PAGE_SIZE);

  const { data: tickers } = useQuery({
    queryKey: ["tickers"],
    queryFn: listTickers,
  });

  const { data: strategies } = useQuery({
    queryKey: ["strategies"],
    queryFn: () => listStrategies(),
  });

  const generateMutation = useMutation({
    mutationFn: generateSignals,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["signals"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard-summary"] });
    },
  });

  return (
    <div>
      {/* Header */}
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-semibold text-white">Signals</h1>
          <p className="text-sm text-slate-400 mt-1">
            View and generate trading signals from your strategies
          </p>
        </div>
        <button
          onClick={() => generateMutation.mutate()}
          disabled={generateMutation.isPending}
          className="flex items-center gap-2 px-4 py-2 bg-accent-500 hover:bg-accent-600 text-white text-sm rounded-lg transition-colors disabled:opacity-50"
        >
          <Zap
            size={16}
            className={generateMutation.isPending ? "animate-spin" : ""}
          />
          Generate Signals
        </button>
      </div>

      {generateMutation.isSuccess && (
        <div className="bg-positive/10 border border-positive/30 rounded-lg px-4 py-2 mb-4 text-sm text-positive">
          Generated {generateMutation.data.generated} signal
          {generateMutation.data.generated !== 1 && "s"}.
        </div>
      )}

      {generateMutation.isError && (
        <div className="bg-negative/10 border border-negative/30 rounded-lg px-4 py-2 mb-4 text-sm text-negative">
          Failed to generate signals. Ensure you have active strategies and
          computed indicators.
        </div>
      )}

      {/* Filters */}
      <div className="flex items-center gap-3 mb-4">
        <select
          value={filterType}
          onChange={(e) => { setFilterType(e.target.value); setPage(0); }}
          className="bg-surface-800 border border-surface-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-accent-500"
        >
          <option value="">All Types</option>
          <option value="bullish">Bullish</option>
          <option value="bearish">Bearish</option>
          <option value="neutral">Neutral</option>
        </select>
        <select
          value={filterTicker}
          onChange={(e) => { setFilterTicker(e.target.value); setPage(0); }}
          className="bg-surface-800 border border-surface-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-accent-500"
        >
          <option value="">All Tickers</option>
          {tickers?.map((t: Ticker) => (
            <option key={t.id} value={String(t.id)}>
              {t.symbol}
            </option>
          ))}
        </select>
        <select
          value={filterStrategy}
          onChange={(e) => { setFilterStrategy(e.target.value); setPage(0); }}
          className="bg-surface-800 border border-surface-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-accent-500"
        >
          <option value="">All Strategies</option>
          {strategies?.map((s) => (
            <option key={s.id} value={String(s.id)}>
              {s.name}
            </option>
          ))}
        </select>
        {(filterType || filterTicker || filterStrategy) && (
          <button
            onClick={() => {
              setFilterType("");
              setFilterTicker("");
              setFilterStrategy("");
              setPage(0);
            }}
            className="text-xs text-slate-400 hover:text-white transition-colors"
          >
            Reset
          </button>
        )}
      </div>

      {/* Table */}
      <div className="bg-surface-800 border border-surface-700 rounded-xl overflow-hidden">
        <table className="w-full text-left">
          <thead>
            <tr className="border-b border-surface-700 bg-surface-900/50">
              <th className="px-4 py-3 text-xs font-medium text-slate-400 uppercase tracking-wider">
                Ticker
              </th>
              <th className="px-4 py-3 text-xs font-medium text-slate-400 uppercase tracking-wider">
                Strategy
              </th>
              <th className="px-4 py-3 text-xs font-medium text-slate-400 uppercase tracking-wider">
                Signal
              </th>
              <th className="px-4 py-3 text-xs font-medium text-slate-400 uppercase tracking-wider">
                Strength
              </th>
              <th className="px-4 py-3 text-xs font-medium text-slate-400 uppercase tracking-wider">
                Generated
              </th>
            </tr>
          </thead>
          <tbody>
            {isLoading ? (
              <tr>
                <td colSpan={5} className="px-4 py-12 text-center">
                  <Loader2
                    size={24}
                    className="animate-spin text-accent-400 mx-auto"
                  />
                </td>
              </tr>
            ) : signals && signals.length > 0 ? (
              signals.map((s) => <SignalRow key={s.id} signal={s} />)
            ) : (
              <tr>
                <td
                  colSpan={5}
                  className="px-4 py-12 text-center text-slate-500 text-sm"
                >
                  <Zap size={32} className="mx-auto mb-2 opacity-40" />
                  No signals yet. Configure indicators and strategies, then
                  generate signals.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      {/* Pagination */}
      {totalPages > 1 && (
        <div className="flex items-center justify-between mt-4">
          <span className="text-xs text-slate-500">
            Showing {page * PAGE_SIZE + 1}–{Math.min((page + 1) * PAGE_SIZE, total)} of {total}
          </span>
          <div className="flex items-center gap-2">
            <button
              onClick={() => setPage((p) => Math.max(0, p - 1))}
              disabled={page === 0}
              className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-surface-700 transition-colors disabled:opacity-30 disabled:cursor-not-allowed"
            >
              <ChevronLeft size={16} />
            </button>
            <span className="text-xs text-slate-400 font-tabular">
              {page + 1} / {totalPages}
            </span>
            <button
              onClick={() => setPage((p) => Math.min(totalPages - 1, p + 1))}
              disabled={page >= totalPages - 1}
              className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-surface-700 transition-colors disabled:opacity-30 disabled:cursor-not-allowed"
            >
              <ChevronRight size={16} />
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
