"""All filtering, averages and fact checks are done here with pandas / python, never by the AI."""
import re
import pandas as pd

REQUIRED = ["listing_id", "locality", "bhk", "area_sqft", "price_lakhs", "furnishing", "amenities"]
FURN = ["Unfurnished", "Semi", "Full"]
KEYWORDS = {"swimming pool": ["pool"], "gym": ["gym", "fitness"], "lift": ["lift", "elevator"],
            "power backup": ["power backup", "backup", "generator"], "parking": ["parking"],
            "security": ["security", "guard"], "clubhouse": ["clubhouse", "club house"], "garden": ["garden"],
            "play area": ["play area", "playground"], "terrace": ["terrace"], "balcony": ["balcony"],
            "cctv": ["cctv", "surveillance"], "modular kitchen": ["modular kitchen"], "gated entry": ["gated"]}
EXTRA_WORDS = ["school", "schools", "hospital", "mall", "metro", "airport", "beach", "park", "sea", "view",
               "river", "lake", "temple", "restaurant", "market", "highway", "railway"]
FUTURE = ["appreciation", "appreciate", "returns", "roi", "investment", "future", "growth", "profit",
          "resale", "lucrative", "price rise", "will rise", "double"]
BIASED = ["community", "caste", "religion", "hindu", "muslim", "christian", "jain", "bachelor", "bachelors",
          "family", "families", "couples"]

def load_csv(file):
    try:
        df = pd.read_csv(file, dtype={"amenities": str})
    except Exception:
        raise ValueError("The file is empty or is not a valid CSV.")
    df.columns = df.columns.str.strip().str.lower()
    missing = [c for c in REQUIRED if c not in df.columns]
    if missing:
        raise ValueError("Missing columns: " + ", ".join(missing))
    total = len(df)
    for c in ["bhk", "area_sqft", "price_lakhs"]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df["amenities"] = df["amenities"].fillna("").astype(str).str.strip()
    df["locality"] = df["locality"].astype(str).str.strip()
    df["furnishing"] = df["furnishing"].astype(str).str.strip().str.title()
    df = df.dropna(subset=["listing_id", "bhk", "area_sqft", "price_lakhs"])
    df = df[(df["area_sqft"] > 0) & (df["price_lakhs"] > 0)].copy()
    if df.empty:
        raise ValueError("The file has no valid rows.")
    df["bhk"] = df["bhk"].astype(int)
    df["listing_id"] = df["listing_id"].astype(str)
    return df.reset_index(drop=True), total - len(df)

def add_metrics(df):
    """Price per sq ft, locality average and difference, all by pandas."""
    out = df.copy()
    out["price_per_sqft"] = (out["price_lakhs"] * 100000 / out["area_sqft"]).round(0)
    out["locality_avg"] = out.groupby("locality")["price_per_sqft"].transform("mean").round(0)
    out["locality_count"] = out.groupby("locality")["price_per_sqft"].transform("count")
    out["diff_pct"] = ((out["price_per_sqft"] - out["locality_avg"]) / out["locality_avg"] * 100).round(1)
    return out

def locality_table(df):
    t = df.groupby("locality")["price_per_sqft"].agg(["mean", "count"]).round(0)
    t.columns = ["avg_price_per_sqft", "listings"]
    return t.sort_values("avg_price_per_sqft")

def amenities_of(text):
    return [a.strip() for a in str(text).split(";") if a.strip()]

def amenity_vocab(df):
    return sorted({a.lower() for t in df["amenities"] for a in amenities_of(t)})

def clean_filters(raw, df):
    """Checks the AI's JSON against the real data. Returns (filters, notes)."""
    f, notes = {}, []
    if not isinstance(raw, dict):
        raise ValueError("AI returned invalid filters.")
    try:
        if raw.get("bhk") is not None and int(raw["bhk"]) in (1, 2, 3, 4):
            f["bhk"] = int(raw["bhk"])
    except (TypeError, ValueError):
        notes.append("Ignored an invalid BHK value.")
    for key in ("max_price", "min_price"):
        try:
            if raw.get(key) is not None and float(raw[key]) > 0:
                f[key] = float(raw[key])
        except (TypeError, ValueError):
            notes.append(f"Ignored an invalid {key.replace('_', ' ')}.")
    loc = raw.get("locality")
    if loc:
        match = {l.lower(): l for l in df["locality"].unique()}.get(str(loc).strip().lower())
        if match: f["locality"] = match
        else: notes.append(f"Locality '{loc}' is not in the data, so it was ignored.")
    fu = str(raw.get("furnishing") or "").lower().replace("-", " ")
    if fu:
        fu = "Unfurnished" if "unfurn" in fu else "Semi" if "semi" in fu else "Full" if "full" in fu or "furn" in fu else ""
        if fu: f["furnishing"] = fu
    vocab = {a.lower(): a for a in amenity_vocab(df)}
    ams = [vocab[str(a).lower()] for a in (raw.get("amenities") or []) if str(a).lower() in vocab]
    if ams: f["amenities"] = ams
    return f, notes

def apply_filters(df, f):
    out = df
    if "bhk" in f: out = out[out["bhk"] == f["bhk"]]
    if "max_price" in f: out = out[out["price_lakhs"] <= f["max_price"]]
    if "min_price" in f: out = out[out["price_lakhs"] >= f["min_price"]]
    if "locality" in f: out = out[out["locality"].str.lower() == f["locality"].lower()]
    if "furnishing" in f: out = out[out["furnishing"] == f["furnishing"]]
    for a in f.get("amenities", []):
        out = out[out["amenities"].str.lower().str.contains(a.lower(), regex=False)]
    return out

def describe_filters(f):
    names = {"bhk": "{} BHK", "max_price": "up to Rs {:g} L", "min_price": "from Rs {:g} L",
             "locality": "{}", "furnishing": "{} furnishing"}
    chips = [names[k].format(v) for k, v in f.items() if k in names]
    return chips + [a for a in f.get("amenities", [])]

def listing_facts(row):
    return {"locality": row["locality"], "bhk": int(row["bhk"]), "area_sqft": int(row["area_sqft"]),
            "price_lakhs": float(row["price_lakhs"]), "furnishing": row["furnishing"],
            "amenities": amenities_of(row["amenities"]) or "none listed"}

def _has(text, word):
    return re.search(r"\b" + re.escape(word) + r"\b", text) is not None

def check_description(text, row, df):
    """Returns a list of problems. Empty list means the description is accepted."""
    t, problems = text.lower(), []
    words = len(text.split())
    if not 60 <= words <= 80:
        problems.append(f"length is {words} words, it must be about 70")
    own = {a.lower() for a in amenities_of(row["amenities"])}
    own_kw = {k for a in own for k in KEYWORDS.get(a, [a])}
    for term in amenity_vocab(df):
        if term not in own and any(_has(t, k) for k in KEYWORDS.get(term, [term]) if k not in own_kw):
            problems.append(f"mentions '{term}' which is not in this listing")
    for w in EXTRA_WORDS:
        if _has(t, w): problems.append(f"mentions '{w}' which is not in this listing")
    for loc in df["locality"].unique():
        if loc.lower() != row["locality"].lower() and _has(t, loc.lower()):
            problems.append(f"mentions another locality '{loc}'")
    found, s = set(), t
    if "unfurnished" in s: found.add("Unfurnished"); s = s.replace("unfurnished", " ")
    if re.search(r"semi[- ]furnished", s): found.add("Semi"); s = re.sub(r"semi[- ]furnished", " ", s)
    if _has(s, "furnished"): found.add("Full")
    if found - {row["furnishing"]}:
        problems.append("states a furnishing level that is not in this listing")
    allowed = {float(row["bhk"]), float(row["area_sqft"]), float(row["price_lakhs"]), float(round(row["price_lakhs"]))}
    for n in re.findall(r"\d+(?:,\d{3})*(?:\.\d+)?", text):
        if float(n.replace(",", "")) not in allowed:
            problems.append(f"contains the number {n} which is not in this listing")
    for w in FUTURE:
        if w in t: problems.append(f"makes a future price or returns claim ('{w}')")
    for w in BIASED:
        if _has(t, w): problems.append(f"uses wording that may discriminate ('{w}')")
    return problems

def compare(row):
    """Above / below the locality average, decided by pandas numbers."""
    if row["locality_count"] < 2:
        return {"verdict": "Not enough data", "diff_pct": None}
    d = float(row["diff_pct"])
    return {"verdict": "At average" if abs(d) < 0.5 else "Above average" if d > 0 else "Below average", "diff_pct": d}
