# Prove ALIP's market advice with real prices

**Build the project around one question: "If a broker had followed ALIP's market advice in past years, would they have earned more than with a simple rule?"** Work on Module 7 (market comparison) first. Replace its seven hand-chosen weights with one number in rupees: the money left after all costs. Then test that advice on past market prices, and publish the result even if ALIP loses. This is what can make ALIP different. Other student projects already rank markets by price after costs, but in a limited search **we did not find one that tested its advice on past prices**. Next, add a potato late blight warning based on Indian rules (Modules 4 and 3), then small changes to listings (Module 5). Leave Modules 1 and 6 alone. Before anything else, spend half a day checking that you can really get the price data. The whole plan depends on it, and we have not confirmed it.

*How to read this report*

| Mark | Meaning |
|---|---|
| Link without a mark | We opened the page or paper, or at least its abstract. |
| Link with † | Seen only in search results. Open the source before you quote it. |
| *(estimate)* | Our own judgement or calculation. All effort times are estimates for 2 to 4 students. |

Facts about ALIP come from its [documentation](../docs/ALIP_Complete_Project_Documentation.md) and a short look at the code. **We do not know your deadline or team size.** So the plan is a list of steps with checks, plus a shorter version for 2 to 3 weeks.

## Proof is the difference, not more features

ALIP's market idea is not new. One hackathon project already ranks markets by price after transport, handling, commission and spoilage. It also has crop lots and bids ([smart-mandi-selection](https://github.com/devanshrahatal/smart-mandi-selection)). Another says openly that its cost rates are placeholders without a source ([MandiWise](https://github.com/Yashvardhan-Chaudhry/MandiWise)). A third uses invented prices and has no test on past prices ([MandiArbitrage](https://github.com/Zanster01/mandi-arbitrage)).

So counting all costs is **necessary, but it does not make ALIP special**. The evidence does. The nearest research we found is a December 2026 study. It tests price forecasts for Indian markets, but a word search of its text found no test of market choice or profit ([arXiv 2612.05503](https://arxiv.org/pdf/2612.05503)).

Two other works come close, so read both. Smart Kanda planned onion transport from price forecasts and claims a profit advantage. Its page gives no rupee figure and does not say if real prices were used for the profit ([Zenodo](https://zenodo.org/records/19853878)). Vardi and Parker tested market advice in a model with real Indian data (see Upgrade 3).

Evidence also earns marks. One Hyderabad college gives 20 of 100 report marks to results and discussion, and 30 to methodology ([IARE guidelines](https://iare.ac.in/sites/default/files/news/B.Tech_Project_Work_Evaluation_Guidelines.pdf)). Your college may differ, so ask for its marking sheet.

There is good reason to be careful about benefits. In a trial with 933 farmers in Maharashtra, phone messages with prices, weather and crop advice did not raise the prices farmers received ([J-PAL](https://www.povertyactionlab.org/print/pdf/node/2457)). In a trading platform trial in Uganda, 22% of traders completed a trade, but only 2% of farmers did ([J-PAL](https://povertyactionlab.org/print/pdf/node/1888)). This suggests testing the broker side first. It does not prove that Indian brokers want ALIP.

## Module 7 comes first; Modules 1 and 6 need nothing

| Order | Module | What to do | When | Effort *(estimate)* | How much it sets ALIP apart |
|---|---|---|---|---|---|
| 1 | **7. Market comparison** | Rank by money left after costs. Test on past prices. Then test spreading loads over markets. | **First** | 3–5 days for the ranking, 2–3 weeks for a small test, 1 week for spreading | **High**, because of the test |
| 2 | **4. Weather advice** | Add a potato late blight warning with an Indian rule. | **Second** | 1–2 weeks | High |
| 3 | **3. Leaf photos** | Teach the model to refuse pictures without leaves. Test it on Indian field photos. Join it to the blight warning. | **Second** | 2–4 days, then about 1 week, then 3–5 days | Medium to high |
| 4 | **5. Listings and offers** | Add grade, payment days and regular buyers, after trader interviews. | **Second, small** | About 1 week | Medium |
| 5 | **2. Crop advice** | Now: change the wording only. Later: show profit and risk per crop. | **Later** | 1–2 days, then 3–5 weeks | High if finished, but slow |
| 6 | **6. Notifications** | Only send the new blight warning through it. | **Leave alone** | Hours | None |
| 7 | **1. Login and users** | Nothing. | **Leave alone** | None | None |

**Why this order?** Our research notes disagreed. The user research put Module 5 second and language third. The farmer research put the blight warning first, then leaf photos, then crop advice. We chose with three questions: Does it create new evidence? Can the team do it without waiting for other people? Does a later step need it?

Module 7 wins on all three. The blight warning comes second because the rules are already published and need no training. Module 5 comes after that because the right fields should come from trader interviews. Still, **contact the traders on day one**, because replies are slow.

Telugu or Hindi text with a "listen" button is useful, but common. In one study near Ranchi, all participants who could not read preferred audio only ([FarmChat](https://ubicomplab.cs.washington.edu/pdfs/farmchat.pdf)). Do it before any test with farmers (1–2 weeks, *estimate*). Use fixed text that a native speaker has checked. Avoid free speech input: the best system in one test still had a 33.2% word error rate for Telugu ([arXiv 2602.03868](https://arxiv.org/html/2602.03868v2)).

## Upgrade 1: rank markets by money left, not by points

**What is wrong now.** Seven factors have weights that you chose by hand. In your own test of 20 cases, leaving out reliability, storage, weather or saturation never changed the best market. Together they hold 50% of the weight. That test ran on an empty platform, so these four had the same value everywhere.

The code shows a second problem. ALIP already calculates a profit, but it does not rank by it. It can tell the user that another region "could earn more" but "has a lower total score". An examiner will ask why the first choice is not the one that earns most.

The profit is also too simple. It counts only the price difference and a one-way truck. It leaves out commission, market fees, loading and lost weight. Prices are usually one fixed value per state, from 29 December 2026.

**What to build.** One formula, used by both the app and the test:

`money left = kg that arrive × price on arrival day × (1 − commission and fees) − truck cost − loading and other handling`

"Sell at home" must always be one of the choices. The user must be able to change every cost. Show broker reliability and weather risk beside the result as warnings, not inside the number.

**Why it matters: an example with invented prices** *(estimate)*. A broker has 5,000 kg of tomato. Home pays Rs 20 per kg. A market 150 km away pays Rs 22. ALIP's medium truck costs Rs 35 per km. We assume 7% commission and fees, and 2% extra loss on the road. Loss at the market is 3.25% in both places, and loading costs the same in both.

| What is counted | Result of sending instead of selling at home |
|---|---:|
| ALIP today: price difference minus one-way truck | about +Rs 4,750 |
| Plus commission, fees and lost weight | about +Rs 1,770 |
| Plus paying for the empty return trip | about **−Rs 3,480** |

The better market becomes the worse one. So ask local transporters whether their price includes the return trip.

**Which algorithm.** Plain arithmetic, then sorting. No machine learning is needed.

**Which data.** Real market prices, road distances and cost values. Take road distances once from openrouteservice and save them. One request allows up to 3,500 pairs of places ([limits](https://giscience.github.io/openrouteservice/hosted-api-restrictions)). The published cost figures do not agree, so use a low, middle and high value:

| Cost | What the sources say | What to use *(our choice)* |
|---|---|---|
| **Truck** | National average Rs 3.78 per tonne-km ([KPMG](https://kpmg.com/in/en/blogs/2026/04/rail-versus-roads-rebalancing-indias-freight-mix.html)). Light trucks Rs 11.03, 55-tonne trucks Rs 1.51 ([ThePrint](https://theprint.in/india/governance/railways-cheapest-mode-of-cargo-transport-in-india-finds-govts-first-ever-study-on-freight-costs/2751437)†). ALIP's full trucks work out at Rs 8.33 (small), 3.50 (medium) and 2.00 (large). | ALIP's rates are reasonable for full trucks. Test 3.78, 7 and 11.03. Add 2 or 3 dated local quotes. |
| **Commission** | 5–7% for fruit and vegetables ([RBI survey](https://rbi.org.in/Scripts/BS_ViewBulletin.aspx?Id=22326)). 4% in an onion example ([RBI paper](https://rbi.org.in/scripts/PublicationsView.aspx?id=22723)). 8% in a Kolar tomato example ([Arun et al.](https://www.uasbangalore.edu.in/images/2019-4th-Issue/13.pdf)). | 6% as normal; test 0%, 4% and 8%. |
| **Market fee** | 1–2% ([RBI survey](https://rbi.org.in/Scripts/BS_ViewBulletin.aspx?Id=22326)). In Kolar, 1% was collected from buyers, not farmers ([Arun et al.](https://www.uasbangalore.edu.in/images/2019-4th-Issue/13.pdf)). | 1%, but ask who pays. |
| **Loading and unloading** | **Serious conflict.** Rs 1 per kg ([RBI survey](https://rbi.org.in/Scripts/BS_ViewBulletin.aspx?Id=22326)) or Rs 9.02 per 100 kg ([RBI paper](https://rbi.org.in/scripts/PublicationsView.aspx?id=22723)). The first is about 11 times the second. | Do not choose one. Ask traders and test both. |
| **Lost weight at the market** | Tomato 3.25%, onion 1.96% ([Global Agriculture](https://www.global-agriculture.com/india-region/indias-highest-post-harvest-losses-guava-and-tomato-among-the-worst-hit/), second-hand). | Use these. No loss per hour on the road was found, so test a range. |

Handling costs conflict too. Loading, packing and weighing add up to Rs 3.60 per kg in the RBI survey, or Rs 360 per 100 kg. But a study in Kolar and Chikkaballapura found a **total** marketing cost of only about Rs 117 per 100 kg ([Indian Journal of Agricultural Marketing](https://ideas.repec.org/a/ags/injagm/400015.html)). They probably measure different things. Never show one of them as "the" cost.

**How to prove it.** Ask 2 or 3 traders to check one full example. Report how often the best market changes when each cost is added. The test on past prices then judges the ranking.

**What could go wrong.** Costs that are equal everywhere lower the profit but do not change the order. Wrong local rates can still pick the wrong market. If two results are closer than the usual error, the app should say "too close to call".

## Upgrade 2: test the advice on past prices

This kind of test is called a **backtest**: you replay old days and see what the advice would have earned. A **baseline** is the simple rule that ALIP must beat.

### The data

| Choice | What it has | Main problem |
|---|---|---|
| **First: CEDA Agri Market Data** (Ashoka University) | Prices and arrivals (tonnes reaching the market) from about 2000† | The key needs an email and a 6-digit code ([CEDA API](https://api.ceda.ashoka.edu.in/)). Fields and latest month are not confirmed. |
| **Second: Mendeley onion data** | Daily prices and arrivals by market, 2014–2024, open licence ([Mendeley](https://data.mendeley.com/datasets/ds9jmxp9zy/1)) | Onion only. Gaps are already filled, so some prices may not be real reports. |
| **Third: Kaggle copy** | June 2023 to June 2025, 1,598 markets ([described in this paper](https://arxiv.org/html/2608.01290)) | Short. Arrivals and licence not confirmed. |

CEDA's own pages disagree about their dates. One says "2000 to present"†, a README copy says "updated upto" February 2022†, and the download page showed dates up to 30 October 2025 ([CEDA data site](https://agmarknet.ceda.ashoka.edu.in/)). The main site also redirects to a different address, `ceda.ifre.org.in`. Do not type your email there until CEDA confirms the move.

**Update after our first data check (31 December 2026).** We opened the pages in a browser. CEDA gave no sample file. The Mendeley onion file was downloaded and checked.

- CEDA's [interface documentation](https://api.ceda.ashoka.edu.in/documentation/) confirms daily minimum, usual and maximum prices **and quantities for single markets**. It needs a free key. The key form asks for an email and an organisation.
- CEDA's website works without a key, but only down to the **district**, not single markets. It showed monthly onion prices for all of India from January 2018 to October 2025. The latest month was October 2025.
- Daily values for Nashik in 2018 failed several times with server errors. So plan small requests, and do not depend on CEDA alone.
- The Mendeley page confirms one onion file for 2014–2024, by market, variety and date, under CC BY 4.0. No account was asked for. The file is 108 MB (Parquet) or 531 MB (CSV).
**Result for the onion file: go.** It has 965,314 rows from 818 markets in 24 states, 2014 to 2024. The checksum matches the publisher's.

| Check | Result |
|---|---|
| Are gaps filled in? | We found no sign of it. No market has a price for every day. The typical market has rows on 41% of days, with fewer on Sundays and holidays. |
| Complete enough? | 234 markets have a valid price in at least 75% of the weeks of 2014–2018, and 188 of them also in 2019. We needed 5. |
| Later test year? | Yes. Of those 188, 155 also pass in 2023 and 145 in 2024. |
| Faulty rows | 2.3% have the usual price outside the day's range, and 442 have a price of zero. Remove them. |
| Possibly old prices | 18.5% of rows are in a run of 5 or more equal prices. Test with and without them. |

**What is missing.** Lasalgaon and Pimpalgaon are not in the file, and Chennai has only 2 rows. Markets in Madhya Pradesh mostly end before 2024. Coordinates are the same for all markets of a district, so look up distances again. The price gap between markets also contains differences in variety and quality, so compare like with like.

**Start with onion.** Add tomato second. A published study found 25 onion markets with good enough records, 13 of them in Maharashtra, such as Lasalgaon, Pimpalgaon, Pune and Solapur. Tomato data was patchy before 2016 ([IEG Working Paper 456](https://iegindia.org/upload/publication/Workpap/WP456.pdf)).

Treat arrivals with care. At Kolar in 2015, a few agents alone handled more tomato than the whole market reported on 4 of 18 days ([Arun et al.](https://www.uasbangalore.edu.in/images/2019-4th-Issue/13.pdf)). Base the main result on prices only.

### Cleaning, in this order

| Step | Rule |
|---|---|
| 1 | Keep the raw files unchanged. Save the source, date and licence. |
| 2 | Give each market and crop one fixed ID. Use Rs per 100 kg (one quintal) and tonnes everywhere. |
| 3 | Remove exact copies. Reject prices of zero or less, and rows where the minimum, usual and maximum price are in the wrong order. |
| 4 | Flag prices about 10 or 100 times too high or too low, compared with **earlier** weeks only. Fix them only with a rule written down before. |
| 5 | Flag a price that does not change for 5 or more reports. It may be old. (5 is our choice.) |
| 6 | Keep one common variety per crop. Keep real price jumps, because they matter most. |
| 7 | **Never fill a missing sale price.** Filling between two dates uses the next price, which is the future. |
| 8 | Publish how many rows each step removed, for each market. |

### The rules to compare

All rules get the same information and pay the same costs.

| Rule | What it does | Purpose |
|---|---|---|
| A | Sell at home | Basic comparison |
| B | Always use the market that was best in the training years | Often hard to beat |
| C | Highest last price, ignoring costs | Shows why costs matter |
| D | Highest last price minus transport only | The rule in many projects |
| **E** | **Highest last price minus all costs** | **The main opponent** |
| F | ALIP's present seven-weight score | Tests today's app |
| G | E plus one addition, such as a forecast | Tests a new part |
| H | Best market if you knew the future | Upper limit, not a real rule |

Our notes used two versions of the main opponent: price minus transport, and price minus all costs. We keep both, but **E is the main one because it is harder to beat**.

Note one important thing: after Upgrade 1, ALIP itself uses rule E. So there are two questions. **Main question: does the old score (F) earn more or less than E?** Second question: does any one addition (G) beat E?

To be fair to F, give it the same market prices as the other rules. Set reliability, storage, weather and saturation to neutral, because no past values exist. State this in the report.

### No use of later prices

Decide on the morning of day *t* with prices from day *t−1* or earlier. An old price may be used for at most 7 days, and its age must be saved. The sale uses the real price on the **arrival day**, never on the departure day.

If the market has no price that day, use the next report within 2 days, with extra loss. If there is still none, call the trip "failed". For the main result, compare only cases where both rules have a sale price. Then repeat it with failed trips paid at the home price, minus the truck cost. If the winner changes, the result is not safe. Always print the number of failed trips.

Choose the markets from the training years only, for example those with prices in at least 75% of weeks. Our notes suggested both weekly and daily prices. Use **daily** prices for decisions and sales, because the trip takes days. Use weekly prices only to choose markets and as a second check.

| Period | Onion | Tomato |
|---|---|---|
| Training | 2014–2018 | 2016–2018 |
| Choosing settings | 2019 | 2019 |
| Reported separately | 2020–2021 | 2020–2021 |
| **Final test, opened once** | Latest 12 months with enough data after 2021 | Same |

If no later year is good enough, use 2019 as the test year and choose settings on 2018. Say so in the report.

### The measure

The main number is the **average difference in Rs per 100 kg** between F and E on the same days. Also report **regret**: how much less a rule earned than the best possible market (H). Add the share of days better than selling at home, and the worst 5% of days.

Neighbouring days are alike, so a normal significance test looks too certain. Use a **block bootstrap**: draw whole blocks of 7, 14 or 28 days again and again, at least 2,000 times, and report the middle 95% of results. The Python [arch](https://bashtage.github.io/arch/bootstrap/timeseries-bootstraps.html) package can do this.

Repeat with truck cost at 0.75, 1, 1.25 and 1.5 times, and loss at half, normal and double. Use loads of 2, 10 and 25 tonnes. Report trips under and over 200 km separately. In Uganda, the trading platform had almost no effect on direct trade over longer distances ([J-PAL](https://povertyactionlab.org/print/pdf/node/1888)), while ALIP allows 500 km.

### What to say afterwards

| Result | Honest sentence | What to do in the app |
|---|---|---|
| ALIP's part wins (the whole 95% range is above zero) | "On past data, it earned Rs X per 100 kg more than the full-cost rule (range A to B), before quality and bargaining." | Use it. |
| Unclear (the range includes zero) | "We could not show a difference from the simple rule." | Use the simple rule. |
| ALIP's part loses | "The simple rule did better, so ALIP now uses it." | Use the simple rule. Show the old result in the report. |

**All three results are good project results.** Only a hidden result is bad.

**What could go wrong.** The usual market price (the *modal price*) is not what one seller really gets. Quality, bargaining, credit and refusal are missing. Recent truck costs do not fit old prices unless you adjust them. If the gap between E and H is small, better forecasts cannot help much.

## Upgrade 3: do not send everyone to the same market

**What is wrong now.** If many users follow the same advice, the best market fills up and its price falls. ALIP has a saturation factor. It compares listings and shipments with an **estimated** daily need, not with real arrivals, and it does not lower the expected price.

**This idea is known.** Vardi and Parker already studied sellers in Indian markets who all receive price information. Without coordination, the information loses much of its value. Their method for spreading the advice worked better on real Indian market data ([abstract, EC 2024](https://doi.org/10.1145/3670865.3673457)). Name them in your report, and say that you **apply** a known idea in a working broker app. Read the full paper first. We could open only the abstract.

**What to build.** Add up the planned loads for each market and day. Lower the expected price as the total grows, then rank again. A simple version: `price drop = response × (planned tonnes ÷ usual arrivals)`. Handle requests together each evening, so late users are not treated worse. Show only totals, never one broker's plan.

**Data and proof.** You need usual arrivals and a price response. We found no reliable daily response for these crops, so test a low, middle and high value. In a simulation, let 1%, 5%, 20% and 50% of arrivals follow the advice. The baselines are "same advice for everyone" and "split by market size". Measure average money left and the worst-off user.

**What could go wrong.** With few users, the effect is close to zero. As an example with an assumed response of 0.72, 10 tonnes sent to a market that receives 100 tonnes lowers the price by about 7%. In a market with 1,000 tonnes it is about 0.7% *(estimate)*. If arrivals are missing, this is only a demonstration with assumed numbers.

## Upgrade 4: warn about potato late blight with an Indian rule

**What is wrong now.** ALIP compares one temperature and one humidity value with fixed ranges. The code itself says that these ranges "have not been checked for a region". Blight depends on many damp hours over several days.

**What to build.** Count the last 7 days of hourly weather with a published Indian rule. Then join the warning with the leaf result **in the advice only**, not inside the image model.

| Rule | Condition | Evidence |
|---|---|---|
| **INDO-BLIGHTCAST** | Two totals (called P-days and night humidity) stay above 52.5 and 525 for 7 days in a row: blight within 15 days | 73.6% accuracy at 8 Indian sites ([abstract](https://agris.fao.org/search/en/records/65df5118f125065445a8f96c)) |
| **JHULSACAST, Punjab version** | In 7 days, at least 90 hours above 85% humidity and at least 115 hours between 7.2 and 26.6°C: blight within 10 days | Adjusted with 15 years of Punjab weather ([Potato Journal](https://epubs.icar.org.in/index.php/PotatoJ/article/view/32182)†) |

JHULSACAST is easier to code, but only fits Punjab. INDO-BLIGHTCAST was tested in more places, but you need the P-day formula from the full paper. Do not guess it. Outside the tested region, show "not checked for your region". The Potato Journal site was closed on 31 December 2026, so **read the original papers before you code**.

| Leaf photo | Weather warning | Advice |
|---|---|---|
| Late blight possible | High | Ask an expert the same day |
| Late blight possible | Low | Take more photos and ask an expert. Do not ignore it. |
| No disease seen | High | Check the plants every day |
| No disease seen | Low | Normal weekly check |

**Which data.** Open-Meteo gives hourly humidity and up to 92 past days ([docs](https://open-meteo.com/en/docs)), enough for a live warning. Testing over several years needs its history service, which its price page does not list as free ([pricing](https://open-meteo.com/en/pricing)).

**How to prove it.** Run the rule on past seasons and compare it with published blight dates. Count hits, missed cases and false alarms. The baselines are ALIP's present rule and "warn every day". **We found no ready list of blight dates by place.** Without dates, you may report how often each rule warns, but not its accuracy.

**What could go wrong.** An accuracy of 73.6% means about one wrong call in four. Never write "no need to spray". Also, this is not new in India: Punjab Agricultural University already runs a late blight warning for farmers ([PAU](https://www.pau.edu/potato/about_project.php)). One Indian trial reports 22.2–44.4% less fungicide when farmers sprayed only after a warning ([Potato Journal](https://epubs.icar.org.in/index.php/PotatoJ/article/view/100519)†). That result belongs to that trial, not to ALIP.

## Upgrade 5: refuse logos, then test Indian leaves

**What is wrong now.** A logo or chart can get a disease name. That is embarrassing in a demonstration. Also, the field test has only 128 photos and is not an Indian test. The app was right on 78 of 114 answers (68.4%) with the right crop chosen. The model alone reached 56.3%.

**What to build, in this order.** First, train the "other picture" class with general pictures without leaves. In one apple-leaf study, this kind of training raised a separation score (0.5 is guessing, 1.0 is perfect) from 0.48–0.78 to 0.87–0.93. A stronger version reached about 0.94 ([arXiv 2605.08618](https://arxiv.org/html/2605.08618)).

Second, run the **unchanged** model on two Indian sets: 15,519 potato field photos from Uttar Pradesh ([PLDD-UP](https://data.mendeley.com/datasets/3j4nfkvp2n/1)) and 362 photos from Sikkim ([Sikkim Solanaceae](https://data.mendeley.com/datasets/4wz7zbk635)). Retrain only after you have this first number.

Third, if time allows, add part of PLDD-UP to the training and try ConvNeXt-Tiny, a newer image model. In one comparison it scored 62.65% on field photos, against 46.28% for EfficientNet-B0 ([CEUR](https://ceur-ws.org/Vol-4300/paper07.pdf)†). Your result will differ.

**How to prove it.** Report wrong answers on 100 or more new non-leaf pictures *(our choice)*, before and after. Check that real leaves are not refused more often. For a new model, the baseline is the present model on the **same new photos**. You need about 300 photos to show an 8-point gain *(estimate)*. Training and test photos must come from different farms. Do not use the old PlantDoc test again to choose a model.

**What could go wrong.** We do not know how the PLDD-UP labels were checked. Many of its photos may come from the same fields. There is also no good open Indian field set for every ALIP class.

## Upgrade 6: ask traders, then change the listings

**What is wrong now.** No broker or farmer has used ALIP. Offers do not record grade, payment days or a regular buyer. These matter in real trade. In vegetable chains in Odisha, 72.8% of wholesalers' latest purchases came from a regular supplier, and 38.9% let the latest buyer pay later ([IFPRI](https://cgspace.cgiar.org/server/api/core/bitstreams/dd58c49a-8261-4411-adcb-d22547292431/content)). Other states may differ.

**What to build.** Interview 8–10 traders and 3–5 people from farmer producer organisations (groups of farmers who sell together). Ask: "Tell me about your last load. Where did it go, and why?" Do not show ALIP first. Then add only the fields that they name. A likely list is grade A/B/C with "not checked by ALIP", payment days, and "my regular buyers".

**Which algorithm.** None. Show the reason in simple words, such as "Market B leaves about Rs 1,800 more. Prices are 2 days old." Avoid percentages. In a study with 35 health workers in rural Uttar Pradesh, some read a confidence percentage as a body temperature ([Okolo et al.](https://par.nsf.gov/servlets/purl/10526729)).

**How to prove it.** Give 12 or more trade users six past market cases with hidden dates. Record their first choice, ALIP's advice and their final choice. Compare the money left. **Include cases where ALIP was wrong**, to see if people trust it too much. The baseline is their own first choice. Print counts, such as "10 of 12", not only percentages.

**What could go wrong.** Traders may refuse, or be polite to students. Ask your college about ethics rules and consent before you invite anyone. Do not collect Aadhaar numbers, bank details or names with the answers.

## Later: show crop profit and risk, not a 99% score

Module 2 matters to farmers, but it is slow to improve. The 99.3% comes from a very regular public dataset. In a similar Indian study, the score fell from **99.96% to 78.55%** when the test followed time order ([Sam and D'Abreo](https://arxiv.org/abs/2505.21201)).

One note suggested testing ALIP's district crop model by year first. The code shows that this is already done: on 2014 records it scored 0.913, against 0.908 for simply listing the usual crops. So the model adds little, and the app says so. Do not repeat this work.

**Now (1–2 days, *estimate*):** call the Random Forest result a "soil and climate match". **Later:** show profit per hectare as `yield × price − cost` for 2–3 states and 6–8 crops. Show a normal year, a bad year and a good year from past records. No machine learning is needed at first.

District yields and harvest prices should be in the ICRISAT database for 1966–2020 ([Tata-Cornell](https://tci.cornell.edu/?p=796)†). Check the terms, missing prices and cost data first. To prove it, test on later years against "same crop as last year". Measure the error in Rs per hectare and how often a warned loss really happened. The main risk is that district averages hide large differences between farms, and tomato may be missing.

## Algorithms: use simple rules until something beats them

One finding should guide your choices. In a benchmark on Indian markets, both a linear model and gradient boosting were **worse than simply repeating the last known price** 7 days ahead. Their error was 1.19 times as large. Seven ready-made ("pretrained") forecasting models did better, at 0.86 to 0.99 times ([arXiv 2612.05503](https://arxiv.org/html/2612.05503)). LightGBM is a type of gradient boosting, so **it may lose too**. The study filled gaps using later prices, so its numbers may be too good.

| Decision | Algorithm | Module | Reason |
|---|---|---|---|
| **Keep** | Z-score (how unusual a value is) | 6, 7 | Good as an alert. Do not rank with it until a test shows it helps. |
| **Keep** | Bayesian reliability score | 5, 7 | Answers "whom to trust", not "where to sell". Show it separately. |
| **Keep** | Fixed weather rules for field work | 4 | Clear and easy to check. |
| **Keep for now** | EfficientNet-B0 | 3 | Test it on Indian photos before you replace it. |
| **Keep, rename** | Random Forest | 2 | Call it a soil and climate match. Do not tune it more. |
| **Replace** | Seven-weight score → money left after costs | 7 | All factors get one unit: rupees. |
| **Replace** | Gradient Boosting for need → the formula itself | 7 | The model only learned your formula again. |
| **Replace** | Price decay formula → last known price | 7 | Its values are assumed. The last price is a strong baseline. |
| **Replace** | Straight-line distance → saved road distance | 5, 7 | Trucks use roads. |
| **Replace** | One temperature and humidity check → 7-day blight rule | 4 | Blight needs hours of damp weather. |
| **Add first** | Backtest with regret and block bootstrap | 7 | It judges all other parts. |
| **Add second** | Spreading loads over markets | 7, 5 | Known idea, simulated on your platform. |
| **Add second** | Training with non-leaf pictures | 3 | Fixes the logo fault. |
| **Add only if it wins** | LightGBM on the price **change**, or a pretrained model such as Chronos | 7 | Must beat the last price in 2019, then earn more rupees than rule E. |
| **Add only with a forecast** | Price range: quantile LightGBM, widened by past errors (*conformal* method) | 7 | Gives a low, middle and high price. Check how often the true price is inside. |
| **Add later** | Small optimiser for splitting loads ([SciPy `milp`](https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.milp.html)) | 7 | Useful only with truck limits or falling prices. With fixed prices, one market is best. |
| **Add later** | ConvNeXt-Tiny; FAO-56 water balance for watering | 3; 4 | Good, but not the main story. |
| **Do not use** | LSTM built from zero | 7 | Much work, and little evidence that it beats the last price. |
| **Do not use** | Learned ranking (LambdaRank), bandits | 7 | Old prices already show the result of every market. Rupees need no learned weights. |
| **Do not use** | Decision-focused or robust optimisation | 7 | Too complex for the data you have. |
| **Do not use** | Gemini for diagnosis or market choice | 3, 7 | Keep it for wording only. |

Pretrained models may have seen old Indian prices during their training. If you use one, say this, or test it on prices from after its release.

## Work plan: check the data before you write code

The stop/go limits below are our suggestions. Write them down before you see any results. All times are estimates.

| Step | Work | Time | Go on if… | If not… |
|---|---|---|---|---|
| **0** | Get onion, Maharashtra, 2018 from CEDA. Check market names, prices and arrivals. Find the latest month. Save the licence. **On the same day**, write to traders, an agriculture expert and your guide. | Half a day | You get daily prices by market, and a later test year exists | Try Mendeley, then Kaggle. If all fail, do Upgrades 1, 4 and 6, and do not claim a price test. |
| **1** | Clean the data. Make a table of gaps by market. | 4–6 days | At least 5 markets have prices in 75% of training weeks | Change the state group. Do not lower the limit after seeing results. |
| **2** | Write the money formula once, for the app and the test. Collect 2–3 truck quotes. | 3–5 days | Your example matches a calculation by hand | Fix it before any test. |
| **3** | Run rules A to F and H on the years up to 2019. | 3–5 days | The gap between E and H is larger than your cost uncertainty | Skip forecasts. Go to step 5. |
| **4** | Try the last price, then **one** forecast model. Choose one version of G. | 1 week | G beats E in 2019, and the lower end of its range is above zero | Drop the forecast. This is a result too. |
| **5** | Fix all settings. Open the test year **once**. Run the cost checks. | 2–4 days | Always go on | Do not change the rules and test again. |
| **6** | Put the winning rule in the app. Show market, price date, costs and "too close to call". Update the documentation. | 3–5 days | All tests pass | Fix it first. |
| **7** | Interview traders, then change the offer fields. | 1–2 weeks, partly waiting | At least 5 people answer | Report the number honestly. Add no new fields. |
| **8** | Simulate spreading loads. | About 1 week | Usual arrivals are available | Show it as an example with assumed numbers, or skip it. |
| **9** | Refuse non-leaf pictures. Test the present model on Indian photos. | 1–2 weeks | Real leaves are not refused more often | Keep the old model and state the fault. |
| **10** | Build the blight warning and join it to the leaf result. | 2–3 weeks | You have read the original paper and formula | Do not code from a search summary. |
| **11** | Test decisions with 12 or more trade users. | 1–2 weeks | Consent and college rules are clear | Leave it out. |

Interviews start with the messages on day one, so step 7 can run beside steps 1 to 5. If the team is large enough, one person can also do step 9 at the same time.

Our notes gave two times for the price test: 2–3 weeks and 3–5 weeks. Both can be right. The short time fits one crop and a few markets. The long time fits a public test with several crops that others can repeat.

### If you have only 2 to 3 weeks

| Days | Do this |
|---|---|
| 1 | Step 0. Decide the same day. Send all messages. |
| 2–5 | Clean onion data for 5–8 markets. |
| 6–9 | Write the money formula. Run rules A, B, D, E, F and H. **No forecasting model.** |
| 10–12 | Open the test year once. Change truck cost, commission and loss. |
| 13–15 | Put the better rule in the app. Correct the claims. Do up to 5 interviews. |
| Third week, if you have it | Make the model refuse non-leaf pictures. Prepare the report and the demonstration. |

Skip the blight warning, spreading and new leaf models in this version. **One finished test is better than five half-finished upgrades.** If the data check fails, spend the time on the money formula, the interviews and the logo fault.

## What not to build

| Idea | Why not |
|---|---|
| An eighth module or a bigger chatbot | Similar projects already have many features. ALIP lacks proof, not screens. |
| Blockchain | It does not make a wrong price true. A database is enough. |
| A soil sensor on a table | It proves nothing about a real field. |
| A higher score on the crop dataset or PlantVillage | 99% on easy data convinces nobody. |
| Payments or loans | High risk, and not needed. Recording the agreed payment days is enough. |
| Disease severity in percent from a photo | It looks exact, but you have no measured truth. |
| All crops and all of India | One crop and a few markets can be tested well. |

For every new idea, ask: **which number will change, on which real data, and against which simple baseline?** If you have no answer, do not build it.

## What you may claim afterwards

| After this work | You may say | You still may not say |
|---|---|---|
| Money formula | "ALIP counts transport, commission, fees and losses, and you can change each value." | "ALIP shows your real profit." |
| Price test | "On N past cases, rule X earned Rs Y per 100 kg more or less than rule Z." | "ALIP increases income." |
| Limited search | "We did not find a public test of this market decision." | "ALIP is the first." |
| Spreading simulation | "We applied a known idea. In our simulation it changed the result by Rs X, with an assumed price response." | "We invented it", or "it works in real markets." |
| Blight warning | "We use a published Indian rule. Its authors report 73.6% accuracy." | "Our warning is 73.6% accurate", or "first in India." |
| Indian leaf test | "On N Indian field photos, the model was right on K." | "It works for all Indian farms." |
| Interviews and user test | "N of M traders named this reason." | "Indian brokers need ALIP." |

## What we did not check

**The biggest open point is the data.** We downloaded only the Mendeley onion file, and did not compare it with the original government reports. We created no account. The CEDA fields, latest month, limits and terms for sharing data are not confirmed. Ask before you publish any raw prices.

**Some papers were not read in full.** For Vardi and Parker and for INDO-BLIGHTCAST, we saw only the abstract. The Punjab rule and the fungicide trial were seen only in search results. In the forecasting benchmark, two methods have exactly the same score (1.19), and one table looks too good. Check it in the PDF.

**Some values do not exist in our sources.** We found no complete table of current fees for each state, no loss per hour on the road, no daily price response, and no study of how Indian vegetable traders choose between markets.

**"We did not find" is weak evidence.** It comes from a few searches in English. Large traders may have private tools. Search Google Scholar and the ACM library before you write it in a paper.

**Old prices do not solve today's prices.** CEDA's data may be months late. That is fine for the test, but not for live advice. A developer describes the government's daily price feed as often unavailable ([agmarket-mcp](https://github.com/Krishna-Baldwa/agmarket-mcp)). So let users type today's price, and always show the date and market name.

**We only looked at parts of the code.** The effort times are not based on a full review.

## Conclusion

The most useful change is not a stronger algorithm. It is letting a simple rule compete with your own system, in public, with real prices. If the simple rule wins, ALIP becomes smaller, clearer and more honest. If ALIP wins, you will know by how many rupees and under which costs.

Your best sentence in the viva would then be: **"Many projects suggest a market. We measured what our suggestion would have earned or lost."** You can say it only after step 5, so start with step 0.
