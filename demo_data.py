import json
import random
import os
from datetime import datetime, timedelta

APPS = ["Ring", "Arlo", "SimpliSafe", "ADT", "Abode"]

POSITIVE_REVIEWS = [
    ("Love this app!", "Works perfectly with my security system. Very easy to set up and use daily."),
    ("Great security app", "Camera quality is excellent. Night vision works great. App is very responsive."),
    ("Highly recommend", "Best home security I've used. The motion detection is accurate and fast."),
    ("Perfect for home security", "Easy installation, great app interface. Live view is crystal clear."),
    ("Excellent product", "The app works flawlessly. Setup was straightforward. Love the real-time alerts."),
    ("5 stars!", "Very reliable system. The app never crashes and notifications arrive instantly."),
    ("Amazing!", "Great camera quality and the two-way audio works perfectly. Highly recommend."),
    ("Best security app", "Very user friendly. The interface is clean and intuitive. Works as advertised."),
]

NEGATIVE_REVIEWS = [
    ("Constant crashes", "App crashes every time I try to view live footage. Very frustrating. Needs fixing badly."),
    ("Terrible battery drain", "This app drains my phone battery in hours. Unusable. Please fix this issue."),
    ("Subscription too expensive", "Great hardware but the monthly subscription cost is way too high for basic features."),
    ("Poor customer support", "Camera stopped working after firmware update. Support takes days to respond. Very disappointed."),
    ("Motion detection issues", "Tons of false alerts for everything: wind, shadows, bugs. Very annoying and unreliable."),
    ("App keeps logging me out", "Randomly logs me out multiple times a day. Have to re-enter password constantly. Very annoying."),
    ("Video quality bad at night", "Daytime video is fine but night vision is very grainy and dark. Expected much better quality."),
    ("Connectivity issues", "Camera goes offline constantly. Customer support was no help. Returning this product."),
]

NEUTRAL_REVIEWS = [
    ("Decent app", "Works okay most of the time. Some minor bugs but nothing terrible. Average experience overall."),
    ("It's fine", "Does what it promises. Nothing special but no major issues either. Camera quality is average."),
    ("Mixed feelings", "Setup was easy but the app interface feels outdated. Works well enough for basic monitoring."),
    ("Average experience", "Camera quality is decent. App could be improved with better notification options and settings."),
    ("Okay for the price", "Works as expected. Nothing amazing but reliable enough. Could use some feature updates."),
]


def generate_demo_reviews(n_per_app: int = 80) -> list:
    reviews = []
    review_id = 1
    now = datetime.now()

    for app_name in APPS:
        profiles = {
            "Ring":       {"pos": 0.55, "neg": 0.28, "neu": 0.17, "avg_rating": 3.6},
            "Arlo":       {"pos": 0.60, "neg": 0.22, "neu": 0.18, "avg_rating": 3.9},
            "SimpliSafe": {"pos": 0.65, "neg": 0.18, "neu": 0.17, "avg_rating": 4.1},
            "ADT":        {"pos": 0.45, "neg": 0.38, "neu": 0.17, "avg_rating": 3.1},
            "Abode":      {"pos": 0.58, "neg": 0.25, "neu": 0.17, "avg_rating": 3.7},
        }

        profile = profiles.get(app_name, {"pos": 0.5, "neg": 0.3, "neu": 0.2, "avg_rating": 3.5})

        for _ in range(n_per_app):
            rand = random.random()
            if rand < profile["pos"]:
                title, content = random.choice(POSITIVE_REVIEWS)
                rating = random.choices([3, 4, 5], weights=[0.1, 0.3, 0.6])[0]
            elif rand < profile["pos"] + profile["neg"]:
                title, content = random.choice(NEGATIVE_REVIEWS)
                rating = random.choices([1, 2, 3], weights=[0.5, 0.3, 0.2])[0]
            else:
                title, content = random.choice(NEUTRAL_REVIEWS)
                rating = random.choices([2, 3, 4], weights=[0.2, 0.5, 0.3])[0]

            days_ago = random.randint(0, 180)
            review_date = now - timedelta(days=days_ago)
            store = random.choice(["google_play", "apple_store"])

            reviews.append({
                "id": f"demo_{review_id:05d}",
                "app": app_name,
                "store": store,
                "author": f"User{random.randint(1000, 9999)}",
                "rating": rating,
                "title": title,
                "content": content,
                "date": review_date.strftime("%Y-%m-%d"),
                "thumbs_up": random.randint(0, 50) if store == "google_play" else 0,
                "collected_at": datetime.now().isoformat(),
                "is_demo": True
            })

            review_id += 1

    random.shuffle(reviews)
    return reviews


if __name__ == "__main__":
    print("🎲 Gerando dados de demonstração...")
    reviews = generate_demo_reviews(n_per_app=80)
    os.makedirs("data", exist_ok=True)

    with open("data/reviews_raw.json", "w", encoding="utf-8") as f:
        json.dump(reviews, f, ensure_ascii=False, indent=2)

    print(f"✅ {len(reviews)} reviews geradas!")
    print(f"   Apps: {', '.join(APPS)}")
    print(f"   Arquivo: data/reviews_raw.json")
    print(f"\n💡 Agora rode: python main.py")