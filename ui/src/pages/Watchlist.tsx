import { useState, useRef, useEffect } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  CartesianGrid,
} from "recharts";
import {
  Search,
  RefreshCw,
  Trash2,
  X,
  Loader2,
  TrendingUp,
} from "lucide-react";
import {
  listTickers,
  addTicker,
  removeTicker,
  searchTickers,
  getTickerData,
  refreshTickers,
  type Ticker,
  type TickerSearchResult,
} from "../api/client";
import ConfirmDialog from "../components/ConfirmDialog";

function SearchBar() {
  const queryClient = useQueryClient();
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<TickerSearchResult[]>([]);
  const [showResults, setShowResults] = useState(false);
  const [searching, setSearching] = useState(false);
  const containerRef = useRef<HTMLDivElement>(null);
  const debounceRef = useRef<ReturnType<typeof setTimeout>>(null);

  const addMutation = useMutation({
    mutationFn: addTicker,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["tickers"] });
      setQuery("");
      setResults([]);
      setShowResults(false);
    },
  });

  useEffect(() => {
    function handleClickOutside(e: MouseEvent) {
      if (
        containerRef.current &&
        !containerRef.current.contains(e.target as Node)
      ) {
        setShowResults(false);
      }
    }
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  function handleSearch(q: string) {
    setQuery(q);
    if (debounceRef.current) clearTimeout(debounceRef.current);
    if (q.length < 1) {
      setResults([]);
      setShowResults(false);
      return;
    }
    debounceRef.current = setTimeout(async () => {
      setSearching(true);
      try {
        const data = await searchTickers(q);
        setResults(data);
        setShowResults(true);
      } catch {
        setResults([]);
      } finally {
        setSearching(false);
      }
    }, 300);
  }

  return (
    <div ref={containerRef} className="relative w-full max-w-md">
      <div className="relative">
        <Search
          size={16}
          className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400"
        />
        <input
          type="text"
          value={query}
          onChange={(e) => handleSearch(e.target.value)}
          onFocus={() => results.length > 0 && setShowResults(true)}
          placeholder="Search tickers (e.g. AAPL, MSFT)..."
          className="w-full bg-surface-900 border border-surface-700 rounded-lg pl-9 pr-3 py-2 text-sm text-white placeholder:text-slate-500 focus:outline-none focus:border-accent-500"
        />
        {searching && (
          <Loader2
            size={14}
            className="absolute right-3 top-1/2 -translate-y-1/2 animate-spin text-accent-400"
          />
        )}
      </div>

      {showResults && results.length > 0 && (
        <div className="absolute z-30 mt-1 w-full bg-surface-800 border border-surface-700 rounded-lg shadow-xl max-h-64 overflow-y-auto">
          {results.map((r) => (
            <button
              key={r.symbol}
              onClick={() =>
                addMutation.mutate({
                  symbol: r.symbol,
                  name: r.name,
                  sector: r.sector ?? undefined,
                  exchange: r.exchange ?? undefined,
                })
              }
              disabled={addMutation.isPending}
              className="w-full flex items-center justify-between px-4 py-2.5 text-left hover:bg-surface-700 transition-colors"
            >
              <div>
                <span className="font-tabular font-medium text-white text-sm">
                  {r.symbol}
                </span>
                <span className="text-slate-400 text-sm ml-2">{r.name}</span>
              </div>
              {r.exchange && (
                <span className="text-xs text-slate-500">{r.exchange}</span>
              )}
            </button>
          ))}
        </div>
      )}
    </div>
  );
}

function PriceChart({
  tickerId,
  symbol,
  onClose,
}: {
  tickerId: number;
  symbol: string;
  onClose: () => void;
}) {
  const { data, isLoading } = useQuery({
    queryKey: ["ticker-data", tickerId],
    queryFn: () => getTickerData(tickerId, { period: "3mo" }),
  });

  return (
    <div className="bg-surface-800 border border-surface-700 rounded-xl p-5 mb-4">
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center gap-2">
          <TrendingUp size={18} className="text-accent-400" />
          <h3 className="text-sm font-semibold text-white">{symbol}</h3>
          <span className="text-xs text-slate-500">Price History</span>
        </div>
        <button
          onClick={onClose}
          className="text-slate-400 hover:text-white transition-colors"
        >
          <X size={18} />
        </button>
      </div>

      {isLoading ? (
        <div className="flex items-center justify-center h-64">
          <Loader2 size={24} className="animate-spin text-accent-400" />
        </div>
      ) : data && data.length > 0 ? (
        <ResponsiveContainer width="100%" height={280}>
          <LineChart data={data}>
            <CartesianGrid
              strokeDasharray="3 3"
              stroke="#334155"
              vertical={false}
            />
            <XAxis
              dataKey="date"
              tickFormatter={(v: string) => {
                const d = new Date(v);
                return `${d.getMonth() + 1}/${d.getDate()}`;
              }}
              stroke="#475569"
              fontSize={11}
              tickLine={false}
            />
            <YAxis
              stroke="#475569"
              fontSize={11}
              tickLine={false}
              domain={["auto", "auto"]}
              tickFormatter={(v: number) => v.toFixed(0)}
            />
            <Tooltip
              contentStyle={{
                backgroundColor: "#1e293b",
                border: "1px solid #334155",
                borderRadius: "8px",
                fontSize: "12px",
              }}
              labelFormatter={(label) =>
                new Date(String(label)).toLocaleDateString()
              }
              formatter={(value) => [
                `$${Number(value).toFixed(2)}`,
                "Close",
              ]}
            />
            <Line
              type="monotone"
              dataKey="close"
              stroke="#818cf8"
              strokeWidth={2}
              dot={false}
              activeDot={{ r: 4, fill: "#818cf8" }}
            />
          </LineChart>
        </ResponsiveContainer>
      ) : (
        <div className="flex items-center justify-center h-64 text-slate-500 text-sm">
          No price data available
        </div>
      )}
    </div>
  );
}

export default function Watchlist() {
  const queryClient = useQueryClient();
  const [selectedTicker, setSelectedTicker] = useState<{
    id: number;
    symbol: string;
  } | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<Ticker | null>(null);

  const { data: tickers, isLoading } = useQuery({
    queryKey: ["tickers"],
    queryFn: listTickers,
  });

  const removeMutation = useMutation({
    mutationFn: removeTicker,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["tickers"] });
      setDeleteTarget(null);
    },
  });

  const refreshMutation = useMutation({
    mutationFn: refreshTickers,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["tickers"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard-summary"] });
    },
  });

  return (
    <div>
      {/* Header */}
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-semibold text-white">Watchlist</h1>
          <p className="text-sm text-slate-400 mt-1">
            Track and manage your tickers
          </p>
        </div>
        <button
          onClick={() => refreshMutation.mutate()}
          disabled={refreshMutation.isPending}
          className="flex items-center gap-2 px-4 py-2 bg-accent-500 hover:bg-accent-600 text-white text-sm rounded-lg transition-colors disabled:opacity-50"
        >
          <RefreshCw
            size={16}
            className={refreshMutation.isPending ? "animate-spin" : ""}
          />
          Refresh All
        </button>
      </div>

      {/* Search */}
      <div className="mb-4">
        <SearchBar />
      </div>

      {refreshMutation.isSuccess && (
        <div className="bg-positive/10 border border-positive/30 rounded-lg px-4 py-2 mb-4 text-sm text-positive">
          Data refresh triggered successfully.
        </div>
      )}

      {/* Price chart */}
      {selectedTicker && (
        <PriceChart
          tickerId={selectedTicker.id}
          symbol={selectedTicker.symbol}
          onClose={() => setSelectedTicker(null)}
        />
      )}

      {/* Ticker table */}
      <div className="bg-surface-800 border border-surface-700 rounded-xl overflow-hidden">
        <table className="w-full text-left">
          <thead>
            <tr className="border-b border-surface-700 bg-surface-900/50">
              <th className="px-4 py-3 text-xs font-medium text-slate-400 uppercase tracking-wider">
                Symbol
              </th>
              <th className="px-4 py-3 text-xs font-medium text-slate-400 uppercase tracking-wider">
                Name
              </th>
              <th className="px-4 py-3 text-xs font-medium text-slate-400 uppercase tracking-wider">
                Sector
              </th>
              <th className="px-4 py-3 text-xs font-medium text-slate-400 uppercase tracking-wider">
                Exchange
              </th>
              <th className="px-4 py-3 text-xs font-medium text-slate-400 uppercase tracking-wider">
                Actions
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
            ) : tickers && tickers.length > 0 ? (
              tickers.map((t: Ticker) => (
                <tr
                  key={t.id}
                  className="border-b border-surface-700/50 hover:bg-surface-700/20 transition-colors cursor-pointer"
                  onClick={() =>
                    setSelectedTicker({ id: t.id, symbol: t.symbol })
                  }
                >
                  <td className="px-4 py-3">
                    <span className="font-tabular font-semibold text-accent-400">
                      {t.symbol}
                    </span>
                  </td>
                  <td className="px-4 py-3 text-sm text-slate-300">
                    {t.name}
                  </td>
                  <td className="px-4 py-3 text-sm text-slate-400">
                    {t.sector ?? "--"}
                  </td>
                  <td className="px-4 py-3 text-sm text-slate-400">
                    {t.exchange ?? "--"}
                  </td>
                  <td className="px-4 py-3">
                    <button
                      onClick={(e) => {
                        e.stopPropagation();
                        setDeleteTarget(t);
                      }}
                      disabled={removeMutation.isPending}
                      className="p-1.5 rounded-lg text-slate-400 hover:text-negative hover:bg-surface-700 transition-colors"
                      title="Remove"
                    >
                      <Trash2 size={14} />
                    </button>
                  </td>
                </tr>
              ))
            ) : (
              <tr>
                <td
                  colSpan={5}
                  className="px-4 py-12 text-center text-slate-500 text-sm"
                >
                  No tickers in your watchlist. Search above to add some.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      <ConfirmDialog
        open={!!deleteTarget}
        title="Remove Ticker"
        message={`Remove ${deleteTarget?.symbol} from your watchlist? This will also delete its price data.`}
        confirmLabel="Remove"
        variant="danger"
        onConfirm={() => deleteTarget && removeMutation.mutate(deleteTarget.id)}
        onCancel={() => setDeleteTarget(null)}
      />
    </div>
  );
}
