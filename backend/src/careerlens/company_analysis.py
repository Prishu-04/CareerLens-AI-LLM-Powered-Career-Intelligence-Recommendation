"""Reproducible synthetic review sentiment and interpretable theme analysis."""

from collections import Counter
from datetime import date

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report

from careerlens.corpus import generate

VERSION = "tfidf-logreg-v1"
LABELS = {"clear": "positive", "confusing": "negative", "routine": "neutral"}


def labeled_reviews() -> list[tuple[str, str, str, date]]:
    return [
        (r.id, r.company, r.body, date.fromisoformat(r.day))
        for r in generate()
        if r.kind == "review"
    ]


def analysis(rows: list[tuple[str, str, str, date]]) -> dict[str, object]:
    if not rows:
        return {"count": 0, "distribution": {}, "themes": [], "protocol": VERSION}
    texts = [r[2] for r in rows]
    y = [
        next((label for token, label in LABELS.items() if token in text), "neutral")
        for text in texts
    ]
    vector = TfidfVectorizer(ngram_range=(1, 2), min_df=1, stop_words="english")
    x = vector.fit_transform(texts)
    terms = vector.get_feature_names_out()
    themes = []
    if len(set(y)) > 1:
        model = LogisticRegression(
            max_iter=500, random_state=27041, class_weight="balanced"
        ).fit(x, y)
        weights_by_class = model.coef_
        if len(model.classes_) == 2 and weights_by_class.shape[0] == 1:
            weights_by_class = [-weights_by_class[0], weights_by_class[0]]
        for label, weights in zip(model.classes_, weights_by_class, strict=True):
            top = weights.argsort()[-5:][::-1]
            themes.append({"sentiment": str(label), "terms": [str(terms[i]) for i in top]})
    return {
        "count": len(rows),
        "distribution": dict(Counter(y)),
        "themes": themes,
        "protocol": VERSION,
        "starts": min(r[3] for r in rows).isoformat(),
        "ends": max(r[3] for r in rows).isoformat(),
    }


def validation_report() -> dict[str, object]:
    rows = labeled_reviews()
    train = [r for r in rows if r[3].year < 2022]
    validation = [r for r in rows if 2022 <= r[3].year < 2024]
    y_train = [next((v for k, v in LABELS.items() if k in r[2]), "neutral") for r in train]
    y_val = [next((v for k, v in LABELS.items() if k in r[2]), "neutral") for r in validation]
    vector = TfidfVectorizer(ngram_range=(1, 2), stop_words="english")
    x_train = vector.fit_transform([r[2] for r in train])
    model = LogisticRegression(max_iter=500, random_state=27041).fit(x_train, y_train)
    pred = model.predict(vector.transform([r[2] for r in validation]))
    return {
        "protocol": VERSION,
        "split": "train <2022; validation 2022-2023",
        "train_count": len(train),
        "validation_count": len(validation),
        "train_classes": dict(Counter(y_train)),
        "validation_classes": dict(Counter(y_val)),
        "metrics": classification_report(y_val, pred, output_dict=True, zero_division=0),
    }
