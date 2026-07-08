"""Price endpoints — dashboard cards, explorer history, spread view."""
from fastapi import APIRouter, Query, HTTPException
from ..db import q, q1

router = APIRouter(prefix="/prices", tags=["prices"])

HEADLINE = [
    "Tomatoes", "Potatoes", "Cabbage", "Onion (dried)", "Covo", "Carrots",
    "Butternut", "Sweet potatoes", "Maize grain", "Sugar beans",
    "Broiler chicken", "Eggs", "Goat", "Kapenta (dried)", "Beef",
]


@router.get("/commodities")
def list_commodities():
    return q("""SELECT id, name_en, name_sn, category, form, default_unit
                FROM commodities ORDER BY category, name_en""")


@router.get("/markets")
def list_markets():
    return q("SELECT id, name, town, province FROM markets ORDER BY name")


@router.get("/current")
def current_prices(market_id: int = Query(1)):
    """Headline products' latest reference price + 7-day change, for dashboard cards."""
    placeholders = ",".join("?" * len(HEADLINE))
    rows = q(f"""
        WITH latest AS (
            SELECT r.commodity_id, r.median_price_kg AS price, r.price_date,
                   r.report_count,
                   ROW_NUMBER() OVER (PARTITION BY r.commodity_id
                                      ORDER BY r.price_date DESC) AS rn
            FROM reference_prices r
            WHERE r.market_id = ? AND r.published = 1
        ),
        week_ago AS (
            SELECT r.commodity_id, r.median_price_kg AS price,
                   ROW_NUMBER() OVER (PARTITION BY r.commodity_id
                                      ORDER BY r.price_date DESC) AS rn
            FROM reference_prices r
            WHERE r.market_id = ? AND r.published = 1
              AND r.price_date <= date('now', '-7 days')
        )
        SELECT c.id AS commodity_id, c.name_en, c.name_sn, c.default_unit,
               l.price, l.price_date, l.report_count,
               ROUND((l.price - w.price) / w.price * 100, 1) AS change_7d_pct
        FROM latest l
        JOIN commodities c ON c.id = l.commodity_id
        LEFT JOIN week_ago w ON w.commodity_id = l.commodity_id AND w.rn = 1
        WHERE l.rn = 1 AND c.name_en IN ({placeholders})
        ORDER BY c.name_en
    """, (market_id, market_id, *HEADLINE))
    return rows


@router.get("/history")
def price_history(
    commodity_id: int,
    market_ids: str = Query(..., description="comma-separated, e.g. 1,3"),
    days: int = Query(30, le=365),
):
    """Explorer data: daily median per market over a range. Multi-market = spread overlay."""
    try:
        mids = [int(m) for m in market_ids.split(",")]
    except ValueError:
        raise HTTPException(400, "market_ids must be comma-separated integers")
    placeholders = ",".join("?" * len(mids))
    rows = q(f"""
        SELECT r.price_date, r.market_id, m.name AS market,
               r.median_price_kg AS price, r.report_count
        FROM reference_prices r
        JOIN markets m ON m.id = r.market_id
        WHERE r.commodity_id = ? AND r.market_id IN ({placeholders})
          AND r.price_date >= date('now', ?) AND r.published = 1
        ORDER BY r.price_date
    """, (commodity_id, *mids, f"-{days} days"))
    # day range band from raw reports (min-max), for the shaded band
    band = q(f"""
        SELECT date(reported_at) AS price_date, market_id,
               MIN(price) AS low, MAX(price) AS high
        FROM price_reports
        WHERE commodity_id = ? AND market_id IN ({placeholders})
          AND flagged = 0 AND date(reported_at) >= date('now', ?)
        GROUP BY date(reported_at), market_id
    """, (commodity_id, *mids, f"-{days} days"))
    return {"series": rows, "band": band}


@router.get("/spread")
def spread(commodity_id: int):
    """Today's (latest) price for one commodity across ALL markets — the opportunity view."""
    rows = q("""
        WITH latest AS (
            SELECT r.market_id, r.median_price_kg AS price, r.price_date,
                   ROW_NUMBER() OVER (PARTITION BY r.market_id
                                      ORDER BY r.price_date DESC) AS rn
            FROM reference_prices r
            WHERE r.commodity_id = ? AND r.published = 1
        )
        SELECT m.id AS market_id, m.name AS market, m.town,
               l.price, l.price_date
        FROM latest l JOIN markets m ON m.id = l.market_id
        WHERE l.rn = 1 ORDER BY l.price
    """, (commodity_id,))
    if not rows:
        raise HTTPException(404, "no prices for this commodity")
    lo, hi = rows[0], rows[-1]
    return {
        "markets": rows,
        "spread_abs": round(hi["price"] - lo["price"], 2),
        "spread_pct": round((hi["price"] - lo["price"]) / lo["price"] * 100, 1),
        "cheapest": lo["market"], "dearest": hi["market"],
    }
