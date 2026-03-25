import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import {
  Plus,
  Trash2,
  Power,
  X,
  Loader2,
  Target,
  ChevronDown,
  ChevronRight,
  Edit2,
  Check,
} from "lucide-react";
import ConfirmDialog from "../components/ConfirmDialog";
import {
  listStrategies,
  createStrategy,
  updateStrategy,
  deleteStrategy,
  addStrategyRule,
  deleteStrategyRule,
  listIndicatorConfigs,
  type Strategy,
  type StrategyRule,
  type IndicatorConfig,
} from "../api/client";

// ── Create Strategy Modal ──────────────────────────────────────────

function CreateStrategyForm({ onClose }: { onClose: () => void }) {
  const queryClient = useQueryClient();
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");

  const mutation = useMutation({
    mutationFn: createStrategy,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["strategies"] });
      onClose();
    },
  });

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    mutation.mutate({ name, description: description || undefined });
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-sm">
      <div className="bg-surface-800 border border-surface-700 rounded-xl w-full max-w-md p-6 shadow-2xl">
        <div className="flex items-center justify-between mb-5">
          <h3 className="text-lg font-semibold text-white">
            Create Strategy
          </h3>
          <button
            onClick={onClose}
            className="text-slate-400 hover:text-white transition-colors"
          >
            <X size={20} />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-sm text-slate-400 mb-1.5">Name</label>
            <input
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="e.g. RSI Oversold Bounce"
              required
              className="w-full bg-surface-900 border border-surface-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-accent-500"
            />
          </div>
          <div>
            <label className="block text-sm text-slate-400 mb-1.5">
              Description
            </label>
            <textarea
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              rows={3}
              placeholder="Describe the strategy logic..."
              className="w-full bg-surface-900 border border-surface-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-accent-500 resize-none"
            />
          </div>

          {mutation.isError && (
            <p className="text-sm text-negative">
              Failed to create strategy. Please try again.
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
              disabled={!name || mutation.isPending}
              className="px-4 py-2 text-sm bg-accent-500 hover:bg-accent-600 text-white rounded-lg disabled:opacity-50 disabled:cursor-not-allowed transition-colors flex items-center gap-2"
            >
              {mutation.isPending && (
                <Loader2 size={14} className="animate-spin" />
              )}
              Create
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

// ── Add Rule Modal ─────────────────────────────────────────────────

function AddRuleForm({
  strategyId,
  indicatorConfigs,
  onClose,
}: {
  strategyId: number;
  indicatorConfigs: IndicatorConfig[];
  onClose: () => void;
}) {
  const queryClient = useQueryClient();
  const [ruleType, setRuleType] = useState("entry_long");
  const [configId, setConfigId] = useState("");
  const [field, setField] = useState("");
  const [operator, setOperator] = useState("gt");
  const [value, setValue] = useState("");
  const [weight, setWeight] = useState("1");

  const mutation = useMutation({
    mutationFn: (payload: { rule_type: string; condition_json: string; weight: number }) =>
      addStrategyRule(strategyId, payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["strategies"] });
      onClose();
    },
  });

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    const condition = {
      indicator_config_id: configId,
      field,
      operator,
      value: Number(value),
    };
    mutation.mutate({
      rule_type: ruleType,
      condition_json: JSON.stringify(condition),
      weight: Number(weight),
    });
  }

  const operators = [
    { value: "gt", label: "> greater than" },
    { value: "gte", label: ">= greater or equal" },
    { value: "lt", label: "< less than" },
    { value: "lte", label: "<= less or equal" },
    { value: "eq", label: "= equal" },
    { value: "neq", label: "!= not equal" },
  ];

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-sm">
      <div className="bg-surface-800 border border-surface-700 rounded-xl w-full max-w-lg p-6 shadow-2xl">
        <div className="flex items-center justify-between mb-5">
          <h3 className="text-lg font-semibold text-white">Add Rule</h3>
          <button
            onClick={onClose}
            className="text-slate-400 hover:text-white transition-colors"
          >
            <X size={20} />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          {/* Rule type */}
          <div>
            <label className="block text-sm text-slate-400 mb-1.5">
              Rule Type
            </label>
            <select
              value={ruleType}
              onChange={(e) => setRuleType(e.target.value)}
              className="w-full bg-surface-900 border border-surface-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-accent-500"
            >
              <option value="entry_long">Entry Long (Buy)</option>
              <option value="exit_long">Exit Long (Sell)</option>
              <option value="entry_short">Entry Short</option>
              <option value="exit_short">Exit Short</option>
            </select>
          </div>

          {/* Indicator config */}
          <div>
            <label className="block text-sm text-slate-400 mb-1.5">
              Indicator
            </label>
            <select
              value={configId}
              onChange={(e) => setConfigId(e.target.value)}
              required
              className="w-full bg-surface-900 border border-surface-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-accent-500"
            >
              <option value="">Select indicator...</option>
              {indicatorConfigs.map((c) => (
                <option key={c.id} value={String(c.id)}>
                  {c.indicator_name} (#{c.id})
                </option>
              ))}
            </select>
          </div>

          {/* Field */}
          <div>
            <label className="block text-sm text-slate-400 mb-1.5">
              Field
              <span className="text-xs text-slate-500 ml-1">
                — output key from the indicator (e.g. rsi, sma, upper_band)
              </span>
            </label>
            <input
              type="text"
              value={field}
              onChange={(e) => setField(e.target.value)}
              required
              placeholder="e.g. rsi"
              className="w-full bg-surface-900 border border-surface-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-accent-500"
            />
          </div>

          {/* Operator & Value row */}
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-sm text-slate-400 mb-1.5">
                Operator
              </label>
              <select
                value={operator}
                onChange={(e) => setOperator(e.target.value)}
                className="w-full bg-surface-900 border border-surface-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-accent-500"
              >
                {operators.map((op) => (
                  <option key={op.value} value={op.value}>
                    {op.label}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-sm text-slate-400 mb-1.5">
                Value
              </label>
              <input
                type="number"
                step="any"
                value={value}
                onChange={(e) => setValue(e.target.value)}
                required
                placeholder="e.g. 30"
                className="w-full bg-surface-900 border border-surface-700 rounded-lg px-3 py-2 text-sm text-white font-tabular focus:outline-none focus:border-accent-500"
              />
            </div>
          </div>

          {/* Weight */}
          <div>
            <label className="block text-sm text-slate-400 mb-1.5">
              Weight
              <span className="text-xs text-slate-500 ml-1">
                — relative importance of this rule
              </span>
            </label>
            <input
              type="number"
              step="0.1"
              min="0.1"
              value={weight}
              onChange={(e) => setWeight(e.target.value)}
              className="w-full bg-surface-900 border border-surface-700 rounded-lg px-3 py-2 text-sm text-white font-tabular focus:outline-none focus:border-accent-500"
            />
          </div>

          {mutation.isError && (
            <p className="text-sm text-negative">
              Failed to add rule. Please try again.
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
              disabled={!configId || !field || !value || mutation.isPending}
              className="px-4 py-2 text-sm bg-accent-500 hover:bg-accent-600 text-white rounded-lg disabled:opacity-50 disabled:cursor-not-allowed transition-colors flex items-center gap-2"
            >
              {mutation.isPending && (
                <Loader2 size={14} className="animate-spin" />
              )}
              Add Rule
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

// ── Rule Type Badge ────────────────────────────────────────────────

const RULE_TYPE_STYLES: Record<string, string> = {
  entry_long: "bg-positive/15 text-positive",
  exit_long: "bg-negative/15 text-negative",
  entry_short: "bg-amber-500/15 text-amber-400",
  exit_short: "bg-purple-500/15 text-purple-400",
};

const RULE_TYPE_LABELS: Record<string, string> = {
  entry_long: "Buy",
  exit_long: "Sell",
  entry_short: "Short",
  exit_short: "Cover",
};

const OPERATOR_SYMBOLS: Record<string, string> = {
  gt: ">",
  gte: ">=",
  lt: "<",
  lte: "<=",
  eq: "=",
  neq: "!=",
};

function RuleRow({
  rule,
  strategyId,
  indicatorConfigs,
}: {
  rule: StrategyRule;
  strategyId: number;
  indicatorConfigs: IndicatorConfig[];
}) {
  const queryClient = useQueryClient();

  const deleteMutation = useMutation({
    mutationFn: () => deleteStrategyRule(strategyId, rule.id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["strategies"] });
    },
  });

  let condition: Record<string, unknown> = {};
  try { condition = JSON.parse(rule.condition_json); } catch { /* use empty */ }
  const config = indicatorConfigs.find(
    (c) => String(c.id) === String(condition.indicator_config_id)
  );

  return (
    <div className="flex items-center justify-between px-4 py-2 bg-surface-900/50 rounded-lg">
      <div className="flex items-center gap-3">
        <span
          className={`inline-block px-2 py-0.5 rounded text-xs font-medium ${
            RULE_TYPE_STYLES[rule.rule_type] ?? "bg-slate-500/15 text-slate-400"
          }`}
        >
          {RULE_TYPE_LABELS[rule.rule_type] ?? rule.rule_type}
        </span>
        <span className="text-sm text-slate-300">
          <span className="text-accent-400">
            {config?.indicator_name ?? `#${condition.indicator_config_id}`}
          </span>
          {" "}
          <span className="text-slate-500">.</span>
          {condition.field}{" "}
          <span className="text-white font-medium">
            {OPERATOR_SYMBOLS[condition.operator] ?? condition.operator}
          </span>{" "}
          <span className="font-tabular text-white">{condition.value}</span>
        </span>
        <span className="text-xs text-slate-500">
          w={rule.weight}
        </span>
      </div>
      <button
        onClick={() => deleteMutation.mutate()}
        disabled={deleteMutation.isPending}
        className="p-1 rounded text-slate-500 hover:text-negative transition-colors"
      >
        <Trash2 size={13} />
      </button>
    </div>
  );
}

// ── Strategy Card ──────────────────────────────────────────────────

function StrategyCard({
  strategy,
  indicatorConfigs,
}: {
  strategy: Strategy;
  indicatorConfigs: IndicatorConfig[];
}) {
  const queryClient = useQueryClient();
  const [expanded, setExpanded] = useState(false);
  const [showAddRule, setShowAddRule] = useState(false);
  const [deleteTarget, setDeleteTarget] = useState<Strategy | null>(null);
  const [editing, setEditing] = useState(false);
  const [editName, setEditName] = useState(strategy.name);
  const [editDesc, setEditDesc] = useState(strategy.description ?? "");

  const toggleMutation = useMutation({
    mutationFn: () =>
      updateStrategy(strategy.id, { is_active: !strategy.is_active }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["strategies"] });
    },
  });

  const deleteMutation = useMutation({
    mutationFn: () => deleteStrategy(strategy.id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["strategies"] });
    },
  });

  const editMutation = useMutation({
    mutationFn: () =>
      updateStrategy(strategy.id, {
        name: editName,
        description: editDesc || undefined,
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["strategies"] });
      setEditing(false);
    },
  });

  return (
    <div className="bg-surface-800 border border-surface-700 rounded-xl overflow-hidden">
      {/* Header */}
      <div
        className="flex items-center justify-between px-5 py-4 cursor-pointer hover:bg-surface-700/20 transition-colors"
        onClick={() => !editing && setExpanded(!expanded)}
      >
        <div className="flex items-center gap-3">
          {expanded ? (
            <ChevronDown size={16} className="text-slate-400" />
          ) : (
            <ChevronRight size={16} className="text-slate-400" />
          )}
          {editing ? (
            <div className="flex items-center gap-2" onClick={(e) => e.stopPropagation()}>
              <div>
                <input
                  type="text"
                  value={editName}
                  onChange={(e) => setEditName(e.target.value)}
                  className="bg-surface-900 border border-surface-700 rounded px-2 py-1 text-sm text-white focus:outline-none focus:border-accent-500"
                  autoFocus
                />
                <input
                  type="text"
                  value={editDesc}
                  onChange={(e) => setEditDesc(e.target.value)}
                  placeholder="Description (optional)"
                  className="bg-surface-900 border border-surface-700 rounded px-2 py-1 text-xs text-slate-300 mt-1 w-full focus:outline-none focus:border-accent-500"
                />
              </div>
              <button
                onClick={() => editMutation.mutate()}
                disabled={!editName || editMutation.isPending}
                className="p-1.5 rounded-lg text-positive hover:bg-surface-700 transition-colors disabled:opacity-50"
              >
                <Check size={14} />
              </button>
              <button
                onClick={() => setEditing(false)}
                className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-surface-700 transition-colors"
              >
                <X size={14} />
              </button>
            </div>
          ) : (
            <div>
              <h3 className="text-sm font-semibold text-white">
                {strategy.name}
              </h3>
              {strategy.description && (
                <p className="text-xs text-slate-500 mt-0.5">
                  {strategy.description}
                </p>
              )}
            </div>
          )}
        </div>

        <div className="flex items-center gap-3">
          <span className="text-xs text-slate-500 font-tabular">
            {strategy.rules.length} rule{strategy.rules.length !== 1 && "s"}
          </span>
          <button
            onClick={(e) => {
              e.stopPropagation();
              setEditName(strategy.name);
              setEditDesc(strategy.description ?? "");
              setEditing(true);
            }}
            className="p-1.5 rounded-lg text-slate-400 hover:text-accent-400 hover:bg-surface-700 transition-colors"
          >
            <Edit2 size={14} />
          </button>
          <button
            onClick={(e) => {
              e.stopPropagation();
              toggleMutation.mutate();
            }}
            disabled={toggleMutation.isPending}
            className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium transition-colors ${
              strategy.is_active
                ? "bg-positive/15 text-positive hover:bg-positive/25"
                : "bg-surface-700 text-slate-400 hover:bg-surface-600"
            }`}
          >
            <Power size={12} />
            {strategy.is_active ? "Active" : "Disabled"}
          </button>
          <button
            onClick={(e) => {
              e.stopPropagation();
              setDeleteTarget(strategy);
            }}
            disabled={deleteMutation.isPending}
            className="p-1.5 rounded-lg text-slate-400 hover:text-negative hover:bg-surface-700 transition-colors"
          >
            <Trash2 size={14} />
          </button>
        </div>
      </div>

      {/* Rules */}
      {expanded && (
        <div className="px-5 pb-4 border-t border-surface-700/50 pt-3">
          <div className="flex items-center justify-between mb-3">
            <span className="text-xs font-medium text-slate-400 uppercase tracking-wider">
              Rules
            </span>
            <button
              onClick={() => setShowAddRule(true)}
              className="flex items-center gap-1.5 text-xs text-accent-400 hover:text-accent-300 transition-colors"
            >
              <Plus size={13} />
              Add Rule
            </button>
          </div>

          {strategy.rules.length > 0 ? (
            <div className="space-y-2">
              {strategy.rules.map((rule) => (
                <RuleRow
                  key={rule.id}
                  rule={rule}
                  strategyId={strategy.id}
                  indicatorConfigs={indicatorConfigs}
                />
              ))}
            </div>
          ) : (
            <p className="text-sm text-slate-500 text-center py-4">
              No rules yet. Add a rule to define entry/exit conditions.
            </p>
          )}
        </div>
      )}

      {showAddRule && (
        <AddRuleForm
          strategyId={strategy.id}
          indicatorConfigs={indicatorConfigs}
          onClose={() => setShowAddRule(false)}
        />
      )}

      <ConfirmDialog
        open={deleteTarget !== null}
        title="Delete Strategy"
        message={`Delete strategy "${strategy.name}"?`}
        confirmLabel="Delete"
        variant="danger"
        onConfirm={() => {
          deleteMutation.mutate();
          setDeleteTarget(null);
        }}
        onCancel={() => setDeleteTarget(null)}
      />
    </div>
  );
}

// ── Main Page ──────────────────────────────────────────────────────

export default function Strategies() {
  const [showCreate, setShowCreate] = useState(false);

  const { data: strategies, isLoading } = useQuery({
    queryKey: ["strategies"],
    queryFn: () => listStrategies(),
  });

  const { data: indicatorConfigs } = useQuery({
    queryKey: ["indicator-configs"],
    queryFn: () => listIndicatorConfigs(),
  });

  return (
    <div>
      {/* Header */}
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-semibold text-white">Strategies</h1>
          <p className="text-sm text-slate-400 mt-1">
            Define trading strategies with entry and exit rules
          </p>
        </div>
        <button
          onClick={() => setShowCreate(true)}
          className="flex items-center gap-2 px-4 py-2 bg-accent-500 hover:bg-accent-600 text-white text-sm rounded-lg transition-colors"
        >
          <Plus size={16} />
          New Strategy
        </button>
      </div>

      {/* Strategy list */}
      {isLoading ? (
        <div className="flex items-center justify-center py-16">
          <Loader2 size={24} className="animate-spin text-accent-400" />
        </div>
      ) : strategies && strategies.length > 0 ? (
        <div className="space-y-3">
          {strategies.map((s) => (
            <StrategyCard
              key={s.id}
              strategy={s}
              indicatorConfigs={indicatorConfigs ?? []}
            />
          ))}
        </div>
      ) : (
        <div className="bg-surface-800 border border-surface-700 rounded-xl px-4 py-16 text-center">
          <Target size={36} className="mx-auto mb-3 text-slate-600" />
          <p className="text-slate-500 text-sm">
            No strategies yet. Create one to define your trading logic.
          </p>
        </div>
      )}

      {/* Create modal */}
      {showCreate && (
        <CreateStrategyForm onClose={() => setShowCreate(false)} />
      )}
    </div>
  );
}
