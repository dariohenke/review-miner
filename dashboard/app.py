import streamlit as st
import json, os, sys
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
st.set_page_config(page_title="Review Miner", page_icon="🔍", layout="wide")
st.markdown("""<style>
.main-header{font-size:2.2rem;font-weight:800;color:#1a1a2e}
.sub-header{color:#666;font-size:1rem;margin-bottom:2rem}
.metric-card{background:#f8f9fa;border-radius:12px;padding:1.2rem;border-left:4px solid #4361ee}
.compare-card{border-radius:12px;padding:1.4rem;border:1px solid #e0e0e0;background:white;margin-bottom:.5rem}
.store-badge{display:inline-block;font-size:.72rem;font-weight:700;padding:.2rem .6rem;border-radius:20px;margin-right:4px}
.gap-pos{color:#27ae60;font-weight:700}
.gap-neg{color:#e74c3c;font-weight:700}
.avg-line{font-size:1.05rem;font-weight:700;margin:.6rem 0 .3rem;color:#1a1a2e}
</style>""", unsafe_allow_html=True)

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

reviews_raw, analysis, store_ref = load_data()
if not reviews_raw and not analysis:
    st.error("Execute python main.py primeiro."); st.stop()

df = to_df(reviews_raw)
app_metrics = analysis.get("app_metrics", {})
apps = list(app_metrics.keys()) if app_metrics else df['app'].unique().tolist()
ref_apps = store_ref.get("apps", {})

with st.sidebar:
    st.title("🔍 Review Miner")
    st.markdown("**Análise Competitiva — Segurança Residencial**")
    st.divider()
    selected_apps = st.multiselect("Apps", options=apps, default=apps)
    selected_stores = st.multiselect("Lojas",
        options=["google_play","apple_store"], default=["google_play","apple_store"],
        format_func=lambda x: "📱 Google Play" if x=="google_play" else "🍎 Apple Store")
    rating_range = st.slider("Faixa de Rating", 1, 5, (1,5))
    st.divider()
    st.caption(f"📊 {len(df)} reviews carregadas")
    meta = analysis.get("metadata",{})
    if meta: st.caption(f"🕒 Análise: {meta.get('analyzed_at','')[:10]}")
    if store_ref.get("last_updated"): st.caption(f"🏪 Referência loja: {store_ref['last_updated']}")

mask = df['app'].isin(selected_apps) & df['store'].isin(selected_stores) & df['rating'].between(*rating_range)
df_filtered = df[mask]

st.markdown('<p class="main-header">🔍 Review Miner</p>', unsafe_allow_html=True)
st.markdown('<p class="sub-header">Análise competitiva de reviews de apps de segurança residencial</p>', unsafe_allow_html=True)
if reviews_raw and reviews_raw[0].get("is_demo"):
    st.info("🎲 Dados demo — Rode scraper/scraper.py e main.py para dados reais.")

# SEÇÃO 0: COMPARATIVO
st.subheader("🏪 Comparativo: Loja Oficial vs Amostra Recente")
st.caption("Média oficial = média simples entre Google Play e Apple Store. Delta = amostra recente menos média oficial.")
compare_cols = st.columns(len(selected_apps))
for i, app_name in enumerate(selected_apps):
    m = app_metrics.get(app_name, {})
    ref = ref_apps.get(app_name, {})
    sample = m.get("avg_rating", 0)
    n = m.get("total_reviews", 0)
    gp = ref.get("google_play", {})
    ios = ref.get("apple_store", {})
    gp_r = gp.get("official_rating")
    ios_r = ios.get("official_rating")
    ratings = [r for r in [gp_r, ios_r] if r]
    avg_official = round(sum(ratings) / len(ratings), 2) if ratings else None
    with compare_cols[i]:
        avg_block = ""
        if avg_official:
            gap = round(sample - avg_official, 2)
            gcls = "gap-pos" if gap >= 0 else "gap-neg"
            gsign = f"+{gap}" if gap >= 0 else str(gap)
            avg_block = f"""<div class='avg-line'>⭐ Média oficial: {avg_official}★</div>
<div style='font-size:.8rem;color:#555;margin-bottom:.3rem'>📱 {gp_r}★ ({fmt_num(gp.get('official_total_reviews'))} reviews) &nbsp;|&nbsp; 🍎 {ios_r}★ ({fmt_num(ios.get('official_total_reviews'))} reviews)</div>
<div style='font-size:.85rem;color:#555'>🔬 Amostra recente: <b>{sample}★</b> ({n} reviews)</div>
<div style='font-size:1rem;margin-top:.4rem' class='{gcls}'>Δ {gsign}★ vs oficial</div>"""
        st.markdown(f"<div class='compare-card'><div style='font-weight:700;font-size:1.05rem;margin-bottom:.5rem'>{app_name}</div>{avg_block}</div>", unsafe_allow_html=True)
st.caption("🟢 Delta positivo = amostra recente melhor que histórico · 🔴 Delta negativo = possível problema recente")
st.divider()

# SEÇÃO 1: KPIs
st.subheader("📊 Visão Geral — Amostra Coletada")
cols = st.columns(5)
for i, app_name in enumerate(selected_apps[:5]):
    m = app_metrics.get(app_name, {})
    if m:
        s = m.get("sentiment",{}); total = sum(s.values()) or 1
        with cols[i%5]:
            st.metric(label=app_name, value=f"⭐ {m.get('avg_rating',0)}", delta=f"😊 {s.get('positive',0)/total*100:.0f}% positivo")
st.divider()

# SEÇÃO 2: GRÁFICOS
col1, col2 = st.columns(2)
with col1:
    st.subheader("⭐ Amostra vs Média Oficial")
    rows = []
    for a in selected_apps:
        m = app_metrics.get(a,{}); ref = ref_apps.get(a,{})
        if m:
            gp_r = ref.get("google_play",{}).get("official_rating")
            ios_r = ref.get("apple_store",{}).get("official_rating")
            ratings = [r for r in [gp_r, ios_r] if r]
            avg_off = round(sum(ratings)/len(ratings),2) if ratings else None
            rows.append({"App":a,"Amostra Recente":m.get("avg_rating",0),"Média Oficial":avg_off})
    if rows:
        cdf = pd.DataFrame(rows).sort_values("Amostra Recente",ascending=True)
        fig = go.Figure()
        fig.add_trace(go.Bar(name="Amostra Recente", x=cdf["Amostra Recente"], y=cdf["App"], orientation="h", marker_color="#4361ee", text=cdf["Amostra Recente"], textposition="outside"))
        fig.add_trace(go.Bar(name="Média Oficial", x=cdf["Média Oficial"], y=cdf["App"], orientation="h", marker_color="#d0d0d0", text=cdf["Média Oficial"], textposition="outside"))
        fig.update_layout(barmode="group", height=320, margin=dict(l=0,r=40,t=10,b=0), xaxis=dict(range=[0,5.5]), plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)', legend=dict(orientation="h",yanchor="bottom",y=1.02))
        st.plotly_chart(fig, use_container_width=True)
with col2:
    st.subheader("😊 Distribuição de Sentimento")
    srows = []
    for a in selected_apps:
        m = app_metrics.get(a,{})
        if m:
            s = m.get("sentiment",{}); total = sum(s.values()) or 1
            srows.append({"App":a,"Positivo":round(s.get("positive",0)/total*100,1),"Neutro":round(s.get("neutral",0)/total*100,1),"Negativo":round(s.get("negative",0)/total*100,1)})
    if srows:
        sdf = pd.DataFrame(srows)
        fig = go.Figure()
        for label,color in [("Positivo","#2ecc71"),("Neutro","#95a5a6"),("Negativo","#e74c3c")]:
            fig.add_trace(go.Bar(name=label, x=sdf["App"], y=sdf[label], marker_color=color))
        fig.update_layout(barmode="stack", height=320, margin=dict(l=0,r=0,t=10,b=0), legend=dict(orientation="h",yanchor="bottom",y=1.02), plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)', yaxis_title="%")
        st.plotly_chart(fig, use_container_width=True)
st.divider()

# SEÇÃO 3: ESTRELAS
st.subheader("🌟 Distribuição de Ratings")
if not df_filtered.empty:
    fig = px.histogram(df_filtered, x="rating", color="app", barmode="group", nbins=5, labels={"rating":"Estrelas","count":"Reviews","app":"App"}, color_discrete_sequence=px.colors.qualitative.Set2)
    fig.update_layout(height=300, margin=dict(l=0,r=0,t=10,b=0), plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)')
    st.plotly_chart(fig, use_container_width=True)
st.divider()

# SEÇÃO 4: PALAVRAS-CHAVE
st.subheader("🔑 Palavras-Chave Mais Relevantes")
tabs = st.tabs(selected_apps[:6])
for i, app_name in enumerate(selected_apps[:6]):
    with tabs[i]:
        kws = app_metrics.get(app_name,{}).get("top_keywords",[])
        if kws:
            kdf = pd.DataFrame(kws, columns=["Palavra","Score"])
            fig = px.bar(kdf.head(12), x="Score", y="Palavra", orientation="h", color="Score", color_continuous_scale="Blues")
            fig.update_layout(height=350, margin=dict(l=0,r=0,t=10,b=0), coloraxis_showscale=False, plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)')
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Sem dados.")
st.divider()

# SEÇÃO 5: TÓPICOS
topics = analysis.get("global_topics",[])
if topics:
    st.subheader("🗺️ Tópicos Identificados por IA")
    tcols = st.columns(len(topics))
    for i,t in enumerate(topics):
        with tcols[i]:
            st.markdown(f"<div class='metric-card'><b>Tópico {t['topic_id']}</b><br>{'  •  '.join(t['keywords'][:5])}</div>", unsafe_allow_html=True)
    st.divider()

# SEÇÃO 6: TEMPORAL
temporal = analysis.get("temporal_trends",{})
if temporal and selected_apps:
    st.subheader("📅 Tendência de Rating ao Longo do Tempo")
    trows = []
    for a in selected_apps:
        for e in temporal.get(a,[]):
            if e.get("month") and str(e["month"]) != "NaT":
                trows.append({"App":a,"Mês":e["month"],"Rating Médio":round(e.get("avg_rating",0),2)})
    if trows:
        tdf = pd.DataFrame(trows).sort_values("Mês")
        fig = px.line(tdf, x="Mês", y="Rating Médio", color="App", markers=True, color_discrete_sequence=px.colors.qualitative.Set2)
        fig.update_layout(height=300, margin=dict(l=0,r=0,t=10,b=0), plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)', yaxis_range=[1,5])
        st.plotly_chart(fig, use_container_width=True)
    st.divider()

# SEÇÃO 7: REVIEWS
st.subheader("📋 Explorar Reviews Individuais")
c1,c2,c3 = st.columns(3)
with c1: search = st.text_input("🔎 Buscar texto", placeholder="camera, battery, crash...")
with c2: sent_f = st.selectbox("Sentimento", ["Todos","positive","neutral","negative"])
with c3: sort_b = st.selectbox("Ordenar por", ["date","rating","thumbs_up"])
disp = df_filtered.copy()
if search:
    msk = (disp.get("content",pd.Series(dtype=str)).str.contains(search,case=False,na=False) | disp.get("title",pd.Series(dtype=str)).str.contains(search,case=False,na=False))
    disp = disp[msk]
if sent_f != "Todos" and "sentiment_label" in disp.columns:
    disp = disp[disp["sentiment_label"]==sent_f]
disp = disp.sort_values(sort_b, ascending=False).head(50)
if not disp.empty:
    cols_show = [c for c in ["app","store","rating","sentiment_label","date","title","content"] if c in disp.columns]
    st.dataframe(disp[cols_show].reset_index(drop=True), use_container_width=True, height=400,
        column_config={"rating":st.column_config.NumberColumn("⭐ Rating",format="%.0f ⭐"),"sentiment_label":st.column_config.TextColumn("Sentimento"),"content":st.column_config.TextColumn("Review",width="large")})
    st.caption(f"Mostrando {len(disp)} de {len(df_filtered)} reviews")
else:
    st.info("Nenhuma review encontrada.")

st.divider()
st.caption("🔍 Review Miner | Python · pandas · TextBlob · Streamlit")