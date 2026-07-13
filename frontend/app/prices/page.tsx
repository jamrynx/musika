// app/prices/page.tsx — price explorer: commodity · multi-market overlay · range pills
"use client";

import { Suspense, useEffect, useMemo, useState } from "react";
import { useSearchParams } from "next/navigation";
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend,
  ResponsiveContainer,
} from "recharts";
import { api, Commodity, Market, HistoryPoint, Spread } from "@/lib/api";

const RANGES = [
  { label: "1W", days: 7 },
  { label: "1M", days: 30 },
  { label: "3M", days: 90 },
  { label: "1Y", days: 365 },
];
const COLORS = ["#1e5137", "#b4552d", "#e2ab1d", "#46629c"];

function Explorer() {
  const params = useSearchParams();
  const [commodities, setCommodities] = useState<Commodity[]>([]);
  const [markets, setMarkets] = useState<Market[]>([]);
  const [commodityId, setCommodityId] = useState<number>(
    Number(params.get("commodity")) || 1
  );
  const [selectedMarkets, setSelectedMarkets] = useState<number[]>([1, 3]);
  const [days, setDays] = useState(30);
  const [series, setSeries] = useState<HistoryPoint[]>([]);
  const [spread, setSpread] = useState<Spread | null>(null);

  useEffect(() => {
    api.commodities().then(setCommodities).catch(() => {});
    api.markets().then(setMarkets).catch(() => {});
  }, []);

  useEffect(() => {
    if (!selectedMarkets.length) return;
    api.history(commodityId, selectedMarkets, days)
      .then((r) => setSeries(r.series)).catch(() => setSeries([]));
    api.spread(commodityId).then(setSpread).catch(() => setSpread(null));
  }, [commodityId, selectedMarkets, days]);

  const chartData = useMemo(() => {
    const byDate: Record<string, Record<string, number | string>> = {};
    for (const row of series) {
      byDate[row.price_date] ??= { date: row.price_date.slice(5) };
      byDate[row.price_date][row.market] = row.price;
    }
    return Object.values(byDate);
  }, [series]);

  const marketNames = useMemo(
    () => [...new Set(series.map((s) => s.market))], [series]);
  const commodity = commodities.find((c) => c.id === commodityId);

  const toggleMarket = (id: number) =>
    setSelectedMarkets((prev) =>
      prev.includes(id) ? prev.filter((m) => m !== id) : [...prev, id]);

  return (
    <main className="mx-auto max-w-5xl px-4 py-6">
      <h1 className="font-display mb-1 text-xl">Price explorer</h1>
      <p className="mb-4 text-sm text-[var(--ink-soft)]">
        Daily reference prices — the median of unflagged reports.
      </p>

      <div className="mb-4 flex flex-wrap items-center gap-3">
        <select className="field" value={commodityId}
                onChange={(e) => setCommodityId(Number(e.target.value))}>
          {commodities.map((c) => (
            <option key={c.id} value={c.id}>
              {c.name_en}{c.form !== "fresh" ? ` (${c.form})` : ""}
            </option>
          ))}
        </select>

        <div className="flex gap-1">
          {RANGES.map((r) => (
            <button key={r.label} onClick={() => setDays(r.days)}
                    className={`pill ${days === r.days ? "active" : ""}`}>
              {r.label}
            </button>
          ))}
        </div>

        <div className="flex flex-wrap gap-1">
          {markets.map((m) => (
            <button key={m.id} onClick={() => toggleMarket(m.id)}
                    className={`pill ${selectedMarkets.includes(m.id) ? "active" : ""}`}>
              {m.town}
            </button>
          ))}
        </div>
      </div>

      <div className="panel h-80 p-3">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={chartData}>
            <CartesianGrid strokeDasharray="3 3" stroke="var(--line)" />
            <XAxis dataKey="date" tick={{ fontSize: 11, fill: "var(--ink-soft)" }} minTickGap={24} />
            <YAxis tick={{ fontSize: 11, fill: "var(--ink-soft)" }} domain={["auto", "auto"]}
                   tickFormatter={(v: number) => `$${v.toFixed(2)}`} />
            <Tooltip
              contentStyle={{ background: "#fbfaf4", border: "1px solid var(--line)", borderRadius: 8 }}
              formatter={(v: unknown) => [`$${Number(v).toFixed(2)}/${commodity?.default_unit ?? ""}`]}
            />
            <Legend />
            {marketNames.map((name, i) => (
              <Line key={name} dataKey={name} stroke={COLORS[i % COLORS.length]}
                    dot={false} strokeWidth={2.2} connectNulls />
            ))}
          </LineChart>
        </ResponsiveContainer>
      </div>

      {spread && spread.markets.length > 1 && (
        <div className="panel mt-4 p-4 text-sm">
          <p className="font-display mb-2">
            Today across all markets — spread{" "}
            <span className="font-figures gold">${spread.spread_abs.toFixed(2)}</span>{" "}
            ({spread.spread_pct}%)
          </p>
          <div className="grid gap-1.5">
            {spread.markets.map((m) => (
              <div key={m.market_id} className="flex items-baseline justify-between">
                <span>{m.market}</span>
                <span className="font-figures">
                  ${m.price.toFixed(2)}/{commodity?.default_unit}
                  {m.market === spread.cheapest && <span className="up ml-2 text-xs">cheapest</span>}
                  {m.market === spread.dearest && <span className="down ml-2 text-xs">dearest</span>}
                </span>
              </div>
            ))}
          </div>
          <p className="mt-3 text-xs text-[var(--ink-soft)]">
            The gap between markets is the seller&apos;s opportunity — worth moving
            if transport costs less than the spread.
          </p>
        </div>
      )}
    </main>
  );
}

export default function PricesPage() {
  return (
    <Suspense>
      <Explorer />
    </Suspense>
  );
}
