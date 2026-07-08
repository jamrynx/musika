// app/market/page.tsx — listings: browse supply & demand, post, find matches
"use client";

import { useEffect, useState } from "react";
import { api, Listing, Commodity } from "@/lib/api";

const DISTRICTS = ["Harare","Bulawayo","Mutare","Gweru","Bindura","Marondera",
  "Chinhoyi","Masvingo","Gokwe","Chipinge","Mount Darwin","Hwedza"];

export default function MarketPage() {
  const [tab, setTab] = useState<"supply" | "demand">("supply");
  const [listings, setListings] = useState<Listing[]>([]);
  const [commodities, setCommodities] = useState<Commodity[]>([]);
  const [showForm, setShowForm] = useState(false);
  const [matchesFor, setMatchesFor] = useState<Listing | null>(null);
  const [matches, setMatches] = useState<Listing[]>([]);

  // form state
  const [fCommodity, setFCommodity] = useState(1);
  const [fQty, setFQty] = useState("");
  const [fPrice, setFPrice] = useState("");
  const [fDistrict, setFDistrict] = useState("Harare");
  const [fDesc, setFDesc] = useState("");
  const [posting, setPosting] = useState(false);

  const load = () => api.listings({ type: tab }).then(setListings).catch(() => {});
  useEffect(() => { load(); }, [tab]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { api.commodities().then(setCommodities).catch(() => {}); }, []);

  async function post() {
    const c = commodities.find((x) => x.id === fCommodity);
    if (!c || !fQty) return;
    setPosting(true);
    try {
      await api.createListing({
        type: tab, commodity_id: fCommodity, quantity: Number(fQty),
        unit: c.default_unit, price: fPrice ? Number(fPrice) : null,
        district: fDistrict, description: fDesc || undefined,
      });
      setShowForm(false); setFQty(""); setFPrice(""); setFDesc("");
      load();
    } finally { setPosting(false); }
  }

  async function findMatches(l: Listing) {
    setMatchesFor(l);
    setMatches(await api.matches(l.id).catch(() => []));
  }

  return (
    <main className="mx-auto max-w-5xl px-4 py-6">
      <div className="mb-4 flex items-center justify-between">
        <div>
          <h1 className="font-display text-xl">Marketplace</h1>
          <p className="text-sm text-[var(--ink-soft)]">
            Post what you have or what you need — Musika finds the other side.
          </p>
        </div>
        <button className="btn-primary" onClick={() => setShowForm((s) => !s)}>
          {showForm ? "Close" : tab === "supply" ? "Post supply" : "Post demand"}
        </button>
      </div>

      <div className="mb-4 flex gap-1">
        {(["supply", "demand"] as const).map((t) => (
          <button key={t} onClick={() => { setTab(t); setMatchesFor(null); }}
                  className={`pill ${tab === t ? "active" : ""}`}>
            {t === "supply" ? "For sale" : "Wanted"}
          </button>
        ))}
      </div>

      {showForm && (
        <div className="panel mb-4 grid gap-2 p-4 sm:grid-cols-2">
          <select className="field" value={fCommodity}
                  onChange={(e) => setFCommodity(Number(e.target.value))}>
            {commodities.map((c) => (
              <option key={c.id} value={c.id}>
                {c.name_en}{c.form !== "fresh" ? ` (${c.form})` : ""}
              </option>
            ))}
          </select>
          <select className="field" value={fDistrict}
                  onChange={(e) => setFDistrict(e.target.value)}>
            {DISTRICTS.map((d) => <option key={d}>{d}</option>)}
          </select>
          <input className="field" type="number" min="1" placeholder={`Quantity (${commodities.find(c => c.id === fCommodity)?.default_unit ?? "units"})`}
                 value={fQty} onChange={(e) => setFQty(e.target.value)} />
          <input className="field" type="number" step="0.01" min="0"
                 placeholder="Price in USD (leave empty if negotiable)"
                 value={fPrice} onChange={(e) => setFPrice(e.target.value)} />
          <input className="field sm:col-span-2" placeholder="Details — grade, availability, delivery…"
                 value={fDesc} onChange={(e) => setFDesc(e.target.value)} />
          <button className="btn-primary sm:col-span-2" onClick={post} disabled={posting || !fQty}>
            {posting ? "Posting…" : "Post listing"}
          </button>
        </div>
      )}

      <section className="grid gap-3 sm:grid-cols-2">
        {listings.map((l) => (
          <div key={l.id} className="panel p-3">
            <div className="flex items-baseline justify-between">
              <p className="font-medium">{l.commodity}</p>
              <span className="font-figures text-sm">
                {l.price ? `$${l.price.toFixed(2)}/${l.unit}` : "negotiable"}
              </span>
            </div>
            <p className="font-figures text-sm text-[var(--ink-soft)]">
              {l.quantity.toLocaleString()} {l.unit} · {l.district}
            </p>
            {l.description && (
              <p className="mt-1 text-xs text-[var(--ink-soft)]">{l.description}</p>
            )}
            <div className="mt-2 flex items-center justify-between">
              <span className="text-[10px] text-[var(--ink-soft)]">
                {l.posted_by ?? "anonymous"} · {l.created_at.slice(0, 10)}
              </span>
              <button className="pill" onClick={() => findMatches(l)}>Find matches</button>
            </div>
          </div>
        ))}
        {listings.length === 0 && (
          <p className="text-sm text-[var(--ink-soft)]">
            No open {tab === "supply" ? "supply" : "demand"} listings yet — post the first one.
          </p>
        )}
      </section>

      {matchesFor && (
        <section className="panel mt-6 p-4">
          <h2 className="font-display mb-2 text-base">
            Matches for {matchesFor.commodity} ({matchesFor.quantity.toLocaleString()}{" "}
            {matchesFor.unit}, {matchesFor.district})
          </h2>
          {matches.length === 0 && (
            <p className="text-sm text-[var(--ink-soft)]">
              No open {matchesFor.type === "supply" ? "buyers" : "sellers"} for this
              commodity right now — the listing stays open and matches appear as they post.
            </p>
          )}
          <div className="grid gap-2">
            {matches.map((m) => (
              <div key={m.id} className="board flex items-center justify-between">
                <div>
                  <p className="text-sm">
                    {m.type === "demand" ? "Buyer" : "Seller"} · {m.quantity.toLocaleString()} {m.unit} · {m.district}
                  </p>
                  <p className="meta">{m.posted_by ?? "anonymous"}</p>
                </div>
                <div className="text-right">
                  <p className="price font-figures text-sm">
                    {m.price ? `$${m.price.toFixed(2)}` : "negotiable"}
                  </p>
                  <p className="meta">match score {m.score}</p>
                </div>
              </div>
            ))}
          </div>
        </section>
      )}
    </main>
  );
}
