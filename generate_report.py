"""
=============================================================
  GERADOR DE RELATÓRIO HTML
=============================================================
Execute com: python generate_report.py
Gera: report/review_miner_report.html
"""

import json
import os
from datetime import datetime

def load_data():
    with open("data/analysis.json", encoding="utf-8") as f:
        analysis = json.load(f)
    with open("data/reviews_raw.json", encoding="utf-8") as f:
        reviews = json.load(f)
    return analysis, reviews

def generate_html(analysis, reviews):
    meta = analysis["metadata"]
    app_metrics = analysis["app_metrics"]
    topics = analysis.get("global_topics", [])
    temporal = analysis.get("temporal_trends", {})

    apps = list(app_metrics.keys())
    colors = {
        "Ring": "#e74c3c",
        "Arlo": "#3498db",
        "SimpliSafe": "#2ecc71",
        "ADT": "#f39c12",
        "Abode": "#9b59b6",
    }
    default_colors = ["#e74c3c","#3498db","#2ecc71","#f39c12","#9b59b6","#1abc9c","#e67e22"]
    app_colors = {app: colors.get(app, default_colors[i % len(default_colors)]) for i, app in enumerate(apps)}

    # Build chart data
    ratings_data = [{"app": a, "rating": app_metrics[a]["avg_rating"], "color": app_colors[a]} for a in apps]
    ratings_data.sort(key=lambda x: x["rating"])

    sentiment_data = []
    for a in apps:
        s = app_metrics[a]["sentiment"]
        total = sum(s.values()) or 1
        sentiment_data.append({
            "app": a,
            "positive": round(s["positive"] / total * 100, 1),
            "neutral": round(s["neutral"] / total * 100, 1),
            "negative": round(s["negative"] / total * 100, 1),
        })

    keywords_by_app = {a: app_metrics[a].get("top_keywords", [])[:10] for a in apps}

    # Temporal data
    temporal_js = {}
    for app in apps:
        entries = temporal.get(app, [])
        valid = [e for e in entries if e.get("month") and str(e["month"]) != "NaT"]
        valid.sort(key=lambda x: x["month"])
        temporal_js[app] = {"months": [e["month"] for e in valid], "ratings": [round(e.get("avg_rating", 0), 2) for e in valid]}

    # Top negative reviews
    neg_reviews = [r for r in reviews if r.get("rating", 5) <= 2][:6]

    now = datetime.now().strftime("%d/%m/%Y %H:%M")

    html = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Review Miner — Relatório Competitivo</title>
<link href="https://fonts.googleapis.com/css2?family=DM+Serif+Display:ital@0;1&family=DM+Sans:wght@300;400;500;600&display=swap" rel="stylesheet">
<script src="https://cdnjs.cloudflare.com/ajax/libs/Chart.js/4.4.1/chart.umd.min.js"></script>
<style>
  :root {{
    --ink: #0f1117;
    --paper: #faf9f6;
    --muted: #6b7280;
    --rule: #e5e2da;
    --accent: #c0392b;
    --accent2: #2980b9;
    --positive: #27ae60;
    --negative: #e74c3c;
    --neutral: #95a5a6;
  }}

  * {{ box-sizing: border-box; margin: 0; padding: 0; }}

  body {{
    font-family: 'DM Sans', sans-serif;
    background: var(--paper);
    color: var(--ink);
    font-size: 15px;
    line-height: 1.6;
  }}

  /* COVER */
  .cover {{
    min-height: 100vh;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    padding: 4rem;
    border-bottom: 2px solid var(--ink);
    position: relative;
    overflow: hidden;
  }}
  .cover::before {{
    content: '';
    position: absolute;
    top: -200px; right: -200px;
    width: 600px; height: 600px;
    border-radius: 50%;
    background: radial-gradient(circle, rgba(192,57,43,0.06) 0%, transparent 70%);
    pointer-events: none;
  }}
  .cover-tag {{
    font-size: 0.75rem;
    letter-spacing: 0.2em;
    text-transform: uppercase;
    color: var(--muted);
    font-weight: 500;
  }}
  .cover-title {{
    font-family: 'DM Serif Display', serif;
    font-size: clamp(3rem, 7vw, 6rem);
    line-height: 1.05;
    max-width: 800px;
    margin: 2rem 0 1rem;
  }}
  .cover-title em {{
    font-style: italic;
    color: var(--accent);
  }}
  .cover-subtitle {{
    font-size: 1.1rem;
    color: var(--muted);
    max-width: 520px;
    font-weight: 300;
  }}
  .cover-meta {{
    display: flex;
    gap: 3rem;
    padding-top: 3rem;
    border-top: 1px solid var(--rule);
    margin-top: 3rem;
  }}
  .cover-meta-item {{ }}
  .cover-meta-label {{
    font-size: 0.7rem;
    letter-spacing: 0.15em;
    text-transform: uppercase;
    color: var(--muted);
  }}
  .cover-meta-value {{
    font-family: 'DM Serif Display', serif;
    font-size: 1.5rem;
    margin-top: 0.2rem;
  }}

  /* LAYOUT */
  .page {{ padding: 4rem; max-width: 1200px; margin: 0 auto; }}
  .section {{ margin-bottom: 5rem; }}
  .section-label {{
    font-size: 0.7rem;
    letter-spacing: 0.2em;
    text-transform: uppercase;
    color: var(--accent);
    font-weight: 600;
    margin-bottom: 0.5rem;
  }}
  .section-title {{
    font-family: 'DM Serif Display', serif;
    font-size: 2.2rem;
    margin-bottom: 2rem;
    padding-bottom: 1rem;
    border-bottom: 1px solid var(--rule);
  }}

  /* KPI GRID */
  .kpi-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
    gap: 1.5rem;
    margin-bottom: 3rem;
  }}
  .kpi-card {{
    border: 1px solid var(--rule);
    border-radius: 4px;
    padding: 1.5rem;
    position: relative;
    overflow: hidden;
    transition: transform 0.2s;
  }}
  .kpi-card:hover {{ transform: translateY(-2px); }}
  .kpi-card::before {{
    content: '';
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 3px;
    background: var(--app-color);
  }}
  .kpi-app {{ font-size: 0.75rem; letter-spacing: 0.1em; text-transform: uppercase; color: var(--muted); font-weight: 500; }}
  .kpi-rating {{
    font-family: 'DM Serif Display', serif;
    font-size: 3rem;
    line-height: 1;
    margin: 0.5rem 0;
    color: var(--app-color);
  }}
  .kpi-stars {{ color: #f39c12; font-size: 0.9rem; margin-bottom: 0.5rem; }}
  .kpi-pos {{ font-size: 0.85rem; color: var(--positive); font-weight: 500; }}
  .kpi-reviews {{ font-size: 0.8rem; color: var(--muted); margin-top: 0.3rem; }}

  /* CHARTS */
  .chart-grid {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 2rem;
    margin-bottom: 2rem;
  }}
  .chart-box {{
    border: 1px solid var(--rule);
    border-radius: 4px;
    padding: 1.5rem;
  }}
  .chart-box-full {{
    border: 1px solid var(--rule);
    border-radius: 4px;
    padding: 1.5rem;
    margin-bottom: 2rem;
  }}
  .chart-title {{
    font-size: 0.8rem;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    color: var(--muted);
    font-weight: 600;
    margin-bottom: 1.2rem;
  }}

  /* KEYWORDS */
  .keywords-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
    gap: 1.5rem;
  }}
  .keyword-card {{
    border: 1px solid var(--rule);
    border-radius: 4px;
    padding: 1.5rem;
  }}
  .keyword-app {{
    font-size: 0.75rem;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    font-weight: 600;
    margin-bottom: 1rem;
    padding-bottom: 0.5rem;
    border-bottom: 2px solid var(--app-color);
    color: var(--app-color);
  }}
  .keyword-item {{
    display: flex;
    align-items: center;
    gap: 0.75rem;
    margin-bottom: 0.5rem;
  }}
  .keyword-bar-bg {{
    flex: 1;
    height: 4px;
    background: var(--rule);
    border-radius: 2px;
    overflow: hidden;
  }}
  .keyword-bar {{
    height: 100%;
    background: var(--app-color);
    border-radius: 2px;
    opacity: 0.7;
  }}
  .keyword-word {{ font-size: 0.85rem; min-width: 120px; font-weight: 500; }}
  .keyword-score {{ font-size: 0.75rem; color: var(--muted); min-width: 40px; text-align: right; }}

  /* TOPICS */
  .topics-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
    gap: 1.5rem;
  }}
  .topic-card {{
    border: 1px solid var(--rule);
    border-radius: 4px;
    padding: 1.5rem;
    background: white;
  }}
  .topic-number {{
    font-family: 'DM Serif Display', serif;
    font-size: 3rem;
    color: var(--rule);
    line-height: 1;
    margin-bottom: 0.5rem;
  }}
  .topic-words {{ display: flex; flex-wrap: wrap; gap: 0.4rem; margin-top: 0.75rem; }}
  .topic-tag {{
    font-size: 0.75rem;
    padding: 0.2rem 0.6rem;
    background: var(--paper);
    border: 1px solid var(--rule);
    border-radius: 20px;
    color: var(--ink);
  }}
  .topic-tag:first-child {{
    background: var(--ink);
    color: white;
    border-color: var(--ink);
  }}

  /* REVIEWS TABLE */
  .reviews-table {{ width: 100%; border-collapse: collapse; font-size: 0.875rem; }}
  .reviews-table th {{
    text-align: left;
    font-size: 0.7rem;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    color: var(--muted);
    padding: 0.75rem 1rem;
    border-bottom: 2px solid var(--ink);
    font-weight: 600;
  }}
  .reviews-table td {{
    padding: 0.875rem 1rem;
    border-bottom: 1px solid var(--rule);
    vertical-align: top;
  }}
  .reviews-table tr:hover td {{ background: rgba(0,0,0,0.015); }}
  .badge {{
    display: inline-block;
    font-size: 0.7rem;
    padding: 0.2rem 0.5rem;
    border-radius: 3px;
    font-weight: 600;
    letter-spacing: 0.05em;
    text-transform: uppercase;
  }}
  .badge-neg {{ background: #fde8e8; color: var(--negative); }}
  .badge-pos {{ background: #e8f8ee; color: var(--positive); }}
  .badge-neu {{ background: #f0f0f0; color: var(--muted); }}
  .stars-neg {{ color: var(--negative); }}
  .review-text {{ color: var(--muted); line-height: 1.5; max-width: 480px; }}

  /* FOOTER */
  .footer {{
    border-top: 2px solid var(--ink);
    padding: 2rem 4rem;
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-size: 0.8rem;
    color: var(--muted);
  }}
  .footer-brand {{ font-family: 'DM Serif Display', serif; font-size: 1.2rem; color: var(--ink); }}

  @media print {{
    .cover {{ page-break-after: always; min-height: auto; padding: 3rem; }}
    .section {{ page-break-inside: avoid; }}
    .chart-grid {{ grid-template-columns: 1fr 1fr; }}
  }}

  @media (max-width: 768px) {{
    .cover {{ padding: 2rem; }}
    .page {{ padding: 2rem; }}
    .chart-grid {{ grid-template-columns: 1fr; }}
    .footer {{ flex-direction: column; gap: 1rem; padding: 2rem; }}
  }}
</style>
</head>
<body>

<!-- COVER -->
<div class="cover">
  <div>
    <div class="cover-tag">Review Miner · Inteligência Competitiva</div>
  </div>
  <div>
    <h1 class="cover-title">Análise de Reviews<br><em>Apps de Segurança</em><br>Residencial</h1>
    <p class="cover-subtitle">Comparativo competitivo baseado em {meta['total_reviews']} reviews coletadas das lojas Google Play e Apple App Store.</p>
    <div class="cover-meta">
      <div class="cover-meta-item">
        <div class="cover-meta-label">Apps Analisados</div>
        <div class="cover-meta-value">{meta['apps_analyzed']}</div>
      </div>
      <div class="cover-meta-item">
        <div class="cover-meta-label">Total de Reviews</div>
        <div class="cover-meta-value">{meta['total_reviews']:,}</div>
      </div>
      <div class="cover-meta-item">
        <div class="cover-meta-label">Gerado em</div>
        <div class="cover-meta-value" style="font-size:1.1rem">{now}</div>
      </div>
    </div>
  </div>
</div>

<div class="page">

  <!-- SECTION 1: KPIs -->
  <div class="section">
    <div class="section-label">01 · Visão Geral</div>
    <h2 class="section-title">Rating & Satisfação por App</h2>
    <div class="kpi-grid">
"""

    for app in apps:
        m = app_metrics[app]
        color = app_colors[app]
        s = m["sentiment"]
        total_s = sum(s.values()) or 1
        pos_pct = round(s["positive"] / total_s * 100)
        stars = "★" * round(m["avg_rating"]) + "☆" * (5 - round(m["avg_rating"]))
        html += f"""
      <div class="kpi-card" style="--app-color:{color}">
        <div class="kpi-app">{app}</div>
        <div class="kpi-rating">{m['avg_rating']}</div>
        <div class="kpi-stars">{stars}</div>
        <div class="kpi-pos">↑ {pos_pct}% positivas</div>
        <div class="kpi-reviews">{m['total_reviews']} reviews</div>
      </div>"""

    # Build chart JS data
    bar_labels = json.dumps([d["app"] for d in ratings_data])
    bar_values = json.dumps([d["rating"] for d in ratings_data])
    bar_colors = json.dumps([d["color"] for d in ratings_data])

    sent_labels = json.dumps([d["app"] for d in sentiment_data])
    sent_pos = json.dumps([d["positive"] for d in sentiment_data])
    sent_neu = json.dumps([d["neutral"] for d in sentiment_data])
    sent_neg = json.dumps([d["negative"] for d in sentiment_data])
    sent_colors = json.dumps([app_colors[d["app"]] for d in sentiment_data])

    html += f"""
    </div><!-- /kpi-grid -->

    <div class="chart-grid">
      <div class="chart-box">
        <div class="chart-title">Rating Médio por App</div>
        <canvas id="chartRating" height="220"></canvas>
      </div>
      <div class="chart-box">
        <div class="chart-title">Distribuição de Sentimento (%)</div>
        <canvas id="chartSentiment" height="220"></canvas>
      </div>
    </div>
  </div><!-- /section -->

  <!-- SECTION 2: KEYWORDS -->
  <div class="section">
    <div class="section-label">02 · Linguagem dos Usuários</div>
    <h2 class="section-title">Palavras-Chave por App</h2>
    <div class="keywords-grid">
"""

    for app in apps:
        color = app_colors[app]
        kws = keywords_by_app[app]
        max_score = kws[0][1] if kws else 1
        html += f'<div class="keyword-card" style="--app-color:{color}">\n'
        html += f'  <div class="keyword-app">{app}</div>\n'
        for word, score in kws[:8]:
            pct = round(score / max_score * 100)
            html += f"""  <div class="keyword-item">
    <span class="keyword-word">{word}</span>
    <div class="keyword-bar-bg"><div class="keyword-bar" style="width:{pct}%"></div></div>
    <span class="keyword-score">{score:.1f}</span>
  </div>\n"""
        html += "</div>\n"

    html += """
    </div><!-- /keywords-grid -->
  </div><!-- /section -->

  <!-- SECTION 3: TOPICS -->
"""

    if topics:
        html += """
  <div class="section">
    <div class="section-label">03 · Temas Recorrentes</div>
    <h2 class="section-title">Tópicos Identificados por IA</h2>
    <p style="color:var(--muted);margin-bottom:1.5rem;font-size:0.9rem">O modelo LDA analisou todas as reviews e agrupou automaticamente os temas mais discutidos pelos usuários.</p>
    <div class="topics-grid">
"""
        for t in topics:
            html += f"""
      <div class="topic-card">
        <div class="topic-number">0{t['topic_id']}</div>
        <div class="topic-words">
"""
            for word in t["keywords"][:7]:
                html += f'          <span class="topic-tag">{word}</span>\n'
            html += "        </div>\n      </div>\n"
        html += "    </div>\n  </div>\n"

    # Temporal chart
    temporal_datasets = []
    for app in apps:
        d = temporal_js.get(app, {})
        if d.get("months"):
            temporal_datasets.append({
                "label": app,
                "data": d["ratings"],
                "borderColor": app_colors[app],
                "backgroundColor": app_colors[app] + "22",
                "tension": 0.4,
                "pointRadius": 4,
            })

    all_months = sorted(set(m for app in apps for m in temporal_js.get(app, {}).get("months", [])))

    temporal_aligned = []
    for app in apps:
        d = temporal_js.get(app, {})
        month_map = dict(zip(d.get("months", []), d.get("ratings", [])))
        aligned = [month_map.get(m) for m in all_months]
        temporal_aligned.append({
            "label": app,
            "data": aligned,
            "borderColor": app_colors[app],
            "backgroundColor": app_colors[app] + "18",
            "tension": 0.4,
            "pointRadius": 4,
            "spanGaps": True,
        })

    html += f"""
  <!-- SECTION 4: TEMPORAL -->
  <div class="section">
    <div class="section-label">04 · Evolução Temporal</div>
    <h2 class="section-title">Tendência de Rating ao Longo do Tempo</h2>
    <div class="chart-box-full">
      <div class="chart-title">Rating Médio Mensal</div>
      <canvas id="chartTemporal" height="120"></canvas>
    </div>
  </div>

  <!-- SECTION 5: SAMPLE REVIEWS -->
  <div class="section">
    <div class="section-label">05 · Voz do Usuário</div>
    <h2 class="section-title">Amostra de Reviews Críticas</h2>
    <table class="reviews-table">
      <thead>
        <tr>
          <th>App</th>
          <th>Rating</th>
          <th>Sentimento</th>
          <th>Review</th>
          <th>Data</th>
        </tr>
      </thead>
      <tbody>
"""

    for r in neg_reviews:
        rating = int(r.get("rating", 1))
        stars_str = "★" * rating + "☆" * (5 - rating)
        app = r.get("app", "")
        color = app_colors.get(app, "#999")
        content = r.get("content", "")[:160] + ("…" if len(r.get("content", "")) > 160 else "")
        title = r.get("title", "")
        date = r.get("date", "")

        html += f"""
        <tr>
          <td><span style="color:{color};font-weight:600;font-size:0.85rem">{app}</span></td>
          <td><span class="stars-neg" style="font-size:0.8rem">{stars_str}</span></td>
          <td><span class="badge badge-neg">Negativo</span></td>
          <td class="review-text"><strong>{title}</strong><br>{content}</td>
          <td style="color:var(--muted);font-size:0.8rem;white-space:nowrap">{date}</td>
        </tr>"""

    html += f"""
      </tbody>
    </table>
  </div>

</div><!-- /page -->

<div class="footer">
  <div class="footer-brand">Review Miner</div>
  <div>Gerado em {now} · {meta['total_reviews']} reviews · {meta['apps_analyzed']} apps</div>
</div>

<script>
// ---- RATING BAR CHART ----
new Chart(document.getElementById('chartRating'), {{
  type: 'bar',
  data: {{
    labels: {bar_labels},
    datasets: [{{
      data: {bar_values},
      backgroundColor: {bar_colors},
      borderRadius: 4,
      borderSkipped: false,
    }}]
  }},
  options: {{
    indexAxis: 'y',
    responsive: true,
    plugins: {{ legend: {{ display: false }}, tooltip: {{ callbacks: {{ label: ctx => ' ' + ctx.raw + ' estrelas' }} }} }},
    scales: {{
      x: {{ min: 0, max: 5, grid: {{ color: '#f0ece4' }}, ticks: {{ font: {{ size: 11 }} }} }},
      y: {{ grid: {{ display: false }}, ticks: {{ font: {{ size: 12, weight: '500' }} }} }}
    }}
  }}
}});

// ---- SENTIMENT STACKED BAR ----
new Chart(document.getElementById('chartSentiment'), {{
  type: 'bar',
  data: {{
    labels: {sent_labels},
    datasets: [
      {{ label: 'Positivo', data: {sent_pos}, backgroundColor: '#27ae6099', borderRadius: 0 }},
      {{ label: 'Neutro',   data: {sent_neu}, backgroundColor: '#95a5a699', borderRadius: 0 }},
      {{ label: 'Negativo', data: {sent_neg}, backgroundColor: '#e74c3c99', borderRadius: 0 }},
    ]
  }},
  options: {{
    responsive: true,
    plugins: {{
      legend: {{ position: 'bottom', labels: {{ font: {{ size: 11 }} }} }},
      tooltip: {{ callbacks: {{ label: ctx => ctx.dataset.label + ': ' + ctx.raw + '%' }} }}
    }},
    scales: {{
      x: {{ stacked: true, grid: {{ display: false }}, ticks: {{ font: {{ size: 11 }} }} }},
      y: {{ stacked: true, max: 100, grid: {{ color: '#f0ece4' }}, ticks: {{ callback: v => v + '%', font: {{ size: 11 }} }} }}
    }}
  }}
}});

// ---- TEMPORAL LINE CHART ----
new Chart(document.getElementById('chartTemporal'), {{
  type: 'line',
  data: {{
    labels: {json.dumps(all_months)},
    datasets: {json.dumps(temporal_aligned)}
  }},
  options: {{
    responsive: true,
    plugins: {{ legend: {{ position: 'bottom', labels: {{ font: {{ size: 11 }}, usePointStyle: true }} }} }},
    scales: {{
      x: {{ grid: {{ color: '#f0ece4' }}, ticks: {{ font: {{ size: 10 }} }} }},
      y: {{ min: 1, max: 5, grid: {{ color: '#f0ece4' }}, ticks: {{ font: {{ size: 11 }} }} }}
    }}
  }}
}});
</script>
</body>
</html>"""

    return html


if __name__ == "__main__":
    print("📄 Gerando relatório HTML...\n")

    try:
        analysis, reviews = load_data()
    except FileNotFoundError:
        print("❌ Dados não encontrados. Rode `python main.py` primeiro!")
        exit(1)

    html = generate_html(analysis, reviews)

    os.makedirs("report", exist_ok=True)
    output_path = "report/review_miner_report.html"

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html)

    size_kb = os.path.getsize(output_path) / 1024
    print(f"✅ Relatório gerado com sucesso!")
    print(f"   📁 Arquivo: {output_path}")
    print(f"   📦 Tamanho: {size_kb:.1f} KB")
    print(f"\n💡 Para abrir: open {output_path}")
    print(f"💡 Para salvar como PDF: Cmd+P no browser → 'Salvar como PDF'")
