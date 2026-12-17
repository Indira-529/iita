import { useEffect, useState } from "react";
import { api } from "../api/client";
import { useAuth } from "../context/AuthContext";

const ROLE_LABELS = {
  administrator: "Administrator",
  it_engineer: "IT Engineer",
  viewer: "Viewer",
};

export default function IncidentsPage() {
  const { user, logout } = useAuth();
  const [incidents, setIncidents] = useState([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api("/api/incidents")
      .then(setIncidents)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="min-h-screen bg-slate-100 p-6">
      <div className="mx-auto max-w-4xl">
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

        <h2 className="mt-8 mb-2 text-lg font-semibold text-slate-700">Incidents</h2>
        {loading && <p className="text-slate-500">Loading...</p>}
        {error && <p className="text-red-600">{error}</p>}

        <div className="overflow-x-auto rounded-lg bg-white shadow">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 text-slate-600">
              <tr>
                <th className="p-3">ID</th>
                <th className="p-3">Server</th>
                <th className="p-3">Type</th>
                <th className="p-3">Severity</th>
                <th className="p-3">Status</th>
                <th className="p-3">CPU %</th>
              </tr>
            </thead>
            <tbody>
              {incidents.map((i) => (
                <tr key={i.id} className="border-t">
                  <td className="p-3">{i.incident_number}</td>
                  <td className="p-3">{i.server_name}</td>
                  <td className="p-3">{i.incident_type}</td>
                  <td className="p-3">{i.severity}</td>
                  <td className="p-3">{i.status}</td>
                  <td className="p-3">{i.cpu_usage ?? "-"}</td>
                </tr>
              ))}
              {!loading && incidents.length === 0 && !error && (
                <tr><td className="p-3 text-slate-500" colSpan={6}>No incidents yet.</td></tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
