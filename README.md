# Job Hunter Agent for Divina Luyeye

Agent automatisé de recherche d'emploi et de candidatures assistées par IA pour **Divina Luyeye** (référence **CV 2026.pdf.pdf** — Programme Grande École Istec Paris), avec collecte bi-quotidienne (**09h00** et **18h00** `Europe/Paris`), notation **1 à 10** par **Gemini (`gemini-3.8-flash`)**, pont d'extension **Chrome Manifest V3** pour **Welcome to the Jungle, Indeed, HelloWork, Meteojob**, base **PostgreSQL (Supabase / Neon)**, intégrations **France Travail** et **Gmail OAuth** 100% optionnelles, et dashboard **dark glassmorphism** prêt pour **Vercel**.

---

## Démarrage Rapide (Local & PostgreSQL)

### 1. Configurer `.env`

```bash
cd /Users/luyeyedivina/Documents/job-hunter-agent
cp .env.example .env
```

Variables **obligatoires** pour votre premier test :
- `DATABASE_URL` : votre URL PostgreSQL Supabase ou Neon (`postgresql://...`).
- `GEMINI_API_KEY` : votre clé Google AI Studio (`gemini-3.8-flash`).
- `EXTENSION_BRIDGE_TOKEN` : ex. `divina-local-bridge-token`.

Variables **optionnelles** (laisser vides sans erreur) :
- `FRANCE_TRAVAIL_CLIENT_ID` / `FRANCE_TRAVAIL_CLIENT_SECRET`
- `GMAIL_CLIENT_ID` / `GMAIL_CLIENT_SECRET` / `GMAIL_REFRESH_TOKEN`

### 2. Initialiser PostgreSQL & lancer le backend

```bash
cd /Users/luyeyedivina/Documents/job-hunter-agent/backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Crée les tables PostgreSQL (offres, scores IA, brouillons, statuts, logs)
python3 -m app.db_init

# Démarre l'API FastAPI sur http://127.0.0.1:8000
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 3. Lancer le dashboard Next.js (dans un 2e terminal)

```bash
cd /Users/luyeyedivina/Documents/job-hunter-agent/frontend
npm install
npm run dev
```

Ouvrez [http://localhost:3000](http://localhost:3000) (le proxy Next.js transmet automatiquement `/api/*` vers FastAPI `:8000`). Utilisez le bouton **« Tester une analyse IA »** dans l'en-tête pour évaluer immédiatement une offre par rapport à `CV 2026.pdf.pdf`.

### 4. Charger l'extension Chrome Manifest V3

1. Ouvrir `chrome://extensions/` dans Google Chrome et activer **Mode développeur**.
2. Cliquer sur **Charger l'extension non empaquetée** et sélectionner :
   `/Users/luyeyedivina/Documents/job-hunter-agent/extension`
3. Dans le popup de l'extension :
   - En local : garder `http://localhost:3000` et `divina-local-bridge-token`.
   - En production : remplacer par votre URL Vercel (`https://votre-projet.vercel.app`).

---

## Déploiement Vercel

1. Poussez ce projet sur GitHub (`main`).
2. Importez le dépôt dans Vercel (`vercel.json` gère Next.js, `/api/index.py` et le Cron `0 8,17 * * *`).
3. Ajoutez `DATABASE_URL`, `GEMINI_API_KEY`, `EXTENSION_BRIDGE_TOKEN`, `CRON_SECRET` dans **Vercel → Settings → Environment Variables**.
4. Vérifiez le build frontend localement avant de pousser :
   ```bash
   cd frontend && npm run build
   ```
