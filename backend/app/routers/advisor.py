"""AI advisor — natural-language questions grounded in live platform data.

Uses any OpenAI-compatible LLM API (OpenAI, Groq, Gemini, OpenRouter...)
configured via .env. If no key is set or the call fails, falls back to a
deterministic data-grounded answer so the endpoint always works.

.env settings (backend/.env):
  LLM_API_KEY=your_key_here
  LLM_BASE_URL=https://api.groq.com/openai/v1        # Groq (free tier)
  LLM_MODEL=llama-3.3-70b-versatile
  # OpenAI:  LLM_BASE_URL=https://api.openai.com/v1   LLM_MODEL=gpt-4o-mini
  # Gemini:  LLM_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai
  #          LLM_MODEL=gemini-2.0-flash
"""
import os
import json
import httpx
from dotenv import load_dotenv
from fastapi import APIRouter
from pydantic import BaseModel
from ..db import q, execute

load_dotenv()  # reads backend/.env when uvicorn runs from backend/

router = APIRouter(prefix="/advisor", tags=["advisor"])

API_KEY = os.environ.get("LLM_API_KEY", "")
BASE_URL = os.environ.get("LLM_BASE_URL", "https://api.openai.com/v1")
MODEL = os.environ.get("LLM_MODEL", "gpt-4o-mini")

SYSTEM_PROMPT = """You are Musika's market advisor for Zimbabwean farmers and \
traders. You give personal advice, not market reports.

How to answer:
1. LEAD WITH THE RECOMMENDATION in the first sentence — a clear action for \
this specific person ("Sell in Bulawayo this week", "Hold your maize if you \
can store it", "Take the buyer offer in Harare").
2. Use the data as EVIDENCE for that recommendation, never as a list. Weave \
2-3 numbers into the reasoning: the price where they are vs the best market, \
the spread, the trend direction, a matching open listing.
3. MAKE IT PERSONAL. Use whatever the person tells you — their quantity, \
location, crop. If they say 2 tonnes, estimate their total gain from your \
recommendation in dollars ("roughly $180 more than selling locally, before \
transport"). If they gave no quantity or location, give the recommendation \
for the general case and ask ONE short follow-up to sharpen it.
4. Mention transport honestly: the gap must exceed transport cost to be \
worth it. If you don't know the transport cost, say the recommendation \
holds "if transport costs less than $X" using the spread.
5. If an open buyer listing fits their situation, point to it specifically \
as an opportunity they can act on now.
6. End with one concrete next step.

Style: warm, plain language, like a knowledgeable friend at the market — \
not a report. 4-7 sentences, no bullet points, no headers. Always answer \
in clear, simple English, even if the question is in Shona or Ndebele. \
Answer ONLY from the provided data; if the \
data doesn't cover the question, say so plainly and suggest what you CAN \
help with."""


class Ask(BaseModel):
    user_id: int = 1
    question: str
    lang: str = "en"


def _context() -> dict:
    """Ground truth handed to the model: latest prices, weekly trends, listings."""
    prices = q("""
        WITH latest AS (
          SELECT commodity_id, market_id, median_price_kg AS price, price_date,
                 ROW_NUMBER() OVER (PARTITION BY commodity_id, market_id
                                    ORDER BY price_date DESC) rn
          FROM reference_prices WHERE published=1)
        SELECT c.name_en AS commodity, m.name AS market, m.town,
               l.price, c.default_unit AS unit, l.price_date
        FROM latest l JOIN commodities c ON c.id=l.commodity_id
        JOIN markets m ON m.id=l.market_id WHERE l.rn=1""")
    week_change = q("""
        WITH latest AS (
          SELECT commodity_id, market_id, median_price_kg AS p,
                 ROW_NUMBER() OVER (PARTITION BY commodity_id, market_id
                                    ORDER BY price_date DESC) rn
          FROM reference_prices WHERE published=1),
        prior AS (
          SELECT commodity_id, market_id, median_price_kg AS p,
                 ROW_NUMBER() OVER (PARTITION BY commodity_id, market_id
                                    ORDER BY price_date DESC) rn
          FROM reference_prices
          WHERE published=1 AND price_date <= date('now','-7 days'))
        SELECT c.name_en AS commodity, m.town,
               ROUND((l.p-w.p)/w.p*100,1) AS change_7d_pct
        FROM latest l
        JOIN prior w ON w.commodity_id=l.commodity_id
                    AND w.market_id=l.market_id AND w.rn=1
        JOIN commodities c ON c.id=l.commodity_id
        JOIN markets m ON m.id=l.market_id
        WHERE l.rn=1 AND ABS((l.p-w.p)/w.p) > 0.03""")
    listings = q("""SELECT l.type, c.name_en AS commodity, l.quantity, l.unit,
                           l.price, l.district
                    FROM listings l JOIN commodities c ON c.id=l.commodity_id
                    WHERE l.status='open' LIMIT 40""")
    return {"prices": prices, "weekly_trends": week_change,
            "open_listings": listings}


@router.post("/ask")
def ask(body: Ask):
    ctx = _context()
    if API_KEY:
        try:
            r = httpx.post(
                f"{BASE_URL}/chat/completions",
                headers={"Authorization": f"Bearer {API_KEY}",
                         "content-type": "application/json"},
                json={"model": MODEL,
                      "messages": [
                          {"role": "system", "content": SYSTEM_PROMPT},
                          {"role": "user", "content":
                           f"Data: {json.dumps(ctx)}\n\nQuestion: {body.question}"}],
                      "max_tokens": 500},
                timeout=30)
            r.raise_for_status()
            answer = r.json()["choices"][0]["message"]["content"]
        except Exception as e:
            answer = _fallback(body.question, ctx) + f" (LLM unavailable: {e})"
    else:
        answer = _fallback(body.question, ctx)

    execute("""INSERT INTO advisor_queries
               (user_id, question, question_lang, answer, grounded_on)
               VALUES (?,?,?,?,?)""",
            (body.user_id, body.question, body.lang, answer,
             json.dumps({"prices": len(ctx["prices"]),
                         "listings": len(ctx["open_listings"])})))
    return {"answer": answer}


def _fallback(question: str, ctx: dict) -> str:
    """No-LLM answer: recommendation-first, numbers as evidence."""
    ql = question.lower()
    named = [p for p in ctx["prices"] if p["commodity"].lower().split(" (")[0] in ql]
    if not named:
        return ("I track prices and listings for major commodities across "
                "Mbare, Bulawayo, Sakubva and Gweru. Ask me about one, e.g. "
                "'Where should I sell my tomatoes?'")
    commodity = named[0]["commodity"]
    rows = sorted([p for p in ctx["prices"] if p["commodity"] == commodity],
                  key=lambda x: -x["price"])
    best, worst = rows[0], rows[-1]
    spread = best["price"] - worst["price"]
    demand = [l for l in ctx["open_listings"]
              if l["commodity"] == commodity and l["type"] == "demand"]
    out = (f"Sell in {best['town']} if transport allows — {commodity.lower()} "
           f"is fetching ${best['price']:.2f}/{best['unit']} there against "
           f"${worst['price']:.2f} in {worst['town']}, a gap of "
           f"${spread:.2f} per {best['unit']} in your favour. ")
    if demand:
        d = demand[0]
        out += (f"There's also an open buyer wanting {d['quantity']:g} "
                f"{d['unit']} in {d['district']}" +
                (f" at ${d['price']:.2f}" if d["price"] else "") +
                " — worth contacting first. ")
    out += (f"The move only pays if your transport costs less than "
            f"${spread:.2f} per {best['unit']}, so check your route cost "
            f"before committing.")
    return out