# Creative studio

A single-page creative studio for capturing ideas and developing them. Stage 1 (core) and stage 5 (ML add-ons) of an eleven-feature roadmap, built around one shared **project** data model so later stages plug in.

**Live version:** published as a Claude artifact (private to the owner). This repo holds the same `index.html`.

## Run it locally

For the CLIP Taste Map, also start the backend: see [`backend/README.md`](backend/README.md).


No build step and no dependencies. Open `index.html` in a browser, or serve the folder:

```sh
npx http-server .   # or: python3 -m http.server
```

Run locally, data is saved in the browser's `localStorage`. Inside the Claude artifact it is saved per person through the artifact database, and two extras switch on: speech-to-text ("Speak it") and "Read handwriting with Claude".

## Features

New users see a short welcome that asks for one idea, opens a blank canvas, or loads examples. The menu shows five everyday tools (Ideas, Moodboard, Make, Focus, Versions); the rest sit under **More**, and each page shows a one-line tip until dismissed. The table below uses the internal feature names.

| Tab | What it does |
| --- | --- |
| **Spark Jar** | Capture text, links, images and audio files. Sparks are grouped into themes once a day; sparks older than three days resurface. |
| **Moodboard** | Each image is read for a 5-colour palette, mood keywords and a font pairing. Copy the board palette as CSS variables. |
| **Make canvas** | A freeform board per project: draw (4 colours, 3 sizes), write, place pictures and ideas from the Spark Jar or moodboard, move and resize, pan and zoom, undo/redo. Saves as you go; a version with a snapshot image and the full canvas lands in Version Garden every 10 minutes of work, when you leave the canvas, or on demand, and any of them can be reopened on the canvas. |
| **Studio Mode** | 25/50/90 minute timer, ambient sound (brown noise, rain, drone, generated with Web Audio), focus mode and a "where I left off" note. Ending a session logs your mood and can save a version. |
| **Version Garden** | Each project's iterations as a branching tree (git-style lanes). Branch from any version, snapshot the moodboard, compare two versions side by side. |
| **Constraints** | Rolls a brief (medium, theme seeded from your Spark Jar, 3-colour palette, time limit, 1–3 rules). Lock parts, reroll the rest, start a project with the timer preset, then add the result to a gallery. |
| **Ledger** | Minutes this week, streak, sparks and versions, 16-week heatmap, mood against minutes (Pearson r), and breakdowns by weekday, time of day and project. |
| **Taste Map** | Rate reference images; a t-SNE (or PCA) map places similar images together, predicts ratings for unrated ones and reports what you lean towards. Switch the engine to the Python backend for CLIP embeddings + UMAP (local copy only, see [`backend/`](backend/README.md)). |
| **Sketch-to-Seed** | Turn a notebook photo into an editable mind map (line detection + indent levels), or build one from a typed outline. |
| **Data model** | Shared schema, JSON export, sample data and the maths below. |

## Data model

Every item has a `kind` and an optional `projectId`.

```
Project   { id, kind:"project", name, color, constraint?, createdAt }
Spark     { id, kind:"spark", projectId|null, type:"text|link|image|audio", text, url, img, palette, audio, name, seen, lastSeen, archived }
BoardItem { id, kind:"board", projectId, img, palette[{hex,share,name}], stats{s,v,contrast,warm,edge}, keywords[], name }
Session   { id, kind:"session", projectId, start, minutes, note, mood? }
Version   { id, kind:"version", projectId, parentId|null, title, note, img, palette, sessionId? }
Prompt    { id, kind:"prompt", projectId, constraint{medium, seed, palette[3], time, rules[]}, img, done }
Mood      { id, kind:"mood", value 1..5, createdAt }
Reference { id, kind:"ref", img, f[] (feature vector), palette, rating -2..2|null }
SeedMap   { id, kind:"map", projectId, title, nodes[{id,parent,label,crop}] }
Meta      { id:"meta-themes", kind:"meta", groups{sparkId: theme}, at }
```

Each stage added kinds rather than changing old ones. The social stage will share `Version` and `Prompt` results through a shared collection.

## How the ML works

Everything runs in the browser with no paid APIs or model downloads.

**Spark themes.** tf-idf vectors with cosine k-means, $k=\operatorname{round}\sqrt{N/2}$, each theme named by its centroid's top two words:

$$w_{t,d}=\bigl(1+\log f_{t,d}\bigr)\log\frac{1+N}{1+n_t}$$

**Resurfacing.**

$$\text{score}=\frac{\text{age in days}}{1+\text{times seen}}\cdot u,\qquad u\sim\mathcal U(0.6,1.4)$$

**Palettes.** k-means++ with $k=5$ on the pixels of a 64×64 copy of the image.

**Taste Map.** Each image becomes a 21-dimensional vector (12-bin hue histogram weighted by saturation × value, 3 grey bins, mean saturation, brightness, contrast, warmth, edge density, colourfulness), standardised as $z_{ik}=(x_{ik}-\mu_k)/\sigma_k$ and embedded with t-SNE, minimising

$$\mathrm{KL}(P\,\Vert\,Q)=\sum_{i\neq j}p_{ij}\log\frac{p_{ij}}{q_{ij}},\qquad q_{ij}=\frac{\bigl(1+\lVert y_i-y_j\rVert^2\bigr)^{-1}}{\sum_{k\neq l}\bigl(1+\lVert y_k-y_l\rVert^2\bigr)^{-1}}$$

Unrated references get a kernel-weighted prediction, with $h$ the median pairwise distance:

$$\hat r_u=\frac{\sum_j w_{uj}\,r_j}{\sum_j w_{uj}},\qquad w_{uj}=\exp\Bigl(-\frac{\lVert z_u-z_j\rVert^2}{2h^2}\Bigr)$$

"What you lean towards" is the Pearson $r$ between your ratings and each readable feature.

**Sketch-to-Seed.** Adaptive threshold (ink is more than 12 levels darker than its local 31×31 mean), a row projection to find lines of writing, and each line's left edge clustered into indent levels.

## Roadmap

1. ✅ Core: Spark Jar, Moodboard, Studio Mode
2. ✅ Version Garden
3. ✅ Constraint Engine, Creative Ledger
4. Social: Critique Circles, Co-Studio, Collab Swap
5. ✅ ML add-ons: Taste Map (browser + CLIP/UMAP backend), Sketch-to-Seed

## Public website (Vercel)

The app is one static file, so it can run as a normal website as well as a Claude artifact.

1. On [vercel.com/new](https://vercel.com/new), import `Exaliate/creative-studio`. The repo can stay private.
2. Framework preset: **Other**. Leave the other settings alone (`vercel.json` sets them: it copies `index.html` into `dist/` and serves that, so the Python `backend/` is never built), then press **Deploy**.
3. Every push to `main` deploys again automatically.

The website has a landing page at `/` (`landing.html`), and the studio itself is at `/app` (`index.html`). The build copies both into `dist/`, along with `vendor/` and `site/`, which holds the screenshots.

On the website, data is saved in each visitor's browser (localStorage). Claude-only extras, which are handwriting reading in Notebook to map, dictation and syncing across devices, hide themselves. Use **More → How it works → Copy all data** for a JSON backup. The Taste Map's Python engine also works from the website if you run `backend/` locally and point the engine switch at it.

### Pinterest and Cosmos

On the website, Moodboard has a **Paste a Pinterest or Cosmos link** box. You can paste a pin, a `pin.it` short link, a public board or a Cosmos element or collection, or drag a picture straight from either site onto the drop area. A board opens a picker so you can add some pictures or all of them. Pasting a lone pin or Cosmos link into Ideas saves it as a picture idea.

Two small Vercel functions in `api/` make this work. `unfurl` reads the page's share image and any image links. For boards it also reads Pinterest's public RSS feed, which lists about the last 25 pins. `img` passes the picture through, so the app can read its colours. Both only accept Pinterest and Cosmos addresses. No accounts or keys are needed. Private boards and anything that needs signing in are not reachable. If either site changes its pages, the result may be fewer pictures. Inside the Claude artifact the box is replaced by a note, because artifacts can't call other servers.

## Accounts and sync (website)

The website can save each person's studio to their own account, so it syncs between devices. Sign-in is by an emailed link, so there are no passwords. This runs on [Supabase](https://supabase.com). Without it, the site keeps working and saves in the browser.

Setup, once:
1. Create a free Supabase project.
2. Open **SQL Editor**, paste [`supabase/schema.sql`](supabase/schema.sql), and run it. This creates the `items` table with row-level security, so people can only read and write their own items, and turns on live sync.
3. Open **Authentication → URL Configuration**. Set **Site URL** to the website's address and add `https://<your-site>/app` under **Redirect URLs**.
4. In Vercel, open **Project → Settings → Environment Variables** and add `SUPABASE_URL` and `SUPABASE_ANON_KEY`, both from Supabase **Project Settings → API**. Then redeploy.

When someone signs in, items that are already in their browser are offered for moving into the account. `/api/config` hands the public URL and anon key to the page. The Supabase client is in `vendor/` (MIT).

## Shortcuts

| Key | Does |
| --- | --- |
| `⌘K` / `Ctrl+K` or `/` | Opens the command palette, which jumps to any tab, switches project, starts a focus session, rolls a brief or toggles night mode. Typing anything else saves it as an idea. |
| `1`–`5` | Ideas, Moodboard, Make, Focus, Versions |
| `N` | New idea |
| `Shift+N` | Night studio on or off |
| On the canvas | `V` move, `P` draw, `T` write, `E` erase, `Space`-drag to pan, `Ctrl+Z` / `Ctrl+Shift+Z` |
