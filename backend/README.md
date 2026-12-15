# Taste Map backend

A small FastAPI service that gives the Taste Map semantic image embeddings.

- **Embeddings:** OpenCLIP ViT-B/32 (`laion2b_s34b_b79k`), 512-d and L2-normalised. Images are grouped by what they show, not only by colour.
- **Projection:** UMAP with the cosine metric, `n_neighbors` set to about √n. PCA is used below 5 images.
- **Predictions:** the same kernel-weighted average as the browser, computed in embedding space.
- **In words:** each image is compared with 16 text prompts ("warm sunset light", "a geometric grid pattern"…). The Pearson $r$ between your ratings and those scores says what you lean towards.

If torch or open_clip aren't installed, or the weights can't be downloaded, the service falls back to the 21 colour and texture features. You can also force that with `TASTE_ENGINE=features`.

## Run

```sh
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-clip.txt      # or requirements.txt for the light engine only
uvicorn app:app --port 8000
```

The first CLIP run downloads about 600 MB of weights. The first UMAP call takes 10 to 20 seconds while numba compiles. Embeddings are cached in memory by image hash.

Then open `../index.html` from your computer (or serve the repo with `npx http-server .`). Go to **Taste Map** and set the engine to **Python backend (CLIP)**. The published Claude artifact can't call other servers, so this only works on a local copy.

## API

- `GET /health` returns `{engine, model}`.
- `POST /taste` takes `{refs: [{id, img: dataURL, rating: -2..2|null}], method: "umap"|"pca"}` and returns `{engine, model, method, points: [{id, x, y, pred}], leanings: [{concept, r}]}`.

## Tests

```sh
pip install pytest httpx && python -m pytest -q
```

The tests use the feature engine, so they need no model download.
