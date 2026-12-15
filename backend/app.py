"""Taste Map backend.

Run:  uvicorn app:app --port 8000
Then open index.html locally, go to Taste Map and choose "Python backend".
"""
from __future__ import annotations

import numpy as np
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from embed import CONCEPTS, decode_image, get_embedder, image_key
from taste import leanings, predict, project

app = FastAPI(title="Creative studio: Taste Map backend")
# The page is opened from file:// or a local dev server, so allow any origin.
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

_cache: dict[tuple[str, str], np.ndarray] = {}


class Ref(BaseModel):
    id: str
    img: str = Field(description="data URL or base64 image")
    rating: float | None = Field(default=None, ge=-2, le=2)


class TasteRequest(BaseModel):
    refs: list[Ref]
    method: str = Field(default="umap", pattern="^(umap|pca)$")


@app.get("/health")
def health():
    e = get_embedder()
    return {"ok": True, "engine": e.name, "model": getattr(e, "label", "21 colour and texture features")}


@app.post("/taste")
def taste(req: TasteRequest):
    if len(req.refs) > 500:
        raise HTTPException(413, "At most 500 references per request")
    e = get_embedder()
    vecs = []
    todo = [(i, r) for i, r in enumerate(req.refs) if (e.name, image_key(r.img)) not in _cache]
    if todo:
        try:
            imgs = [decode_image(r.img) for _, r in todo]
        except Exception as exc:
            raise HTTPException(400, f"Could not read an image: {exc}") from exc
        for (_, r), v in zip(todo, e.embed(imgs)):
            _cache[(e.name, image_key(r.img))] = v
    vecs = np.stack([_cache[(e.name, image_key(r.img))] for r in req.refs]) if req.refs else np.zeros((0, e.dim))
    xy = project(vecs, req.method)
    ratings = [r.rating for r in req.refs]
    preds = predict(vecs, ratings)
    return {
        "engine": e.name,
        "model": getattr(e, "label", "21 colour and texture features"),
        "method": "pca" if len(vecs) < 5 else req.method,
        "points": [{"id": r.id, "x": float(x), "y": float(y), "pred": p} for r, (x, y), p in zip(req.refs, xy, preds)],
        "leanings": leanings(e.concepts(vecs), ratings, CONCEPTS),
    }
