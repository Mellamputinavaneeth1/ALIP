# ALIP Implementation Plan

**Date:** 30 December 2026
**Requirements source:** `ALIP_Complete_Project_Documentation.md` (called "the document" below)
**Code reviewed:** `main` at commit `2aac6ed`
**How it was reviewed:** by reading the code and running small checks on its data tables. Phase 0 has since been carried out on the `phase-0-setup` branch; Section 3 records the result.

---

## 1. Where the project stands

Every module has code, and much of it is good. The main problems are missing links between the parts, no access control on the backend, and differences from the document.

| # | Module | Status | Biggest gap |
|---|---|---|---|
| 0 | Setup and shared parts | Done | The frontend builds with Node.js 26 |
| 1 | Authentication | Done | Works with a real MongoDB database (31 December 2026) |
| 2 | Crop recommendation | Done, except sourced soil data | Soil and rainfall are unsourced estimates, so results by location are weak |
| 3 | Disease detection | Built, model below target | 68.4% of the answers on field photos were right (target 70%), so the app gives no "likely" results and names no products |
| 4 | Weather advisory | Done | Works with live weather and Gemini (31 December 2026) |
| 5 | Market operations | Done | Works with a real MongoDB database. Some limits still need agreement |
| 6 | Notifications | Done | Works with a real MongoDB database. The regular weather alerts have not been seen with live weather |
| 7 | Demand analysis | Done | Works with a real MongoDB database and live weather. Demand figures are estimates |
| 8 | Final testing and report | Done, except deployment | Needs a hosting account and keys |

### Work order

Modules are built in the document's order, after a short setup phase:

`0 Setup → 1 Auth → 2 Crop → 3 Disease → 4 Weather → 5 Market → 6 Notifications → 7 Demand → 8 Final testing`

This order also fits the dependencies: 5 needs the user identity from 1, 6 needs the listings from 5, and 7 needs 1, 4 and 5. If Module 3 is waiting for its model file or dataset, continue with Module 4 and return to it.

### Rule for finishing a module

A module is done only when its acceptance checks pass, its automated tests pass, its screens work against the real backend, and the document matches what was built.

---

## 2. Decisions needed

| # | Decision | Recommendation | Needed before |
|---|---|---|---|
| D1 | Disease model. The document says MobileNetV2 with 10 classes. The code uses EfficientNet-B0 with 20 classes. | **Decided on 30 December 2026:** train a new EfficientNet-B0 with 20 classes, because the old model file is missing. The document will be corrected. | Module 3 |
| D2 | Extra regional crop model (LightGBM), which the document does not mention | Keep it as a clearly labelled extra. Random Forest stays the main model. | Module 2 |
| D3 | Demand data. No real demand figures exist in the project. | **Decided on 30 December 2026:** use a documented estimate from population and per-person consumption, labelled as an estimate everywhere. | Module 7 |
| D4 | `frontend/alip-vite` is only the unmodified Vite starter page | Remove it. `alip-frontend` is the real app. | Phase 0 |

### What the project owner needs to supply

- Node.js installed on this computer (done, version 26).
- A MongoDB Atlas connection string, an OpenWeatherMap key and a Gemini key. Type these into `backend/.env` yourself. They must never be committed or pasted into chat.
- For Module 3: the trained `.pt` file, or approval to download the PlantVillage images and train again.

---

## 3. Phase 0: Setup and shared parts

**Goal:** anyone can install and start ALIP by following the README.

| Gap found | Where |
|---|---|
| `shap` is imported at startup but is not in the requirements. `lightgbm` and `pyarrow`, needed by the regional crop model, are missing too. | `backend/services/crop_service.py:12`, `backend/requirements.txt` |
| `torch==2.5.1+cu121` is not on the normal Python package index, and `pywin32` is Windows-only, so the Render deployment would fail | `backend/requirements.txt:172`, `:136` |
| Many unrelated packages are listed (TensorFlow, Flask, Jupyter, Ultralytics) | `backend/requirements.txt` |
| `passlib` and `bcrypt` have no fixed versions, and recent `bcrypt` releases are known to break `passlib` (to confirm) | `backend/requirements.txt` |
| The app stops at startup without `MONGODB_URL`, so the documented local JSON fallback cannot be used on its own | `backend/config/database.py:11` |
| Three separate region lists: 26 for ranking, 27 for alerts, and the 45 documented names only on the Demand Analysis screen | `region_service.py`, `demand_analysis.py`, `DemandAnalysis.js` |
| The perishability, transport rate and season tables are copied into several files | `backend/services/` |
| Real-looking user records are tracked in a public repository | `backend/data/local_users.json` |

**Tasks**

- [x] 0.1 Split requirements into `requirements.txt` (runtime, CPU PyTorch), `requirements-train.txt` and `requirements-dev.txt`, with fixed versions.
- [x] 0.2 Add `.env.example` for backend and frontend, with names only and no values. Read the API address from `REACT_APP_API_URL` instead of the fixed address in `api.js`.
- [x] 0.3 Check settings once at startup with clear error messages. Allow an explicit local-storage mode for development.
- [x] 0.4 Create one region table: name, state, coordinates, region type, population density and market size. Soil stays in `soil_data.py` and is completed in task 2.3; 24 regions have no soil row yet.
- [x] 0.5 Create one crop table: name, perishability tier, base price and elasticity. Crop aliases move to Module 5, where listings are validated.
- [x] 0.6 Stop tracking `local_users.json` and add it to `.gitignore`. Removing it from Git history rewrites the public repository, so do that only with the owner's explicit approval.
- [x] 0.7 Set up `pytest` with separate local storage and fake weather responses. Gemini is switched off in tests; fake replies move to Module 3. Move the loose `backend/test_*.py` scripts into `tests/` or `scripts/`.
- [x] 0.8 Create the database indexes at startup. The function exists but nothing calls it (`supply_history_service.py:39`).
- [x] 0.9 Write a README with setup, run and test steps.

**Result (30 December 2026)**

- 107 tests passed and 14 were skipped because their training files are not in the repository.
- The backend started in local mode, and it reports an unreachable database with a 503 response.
- Not checked: the frontend, a real MongoDB database, live weather and Gemini, and the Render deployment.
- Windows Smart App Control blocked `pyarrow` 27.0.0, so 21.0.0 is used.

**Acceptance checks**

- A fresh install starts the backend and frontend using only the README.
- `/` and `/health/database` respond, and `pytest` runs with no internet connection.
- Only one region list and one crop list remain in the code.

---

## 4. Module 1: Authentication and user management

**Already working in code:** registration, bcrypt hashing, login, JWT creation, farmer and broker roles, storage fields for brokers, protected pages in the frontend.

| Gap found | Where |
|---|---|
| **Security:** tokens are created but never checked. No endpoint requires a login, and only the frontend enforces roles. | `backend/config/security.py:28` (never called) |
| **Security:** anyone can read or change any profile if they know its ID | `backend/routes/auth.py:152` |
| Any website may call the API with credentials | `backend/main.py:21` |
| Email format and password strength are not checked | `backend/models/user.py` |
| Profiles do not work for users saved in the local fallback | `backend/routes/auth.py` |
| `farmer_data` and `broker_data` collections are defined but never used | `backend/config/database.py:30` |
| Registration saves zero storage for brokers, and no screen lets them change it | `Register.js`, `UserProfile.js` |

**Tasks**

- [x] 1.1 Add `get_current_user` and `require_role` in the empty `middleware/auth_middleware.py`.
- [x] 1.2 Protect every endpoint except register, login and health. Take the user ID from the token, never from the request.
- [x] 1.3 Replace `/auth/profile/{user_id}` with `/auth/me` for reading and updating your own profile.
- [x] 1.4 Validate email (stored in lowercase, unique), password length and location.
- [x] 1.5 Limit allowed origins to a setting. Add a limit on repeated failed logins.
- [x] 1.6 Make the local fallback support profiles, or limit it to development mode.
- [x] 1.7 Add storage capacity editing for brokers. Module 7 depends on it.
- [x] 1.8 Log the user out cleanly in the frontend when the token expires.
- [x] 1.9 Use `farmer_data` and `broker_data` for role-specific fields, or remove them from the document.

**Result (30 December 2026)**

- Every API route is checked automatically: no token gives 401 and the wrong role gives 403. A new route without a login check makes the tests fail.
- Farmers use the disease, weather and crop features. Brokers use supply, demand, shipments and alerts. Both can add listings and edit their own profile.
- Disease scans are now private to the farmer who made them. Scans saved before this change have no owner and are no longer shown.
- The local account file is used only with `STORAGE_MODE=local` (task 1.6). If MongoDB is down in normal use, login returns 503.
- `farmer_data` and `broker_data` were removed (task 1.9). Broker storage is part of the user record.
- Failed logins are counted in memory, per server process.
- Registration, login, logout and page access by role were checked in a browser.
- Not checked: accounts in a real MongoDB database.

**Acceptance checks**

- No token returns 401. The wrong role returns 403.
- User A cannot read or change user B's profile.
- Passwords never appear in a response or log.
- A broker can save storage capacity and see it after logging in again.

---

## 5. Module 2: Crop recommendation

**Already working in code:** a Random Forest with the documented settings (100 trees, depth 10, random state 42, 80/20 split), all seven inputs, 22 crops, top three results, manual soil entry and an explanation of the main factors.

| Gap found | Where |
|---|---|
| **Wrong data:** soil lookup uses partial text matching. "Patna" matches "visakha**patna**m" and gets its soil values. An empty location gets Telangana. | `backend/data/soil_data.py:209` |
| Guntur, Khammam and other unknown places get default soil values without any warning | same file |
| 8 of the 26 ranking regions have no soil entry | same file |
| Rainfall is one national figure per season | same file |
| If weather fails, 28 °C and 65% humidity are used. The screen labels this "Fallback estimate", but soil defaults get no such label. | `crop_service.py` |
| Season changes only the rainfall value, so out-of-season crops can be suggested | `crop_service.py` |

**Tasks**

- [x] 2.1 Match locations exactly, then by alias, then by state. Return which level was used: `exact`, `state` or `default`.
- [x] 2.2 Show a clear notice when soil or weather values are estimates.
- [ ] 2.3 Fill in soil and seasonal rainfall for all 45 regions, with a source for each. **Partly done:** every region now gets rainfall for its climate zone and season, but no value has a source. No published soil table on the training data's N, P, K scale was found. 21 regions use a state average, and Patna, Delhi and Raipur use general values. Each case is shown to the farmer.
- [x] 2.4 Accept only Kharif, Rabi or Zaid, and flag crops that are out of season.
- [x] 2.5 Reject impossible manual values, such as pH above 14.
- [x] 2.6 Label the result "model probability", as the document asks.
- [x] 2.7 Retrain from a script and save the accuracy, precision, recall, F1 and confusion matrix with the model.
- [x] 2.8 Apply decision D2 to the regional model and state its limits. It scored 0.913 on NDCG@3, against 0.908 for simply using each district's past crops.

**Acceptance checks**

- Patna never uses Visakhapatnam's soil, and all 45 regions resolve correctly.
- Exactly three crops are returned, in order of probability.
- Weather failure still gives a result, with a visible notice.

**Result**

- All three acceptance checks pass in the backend tests. All three tabs of the screen were run in a browser.
- The retrained Random Forest scores 99.3% accuracy on 440 held-out rows of its own dataset. The full results are in `backend/data/crop_model_info.json`. This is not accuracy on real farms.
- **Results by location are still weak.** The soil and rainfall estimates rarely resemble the training data, so many places get mango, coconut or muskmelon whatever really grows there. Even a high probability, such as 80% for mango in Guntur, is not reliable. Better regional data (task 2.3) is the main fix.
- The regional model never found a district's own history before, because two tables used different district IDs. It showed national averages instead. This is fixed. It covers 8 states and records up to 2014.

---

## 6. Module 3: Plant disease detection

**Already working in code:** image upload, 224 × 224 resizing, the documented normalisation values, softmax, a low-confidence rejection step, treatment information, Gemini advice with a fallback, and saved scans that feed the weather module.

| Gap found | Where |
|---|---|
| **Blocked:** the trained model file is missing. The app then uses random weights and can still show a diagnosis. | `backend/services/disease_service.py:242` |
| The model is EfficientNet-B0 with 20 classes, not MobileNetV2 with 10 (decision D1) | `disease_service.py:222` |
| Real-photo accuracy was only 7 out of 15 (46.7%), against 97.34% reported on PlantVillage | `journal_figures/old/real_image_results.json` |
| The fallback report states yield-loss percentages with no source | `disease_service.py` |
| No image size limit, and scans are not linked to a user | `backend/routes/disease.py` |
| If no scan matches the location, other people's recent scans are returned | `backend/routes/disease.py` |
| A rejected photo is returned as a server error (500) | `backend/routes/disease.py` |

**Tasks**

- [x] 3.1 **Do first:** if the model file is missing or does not load, return "service unavailable". Never predict with untrained weights.
- [x] 3.2 Settle D1 (EfficientNet-B0, 20 classes) and check the model file's checksum on load.
- [x] 3.3 Prepare the photos: split by leaf before augmentation, and keep look-alike photos in one part.
- [x] 3.4 Train the model with laboratory and field photos.
- [x] 3.5 Choose the limits on validation photos. Test once, and report field and laboratory results separately.
- [x] 3.6 Return 422 with a helpful message for unclear photos. Limit file size and type.
- [x] 3.7 Link scans to the logged-in farmer, and remove the "show anyone's scans" fallback (done in Module 1).
- [x] 3.8 Correct the advice for each disease from India's official lists, also in the weather module.
- [x] 3.9 Add the photo quality check, the crop choice, two certainty levels and separate outcomes.
- [x] 3.10 Build the result screens with the safety list and call buttons, also for phone size.
- [ ] 3.10b Check the camera and the call buttons on a real phone.
- [x] 3.11 Add "Was this right?" for a farmer's own scans.
- [ ] 3.12 Improve the model: add pictures without leaves and more field photos to the training. Use new field photos for the next test, because PlantDoc's test part has been used.
- [ ] 3.13 Ask an agriculture expert to check the advice.

**Details:** [DISEASE_DETECTION_PLAN.md](DISEASE_DETECTION_PLAN.md) describes the pipeline, the screens, the precautions, the tests and the build order.

**Acceptance checks**

- With the model file removed, the app gives a clear error and no diagnosis.
- The class list, model output and treatment table match exactly (automated test).
- Reported accuracy can be reproduced by one script.
- A farmer sees only their own scans.

---

## 7. Module 4: Weather advisory

**Already working in code:** current weather and a 5-day forecast, a farm score with the correct weights, all five activities, alerts, morning/afternoon/evening planning, disease risk by crop, and spray and harvest windows.

### Differences from the document

| Item | Document | Code |
|---|---|---|
| Temperature score | Full at 20–32 °C, then falls steadily | Full at 20–30 °C, then falls in steps |
| Humidity score | Full at 40–70%, penalises extremes | Full range matches; falls in steps |
| Wind score | Full below 5 km/h, zero above 25 | Full below 10 km/h, never below 10 points |
| Rainfall score | Falls as rain increases | Falls in steps, never below 5 points |
| Field conditions | Soil moisture and evapotranspiration | Rain, wind and temperature |
| Spraying | Unsafe, warning and safe levels | Safe or unsafe only, using wind 12 km/h and humidity 85% |
| Fertilizer | Unsafe if rain is expected within 24 hours | Allows up to 2 mm of forecast rain |
| Harvesting | Unsafe if rain today | Uses current rain; rain later today gives only a warning |
| AI insights | AI-generated | Fixed rules (`weather_service.py:622`) |

**Other gaps:** weather calls have no timeout and block other requests (`weather_service.py:752`, `:790`). The API key is sent over unencrypted `http` (`:25`). The forecast is fetched twice per request.

**Tasks**

- [x] 4.1 Build one shared weather client: `https`, timeout, retry, and a short cache. Use it in Modules 2, 3, 4 and 7.
- [x] 4.2 Match all scores and activity rules to the document, with the limits kept in one settings file.
- [x] 4.3 Add the "warning" level for spraying. Keep the best spray window as an extra.
- [x] 4.4 Estimate soil moisture and evapotranspiration from the available weather data and label them as estimates, or correct the document.
- [x] 4.5 Add optional Gemini wording for insights, with the current rules as the fallback. Gemini must not change a safety result.
- [x] 4.6 Show when the data was last updated and that the limits are general guidance.

**Acceptance checks**

- Tests cover values just below, at and above every documented limit.
- When the weather service is down, the user gets a clear message within a few seconds.
- Repeated requests for one place use the cache.

**Result**

- All three acceptance checks pass in the backend tests. The screen was run in a browser with sample weather, also at phone size.
- All limits are in `backend/config/weather_limits.py`. It marks the ones that the document does not give, such as how fast the temperature score falls and what counts as heavy rain. **These need agreement before the final report.**
- Problems found and fixed that were not listed above:
  - Forecast times were treated as Indian time but are in UTC, so spraying times were 5½ hours wrong.
  - The screen ignored most of the backend results. It showed its own score, a fixed 06:00–09:00 spraying time and a fixed harvest date, and demo weather when loading failed.
  - Crop loss percentages and confidence values had no source and were removed.
- Added to the document's rules: spraying is also unsafe when rain is expected in the next 3 hours.
- Evaporation uses the Hargreaves formula from FAO-56. Past rain and soil sensors are not available, so soil water is only an estimate for the next 24 hours.
- Shipment weather (Module 7) now uses the shared client too. Its scoring is unchanged.

---

## 8. Module 5: Market operations

**Already working in code:** adding listings, viewing listings, search and crop filter, supply totals by region, basic oversupply and undersupply checks, and distance calculation.

| Gap found | Where |
|---|---|
| Listings do not record who owns them. The farmer name is typed in and can be anything. | `backend/models/market.py:10` |
| Zero, negative or huge quantities and prices are accepted | same file |
| Location and crop are free text. "Bengaluru" and "Bangalore" become separate regions, and unknown places cannot be ranked in Module 7. | `CropListing.js` |
| Listings cannot be edited, reserved, marked sold or removed | `backend/routes/market.py` |
| Filtering happens only in the browser, with no paging | `AllListings.js` |
| The listing form does not use the shared region and crop tables yet | `CropListing.js` |

**Tasks**

- [x] 5.1 Save the owner's ID from the token. Fill in the farmer's name from their profile.
- [x] 5.2 Use dropdowns for crop and region, based on the shared tables. Require positive quantity and price, within sensible limits.
- [x] 5.3 Add "My Listings" for farmers: edit, mark sold, remove.
- [x] 5.4 Add an "I'm interested" or reserve step for brokers, so a listing can lead to a deal.
- [x] 5.5 Add crop, region and price filters plus paging on the backend.
- [x] 5.6 Record a daily supply total per region and crop from real listings. Module 7 needs at least seven days of it.
- [x] 5.7 Keep the fixed-threshold check here, clearly separate from the predicted threshold in Module 7.
- [x] 5.8 Convert existing listings to the standard region and crop names.
- [x] 5.9 Decide whether brokers may add listings. The code allows it, but the document gives this to farmers.

**Acceptance checks**

- A farmer's new listing appears in the broker's view with the right owner.
- Only the owner can edit or remove a listing.
- Regional totals equal the sum of available listings, and sold listings are left out.

**Result**

- All three acceptance checks pass in the backend tests. The full path was also run in a browser: add, edit, search, offer, accept.
- The design follows the research in `reports/Regional crop listings and supply.md`. Units, prices, seasons and normal supply differ by state, so the form and the supply screen do too. The values are in `backend/data/market_info.py`, which marks sourced figures and project choices. **The project choices need agreement before the final report.**
- **Listings:** quantities are saved in kg and prices per kg. Bags and crates need a weight. Unlikely prices are refused; unusual ones only give a warning. Only farmers can add listings (5.9). Sugarcane cannot be listed, because growers are often bound to a mill.
- **Deals:** a broker sends a request, with or without a price. The farmer accepts or rejects it. Phone numbers are shown only after acceptance.
- **Expiry:** a listing closes after 7, 30 or 90 days, depending on how quickly the crop spoils. The farmer can renew it.
- **Supply level:** a region is compared with its own last 30 days, after at least 7 recorded days. Before that it says "not enough data". A region without listings is never called a shortage.
- **Old listings:** `python scripts/standardize_listings.py` shows what would change; `--apply` saves it. It has not been run on a real database.
- State prices are from 29 December 2026 and must be updated by hand. They come from a private site, not from the government.
- The daily total is recorded when a listing changes and once an hour while the backend runs. Days when it is not running are missing.

---

## 9. Module 6: Notifications

**Already working in code:** oversupply and undersupply alerts with suggested actions, a notification page, and alerts saved to the database.

| Gap found | Where |
|---|---|
| Alerts are recalculated on each visit. Saved ones are never read back, so there is no real history. | `market_service.py` |
| No automatic checking. The page loads once, then needs a manual refresh. | `Notifications.js` |
| Farmers cannot open notifications, although the document includes them | `App.js` |
| No read/unread state, and alerts are not addressed to a user | `market_service.py` |
| No notifications for shipments, listing interest or weather | - |
| The fixed limits are far too low. In the Module 5 test, 14 of 15 normal listings gave a high oversupply alert. | `demand_analysis.py` |

**Tasks**

- [x] 6.0 Base supply alerts on the region's own past (see Module 5), or agree on new fixed limits.
- [x] 6.1 Create one notification service that other modules call when something happens.
- [x] 6.2 Store recipient (user, role or region), type, message, link, time created and time read.
- [x] 6.3 Avoid repeats: update an active alert instead of creating a copy, and close it when the problem ends.
- [x] 6.4 Add endpoints to list, count unread, mark as read and mark all as read.
- [x] 6.5 Check for new notifications about every 30 seconds, and pause while the tab is hidden. Show an unread count on both dashboards.
- [x] 6.6 Add triggers: supply alerts, interest in a listing, shipment changes and severe weather.

**Acceptance checks**

- Farmers and brokers each see only their own notifications.
- A new alert appears without refreshing the page.
- Read state and history remain after logging out and in.

**Result**

- All three acceptance checks pass in the backend tests and were tried in a browser with sample data.
- **Supply alerts (6.0):** a region is compared with its own last 30 days, and the change must be at least 1,000 kg. The fixed limits are only shown as the basic check on the Regional Supply screen.
- **Who is told what:** farmers hear about offers, cancelled deals, expired listings, dangerous weather and unusual supply in their own region. Brokers hear about answers from farmers, changed or closed listings, their shipments and unusual supply anywhere.
- **No repeats:** an open alert is updated, not copied. It is marked "Ended" when the problem is over. If it returns within 24 hours, it does not count as new.
- **Weather:** checked every 3 hours for each place where a farmer lives. It uses the forecast for the next 24 hours: above 40 °C, below 5 °C, or at least 64.5 mm of rain ("heavy rain" of the India Meteorological Department). The weather screen still calls 10 mm heavy rain; agree on one value.
- The screen asks for new notifications every 30 seconds and stops while the tab is hidden. This is polling, as the document describes, not live messaging.
- Notifications are saved in `market_alerts`, the collection named in the document. Other modules send them through `backend/services/notification_service.py`.
- A farmer needs a place in their profile to receive weather and supply alerts.
- Shipment messages are now sent and tested with real shipments (Module 7).

---

## 10. Module 7: Demand analysis engine

**Already working in code:** all nine services exist. Urgency scoring, the price formula, transport rates, Bayesian reliability and the seven weights match the document.

### Ranking problems (highest priority)

| Gap found | Where |
|---|---|
| Reliability (20%) is always 65 | `market_ranking_service.py:467` |
| Storage (10%) is always 50, although a storage check exists and is never called | `:510` |
| Price advantage (15%) comes only from the source, so it is the same for every destination | `:455` |
| **Together, 45% of the score cannot affect the order of destinations** | |
| Each destination's supply is assumed to be 50% of its threshold. Real listings are ignored. | `:441` |
| ROI ignores the selling price at the destination | `:556` |

### Other gaps

| Gap found | Where |
|---|---|
| **Tomato, onion, potato and banana are unknown to the demand model**, though the screen offers them. Tomato is the document's main example. | `demand_ml_service.py:22` |
| The 198 training rows (the document says 56) are typed into the code with no source. Many are near-copies, which can make test scores look better than they are. | `demand_ml_service.py` |
| Thresholds of 60–1,100 kg have no time period and look too small for whole cities | same file |
| Z-score limits are 1, 2 and 3. The document says 1.5, 2.5 and 3.5. | `supply_history_service.py:258` |
| Weather risk checks rain only, at the midpoint and destination. The document needs rain, wind and temperature at the source too. | `weather_risk_service.py:369` |
| Seasonal data covers 9 crops, not 10 | `seasonal_context_service.py` |
| Every shipment from the screen is saved under "demo", because it reads a value that is never set | `DemandAnalysis.js:115` |
| Seen in the browser for 50,000 kg of rice in Guntur: the local need is only 374 kg, all five markets score 50, the ROI column is empty and the table is cut off on the right | `DemandAnalysis.js`, market ranking |
| There is no screen to view shipments, update their status or rate brokers. The backend parts exist. | `api.js` |
| Shipment status can jump in any direction, for example from delivered back to pending | `shipment_service.py:138` |
| Anyone can rate anyone, repeatedly, without a completed deal | `reliability_service.py:205` |
| "Response time" actually measures delivery time | `reliability_service.py` |

**Tasks**

*7A: Data and prediction*

- [x] 7.1 Define the threshold clearly, for example "kg per region per day".
- [x] 7.2 Move training data to a CSV with a source for each row, and cover every crop offered on screen. Apply decision D3.
- [x] 7.3 Evaluate with similar rows kept together, and compare with a simple baseline. Report R², MAE and RMSE.
- [x] 7.4 Return "not supported" for unknown crops instead of guessing.
- [x] 7.5 Use the document's Z-score limits, and exclude today from the historical average. (Analyses no longer write history since Module 5.)

*7B: Ranking*

- [x] 7.6 Use real supply from listings for each destination, and show when data is missing.
- [x] 7.7 Link destinations to registered brokers there, then use their actual reliability and storage. If there are none, use the documented neutral score and label it.
- [x] 7.8 Add destination prices. Calculate profit as destination revenue minus source revenue and transport cost, with ROI based on it.
- [x] 7.9 Check rain, wind and temperature at the source, midpoint and destination. Use the shared cache and run checks together to stay within API limits.
- [x] 7.10 Enforce the three exclusions: saturation of 1.2 or more, critical weather for Tier 1 crops, and more than 500 km. Show the reason for each.
- [x] 7.11 Add the tenth seasonal crop (potato is suggested).
- [x] 7.12 Label distance as straight-line, and price paths as projections rather than forecasts.

*7C: Shipments and ratings*

- [x] 7.13 Take the broker from the login token. Link each shipment to its listing and receiving broker.
- [x] 7.14 Allow only valid steps: pending → in transit → delivered, or cancelled before delivery. Record the time of each.
- [x] 7.15 Reduce the listing quantity when a shipment starts, and restore it if cancelled.
- [x] 7.16 Build a "My Shipments" page with status updates, and a rating form after delivery.
- [x] 7.17 Allow one rating per person per delivered shipment, and never of yourself.
- [x] 7.18 Measure response time from request to acceptance.

**Acceptance checks**

- Changing one destination's price, storage or reliability changes its score.
- The document's tomato example (5,000 kg, oversupplied market) gives a sensible, explained result.
- The seven weights add up to 100%, and each exclusion has a test.
- One listing can go from creation to ranking, shipment, delivery and rating, entirely on screen.

**Result**

- **Demand data (D3):** `backend/data/demand_estimates.csv` has 510 rows, for 51 regions and 10 crops. Each is population × use per person, with the source of both. `backend/scripts/build_demand_data.py` makes the file. **These are estimates, not measured demand.** Maize, soybean, groundnut and cotton are marked "rough", and the populations of Nizamabad, Medak and Rangareddy are project estimates.
- **Threshold (7.1):** kg per region per day. ALIP is assumed to handle 10% of a region's need (`ALIP_SHARE` in `demand_ml_service.py`). This is an agreed assumption, not a finding.
- **Model:** gradient boosting, tested on regions it had not seen (5 groups):

| Method | R² | MAE, kg/day | Median error |
|---|---|---|---|
| Gradient boosting, all inputs | 0.887 | 31,434 | 4.6% |
| Gradient boosting, only the inputs of the document | 0.405 | - | 51% |
| Same value for every region | 0.004 | - | 85% |

  The rows come from a formula, so a high R² only shows that the model learned that formula. Linear regression on logarithms scores 1.0 for the same reason. **The report must not present this as real-world accuracy.**
- **Ranking:** every factor uses the destination's own listings, shipments, prices, brokers and weather. Missing data gets the neutral score and says so. Weather is checked for the ten best places only, to save requests.
- **Order and profit are different things.** The seven weights are those of the document, so a nearby market can rank high and still lose money after transport. The screen marks it "Not profitable", and the suggested plan uses only profitable places.
- **Shipments:** pending → in transit → delivered, or cancelled. A receiving broker accepts first and confirms the arrival. The quantity is taken from the listing and returned after a cancellation. A shipment that has not left after 7 days is cancelled.
- **Ratings:** one per person and delivered shipment, always about the other broker. Response time runs from request to acceptance.
- **Project choices that need agreement:** truck capacities (3, 10 and 25 tonnes), the rain, wind and heat limits for trucks (`weather_limits.py`), three listings before their average price is used, and ₹500 per 100 kg as the worst transport cost.
- **Differences from the document, for the report:** 510 rows instead of 56; season and month are not model inputs, because no source gives demand by month; population and use per person are added; ratings are stored inside their shipment, so there is no `deal_ratings` collection.
- Shipments saved before this module belong to no real broker, so they are ignored. They are not deleted.
- Not checked: a real MongoDB database and live weather.

---

## 11. Phase 8: Final testing and report

- [x] 8.1 Test the full farmer-to-broker journey from section 5.3 of the document.
- [x] 8.2 Run a security check: roles, ownership, secrets and input limits.
- [x] 8.3 Create clearly labelled demo data for the presentation.
- [x] 8.4 Regenerate every figure from saved measurements. Figure 7 was drawn from random numbers.
- [ ] 8.5 Deploy, then repeat the main tests on the live site. The setup is ready and described in [HOSTING.md](HOSTING.md). **Waiting** for the Railway and Vercel accounts.
- [x] 8.6 Update the document and the three older reports to match the finished system.

**Result**

- **Journey (8.1):** `tests/test_final.py` follows Section 5.3 from crop choice to a rated delivery. The journey was also followed in a browser with sample data and sample weather, up to the accepted shipment. At that time disease detection only showed its "not available" message. Its result pages were checked in a browser in Module 3.
- **Security (8.2):** existing tests cover login, roles and ownership for every address. New in this phase:
  - Requests above 100 KB and photos above 10 MB or 40 megapixels are refused.
  - Without the trained model there is no diagnosis. Before, the app used random weights.
  - Error messages no longer show internal details, and replies carry safe headers.
  - No keys or database addresses were found in the files or the Git history. One old file with local test accounts, `backend/data/local_users.json`, is still in the history.
- **Before going online:** new registrations are now limited (20 an hour from one address) and `/docs` is switched off for a real website. Still open: these counts are kept per server process, `CLIENT_IP_HEADER` must be set on the hosting service (see README), and login tokens are kept in the browser's local storage.
- **Demo data (8.3):** `scripts/run_demo.py`. Names end with "(demo)" and every page shows a "Demo data" bar. It only works with local files, so it cannot mix with real data.
- **Figures (8.4):** six new figures, drawn only from saved results. The old ones are in `backend/journal_figures/old/` with the reason why they must not be used.
- **Factor test:** it used random markets before. It now uses real rankings. Four of the seven factors cannot be judged on an empty platform.
- **Reports (8.6):** the corrected document is `docs/ALIP_Complete_Project_Documentation.md`. Section 14 lists the differences and Section 18 the results. The three older reports have a correction note at the top, and their clearest errors are fixed. They still contain other claims from the plan of October 2026.
- **Waiting (8.5):** needs the Railway and Vercel accounts. The server image could not be built here, because Docker is not installed. The first build on Railway is its real test.

---

## 12. Screens for farmers and brokers

- [x] All 15 screens rebuilt with one shared look, a menu for each role, and animations with a purpose.
- [ ] Check the screens, the camera and the call buttons on a real phone.

**Details:** [UI_PLAN.md](UI_PLAN.md)

---

## 13. Main risks

| Risk | What to do |
|---|---|
| The disease model file cannot be found | Decide D1 early. Other modules do not have to wait. |
| Weak results on real field photos | Report them honestly, reject uncertain photos, and collect field images early. |
| No real demand or price data | Label estimates clearly and present the engine as decision support. |
| Free API limits | Cache weather results and use fake responses in tests. |
| Scope is large for the time available | Finish Phase 0, Module 1 and tasks 7.6–7.8 first. They matter most for correctness. |
