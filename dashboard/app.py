import streamlit as st
import streamlit as st
import json
import os
import sys
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

st.set_page_config(
    page_title="Review Miner — Security Apps",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
    .main-header {
        font-size: 2.2rem;
        font-weight: 800;
        color: #1a1a2e;
        margin-bottom: 0.2rem;
    }
    .sub-header {
        color: #666;
        font-size: 1rem;
        margin-bottom: 2rem;
    }
    .metric-card {
        background: #f8f9fa;
        border-radius: 12px;
        padding: 1.2rem;
        border-left: 4px solid #4361ee;
    }
</style>
""", unsafe_allow_html=True)


@st.cache_data
def load_data():
    base_path = os.path.join(os.path.dirname(__file__), '..')
    reviews_path = os.path.join(base_path, 'data', 'reviews_raw.json')
    analysis_path = os.path.join(base_path, 'data', 'analysis.json')

    reviews = []
    analysis = {}

    if os.path.exists(reviews_path):
        with open(reviews_path) as f:
            reviews = json.load(f)

    if os.path.exists(analysis_path):
        with open(analysis_path) as f:
            analysis = json.load(f)

    return reviews, analysis


def reviews_to_df(reviews: list) -> pd.DataFrame:
    if not reviews:
        return pd.DataFrame()

    df = pd.DataFrame(reviews)
    df['rating'] = pd.to_numeric(df.get('rating', 0), errors='coerce').fillna(0)
    df['date'] = pd.to_datetime(df.get('date', ''), errors='coerce')
    df['thumbs_up'] = pd.to_numeric(df.get('thumbs_up', 0), errors='coerce').fillna(0)

    return df


reviews_raw, analysis = load_data()

if not reviews_raw and not analysis:
    st.error("❌ Nenhum dado encontrado! Execute `python main.py` primeiro.")
    st.stop()

df = reviews_to_df(reviews_raw)
app_metrics = analysis.get("app_metrics", {})
apps = list(app_metrics.keys()) if app_metrics else df['app'].unique().tolist()


with st.sidebar:
    st.title("🔍 Review Miner")
    st.markdown("**Análise Competitiva de Apps de Segurança**")
    st.divider()

    st.subheader("🎛️ Filtros")

    selected_apps = st.multiselect(
        "Apps",
        options=apps,
        default=apps,
    )

    selected_stores = st.multiselect(
        "Lojas",
        options=["google_play", "apple_store"],
        default=["google_play", "apple_store"],
        format_func=lambda x: "📱 Google Play" if x == "google_play" else "🍎 Apple Store"
    )

    rating_range = st.slider("Faixa de Rating", 1, 5, (1, 5))

    st.divider()
    st.caption(f"📊 {len(df)} reviews carregadas")


mask = (
    df['app'].isin(selected_apps) &
    df['store'].isin(selected_stores) &
    df['rating'].between(*rating_range)
)
df_filtered = df[mask]


st.markdown('<p class="main-header">🔍 Review Miner</p>', unsafe_allow_html=True)
st.markdown('<p class="sub-header">Análise competitiva de reviews de apps de segurança residencial</p>', unsafe_allow_html=True)

if reviews_raw and reviews_raw[0].get("is_demo"):
    st.info("🎲 **Dados de demonstração** — Execute `python main.py` com scraping real para dados reais.")


st.subheader("📊 Visão Geral")
cols = st.columns(5)

for i, app_name in enumerate(selected_apps[:5]):
    metrics = app_metrics.get(app_name, {})
    if metrics:
        avg = metrics.get("avg_rating", 0)
        sentiment = metrics.get("sentiment", {})
        total = sum(sentiment.values()) or 1
        pos_pct = sentiment.get("positive", 0) / total * 100

        with cols[i % 5]:
            st.metric(
                label=app_name,
                value=f"⭐ {avg}",
                delta=f"😊 {pos_pct:.0f}% positivo"
            )


st.divider()
col1, col2 = st.columns(2)

with col1:
    st.subheader("⭐ Rating Médio por App")

    chart_data = []
    for app_name in selected_apps:
        metrics = app_metrics.get(app_name, {})
        if metrics:
            chart_data.append({
                "App": app_name,
                "Rating Médio": metrics.get("avg_rating", 0),
            })

    if chart_data:
        chart_df = pd.DataFrame(chart_data).sort_values("Rating Médio", ascending=True)

        fig = px.bar(
            chart_df,
            x="Rating Médio",
            y="App",
            orientation="h",
            color="Rating Médio",
            color_continuous_scale="RdYlGn",
            range_color=[1, 5],
            text="Rating Médio",
        )
        fig.update_traces(texttemplate='%{text:.2f}', textposition='outside')
        fig.update_layout(
            height=300,
            margin=dict(l=0, r=30, t=10, b=0),
            coloraxis_showscale=False,
            plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='rgba(0,0,0,0)',
        )
        st.plotly_chart(fig, use_container_width=True)

with col2:
    st.subheader("😊 Distribuição de Sentimento")

    sentiment_data = []
    for app_name in selected_apps:
        metrics = app_metrics.get(app_name, {})
        if metrics:
            s = metrics.get("sentiment", {})
            total = sum(s.values()) or 1
            sentiment_data.append({
                "App": app_name,
                "Positivo": s.get("positive", 0) / total * 100,
                "Neutro": s.get("neutral", 0) / total * 100,
                "Negativo": s.get("negative", 0) / total * 100,
            })

    if sentiment_data:
        s_df = pd.DataFrame(sentiment_data)

        fig = go.Figure()
        for sentiment, color in [("Positivo", "#2ecc71"), ("Neutro", "#95a5a6"), ("Negativo", "#e74c3c")]:
            fig.add_trace(go.Bar(
                name=sentiment,
                x=s_df["App"],
                y=s_df[sentiment],
                marker_color=color,
            ))

        fig.update_layout(
            barmode="stack",
            height=300,
            margin=dict(l=0, r=0, t=10, b=0),
            legend=dict(orientation="h", yanchor="bottom", y=1.02),
            plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='rgba(0,0,0,0)',
            yaxis_title="%",
        )
        st.plotly_chart(fig, use_container_width=True)


st.divider()
st.subheader("🌟 Distribuição Detalhada de Ratings")

if not df_filtered.empty:
    fig = px.histogram(
        df_filtered,
        x="rating",
        color="app",
        barmode="group",
        nbins=5,
        labels={"rating": "Estrelas", "count": "Nº de Reviews", "app": "App"},
        color_discrete_sequence=px.colors.qualitative.Set2
    )
    fig.update_layout(
        height=300,
        margin=dict(l=0, r=0, t=10, b=0),
        plot_bgcolor='rgba(0,0,0,0)',
        paper_bgcolor='rgba(0,0,0,0)',
    )
    st.plotly_chart(fig, use_container_width=True)


st.divider()
st.subheader("🔑 Palavras-Chave Mais Relevantes")

app_tabs = st.tabs(selected_apps[:6])

for i, app_name in enumerate(selected_apps[:6]):
    with app_tabs[i]:
        metrics = app_metrics.get(app_name, {})
        keywords = metrics.get("top_keywords", [])

        if keywords:
            kw_df = pd.DataFrame(keywords, columns=["Palavra", "Score"])

            fig = px.bar(
                kw_df.head(12),
                x="Score",
                y="Palavra",
                orientation="h",
                color="Score",
                color_continuous_scale="Blues",
            )
            fig.update_layout(
                height=350,
                margin=dict(l=0, r=0, t=10, b=0),
                coloraxis_showscale=False,
                plot_bgcolor='rgba(0,0,0,0)',
                paper_bgcolor='rgba(0,0,0,0)',
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("Nenhuma palavra-chave disponível.")


global_topics = analysis.get("global_topics", [])
if global_topics:
    st.divider()
    st.subheader("🗺️ Tópicos Principais (Descobertos por IA)")
    st.caption("O modelo LDA identificou automaticamente estes agrupamentos temáticos nas reviews.")

    topic_cols = st.columns(len(global_topics))
    for i, topic in enumerate(global_topics):
        with topic_cols[i]:
            st.markdown(f"""
            <div class="metric-card">
                <b>Tópico {topic['topic_id']}</b><br>
                {'  •  '.join(topic['keywords'][:5])}
            </div>
            """, unsafe_allow_html=True)


temporal = analysis.get("temporal_trends", {})
if temporal and selected_apps:
    st.divider()
    st.subheader("📅 Tendência de Rating ao Longo do Tempo")

    temporal_data = []
    for app_name in selected_apps:
        if app_name in temporal:
            for entry in temporal[app_name]:
                if entry.get("month") and str(entry["month"]) != "NaT":
                    temporal_data.append({
                        "App": app_name,
                        "Mês": entry["month"],
                        "Rating Médio": round(entry.get("avg_rating", 0), 2),
                        "Nº Reviews": entry.get("count", 0),
                    })

    if temporal_data:
        t_df = pd.DataFrame(temporal_data).sort_values("Mês")

        fig = px.line(
            t_df,
            x="Mês",
            y="Rating Médio",
            color="App",
            markers=True,
            color_discrete_sequence=px.colors.qualitative.Set2,
        )
        fig.update_layout(
            height=300,
            margin=dict(l=0, r=0, t=10, b=0),
            plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='rgba(0,0,0,0)',
            yaxis_range=[1, 5],
        )
        st.plotly_chart(fig, use_container_width=True)


st.divider()
st.subheader("📋 Explorar Reviews Individuais")

col_f1, col_f2, col_f3 = st.columns(3)
with col_f1:
    search_term = st.text_input("🔎 Buscar texto", placeholder="ex: camera, battery, crash...")
with col_f2:
    sentiment_filter = st.selectbox("Sentimento", ["Todos", "positive", "neutral", "negative"])
with col_f3:
    sort_by = st.selectbox("Ordenar por", ["date", "rating", "thumbs_up"])

display_df = df_filtered.copy()

if search_term:
    mask = (
        display_df.get("content", pd.Series(dtype=str)).str.contains(search_term, case=False, na=False) |
        display_df.get("title", pd.Series(dtype=str)).str.contains(search_term, case=False, na=False)
    )
    display_df = display_df[mask]

if sentiment_filter != "Todos" and "sentiment_label" in display_df.columns:
    display_df = display_df[display_df["sentiment_label"] == sentiment_filter]

display_df = display_df.sort_values(sort_by, ascending=False).head(50)

if not display_df.empty:
    show_cols = [c for c in ["app", "store", "rating", "sentiment_label", "date", "title", "content"]
                 if c in display_df.columns]
    st.dataframe(
        display_df[show_cols].reset_index(drop=True),
        use_container_width=True,
        height=400,
        column_config={
            "rating": st.column_config.NumberColumn("⭐ Rating", format="%.0f ⭐"),
            "sentiment_label": st.column_config.TextColumn("Sentimento"),
            "content": st.column_config.TextColumn("Review", width="large"),
        }
    )
    st.caption(f"Mostrando {len(display_df)} de {len(df_filtered)} reviews filtradas")
else:
    st.info("Nenhuma review encontrada com os filtros atuais.")

st.divider()
st.caption("🔍 Review Miner | Construído com Python, pandas, TextBlob e Streamlit")