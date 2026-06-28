# MLCP — Revista presei

Agregator de știri din presa românească. Next.js (frontend) + FastAPI (backend, cu scraping-ul programat în același proces via APScheduler), Postgres ca bază de date.

## Structură

- `frontend/` — Next.js 16 (App Router, TypeScript), portul 3000 în dev.
- `backend/` — FastAPI (SQLAlchemy 2.0 async + asyncpg), portul 8010 în dev. `app/scheduler.py` pornește scraping-ul programat (APScheduler) la startup-ul procesului — niciun worker separat.
- `render.yaml` — Blueprint Render pentru serviciul backend.

## Dezvoltare locală

```powershell
# Backend (scraping-ul programat pornește automat odată cu API-ul)
cd backend
.\.venv\Scripts\activate
uvicorn app.main:app --reload --port 8010

# Frontend
cd frontend
npm run dev
```

Variabile de mediu locale: `backend/.env` (vezi `.env.example`) și `frontend/.env.local` (vezi `.env.local.example`).

## Deployment în cloud

Stack: **Vercel** (frontend) + **Render** (backend API, cu scraping-ul programat în același proces) + **Neon** (Postgres). Niciun cost obligatoriu — toate trei au un tier gratuit suficient pentru acest proiect. (Render nu oferă un serviciu separat de tip „Background Worker” pe planul gratuit — de aceea scraping-ul rulează direct în procesul API, pornit la startup din `app/scheduler.py`.)

### 1. GitHub

Codul trebuie să fie într-un repo Git ca să poată fi conectat la Vercel/Render.

```powershell
git remote add origin https://github.com/<user>/<repo>.git
git branch -M main
git push -u origin main
```

### 2. Neon (Postgres)

1. Creează un cont pe [neon.tech](https://neon.tech) (poți folosi „Sign in with GitHub”).
2. Creează un proiect nou → o bază de date (ex: `mlcp`).
3. Copiază connection string-ul din dashboard (formă: `postgresql://user:pass@ep-xxx.neon.tech/mlcp?sslmode=require`).
4. Transformă-l pentru asyncpg, schimbând doar schema: `postgresql+asyncpg://user:pass@ep-xxx.neon.tech/mlcp?sslmode=require`. (Partea `sslmode=require` e tradusă automat de backend în parametrul `ssl` cerut de asyncpg — nu trebuie editată manual.)

### 3. Render (backend)

1. Creează un cont pe [render.com](https://render.com) cu „Sign in with GitHub”.
2. New → Blueprint → alege repo-ul → Render detectează automat `render.yaml` și propune serviciul `mlcp-backend` (web).
3. Completează variabilele marcate „sync: false”:
   - `DATABASE_URL` — connection string-ul de la Neon (pasul 2).
   - `CORS_ORIGINS` — `["https://<domeniul-vercel>"]` (îl completezi după pasul 4, poți pune temporar `["http://localhost:3000"]` și revii).
   - `FRONTEND_URL` — `https://<domeniul-vercel>` (la fel, revii după pasul 4).
4. `JWT_SECRET` se generează automat de Render (`generateValue: true`) — nu trebuie completat manual.
5. Deploy. La primul deploy, `buildCommand` rulează automat `alembic upgrade head`, deci schema bazei de date se creează singură. La startup, scraping-ul programat pornește automat (vezi log-urile pentru „scheduler started with N source jobs”).
6. Populează sursele inițiale, din Render Shell (tab „Shell” pe serviciul `mlcp-backend`):
   ```
   python -m scripts.seed_sources
   ```
7. Contul de admin: creează-ți un cont normal din aplicație (semnează-te ca utilizator înregistrat, nu guest), apoi din Render Shell promovează-l la admin:
   ```
   python -m scripts.seed_admin email@exemplu.ro
   ```

### 4. Vercel (frontend)

1. Creează un cont pe [vercel.com](https://vercel.com) cu „Sign in with GitHub”.
2. Add New → Project → alege repo-ul.
3. **Root Directory** → `frontend` (important, e monorepo).
4. Environment Variables → `BACKEND_URL` = URL-ul public al serviciului `mlcp-backend` de pe Render (ex: `https://mlcp-backend.onrender.com`).
5. Deploy.
6. Revino la Render și completează `CORS_ORIGINS`/`FRONTEND_URL` (pasul 3.3) cu domeniul real dat de Vercel, apoi redeploy pe `mlcp-backend`.

### 5. Verificare

- `https://<domeniul-vercel>` încarcă pagina principală cu știri.
- Semnează-te ca guest, adaugă un favorit, dă refresh — persistă.
- `https://mlcp-backend.onrender.com/health` → `{"status":"ok"}`.
- `https://mlcp-backend.onrender.com/admin-ui` → login cu contul creat la `seed_admin`.
- După ~10 minute, verifică în admin că au apărut articole noi (scraping-ul programat rulează în procesul backend-ului). Dacă serviciul Render gratuit a "adormit" din inactivitate, prima cerere îl trezește și scraping-ul repornește automat.
