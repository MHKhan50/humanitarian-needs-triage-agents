import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "needs_study"))
import needs_study as ns  # noqa: E402


def _fake(n, seed):
    rng = np.random.default_rng(seed)
    rows = []
    for i in range(n):
        w, f = rng.random() < 0.2, rng.random() < 0.05
        g = rng.choice(["direct", "news", "social"])
        msg = ("we need water " if w else "") + ("no food here " if f else "") + f"message {i} {g}"
        rows.append(
            {
                "id": i,
                "message": msg,
                "original": "",
                "genre": g,
                "related": 1,
                "PII": 0,
                "water": int(w),
                "food": int(f),
            }
        )
    return pd.DataFrame(rows)


def test_run(tmp_path):
    res = ns.run({"train": _fake(800, 0), "validation": _fake(100, 1), "test": _fake(400, 2)}, str(tmp_path))
    assert res["categories"] == ["water", "food"]
    assert res["all_genres"]["water"]["average_precision"] > 0.9
    assert "trained_news_social" in res["transfer"]
    ns.figure(res, str(tmp_path / "f.png"))
