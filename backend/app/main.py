"""Musika API — agricultural market intelligence (prototype, demonstration data)."""
import sqlite3
import subprocess
import sys
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Build the demo database on first boot (needed on ephemeral hosts like Render)
_here = Path(__file__).parent.parent
_db = _here / "musika.db"
if not _db.exists():
    conn = sqlite3.connect(_db)
    conn.executescript(open(_here / "data" / "schema.sql").read())
    conn.executescript(open(_here / "data" / "commodities_v2.sql").read())
    conn.commit()
    conn.close()
    subprocess.run([sys.executable, str(_here / "data" / "seed_demo_data.py"), str(_db)])

from .routers import prices, listings, incidents, advisor, stats  # noqa: E402

app = FastAPI(title="Musika API", version="0.1.0",
              description="Prototype — runs on labeled demonstration data.")

app.add_middleware(CORSMiddleware, allow_origins=["*"],
                   allow_methods=["*"], allow_headers=["*"])

app.include_router(prices.router)
app.include_router(listings.router)
app.include_router(incidents.router)
app.include_router(advisor.router)
app.include_router(stats.router)


@app.get("/")
def root():
    return {"service": "musika-api", "status": "ok",
            "note": "demonstration data"}