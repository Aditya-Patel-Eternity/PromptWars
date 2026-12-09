# Notice2Action India

**From Chaos to Action: The Gemini Life Bridge** — An AI-powered document clarity and verification assistant for Indian citizens.

Notice2Action India converts confusing bills, municipal notices, traffic challans, bank/KYC alerts, and suspicious messages (uploaded images, PDFs, or pasted text) into plain-language explanations, highlighted dates and INR amounts, deterministic verification checks, and human-confirmed action checklists.

> **Important Safety Notice:** Notice2Action India is an informational clarity and rule-based verification aid only — **not legal advice**. It never invents missing details, never guarantees legal authenticity from AI output alone, and requires human confirmation for uncertain or ambiguous fields.

---

## Architecture

- **Frontend:** React + Vite + Tailwind CSS (`frontend/`)
- **Backend:** Python FastAPI + Pydantic v2 + `google-genai` (`backend/app/`)
- **Single-Service Deployment:** A multi-stage `Dockerfile` compiles the React bundle and serves it directly from FastAPI on **Google Cloud Run** (`min-instances=0`, `max-instances=1`).
- **Zero Permanent Storage:** Uploaded files are validated in memory, analyzed in a single `gemini-3.5-flash-lite` call, checked deterministically in Python, and immediately discarded.

### Deterministic Verification Layer (0 LLM Calls)
- **Indian Date Ambiguity (`DD/MM` vs `MM/DD`):** Flags dates like `05/06/2026` where day and month are both `<= 12`, checks IST currency (`UTC+05:30`), and detects `issue_date > due_date`.
- **Amount & Sum Checks:** Validates printed INR digits against parsed numbers and checks line-item totals.
- **Official Domain vs. Scam Heuristics:** Recognizes `.gov.in`, `.nic.in`, and major Indian utility domains while flagging URL shorteners (`bit.ly`), `.apk` links, `"digital arrest"` threats, screen-sharing apps (`AnyDesk`/`QuickSupport`), and personal UPI handles (`@okaxis`, `@ybl`, etc.).
- **Human Confirmation Gate:** Locks action report readiness until flagged/uncertain items are reviewed and confirmed.

---

## Local Development (Windows PowerShell)

### 1. Configure Secrets Safely
```powershell
Copy-Item .env.example .env
```
Open `.env` and replace `your_gemini_api_key_here` with your Gemini API key. Never commit `.env`.

### 2. Run the FastAPI Backend (Terminal 1)
```powershell
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --app-dir backend --reload --port 8000
```

### 3. Run the React Frontend (Terminal 2)
```powershell
npm run dev --prefix frontend
```
Open `http://localhost:5173` in your browser.

### 4. Run Automated Tests
```powershell
.\.venv\Scripts\python.exe -m pytest -v
npm run build --prefix frontend
```

---

## Deploy to Google Cloud Run (Via Google Cloud Shell)

No local Docker or `gcloud` CLI installation is required.

1. Push your `main` branch to GitHub (verify `.env`, `.venv/`, and `node_modules/` are NOT tracked).
2. Open **Google Cloud Shell** in Google Cloud Console and clone your repository:
   ```bash
   git clone https://github.com/Aditya-Patel-Eternity/PromptWars.git
   cd PromptWars
   ```
3. Set your project and deploy as a single cost-capped service (Cloud Build builds `Dockerfile` automatically):
   ```bash
   gcloud config set project YOUR_GCP_PROJECT_ID
   gcloud services enable run.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com

   gcloud run deploy notice2action-india \
     --source . \
     --region asia-south1 \
     --min-instances 0 \
     --max-instances 1 \
     --memory 512Mi \
     --cpu 1 \
     --concurrency 20 \
     --timeout 60 \
     --allow-unauthenticated \
     --set-env-vars GEMINI_API_KEY="YOUR_REAL_GEMINI_API_KEY"
   ```
   *(For stricter secret hygiene, store `GEMINI_API_KEY` in Google Cloud Secret Manager and replace `--set-env-vars` with `--set-secrets=GEMINI_API_KEY=gemini-api-key:latest`.)*

### Free-Tier & Cost Safeguards
- **Scale to zero:** `--min-instances 0` and `--max-instances 1` avoid idle compute and runaway scaling.
- **Token & abuse caps:** Backend enforces a 5 MB upload limit, 15,000-char text cap, 1 Gemini call per analysis, and per-IP rate limiting (10 requests / 10 minutes).
- **Recommended GCP Hygiene:** Create a Billing Budget Alert (e.g., ₹100 / $2–$5) in Google Cloud Console, clean up unused Artifact Registry images if needed, and disable public access or delete the Cloud Run service after hackathon judging ends.
