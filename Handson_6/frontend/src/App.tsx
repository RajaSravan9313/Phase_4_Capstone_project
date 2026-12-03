import { useEffect, useState, type FormEvent } from "react";
import {
  Activity,
  Check,
  Circle,
  Plus,
  RefreshCw,
  Server,
  SlidersHorizontal,
  Wifi,
  WifiOff,
  Search,
  X,
  type LucideIcon,
} from "lucide-react";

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

async function fetchDevices(signal: AbortSignal, filters: DeviceFilters): Promise<Device[]> {
  const params = new URLSearchParams();
  if (filters.search.trim()) params.set("search", filters.search.trim());
  if (filters.status) params.set("status", filters.status);
  if (filters.deviceType) params.set("device_type", filters.deviceType);
  const query = params.toString();
  const response = await fetch(`/devices${query ? `?${query}` : ""}`, { signal });
  if (!response.ok) {
    throw new Error(`The device API returned HTTP ${response.status}.`);
  }

  const payload: unknown = await response.json();
  if (!Array.isArray(payload) || !payload.every(isDevice)) {
    throw new Error("The device API returned data in an unexpected format.");
  }
  return payload;
}

async function fetchSummary(signal: AbortSignal): Promise<DeviceSummary> {
  const response = await fetch("/devices/summary", { signal });
  if (!response.ok) throw new Error(`The summary API returned HTTP ${response.status}.`);
  const payload: unknown = await response.json();
  if (!isDeviceSummary(payload)) {
    throw new Error("The summary API returned data in an unexpected format.");
  }
  return payload;
}

async function responseError(response: Response): Promise<string> {
  try {
    const payload: unknown = await response.json();
    if (typeof payload === "object" && payload !== null && "detail" in payload) {
      const detail = (payload as { detail: unknown }).detail;
      if (typeof detail === "string") return detail;
      if (Array.isArray(detail)) {
        return detail
          .map((item) => typeof item === "object" && item !== null && "msg" in item
            ? String((item as { msg: unknown }).msg)
            : "Invalid device details")
          .join(" ");
      }
    }
  } catch {
    // Use the status-based fallback when the response is not JSON.
  }
  return response.status === 409
    ? "A device with this identifier already exists."
    : `The device API returned HTTP ${response.status}.`;
}

type DeviceFormProps = {
  onClose: () => void;
  onCreated: () => void;
};

function DeviceForm({ onClose, onCreated }: DeviceFormProps) {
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
      const response = await fetch("/devices", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name: name.trim(),
          device_type: deviceType,
          status,
          ip_address: ipAddress.trim() || null,
        }),
      });
      if (!response.ok) throw new Error(await responseError(response));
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

function App() {
  const [devices, setDevices] = useState<Device[] | null>(null);
  const [summary, setSummary] = useState<DeviceSummary | null>(null);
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

  useEffect(() => {
    const timeout = window.setTimeout(() => setDebouncedSearch(filters.search), 250);
    return () => window.clearTimeout(timeout);
  }, [filters.search]);

  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    setError(null);

    void fetchDevices(controller.signal, { ...filters, search: debouncedSearch })
      .then((records) => {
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
    void fetchSummary(controller.signal)
      .then(setSummary)
      .catch((reason: unknown) => {
        if (reason instanceof Error && reason.name === "AbortError") return;
        setSummaryError(reason instanceof Error ? reason.message : "Unable to load device totals.");
      })
      .finally(() => {
        if (!controller.signal.aborted) setSummaryLoading(false);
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
              <button className="button button--primary add-device-button" type="button" onClick={() => { setNotice(null); setShowDeviceForm(true); }}>
                <Plus size={16} /> Add device
              </button>
            </div>
          </div>

          {notice && (
            <div className="success-notice" role="status">
              <Check size={16} /> <span>{notice}</span>
              <button className="icon-button" type="button" onClick={() => setNotice(null)} aria-label="Dismiss success message"><X size={15} /></button>
            </div>
          )}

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
      {showDeviceForm && <DeviceForm onClose={() => setShowDeviceForm(false)} onCreated={registerComplete} />}
    </div>
  );
}

export default App;