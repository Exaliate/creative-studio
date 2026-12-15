"""Image embedders for the Taste Map.

Two engines share one interface:

* ``ClipEmbedder``: OpenCLIP ViT-B/32 image embeddings (512-d, L2-normalised).
  Groups images by what they show, and can describe a taste in words
  by comparing images with text prompts.
* ``FeatureEmbedder``: the same 21 hand-made colour and texture features
  the browser uses. No model download; used when CLIP is not installed.
"""
from __future__ import annotations

import base64
import colorsys
import hashlib
import io
import os
from functools import lru_cache

import numpy as np
from PIL import Image

# Words CLIP compares each image against to explain what you lean towards.
CONCEPTS = [
    "a minimal composition with lots of empty space",
    "a busy, densely detailed image",
    "warm sunset light",
    "cool blue tones",
    "a geometric grid pattern",
    "organic natural forms",
    "a dark, moody image",
    "a bright, airy pastel image",
    "neon lights at night",
    "a black and white photograph",
    "hand-drawn illustration",
    "bold typography",
    "a grainy, textured analog look",
    "a clean digital render",
    "a landscape",
    "people and faces",
]


def decode_image(data: str) -> Image.Image:
    """Accept a data URL or bare base64 string and return an RGB image."""
    if data.startswith("data:"):
        data = data.split(",", 1)[1]
    img = Image.open(io.BytesIO(base64.b64decode(data)))
    return img.convert("RGB")


def image_key(data: str) -> str:
    return hashlib.sha1(data.encode()).hexdigest()


class FeatureEmbedder:
    name = "features"
    dim = 21

    def embed(self, images: list[Image.Image]) -> np.ndarray:
        return np.stack([self._one(im) for im in images]).astype(np.float32)

    def concepts(self, vectors: np.ndarray):  # no text side
        return None

    @staticmethod
    def _one(im: Image.Image) -> np.ndarray:
        px = np.asarray(im.resize((64, 64), Image.BILINEAR), dtype=np.float32) / 255.0
        flat = px.reshape(-1, 3)
        hsv = np.array([colorsys.rgb_to_hsv(*p) for p in flat])
        h, s, v = hsv[:, 0] * 360, hsv[:, 1], hsv[:, 2]
        hist = np.zeros(15)
        bins = (((h + 15) % 360) // 30).astype(int)
        np.add.at(hist, bins, s * v)
        grey = np.where(v < 0.33, 12, np.where(v < 0.66, 13, 14))
        np.add.at(hist, grey, 1 - s)
        hist /= hist.sum() or 1
        sat = (s > 0.2) & (v > 0.2)
        warm = ((h < 70) | (h > 300)) & sat
        gray = (0.299 * flat[:, 0] + 0.587 * flat[:, 1] + 0.114 * flat[:, 2]).reshape(64, 64) * 255
        gx = gray[1:-1, 2:] - gray[1:-1, :-2]
        gy = gray[2:, 1:-1] - gray[:-2, 1:-1]
        edge = np.minimum(1, np.hypot(gx, gy) / 120).mean()
        r, g, b = flat[:, 0] * 255, flat[:, 1] * 255, flat[:, 2] * 255
        rg, yb = r - g, 0.5 * (r + g) - b
        colour = min(1.0, (np.hypot(rg.std(), yb.std()) + 0.3 * np.hypot(rg.mean(), yb.mean())) / 150)
        extra = [s.mean(), v.mean(), v.std(), warm.sum() / max(1, sat.sum()) if sat.any() else 0.5, edge, colour]
        return np.concatenate([hist, extra])


class ClipEmbedder:
    name = "clip"
    dim = 512

    def __init__(self, arch: str = "ViT-B-32", pretrained: str = "laion2b_s34b_b79k"):
        import open_clip  # noqa: imported lazily so the feature engine works without torch
        import torch

        self.torch = torch
        self.device = "cuda" if torch.cuda.is_available() else ("mps" if torch.backends.mps.is_available() else "cpu")
        self.model, _, self.preprocess = open_clip.create_model_and_transforms(arch, pretrained=pretrained, device=self.device)
        self.model.eval()
        tok = open_clip.get_tokenizer(arch)
        with torch.no_grad():
            t = self.model.encode_text(tok(CONCEPTS).to(self.device))
            self.text = (t / t.norm(dim=-1, keepdim=True)).cpu().numpy()
        self.label = f"OpenCLIP {arch} ({pretrained})"

    def embed(self, images: list[Image.Image]) -> np.ndarray:
        torch = self.torch
        out = []
        with torch.no_grad():
            for i in range(0, len(images), 32):
                batch = torch.stack([self.preprocess(im) for im in images[i : i + 32]]).to(self.device)
                e = self.model.encode_image(batch)
                out.append((e / e.norm(dim=-1, keepdim=True)).cpu().numpy())
        return np.concatenate(out).astype(np.float32)

    def concepts(self, vectors: np.ndarray) -> np.ndarray:
        """Cosine similarity of each image to each concept prompt, shape (n, len(CONCEPTS))."""
        return vectors @ self.text.T


@lru_cache(maxsize=1)
def get_embedder():
    """CLIP when available (and not disabled with TASTE_ENGINE=features), else hand-made features."""
    if os.environ.get("TASTE_ENGINE", "auto") != "features":
        try:
            return ClipEmbedder()
        except Exception as exc:  # torch/open_clip missing or weights unreachable
            print(f"[taste] CLIP unavailable ({exc!r}); using colour features instead")
    return FeatureEmbedder()
