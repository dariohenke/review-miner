import os
import json
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'scraper'))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'analyzer'))

from analyzer import analyze_reviews, save_analysis


def load_or_generate_reviews() -> list:
    reviews_path = "data/reviews_raw.json"

    if os.path.exists(reviews_path):
        print(f"📂 Encontrei reviews em {reviews_path}")
        with open(reviews_path) as f:
            reviews = json.load(f)
        print(f"   {len(reviews)} reviews carregadas")
        return reviews

    print("📊 Nenhuma review encontrada. Gerando dados de demonstração...")
    from demo_data import generate_demo_reviews
    reviews = generate_demo_reviews(n_per_app=80)

    os.makedirs("data", exist_ok=True)
    with open(reviews_path, "w") as f:
        json.dump(reviews, f, ensure_ascii=False, indent=2)

    print(f"✅ {len(reviews)} reviews demo geradas")
    return reviews


def main():
    print("=" * 60)
    print("  🔍 REVIEW MINER — Análise Competitiva de Apps de Segurança")
    print("=" * 60)

    reviews = load_or_generate_reviews()
    analysis = analyze_reviews(reviews)
    save_analysis(analysis, "data/analysis.json")

    print("\n" + "=" * 60)
    print("  📊 RESUMO DOS RESULTADOS")
    print("=" * 60)

    for app, metrics in analysis.get("app_metrics", {}).items():
        sent = metrics["sentiment"]
        total = sent["positive"] + sent["neutral"] + sent["negative"]
        pos_pct = sent["positive"] / total * 100 if total > 0 else 0

        print(f"\n  {app}")
        print(f"    ⭐ Rating médio:  {metrics['avg_rating']}")
        print(f"    📝 Reviews:       {metrics['total_reviews']}")
        print(f"    😊 Positivas:     {pos_pct:.0f}%")

        if metrics.get("top_keywords"):
            top3 = [kw[0] for kw in metrics["top_keywords"][:3]]
            print(f"    🔑 Palavras-chave: {', '.join(top3)}")

    print(f"\n{'='*60}")
    print("  ✅ Pipeline concluído! Dados salvos em data/analysis.json")
    print("  💡 Para ver o dashboard interativo, rode:")
    print("     streamlit run dashboard/app.py")
    print("=" * 60)


if __name__ == "__main__":
    main()