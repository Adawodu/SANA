import axios from "axios";
import { toast } from "sonner";

const api = axios.create({
  baseURL: "/api/v1",
  headers: { "Content-Type": "application/json" },
});

// Global error interceptor — surfaces API errors to the user
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (axios.isCancel(error)) {
      return Promise.reject(error);
    }

    if (!error.response) {
      toast.error("Cannot reach the server. Is the API running?");
    } else if (error.response.status >= 500) {
      toast.error("Server error. Please try again later.");
    } else if (error.response.status === 422) {
      // Validation error — extract detail
      const detail = error.response.data?.detail;
      if (Array.isArray(detail)) {
        const msg = detail.map((d: { msg: string }) => d.msg).join("; ");
        toast.error(`Validation error: ${msg}`);
      } else if (typeof detail === "string") {
        toast.error(detail);
      }
    }
    // Let the caller still handle the error
    return Promise.reject(error);
  }
);

// ── Types ───────────────────────────────────────────────────────────

export interface DashboardSummary {
  active_tickers: number;
  total_data_points: number;
  active_data_sources: number;
  active_strategies: number;
  open_signals: number;
  bullish_signals: number;
  bearish_signals: number;
  last_update: string | null;
}

export interface DataSource {
  id: number;
  provider_name: string;
  is_active: boolean;
  config_json: string;
  priority: number;
  created_at: string;
  updated_at: string;
}

export interface DataSourceCreate {
  provider_name: string;
  is_active?: boolean;
  config_json?: string;
  priority?: number;
}

export interface AvailableProvider {
  name: string;
  requires_api_key: boolean;
  config_schema: Record<string, unknown>;
}

export interface Ticker {
  id: number;
  symbol: string;
  name: string;
  sector: string | null;
  exchange: string | null;
  enabled: boolean;
  created_at: string;
}

export interface TickerCreate {
  symbol: string;
  name?: string;
  sector?: string;
  exchange?: string;
}

export interface TickerSearchResult {
  symbol: string;
  name: string;
  sector: string | null;
  exchange: string | null;
}

export interface OHLCVData {
  date: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
}

export interface TickerDataParams {
  period?: string;
  interval?: string;
}

export interface Setting {
  key: string;
  value: string;
  category: string;
  description: string;
  updated_at: string;
}

export interface SettingUpdate {
  value: string;
}

// ── Dashboard ───────────────────────────────────────────────────────

export async function getDashboardSummary(): Promise<DashboardSummary> {
  const { data } = await api.get<DashboardSummary>("/dashboard/summary");
  return data;
}

export async function getRecentSignals(limit: number = 10): Promise<Signal[]> {
  const { data } = await api.get<Signal[]>("/dashboard/recent-signals", {
    params: { limit },
  });
  return data;
}

// ── Data Sources ────────────────────────────────────────────────────

export async function listDataSources(): Promise<DataSource[]> {
  const { data } = await api.get<DataSource[]>("/data-sources");
  return data;
}

export async function createDataSource(
  payload: DataSourceCreate
): Promise<DataSource> {
  const { data } = await api.post<DataSource>("/data-sources", payload);
  return data;
}

export async function updateDataSource(
  id: number,
  payload: Partial<DataSourceCreate>
): Promise<DataSource> {
  const { data } = await api.put<DataSource>(`/data-sources/${id}`, payload);
  return data;
}

export async function deleteDataSource(id: number): Promise<void> {
  await api.delete(`/data-sources/${id}`);
}

export async function getAvailableProviders(): Promise<AvailableProvider[]> {
  const { data } = await api.get<AvailableProvider[]>(
    "/data-sources/available"
  );
  return data;
}

// ── Tickers ─────────────────────────────────────────────────────────

export async function listTickers(): Promise<Ticker[]> {
  const { data } = await api.get<Ticker[]>("/tickers");
  return data;
}

export async function addTicker(payload: TickerCreate): Promise<Ticker> {
  const { data } = await api.post<Ticker>("/tickers", payload);
  return data;
}

export async function removeTicker(id: number): Promise<void> {
  await api.delete(`/tickers/${id}`);
}

export async function searchTickers(q: string): Promise<TickerSearchResult[]> {
  const { data } = await api.get<TickerSearchResult[]>("/tickers/search", {
    params: { q },
  });
  return data;
}

export async function getTickerData(
  id: number,
  params?: TickerDataParams
): Promise<OHLCVData[]> {
  const { data } = await api.get<OHLCVData[]>(`/tickers/${id}/data`, {
    params,
  });
  return data;
}

export async function refreshTickers(): Promise<{ message: string }> {
  const { data } = await api.post<{ message: string }>("/tickers/refresh");
  return data;
}

// ── Settings ────────────────────────────────────────────────────────

export async function listSettings(category?: string): Promise<Setting[]> {
  const { data } = await api.get<Setting[]>("/settings", {
    params: category ? { category } : undefined,
  });
  return data;
}

export async function updateSetting(
  key: string,
  payload: SettingUpdate
): Promise<Setting> {
  const { data } = await api.put<Setting>(`/settings/${key}`, payload);
  return data;
}

// ── Indicators ─────────────────────────────────────────────────────

export interface AvailableIndicator {
  name: string;
  display_name: string;
  category: string;
  description: string;
  params_schema: Record<string, { type: string; default?: number; description?: string }>;
}

export interface IndicatorConfig {
  id: number;
  indicator_name: string;
  params_json: string;
  apply_to: string;
  is_active: boolean;
  created_at: string;
}

export interface IndicatorConfigCreate {
  indicator_name: string;
  params_json?: string;
  apply_to?: string;
  is_active?: boolean;
}

export interface IndicatorConfigUpdate {
  params_json?: string;
  apply_to?: string;
  is_active?: boolean;
}

export interface IndicatorResult {
  date: string;
  values: Record<string, number>;
}

export async function getAvailableIndicators(): Promise<AvailableIndicator[]> {
  const { data } = await api.get<AvailableIndicator[]>("/indicators/available");
  return data;
}

export async function listIndicatorConfigs(activeOnly?: boolean): Promise<IndicatorConfig[]> {
  const { data } = await api.get<IndicatorConfig[]>("/indicators", {
    params: activeOnly ? { active_only: true } : undefined,
  });
  return data;
}

export async function createIndicatorConfig(payload: IndicatorConfigCreate): Promise<IndicatorConfig> {
  const { data } = await api.post<IndicatorConfig>("/indicators", payload);
  return data;
}

export async function updateIndicatorConfig(id: number, payload: IndicatorConfigUpdate): Promise<IndicatorConfig> {
  const { data } = await api.put<IndicatorConfig>(`/indicators/${id}`, payload);
  return data;
}

export async function deleteIndicatorConfig(id: number): Promise<void> {
  await api.delete(`/indicators/${id}`);
}

export async function getIndicatorResults(configId: number, tickerId?: number): Promise<IndicatorResult[]> {
  const { data } = await api.get<IndicatorResult[]>(`/indicators/${configId}/results`, {
    params: tickerId ? { ticker_id: tickerId } : undefined,
  });
  return data;
}

export async function computeIndicators(): Promise<{ computed: Record<string, number> }> {
  const { data } = await api.post<{ computed: Record<string, number> }>("/indicators/compute");
  return data;
}

// ── Strategies ─────────────────────────────────────────────────────

export interface StrategyRule {
  id: number;
  strategy_id: number;
  rule_type: string;
  condition_json: string;
  weight: number;
  order_index: number;
}

export interface Strategy {
  id: number;
  name: string;
  description: string | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
  rules: StrategyRule[];
}

export interface StrategyCreate {
  name: string;
  description?: string;
  is_active?: boolean;
}

export interface StrategyUpdate {
  name?: string;
  description?: string;
  is_active?: boolean;
}

export interface StrategyRuleCreate {
  rule_type: string;
  condition_json: string;
  weight?: number;
  order_index?: number;
}

export interface StrategyRuleUpdate {
  rule_type?: string;
  condition_json?: string;
  weight?: number;
  order_index?: number;
}

export async function listStrategies(activeOnly?: boolean): Promise<Strategy[]> {
  const { data } = await api.get<Strategy[]>("/strategies", {
    params: activeOnly ? { active_only: true } : undefined,
  });
  return data;
}

export async function createStrategy(payload: StrategyCreate): Promise<Strategy> {
  const { data } = await api.post<Strategy>("/strategies", payload);
  return data;
}

export async function getStrategy(id: number): Promise<Strategy> {
  const { data } = await api.get<Strategy>(`/strategies/${id}`);
  return data;
}

export async function updateStrategy(id: number, payload: StrategyUpdate): Promise<Strategy> {
  const { data } = await api.put<Strategy>(`/strategies/${id}`, payload);
  return data;
}

export async function deleteStrategy(id: number): Promise<void> {
  await api.delete(`/strategies/${id}`);
}

export async function addStrategyRule(strategyId: number, payload: StrategyRuleCreate): Promise<StrategyRule> {
  const { data } = await api.post<StrategyRule>(`/strategies/${strategyId}/rules`, payload);
  return data;
}

export async function updateStrategyRule(strategyId: number, ruleId: number, payload: StrategyRuleUpdate): Promise<StrategyRule> {
  const { data } = await api.put<StrategyRule>(`/strategies/${strategyId}/rules/${ruleId}`, payload);
  return data;
}

export async function deleteStrategyRule(strategyId: number, ruleId: number): Promise<void> {
  await api.delete(`/strategies/${strategyId}/rules/${ruleId}`);
}

// ── Signals ────────────────────────────────────────────────────────

export interface Signal {
  id: number;
  ticker_id: number;
  strategy_id: number;
  signal_type: string;
  strength: number;
  details_json: string | null;
  generated_at: string;
  ticker_symbol: string | null;
  strategy_name: string | null;
}

export interface SignalFilters {
  signal_type?: string;
  ticker_id?: number;
  strategy_id?: number;
  limit?: number;
  offset?: number;
}

export interface PaginatedSignals {
  items: Signal[];
  total: number;
  limit: number;
  offset: number;
}

export async function listSignals(filters?: SignalFilters): Promise<PaginatedSignals> {
  const { data } = await api.get<PaginatedSignals>("/signals", { params: filters });
  return data;
}

export async function generateSignals(): Promise<{ generated: number; signals: { ticker_id: number; type: string; strength: number }[] }> {
  const { data } = await api.post("/signals/generate");
  return data;
}
