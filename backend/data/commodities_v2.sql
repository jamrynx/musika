-- Musika commodities seed v2 — expanded catalog with product FORM.
-- Replaces the commodities table + seed in musika-schema.sql.
-- A "product" = commodity + form. Fresh vs dried vs green vs live are
-- separate price series (AMA's own bulletin prices them separately).

DROP TABLE IF EXISTS commodities;
CREATE TABLE commodities (
    id INTEGER PRIMARY KEY,
    name_en TEXT NOT NULL,
    name_sn TEXT,
    name_nd TEXT,                       -- fill with a Ndebele speaker later
    category TEXT NOT NULL CHECK (category IN
        ('vegetable','grain','legume_nut','tuber','fruit','oilseed_industrial',
         'livestock','poultry','meat','fish','other_protein')),
    form TEXT NOT NULL DEFAULT 'fresh' CHECK (form IN
        ('fresh','green','dried','live','meat','processed')),
    default_unit TEXT NOT NULL,
    UNIQUE (name_en, form)
);

-- ============ Vegetables (leafy + fruiting) ============
INSERT INTO commodities (name_en, name_sn, category, form, default_unit) VALUES
 ('Tomatoes','Madomasi','vegetable','fresh','crate'),
 ('Rape','Rape/Muriwo','vegetable','fresh','bundle'),
 ('Covo','Covo','vegetable','fresh','bundle'),
 ('Tsunga','Tsunga','vegetable','fresh','bundle'),
 ('Cabbage','Kabichi','vegetable','fresh','each'),
 ('Onion (fresh)','Hanyanisi nyoro','vegetable','fresh','bunch'),
 ('Onion (dried)','Hanyanisi','vegetable','dried','kg'),
 ('Carrots','Makarotsi','vegetable','fresh','bunch'),
 ('Green pepper','Mhiripiri yamagreen','vegetable','fresh','kg'),
 ('Okra','Derere','vegetable','fresh','5L tin'),
 ('Cucumber','Magaka','vegetable','fresh','each'),
 ('Lettuce','Lettuce','vegetable','fresh','bunch'),
 ('Broccoli','Broccoli','vegetable','fresh','each'),
 ('Garlic','Gariki','vegetable','fresh','kg'),
 ('Ginger','Tsangamidzi','vegetable','fresh','kg'),
 ('Dried vegetables (mufushwa)','Mufushwa','vegetable','dried','kg'),
 ('Pumpkin','Nhanga','vegetable','fresh','each'),
 ('Pumpkin leaves','Muboora','vegetable','fresh','bundle'),
 ('Butternut','Butternut','vegetable','fresh','kg');

-- ============ Grains ============
INSERT INTO commodities (name_en, name_sn, category, form, default_unit) VALUES
 ('Maize grain','Chibage','grain','dried','bucket'),
 ('Green mealies','Chibage chinyoro','grain','green','each'),
 ('Pearl millet','Mhunga','grain','dried','bucket'),
 ('Finger millet (rapoko)','Rukweza','grain','dried','bucket'),
 ('Sorghum','Mapfunde','grain','dried','bucket'),
 ('Rice (local)','Mupunga','grain','dried','kg'),
 ('Wheat','Gorosi','grain','dried','bucket');

-- ============ Legumes & nuts ============
INSERT INTO commodities (name_en, name_sn, category, form, default_unit) VALUES
 ('Groundnuts (shelled)','Nzungu','legume_nut','dried','bucket'),
 ('Groundnuts (fresh/boiled-type)','Nzungu nyoro','legume_nut','green','bucket'),
 ('Bambara nuts (roundnuts)','Nyimo','legume_nut','dried','bucket'),
 ('Cowpeas','Nyemba','legume_nut','dried','bucket'),
 ('Sugar beans','Bhinzi','legume_nut','dried','bucket'),
 ('Peas','Peas','legume_nut','fresh','kg');

-- ============ Tubers ============
INSERT INTO commodities (name_en, name_sn, category, form, default_unit) VALUES
 ('Potatoes','Mbatatisi','tuber','fresh','pocket'),
 ('Sweet potatoes','Mbambaira','tuber','fresh','bucket'),
 ('Madhumbe (taro)','Madhumbe','tuber','fresh','bucket');

-- ============ Fruit ============
INSERT INTO commodities (name_en, name_sn, category, form, default_unit) VALUES
 ('Watermelon','Vhitamera','fruit','fresh','each'),
 ('Bananas','Mabhanana','fruit','fresh','kg'),
 ('Mangoes','Mango','fruit','fresh','bucket'),
 ('Avocados','Avocado','fruit','fresh','each'),
 ('Oranges','Maranjisi','fruit','fresh','pocket');

-- ============ Oilseeds & industrial ============
INSERT INTO commodities (name_en, name_sn, category, form, default_unit) VALUES
 ('Sunflower seed','Sunflower','oilseed_industrial','dried','bucket'),
 ('Sugarcane','Nzimbe','oilseed_industrial','fresh','stick'),
 ('Paprika','Paprika','oilseed_industrial','dried','kg');

-- ============ Livestock & poultry (live) ============
INSERT INTO commodities (name_en, name_sn, category, form, default_unit) VALUES
 ('Broiler chicken','Huku','poultry','live','each'),
 ('Road-runner chicken','Huku dzechivanhu','poultry','live','each'),
 ('Eggs','Mazai','poultry','fresh','crate'),
 ('Goat','Mbudzi','livestock','live','each'),
 ('Sheep','Hwai','livestock','live','each'),
 ('Cattle','Mombe','livestock','live','each'),
 ('Pig','Nguruve','livestock','live','each');

-- ============ Meat (per kg, market/butchery) ============
INSERT INTO commodities (name_en, name_sn, category, form, default_unit) VALUES
 ('Beef','Nyama yemombe','meat','meat','kg'),
 ('Goat meat','Nyama yembudzi','meat','meat','kg'),
 ('Pork','Nyama yenguruve','meat','meat','kg'),
 ('Chicken (dressed)','Huku yakachekwa','meat','meat','kg');

-- ============ Fish & other protein ============
INSERT INTO commodities (name_en, name_sn, category, form, default_unit) VALUES
 ('Kapenta (dried)','Matemba','fish','dried','kg'),
 ('Bream/tilapia (fresh)','Hove','fish','fresh','kg'),
 ('Dried bream','Hove dzakaomeswa','fish','dried','kg'),
 ('Mopani worms','Madora','other_protein','dried','20L bucket');

-- PROTOTYPE NOTE:
-- Full catalog lives in the listings marketplace (any product can be listed).
-- The price DASHBOARD should track only ~12-15 headline products with daily
-- reference prices — the ones AMA/eMKambo publish, so your sample data can be
-- anchored to real published numbers:
--   tomatoes, potatoes, cabbage, onion(dried), covo, carrots, butternut,
--   sweet potatoes, maize grain, sugar beans, broiler(live), eggs,
--   goat(live), kapenta(dried), beef.
-- Everything else shows listing-derived prices when listings exist.
