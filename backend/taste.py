"""Projection, rating prediction and taste summary."""
from __future__ import annotations

import numpy as np


def project(vectors: np.ndarray, method: str = "umap", seed: int = 42) -> np.ndarray:
    """Return 2-D coordinates scaled to [0, 1]."""
    n = len(vectors)
    if n == 0:
        return np.zeros((0, 2))
    if n == 1:
        return np.array([[0.5, 0.5]])
    if n < 5 or method == "pca":
        x = vectors - vectors.mean(0)
        u, s, _ = np.linalg.svd(x, full_matrices=False)
        y = u[:, :2] * s[:2] if u.shape[1] >= 2 else np.c_[u[:, 0] * s[0], np.zeros(n)]
    else:
        import umap

        y = umap.UMAP(
            n_neighbors=max(2, min(15, round(n ** 0.5))),
            min_dist=0.15,
            metric="cosine",
            random_state=seed,
            init="random" if n < 10 else "spectral",
        ).fit_transform(vectors)
    lo, hi = y.min(0), y.max(0)
    return (y - lo) / np.where(hi - lo > 1e-9, hi - lo, 1)


def predict(vectors: np.ndarray, ratings: list[float | None]) -> list[float | None]:
    """Kernel-weighted rating for unrated items: r_u = sum w r / sum w, w = exp(-d^2 / 2h^2)."""
    rated = [i for i, r in enumerate(ratings) if r is not None]
    if len(rated) < 2:
        return [None] * len(ratings)
    z = (vectors - vectors.mean(0)) / np.where(vectors.std(0) > 1e-9, vectors.std(0), 1)
    d2 = ((z[:, None, :] - z[None, :, :]) ** 2).sum(-1)
    iu = np.triu_indices(len(z), 1)
    h = np.median(np.sqrt(d2[iu])) or 1.0
    r = np.array([ratings[i] for i in rated], dtype=float)
    out: list[float | None] = []
    for i, rating in enumerate(ratings):
        if rating is not None:
            out.append(None)
            continue
        w = np.exp(-d2[i, rated] / (2 * h * h))
        out.append(float((w * r).sum() / w.sum()) if w.sum() > 1e-12 else None)
    return out


def leanings(scores: np.ndarray | None, ratings: list[float | None], labels: list[str], top: int = 4):
    """Pearson r between ratings and each concept score; strongest first."""
    if scores is None:
        return []
    idx = [i for i, r in enumerate(ratings) if r is not None]
    if len(idx) < 4:
        return []
    r = np.array([ratings[i] for i in idx], dtype=float)
    out = []
    for k, label in enumerate(labels):
        s = scores[idx, k]
        if s.std() < 1e-9 or r.std() < 1e-9:
            continue
        out.append({"concept": label, "r": float(np.corrcoef(s, r)[0, 1])})
    out.sort(key=lambda x: -abs(x["r"]))
    return out[:top]
