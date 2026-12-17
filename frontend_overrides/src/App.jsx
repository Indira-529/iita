import { useEffect, useState } from "react";

const API = "http://localhost:8000";

export default function App() {
  const [status, setStatus] = useState("Checking backend...");
  const [incidents, setIncidents] = useState([]);
  const [error, setError] = useState("");

  useEffect(() => {
    // 1) Is the backend alive and connected to the database?
    fetch(`${API}/api/health/db`)
      .then((res) => res.json())
      .then((d) => setStatus(`Backend: ${d.status} | Database: ${d.database}`))
      .catch(() => setStatus("Cannot reach the backend"));

    // 2) Load the incident list from PostgreSQL through the API.
    fetch(`${API}/api/incidents`)
      .then((res) => {
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        return res.json();
      })
      .then(setIncidents)
      .catch((e) => setError(`Could not load incidents (${e.message})`));
  }, []);

  return (
    <div className="min-h-screen bg-slate-100 p-6">
      <div className="mx-auto max-w-4xl">
        <h1 className="text-2xl font-bold text-slate-800">IITA</h1>
        <p className="text-slate-500">Intelligent IT Incident Automation</p>
        <p className="mt-3 inline-block rounded bg-white px-3 py-1 text-sm font-medium text-blue-700 shadow">
          {status}
        </p>

        <h2 className="mt-8 mb-2 text-lg font-semibold text-slate-700">Incidents</h2>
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
              {incidents.length === 0 && !error && (
                <tr><td className="p-3 text-slate-500" colSpan={6}>No incidents yet.</td></tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
