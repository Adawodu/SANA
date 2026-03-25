import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { Save, Loader2, Check } from "lucide-react";
import { listSettings, updateSetting, type Setting } from "../api/client";

const CATEGORY_LABELS: Record<string, string> = {
  risk: "Risk Management",
  scoring: "Scoring Engine",
  general: "General",
};

const CATEGORY_ORDER = ["general", "risk", "scoring"];

function SettingRow({ setting }: { setting: Setting }) {
  const queryClient = useQueryClient();
  const [value, setValue] = useState(setting.value);
  const [saved, setSaved] = useState(false);
  const isDirty = value !== setting.value;

  const mutation = useMutation({
    mutationFn: () => updateSetting(setting.key, { value }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["settings"] });
      setSaved(true);
      setTimeout(() => setSaved(false), 2000);
    },
  });

  function handleSave(e: React.FormEvent) {
    e.preventDefault();
    mutation.mutate();
  }

  return (
    <form
      onSubmit={handleSave}
      className="flex items-start gap-4 py-4 border-b border-surface-700/50 last:border-b-0"
    >
      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-2">
          <span className="font-tabular text-sm font-medium text-white">
            {setting.key}
          </span>
        </div>
        {setting.description && (
          <p className="text-xs text-slate-500 mt-0.5">
            {setting.description}
          </p>
        )}
      </div>
      <div className="flex items-center gap-2 shrink-0">
        <input
          type="text"
          value={value}
          onChange={(e) => setValue(e.target.value)}
          className="w-48 bg-surface-900 border border-surface-700 rounded-lg px-3 py-1.5 text-sm text-white font-tabular focus:outline-none focus:border-accent-500"
        />
        <button
          type="submit"
          disabled={!isDirty || mutation.isPending}
          className={`p-2 rounded-lg transition-colors ${
            saved
              ? "text-positive bg-positive/10"
              : isDirty
              ? "text-accent-400 hover:bg-accent-500/15"
              : "text-surface-600 cursor-not-allowed"
          }`}
          title="Save"
        >
          {mutation.isPending ? (
            <Loader2 size={16} className="animate-spin" />
          ) : saved ? (
            <Check size={16} />
          ) : (
            <Save size={16} />
          )}
        </button>
      </div>
    </form>
  );
}

export default function SettingsPage() {
  const { data: settings, isLoading } = useQuery({
    queryKey: ["settings"],
    queryFn: () => listSettings(),
  });

  // Group settings by category
  const grouped = (settings ?? []).reduce<Record<string, Setting[]>>(
    (acc, s) => {
      const cat = s.category || "general";
      if (!acc[cat]) acc[cat] = [];
      acc[cat].push(s);
      return acc;
    },
    {}
  );

  const sortedCategories = Object.keys(grouped).sort((a, b) => {
    const ai = CATEGORY_ORDER.indexOf(a);
    const bi = CATEGORY_ORDER.indexOf(b);
    return (ai === -1 ? 999 : ai) - (bi === -1 ? 999 : bi);
  });

  return (
    <div>
      {/* Header */}
      <div className="mb-6">
        <h1 className="text-2xl font-semibold text-white">Settings</h1>
        <p className="text-sm text-slate-400 mt-1">
          Configure system parameters
        </p>
      </div>

      {isLoading ? (
        <div className="flex justify-center py-16">
          <Loader2 size={28} className="animate-spin text-accent-400" />
        </div>
      ) : sortedCategories.length > 0 ? (
        <div className="space-y-6">
          {sortedCategories.map((category) => (
            <div
              key={category}
              className="bg-surface-800 border border-surface-700 rounded-xl overflow-hidden"
            >
              <div className="px-5 py-3 bg-surface-900/50 border-b border-surface-700">
                <h2 className="text-sm font-medium text-slate-300 uppercase tracking-wider">
                  {CATEGORY_LABELS[category] ?? category}
                </h2>
              </div>
              <div className="px-5">
                {grouped[category].map((s) => (
                  <SettingRow key={s.key} setting={s} />
                ))}
              </div>
            </div>
          ))}
        </div>
      ) : (
        <div className="bg-surface-800 border border-surface-700 rounded-xl p-12 text-center text-slate-500 text-sm">
          No settings found.
        </div>
      )}
    </div>
  );
}
