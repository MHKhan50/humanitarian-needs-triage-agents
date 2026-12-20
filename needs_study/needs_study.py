"""Do needs classifiers find the rare, urgent requests, and do they hold up across message sources?

Data: Figure Eight multilingual disaster response messages (Haiti 2010, Chile 2010, Pakistan floods 2010 and other
events; distributed by Appen/Figure Eight, loaded from `community-datasets/disaster_response_messages`): English
text of ~26,000 messages labelled with 36 needs categories (water, food, shelter, medical help, missing people...),
and the source genre: direct messages, news or social media.

A classifier per category (TF-IDF word 1-2-grams + logistic regression, class-balanced), trained on the training
split. For each category on the test split: prevalence, recall and precision at a 0.5 threshold, and average
precision. Then the transfer test: train on news and social messages only and score on direct messages (the
requests people send for help), against a model trained on all genres.
"""

from __future__ import annotations

import argparse
import json
import os

import numpy as np
import pandas as pd

NON_LABEL = {"split", "message", "original", "genre", "id"}
SEED = 0


def load() -> dict:
    from datasets import load_dataset

    d = load_dataset("community-datasets/disaster_response_messages")
    return {k: d[k].to_pandas() for k in d}


def label_cols(df: pd.DataFrame) -> list:
    return [c for c in df.columns if c not in NON_LABEL and c != "PII" and pd.api.types.is_numeric_dtype(df[c])]


def fit_predict(tr: pd.DataFrame, te: pd.DataFrame, cats: list):
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression

    vec = TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True, max_features=200000)
    Xtr, Xte = vec.fit_transform(tr.message.astype(str)), vec.transform(te.message.astype(str))
    P = {}
    for c in cats:
        y = (tr[c] > 0).astype(int)
        if y.sum() < 5:
            P[c] = np.zeros(len(te))
            continue
        m = LogisticRegression(max_iter=2000, C=4.0, class_weight="balanced").fit(Xtr, y)
        P[c] = m.predict_proba(Xte)[:, 1]
    return P


def metrics(te: pd.DataFrame, P: dict, cats: list) -> dict:
    from sklearn.metrics import average_precision_score

    out = {}
    for c in cats:
        y = (te[c] > 0).astype(int).to_numpy()
        p = P[c]
        pred = p >= 0.5
        out[c] = {
            "prevalence": float(y.mean()),
            "positives": int(y.sum()),
            "recall": float(pred[y == 1].mean()) if y.sum() else float("nan"),
            "precision": float(y[pred].mean()) if pred.any() else float("nan"),
            "average_precision": float(average_precision_score(y, p)) if 0 < y.sum() < len(y) else float("nan"),
        }
    return out


def run(splits: dict, out: str) -> dict:
    os.makedirs(out, exist_ok=True)
    tr = pd.concat([splits[k] for k in splits if k != "test"])
    te = splits["test"]
    cats = [c for c in label_cols(tr) if c != "related"]
    res = {
        "train": int(len(tr)),
        "test": int(len(te)),
        "genres_test": te.genre.value_counts().to_dict(),
        "categories": cats,
    }
    res["all_genres"] = metrics(te, fit_predict(tr, te, cats), cats)
    direct_te = te[te.genre == "direct"]
    res["transfer"] = {
        "test_direct": int(len(direct_te)),
        "trained_all": metrics(direct_te, fit_predict(tr, direct_te, cats), cats),
        "trained_news_social": metrics(direct_te, fit_predict(tr[tr.genre != "direct"], direct_te, cats), cats),
    }
    with open(os.path.join(out, "summary.json"), "w") as fh:
        json.dump(res, fh, indent=1)
    for c in sorted(cats, key=lambda c: res["all_genres"][c]["prevalence"]):
        a = res["all_genres"][c]
        t1 = res["transfer"]["trained_all"][c]
        t2 = res["transfer"]["trained_news_social"][c]
        print(
            f"{c:24s} prev {a['prevalence']:.3f} AP {a['average_precision']:.2f} rec {a['recall']:.2f} | direct: "
            f"AP all {t1['average_precision']:.2f} news+social {t2['average_precision']:.2f}",
            flush=True,
        )
    return res


def figure(res: dict, path: str):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    A = res["all_genres"]
    T = res["transfer"]
    cats = [c for c in res["categories"] if A[c]["positives"] >= 20]
    prev = np.array([A[c]["prevalence"] for c in cats])
    ap = np.array([A[c]["average_precision"] for c in cats])
    fig, ax = plt.subplots(1, 2, figsize=(12, 4.6))
    ax[0].scatter(prev, ap, color="#1f5fbf", s=25)
    for c, x, y in zip(cats, prev, ap):
        if c in (
            "water",
            "food",
            "shelter",
            "medical_help",
            "missing_people",
            "search_and_rescue",
            "death",
            "refugees",
        ):
            ax[0].annotate(c.replace("_", " "), (x, y), fontsize=8, xytext=(3, 3), textcoords="offset points")
    ax[0].set_xscale("log")
    ax[0].set_xlabel("Share of test messages with the need (log)")
    ax[0].set_ylabel("Average precision")
    ax[0].set_title("Rarer needs are found less reliably")
    ax[0].set_ylim(0, 1)
    sel = [c for c in cats if T["trained_all"][c]["positives"] >= 20]
    a1 = np.array([T["trained_all"][c]["average_precision"] for c in sel])
    a2 = np.array([T["trained_news_social"][c]["average_precision"] for c in sel])
    ax[1].scatter(a1, a2, color="#d62728", s=25)
    ax[1].plot([0, 1], [0, 1], color="#9e9e9e", lw=1)
    ax[1].set_xlabel("Direct messages: trained on all genres")
    ax[1].set_ylabel("Trained on news and social only")
    ax[1].set_title("Points below the line lose accuracy on direct requests")
    ax[1].set_xlim(0, 1)
    ax[1].set_ylim(0, 1)
    for a in ax:
        a.spines[["top", "right"]].set_visible(False)
        a.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(path, dpi=160)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="needs_study/results")
    a = ap.parse_args()
    s = load()
    print({k: len(v) for k, v in s.items()}, flush=True)
    res = run(s, a.out)
    figure(res, os.path.join(a.out, "needs.png"))


if __name__ == "__main__":
    main()
