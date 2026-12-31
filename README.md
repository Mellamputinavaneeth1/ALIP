# ALIP: AgriLink Intelligence Platform

A decision-support web app for farmers and brokers. Farmers get crop, disease and weather advice and can list their harvest. Brokers can view supply, analyse demand and find markets.

- **Backend:** Python and FastAPI, in `backend/`
- **Frontend:** React, in `frontend/alip-frontend/`
- **Model training scripts:** `ml_models/` and `backend/ml/`
- **Full description and results:** [docs/ALIP_Complete_Project_Documentation.md](docs/ALIP_Complete_Project_Documentation.md)
- **Current status and next steps:** [docs/IMPLEMENTATION_PLAN.md](docs/IMPLEMENTATION_PLAN.md)

## What you need

- Python 3.11
- Node.js 20 or newer
- A MongoDB database (MongoDB Atlas works), unless you use local mode
- An OpenWeatherMap key for the weather features
- A Google Gemini key (optional)

The commands below are for Windows PowerShell. Run each block from the main project folder.

If Git reports "Filename too long" while cloning, use `git clone -c core.longpaths=true <address>`.

## 1. Set up the backend

```powershell
cd backend
python -m venv venv
venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Open `backend/.env` and fill in the values. The file explains each one. Never commit it or share it.

**No database yet?** Set `STORAGE_MODE=local`. Everything except disease scans is then saved in files on your computer.

## 2. Start the backend

```powershell
cd backend
venv\Scripts\python.exe -m uvicorn main:app --reload
```

- API: http://127.0.0.1:8000
- API documentation: http://127.0.0.1:8000/docs (switched off when `ALLOWED_ORIGINS` names a real website)
- Database check: http://127.0.0.1:8000/health/database

## 3. Start the frontend

In a second terminal:

```powershell
cd frontend\alip-frontend
npm install
npm start
```

The app opens at http://localhost:3000. If the backend runs somewhere else, copy `.env.example` to `.env` in that folder and change the address.

If the frontend opens from an address other than `localhost:3000`, add that address to `ALLOWED_ORIGINS` in `backend/.env`.

To call the API yourself, log in with `POST /auth/login` and send the returned token as an `Authorization: Bearer <token>` header.

## 4. Run the tests

```powershell
cd backend
venv\Scripts\python.exe -m pip install -r requirements-dev.txt
venv\Scripts\python.exe -m pytest
```

The tests need no internet, database or keys. Some are skipped because their training files are too large to publish.

## 5. Show the app with sample data

```powershell
cd backend
venv\Scripts\python.exe scripts\run_demo.py --reset
```

Then start the frontend as in step 3. The command prints the sample accounts and their password. Every person's name ends with "(demo)", and each page shows a "Demo data" bar. The data is in `backend/demo_data/`, away from your own data. Leave out `--reset` to continue the last demo.

The weather pages need a weather key in `backend/.env`.

## 6. Put it online

The steps for Railway (backend) and Vercel (screens) are in [docs/HOSTING.md](docs/HOSTING.md). `backend/Dockerfile` also works for other hosting services.

## Requirements files

| File | Use |
|---|---|
| `requirements.txt` | Running the app |
| `requirements-dev.txt` | Running the tests |
| `requirements-train.txt` | Training models and drawing figures |

## Retrain the crop model

```powershell
cd backend
venv\Scripts\python.exe scripts\train_crop_model.py
```

This saves the model and its test results (`data/crop_model_info.json`).

## Retrain the demand model

```powershell
cd backend
venv\Scripts\python.exe scripts\build_demand_data.py
venv\Scripts\python.exe scripts\train_demand_model.py
```

The first command writes `data/demand_estimates.csv`. The second saves the model and its test results (`data/demand_model_info.json`).

## Repeat the measurements and figures

```powershell
cd backend
venv\Scripts\python.exe -m pip install -r requirements-train.txt
venv\Scripts\python.exe scripts\run_evaluation.py
venv\Scripts\python.exe scripts\measure_performance.py
venv\Scripts\python.exe scripts\make_figures.py
```

The results go to `backend/evaluation/` and the figures to `backend/journal_figures/`. Do not use the figures in `journal_figures/old/`.

## Known limits

- **Disease detection is often wrong on real photos.** In the test, 68% of its answers on field photos were right, against 99% on laboratory photos. So the app shows every result as a possibility, names no chemical products and advises farmers to ask an expert. It can also give a picture without a leaf a disease name. Details: `ml_models/disease/README.md`.
- **Crop recommendations by location are rough.** Soil and rainfall values are estimates without a recorded source. A high model probability does not make a result reliable.
- The District History tab covers 8 states and uses crop records up to 2014.
- Before putting the app online: failed logins and new registrations (20 an hour from one address) are counted per server process. Most hosting services pass requests on, so everybody seems to have the same address. Set `CLIENT_IP_HEADER` to the header in which the service names the visitor (Railway: `X-Real-IP`), otherwise 20 registrations an hour is the limit for all people together.
- Login tokens last 30 minutes by default. There is no password reset yet.
- **Demand is estimated** from population and use per person, not measured. ALIP is assumed to handle 10% of it.
- Prices, demand levels and region details are estimates, not live market data. The state prices on the listing form are from 29 December 2026.

## Where shared data lives

- `backend/data/regions.py`: every region, with coordinates and alternative names
- `backend/data/crops.py`: traded crops, seasons and truck rates
- `backend/config/settings.py`: checks the settings when the app starts
- `backend/config/weather_limits.py`: every limit used in the weather advice

Change these files instead of adding a second copy elsewhere.
