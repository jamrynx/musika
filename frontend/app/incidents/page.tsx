// app/incidents/page.tsx — threat surveillance: incident map + report form
"use client";

import { useEffect, useState } from "react";
import dynamic from "next/dynamic";
import { api, IncidentCluster } from "@/lib/api";

const IncidentMap = dynamic(() => import("./IncidentMap"), { ssr: false });

const DISTRICTS = ["Harare","Bulawayo","Mutare","Gweru","Bindura","Marondera",
  "Chinhoyi","Masvingo","Gokwe","Kwekwe","Chipinge","Mount Darwin","Hwedza"];

export default function IncidentsPage() {
  const [clusters, setClusters] = useState<IncidentCluster[]>([]);
  const [note, setNote] = useState("");

  const [fType, setFType] = useState("pest");
  const [fTarget, setFTarget] = useState("crop");
  const [fName, setFName] = useState("");
  const [fSymptoms, setFSymptoms] = useState("");
  const [fDistrict, setFDistrict] = useState("Harare");
  const [busy, setBusy] = useState(false);

  const load = () => api.incidentMap(30).then(setClusters).catch(() => {});
  useEffect(() => { load(); }, []);

  async function submit() {
    if (!fSymptoms.trim()) return;
    setBusy(true);
    try {
      const r = await api.reportIncident({
        incident_type: fType, target_type: fTarget,
        suspected_name: fName || undefined, symptoms: fSymptoms, district: fDistrict,
      });
      setNote(r.district_alert
        ? `Report logged — this is now an active alert for ${fDistrict} (multiple recent reports). ${r.note}`
        : r.note);
      setFSymptoms(""); setFName("");
      load();
    } finally { setBusy(false); }
  }

  return (
    <main className="mx-auto max-w-5xl px-4 py-6">
      <h1 className="font-display mb-1 text-xl">Pest &amp; disease alerts</h1>
      <p className="mb-4 text-sm text-[var(--ink-soft)]">
        Community early warning — reports cluster by district. For confirmation and
        treatment, contact your AGRITEX extension officer or veterinary services.
      </p>

      <div className="grid gap-4 lg:grid-cols-[1.4fr_1fr]">
        <div className="panel overflow-hidden p-1">
          <IncidentMap clusters={clusters} />
        </div>

        <div className="space-y-4">
          <div className="panel p-4">
            <h2 className="font-display mb-2 text-base">Report an incident</h2>
            <div className="grid gap-2">
              <div className="flex gap-2">
                <select className="field flex-1" value={fType} onChange={(e) => setFType(e.target.value)}>
                  <option value="pest">Pest</option>
                  <option value="disease">Disease</option>
                  <option value="other">Other</option>
                </select>
                <select className="field flex-1" value={fTarget} onChange={(e) => setFTarget(e.target.value)}>
                  <option value="crop">Crop</option>
                  <option value="livestock">Livestock</option>
                  <option value="poultry">Poultry</option>
                </select>
              </div>
              <select className="field" value={fDistrict} onChange={(e) => setFDistrict(e.target.value)}>
                {DISTRICTS.map((d) => <option key={d}>{d}</option>)}
              </select>
              <input className="field" placeholder="Suspected name if known (e.g. fall armyworm)"
                     value={fName} onChange={(e) => setFName(e.target.value)} />
              <textarea className="field" rows={3}
                        placeholder="What are you seeing? Symptoms, affected crop or animals…"
                        value={fSymptoms} onChange={(e) => setFSymptoms(e.target.value)} />
              <button className="btn-primary" onClick={submit} disabled={busy || !fSymptoms.trim()}>
                {busy ? "Sending…" : "Send report"}
              </button>
              {note && <p className="text-xs text-[var(--ink-soft)]">{note}</p>}
            </div>
          </div>

          <div className="panel p-4">
            <h2 className="font-display mb-2 text-base">Active clusters · 30 days</h2>
            <div className="space-y-2">
              {clusters.map((c, i) => (
                <div key={i} className="flex items-baseline justify-between text-sm">
                  <span>
                    <span className={c.reports >= 3 ? "down font-medium" : ""}>
                      {c.suspected_name ?? c.incident_type}
                    </span>{" "}
                    <span className="text-[var(--ink-soft)]">· {c.district}</span>
                  </span>
                  <span className="font-figures text-xs">{c.reports} reports</span>
                </div>
              ))}
              {clusters.length === 0 && (
                <p className="text-sm text-[var(--ink-soft)]">No reports in the last 30 days.</p>
              )}
            </div>
          </div>
        </div>
      </div>
    </main>
  );
}
