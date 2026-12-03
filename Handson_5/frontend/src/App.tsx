import { useEffect, useState } from "react";
import {
  Activity,
  Circle,
  RefreshCw,
  Server,
  Wifi,
  WifiOff,
  type LucideIcon,
} from "lucide-react";

type Device = {
  id: string;
  name: string;
  device_type: string;
  ip_address: string | null;
  status: string;
};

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

async function fetchDevices(signal: AbortSignal): Promise<Device[]> {
  const response = await fetch("/devices", { signal });
  if (!response.ok) {
    throw new Error(`The device API returned HTTP ${response.status}.`);
  }

  const payload: unknown = await response.json();
  if (!Array.isArray(payload) || !payload.every(isDevice)) {
    throw new Error("The device API returned data in an unexpected format.");
  }
  return payload;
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
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [reloadKey, setReloadKey] = useState(0);
  const [lastUpdated, setLastUpdated] = useState<Date | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    setError(null);

    void fetchDevices(controller.signal)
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
  }, [reloadKey]);

  const records = devices ?? [];
  const onlineCount = records.filter((device) => device.status.toLowerCase() === "online").length;
  const offlineCount = records.filter((device) => device.status.toLowerCase() === "offline").length;
  const updatedLabel = lastUpdated
    ? new Intl.DateTimeFormat(undefined, { hour: "numeric", minute: "2-digit" }).format(lastUpdated)
    : null;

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
            Inventory <span className="topnav__count">{devices?.length ?? "--"}</span>
          </a>
        </nav>
        <div className="topbar__actions">
          <span className={`connection ${error ? "connection--error" : ""}`}>
            <span className="connection__dot" aria-hidden="true" />
            {loading ? (devices === null ? "CONNECTING" : "SYNCING") : error ? "API OFFLINE" : "API CONNECTED"}
          </span>
          <button
            className="icon-button"
            type="button"
            onClick={() => setReloadKey((key) => key + 1)}
            disabled={loading}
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
          <Metric label="Total devices" value={devices ? records.length : null} detail="Registered in inventory" icon={Server} tone="total" />
          <Metric label="Online" value={devices ? onlineCount : null} detail="Reporting healthy" icon={Wifi} tone="online" />
          <Metric label="Offline" value={devices ? offlineCount : null} detail="Needs attention" icon={WifiOff} tone="offline" />
        </section>

        <section className="inventory" id="inventory" aria-labelledby="inventory-title">
          <div className="inventory__heading">
            <div>
              <h2 id="inventory-title">Device inventory</h2>
              <p>All registered network devices</p>
            </div>
            <span className="record-count" aria-live="polite">
              {devices ? `${records.length} ${records.length === 1 ? "record" : "records"}` : "Loading"}
            </span>
          </div>

          {error && devices !== null && (
            <div className="inline-error" role="status">
              <span>{error} Showing the last loaded inventory.</span>
              <button type="button" onClick={() => setReloadKey((key) => key + 1)}>Retry</button>
            </div>
          )}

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
              <h3>No devices registered</h3>
              <p>The inventory is empty.</p>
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
    </div>
  );
}

export default App;