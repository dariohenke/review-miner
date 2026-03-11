import json
import os
import re
from collections import Counter
from datetime import datetime
import pandas as pd

try:
    from textblob import TextBlob
    TEXTBLOB_AVAILABLE = True
except ImportError:
    TEXTBLOB_AVAILABLE = False

try:
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.decomposition import LatentDirichletAllocation
    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False

STOP_WORDS = {
    "the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for",
    "of", "with", "by", "from", "is", "are", "was", "were", "be", "been",
    "have", "has", "had", "do", "does", "did", "will", "would", "could",
    "should", "may", "might", "this", "that", "these", "those", "i", "you",
    "he", "she", "it", "we", "they", "my", "your", "his", "her", "its",
    "our", "their", "not", "no", "so", "if", "as", "up", "out", "about",
    "just", "get", "app", "use", "using", "used", "very", "really", "also",
    "can", "now", "s", "t", "re", "ve", "ll", "d", "m"
}

POSITIVE_WORDS = {
    "great", "excellent", "amazing", "wonderful", "fantastic", "perfect",
    "love", "awesome", "best", "good", "nice", "easy", "helpful", "reliable",
    "fast", "smooth", "works", "responsive", "intuitive", "clear"
}

NEGATIVE_WORDS = {
    "terrible", "awful", "horrible", "bad", "worst", "hate", "useless",
    "broken", "crash", "bug", "slow", "freezes", "glitch", "issue",
    "problem", "fail", "error", "disappointing", "poor", "annoying",
    "laggy", "drain", "battery", "expensive", "waste"
}


def simple_sentiment(text: str) -> dict:
    words = set(re.findall(r'\w+', text.lower()))
    pos_score = len(words & POSITIVE_WORDS)
    neg_score = len(words & NEGATIVE_WORDS)

    if pos_score > neg_score:
        label = "positive"
        score = min(1.0, pos_score / (pos_score + neg_score + 1))
    elif neg_score > pos_score:
        label = "negative"
        score = -min(1.0, neg_score / (pos_score + neg_score + 1))
    else:
        label = "neutral"
        score = 0.0

    return {"label": label, "score": round(score, 3)}


def textblob_sentiment(text: str) -> dict:
    blob = TextBlob(text)
    polarity = blob.sentiment.polarity

    if polarity > 0.1:
        label = "positive"
    elif polarity < -0.1:
        label = "negative"
    else:
        label = "neutral"

    return {"label": label, "score": round(polarity, 3)}


def analyze_sentiment(text: str) -> dict:
    if TEXTBLOB_AVAILABLE and text.strip():
        return textblob_sentiment(text)
    return simple_sentiment(text)


def extract_keywords(texts: list, top_n: int = 20) -> list:
    if not texts:
        return []

    if SKLEARN_AVAILABLE:
        try:
            vectorizer = TfidfVectorizer(
                max_features=top_n * 2,
                stop_words='english',
                ngram_range=(1, 2)
            )
            tfidf_matrix = vectorizer.fit_transform(texts)
            scores = tfidf_matrix.sum(axis=0).A1
            feature_names = vectorizer.get_feature_names_out()
            keyword_scores = sorted(
                zip(feature_names, scores),
                key=lambda x: x[1],
                reverse=True
            )
            return [(word, round(float(score), 3)) for word, score in keyword_scores[:top_n]]
        except Exception:
            pass

    all_words = []
    for text in texts:
        words = re.findall(r'\b[a-z]{3,}\b', text.lower())
        all_words.extend([w for w in words if w not in STOP_WORDS])

    counter = Counter(all_words)
    return [(word, count) for word, count in counter.most_common(top_n)]


def detect_topics(texts: list, n_topics: int = 5) -> list:
    if not SKLEARN_AVAILABLE or len(texts) < 10:
        return []

    try:
        vectorizer = TfidfVectorizer(
            max_features=500,
            stop_words='english',
            max_df=0.95,
            min_df=3
        )
        dtm = vectorizer.fit_transform(texts)
        feature_names = vectorizer.get_feature_names_out()

        lda = LatentDirichletAllocation(n_components=n_topics, random_state=42, max_iter=10)
        lda.fit(dtm)

        topics = []
        for topic_idx, topic in enumerate(lda.components_):
            top_words = [feature_names[i] for i in topic.argsort()[:-9:-1]]
            topics.append({
                "topic_id": topic_idx + 1,
                "keywords": top_words,
                "label": f"Tópico {topic_idx + 1}: {', '.join(top_words[:3])}"
            })

        return topics
    except Exception as e:
        print(f"⚠️  Erro no topic modeling: {e}")
        return []


def analyze_reviews(reviews: list) -> dict:
    if not reviews:
        print("❌ Nenhuma review para analisar")
        return {}

    print(f"\n🔬 Analisando {len(reviews)} reviews...\n")

    df = pd.DataFrame(reviews)

    for col in ["content", "title", "rating", "app", "store", "date"]:
        if col not in df.columns:
            df[col] = ""

    df["rating"] = pd.to_numeric(df["rating"], errors="coerce").fillna(0)
    df["full_text"] = (df["title"].fillna("") + " " + df["content"].fillna("")).str.strip()

    print("  🧠 Calculando sentimentos...")
    sentiments = df["full_text"].apply(lambda text: analyze_sentiment(text) if text else {"label": "neutral", "score": 0})
    df["sentiment_label"] = sentiments.apply(lambda x: x["label"])
    df["sentiment_score"] = sentiments.apply(lambda x: x["score"])

    print("  📊 Calculando métricas por app...")
    app_metrics = {}
    for app_name, group in df.groupby("app"):
        texts = group["full_text"].dropna().tolist()
        keywords = extract_keywords(texts, top_n=15)
        rating_dist = group["rating"].value_counts().sort_index().to_dict()

        app_metrics[app_name] = {
            "total_reviews": len(group),
            "avg_rating": round(group["rating"].mean(), 2),
            "rating_distribution": {int(k): int(v) for k, v in rating_dist.items()},
            "sentiment": {
                "positive": int((group["sentiment_label"] == "positive").sum()),
                "neutral": int((group["sentiment_label"] == "neutral").sum()),
                "negative": int((group["sentiment_label"] == "negative").sum()),
            },
            "sentiment_score_avg": round(group["sentiment_score"].mean(), 3),
            "top_keywords": keywords,
            "stores": group["store"].value_counts().to_dict(),
        }

    print("  🗺️  Detectando tópicos...")
    all_texts = df["full_text"].dropna().tolist()
    global_topics = detect_topics(all_texts)

    print("  📅 Analisando tendências temporais...")
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df["month"] = df["date"].dt.to_period("M").astype(str)

    temporal = {}
    for app_name, group in df.groupby("app"):
        monthly = group.groupby("month").agg(
            avg_rating=("rating", "mean"),
            avg_sentiment=("sentiment_score", "mean"),
            count=("rating", "count")
        ).reset_index()
        temporal[app_name] = monthly.to_dict(orient="records")

    if "thumbs_up" in df.columns:
        df["thumbs_up"] = pd.to_numeric(df["thumbs_up"], errors="coerce").fillna(0)
        top_reviews = df.nlargest(10, "thumbs_up")[
            ["app", "store", "rating", "sentiment_label", "full_text", "thumbs_up", "date"]
        ].to_dict(orient="records")
    else:
        top_reviews = []

    result = {
        "metadata": {
            "total_reviews": len(df),
            "apps_analyzed": df["app"].nunique(),
            "date_range": {
                "start": str(df["date"].min()),
                "end": str(df["date"].max())
            },
            "analyzed_at": datetime.now().isoformat()
        },
        "app_metrics": app_metrics,
        "global_topics": global_topics,
        "temporal_trends": temporal,
        "top_helpful_reviews": top_reviews,
    }

    print(f"\n✅ Análise concluída!")
    print(f"   {len(app_metrics)} apps | {len(global_topics)} tópicos descobertos")

    return result


def save_analysis(analysis: dict, filepath: str = "data/analysis.json") -> None:
    os.makedirs(os.path.dirname(filepath), exist_ok=True)

    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(analysis, f, ensure_ascii=False, indent=2, default=str)

    print(f"💾 Análise salva em: {filepath}")