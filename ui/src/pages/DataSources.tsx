import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import {
  Plus,
  Trash2,
  Edit2,
  Power,
  X,
  Loader2,
} from "lucide-react";
import ConfirmDialog from "../components/ConfirmDialog";
import {
  listDataSources,
  createDataSource,
  updateDataSource,
  deleteDataSource,
  getAvailableProviders,
  type DataSource,
  type DataSourceCreate,
  type AvailableProvider,
} from "../api/client";

function AddDataSourceForm({
  providers,
  onClose,
}: {
  providers: AvailableProvider[];
  onClose: () => void;
}) {
  const queryClient = useQueryClient();
  const [selectedProvider, setSelectedProvider] = useState("");
  const [priority, setPriority] = useState(1);

  const mutation = useMutation({
    mutationFn: createDataSource,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["data-sources"] });
      onClose();
    },
  });

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    const payload: DataSourceCreate = {
      provider_name: selectedProvider,
      priority,
      config_json: "{}",
    };
    mutation.mutate(payload);
  }

  const provider = providers.find((p) => p.name === selectedProvider);

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-sm">
      <div className="bg-surface-800 border border-surface-700 rounded-xl w-full max-w-md p-6 shadow-2xl">
        <div className="flex items-center justify-between mb-5">
          <h3 className="text-lg font-semibold text-white">
            Add Data Source
          </h3>
          <button
            onClick={onClose}
            className="text-slate-400 hover:text-white transition-colors"
          >
            <X size={20} />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          {/* Provider select */}
          <div>
            <label className="block text-sm text-slate-400 mb-1.5">
              Provider
            </label>
            <select
              value={selectedProvider}
              onChange={(e) => setSelectedProvider(e.target.value)}
              className="w-full bg-surface-900 border border-surface-700 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-accent-500"
              required
            >
              <option value="">Select a provider...</option>
              {providers.map((p) => (
                <option key={p.name} value={p.name}>
                  {p.name}
                </option>
              ))}
            </select>
            {provider && (
              <p className="text-xs text-slate-500 mt-1">
                {provider.requires_api_key
                  ? "Requires API key"
                  : "No API key needed"}
              </p>
            )}
          </div>

          {/* Priority */}
          <div>
            <label className="block text-sm text-slate-400 mb-1.5">
              Priority
            </label>
            <input
              type="number"
              min={0}
              max={100}
              value={priority}
              onChange={(e) => setPriority(Number(e.target.value))}
              className="w-full bg-surface-900 border border-surface-700 rounded-lg px-3 py-2 text-sm text-white font-tabular focus:outline-none focus:border-accent-500"
            />
          </div>

          {mutation.isError && (
            <p className="text-sm text-negative">
              Failed to create data source. Please try again.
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
              disabled={!selectedProvider || mutation.isPending}
              className="px-4 py-2 text-sm bg-accent-500 hover:bg-accent-600 text-white rounded-lg disabled:opacity-50 disabled:cursor-not-allowed transition-colors flex items-center gap-2"
            >
              {mutation.isPending && (
                <Loader2 size={14} className="animate-spin" />
              )}
              Add Source
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

function EditDataSourceForm({
  source,
  onClose,
}: {
  source: DataSource;
  onClose: () => void;
}) {
  const queryClient = useQueryClient();
  const [priority, setPriority] = useState(source.priority);
  const [isActive, setIsActive] = useState(source.is_active);

  const mutation = useMutation({
    mutationFn: (payload: Partial<DataSourceCreate>) =>
      updateDataSource(source.id, payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["data-sources"] });
      onClose();
    },
  });

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    mutation.mutate({ priority, is_active: isActive });
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-sm">
      <div className="bg-surface-800 border border-surface-700 rounded-xl w-full max-w-sm p-6 shadow-2xl">
        <div className="flex items-center justify-between mb-5">
          <h3 className="text-lg font-semibold text-white">
            Edit {source.provider_name}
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
            <label className="block text-sm text-slate-400 mb-1.5">
              Priority
            </label>
            <input
              type="number"
              min={0}
              max={100}
              value={priority}
              onChange={(e) => setPriority(Number(e.target.value))}
              className="w-full bg-surface-900 border border-surface-700 rounded-lg px-3 py-2 text-sm text-white font-tabular focus:outline-none focus:border-accent-500"
            />
          </div>
          <div className="flex items-center gap-3">
            <label className="text-sm text-slate-400">Enabled</label>
            <button
              type="button"
              onClick={() => setIsActive(!isActive)}
              className={`relative w-10 h-5 rounded-full transition-colors ${
                isActive ? "bg-positive" : "bg-surface-700"
              }`}
            >
              <div
                className={`absolute top-0.5 w-4 h-4 rounded-full bg-white transition-transform ${
                  isActive ? "left-5" : "left-0.5"
                }`}
              />
            </button>
          </div>

          {mutation.isError && (
            <p className="text-sm text-negative">
              Failed to update data source.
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
              disabled={mutation.isPending}
              className="px-4 py-2 text-sm bg-accent-500 hover:bg-accent-600 text-white rounded-lg disabled:opacity-50 transition-colors flex items-center gap-2"
            >
              {mutation.isPending && (
                <Loader2 size={14} className="animate-spin" />
              )}
              Save
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

function DataSourceRow({ source }: { source: DataSource }) {
  const queryClient = useQueryClient();
  const [deleteTarget, setDeleteTarget] = useState<DataSource | null>(null);
  const [showEdit, setShowEdit] = useState(false);

  const toggleMutation = useMutation({
    mutationFn: () =>
      updateDataSource(source.id, { is_active: !source.is_active }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["data-sources"] });
    },
  });

  const deleteMutation = useMutation({
    mutationFn: () => deleteDataSource(source.id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["data-sources"] });
    },
  });

  return (
    <>
      <tr className="border-b border-surface-700/50 hover:bg-surface-700/20 transition-colors">
        <td className="px-4 py-3">
          <span className="font-medium text-white">{source.provider_name}</span>
        </td>
        <td className="px-4 py-3">
          <button
            onClick={() => toggleMutation.mutate()}
            disabled={toggleMutation.isPending}
            className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium transition-colors ${
              source.is_active
                ? "bg-positive/15 text-positive hover:bg-positive/25"
                : "bg-surface-700 text-slate-400 hover:bg-surface-600"
            }`}
          >
            <Power size={12} />
            {source.is_active ? "Active" : "Disabled"}
          </button>
        </td>
        <td className="px-4 py-3 font-tabular text-sm text-slate-300">
          {source.priority}
        </td>
        <td className="px-4 py-3 text-xs text-slate-500 font-tabular">
          {new Date(source.updated_at).toLocaleDateString()}
        </td>
        <td className="px-4 py-3">
          <div className="flex items-center gap-1">
            <button
              onClick={() => setShowEdit(true)}
              className="p-1.5 rounded-lg text-slate-400 hover:text-accent-400 hover:bg-surface-700 transition-colors"
              title="Edit"
            >
              <Edit2 size={14} />
            </button>
            <button
              onClick={() => setDeleteTarget(source)}
              disabled={deleteMutation.isPending}
              className="p-1.5 rounded-lg text-slate-400 hover:text-negative hover:bg-surface-700 transition-colors"
              title="Delete"
            >
              <Trash2 size={14} />
            </button>
          </div>
        </td>
      </tr>
      <ConfirmDialog
        open={deleteTarget !== null}
        title="Delete Data Source"
        message="Delete this data source?"
        confirmLabel="Delete"
        variant="danger"
        onConfirm={() => {
          deleteMutation.mutate();
          setDeleteTarget(null);
        }}
        onCancel={() => setDeleteTarget(null)}
      />
      {showEdit && (
        <EditDataSourceForm
          source={source}
          onClose={() => setShowEdit(false)}
        />
      )}
    </>
  );
}

export default function DataSources() {
  const [showAdd, setShowAdd] = useState(false);

  const { data: sources, isLoading } = useQuery({
    queryKey: ["data-sources"],
    queryFn: listDataSources,
  });

  const { data: providers } = useQuery({
    queryKey: ["available-providers"],
    queryFn: getAvailableProviders,
    enabled: showAdd,
  });

  return (
    <div>
      {/* Header */}
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-semibold text-white">Data Sources</h1>
          <p className="text-sm text-slate-400 mt-1">
            Manage market data providers
          </p>
        </div>
        <button
          onClick={() => setShowAdd(true)}
          className="flex items-center gap-2 px-4 py-2 bg-accent-500 hover:bg-accent-600 text-white text-sm rounded-lg transition-colors"
        >
          <Plus size={16} />
          Add Data Source
        </button>
      </div>

      {/* Table */}
      <div className="bg-surface-800 border border-surface-700 rounded-xl overflow-hidden">
        <table className="w-full text-left">
          <thead>
            <tr className="border-b border-surface-700 bg-surface-900/50">
              <th className="px-4 py-3 text-xs font-medium text-slate-400 uppercase tracking-wider">
                Provider
              </th>
              <th className="px-4 py-3 text-xs font-medium text-slate-400 uppercase tracking-wider">
                Status
              </th>
              <th className="px-4 py-3 text-xs font-medium text-slate-400 uppercase tracking-wider">
                Priority
              </th>
              <th className="px-4 py-3 text-xs font-medium text-slate-400 uppercase tracking-wider">
                Updated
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
            ) : sources && sources.length > 0 ? (
              sources.map((s) => <DataSourceRow key={s.id} source={s} />)
            ) : (
              <tr>
                <td
                  colSpan={5}
                  className="px-4 py-12 text-center text-slate-500 text-sm"
                >
                  No data sources configured. Add one to get started.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      {/* Add modal */}
      {showAdd && providers && (
        <AddDataSourceForm
          providers={providers}
          onClose={() => setShowAdd(false)}
        />
      )}
    </div>
  );
}
