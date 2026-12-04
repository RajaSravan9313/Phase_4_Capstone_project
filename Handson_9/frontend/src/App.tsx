import { useEffect, useState, type FormEvent } from "react";
import {
  Activity,
  Check,
  Circle,
  Plus,
  RefreshCw,
  LogOut,
  Server,
  SlidersHorizontal,
  Wifi,
  WifiOff,
  Search,
  X,
  type LucideIcon,
} from "lucide-react";
import { useAuth } from "./AuthContext";
import { LoginPage } from "./LoginPage";
import type { ApiRequest } from "./api";

type Device = {
  id: string;
  name: string;
  device_type: string;
  ip_address: string | null;
  status: string;
};

type DeviceSummary = {
  total_devices: number;
  online_count: number;
  offline_count: number;
  device_types: string[];
};

type DeviceTypeAnalytics = {
  device_type: string;
  total_devices: number;
  online_count: number;
  offline_count: number;
};

type DeviceAlertAnalytics = {
  device_id: string;
  device_name: string;
  device_type: string;
  status: string;
  alert_count: number;
};

type LatestAlertAnalytics = {
  id: number;
  device_id: string;
  device_name: string;
  message: string;
  timestamp: string;
};

type DeviceAnalytics = {
  total_devices: number;
  online_devices: number;
  offline_devices: number;
  devices_needing_attention: number;
  devices_by_type: DeviceTypeAnalytics[];
  total_alerts: number;
  alerts_on_offline_devices: number;
  alerts_per_device: DeviceAlertAnalytics[];
  repeated_alert_devices: DeviceAlertAnalytics[];
  latest_alerts: LatestAlertAnalytics[];
};

type DeviceFilters = {
  search: string;
  status: string;
  deviceType: string;
};

const DEVICE_TYPES = ["router", "switch", "server"] as const;

function isDevice(value: unknown): value is Device {
  if (typeof value !== "object" || value === null) return false;
  const record = value as Record<string, unknown>;
  return (
    typeof record.id === "string" &&
    typeof record.name === "string" &&
    typeof record.device_type === "string" &&
    (record.ip_address === null || typeof record.ip_address === "string") &&
    typeof record.status === "string"
  );
}

function isDeviceSummary(value: unknown): value is DeviceSummary {
  if (typeof value !== "object" || value === null) return false;
  const record = value as Record<string, unknown>;
  return (
    typeof record.total_devices === "number" &&
    typeof record.online_count === "number" &&
    typeof record.offline_count === "number" &&
    Array.isArray(record.device_types)
  );
}

function isDeviceTypeAnalytics(value: unknown): value is DeviceTypeAnalytics {
  if (typeof value !== "object" || value === null) return false;
  const record = value as Record<string, unknown>;
  return (
    typeof record.device_type === "string" &&
    typeof record.total_devices === "number" &&
    typeof record.online_count === "number" &&
    typeof record.offline_count === "number"
  );
}

function isDeviceAlertAnalytics(value: unknown): value is DeviceAlertAnalytics {
  if (typeof value !== "object" || value === null) return false;
  const record = value as Record<string, unknown>;
  return (
    typeof record.device_id === "string" &&
    typeof record.device_name === "string" &&
    typeof record.device_type === "string" &&
    typeof record.status === "string" &&
    typeof record.alert_count === "number"
  );
}

function isLatestAlertAnalytics(value: unknown): value is LatestAlertAnalytics {
  if (typeof value !== "object" || value === null) return false;
  const record = value as Record<string, unknown>;
  return (
    typeof record.id === "number" &&
    typeof record.device_id === "string" &&
    typeof record.device_name === "string" &&
    typeof record.message === "string" &&
    typeof record.timestamp === "string"
  );
}

function isDeviceAnalytics(value: unknown): value is DeviceAnalytics {
  if (typeof value !== "object" || value === null) return false;
  const record = value as Record<string, unknown>;
  return (
    typeof record.total_devices === "number" &&
    typeof record.online_devices === "number" &&
    typeof record.offline_devices === "number" &&
    typeof record.devices_needing_attention === "number" &&
    Array.isArray(record.devices_by_type) && record.devices_by_type.every(isDeviceTypeAnalytics) &&
    typeof record.total_alerts === "number" &&
    typeof record.alerts_on_offline_devices === "number" &&
    Array.isArray(record.alerts_per_device) && record.alerts_per_device.every(isDeviceAlertAnalytics) &&
    Array.isArray(record.repeated_alert_devices) && record.repeated_alert_devices.every(isDeviceAlertAnalytics) &&
    Array.isArray(record.latest_alerts) && record.latest_alerts.every(isLatestAlertAnalytics)
  );
}

async function fetchDevices(request: ApiRequest, signal: AbortSignal, filters: DeviceFilters): Promise<Device[]> {
  const params = new URLSearchParams();
  if (filters.search.trim()) params.set("search", filters.search.trim());
  if (filters.status) params.set("status", filters.status);
  if (filters.deviceType) params.set("device_type", filters.deviceType);
  const query = params.toString();
  const response = await request(`/devices${query ? `?${query}` : ""}`, { signal });

  const payload: unknown = await response.json();
  if (!Array.isArray(payload) || !payload.every(isDevice)) {
    throw new Error("The device API returned data in an unexpected format.");
  }
  return payload;
}

async function fetchSummary(request: ApiRequest, signal: AbortSignal): Promise<DeviceSummary> {
  const response = await request("/devices/summary", { signal });
  const payload: unknown = await response.json();
  if (!isDeviceSummary(payload)) {
    throw new Error("The summary API returned data in an unexpected format.");
  }
  return payload;
}

async function fetchAnalytics(request: ApiRequest, signal: AbortSignal): Promise<DeviceAnalytics> {
  const response = await request("/analytics/devices", { signal });
  const payload: unknown = await response.json();
  if (!isDeviceAnalytics(payload)) {
    throw new Error("The analytics API returned data in an unexpected format.");
  }
  return payload;
}

function formatAlertTimestamp(timestamp: string): string {
  const date = new Date(timestamp);
  return Number.isNaN(date.getTime())
    ? timestamp
    : new Intl.DateTimeFormat(undefined, { dateStyle: "medium", timeStyle: "short" }).format(date);
}

type DeviceFormProps = {
  onClose: () => void;
  onCreated: () => void;
};

function DeviceForm({ onClose, onCreated }: DeviceFormProps) {
  const { request } = useAuth();
  const [name, setName] = useState("");
  const [deviceType, setDeviceType] = useState<(typeof DEVICE_TYPES)[number]>("router");
  const [ipAddress, setIpAddress] = useState("");
  const [status, setStatus] = useState("online");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function submitDevice(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSubmitting(true);
    setError(null);
    try {
      const response = await request("/devices", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name: name.trim(),
          device_type: deviceType,
          status,
          ip_address: ipAddress.trim() || null,
        }),
      });
      const created: unknown = await response.json();
      if (!isDevice(created)) throw new Error("The API returned an unexpected device response.");
      onCreated();
      onClose();
    } catch (reason: unknown) {
      setError(reason instanceof Error ? reason.message : "Unable to register this device.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="dialog-backdrop" onMouseDown={(event) => {
      if (event.target === event.currentTarget && !submitting) onClose();
    }}>
      <section className="device-dialog" role="dialog" aria-modal="true" aria-labelledby="device-form-title">
        <div className="device-dialog__heading">
          <div>
            <p className="eyebrow">INVENTORY ACTION</p>
            <h2 id="device-form-title">Add device</h2>
          </div>
          <button className="icon-button" type="button" onClick={onClose} disabled={submitting} aria-label="Close form" title="Close">
            <X size={17} />
          </button>
        </div>
        <form className="device-form" onSubmit={submitDevice}>
          <label className="form-field">
            <span>Device name <b aria-hidden="true">*</b></span>
            <input autoFocus required maxLength={100} value={name} onChange={(event) => setName(event.target.value)} placeholder="Chennai-Edge-Router" />
          </label>
          <div className="form-row">
            <label className="form-field">
              <span>Device type <b aria-hidden="true">*</b></span>
              <select required value={deviceType} onChange={(event) => setDeviceType(event.target.value as (typeof DEVICE_TYPES)[number])}>
                {DEVICE_TYPES.map((type) => <option key={type} value={type}>{type[0].toUpperCase() + type.slice(1)}</option>)}
              </select>
            </label>
            <label className="form-field">
              <span>Initial status</span>
              <select value={status} onChange={(event) => setStatus(event.target.value)}>
                <option value="online">Online</option>
                <option value="offline">Offline</option>
              </select>
            </label>
          </div>
          <label className="form-field">
            <span>IP address <small>Optional</small></span>
            <input maxLength={45} value={ipAddress} onChange={(event) => setIpAddress(event.target.value)} placeholder="192.168.80.10" />
          </label>
          {error && <p className="form-error" role="alert">{error}</p>}
          <div className="device-form__actions">
            <button className="button button--quiet" type="button" onClick={onClose} disabled={submitting}>Cancel</button>
            <button className="button button--primary" type="submit" disabled={submitting}>
              <Plus size={15} /> {submitting ? "Registering…" : "Register device"}
            </button>
          </div>
        </form>
      </section>
    </div>
  );
}

type MetricProps = {
  label: string;
  value: number | null;
  detail: string;
  icon: LucideIcon;
  tone: "total" | "online" | "offline";
};

function Metric({ label, value, detail, icon: Icon, tone }: MetricProps) {
  return (
    <article className={`metric metric--${tone}`}>
      <div className="metric__topline">
        <span className="metric__label">{label}</span>
        <span className="metric__icon" aria-hidden="true">
          <Icon size={19} strokeWidth={1.8} />
        </span>
      </div>
      {value === null ? (
        <span className="skeleton skeleton--number" aria-hidden="true" />
      ) : (
        <strong className="metric__value">{value}</strong>
      )}
      <span className="metric__detail">{detail}</span>
    </article>
  );
}

function Dashboard() {
  const { user, logout, request } = useAuth();
  const [devices, setDevices] = useState<Device[] | null>(null);
  const [summary, setSummary] = useState<DeviceSummary | null>(null);
  const [analytics, setAnalytics] = useState<DeviceAnalytics | null>(null);
  const [analyticsError, setAnalyticsError] = useState<string | null>(null);
  const [analyticsLoading, setAnalyticsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [summaryError, setSummaryError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [summaryLoading, setSummaryLoading] = useState(true);
  const [reloadKey, setReloadKey] = useState(0);
  const [lastUpdated, setLastUpdated] = useState<Date | null>(null);
  const [filters, setFilters] = useState<DeviceFilters>({ search: "", status: "", deviceType: "" });
  const [debouncedSearch, setDebouncedSearch] = useState("");
  const [showDeviceForm, setShowDeviceForm] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const [statusPending, setStatusPending] = useState<string | null>(null);
  const [statusError, setStatusError] = useState<string | null>(null);
  const isAdmin = user?.role === "admin";

  useEffect(() => {
    const timeout = window.setTimeout(() => setDebouncedSearch(filters.search), 250);
    return () => window.clearTimeout(timeout);
  }, [filters.search]);

  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    setError(null);

    void fetchDevices(request, controller.signal, { ...filters, search: debouncedSearch })
      .then((records) => {
      if (controller.signal.aborted) return;
        setDevices(records);
        setLastUpdated(new Date());
      })
      .catch((reason: unknown) => {
        if (reason instanceof Error && reason.name === "AbortError") return;
        setError(reason instanceof Error ? reason.message : "Unable to load devices.");
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });

    return () => controller.abort();
  }, [debouncedSearch, filters.status, filters.deviceType, reloadKey]);

  useEffect(() => {
    const controller = new AbortController();
    setSummaryLoading(true);
    setSummaryError(null);
    void fetchSummary(request, controller.signal)
      .then((value) => { if (!controller.signal.aborted) setSummary(value); })
      .catch((reason: unknown) => {
        if (reason instanceof Error && reason.name === "AbortError") return;
        setSummaryError(reason instanceof Error ? reason.message : "Unable to load device totals.");
      })
      .finally(() => {
        if (!controller.signal.aborted) setSummaryLoading(false);
      });
    return () => controller.abort();
  }, [reloadKey]);

  useEffect(() => {
    const controller = new AbortController();
    setAnalyticsLoading(true);
    setAnalyticsError(null);
    void fetchAnalytics(request, controller.signal)
      .then((value) => { if (!controller.signal.aborted) setAnalytics(value); })
      .catch((reason: unknown) => {
        if (reason instanceof Error && reason.name === "AbortError") return;
        setAnalyticsError(reason instanceof Error ? reason.message : "Unable to load analytics.");
      })
      .finally(() => {
        if (!controller.signal.aborted) setAnalyticsLoading(false);
      });
    return () => controller.abort();
  }, [reloadKey]);

  const records = devices ?? [];
  const apiError = error ?? summaryError;
  const hasFilters = Boolean(filters.search.trim() || filters.status || filters.deviceType);
  const isSyncing = loading || summaryLoading;
  const updatedLabel = lastUpdated
    ? new Intl.DateTimeFormat(undefined, { hour: "numeric", minute: "2-digit" }).format(lastUpdated)
    : null;

  function registerComplete() {
    setNotice("Device registered successfully.");
    setReloadKey((key) => key + 1);
  }

  async function changeStatus(device: Device, nextStatus: string) {
    setStatusPending(device.id);
    setStatusError(null);
    try {
      await request(`/devices/${encodeURIComponent(device.id)}/status`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ status: nextStatus }),
      });
      setNotice("Device status updated.");
      setReloadKey((key) => key + 1);
    } catch (reason: unknown) {
      if (reason instanceof Error && reason.name !== "AbortError") setStatusError(reason.message);
    } finally {
      setStatusPending(null);
    }
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <a className="brand" href="#overview" aria-label="NetPulse overview">
          <span className="brand__mark" aria-hidden="true">
            <Activity size={21} strokeWidth={2.2} />
          </span>
          <span className="brand__name">NetPulse</span>
          <span className="brand__divider" aria-hidden="true" />
          <span className="brand__context">NETWORK OPERATIONS</span>
        </a>
        <nav className="topnav" aria-label="Main navigation">
          <a className="topnav__link topnav__link--active" href="#overview" aria-current="page">
            Overview
          </a>
          <a className="topnav__link" href="#inventory">
            Inventory <span className="topnav__count">{summary?.total_devices ?? "--"}</span>
          </a>
        </nav>
        <div className="topbar__actions">
          <span className="session-user"><strong>{user?.username}</strong><small>{user?.role}</small></span>
          <button className="icon-button" type="button" onClick={logout} aria-label="Log out" title="Log out"><LogOut size={17} /></button>
          <span className={`connection ${apiError ? "connection--error" : ""}`}>
            <span className="connection__dot" aria-hidden="true" />
            {isSyncing ? (devices === null ? "CONNECTING" : "SYNCING") : apiError ? "API ISSUE" : "API CONNECTED"}
          </span>
          <button
            className="icon-button"
            type="button"
            onClick={() => setReloadKey((key) => key + 1)}
            disabled={isSyncing}
            aria-label="Refresh device inventory"
            title="Refresh inventory"
          >
            <RefreshCw size={17} className={loading ? "spin" : ""} />
          </button>
        </div>
      </header>

      <main id="overview" className="main-content">
        <section className="page-heading" aria-labelledby="page-title">
          <div>
            <p className="eyebrow">LIVE INVENTORY</p>
            <h1 id="page-title">Network overview</h1>
            <p className="page-heading__subtitle">Device health and inventory at a glance.</p>
          </div>
          <div className="sync-status" aria-live="polite">
            <span className="sync-status__label">LAST SYNC</span>
            <span className="sync-status__time">{updatedLabel ?? "Waiting for data"}</span>
          </div>
        </section>

        <section className="metrics" aria-label="Device totals">
          <Metric label="Total devices" value={summary?.total_devices ?? null} detail="Registered in inventory" icon={Server} tone="total" />
          <Metric label="Online" value={summary?.online_count ?? null} detail="Reporting healthy" icon={Wifi} tone="online" />
          <Metric label="Offline" value={summary?.offline_count ?? null} detail="Needs attention" icon={WifiOff} tone="offline" />
        </section>

        <section className="analytics-dashboard" aria-label="Device and alert analytics" aria-busy={analyticsLoading}>
          <article className="analytics-panel device-analytics" aria-labelledby="device-analytics-title">
            <header className="analytics-panel__heading">
              <div>
                <p className="eyebrow">DEVICE HEALTH</p>
                <h2 id="device-analytics-title">Devices by type</h2>
              </div>
              <span className="analytics-attention" title="Offline or with at least one alert">
                <WifiOff size={15} aria-hidden="true" />
                {analytics?.devices_needing_attention ?? "—"} need attention
              </span>
            </header>
            {analyticsLoading && !analytics && <p className="analytics-state">Loading device analytics…</p>}
            {analyticsError && <p className="analytics-error" role="alert">{analyticsError}</p>}
            {analytics && analytics.devices_by_type.length === 0 && (
              <p className="analytics-state">Device analytics will appear when devices are registered.</p>
            )}
            {analytics && analytics.devices_by_type.length > 0 && (
              <div className="type-chart">
                {analytics.devices_by_type.map((item) => {
                  const onlineWidth = item.total_devices > 0 ? item.online_count / item.total_devices * 100 : 0;
                  const offlineWidth = item.total_devices > 0 ? item.offline_count / item.total_devices * 100 : 0;
                  return (
                    <div className="type-chart__row" key={item.device_type}>
                      <div className="type-chart__label">
                        <span>{item.device_type.replaceAll("_", " ")}</span>
                        <strong>{item.total_devices}</strong>
                      </div>
                      <div
                        className="type-chart__track"
                        role="img"
                        aria-label={`${item.device_type}: ${item.online_count} online, ${item.offline_count} offline`}
                      >
                        <span className="type-chart__online" style={{ width: `${onlineWidth}%` }} />
                        <span className="type-chart__offline" style={{ width: `${offlineWidth}%` }} />
                      </div>
                      <div className="type-chart__legend">
                        <span><i className="legend-dot legend-dot--online" /> {item.online_count} online</span>
                        <span><i className="legend-dot legend-dot--offline" /> {item.offline_count} offline</span>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
            <footer className="analytics-panel__footer">
              <span>{analytics?.total_devices ?? "—"} devices analyzed</span>
              <span>Grouped by type and status</span>
            </footer>
          </article>

          <article className="analytics-panel alert-analytics" aria-labelledby="alert-analytics-title">
            <header className="analytics-panel__heading">
              <div>
                <p className="eyebrow">EVENT HISTORY</p>
                <h2 id="alert-analytics-title">Alert analytics</h2>
              </div>
              <span className="alert-count" title="Alerts linked to devices currently offline">
                {analytics?.alerts_on_offline_devices ?? "—"} offline-linked
              </span>
            </header>
            <div className="alert-metrics" aria-label="Alert totals">
              <div><strong>{analytics?.total_alerts ?? "—"}</strong><span>Total alerts</span></div>
              <div><strong>{analytics?.repeated_alert_devices.length ?? "—"}</strong><span>Repeat devices</span></div>
            </div>
            {analyticsLoading && !analytics && <p className="analytics-state">Loading alert analytics…</p>}
            {analyticsError && <p className="analytics-error" role="alert">{analyticsError}</p>}
            {analytics && (
              <div className="alert-analytics__details">
                <section className="repeated-alerts" aria-labelledby="repeated-alerts-title">
                  <h3 id="repeated-alerts-title">Repeated alerts</h3>
                  {analytics.repeated_alert_devices.length === 0 ? (
                    <p className="analytics-state analytics-state--compact">No devices have repeated alerts.</p>
                  ) : (
                    <div className="repeat-list">
                      {analytics.repeated_alert_devices.map((item) => (
                        <div className="repeat-row" key={item.device_id}>
                          <span className="repeat-row__signal" aria-hidden="true" />
                          <span className="repeat-row__device">
                            <strong>{item.device_name}</strong>
                            <small>{item.device_type} · {item.status}</small>
                          </span>
                          <span className="repeat-row__count">{item.alert_count} alerts</span>
                        </div>
                      ))}
                    </div>
                  )}
                </section>
                <section className="latest-alerts" aria-labelledby="latest-alerts-title">
                  <h3 id="latest-alerts-title">Latest alert per device</h3>
                  {analytics.latest_alerts.length === 0 ? (
                    <p className="analytics-state analytics-state--compact">No alerts recorded.</p>
                  ) : (
                    <div className="latest-list">
                      {analytics.latest_alerts.map((alert) => (
                        <article className="latest-alert" key={alert.id}>
                          <span className="latest-alert__mark" aria-hidden="true"><Activity size={14} /></span>
                          <div className="latest-alert__body">
                            <strong>{alert.device_name}</strong>
                            <span>{alert.message.replaceAll("_", " ")}</span>
                          </div>
                          <time dateTime={alert.timestamp}>{formatAlertTimestamp(alert.timestamp)}</time>
                        </article>
                      ))}
                    </div>
                  )}
                </section>
              </div>
            )}
            <footer className="analytics-panel__footer">
              <span>Latest event per device</span>
              <span>SQL-backed analytics</span>
            </footer>
          </article>
        </section>

        <section className="inventory" id="inventory" aria-labelledby="inventory-title">
          <div className="inventory__heading">
            <div>
              <h2 id="inventory-title">Device inventory</h2>
              <p>All registered network devices</p>
            </div>
            <div className="inventory__tools">
              <span className="record-count" aria-live="polite">
                {devices ? `${records.length} ${records.length === 1 ? "record" : "records"}` : "Loading"}
              </span>
              {isAdmin && <button className="button button--primary add-device-button" type="button" onClick={() => { setNotice(null); setShowDeviceForm(true); }}>
                <Plus size={16} /> Add device
              </button>}
            </div>
          </div>

          {notice && (
            <div className="success-notice" role="status">
              <Check size={16} /> <span>{notice}</span>
              <button className="icon-button" type="button" onClick={() => setNotice(null)} aria-label="Dismiss success message"><X size={15} /></button>
            </div>
          )}

          {statusError && <div className="inline-error" role="alert">{statusError}</div>}

          {error && devices !== null && (
            <div className="inline-error" role="status">
              <span>{error} Showing the last loaded inventory.</span>
              <button type="button" onClick={() => setReloadKey((key) => key + 1)}>Retry</button>
            </div>
          )}

          <div className="filter-bar" role="search" aria-label="Filter devices">
            <label className="search-field">
              <Search size={16} aria-hidden="true" />
              <span className="visually-hidden">Search devices by name or IP address</span>
              <input
                type="search"
                value={filters.search}
                onChange={(event) => setFilters((current) => ({ ...current, search: event.target.value }))}
                placeholder="Search name or IP address"
              />
            </label>
            <label className="filter-select">
              <span>Status</span>
              <select value={filters.status} onChange={(event) => setFilters((current) => ({ ...current, status: event.target.value }))}>
                <option value="">All statuses</option>
                <option value="online">Online</option>
                <option value="offline">Offline</option>
              </select>
            </label>
            <label className="filter-select">
              <span>Device type</span>
              <select value={filters.deviceType} onChange={(event) => setFilters((current) => ({ ...current, deviceType: event.target.value }))}>
                <option value="">All types</option>
                {DEVICE_TYPES.map((type) => <option key={type} value={type}>{type[0].toUpperCase() + type.slice(1)}</option>)}
              </select>
            </label>
            {hasFilters && (
              <button className="clear-filters" type="button" onClick={() => setFilters({ search: "", status: "", deviceType: "" })}>
                <SlidersHorizontal size={14} /> Clear filters
              </button>
            )}
          </div>

          {loading && devices !== null && <p className="inline-loading" role="status">Updating inventory…</p>}

          {error && devices === null ? (
            <div className="state-panel state-panel--error" role="alert">
              <span className="state-panel__icon"><WifiOff size={22} /></span>
              <h3>Couldn’t reach the device API</h3>
              <p>{error}</p>
              <button className="retry-button" type="button" onClick={() => setReloadKey((key) => key + 1)}>
                <RefreshCw size={15} /> Try again
              </button>
            </div>
          ) : loading && devices === null ? (
            <div className="loading-panel" aria-label="Loading device inventory" aria-busy="true">
              <div className="loading-panel__bar" />
              {Array.from({ length: 5 }, (_, index) => <div className="loading-row" key={index} />)}
            </div>
          ) : records.length === 0 ? (
            <div className="state-panel">
              <span className="state-panel__icon"><Server size={22} /></span>
              <h3>{hasFilters ? "No matching devices" : "No devices registered"}</h3>
              <p>{hasFilters ? "Try adjusting or clearing the current filters." : "The inventory is empty."}</p>
              {hasFilters && <button className="button button--quiet" type="button" onClick={() => setFilters({ search: "", status: "", deviceType: "" })}>Clear filters</button>}
            </div>
          ) : (
            <div className="table-scroll">
              <table>
                <thead>
                  <tr>
                    <th scope="col">Device ID</th>
                    <th scope="col">Name</th>
                    <th scope="col">Type</th>
                    <th scope="col">IP address</th>
                    <th scope="col">Status</th>
                  </tr>
                </thead>
                <tbody>
                  {records.map((device) => {
                    const normalizedStatus = device.status.toLowerCase();
                    const statusClass = normalizedStatus === "online" ? "online" : normalizedStatus === "offline" ? "offline" : "unknown";
                    return (
                      <tr key={device.id}>
                        <td><code className="device-id" title={device.id}>{device.id}</code></td>
                        <td className="device-name">{device.name}</td>
                        <td><span className="type-label">{device.device_type.replaceAll("_", " ")}</span></td>
                        <td><code className="ip-address">{device.ip_address ?? "—"}</code></td>
                        <td>
                          <span className={`status status--${statusClass}`}>
                            <Circle size={7} fill="currentColor" strokeWidth={0} aria-hidden="true" />
                            {device.status}
                          </span>
                          {isAdmin && <select className="status-editor" aria-label={`Change status for ${device.name}`} value={device.status} disabled={statusPending !== null} onChange={(event) => void changeStatus(device, event.target.value)}>
                            {device.status !== "online" && device.status !== "offline" && <option value={device.status}>{device.status}</option>}
                            <option value="online">Online</option><option value="offline">Offline</option>
                          </select>}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
          <footer className="inventory__footer">
            <span><span className="footer-dot" aria-hidden="true" /> Synced from NetPulse API</span>
            <span>SQLite inventory</span>
          </footer>
        </section>
      </main>
      <footer className="page-footer">
        <span>NETPULSE <span className="page-footer__slash">/</span> DEVICE OPERATIONS</span>
        <span>FASTAPI <span className="page-footer__dot">·</span> SQLITE</span>
      </footer>
      {isAdmin && showDeviceForm && <DeviceForm onClose={() => setShowDeviceForm(false)} onCreated={registerComplete} />}
    </div>
  );
}

function App() {
  const { user } = useAuth();
  return user ? <Dashboard /> : <LoginPage />;
}

export default App;