# Deploying Emet for free

This is a runbook you execute. It stands up a live, governed Emet on a genuinely free
stack. Nothing leaves your machine until you paste it into a service yourself.

## What you get, and the shape of it

```
                 ┌─────────────────────────────────────────┐
   your users →  │  Hugging Face Space (Docker, free)       │
                 │  ┌───────────────────────────────────┐   │
                 │  │ FastAPI app (app.py, port 7860)   │   │
                 │  │ + Presidio/spaCy (PII)            │   │
                 │  │ + Ollama nomic-embed-text (RAG)   │   │   ← one container
                 │  │ + headless Chromium (web path)    │   │
                 │  └───────────────┬───────────────────┘   │
                 └──────────────────┼───────────────────────┘
                                    │ TLS
                 ┌──────────────────▼───────────────────────┐
                 │  Neon Postgres + pgvector (free)          │  ← evidence + vectors
                 └───────────────────────────────────────────┘
```

**Why this split:** the app needs ~1 GB RAM (Presidio + spaCy `lg` + embeddings). HF
Spaces' free tier gives **16 GB RAM / 2 vCPU**, which fits comfortably — so embeddings
stay on the *same* local `nomic-embed-text` model as your laptop, and the calibrated
`RELEVANCE_FLOOR=0.60` and every verifier number stay valid in production. Postgres
can't live inside an ephemeral Space, so it goes to Neon's free pgvector tier.

**Cost: $0.** No credit card required for either service.

---

## Before you start — get the free API keys (~5 min)

Emet routes to real models. Two free keys cover the governor, verifier, and chat:

| Key | Where | Free? |
|---|---|---|
| `NVIDIA_API_KEY` | https://build.nvidia.com → your profile → **API Keys** | Yes — free credits, no card |
| `GEMINI_API_KEY` | https://aistudio.google.com/apikey | Yes — free tier |
| `OPENAI_API_KEY` | *(optional)* only if you enable the "ChatGPT (GPT-4o)" assistant | Paid — skip it |

Keep these two strings handy; you paste them as Space secrets in Step 3.

---

## Step 1 — Postgres with pgvector on Neon (~3 min)

1. Sign up at **https://neon.com** (GitHub login, no card).
2. **Create a project** (any name, nearest region). Neon enables `pgvector` for you;
   the app also runs `CREATE EXTENSION IF NOT EXISTS vector` on first boot.
3. On the project dashboard, copy the **connection string**. It looks like:
   ```
   postgresql://USER:PASSWORD@ep-xxxx-pooler.REGION.aws.neon.tech/neondb?sslmode=require
   ```
4. **Rewrite the scheme** for Emet's driver — change `postgresql://` to
   `postgresql+psycopg://`. Keep everything else, including `?sslmode=require`:
   ```
   postgresql+psycopg://USER:PASSWORD@ep-xxxx-pooler.REGION.aws.neon.tech/neondb?sslmode=require
   ```
   Save this as your `DATABASE_URL`. (Emet auto-adds `sslmode=require` if you forget it.)

> Free tier: 0.5 GB storage, pgvector included. Emet's corpus + evidence is tiny —
> you will not come close to the limit.

---

## Step 2 — Create the Hugging Face Space (~3 min)

1. Sign up at **https://huggingface.co** (free).
2. **New → Space.** Owner = you, name = `emet` (your call), **License** any,
   **SDK = Docker** (blank template), **Hardware = CPU basic (free)**, Private or Public.
3. Create it. You now have an empty Space with a git remote like
   `https://huggingface.co/spaces/<you>/emet`.

The repo already contains everything the Space needs: a `Dockerfile`, the port-7860
config in `README.md`'s frontmatter, and `docker-entrypoint.sh`. You just push.

---

## Step 3 — Set the secrets, then push (~5 min)

**Set secrets first** (so the very first build boots with them). In the Space:
**Settings → Variables and secrets → New secret.** Add each of these:

| Name | Value | Notes |
|---|---|---|
| `EMET_ENV` | `production` | turns on the fail-loud secret checks |
| `EMET_JWT_SECRET` | *(generate below)* | **required** — app refuses to boot without it |
| `EMET_ADMIN_PASSWORD` | *a strong password* | **required** — your first admin login |
| `EMET_ADMIN_EMAIL` | `you@yourco.com` | the admin account created on first boot |
| `DATABASE_URL` | *the Neon string from Step 1* | must start `postgresql+psycopg://` |
| `NVIDIA_API_KEY` | *from build.nvidia.com* | governor + verifier + Llama chat |
| `GEMINI_API_KEY` | *from aistudio.google.com* | Gemini chat |
| `EMET_CORS_ORIGINS` | `https://<you>-emet.hf.space` | your Space's URL; locks CORS down |

Generate a strong JWT secret on your machine:
```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

**Then push the code.** From this repo:
```bash
# one-time: add the Space as a git remote (use your Space URL)
git remote add space https://huggingface.co/spaces/<you>/emet
git push space main
```
> HF asks for a username + **access token** (not your password): create one at
> https://huggingface.co/settings/tokens with **write** scope.

The Space builds the Docker image (first build ~5–10 min: it bakes Ollama, the
embedding model, spaCy `lg`, and Chromium). Watch the **Logs** tab. When you see
`[emet] ready — N chunks` it's live.

---

## Step 4 — Verify it's healthy (~1 min)

Open `https://<you>-emet.hf.space/health` — you want:
```json
{"ok": true, "checks": {"db": true, "embeddings": true}}
```
Then open the root URL for the console, and **log in with `EMET_ADMIN_EMAIL` /
`EMET_ADMIN_PASSWORD`**. The admin dashboard is at `/admin`.

Smoke-test the gateway from your laptop:
```bash
# get a token
curl -s https://<you>-emet.hf.space/auth/login \
  -H 'content-type: application/json' \
  -d '{"email":"you@yourco.com","password":"<your admin password>"}'
# then call the OpenAI-compatible endpoint with the returned access token
curl -s https://<you>-emet.hf.space/v1/chat/completions \
  -H "authorization: Bearer <token>" -H 'content-type: application/json' \
  -d '{"model":"Llama 3.1 70B","messages":[{"role":"user","content":"What is our data retention period?"}]}'
```
You should get an answer with an `emet` block (band, truth_score, claims, evidence_id).

---

## The one honest caveat: the web-automation path (Path B)

You asked to keep "govern the request, then drive ChatGPT/Claude in a browser"
(`/api/ask-web`) working in the cloud. It **runs** in this container — Chromium is
installed and launches headless (`EMET_BROWSER_HEADLESS=1`). Two real constraints you
should know:

1. **Login is interactive.** The path replays a *logged-in* ChatGPT/Claude session
   from a browser profile on disk. You create that profile by logging in once with a
   visible window — which you can't do on a headless server. Bootstrap it **locally**
   (run Emet on your laptop, click "connect", sign in), then the session cookies live
   in `.browser_profile/`.

2. **HF's free disk is ephemeral** — it resets when the Space restarts or sleeps. So a
   session copied up won't survive a restart. To keep Path B alive across restarts you
   need **persistent storage** (HF Spaces: +$5/mo for 20 GB) mounted at
   `EMET_BROWSER_PROFILE_DIR`, or you re-bootstrap the session after each restart.

Also note the code's own warning (`emet/browser.py`): driving the consumer web apps is
against OpenAI's/Anthropic's ToS and breaks whenever they reskin the DOM. **The
gateway path (A) and the extension verify path (C) are the production surfaces.** Path
B is a demo. Paths A and C need none of this — they work on the free tier as-is.

If you don't need Path B in the cloud, ignore all of the above; it degrades gracefully
(a clear "log in first" message), it doesn't crash anything.

---

## Living with the free tier

| Limit | Reality | If it bites |
|---|---|---|
| HF free CPU **sleeps after ~48 h idle** | first request after sleep cold-starts (~30–60 s) | hit `/health` on a schedule, or upgrade hardware |
| HF disk is **ephemeral** | baked models survive (they're in the image); runtime writes don't | use Neon for all real state (already do); persistent storage for Path B |
| Neon **0.5 GB** / 100 compute-hrs/mo | far more than Emet's evidence log needs | upgrade only at real scale |
| NVIDIA / Gemini **free-tier rate limits** | fine for pilots/demos; embeddings are local so they don't count | add your own keys / paid tier for load |

## Updating a live deployment

```bash
git push space main          # re-triggers the Space build; secrets persist
```

## Other free hosts (if you outgrow HF)

- **Google Cloud Run** — generous free requests, scales to zero, 1 GB+ containers; no
  bundled Ollama-friendly disk, so you'd swap embeddings to a hosted API (bigger change).
- **Fly.io / Railway / Render** — all viable but their always-free RAM is tighter than
  HF's 16 GB; you'd trim spaCy to `en_core_web_sm` and likely recalibrate the floor.

HF Spaces is the recommended free target precisely because its 16 GB lets everything —
Presidio, local embeddings, Chromium — run unchanged from your laptop.
