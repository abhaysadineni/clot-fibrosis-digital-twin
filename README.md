# Clot & Fibrosis Digital Twin

> **Research/education prototype. Not clinical decision support.**

A mechanistic simulation platform for thrombosis and fibrosis cascades. Upload a protein structure (PDB), define genetic variants, and explore ODE-driven kinetic modeling with interactive 3D structure visualization, sensitivity analysis, and animated tissue-level formation dynamics.

![License: MIT](https://img.shields.io/badge/license-MIT-blue)

---

## What It Does

1. **Upload** a protein PDB file and optionally specify mutations (CSV or manual entry).
2. **Choose** a disease scenario (Thrombosis or Fibrosis) and tissue preset (arterial/venous or liver/lung/kidney).
3. **Run** a mechanistic ODE simulation (Fast: single solve; Deep: Monte Carlo ensemble with confidence bands).
4. **Explore** results:
   - 3D interactive protein viewer (Mol*) with mutation sites highlighted
   - Thrombin generation / fibrin formation curves (thrombosis) or TGF-β/SMAD/collagen curves (fibrosis)
   - Key metrics: peak thrombin, occlusion index, fibrotic burden index, etc.
   - Top 5 risk drivers from deterministic sensitivity analysis
   - Animated 2D heatmap showing clot/fibrosis formation over time
   - Mechanism explanation generated deterministically from templates
5. **Download** a comprehensive report ZIP (JSON, CSV, annotated PDB, README).

---

## One-Command Local Run

### Option A: Docker Compose (recommended)

```bash
docker compose up --build
```

Open **http://localhost:3000** in your browser.

Backend API docs: **http://localhost:8000/docs**

### Option B: Without Docker

**Terminal 1 — Backend:**

```bash
cd backend
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

**Terminal 2 — Frontend:**

```bash
cd frontend
npm install
npm run dev
```

Open **http://localhost:5173**

---

## Run Tests

```bash
cd backend
pip install pytest
pytest tests/ -v
```

---

## Render Deployment (Exact Steps)

### Service 1: Backend (Web Service)

1. Go to [Render Dashboard](https://dashboard.render.com) → **New** → **Web Service**
2. Connect your GitHub repo
3. Settings:
   - **Name:** `clot-fibrosis-backend`
   - **Root Directory:** `backend`
   - **Runtime:** Python 3
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - **Instance Type:** Free or Starter
4. No environment variables required
5. Click **Create Web Service**
6. Note the URL (e.g., `https://clot-fibrosis-backend.onrender.com`)

### Service 2: Frontend (Static Site)

1. **New** → **Static Site**
2. Connect same repo
3. Settings:
   - **Name:** `clot-fibrosis-frontend`
   - **Root Directory:** `frontend`
   - **Build Command:** `npm install && npm run build`
   - **Publish Directory:** `dist`
4. Environment Variables:
   - `VITE_API_URL` = `https://clot-fibrosis-backend.onrender.com` (your backend URL from step 6 above)
5. Add a **Rewrite Rule** (under Redirects/Rewrites):
   - Source: `/*`
   - Destination: `/index.html`
   - Action: **Rewrite**
6. Click **Create Static Site**

### Verify Deployment

- Backend health: `curl https://clot-fibrosis-backend.onrender.com/health`
- Frontend: Visit your static site URL
- API docs: `https://clot-fibrosis-backend.onrender.com/docs`

---

## Environment Variables

| Variable | Where | Required | Description |
|---|---|---|---|
| `VITE_API_URL` | Frontend | Yes (production) | Backend URL for API calls |

No other env vars are required.

---

## Verify Everything Works

1. **Health check:** `curl http://localhost:8000/health` → `{"status":"healthy",...}`
2. **API docs:** Open `http://localhost:8000/docs` → Swagger UI loads
3. **Frontend:** Open `http://localhost:3000` (Docker) or `:5173` (dev)
4. **Mol* viewer:** Submit a job with the sample PDB → 3D ribbon should render on results page
5. **Charts:** Plotly charts should appear with thrombin/fibrin or TGF-β/collagen curves
6. **Report:** Click "Download Report ZIP" → ZIP contains report.json, curves.csv, PDB files

---

## 8 Most Common Failure Modes + Fixes

### 1. `ModuleNotFoundError: No module named 'app'`
**Fix:** Run uvicorn from the `backend/` directory, not the repo root.
```bash
cd backend && uvicorn app.main:app --reload --port 8000
```

### 2. Frontend shows "Failed to fetch" / CORS error
**Fix:** Ensure the backend is running on port 8000. In dev mode, Vite proxies `/api/*` to `localhost:8000`. In production, set `VITE_API_URL` to your backend URL.

### 3. Mol* viewer shows blank/error
**Fix:** This is usually a browser compatibility issue. Use Chrome or Firefox. If the PDB URL returns 404, make sure the job completed successfully first.

### 4. Docker build fails on `npm install`
**Fix:** Delete `node_modules/` and `package-lock.json` in `frontend/`, then retry:
```bash
cd frontend && rm -rf node_modules package-lock.json && docker compose build --no-cache
```

### 5. Job stuck at "queued" / never completes
**Fix:** Check backend logs for Python errors. Most likely a malformed PDB file. Try the sample PDB first. The thread pool has 4 workers; if all are busy, jobs queue.

### 6. "Invalid PDB file: no ATOM records found"
**Fix:** The uploaded file must contain at least one line starting with `ATOM`. Ensure you're uploading a valid .pdb file, not a CIF or text file.

### 7. Monte Carlo (Deep mode) is slow
**Fix:** Deep mode runs 100 ODE solves. On Render Free tier this may take 30–60s. This is expected. Use Fast mode for quick demos.

### 8. Render deploy gives 502 / timeout
**Fix:** Render Free tier spins down after inactivity. The first request may take 30–60s to cold-start. Wait and retry. For reliable performance, use the Starter tier ($7/mo).

---

## Scientific Background

### Thrombosis Model
Simplified coagulation cascade inspired by the Hockin-Mann model:
- **Factor X activation** → **Thrombin burst** (Hill kinetics with positive feedback) → **Fibrin polymerization**
- Three coupled ODEs capturing the essential nonlinear dynamics of coagulation
- Presets: arterial (high shear, platelet-rich) vs. venous (low shear, fibrin-rich)

### Fibrosis Model
TGF-β/SMAD signaling cascade inspired by Wynn & Ramalingam (2012):
- **TGF-β production** → **SMAD phosphorylation** → **Fibroblast activation** → **Collagen/ECM deposition**
- Four coupled ODEs with autocrine feedback and saturation kinetics
- Presets: liver (hepatic stellate cells), lung (alveolar), kidney (interstitial)

### Mutation Impact
Structural proxies from PDB coordinates (no full structure prediction needed):
- Neighbor count (8Å CA–CA), solvent exposure proxy, charge/hydrophobicity change, size change
- These features perturb ODE kinetic parameters (activation rate, feedback gain, clearance)
- Buried, charge-changing mutations have the strongest predicted effects

---

## LinkedIn Demo Script

### What to Post

**Title suggestion:** "Built a Digital Twin for Thrombosis & Fibrosis Simulation 🧬"

**Screenshots to take:**
1. Landing page with the PDB upload form filled in
2. Results page showing the 3D Mol* protein viewer
3. Thrombin generation curve (or TGF-β/collagen curve)
4. The animated clot/fibrosis formation panel (playing)
5. Sensitivity analysis / driver ranking panel
6. Mechanism explanation panel
7. The downloaded report ZIP contents

**Talking points:**
- "Mechanistic ODE models (not LLM-generated text) drive the scientific outputs"
- "Structural variant analysis extracts mutation features directly from PDB coordinates"
- "Monte Carlo ensemble mode produces confidence bands from parameter uncertainty"
- "Deterministic, reproducible results — no stochastic AI in the loop"
- "Full-stack: React + TypeScript frontend, Python FastAPI backend, Mol* for 3D structure"
- "One-command Docker deployment"
- "Open-source, no proprietary dependencies"

**Hashtags:** `#DigitalTwin #ComputationalBiology #SystemsBiology #Thrombosis #Fibrosis #Bioinformatics #ProteinEngineering #OpenSource`

---

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | React 18 + Vite + TypeScript + Tailwind CSS |
| 3D Viewer | Mol* (Molstar) |
| Charts | Plotly.js via react-plotly.js |
| Backend | Python 3.12 + FastAPI |
| ODE Solver | SciPy (solve_ivp, RK45) |
| Job Runner | In-process ThreadPoolExecutor |
| Persistence | Filesystem JSON (no database) |
| Streaming | Server-Sent Events (SSE) |
| Deployment | Docker Compose (local) / Render (cloud) |

---

## License

MIT

---

*Research/education prototype. Not clinical decision support. Model parameters are literature-inspired but not calibrated to individual patient data.*
