// Shows each piece of collected evidence in its own card.

const TITLES = {
  coverage: "Coverage",
  system: "CPU, memory and disk",
  processes: "Busiest programs",
  app_health: "Application health",
  services: "Windows services",
  app_log: "Application log (last lines)",
  event_log: "Windows Event Log (errors and warnings, last 30 minutes)",
};

const ORDER = ["coverage", "system", "processes", "app_health", "services", "app_log", "event_log"];
function QualityBadge({ quality }) {
  const styles = {
    Present: "bg-green-100 text-green-700",
    Missing: "bg-red-100 text-red-700",
    Old: "bg-amber-100 text-amber-700",
  };

  return (
    <span
      className={`rounded-full px-3 py-1 text-xs font-semibold ${
        styles[quality] ?? "bg-slate-100 text-slate-600"
      }`}
    >
      {quality ?? "Not assessed"}
    </span>
  );
}

function Stat({ label, value, hint }) {
  return (
    <div className="rounded bg-slate-50 p-3">
      <p className="text-xs text-slate-500">{label}</p>
      <p className="text-xl font-semibold text-slate-800">{value}</p>
      {hint && <p className="text-xs text-slate-400">{hint}</p>}
    </div>
  );
}

function SystemEvidence({ d }) {
  return (
    <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
      <Stat label="CPU" value={`${d.cpu_percent}%`} hint={`${d.cpu_cores} logical cores`} />
      <Stat label="Memory" value={`${d.ram_percent}%`} hint={`${d.ram_used_mb} of ${d.ram_total_mb} MB`} />
      <Stat label="Disk" value={`${d.disk_percent}%`} />
    </div>
  );
}

function ProcessTable({ rows, title }) {
  return (
    <div className="overflow-x-auto">
      <p className="mb-1 text-sm font-medium text-slate-600">{title}</p>
      <table className="w-full text-left text-sm">
        <thead className="text-slate-500">
          <tr><th className="py-1 pr-3">PID</th><th className="pr-3">Name</th><th className="pr-3">CPU %</th><th>Memory MB</th></tr>
        </thead>
        <tbody>
          {rows.map((p) => (
            <tr key={p.pid} className="border-t">
              <td className="py-1 pr-3">{p.pid}</td>
              <td className="pr-3">{p.name}</td>
              <td className="pr-3">{p.cpu_percent}</td>
              <td>{p.memory_mb}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function ProcessesEvidence({ d }) {
  return (
    <div className="space-y-4">
      <ProcessTable rows={d.top_by_cpu} title="By CPU (100 means one full core)" />
      <ProcessTable rows={d.top_by_memory} title="By memory" />
      <p className="text-xs text-slate-400">{d.process_count} programs were readable.</p>
    </div>
  );
}

function AppHealthEvidence({ d }) {
  if (!d.reachable) {
    return <p className="font-medium text-red-600">The application did not answer. {d.error}</p>;
  }
  return (
    <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
      <Stat label="Health check" value={`${d.health_endpoint_ms} ms`} />
      <Stat label="Work request" value={`${d.work_ms} ms`} hint={`healthy if under ${d.threshold_ms} ms`} />
      <Stat label="Verdict" value={d.healthy ? "Healthy" : "Slow / unhealthy"} />
    </div>
  );
}

function ServicesEvidence({ d }) {
  return (
    <table className="w-full text-left text-sm">
      <thead className="text-slate-500">
        <tr><th className="py-1 pr-3">Service</th><th className="pr-3">Name</th><th className="pr-3">Status</th><th>Start type</th></tr>
      </thead>
      <tbody>
        {d.services.map((s) => (
          <tr key={s.name} className="border-t">
            <td className="py-1 pr-3">{s.name}</td>
            <td className="pr-3">{s.display_name ?? "-"}</td>
            <td className="pr-3">{s.status}</td>
            <td>{s.start_type ?? "-"}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

function AppLogEvidence({ d }) {
  return (
    <pre className="max-h-56 overflow-auto rounded bg-slate-900 p-3 text-xs text-slate-100">
      {d.lines.length ? d.lines.join("\n") : "(the log is empty)"}
    </pre>
  );
}

function EventLogEvidence({ d }) {
  if (d.event_count === 0) {
    return <p className="text-slate-500">No errors or warnings in the last {d.window_minutes} minutes.</p>;
  }
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-left text-sm">
        <thead className="text-slate-500">
          <tr><th className="py-1 pr-3">Time</th><th className="pr-3">Log</th><th className="pr-3">Source</th><th className="pr-3">ID</th><th className="pr-3">Level</th><th>Message</th></tr>
        </thead>
        <tbody>
          {d.events.map((e, n) => (
            <tr key={n} className="border-t align-top">
              <td className="py-1 pr-3 whitespace-nowrap">{(e.time ?? "").replace("T", " ").slice(0, 19)}</td>
              <td className="pr-3">{e.log}</td>
              <td className="pr-3">{e.source}</td>
              <td className="pr-3">{e.event_id}</td>
              <td className="pr-3">{e.level}</td>
              <td className="min-w-64 text-xs text-slate-600">{e.message}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

const RENDERERS = {
  system: SystemEvidence,
  processes: ProcessesEvidence,
  app_health: AppHealthEvidence,
  services: ServicesEvidence,
  app_log: AppLogEvidence,
  event_log: EventLogEvidence,
};

export default function EvidenceView({ items }) {
  const sorted = [...items].sort((a, b) => ORDER.indexOf(a.kind) - ORDER.indexOf(b.kind));
  return (
    <div className="space-y-4">
      {sorted.map((item) => {
        const Renderer = RENDERERS[item.kind];
        return (
          <div key={item.id} className="rounded-lg bg-white p-4 shadow">
            <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
  <div>
    <h3 className="font-semibold text-slate-700">
      {TITLES[item.kind] ?? item.kind}
    </h3>
    {item.quality_reason && (
      <p className="mt-1 text-xs text-slate-500">
        {item.quality_reason}
      </p>
    )}
  </div>

  <div className="flex items-center gap-3">
    <QualityBadge quality={item.quality} />
    <span className="text-xs text-slate-400">
      collected {new Date(item.collected_at).toLocaleTimeString()}
    </span>
  </div>
</div>
            {item.status === "ok" && item.data && Renderer && <Renderer d={item.data} />}
            {item.status !== "ok" && (
              <p className="rounded bg-amber-50 p-3 text-sm text-amber-800">
                {item.status === "unavailable" ? "Not available: " : "Could not collect: "}
                {item.note}
              </p>
            )}
          </div>
        );
      })}
    </div>
  );
}
