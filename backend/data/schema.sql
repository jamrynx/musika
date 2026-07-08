-- Musika / Dura — core schema (SQLite-compatible; portable to Postgres)
-- Prototype scope: prices, listings, matching, incidents, users, trust.
-- Corpus-ready: all user-generated text carries language + consent flags.

PRAGMA foreign_keys = ON;

-- ============ Reference data ============

CREATE TABLE markets (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,                 -- e.g. 'Mbare Musika'
    town TEXT NOT NULL,                 -- e.g. 'Harare'
    district TEXT,
    province TEXT,
    latitude REAL,
    longitude REAL
);

CREATE TABLE commodities (
    id INTEGER PRIMARY KEY,
    name_en TEXT NOT NULL,              -- 'Tomatoes'
    name_sn TEXT,                       -- 'Madomasi'
    name_nd TEXT,                       -- Ndebele name (fill later)
    category TEXT NOT NULL CHECK (category IN ('crop','livestock','poultry','other')),
    default_unit TEXT NOT NULL          -- 'kg' | 'crate' | 'bucket' | 'each' | 'tonne'
);

-- Informal markets price by crate/bucket/heap; keep conversions explicit.
CREATE TABLE unit_conversions (
    id INTEGER PRIMARY KEY,
    commodity_id INTEGER NOT NULL REFERENCES commodities(id),
    unit TEXT NOT NULL,                 -- 'crate'
    kg_equivalent REAL NOT NULL,        -- e.g. tomato crate ~ 24 kg (verify locally!)
    UNIQUE (commodity_id, unit)
);

-- ============ Users & trust ============

CREATE TABLE users (
    id INTEGER PRIMARY KEY,
    phone TEXT UNIQUE,                  -- primary identity in this market
    display_name TEXT,
    role TEXT NOT NULL DEFAULT 'user'
        CHECK (role IN ('user','farmer','buyer','price_agent','admin')),
    home_district TEXT,
    preferred_language TEXT DEFAULT 'en' CHECK (preferred_language IN ('en','sn','nd')),
    reputation_score REAL NOT NULL DEFAULT 0.5,   -- 0..1, updated by scoring job
    corpus_consent INTEGER NOT NULL DEFAULT 0,    -- 1 = text may join future language corpus
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

-- ============ Prices ============

-- Raw submissions. NEVER edited or deleted; corrections are new rows.
CREATE TABLE price_reports (
    id INTEGER PRIMARY KEY,
    commodity_id INTEGER NOT NULL REFERENCES commodities(id),
    market_id INTEGER NOT NULL REFERENCES markets(id),
    price REAL NOT NULL,                -- in currency below, per unit below
    currency TEXT NOT NULL DEFAULT 'USD' CHECK (currency IN ('USD','ZiG')),
    unit TEXT NOT NULL,
    price_per_kg REAL,                  -- normalized via unit_conversions at insert time
    source_tier INTEGER NOT NULL CHECK (source_tier IN (1,2,3)),
        -- 1 = verified price agent, 2 = completed platform transaction, 3 = crowd
    reporter_id INTEGER REFERENCES users(id),
    reported_at TEXT NOT NULL DEFAULT (datetime('now')),
    flagged INTEGER NOT NULL DEFAULT 0, -- set by anomaly job; excluded from medians
    flag_reason TEXT,                   -- 'outlier' | 'burst' | 'location_mismatch'
    raw_note TEXT,                      -- free text from reporter, if any
    raw_note_lang TEXT                  -- 'en' | 'sn' | 'nd' (corpus tag)
);
CREATE INDEX idx_pr_lookup ON price_reports(commodity_id, market_id, reported_at);

-- Published daily reference prices (what the dashboard reads).
CREATE TABLE reference_prices (
    id INTEGER PRIMARY KEY,
    commodity_id INTEGER NOT NULL REFERENCES commodities(id),
    market_id INTEGER NOT NULL REFERENCES markets(id),
    price_date TEXT NOT NULL,           -- 'YYYY-MM-DD'
    median_price_kg REAL NOT NULL,      -- weighted median of unflagged reports, per kg USD
    report_count INTEGER NOT NULL,
    published INTEGER NOT NULL DEFAULT 0,  -- 0 until report_count >= MIN_REPORTS (start: 3)
    UNIQUE (commodity_id, market_id, price_date)
);

-- ============ Marketplace ============

CREATE TABLE listings (
    id INTEGER PRIMARY KEY,
    type TEXT NOT NULL CHECK (type IN ('supply','demand')),
    user_id INTEGER NOT NULL REFERENCES users(id),
    commodity_id INTEGER NOT NULL REFERENCES commodities(id),
    quantity REAL NOT NULL,
    unit TEXT NOT NULL,
    quantity_kg REAL,                   -- normalized
    price REAL,                         -- ask (supply) or offer (demand); NULL = negotiable
    currency TEXT NOT NULL DEFAULT 'USD',
    district TEXT NOT NULL,
    latitude REAL,
    longitude REAL,
    description TEXT,                   -- free text (corpus source)
    description_lang TEXT,
    status TEXT NOT NULL DEFAULT 'open'
        CHECK (status IN ('open','matched','completed','expired','withdrawn')),
    available_from TEXT,                -- for future harvests
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    expires_at TEXT
);
CREATE INDEX idx_listings ON listings(commodity_id, type, status);

CREATE TABLE matches (
    id INTEGER PRIMARY KEY,
    supply_listing_id INTEGER NOT NULL REFERENCES listings(id),
    demand_listing_id INTEGER NOT NULL REFERENCES listings(id),
    score REAL NOT NULL,                -- price fit + distance, rule-based v1
    status TEXT NOT NULL DEFAULT 'proposed'
        CHECK (status IN ('proposed','accepted','rejected','completed')),
    agreed_price REAL,                  -- when completed -> emits a tier-2 price_report
    agreed_quantity_kg REAL,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    completed_at TEXT
);

-- ============ Threat surveillance ============

CREATE TABLE incident_reports (
    id INTEGER PRIMARY KEY,
    reporter_id INTEGER REFERENCES users(id),
    incident_type TEXT NOT NULL CHECK (incident_type IN ('pest','disease','other')),
    target_type TEXT NOT NULL CHECK (target_type IN ('crop','livestock','poultry')),
    commodity_id INTEGER REFERENCES commodities(id),   -- affected crop/animal if known
    suspected_name TEXT,                -- 'fall armyworm' — reporter's words, not a diagnosis
    symptoms TEXT NOT NULL,             -- free text (corpus source)
    symptoms_lang TEXT,
    district TEXT NOT NULL,
    latitude REAL,
    longitude REAL,
    reported_at TEXT NOT NULL DEFAULT (datetime('now')),
    verified INTEGER NOT NULL DEFAULT 0 -- flipped when corroborated / extension-confirmed
);
CREATE INDEX idx_incidents ON incident_reports(district, incident_type, reported_at);

-- ============ Advisor log (also the future corpus) ============

CREATE TABLE advisor_queries (
    id INTEGER PRIMARY KEY,
    user_id INTEGER REFERENCES users(id),
    question TEXT NOT NULL,
    question_lang TEXT,
    answer TEXT NOT NULL,
    grounded_on TEXT,                   -- JSON: which reference_prices/listings fed the answer
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

-- ============ Seed: markets & commodities ============

INSERT INTO markets (name, town, province) VALUES
 ('Mbare Musika','Harare','Harare'),
 ('Bulawayo Vegetable Market','Bulawayo','Bulawayo'),
 ('Sakubva Market','Mutare','Manicaland'),
 ('Gweru Kudzanai Market','Gweru','Midlands');

INSERT INTO commodities (name_en, name_sn, category, default_unit) VALUES
 ('Tomatoes','Madomasi','crop','crate'),
 ('Maize (grain)','Chibage','crop','bucket'),
 ('Onions','Hanyanisi','crop','kg'),
 ('Cabbages','Kabichi','crop','each'),
 ('Potatoes','Mbatatisi','crop','pocket'),
 ('Leafy greens (covo/rape)','Muriwo','crop','bundle'),
 ('Groundnuts','Nzungu','crop','bucket'),
 ('Sugar beans','Bhinzi','crop','bucket'),
 ('Broiler chicken (live)','Huku','poultry','each'),
 ('Eggs','Mazai','poultry','crate'),
 ('Goat (live)','Mbudzi','livestock','each'),
 ('Road-runner chicken','Huku dzechivanhu','poultry','each');

-- NOTE: verify local unit conversions with your on-the-ground contacts before
-- inserting into unit_conversions — crate/bucket/pocket weights vary by market.
