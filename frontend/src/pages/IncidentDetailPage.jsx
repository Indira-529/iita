import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api } from "../api/client";
import { useAuth } from "../context/AuthContext";
import EvidenceView from "../components/EvidenceView";

const REFRESH_SECONDS = 4;

function Field({ label, value }) {
  return (
    <div>
      <p className="text-xs text-slate-500">{label}</p>
      <p className="font-medium text-slate-800">{value ?? "-"}</p>
    </div>
  );
}

export default function IncidentDetailPage() {
  const { id } = useParams();
  const { user } = useAuth();
  const [incident, setIncident] = useState(null);
  const [evidence, setEvidence] = useState([]);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const canInvestigate = user.role === "administrator" || user.role === "it_engineer";

  const load = useCallback(async () => {
    try {
      const [inc, ev] = await Promise.all([
        api(`/api/incidents/${id}`),
        api(`/api/incidents/${id}/evidence`),
      ]);
      setIncident(inc);
      setEvidence(ev);
      setError("");
    } catch (e) {
      setError(e.message);
    }
  }, [id]);

  useEffect(() => {
    load();
    const timer = setInterval(load, REFRESH_SECONDS * 1000);
    return () => clearInterval(timer);
  }, [load]);

  async function investigateAgain() {
    setBusy(true);
    try {
      setEvidence(await api(`/api/incidents/${id}/investigate`, { method: "POST" }));
      await load();
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }

  const measured = evidence.find((e) => e.kind === "system" && e.status === "ok")?.data;

  return (
    <div className="min-h-screen bg-slate-100 p-6">
      <div className="mx-auto max-w-5xl">
        <Link to="/" className="text-sm text-blue-600 hover:underline">&larr; All incidents</Link>

        {error && <p className="mt-4 text-red-600">{error}</p>}
        {!incident && !error && <p className="mt-4 text-slate-500">Loading...</p>}

        {incident && (
          <>
            <div className="mt-3 flex items-start justify-between">
              <div>
                <h1 className="text-2xl font-bold text-slate-800">{incident.incident_number}</h1>
                <p className="text-slate-500">{incident.incident_type}</p>
              </div>
              <span className="rounded bg-white px-3 py-1 text-sm font-medium text-slate-700 shadow">
                {incident.status}
              </span>
            </div>

            <div className="mt-4 grid grid-cols-2 gap-4 rounded-lg bg-white p-4 shadow sm:grid-cols-4">
              <Field label="Server" value={incident.server_name} />
              <Field label="Severity" value={incident.severity} />
              <Field label="Assigned team" value={incident.assigned_team} />
              <Field label="Source" value={incident.source} />
              <Field label="Received" value={new Date(incident.created_at).toLocaleString()} />
              <div className="col-span-2 sm:col-span-3">
                <Field label="Description" value={incident.description} />
              </div>
            </div>

            <h2 className="mt-8 mb-2 text-lg font-semibold text-slate-700">Alert reading and measured now</h2>
            <div className="grid grid-cols-2 gap-4 rounded-lg bg-white p-4 shadow sm:grid-cols-4">
              <Field label="CPU in the alert" value={incident.cpu_usage != null ? `${incident.cpu_usage}%` : "-"} />
              <Field label="CPU measured by IITA" value={measured ? `${measured.cpu_percent}%` : "not collected"} />
              <Field label="Memory in the alert" value={incident.ram_usage != null ? `${incident.ram_usage}%` : "-"} />
              <Field label="Memory measured by IITA" value={measured ? `${measured.ram_percent}%` : "not collected"} />
            </div>
            <p className="mt-1 text-xs text-slate-400">
              The alert shows what the monitoring tool saw when it raised the incident. IITA's reading is taken when the
              investigation runs, so the two can differ.
            </p>

            <div className="mt-8 mb-2 flex items-center justify-between">
              <h2 className="text-lg font-semibold text-slate-700">
                Evidence {evidence.length > 0 && <span className="text-sm font-normal text-slate-400">(run {evidence[0].run_number})</span>}
              </h2>
              {canInvestigate && (
                <button
                  onClick={investigateAgain}
                  disabled={busy}
                  className="rounded bg-blue-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-60"
                >
                  {busy ? "Collecting (a few seconds)..." : "Collect evidence again"}
                </button>
              )}
            </div>

            {evidence.length === 0 ? (
              <p className="rounded-lg bg-white p-4 text-slate-500 shadow">
                Collecting evidence automatically. This takes a few seconds and the page updates by itself.
              </p>
            ) : (
              <EvidenceView items={evidence} />
            )}
          </>
        )}
      </div>
    </div>
  );
}
