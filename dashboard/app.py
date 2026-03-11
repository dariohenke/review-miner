import streamlit as st
import json, os, sys
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
st.set_page_config(page_title="Smart Home Security Apps — Review Miner", page_icon="🏠", layout="wide")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;600&family=DM+Sans:wght@400;500;700&display=swap');

/* ── BASE ── */
html, body, [data-testid="stAppViewContainer"], [data-testid="stMain"] {
    background-color: #0f1117 !important;
    color: #e8eaf0 !important;
    font-family: 'DM Sans', sans-serif !important;
}
[data-testid="stSidebar"] {
    background-color: #161b27 !important;
    border-right: 1px solid #2a2f3e !important;
}
[data-testid="stSidebar"] * { color: #c8ccd8 !important; }

/* ── HEADER ── */
.rm-header {
    padding: 2rem 0 0.5rem;
    border-bottom: 1px solid #2a2f3e;
    margin-bottom: 1.5rem;
}
.rm-title {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 1.9rem;
    font-weight: 600;
    color: #e8eaf0;
    letter-spacing: -0.5px;
    margin: 0;
}
.rm-title span { color: #4fc3f7; }
.rm-sub {
    font-size: 0.88rem;
    color: #6b7280;
    margin-top: 0.3rem;
    font-family: 'IBM Plex Mono', monospace;
    letter-spacing: 0.3px;
}

/* ── COMPARE CARDS ── */
.compare-card {
    background: #1a2035;
    border: 1px solid #2a3555;
    border-radius: 10px;
    padding: 1.1rem 1.2rem;
    margin-bottom: 0.5rem;
    transition: border-color 0.2s;
}
.compare-card:hover { border-color: #4fc3f7; }
.app-title {
    font-family: 'IBM Plex Mono', monospace;
    font-weight: 600;
    font-size: 0.95rem;
    color: #e8eaf0;
    margin-bottom: 0.7rem;
    letter-spacing: 0.2px;
}
.store-row {
    font-size: 0.78rem;
    color: #8b95a8;
    margin-bottom: 0.15rem;
    line-height: 1.5;
}
.store-row b { color: #c8ccd8; }
.avg-official {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 1rem;
    font-weight: 600;
    color: #e8eaf0;
    margin: 0.55rem 0 0.25rem;
}
.sample-row {
    font-size: 0.82rem;
    color: #8b95a8;
    margin-bottom: 0.3rem;
}
.sample-row b { color: #c8ccd8; }
.delta-pos {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.9rem;
    font-weight: 600;
    color: #4ade80;
    background: rgba(74,222,128,0.1);
    padding: 0.2rem 0.6rem;
    border-radius: 4px;
    display: inline-block;
}
.delta-neg {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.9rem;
    font-weight: 600;
    color: #f87171;
    background: rgba(248,113,113,0.1);
    padding: 0.2rem 0.6rem;
    border-radius: 4px;
    display: inline-block;
}
.divider-line { border-top: 1px solid #2a2f3e; margin: 0.5rem 0; }

/* ── TOPIC CARDS ── */
.topic-card-0 { background: #0f2744; border: 1px solid #1e4d8c; border-radius: 10px; padding: 1rem; }
.topic-card-1 { background: #0d2e35; border: 1px solid #1a5565; border-radius: 10px; padding: 1rem; }
.topic-card-2 { background: #1a1f0d; border: 1px solid #3d4f1a; border-radius: 10px; padding: 1rem; }
.topic-card-3 { background: #2a1f0d; border: 1px solid #5c3d12; border-radius: 10px; padding: 1rem; }
.topic-card-4 { background: #1f0d2a; border: 1px solid #4a1a6b; border-radius: 10px; padding: 1rem; }
.topic-label {
    font-family: 'IBM Plex Mono', monospace;
    font-size: 0.7rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 1px;
    color: #6b7280;
    margin-bottom: 0.4rem;
}
.topic-keywords { font-size: 0.82rem; color: #c8ccd8; line-height: 1.7; }
.topic-kw {
    display: inline-block;
    background: rgba(255,255,255,0.07);
    border-radius: 4px;
    padding: 0.1rem 0.4rem;
    margin: 0.1rem;
    font-size: 0.78rem;
    color: #a8b0c0;
}

/* ── SECTION HEADERS ── */
h2, h3, [data-testid="stHeading"] {
    color: #e8eaf0 !important;
    font-family: 'DM Sans', sans-serif !important;
}

/* ── METRICS ── */
[data-testid="stMetric"] {
    background: #1a2035;
    border: 1px solid #2a3555;
    border-radius: 10px;
    padding: 1rem;
}
[data-testid="stMetricValue"] { color: #e8eaf0 !important; font-family: 'IBM Plex Mono', monospace !important; }
[data-testid="stMetricDelta"] { color: #4ade80 !important; }
[data-testid="stMetricLabel"] { color: #8b95a8 !important; }

/* ── CAPTION / TEXT ── */
.caption-dark { font-size: 0.78rem; color: #4b5563; margin-top: 0.5rem; }
</style>
""", unsafe_allow_html=True)

# ── DATA LOADING ──────────────────────────────────────────────────────────────
@st.cache_data
def load_data():
    base = os.path.join(os.path.dirname(__file__), '..')
    reviews, analysis, store_ref = [], {}, {}
    for path, key in [
        (os.path.join(base,'data','reviews_raw.json'), 'r'),
        (os.path.join(base,'data','analysis.json'), 'a'),
        (os.path.join(base,'data','store_reference.json'), 's'),
    ]:
        if os.path.exists(path):
            with open(path) as f:
                d = json.load(f)
                if key=='r': reviews=d
                elif key=='a': analysis=d
                else: store_ref=d
    return reviews, analysis, store_ref

def to_df(reviews):
    if not reviews: return pd.DataFrame()
    df = pd.DataFrame(reviews)
    df['rating'] = pd.to_numeric(df.get('rating',0), errors='coerce').fillna(0)
    df['date'] = pd.to_datetime(df.get('date',''), errors='coerce')
    df['thumbs_up'] = pd.to_numeric(df.get('thumbs_up',0), errors='coerce').fillna(0)
    return df

def fmt_num(n):
    if not n: return "?"
    if n >= 1000000: return f"{n/1000000:.1f}M"
    if n >= 1000: return f"{n/1000:.1f}K"
    return str(n)

# plotly dark template shared across all charts
PLOT_LAYOUT = dict(
    plot_bgcolor='rgba(0,0,0,0)',
    paper_bgcolor='rgba(0,0,0,0)',
    font=dict(color='#c8ccd8', family='DM Sans'),
    hoverlabel=dict(bgcolor='#1a2035', bordercolor='#4fc3f7', font=dict(color='#e8eaf0', size=13)),
    legend=dict(bgcolor='rgba(0,0,0,0)', font=dict(color='#c8ccd8')),
    xaxis=dict(gridcolor='#2a2f3e', color='#6b7280'),
    yaxis=dict(gridcolor='#2a2f3e', color='#6b7280'),
)

reviews_raw, analysis, store_ref = load_data()
if not reviews_raw and not analysis:
    st.error("No data found. Run `python main.py` first."); st.stop()

df = to_df(reviews_raw)
app_metrics = analysis.get("app_metrics", {})
apps = list(app_metrics.keys()) if app_metrics else df['app'].unique().tolist()
ref_apps = store_ref.get("apps", {})

# ── SIDEBAR ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### 🏠 Review Miner")
    st.markdown("<span style='font-size:.8rem;color:#4b5563'>Smart Home Security Apps</span>", unsafe_allow_html=True)
    st.divider()
    selected_apps = st.multiselect("Apps", options=apps, default=apps)
    selected_stores = st.multiselect("Stores",
        options=["google_play","apple_store"], default=["google_play","apple_store"],
        format_func=lambda x: "📱 Google Play" if x=="google_play" else "🍎 App Store")
    rating_range = st.slider("Rating Range", 1, 5, (1,5))
    st.divider()
    st.caption(f"📊 {len(df)} reviews loaded")
    meta = analysis.get("metadata",{})
    if meta: st.caption(f"🕒 Analysis: {meta.get('analyzed_at','')[:10]}")
    if store_ref.get("last_updated"): st.caption(f"🏪 Store ref: {store_ref['last_updated']}")

mask = df['app'].isin(selected_apps) & df['store'].isin(selected_stores) & df['rating'].between(*rating_range)
df_filtered = df[mask]

# ── HEADER ────────────────────────────────────────────────────────────────────
st.markdown("""
<div class="rm-header">
  <p class="rm-title">🏠 Smart Home Security Apps — <span>Review Miner</span></p>
  <p class="rm-sub">// competitive review analysis · google play + app store</p>
</div>
""", unsafe_allow_html=True)

if reviews_raw and reviews_raw[0].get("is_demo"):
    st.info("🎲 Demo data — run `python scraper/scraper.py && python main.py` for real data.")

# ══════════════════════════════════════════════════════════════════════════════
# SECTION 0: STORE COMPARISON
# ══════════════════════════════════════════════════════════════════════════════
st.subheader("🏪 Official Store vs Recent Sample")
st.markdown("<p class='caption-dark'>Official avg = simple mean of Google Play + App Store ratings. Delta = recent sample minus official average. A negative delta may signal a recent quality drop.</p>", unsafe_allow_html=True)

compare_cols = st.columns(len(selected_apps))
for i, app_name in enumerate(selected_apps):
    m   = app_metrics.get(app_name, {})
    ref = ref_apps.get(app_name, {})
    sample = m.get("avg_rating", 0)
    n      = m.get("total_reviews", 0)
    gp     = ref.get("google_play", {})
    ios    = ref.get("apple_store", {})
    gp_r   = gp.get("official_rating")
    ios_r  = ios.get("official_rating")
    ratings = [r for r in [gp_r, ios_r] if r]
    avg_official = round(sum(ratings)/len(ratings), 2) if ratings else None

    with compare_cols[i]:
        inner = ""
        if gp_r:
            inner += f"<div class='store-row'>📱 <b>{gp_r}★</b> &nbsp;{fmt_num(gp.get('official_total_reviews'))} reviews</div>"
        if ios_r:
            inner += f"<div class='store-row'>🍎 <b>{ios_r}★</b> &nbsp;{fmt_num(ios.get('official_total_reviews'))} reviews</div>"
        if avg_official:
            gap   = round(sample - avg_official, 2)
            gsign = f"+{gap}" if gap >= 0 else str(gap)
            dcls  = "delta-pos" if gap >= 0 else "delta-neg"
            inner += f"""
            <div class='divider-line'></div>
            <div class='avg-official'>avg official: {avg_official}★</div>
            <div class='sample-row'>🔬 sample: <b>{sample}★</b> ({n} reviews)</div>
            <span class='{dcls}'>Δ {gsign}★ vs official</span>"""
        st.markdown(f"<div class='compare-card'><div class='app-title'>{app_name}</div>{inner}</div>", unsafe_allow_html=True)

st.markdown("<p class='caption-dark'>🟢 Positive delta = recent sample better than historical avg &nbsp;·&nbsp; 🔴 Negative delta = possible recent issue</p>", unsafe_allow_html=True)
st.divider()

# ══════════════════════════════════════════════════════════════════════════════
# SECTION 1: KPIs
# ══════════════════════════════════════════════════════════════════════════════
st.subheader("📊 Overview — Collected Sample")
cols = st.columns(5)
for i, app_name in enumerate(selected_apps[:5]):
    m = app_metrics.get(app_name, {})
    if m:
        s = m.get("sentiment",{}); total = sum(s.values()) or 1
        with cols[i%5]:
            st.metric(label=app_name, value=f"⭐ {m.get('avg_rating',0)}", delta=f"😊 {s.get('positive',0)/total*100:.0f}% positive")
st.divider()

# ══════════════════════════════════════════════════════════════════════════════
# SECTION 2: RATING + SENTIMENT CHARTS
# ══════════════════════════════════════════════════════════════════════════════
col1, col2 = st.columns(2)

with col1:
    st.subheader("⭐ Sample vs Official Average")
    rows = []
    for a in selected_apps:
        m = app_metrics.get(a,{}); ref = ref_apps.get(a,{})
        if m:
            gp_r  = ref.get("google_play",{}).get("official_rating")
            ios_r = ref.get("apple_store",{}).get("official_rating")
            rs    = [r for r in [gp_r, ios_r] if r]
            avg_o = round(sum(rs)/len(rs),2) if rs else None
            rows.append({"App":a,"Recent Sample":m.get("avg_rating",0),"Official Avg":avg_o})
    if rows:
        cdf = pd.DataFrame(rows).sort_values("Recent Sample", ascending=True)
        fig = go.Figure()
        fig.add_trace(go.Bar(
            name="Recent Sample", x=cdf["Recent Sample"], y=cdf["App"],
            orientation="h", marker_color="#4fc3f7",
            text=cdf["Recent Sample"], textposition="outside",
            textfont=dict(color="#e8eaf0"),
        ))
        fig.add_trace(go.Bar(
            name="Official Avg", x=cdf["Official Avg"], y=cdf["App"],
            orientation="h", marker_color="#374151",
            text=cdf["Official Avg"], textposition="outside",
            textfont=dict(color="#e8eaf0"),
        ))
        layout = dict(PLOT_LAYOUT)
        layout.update(barmode="group", height=320, margin=dict(l=0,r=50,t=10,b=0),
                      xaxis=dict(range=[0,5.5], gridcolor='#2a2f3e', color='#6b7280'),
                      legend=dict(orientation="h", yanchor="bottom", y=1.02, bgcolor='rgba(0,0,0,0)', font=dict(color='#c8ccd8')))
        fig.update_layout(**layout)
        st.plotly_chart(fig, use_container_width=True)

with col2:
    st.subheader("😊 Sentiment Distribution")
    srows = []
    for a in selected_apps:
        m = app_metrics.get(a,{})
        if m:
            s = m.get("sentiment",{}); total = sum(s.values()) or 1
            srows.append({"App":a,
                "Positive": round(s.get("positive",0)/total*100,1),
                "Neutral":  round(s.get("neutral",0)/total*100,1),
                "Negative": round(s.get("negative",0)/total*100,1)})
    if srows:
        sdf = pd.DataFrame(srows)
        fig = go.Figure()
        for label,color in [("Positive","#4ade80"),("Neutral","#6b7280"),("Negative","#f87171")]:
            fig.add_trace(go.Bar(name=label, x=sdf["App"], y=sdf[label], marker_color=color))
        layout = dict(PLOT_LAYOUT)
        layout.update(barmode="stack", height=320, margin=dict(l=0,r=0,t=10,b=0),
                      yaxis=dict(title="%", gridcolor='#2a2f3e', color='#6b7280'),
                      legend=dict(orientation="h", yanchor="bottom", y=1.02, bgcolor='rgba(0,0,0,0)', font=dict(color='#c8ccd8')))
        fig.update_layout(**layout)
        st.plotly_chart(fig, use_container_width=True)

st.divider()

# ══════════════════════════════════════════════════════════════════════════════
# SECTION 3: STAR DISTRIBUTION
# ══════════════════════════════════════════════════════════════════════════════
st.subheader("🌟 Rating Distribution")
if not df_filtered.empty:
    fig = px.histogram(df_filtered, x="rating", color="app", barmode="group", nbins=5,
                       labels={"rating":"Stars","count":"Reviews","app":"App"},
                       color_discrete_sequence=["#4fc3f7","#4ade80","#f59e0b","#f87171","#a78bfa"])
    layout = dict(PLOT_LAYOUT)
    layout.update(height=300, margin=dict(l=0,r=0,t=10,b=0))
    fig.update_layout(**layout)
    st.plotly_chart(fig, use_container_width=True)
st.divider()

# ══════════════════════════════════════════════════════════════════════════════
# SECTION 4: KEYWORDS
# ══════════════════════════════════════════════════════════════════════════════
st.subheader("🔑 Top Keywords by App")
tabs = st.tabs(selected_apps[:6])
for i, app_name in enumerate(selected_apps[:6]):
    with tabs[i]:
        kws = app_metrics.get(app_name,{}).get("top_keywords",[])
        if kws:
            kdf = pd.DataFrame(kws, columns=["Keyword","Score"])
            fig = px.bar(kdf.head(12), x="Score", y="Keyword", orientation="h",
                         color="Score", color_continuous_scale=[[0,"#1e3a5f"],[0.5,"#4fc3f7"],[1,"#e0f7ff"]])
            layout = dict(PLOT_LAYOUT)
            layout.update(height=350, margin=dict(l=0,r=0,t=10,b=0), coloraxis_showscale=False)
            fig.update_layout(**layout)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No keyword data available.")
st.divider()

# ══════════════════════════════════════════════════════════════════════════════
# SECTION 5: TOPICS
# ══════════════════════════════════════════════════════════════════════════════
topics = analysis.get("global_topics",[])
if topics:
    st.subheader("🗺️ AI-Identified Topics")
    st.markdown("<p class='caption-dark'>LDA model automatically discovered these thematic clusters from the reviews.</p>", unsafe_allow_html=True)
    tcols = st.columns(len(topics))
    for i, t in enumerate(topics):
        css_class = f"topic-card-{i % 5}"
        kw_chips = "".join([f"<span class='topic-kw'>{k}</span>" for k in t['keywords'][:6]])
        with tcols[i]:
            st.markdown(f"""
            <div class='{css_class}'>
                <div class='topic-label'>Topic {t['topic_id']}</div>
                <div class='topic-keywords'>{kw_chips}</div>
            </div>""", unsafe_allow_html=True)
    st.divider()

# ══════════════════════════════════════════════════════════════════════════════
# SECTION 6: TEMPORAL TREND
# ══════════════════════════════════════════════════════════════════════════════
temporal = analysis.get("temporal_trends",{})
if temporal and selected_apps:
    st.subheader("📅 Rating Trend Over Time")
    trows = []
    for a in selected_apps:
        for e in temporal.get(a,[]):
            if e.get("month") and str(e["month"]) != "NaT":
                trows.append({"App":a,"Month":e["month"],"Avg Rating":round(e.get("avg_rating",0),2)})
    if trows:
        tdf = pd.DataFrame(trows).sort_values("Month")
        fig = px.line(tdf, x="Month", y="Avg Rating", color="App", markers=True,
                      color_discrete_sequence=["#4fc3f7","#4ade80","#f59e0b","#f87171","#a78bfa"])
        layout = dict(PLOT_LAYOUT)
        layout.update(height=300, margin=dict(l=0,r=0,t=10,b=0), yaxis=dict(range=[1,5], gridcolor='#2a2f3e', color='#6b7280'))
        fig.update_layout(**layout)
        st.plotly_chart(fig, use_container_width=True)
    st.divider()

# ══════════════════════════════════════════════════════════════════════════════
# SECTION 7: INDIVIDUAL REVIEWS
# ══════════════════════════════════════════════════════════════════════════════
st.subheader("📋 Browse Individual Reviews")
c1,c2,c3 = st.columns(3)
with c1: search = st.text_input("🔎 Search text", placeholder="camera, battery, crash...")
with c2: sent_f = st.selectbox("Sentiment", ["All","positive","neutral","negative"])
with c3: sort_b = st.selectbox("Sort by", ["date","rating","thumbs_up"])

disp = df_filtered.copy()
if search:
    msk = (disp.get("content",pd.Series(dtype=str)).str.contains(search,case=False,na=False) |
           disp.get("title",pd.Series(dtype=str)).str.contains(search,case=False,na=False))
    disp = disp[msk]
if sent_f != "All" and "sentiment_label" in disp.columns:
    disp = disp[disp["sentiment_label"]==sent_f]
disp = disp.sort_values(sort_b, ascending=False).head(50)

if not disp.empty:
    cols_show = [c for c in ["app","store","rating","sentiment_label","date","title","content"] if c in disp.columns]
    st.dataframe(disp[cols_show].reset_index(drop=True), use_container_width=True, height=400,
        column_config={
            "rating": st.column_config.NumberColumn("⭐ Rating", format="%.0f ⭐"),
            "sentiment_label": st.column_config.TextColumn("Sentiment"),
            "content": st.column_config.TextColumn("Review", width="large"),
        })
    st.caption(f"Showing {len(disp)} of {len(df_filtered)} filtered reviews")
else:
    st.info("No reviews match current filters.")

st.divider()
st.markdown("<p class='caption-dark'>🏠 Review Miner &nbsp;·&nbsp; Smart Home Security Apps &nbsp;·&nbsp; Python · pandas · TextBlob · Streamlit</p>", unsafe_allow_html=True)