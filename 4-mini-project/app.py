import html, json, os
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components
from dotenv import load_dotenv
from groq import Groq
import logic as lg

load_dotenv()
st.set_page_config(page_title="Real Estate Listing Assistant", page_icon="🏠", layout="wide")
st.markdown("""
<style>
.stApp { background:#F7F1E8; color:#1B2A41; }
header[data-testid="stHeader"] { background:transparent; }
.hero { background:linear-gradient(120deg,#14213D,#274472); border-radius:20px; padding:26px 30px; color:#FCE9C9; margin-bottom:14px; }
.hero .t { font-size:34px; font-weight:700; }
.hs { display:inline-block; font-size:28px; animation:rise 2.4s ease-in-out infinite; }
@keyframes rise { 0%,100%{transform:translateY(0)} 50%{transform:translateY(-9px)} }
.card { background:#FFFDF9; border:1px solid #E2D2BC; border-left:6px solid #C8553D; border-radius:14px; padding:14px; margin-bottom:6px; transition:.25s; }
.card:hover { transform:translateY(-4px); box-shadow:0 10px 22px rgba(20,33,61,.15); }
.price { font-size:26px; font-weight:700; color:#14213D; }
.tag { display:inline-block; background:#EADFD0; border-radius:20px; padding:2px 10px; margin:2px; font-size:12px; }
.chip { display:inline-block; background:#14213D; color:#FCE9C9; border-radius:20px; padding:4px 14px; margin:3px; }
.up { color:#B3261E; font-weight:600; } .down { color:#1E7B4F; font-weight:600; }
.desc { background:#FFFDF9; border:2px dashed #C8553D; border-radius:14px; padding:16px; font-size:16px; line-height:1.6; }
.stButton button { background:#14213D; color:#FCE9C9; border-radius:10px; border:0; padding:8px 20px; }
.stTabs [data-baseweb="tab"] { font-size:17px; }
</style>
<div class="hero"><div class="t">🏠 Real Estate Listing Assistant</div>
<div>Find the right home, get a fact-only description, check the price. &nbsp;
<span class="hs">🏢</span><span class="hs" style="animation-delay:.3s">🏠</span><span class="hs" style="animation-delay:.6s">🏘️</span></div></div>
""", unsafe_allow_html=True)

def get_setting(name, default=None):
    try:
        if name in st.secrets:
            return st.secrets[name]
    except Exception:
        pass
    return os.getenv(name, default)

def call_groq(prompt_file, payload):
    key = get_setting("GROQ_API_KEY")
    if not key:
        raise ValueError("GROQ_API_KEY not found in .env or Streamlit Secrets.")
    with open(os.path.join(os.path.dirname(__file__), "prompts", prompt_file), encoding="utf-8") as f:
        system = f.read()
    res = Groq(api_key=key).chat.completions.create(
        model=get_setting("GROQ_MODEL", "openai/gpt-oss-20b"), temperature=0, reasoning_effort="low",
        messages=[{"role": "system", "content": system}, {"role": "user", "content": json.dumps(payload)}])
    return (res.choices[0].message.content or "").strip()

def ai_filters(sentence, df):
    payload = {"sentence": sentence, "allowed_localities": sorted(df["locality"].unique()),
               "allowed_furnishing": lg.FURN, "allowed_amenities": lg.amenity_vocab(df)}
    text = call_groq("filters.txt", payload)
    return lg.clean_filters(json.loads(text[text.find("{"):text.rfind("}") + 1]), df)

def ai_description(row, df):
    facts, fix = lg.listing_facts(row), ""
    for _ in range(3):
        text = call_groq("description.txt", {"facts": facts, "fix": fix}).strip().strip('"')
        problems = lg.check_description(text, row, df)
        if not problems:
            return text
        fix = "Rewrite it. Problems: " + "; ".join(problems)
    raise ValueError("The AI description was rejected 3 times: " + "; ".join(problems))

def card(r):
    up = r["diff_pct"] > 0
    badge = "" if r["locality_count"] < 2 else (
        f'<span class="{"up" if up else "down"}">{"▲" if up else "▼"} {abs(r["diff_pct"])}% {"above" if up else "below"} locality avg</span>')
    tags = "".join(f'<span class="tag">{html.escape(a)}</span>' for a in lg.amenities_of(r["amenities"])) or '<span class="tag">No amenities listed</span>'
    return (f'<div class="card"><small>{html.escape(r["listing_id"])}</small><br><b>{html.escape(r["locality"])}</b>'
            f'<div class="price">₹{r["price_lakhs"]:g} L</div>{int(r["bhk"])} BHK • {int(r["area_sqft"]):,} sq ft • {html.escape(r["furnishing"])}<br>'
            f'<b>₹{r["price_per_sqft"]:,.0f}</b> per sq ft<br>{badge}<br>{tags}</div>')

def pick(options, key):
    labels = {r.listing_id: f"{r.listing_id} | {r.bhk} BHK | {r.locality} | ₹{r.price_lakhs:g} L" for r in options.itertuples()}
    return options[options["listing_id"] == st.selectbox("Choose a listing", list(labels), format_func=labels.get, key=key)].iloc[0]

file = st.file_uploader("Agents: upload property_listings.csv", type=["csv"])
if file is None:
    st.stop()
if st.session_state.get("file_id") != file.file_id:
    st.session_state.clear()
    st.session_state.file_id = file.file_id
try:
    raw_df, skipped = lg.load_csv(file)
except ValueError as e:
    st.error(str(e))
    st.stop()
if skipped:
    st.warning(f"{skipped} row(s) with missing or invalid values were skipped.")
df = lg.add_metrics(raw_df)

st.subheader("Listings preview")
st.dataframe(raw_df, hide_index=True, height=250)
m = st.columns(3)
m[0].metric("Listings", len(df)); m[1].metric("Localities", df["locality"].nunique())
m[2].metric("Average ₹ per sq ft", f"{df['price_per_sqft'].mean():,.0f}")

tab1, tab2, tab3 = st.tabs(["🔎 Find homes", "✍️ Description", "📊 Price check"])

with tab1:
    sentence = st.text_input("Tell us what you need", placeholder="2 BHK in Velachery under 70 lakhs with parking")
    if st.button("✨ Get AI suggestions: Find homes"):
        if not sentence.strip():
            st.warning("Type your requirement first.")
        else:
            try:
                with st.spinner("Understanding your requirement..."):
                    st.session_state.filters = ai_filters(sentence, df)
            except json.JSONDecodeError:
                st.error("AI returned invalid JSON. Please try again.")
            except Exception as e:
                st.error(f"AI request failed: {e}")
    filters, notes = st.session_state.get("filters", ({}, []))
    for n in notes:
        st.info(n)
    st.markdown("".join(f'<span class="chip">{html.escape(c)}</span>' for c in lg.describe_filters(filters)) or "Showing all listings.", unsafe_allow_html=True)
    view = lg.apply_filters(df, filters)
    if view.empty:
        st.warning(f"No listings match. The cheapest listing is ₹{df['price_lakhs'].min():g} lakhs.")
    else:
        st.write(f"{len(view)} listing(s) found")
        shown = view.sort_values("price_lakhs").head(12)
        for start in range(0, len(shown), 3):
            for col, (_, r) in zip(st.columns(3), shown.iloc[start:start + 3].iterrows()):
                col.markdown(card(r), unsafe_allow_html=True)
        if len(view) > 12:
            st.caption("Showing the 12 cheapest matches.")
    options = view if not view.empty else df

with tab2:
    row = pick(options, "desc_pick")
    if st.button("✨ Get AI description (70 words)"):
        try:
            with st.spinner("Writing..."):
                st.session_state[f"desc_{row.listing_id}"] = ai_description(row, df)
            st.toast("🔑 Description ready!")
        except Exception as e:
            st.error(f"Could not create a safe description: {e}")
    text = st.session_state.get(f"desc_{row.listing_id}")
    if text:
        st.markdown(f'<div class="desc">{html.escape(text)}</div>', unsafe_allow_html=True)
        st.caption(f"{len(text.split())} words. Checked against this listing's facts only.")
        components.html(f"""<button id="b" style="background:#C8553D;color:white;border:0;border-radius:8px;padding:9px 18px;font-size:15px;cursor:pointer">📋 Copy description</button>
<script>const t={json.dumps(text).replace("</", "<\\/")};
document.getElementById('b').onclick=async()=>{{try{{await navigator.clipboard.writeText(t)}}catch(e){{const a=document.createElement('textarea');a.value=t;document.body.appendChild(a);a.select();document.execCommand('copy');a.remove()}}document.getElementById('b').innerText='Copied ✓'}}</script>""", height=55)

with tab3:
    row = pick(options, "cmp_pick")
    c = lg.compare(row)
    a, b, d = st.columns(3)
    a.metric("This listing ₹/sq ft", f"{row['price_per_sqft']:,.0f}")
    b.metric("Locality average ₹/sq ft", f"{row['locality_avg']:,.0f}")
    d.metric("Verdict", c["verdict"], None if c["diff_pct"] is None else f"{c['diff_pct']:+}%", delta_color="inverse")
    if st.button("✨ Get AI explanation"):
        info = {"locality": row["locality"], "listing_price_per_sqft": float(row["price_per_sqft"]),
                "locality_avg_price_per_sqft": float(row["locality_avg"]), "difference_percent": c["diff_pct"],
                "verdict": c["verdict"], "listings_in_locality": int(row["locality_count"])}
        try:
            with st.spinner("Thinking..."):
                st.session_state[f"cmp_{row.listing_id}"] = call_groq("compare.txt", info)
        except Exception as e:
            st.error(f"AI request failed: {e}")
    if st.session_state.get(f"cmp_{row.listing_id}"):
        st.info(st.session_state[f"cmp_{row.listing_id}"])
    st.caption("Estimate based on the uploaded listings only. Not a valuation and not a prediction.")
    st.subheader("Locality averages (₹ per sq ft)")
    st.bar_chart(lg.locality_table(df)["avg_price_per_sqft"])

