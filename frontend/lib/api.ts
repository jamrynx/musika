// lib/api.ts — typed helpers for the Musika backend
const API = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export type CurrentPrice = {
  commodity_id: number;
  name_en: string;
  name_sn: string | null;
  default_unit: string;
  price: number;
  price_date: string;
  report_count: number;
  change_7d_pct: number | null;
};

export type Market = { id: number; name: string; town: string; province: string };
export type Commodity = {
  id: number; name_en: string; name_sn: string | null;
  category: string; form: string; default_unit: string;
};

export type HistoryPoint = {
  price_date: string; market_id: number; market: string;
  price: number; report_count: number;
};

export type Spread = {
  markets: { market_id: number; market: string; town: string; price: number; price_date: string }[];
  spread_abs: number; spread_pct: number; cheapest: string; dearest: string;
};

export type Brief = { date: string; lang: string; lines: string[] };

export type Listing = {
  id: number; type: "supply" | "demand"; commodity_id: number;
  commodity: string; name_sn: string | null; quantity: number; unit: string;
  price: number | null; currency: string; district: string;
  description: string | null; status: string; created_at: string;
  posted_by: string | null; score?: number;
};

export type IncidentCluster = {
  district: string; incident_type: string; target_type: string;
  suspected_name: string | null; reports: number; latest: string;
};

async function get<T>(path: string): Promise<T> {
  const r = await fetch(`${API}${path}`, { cache: "no-store" });
  if (!r.ok) throw new Error(`${path} -> ${r.status}`);
  return r.json();
}

async function post<T>(path: string, body: unknown): Promise<T> {
  const r = await fetch(`${API}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!r.ok) throw new Error(`${path} -> ${r.status}`);
  return r.json();
}

export const api = {
  currentPrices: (marketId = 1) =>
    get<CurrentPrice[]>(`/prices/current?market_id=${marketId}`),
  markets: () => get<Market[]>("/prices/markets"),
  commodities: () => get<Commodity[]>("/prices/commodities"),
  history: (commodityId: number, marketIds: number[], days: number) =>
    get<{ series: HistoryPoint[] }>(
      `/prices/history?commodity_id=${commodityId}&market_ids=${marketIds.join(",")}&days=${days}`),
  spread: (commodityId: number) => get<Spread>(`/prices/spread?commodity_id=${commodityId}`),
  brief: (lang: "en" | "sn") => get<Brief>(`/brief/today?lang=${lang}`),
  ask: (question: string) => post<{ answer: string }>("/advisor/ask", { question }),

  listings: (params: { type?: string; commodity_id?: number; district?: string } = {}) => {
    const qs = new URLSearchParams();
    if (params.type) qs.set("type", params.type);
    if (params.commodity_id) qs.set("commodity_id", String(params.commodity_id));
    if (params.district) qs.set("district", params.district);
    return get<Listing[]>(`/listings?${qs}`);
  },
  createListing: (body: {
    type: string; commodity_id: number; quantity: number; unit: string;
    price?: number | null; district: string; description?: string;
  }) => post<{ id: number }>("/listings", body),
  matches: (listingId: number) => get<Listing[]>(`/listings/${listingId}/matches`),

  incidentMap: (days = 30) => get<IncidentCluster[]>(`/incidents/map?days=${days}`),
  reportIncident: (body: {
    incident_type: string; target_type: string; suspected_name?: string;
    symptoms: string; district: string;
  }) => post<{ id: number; district_alert: boolean; note: string }>("/incidents", body),
};
