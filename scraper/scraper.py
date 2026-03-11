import time, json, os, random
from datetime import datetime

try:
    from google_play_scraper import reviews as gplay_reviews, Sort
    GOOGLE_AVAILABLE = True
except ImportError:
    GOOGLE_AVAILABLE = False
    print("⚠️  Instale: pip install google-play-scraper")

APPS = {
    "Ring":       {"google_id": "com.ringapp"},
    "Arlo":       {"google_id": "com.arlo.app"},
    "SimpliSafe": {"google_id": "com.simplisafe.mobile"},
    "ADT":        {"google_id": "com.adt.adtcontrolalarm"},
    "Abode":      {"google_id": "com.abode.abode"},
}

def scrape_google_play(app_id, app_name, count=200):
    if not GOOGLE_AVAILABLE:
        return []
    print(f"  📱 Google Play → {app_name}...")
    try:
        result, _ = gplay_reviews(app_id, lang='en', country='us', sort=Sort.NEWEST, count=count)
        reviews = [{
            "id": r.get("reviewId", ""),
            "app": app_name,
            "store": "google_play",
            "author": r.get("userName", "Anonymous"),
            "rating": r.get("score", 0),
            "title": r.get("title", ""),
            "content": r.get("content", ""),
            "date": r.get("at").strftime("%Y-%m-%d") if hasattr(r.get("at"), "strftime") else str(r.get("at", "")),
            "thumbs_up": r.get("thumbsUpCount", 0),
            "collected_at": datetime.now().isoformat()
        } for r in result]
        print(f"     ✅ {len(reviews)} reviews coletadas")
        return reviews
    except Exception as e:
        print(f"     ❌ Erro: {e}")
        return []

def scrape_all(count_per_app=100):
    all_reviews = []
    print("\n🚀 Iniciando coleta...\n" + "="*50)
    for app_name, info in APPS.items():
        print(f"\n🏢 {app_name}")
        reviews = scrape_google_play(info["google_id"], app_name, count_per_app)
        all_reviews.extend(reviews)
        wait = random.uniform(3, 6)
        print(f"     ⏳ Aguardando {wait:.1f}s...")
        time.sleep(wait)
    print(f"\n{'='*50}\n✅ Total: {len(all_reviews)} reviews")
    return all_reviews

def save_reviews(reviews, filepath="data/reviews_raw.json"):
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(reviews, f, ensure_ascii=False, indent=2)
    print(f"💾 Salvo em: {filepath}")

if __name__ == "__main__":
    reviews = scrape_all(count_per_app=100)
    if reviews:
        save_reviews(reviews, "data/reviews_raw.json")
