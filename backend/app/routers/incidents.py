"""Incident reporting + district map + daily brief (EN/SN templates)."""
from fastapi import APIRouter
from pydantic import BaseModel, Field
from ..db import q, execute

router = APIRouter(tags=["incidents", "brief"])


class IncidentIn(BaseModel):
    reporter_id: int = 1
    incident_type: str = Field(pattern="^(pest|disease|other)$")
    target_type: str = Field(pattern="^(crop|livestock|poultry)$")
    commodity_id: int | None = None
    suspected_name: str | None = None
    symptoms: str
    symptoms_lang: str = "en"
    district: str


@router.post("/incidents")
def report(body: IncidentIn):
    iid = execute("""INSERT INTO incident_reports
        (reporter_id, incident_type, target_type, commodity_id, suspected_name,
         symptoms, symptoms_lang, district)
        VALUES (?,?,?,?,?,?,?,?)""",
        (body.reporter_id, body.incident_type, body.target_type,
         body.commodity_id, body.suspected_name, body.symptoms,
         body.symptoms_lang, body.district))
    # alert check: 3+ same-type reports in this district within 14 days
    n = q("""SELECT COUNT(*) AS n FROM incident_reports
             WHERE district = ? AND incident_type = ?
               AND reported_at >= date('now','-14 days')""",
          (body.district, body.incident_type))[0]["n"]
    return {"id": iid, "district_alert": n >= 3,
            "note": "Report logged. This is surveillance, not diagnosis — "
                    "contact your local AGRITEX officer or vet for confirmation."}


@router.get("/incidents/map")
def incident_map(days: int = 30):
    return q("""SELECT district, incident_type, target_type, suspected_name,
                       COUNT(*) AS reports, MAX(reported_at) AS latest
                FROM incident_reports
                WHERE reported_at >= date('now', ?)
                GROUP BY district, incident_type, suspected_name
                ORDER BY reports DESC""", (f"-{days} days",))


# ---------------- Daily brief ----------------

SN_NAMES = {}  # filled lazily from DB


def _sn(name_en: str) -> str:
    global SN_NAMES
    if not SN_NAMES:
        SN_NAMES = {r["name_en"]: (r["name_sn"] or r["name_en"])
                    for r in q("SELECT name_en, name_sn FROM commodities")}
    return SN_NAMES.get(name_en, name_en)


@router.get("/brief/today")
def brief(lang: str = "en", market_id: int = 1):
    movers = q("""
        WITH latest AS (
          SELECT commodity_id, median_price_kg AS p,
                 ROW_NUMBER() OVER (PARTITION BY commodity_id ORDER BY price_date DESC) rn
          FROM reference_prices WHERE market_id=? AND published=1),
        prior AS (
          SELECT commodity_id, median_price_kg AS p,
                 ROW_NUMBER() OVER (PARTITION BY commodity_id ORDER BY price_date DESC) rn
          FROM reference_prices WHERE market_id=? AND published=1
            AND price_date <= date('now','-7 days'))
        SELECT c.name_en, ROUND((l.p-w.p)/w.p*100,1) AS pct
        FROM latest l JOIN prior w ON w.commodity_id=l.commodity_id AND w.rn=1
        JOIN commodities c ON c.id=l.commodity_id
        WHERE l.rn=1 AND ABS((l.p-w.p)/w.p) > 0.05
        ORDER BY ABS(pct) DESC LIMIT 3""", (market_id, market_id))
    market = q("SELECT name, town FROM markets WHERE id=?", (market_id,))[0]
    alerts = q("""SELECT district, suspected_name, COUNT(*) n FROM incident_reports
                  WHERE reported_at >= date('now','-14 days')
                  GROUP BY district, suspected_name HAVING n >= 3""")
    unfilled = q("""SELECT c.name_en, l.quantity, l.unit, l.district
                    FROM listings l JOIN commodities c ON c.id=l.commodity_id
                    WHERE l.type='demand' AND l.status='open'
                    ORDER BY l.created_at DESC LIMIT 2""")

    lines = []
    for m in movers:
        if lang == "sn":
            verb = "wakakwira" if m["pct"] > 0 else "wakadzika"
            lines.append(f"Mutengo we{_sn(m['name_en']).lower()} {verb} "
                         f"ne{abs(m['pct'])}% ku{market['town']} svondo rino.")
        else:
            verb = "rose" if m["pct"] > 0 else "fell"
            lines.append(f"{m['name_en']} prices {verb} {abs(m['pct'])}% "
                         f"in {market['town']} this week.")
    for a in alerts:
        if lang == "sn":
            lines.append(f"Yambiro: mishumo {a['n']} ye{a['suspected_name']} "
                         f"kudunhu re{a['district']}.")
        else:
            lines.append(f"Alert: {a['n']} reports of {a['suspected_name']} "
                         f"in {a['district']} district.")
    for u in unfilled:
        if lang == "sn":
            lines.append(f"{_sn(u['name_en'])} inodiwa: {u['quantity']:g} "
                         f"{u['unit']}, ku{u['district']}.")
        else:
            lines.append(f"Unfilled demand: {u['quantity']:g} {u['unit']} "
                         f"of {u['name_en'].lower()} in {u['district']}.")
    return {"date": q("SELECT date('now') AS d")[0]["d"], "lang": lang,
            "lines": lines}
