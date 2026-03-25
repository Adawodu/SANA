import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import {
  Plus,
  Trash2,
  Power,
  Play,
  X,
  Loader2,
  Activity,
  ChevronDown,
  Edit2,
} from "lucide-react";
import ConfirmDialog from "../components/ConfirmDialog";
import {
  listIndicatorConfigs,
  getAvailableIndicators,
  createIndicatorConfig,
  updateIndicatorConfig,
  deleteIndicatorConfig,
  computeIndicators,
  type IndicatorConfig,
  type AvailableIndicator,
} from "../api/client";

function AddIndicatorForm({
  available,
  onClose,
}: {
  available: AvailableIndicator[];
  onClose: () => void;
}) {
  const queryClient = useQueryClient();
  const [selected, setSelected] = useState("");
  const [applyTo, setApplyTo] = useState("all");
  const [params, setParams] = useState<Record<string, string>>({});

  const indicator = available.find((i) => i.name === selected);

  const mutation = useMutation({
    mutationFn: createIndicatorConfig,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["indicator-configs"] });
      onClose();
    },
  });

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    const paramsObj: Record<string, number> = {};
    if (indicator) {
      for (const [key, schema] of Object.entries(indicator.params_schema)) {
        const val = params[key];
        paramsObj[key] = val !== undefined && val !== "" ? Number(val) : (schema.default ?? 0);
      }
    }
    mutation.mutate({
      indicator_name: selected,
      params_json: JSON.stringify(paramsObj),
      apply_to: applyTo,
    });
  }

  const grouped = available.reduce<Record<string, AvailableIndicator[]>>((acc, ind) => {
    (acc[ind.category] ??= []).push(ind);
    return acc;
  }, {});

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-sm">
      <div className="bg-surface-800 border border-surface-700 rounded-xl w-full max-w-md p-6 shadow-2xl max-h-[90vh] overflow-y-auto">
        <div className="flex items-center justify-between mb-5">
          <h3 className="text-lg font-semibold text-white">Add Indicator</h3>
          <button
            onClick={onClose}
            className="text-slate-400 hover:text-white transition-colors"
          >
            <X size={20} />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          {/* Indicator select */}
          <div>
            <label className="block text-sm text-slate-400 mb-1.5">
              Indicator
            </label>
            <select
              value={selected}
              onChange={(e) => {
                setSelected(e.target.value);
                setParams({});
              }}
              className="w-full bg-surface-900 border border-surface-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-accent-500"
              required
            >
              <option value="">Select an indicator...</option>
              {Object.entries(grouped).map(([category, indicators]) => (
                <optgroup key={category} label={category.charAt(0).toUpperCase() + category.slice(1)}>
                  {indicators.map((ind) => (
                    <option key={ind.name} value={ind.name}>
                      {ind.display_name}
                    </option>
                  ))}
                </optgroup>
              ))}
            </select>
            {indicator && (
              <p className="text-xs text-slate-500 mt-1">
                {indicator.description}
              </p>
            )}
          </div>

          {/* Parameters */}
          {indicator &&
            Object.entries(indicator.params_schema).map(([key, schema]) => (
              <div key={key}>
                <label className="block text-sm text-slate-400 mb-1.5">
                  {key}
                  {schema.description && (
                    <span className="text-xs text-slate-500 ml-1">
                      — {schema.description}
                    </span>
                  )}
                </label>
                <input
                  type="number"
                  value={params[key] ?? schema.default ?? ""}
                  onChange={(e) =>
                    setParams((p) => ({ ...p, [key]: e.target.value }))
                  }
                  placeholder={String(schema.default ?? "")}
                  className="w-full bg-surface-900 border border-surface-700 rounded-lg px-3 py-2 text-sm text-white font-tabular focus:outline-none focus:border-accent-500"
                />
              </div>
            ))}

          {/* Apply to */}
          <div>
            <label className="block text-sm text-slate-400 mb-1.5">
              Apply To
            </label>
            <select
              value={applyTo}
              onChange={(e) => setApplyTo(e.target.value)}
              className="w-full bg-surface-900 border border-surface-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-accent-500"
            >
              <option value="all">All Tickers</option>
            </select>
          </div>

          {mutation.isError && (
            <p className="text-sm text-negative">
              Failed to create indicator config. Please try again.
            </p>
          )}

          <div className="flex justify-end gap-3 pt-2">
            <button
              type="button"
              onClick={onClose}
              className="px-4 py-2 text-sm text-slate-400 hover:text-white transition-colors"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={!selected || mutation.isPending}
              className="px-4 py-2 text-sm bg-accent-500 hover:bg-accent-600 text-white rounded-lg disabled:opacity-50 disabled:cursor-not-allowed transition-colors flex items-center gap-2"
            >
              {mutation.isPending && (
                <Loader2 size={14} className="animate-spin" />
              )}
              Add Indicator
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

const CATEGORY_COLORS: Record<string, string> = {
  trend: "bg-blue-500/15 text-blue-400",
  oscillator: "bg-amber-500/15 text-amber-400",
  volatility: "bg-purple-500/15 text-purple-400",
  volume: "bg-emerald-500/15 text-emerald-400",
};

function IndicatorRow({
  config,
  available,
}: {
  config: IndicatorConfig;
  available: AvailableIndicator[];
}) {
  const queryClient = useQueryClient();
  const indicator = available.find((i) => i.name === config.indicator_name);
  let params: Record<string, unknown> = {};
  try { params = JSON.parse(config.params_json || "{}"); } catch { /* use empty */ }
  const [expanded, setExpanded] = useState(false);
  const [deleteTarget, setDeleteTarget] = useState<IndicatorConfig | null>(null);
  const [editing, setEditing] = useState(false);
  const [editParams, setEditParams] = useState<Record<string, string>>({});

  const editMutation = useMutation({
    mutationFn: (newParams: Record<string, string>) =>
      updateIndicatorConfig(config.id, {
        params_json: JSON.stringify(
          Object.fromEntries(
            Object.entries(newParams).map(([k, v]) => [k, Number(v)])
          )
        ),
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["indicator-configs"] });
      setEditing(false);
    },
  });

  function startEdit() {
    setEditParams(
      Object.fromEntries(
        Object.entries(params).map(([k, v]) => [k, String(v)])
      )
    );
    setEditing(true);
    setExpanded(true);
  }

  const toggleMutation = useMutation({
    mutationFn: () =>
      updateIndicatorConfig(config.id, { is_active: !config.is_active }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["indicator-configs"] });
    },
  });

  const deleteMutation = useMutation({
    mutationFn: () => deleteIndicatorConfig(config.id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["indicator-configs"] });
    },
  });

  const category = indicator?.category ?? "unknown";
  const colorClass = CATEGORY_COLORS[category] ?? "bg-slate-500/15 text-slate-400";

  return (
    <>
      <tr
        className="border-b border-surface-700/50 hover:bg-surface-700/20 transition-colors cursor-pointer"
        onClick={() => setExpanded(!expanded)}
      >
        <td className="px-4 py-3">
          <div className="flex items-center gap-2">
            <ChevronDown
              size={14}
              className={`text-slate-400 transition-transform ${expanded ? "" : "-rotate-90"}`}
            />
            <span className="font-medium text-white">
              {indicator?.display_name ?? config.indicator_name}
            </span>
          </div>
        </td>
        <td className="px-4 py-3">
          <span className={`inline-block px-2.5 py-0.5 rounded-full text-xs font-medium ${colorClass}`}>
            {category}
          </span>
        </td>
        <td className="px-4 py-3 text-sm text-slate-300 font-tabular">
          {Object.entries(params)
            .map(([k, v]) => `${k}=${v}`)
            .join(", ") || "defaults"}
        </td>
        <td className="px-4 py-3 text-sm text-slate-400">
          {config.apply_to === "all" ? "All tickers" : config.apply_to}
        </td>
        <td className="px-4 py-3">
          <button
            onClick={(e) => {
              e.stopPropagation();
              toggleMutation.mutate();
            }}
            disabled={toggleMutation.isPending}
            className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium transition-colors ${
              config.is_active
                ? "bg-positive/15 text-positive hover:bg-positive/25"
                : "bg-surface-700 text-slate-400 hover:bg-surface-600"
            }`}
          >
            <Power size={12} />
            {config.is_active ? "Active" : "Disabled"}
          </button>
        </td>
        <td className="px-4 py-3">
          <div className="flex items-center gap-1">
            <button
              onClick={(e) => {
                e.stopPropagation();
                startEdit();
              }}
              className="p-1.5 rounded-lg text-slate-400 hover:text-accent-400 hover:bg-surface-700 transition-colors"
              title="Edit"
            >
              <Edit2 size={14} />
            </button>
            <button
              onClick={(e) => {
                e.stopPropagation();
                setDeleteTarget(config);
              }}
              disabled={deleteMutation.isPending}
              className="p-1.5 rounded-lg text-slate-400 hover:text-negative hover:bg-surface-700 transition-colors"
              title="Delete"
            >
              <Trash2 size={14} />
            </button>
          </div>
        </td>
      </tr>
      {expanded && indicator && (
        <tr className="border-b border-surface-700/50 bg-surface-900/30">
          <td colSpan={6} className="px-8 py-3">
            <p className="text-sm text-slate-400 mb-2">{indicator.description}</p>
            {editing && Object.keys(indicator.params_schema).length > 0 ? (
              <div className="flex items-end gap-3 flex-wrap">
                {Object.entries(indicator.params_schema).map(([k, s]) => (
                  <div key={k}>
                    <label className="block text-xs text-slate-500 mb-1">
                      {k}
                    </label>
                    <input
                      type="number"
                      value={editParams[k] ?? s.default ?? ""}
                      onChange={(e) =>
                        setEditParams((p) => ({ ...p, [k]: e.target.value }))
                      }
                      className="w-24 bg-surface-900 border border-surface-700 rounded px-2 py-1 text-sm text-white font-tabular focus:outline-none focus:border-accent-500"
                    />
                  </div>
                ))}
                <button
                  onClick={() => editMutation.mutate(editParams)}
                  disabled={editMutation.isPending}
                  className="px-3 py-1 text-xs bg-accent-500 hover:bg-accent-600 text-white rounded transition-colors disabled:opacity-50"
                >
                  {editMutation.isPending ? "Saving..." : "Save"}
                </button>
                <button
                  onClick={() => setEditing(false)}
                  className="px-3 py-1 text-xs text-slate-400 hover:text-white transition-colors"
                >
                  Cancel
                </button>
              </div>
            ) : (
              Object.keys(indicator.params_schema).length > 0 && (
                <div className="text-xs text-slate-500">
                  <span className="font-medium text-slate-400">Parameters: </span>
                  {Object.entries(indicator.params_schema).map(([k, s]) => (
                    <span key={k} className="mr-3">
                      {k} ({s.type}, default: {s.default ?? "—"})
                    </span>
                  ))}
                </div>
              )
            )}
          </td>
        </tr>
      )}
      <ConfirmDialog
        open={deleteTarget !== null}
        title="Delete Indicator"
        message={`Delete ${indicator?.display_name ?? config.indicator_name}?`}
        confirmLabel="Delete"
        variant="danger"
        onConfirm={() => {
          deleteMutation.mutate();
          setDeleteTarget(null);
        }}
        onCancel={() => setDeleteTarget(null)}
      />
    </>
  );
}

export default function Indicators() {
  const queryClient = useQueryClient();
  const [showAdd, setShowAdd] = useState(false);
  const [search, setSearch] = useState("");

  const { data: configs, isLoading } = useQuery({
    queryKey: ["indicator-configs"],
    queryFn: () => listIndicatorConfigs(),
  });

  const { data: available } = useQuery({
    queryKey: ["available-indicators"],
    queryFn: getAvailableIndicators,
  });

  const computeMutation = useMutation({
    mutationFn: computeIndicators,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["indicator-configs"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard-summary"] });
    },
  });

  return (
    <div>
      {/* Header */}
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-semibold text-white">Indicators</h1>
          <p className="text-sm text-slate-400 mt-1">
            Configure technical indicators for your tickers
          </p>
        </div>
        <div className="flex items-center gap-3">
          <button
            onClick={() => computeMutation.mutate()}
            disabled={computeMutation.isPending}
            className="flex items-center gap-2 px-4 py-2 bg-surface-700 hover:bg-surface-600 text-white text-sm rounded-lg transition-colors disabled:opacity-50"
          >
            <Play
              size={16}
              className={computeMutation.isPending ? "animate-spin" : ""}
            />
            Compute All
          </button>
          <button
            onClick={() => setShowAdd(true)}
            className="flex items-center gap-2 px-4 py-2 bg-accent-500 hover:bg-accent-600 text-white text-sm rounded-lg transition-colors"
          >
            <Plus size={16} />
            Add Indicator
          </button>
        </div>
      </div>

      {computeMutation.isSuccess && (
        <div className="bg-positive/10 border border-positive/30 rounded-lg px-4 py-2 mb-4 text-sm text-positive">
          Indicators computed successfully.
        </div>
      )}

      {computeMutation.isError && (
        <div className="bg-negative/10 border border-negative/30 rounded-lg px-4 py-2 mb-4 text-sm text-negative">
          Failed to compute indicators. Check that you have ticker data first.
        </div>
      )}

      {/* Search */}
      <div className="mb-4">
        <input
          type="text"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Filter indicators..."
          className="w-full max-w-xs bg-surface-900 border border-surface-700 rounded-lg px-3 py-2 text-sm text-white placeholder:text-slate-500 focus:outline-none focus:border-accent-500"
        />
      </div>

      {/* Table */}
      <div className="bg-surface-800 border border-surface-700 rounded-xl overflow-hidden">
        <table className="w-full text-left">
          <thead>
            <tr className="border-b border-surface-700 bg-surface-900/50">
              <th className="px-4 py-3 text-xs font-medium text-slate-400 uppercase tracking-wider">
                Indicator
              </th>
              <th className="px-4 py-3 text-xs font-medium text-slate-400 uppercase tracking-wider">
                Category
              </th>
              <th className="px-4 py-3 text-xs font-medium text-slate-400 uppercase tracking-wider">
                Parameters
              </th>
              <th className="px-4 py-3 text-xs font-medium text-slate-400 uppercase tracking-wider">
                Apply To
              </th>
              <th className="px-4 py-3 text-xs font-medium text-slate-400 uppercase tracking-wider">
                Status
              </th>
              <th className="px-4 py-3 text-xs font-medium text-slate-400 uppercase tracking-wider">
                Actions
              </th>
            </tr>
          </thead>
          <tbody>
            {isLoading ? (
              <tr>
                <td colSpan={6} className="px-4 py-12 text-center">
                  <Loader2
                    size={24}
                    className="animate-spin text-accent-400 mx-auto"
                  />
                </td>
              </tr>
            ) : configs && configs.length > 0 ? (
              configs
                .filter((c) => {
                  if (!search) return true;
                  const q = search.toLowerCase();
                  const ind = available?.find((a) => a.name === c.indicator_name);
                  return (
                    c.indicator_name.toLowerCase().includes(q) ||
                    (ind?.display_name ?? "").toLowerCase().includes(q) ||
                    (ind?.category ?? "").toLowerCase().includes(q)
                  );
                })
                .map((c) => (
                  <IndicatorRow
                    key={c.id}
                    config={c}
                    available={available ?? []}
                  />
                ))
            ) : (
              <tr>
                <td
                  colSpan={6}
                  className="px-4 py-12 text-center text-slate-500 text-sm"
                >
                  <Activity size={32} className="mx-auto mb-2 opacity-40" />
                  No indicators configured. Add one to get started.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      {/* Add modal */}
      {showAdd && available && (
        <AddIndicatorForm
          available={available}
          onClose={() => setShowAdd(false)}
        />
      )}
    </div>
  );
}
