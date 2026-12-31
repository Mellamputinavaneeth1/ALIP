# Put ALIP online

The backend runs on **Railway**, the screens on **Vercel**, and the data stays in **MongoDB Atlas**. Prices and menus are from 31 December 2026 and can change.

| Part | Service | Cost |
|---|---|---|
| Backend | Railway | Trial: $5 of credit for up to 30 days, no card. Afterwards Hobby, about $6 to $8 a month (our estimate) |
| Screens | Vercel Hobby | Free. Check the terms before using ALIP as a business |
| Data | MongoDB Atlas | Your present plan |

Type keys and passwords only into the settings pages of these services. Never put them into the code, a chat or a screenshot.

## 1. Backend on Railway

1. Sign in at [railway.com](https://railway.com) with GitHub and allow access to the `ALIP` repository. Railway checks new accounts automatically. An account that is not verified gets a "Limited Trial", which may block the connection to MongoDB.
2. Create a new project from that repository. A first build without the next settings may fail. That is fine.
3. Open the service and its **Settings**:
   - **Root Directory:** `/backend`. Railway then finds the `Dockerfile` by itself.
   - **Region:** Southeast Asia (Singapore), the nearest one to India.
   - **Healthcheck Path:** `/`
   - **Replicas:** 1. ALIP keeps its login limits and hourly checks in one process.
   - Leave the start command empty.
4. Open **Variables** and add:

   | Name | Value |
   |---|---|
   | `STORAGE_MODE` | `mongo` |
   | `MONGODB_URL` | the address from `backend/.env` |
   | `DATABASE_NAME` | `alip_db` |
   | `SECRET_KEY` | a new one, not the one from your computer (see below) |
   | `ALLOWED_ORIGINS` | `https://example.com` for now, the real address follows in step 4 |
   | `CLIENT_IP_HEADER` | `X-Real-IP` |
   | `WEATHER_API_KEY` | from `backend/.env` |
   | `GEMINI_API_KEY` | from `backend/.env` |

   Create the `SECRET_KEY` on your computer:

   ```powershell
   python -c "import secrets; print(secrets.token_hex(32))"
   ```

   Do not add `PORT`. Railway sets it.
5. Deploy. The first build takes several minutes, because PyTorch is large.
6. Under **Settings → Networking**, create a public address (Generate Domain). Open it: it must show `"status": "running"`.

## 2. Let Railway into MongoDB Atlas

Railway's address is only fixed on its Pro plan. So in Atlas, under **Network Access**, add `0.0.0.0/0` (access from anywhere).

**What this means:** anybody can then try to log in to the database, and only its user name and password protect it. Therefore:

- use a long, generated password for the database user
- give that user **read and write on `alip_db` only**, not on every database

Then open `https://YOUR-RAILWAY-ADDRESS/health/database`. It must show `"connected"`.

## 3. Screens on Vercel

1. Sign in at [vercel.com](https://vercel.com) with GitHub and import the `ALIP` repository.
2. **Root Directory:** `frontend/alip-frontend`. The other settings come from `vercel.json`.
3. Add the environment variable `REACT_APP_API_URL` with the Railway address: with `https://`, without `/` at the end.
4. Deploy, and copy the address of the site, for example `https://alip.vercel.app`.

If the Railway address changes later, change this variable and deploy again. It is built into the screens.

## 4. Connect the two

In Railway, set `ALLOWED_ORIGINS` to the exact address from Vercel, without `/` at the end, and deploy again.

Only this address works. Vercel also makes a preview address for each branch, and those cannot reach the backend.

## 5. Check the live site

- [ ] `/health/database` on the Railway address shows `connected`
- [ ] `/docs` on the Railway address is not found
- [ ] Create a farmer and a broker, and log in with both
- [ ] The weather page shows live weather
- [ ] A leaf photo from a phone gets a result
- [ ] The farmer sells a crop, the broker sends an offer, the farmer accepts
- [ ] The market comparison shows a weather risk
- [ ] A page opened directly, such as `/weather`, works
- [ ] A visitor cannot invent an address in the `X-Real-IP` header (Railway does not document this)
- [ ] Memory in Railway's **Metrics** stays under the limit

Use accounts for testing only, because this is your real database.

## If something does not work

| What you see | Likely reason |
|---|---|
| The build fails with "Railpack" in its log | The root directory is not `/backend` |
| The server stops with "ALIP cannot start" | A variable is missing. The log names it |
| `/health/database` shows an error | Step 2 is missing, the password in `MONGODB_URL` is wrong, or Railway shows "Limited Trial" for your account |
| The Vercel build says `REACT_APP_API_URL is missing` | Step 3.3 is missing |
| The screens open, but no login works | `ALLOWED_ORIGINS` is not exactly the Vercel address |
| The server restarts during leaf checks | Not enough memory. The trial has 1 GB, and four large photos at once needed that much in our test |

## Costs under control

- Set a usage limit in Railway if your plan offers one.
- The trial ends after 30 days or when the $5 is spent. The backend then stops until you choose a plan. The data in Atlas stays. Railway's free plan is too small for ALIP (0.5 GB of memory).
- To take ALIP offline, delete the Railway service and remove `0.0.0.0/0` in Atlas.
