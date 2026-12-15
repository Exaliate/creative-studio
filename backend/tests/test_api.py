import base64
import io
import os
import sys

import numpy as np
import pytest
from PIL import Image

os.environ["TASTE_ENGINE"] = "features"  # no model download in tests
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from fastapi.testclient import TestClient  # noqa: E402

from app import app  # noqa: E402
from taste import predict, project  # noqa: E402

client = TestClient(app)


def img(colour, noise=0, seed=0):
    rng = np.random.default_rng(seed)
    a = np.full((48, 48, 3), colour, dtype=np.float32) + rng.normal(0, noise, (48, 48, 3))
    buf = io.BytesIO()
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(buf, "PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def refs():
    groups = [((230, 90, 40), 2), ((30, 60, 200), -1), ((120, 120, 120), -2), ((240, 200, 60), 1)]
    out = []
    for g, (c, r) in enumerate(groups):
        for k in range(3):
            out.append({"id": f"{g}-{k}", "img": img(c, 8, g * 10 + k), "rating": r if k < 2 else None})
    return out


def test_health():
    assert client.get("/health").json()["engine"] == "features"


def test_taste_groups_similar_images_and_predicts():
    res = client.post("/taste", json={"refs": refs()})
    assert res.status_code == 200
    body = res.json()
    pts = {p["id"]: p for p in body["points"]}
    assert len(pts) == 12 and body["method"] == "umap"
    xy = {k: np.array([p["x"], p["y"]]) for k, p in pts.items()}
    # each unrated image's nearest neighbour is from its own colour group
    for g in range(4):
        me = xy[f"{g}-2"]
        nearest = min((k for k in xy if k != f"{g}-2"), key=lambda k: np.linalg.norm(xy[k] - me))
        assert nearest.startswith(f"{g}-")
    # predictions follow the group's ratings
    assert pts["0-2"]["pred"] > pts["2-2"]["pred"]
    assert pts["0-0"]["pred"] is None  # rated items get no prediction


def test_small_sets_use_pca():
    res = client.post("/taste", json={"refs": refs()[:3]})
    assert res.json()["method"] == "pca"


def test_bad_image_is_400():
    res = client.post("/taste", json={"refs": [{"id": "x", "img": "data:image/png;base64,AAAA"}]})
    assert res.status_code == 400


def test_predict_needs_two_ratings():
    v = np.eye(3)
    assert predict(v, [1, None, None]) == [None, None, None]


def test_project_range():
    y = project(np.random.default_rng(0).normal(size=(20, 8)))
    assert y.min() >= 0 and y.max() <= 1
