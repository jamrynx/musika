// app/page.tsx — dashboard: stat strip, opportunity, price boards, highlights brief
"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { api, CurrentPrice, Market, Spread, Brief } from "@/lib/api";

type Stats = {
  price_reports: number; reports_today: number; active_listings: number;
  markets_tracked: number; commodities_tracked: number;
  districts_reporting: number; active_alerts: number; incident_reports_30d: number;
};

const API = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export default function Dashboard() {
  const [markets, setMarkets] = useState<Market[]>([]);
  const [marketId, setMarketId] = useState(1);
  const [prices, setPrices] = useState<CurrentPrice[]>([]);
  const [spread, setSpread] = useState<Spread | null>(null);
  const [brief, setBrief] = useState<Brief | null>(null);
  const [lang, setLang] = useState<"en" | "sn">("en");
  const [stats, setStats] = useState<Stats | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api.markets().then(setMarkets).catch(() => {});
    fetch(`${API}/stats`, { cache: "no-store" })
      .then((r) => (r.ok ? r.json() : null))
      .then((d) => {
        if (d && typeof d.price_reports === "number") setStats(d);
      })
      .catch(() => {});
  }, []);
  useEffect(() => {
    api.currentPrices(marketId).then(setPrices)
      .catch(() => setError("Backend not reachable — is uvicorn running on :8000?"));
  }, [marketId]);
  useEffect(() => { api.brief(lang).then(setBrief).catch(() => {}); }, [lang]);
  useEffect(() => { api.spread(1).then(setSpread).catch(() => {}); }, []);

  const dot = (line: string) =>
    /alert|yambiro/i.test(line) ? "🔴"
    : /rose|wakakwira/i.test(line) ? "🟢"
    : /fell|wakadzika/i.test(line) ? "🟠"
    : "🔵";

  return (
    <main className="mx-auto max-w-5xl px-4 py-6">
      {error && <p className="mb-4 text-sm down">{error}</p>}

      {stats && (
        <section className="mb-6 grid grid-cols-2 gap-2 sm:grid-cols-4">
          {[
            [stats.price_reports.toLocaleString(), "price reports collected"],
            [String(stats.active_listings), "active listings"],
            [`${stats.markets_tracked} · ${stats.commodities_tracked}`, "markets · commodities"],
            [String(stats.active_alerts), "active district alerts"],
          ].map(([v, l]) => (
            <div key={l} className="panel px-3 py-2.5">
              <p className="font-figures text-lg font-semibold">{v}</p>
              <p className="text-[11px] text-[var(--ink-soft)]">{l}</p>
            </div>
          ))}
        </section>
      )}

      {spread && (
        <Link href="/prices?commodity=1" className="mb-6 block panel p-4 hover:border-[var(--maize)]">
          <p className="mb-1 text-xs uppercase tracking-wide text-[var(--ink-soft)]">
            Today&apos;s opportunity
          </p>
          <p className="font-display text-lg leading-snug">
            Tomatoes: <span className="font-figures">${spread.markets[0].price.toFixed(2)}</span> in{" "}
            {spread.cheapest.replace(" Market", "")} ·{" "}
            <span className="font-figures">${spread.markets.at(-1)!.price.toFixed(2)}</span> in{" "}
            {spread.dearest.replace(" Market", "")} — a spread of{" "}
            <span className="font-figures gold">${spread.spread_abs.toFixed(2)}</span> per crate
            ({spread.spread_pct}%)
          </p>
        </Link>
      )}

      <div className="mb-4 flex items-center justify-between">
        <h1 className="font-display text-xl">Today at the musika</h1>
        <select className="field" value={marketId}
                onChange={(e) => setMarketId(Number(e.target.value))}>
          {markets.map((m) => (
            <option key={m.id} value={m.id}>{m.name}</option>
          ))}
        </select>
      </div>

      <section className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-5">
        {prices.map((p) => (
          <Link key={p.commodity_id} href={`/prices?commodity=${p.commodity_id}`} className="board">
            <p className="label truncate">{p.name_en}</p>
            {p.name_sn && <p className="meta truncate">{p.name_sn}</p>}
            <p className="price font-figures mt-1 text-xl font-semibold">
              ${p.price.toFixed(2)}
              <span className="ml-1 text-[0.6rem] font-normal opacity-70">/{p.default_unit}</span>
            </p>
            {p.change_7d_pct !== null && (
              <p className={`font-figures text-xs ${p.change_7d_pct > 0 ? "text-[#8fd6a4]" : p.change_7d_pct < 0 ? "text-[#f0a184]" : ""}`}>
                {p.change_7d_pct > 0 ? "▲" : p.change_7d_pct < 0 ? "▼" : "•"}{" "}
                {Math.abs(p.change_7d_pct)}% 7d
              </p>
            )}
            <p className="meta mt-1">{p.report_count} reports · median</p>
          </Link>
        ))}
      </section>

      {brief && (
        <section className="panel mt-8 p-4">
          <div className="mb-2 flex items-center justify-between">
            <h2 className="font-display text-base">Market highlights · {brief.date}</h2>
            <div className="flex gap-1">
              {(["en", "sn"] as const).map((l) => (
                <button key={l} onClick={() => setLang(l)}
                        className={`pill ${lang === l ? "active" : ""}`}>
                  {l === "en" ? "English" : "Shona"}
                </button>
              ))}
            </div>
          </div>
          <ul className="space-y-1.5 text-sm">
            {brief.lines.map((line, i) => (
              <li key={i} className="flex gap-2">
                <span>{dot(line)}</span>{line}
              </li>
            ))}
          </ul>
        </section>
      )}
    </main>
  );
}