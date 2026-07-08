"""Musika API — agricultural market intelligence (prototype, demonstration data)."""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .routers import prices, listings, incidents, advisor, stats

app = FastAPI(title="Musika API", version="0.1.0",
              description="Prototype — runs on labeled demonstration data.")

app.add_middleware(CORSMiddleware, allow_origins=["*"],
                   allow_methods=["*"], allow_headers=["*"])

app.include_router(prices.router)
app.include_router(listings.router)
app.include_router(incidents.router)
app.include_router(advisor.router)


@app.get("/")
def root():
    return {"service": "musika-api", "status": "ok",
            "note": "demonstration data"}
