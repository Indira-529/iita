import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api/client";
import { useAuth } from "../context/AuthContext";

const ROLE_LABELS = {
  administrator: "Administrator",
  it_engineer: "IT Engineer",
  viewer: "Viewer",
};

// Full class names are written out so Tailwind can find them.
const SEVERITY_STYLES = {
  Critical: "bg-red-100 text-red-700",
  High: "bg-orange-100 text-orange-700",
  Medium: "bg-yellow-100 text-yellow-700",
  Low: "bg-green-100 text-green-700",
};

const REFRESH_SECONDS = 5;

export default function IncidentsPage() {
  const { user, logout } = useAuth();
  const [incidents, setIncidents] = useState([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [updatedAt, setUpdatedAt] = useState(null);

  const canSimulate = user.role === "administrator" || user.role === "it_engineer";

  const load = useCallback(() => {
    return api("/api/incidents")
      .then((data) => {
        setIncidents(data);
        setError("");
        setUpdatedAt(new Date());
      })
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  // Load now, then every few seconds, so new incidents appear without refreshing the page.
  useEffect(() => {
    load();
    const timer = setInterval(load, REFRESH_SECONDS * 1000);
    return () => clearInterval(timer);
  }, [load]);

  async function simulate() {
    setBusy(true);
    try {
      await api("/api/lab/simulate", { method: "POST" });
      await load();
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="min-h-screen bg-slate-100 p-6">
      <div className="mx-auto max-w-5xl">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-bold text-slate-800">IITA</h1>
            <p className="text-slate-500">Intelligent IT Incident Automation</p>
          </div>
          <div className="text-right text-sm">
            <p className="font-medium text-slate-700">{user.username}</p>
            <p className="text-slate-500">{ROLE_LABELS[user.role] ?? user.role}</p>
            <button onClick={logout} className="mt-1 text-blue-600 hover:underline">
              Log out
            </button>
          </div>
        </div>

        <div className="mt-8 mb-2 flex items-center justify-between">
          <h2 className="text-lg font-semibold text-slate-700">Incidents</h2>
          <div className="flex items-center gap-3 text-sm text-slate-500">
            {updatedAt && <span>Updated {updatedAt.toLocaleTimeString()}</span>}
            {canSimulate && (
              <button
                onClick={simulate}
                disabled={busy}
                className="rounded bg-blue-600 px-3 py-1.5 font-medium text-white hover:bg-blue-700 disabled:opacity-60"
              >
                {busy ? "Creating..." : "Simulate incident"}
              </button>
            )}
          </div>
        </div>

        {loading && <p className="text-slate-500">Loading...</p>}
        {error && <p className="mb-2 text-red-600">{error}</p>}

        <div className="overflow-x-auto rounded-lg bg-white shadow">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 text-slate-600">
              <tr>
                <th className="p-3">ID</th>
                <th className="p-3">Server</th>
                <th className="p-3">Type</th>
                <th className="p-3">Severity</th>
                <th className="p-3">Status</th>
                <th className="p-3">Team</th>
                <th className="p-3">CPU %</th>
                <th className="p-3">RAM %</th>
              </tr>
            </thead>
            <tbody>
              {incidents.map((i) => (
                <tr key={i.id} className="border-t">
                  <td className="p-3 font-medium">
                    <Link to={`/incidents/${i.id}`} className="text-blue-600 hover:underline">
                      {i.incident_number}
                    </Link>
                  </td>
                  <td className="p-3">{i.server_name}</td>
                  <td className="p-3">{i.incident_type}</td>
                  <td className="p-3">
                    <span className={`rounded px-2 py-0.5 text-xs font-medium ${SEVERITY_STYLES[i.severity] ?? ""}`}>
                      {i.severity}
                    </span>
                  </td>
                  <td className="p-3">{i.status}</td>
                  <td className="p-3">{i.assigned_team ?? "-"}</td>
                  <td className="p-3">{i.cpu_usage ?? "-"}</td>
                  <td className="p-3">{i.ram_usage ?? "-"}</td>
                </tr>
              ))}
              {!loading && incidents.length === 0 && !error && (
                <tr><td className="p-3 text-slate-500" colSpan={8}>No incidents yet.</td></tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
