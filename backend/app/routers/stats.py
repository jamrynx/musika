"""Platform stats — real counts for the dashboard stat strip."""
from fastapi import APIRouter
from ..db import q

router = APIRouter(tags=["stats"])


@router.get("/stats")
def stats():
    one = lambda sql: q(sql)[0]["n"]  # noqa: E731
    return {
        "price_reports": one("SELECT COUNT(*) AS n FROM price_reports"),
        "reports_today": one(
            "SELECT COUNT(*) AS n FROM price_reports WHERE date(reported_at)=date('now')"),
        "active_listings": one(
            "SELECT COUNT(*) AS n FROM listings WHERE status='open'"),
        "markets_tracked": one("SELECT COUNT(*) AS n FROM markets"),
        "commodities_tracked": one("SELECT COUNT(*) AS n FROM commodities"),
        "districts_reporting": one(
            "SELECT COUNT(DISTINCT district) AS n FROM listings WHERE status='open'"),
        "active_alerts": one(
            """SELECT COUNT(*) AS n FROM (
                 SELECT district FROM incident_reports
                 WHERE reported_at >= date('now','-14 days')
                 GROUP BY district, incident_type HAVING COUNT(*) >= 3)"""),
        "incident_reports_30d": one(
            "SELECT COUNT(*) AS n FROM incident_reports WHERE reported_at >= date('now','-30 days')"),
    }
