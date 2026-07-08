"""Listings + rule-based matching."""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from ..db import q, q1, execute

router = APIRouter(prefix="/listings", tags=["listings"])


class ListingIn(BaseModel):
    type: str = Field(pattern="^(supply|demand)$")
    user_id: int = 1
    commodity_id: int
    quantity: float
    unit: str
    price: float | None = None
    currency: str = "USD"
    district: str
    description: str | None = None
    description_lang: str | None = "en"


@router.get("")
def browse(type: str | None = None, commodity_id: int | None = None,
           district: str | None = None, status: str = "open"):
    sql = """SELECT l.*, c.name_en AS commodity, c.name_sn, u.display_name AS posted_by
             FROM listings l
             JOIN commodities c ON c.id = l.commodity_id
             LEFT JOIN users u ON u.id = l.user_id
             WHERE l.status = ?"""
    params: list = [status]
    if type:
        sql += " AND l.type = ?"; params.append(type)
    if commodity_id:
        sql += " AND l.commodity_id = ?"; params.append(commodity_id)
    if district:
        sql += " AND l.district = ?"; params.append(district)
    sql += " ORDER BY l.created_at DESC LIMIT 100"
    return q(sql, params)


@router.post("")
def create(body: ListingIn):
    lid = execute("""INSERT INTO listings
        (type, user_id, commodity_id, quantity, unit, price, currency,
         district, description, description_lang)
        VALUES (?,?,?,?,?,?,?,?,?,?)""",
        (body.type, body.user_id, body.commodity_id, body.quantity, body.unit,
         body.price, body.currency, body.district, body.description,
         body.description_lang))
    return {"id": lid, "status": "open"}


@router.get("/{listing_id}/matches")
def matches(listing_id: int):
    """Rule-based v1: opposite-type listings, same commodity,
    scored by price fit (60%) + same-district bonus (40%)."""
    base = q1("SELECT * FROM listings WHERE id = ?", (listing_id,))
    if not base:
        raise HTTPException(404, "listing not found")
    opposite = "demand" if base["type"] == "supply" else "supply"
    candidates = q("""SELECT l.*, c.name_en AS commodity, u.display_name AS posted_by
                      FROM listings l
                      JOIN commodities c ON c.id = l.commodity_id
                      LEFT JOIN users u ON u.id = l.user_id
                      WHERE l.type = ? AND l.commodity_id = ? AND l.status = 'open'
                        AND l.id != ?""",
                   (opposite, base["commodity_id"], listing_id))
    scored = []
    for cand in candidates:
        price_score = 0.5
        if base["price"] and cand["price"]:
            # supply wants price >= ask; demand wants price <= offer
            supply_p = base["price"] if base["type"] == "supply" else cand["price"]
            demand_p = cand["price"] if base["type"] == "supply" else base["price"]
            if demand_p >= supply_p:
                price_score = 1.0                      # deal clears
            else:
                gap = (supply_p - demand_p) / supply_p
                price_score = max(0.0, 1.0 - gap * 3)  # fades fast with gap
        district_score = 1.0 if cand["district"] == base["district"] else 0.3
        cand["score"] = round(0.6 * price_score + 0.4 * district_score, 2)
        scored.append(cand)
    scored.sort(key=lambda x: -x["score"])
    return scored[:10]
