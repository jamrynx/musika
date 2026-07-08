"""
Musika demo-data generator.
Populates the database with clearly-labeled DEMONSTRATION data:
  - 90 days of daily price reports + reference prices for headline products
  - realistic market spreads, trends, noise, and one supply-shock event
  - open supply/demand listings across districts
  - pest/disease incident reports (clustered, like a real outbreak)
  - sample users (farmers, buyers, price agents)

Usage:
  python seed_demo_data.py musika.db
(assumes musika-schema.sql + musika-commodities-v2.sql already applied)

IMPORTANT — anchors below are PLACEHOLDER ballpark values. Before the demo,
spend one evening checking them against AMA bulletins, eMKambo posts, and
farming WhatsApp groups, and adjust. Numbers that ring true to a judge who
shops at Mbare are the whole point.
"""

import sqlite3, sys, random, math, json
from datetime import date, timedelta

random.seed(42)
DAYS = 90
TODAY = date.today()

# Headline products: name_en -> (anchor USD price per DEFAULT UNIT at Mbare,
#                                daily volatility, 90-day trend multiplier)
# trend > 1.0 means price drifts up over the window.
ANCHORS = {
    "Tomatoes":            (8.00, 0.06, 1.15),   # per crate
    "Potatoes":            (7.00, 0.03, 1.05),   # per pocket
    "Cabbage":             (0.50, 0.04, 1.00),   # each
    "Onion (dried)":       (1.10, 0.04, 0.92),   # per kg (glut scenario)
    "Covo":                (0.50, 0.05, 1.00),   # per bundle
    "Carrots":             (0.80, 0.05, 1.03),   # per bunch
    "Butternut":           (0.90, 0.04, 1.00),   # per kg
    "Sweet potatoes":      (4.00, 0.04, 1.08),   # per bucket
    "Maize grain":         (6.00, 0.02, 1.02),   # per bucket
    "Sugar beans":        (28.00, 0.03, 1.04),   # per bucket
    "Broiler chicken":     (5.50, 0.03, 1.00),   # each, live
    "Eggs":                (4.20, 0.02, 1.03),   # per crate
    "Goat":               (45.00, 0.04, 1.02),   # each, live
    "Kapenta (dried)":     (6.50, 0.03, 1.06),   # per kg
    "Beef":                (5.00, 0.02, 1.01),   # per kg
}

# Market price multipliers vs Mbare (transport/scarcity spreads) + noise.
MARKET_FACTOR = {
    "Mbare Musika": 1.00,
    "Bulawayo Vegetable Market": 1.08,
    "Sakubva Market": 0.88,          # producing region -> cheaper produce
    "Gweru Kudzanai Market": 1.03,
}

DISTRICTS = ["Harare","Bulawayo","Mutare","Gweru","Bindura","Marondera",
             "Chinhoyi","Masvingo","Gokwe","Chipinge","Mount Darwin","Hwedza"]

FIRST = ["Tendai","Rudo","Blessing","Nyasha","Tapiwa","Chipo","Farai","Sipho",
         "Thandiwe","Kudzai","Tinashe","Nomsa","Munyaradzi","Rutendo","Simba"]
LAST  = ["Moyo","Ncube","Chirwa","Mutasa","Dube","Sibanda","Chikwanha","Marufu",
         "Gumbo","Mhlanga","Zhou","Makoni","Nyathi","Chigumba","Mavhunga"]

def main(db_path):
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON")
    cur = conn.cursor()
    # auto-apply schema + commodities if the DB is empty
    tables = {r[0] for r in cur.execute(
        "SELECT name FROM sqlite_master WHERE type='table'")}
    here = __file__.rsplit("seed_demo_data.py", 1)[0]
    if "markets" not in tables:
        conn.executescript(open(here + "schema.sql").read())
        conn.executescript(open(here + "commodities_v2.sql").read())
        conn.commit()
    markets = {name: mid for mid, name in
               cur.execute("SELECT id, name FROM markets")}
    commodities = {name: (cid, unit) for cid, name, unit in
                   cur.execute("SELECT id, name_en, default_unit FROM commodities")}

    # ---- users: 30 farmers, 12 buyers, 4 price agents ----
    users = []
    def add_user(role, district):
        name = f"{random.choice(FIRST)} {random.choice(LAST)}"
        phone = f"+2637{random.randint(10000000, 79999999)}"
        cur.execute("""INSERT INTO users (phone, display_name, role, home_district,
                       preferred_language, reputation_score)
                       VALUES (?,?,?,?,?,?)""",
                    (phone, name, role, district,
                     random.choice(["en","sn","sn"]), round(random.uniform(0.4, 0.9), 2)))
        return cur.lastrowid
    for _ in range(30): users.append(add_user("farmer", random.choice(DISTRICTS)))
    buyers = [add_user("buyer", random.choice(DISTRICTS[:6])) for _ in range(12)]
    agents = {m: add_user("price_agent", t) for m, t in
              [("Mbare Musika","Harare"),("Bulawayo Vegetable Market","Bulawayo"),
               ("Sakubva Market","Mutare"),("Gweru Kudzanai Market","Gweru")]}

    # ---- 90 days of prices ----
    # Supply shock: tomato glut hits Sakubva around day 60 (prices dip ~25%).
    n_reports = 0
    for product, (anchor, vol, trend) in ANCHORS.items():
        cid, unit = commodities[product]
        # National conditions (harvests, fuel, weather) move ALL markets together;
        # local noise is small, so cross-market spreads stay realistic.
        national = []
        w = 0.0
        for d in range(DAYS):
            w = w * 0.8 + random.gauss(0, vol)
            national.append(w)
        for mname, mid in markets.items():
            base = anchor * MARKET_FACTOR[mname]
            for d in range(DAYS):
                day = TODAY - timedelta(days=DAYS - 1 - d)
                trend_path = trend ** (d / (DAYS - 1))      # ends exactly at trend
                local = random.gauss(0, vol * 0.35)
                price = max(base * trend_path * (1 + national[d] + local), 0.05)
                shock = 1.0
                if product == "Tomatoes" and mname == "Sakubva Market" and 55 <= d <= 75:
                    shock = 0.75 + 0.25 * abs(d - 65) / 10   # V-shaped glut dip
                day_price = price * shock
                # 3-7 raw reports scattered around the day's price
                reports = []
                for _ in range(random.randint(3, 7)):
                    p = round(day_price * (1 + random.gauss(0, 0.05)), 2)
                    reports.append(p)
                    cur.execute("""INSERT INTO price_reports
                        (commodity_id, market_id, price, currency, unit, price_per_kg,
                         source_tier, reporter_id, reported_at)
                        VALUES (?,?,?,?,?,?,?,?,?)""",
                        (cid, mid, p, "USD", unit, None,
                         1 if random.random() < 0.6 else 3,
                         agents[mname], f"{day} {random.randint(7,16):02d}:00:00"))
                    n_reports += 1
                reports.sort()
                median = reports[len(reports)//2]
                cur.execute("""INSERT INTO reference_prices
                    (commodity_id, market_id, price_date, median_price_kg,
                     report_count, published) VALUES (?,?,?,?,?,1)""",
                    (cid, mid, day.isoformat(), median, len(reports)))

    # ---- listings: ~45 open supply/demand ----
    listing_products = list(ANCHORS.keys()) + ["Rape","Tsunga","Green mealies",
        "Bambara nuts (roundnuts)","Cowpeas","Groundnuts (shelled)","Mangoes",
        "Sweet potatoes","Road-runner chicken","Pumpkin"]
    qty_by_unit = {"crate":(5,60),"bucket":(5,100),"pocket":(10,80),"kg":(50,2000),
                   "each":(10,300),"bundle":(50,500),"bunch":(30,400),
                   "5L tin":(5,40),"stick":(50,500),"20L bucket":(2,20)}
    for _ in range(45):
        product = random.choice(listing_products)
        if product not in commodities: continue
        cid, unit = commodities[product]
        lo, hi = qty_by_unit.get(unit, (10, 200))
        anchor = ANCHORS.get(product, (random.uniform(0.5, 10), 0, 1))[0]
        is_supply = random.random() < 0.6
        cur.execute("""INSERT INTO listings
            (type, user_id, commodity_id, quantity, unit, price, currency,
             district, description, description_lang, status, created_at)
            VALUES (?,?,?,?,?,?,?,?,?,?, 'open', ?)""",
            ("supply" if is_supply else "demand",
             random.choice(users if is_supply else buyers),
             cid, random.randint(lo, hi), unit,
             round(anchor * random.uniform(0.85 if is_supply else 0.9,
                                           1.05 if is_supply else 1.15), 2),
             "USD", random.choice(DISTRICTS),
             f"{'Fresh from the field' if is_supply else 'Needed weekly, consistent supply'}. "
             f"Quality {'A' if random.random()<0.7 else 'B'}.",
             "en", (TODAY - timedelta(days=random.randint(0, 10))).isoformat()))

    # ---- incidents: armyworm cluster in Gokwe/Kwekwe belt + scattered others ----
    incidents = (
        [("pest","crop","Maize grain","fall armyworm",
          "Caterpillars eating whorls, ragged holes in leaves", d, dd)
         for d, dd in [("Gokwe",1),("Gokwe",2),("Gokwe",4),("Kwekwe",3),("Gokwe",6)]
        ] +
        [("disease","livestock","Cattle","theileriosis (January disease)",
          "Swollen lymph nodes, cattle weak and not eating","Mount Darwin",5),
         ("disease","poultry","Broiler chicken","suspected Newcastle",
          "Sudden deaths, twisted necks, greenish droppings","Marondera",8),
         ("pest","crop","Tomatoes","tomato leafminer (Tuta absoluta)",
          "Mines in leaves, larvae in fruit","Mutare",4)])
    for itype, ttype, cname, suspected, symptoms, district, days_ago in incidents:
        cid = commodities.get(cname, (None,))[0]
        cur.execute("""INSERT INTO incident_reports
            (reporter_id, incident_type, target_type, commodity_id, suspected_name,
             symptoms, symptoms_lang, district, reported_at)
            VALUES (?,?,?,?,?,?,?,?,?)""",
            (random.choice(users), itype, ttype, cid, suspected, symptoms, "en",
             district, (TODAY - timedelta(days=days_ago)).isoformat()))

    conn.commit()
    ref = cur.execute("SELECT count(*) FROM reference_prices").fetchone()[0]
    lst = cur.execute("SELECT count(*) FROM listings").fetchone()[0]
    inc = cur.execute("SELECT count(*) FROM incident_reports").fetchone()[0]
    print(f"Seeded: {n_reports} price reports, {ref} reference prices, "
          f"{lst} listings, {inc} incidents over {DAYS} days.")
    print("REMINDER: verify ANCHORS against current published prices, and label "
          "the UI 'demonstration data'.")

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "musika.db")
