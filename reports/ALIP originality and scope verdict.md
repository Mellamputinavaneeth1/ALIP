# ALIP is strong engineering, not invention

**ALIP is a good final-year project built on an ordinary idea.** Most of its features already exist in free government services, company apps and other student projects. What sets it apart is the quality of the work: it runs from end to end, it is well tested, and it reports its weak results. **As a final-year project, it is above average. As a research contribution, it is not one yet. As a business, it is unproven, and the evidence is mostly against it.** One part has real scope: helping a broker decide where to send a crop that will spoil. But that part has never been tested against real market prices. More features will not help now. Evidence will.

*How to read the sources: a dagger (†) means we saw the fact only in a search summary and did not open the page. Check it before you quote it. Facts about ALIP come from its own [project documentation](../docs/ALIP_Complete_Project_Documentation.md).*

## Three judgements, because "good" has three meanings

| Judged as | Verdict | Main reason |
|---|---|---|
| (a) Final-year project | **Strong build, average idea, thin evidence** | All seven modules work. 683 backend and 12 frontend tests pass. But no farmer, broker or expert has tried it. |
| (b) Research contribution | **Not yet** | The methods are standard. The most interesting part, market ranking, has no proof. |
| (c) Business or real product | **Not ready, and weak as a full platform** | English only, one fixed price set per state, no users, and strong competitors. |

You can improve (a) a lot in a few weeks. A published marking guide from one Hyderabad college gives **30 of 100 report marks to methodology and 20 to results and discussion**. It also gives 30 of 100 presentation marks to answering questions ([IARE guidelines](https://iare.ac.in/sites/default/files/news/B.Tech_Project_Work_Evaluation_Guidelines.pdf)). Your method is well covered. Your results are thinner. Your own college may use different marks, so ask for its sheet.

## The idea is not original, and examiners can check this quickly

**The farmer side is crowded.** The government launched Bharat-VISTAAR in February 2026. It gives crop, weather, price, pest and soil help by phone, web and app ([IMPRI](https://www.impriindia.com/insights/policy-update/bharat-vistaar-multilingual-ai/)). Plantix finds plant diseases from photos and has over 10 million downloads† ([Similarweb](https://www.similarweb.com/de/app/google/com.peat.GartenBank/vs/org.plantnet)). The government's e-NAM connects 1,656 markets† ([PIB](https://pib.gov.in/PressReleasePage.aspx?PRID=2251543)).

**"All in one platform" is not new either.** Kisan AI, a 2026 preprint, joins crop advice, leaf disease, price forecasts, weather alerts and a chatbot. It uses the same public crop dataset as ALIP and also reports about 99.3% ([Kisan AI](https://arxiv.org/html/2605.00133)).

**"Price minus transport" is not new.** A 2026 hackathon project already ranks markets by price after transport, handling, commission and spoilage. It also has crop lots, bids and a voice bot in four languages ([smart-mandi-selection](https://github.com/devanshrahatal/smart-mandi-selection)).

**What is less common is the exact mix on the broker side.** ALIP joins live farmer listings, a market ranking with several factors, and shipment tracking. Our search did not find the same full mix. That search was limited, so it does not prove that nobody has it.

Your documentation needs a correction here. Section 2.1 presents the lack of joined-up systems as the "research gap". Section 15.1 says existing solutions "generally focus on isolated functionalities". Bharat-VISTAAR and Kisan AI weaken both claims. A better gap is this: **"Few public tools show, with evidence, whether their market advice would have earned more money."**

## What is good, and what is weak

**The engineering is the best part.** The full farmer-to-broker journey works with MongoDB, live weather and Gemini.

**The honesty is the second-best part.** You report lab and field results side by side. Kisan AI reports 96.2% on lab-style leaf images and no field test ([Kisan AI](https://arxiv.org/html/2605.00133)). ALIP also says "may be" and never names a chemical. That is careful design.

Now the weak parts, with the most serious first.

**1. The market ranking is unproven, and half of its weight does nothing in your own test.** You left out one factor at a time in 20 cases. Leaving out broker reliability, storage, weather or saturation changed the best market **0 times out of 20**. Together these four carry **50% of the score**. They have the same value everywhere until real brokers, listings and live weather exist. So in that test, only price, demand and transport decided the ranking. All seven weights were chosen by hand.

**2. The demand model is circular.** It was trained on 510 values that came from a formula: population and use per person. It can only learn that formula back. Its R² of 0.887 says nothing about real demand.

**3. The market data is too thin.** There is one fixed price set per state, from 29 December 2026. Distances are straight lines, not roads. Yet price changed your ranking most often (10 of 20 cases).

**4. The leaf result needs careful words.** The 68.4% means 78 right out of 114 answers, **after the user has chosen the correct crop**. Another 14 photos got no answer. Over all 128 photos, 60.9% were answered correctly. The model alone, over all 20 classes, scores **56.3%**. With only 114 answers, the true value could be anywhere from about 59% to 76%. So you missed your 70% target, but the test is too small to say by how much.

A gap between lab and field is normal. In one study, models trained only on lab photos fell from about 99% to between 41% and 48% on field photos ([Frontiers in Plant Science](https://www.frontiersin.org/articles/10.3389/fpls.2025.1522985/full)). Better methods reach about 78% on 27 classes ([Electronics](https://www.mdpi.com/2079-9292/14/17/3410)). These tests differ from yours, so do not rank ALIP against them.

**5. The crop model's 99.3% is routine.** Seven earlier systems report 96.0% to 99.2%, though not all on the same data ([Kisan AI, Table 5](https://arxiv.org/html/2605.00133)). In your own test, a larger input error cut accuracy to 79.3%. In the app, soil and rainfall by location have no source. So the model often works on guesses.

## The problem is real, but an app alone rarely fixes it

Farmers do face price crashes. On 31 December 2026, tomatoes were reported at Rs 3 per kg at one market in Kurnool district ([The Hans India](https://thehansindia.com/news/cities/kurnool/tomato-farmers-hit-hard-as-price-crashes-to-rs-3-per-kg-1157783)).

**Information alone was not enough in a strong Indian trial.** It covered 933 farmers in Maharashtra. Phone messages with prices, weather and crop advice had no effect on average on the prices farmers received or on crop losses ([J-PAL](https://www.povertyactionlab.org/print/pdf/node/2457)).

**The best support for ALIP comes from Uganda.** A trading platform called Kudu raised farmer revenue in areas with surplus. But traders did the work: 22% of traders completed a trade, against **only 2% of farmers**. Average trader profit fell by 14%. There was almost no effect on direct trade between markets more than **200 km** apart ([J-PAL](https://povertyactionlab.org/print/pdf/node/1888)).

This teaches three things. Your broker side is more promising than your farmer side. Some brokers may lose from an open market, so they may not want to share information. And ALIP's 500 km limit may be too wide. Kudu traded maize in Uganda, so test these points in India before you rely on them.

**The business record is a warning.** BharatAgri, an Indian advice company that had raised millions of dollars, was reported closed in November 2025. The reported causes were high customer cost and few repeat orders ([Entrackr](https://entrackr.com/exclusive/exclusive-bharatagri-shuts-down-operations-amid-funding-crunch-10646984)). Bijak, a trading platform, lost about Rs 61 crore in FY25† ([Pulse](https://www.pulse.bot/agriculture/news/bijaks-gmv-drop-25-to-rs-551-cr-in-fy25-losses-stand-at-rs-61-cr-e8e78f4c-38ce-4086-9925-cb1940a44c66)).

If ALIP has a future outside college, it is probably small: **one or two crops, a few markets within about 200 km, small brokers, the local language and real prices.** It is not "a platform for all Indian farmers".

## What to say, and not say, in the viva

| Do not claim | Say this instead |
|---|---|
| "ALIP is the first" or "a novel AI" | "The methods are known. Our work is joining them, testing them and reporting the limits." |
| "99% accurate for farmers" | "99.3% on held-out rows of a clean public dataset. Not tested on farms." |
| "68.4% accurate in the field" (alone) | "68.4% of answered photos, with the crop already chosen. The model alone gets 56.3%." |
| "It predicts demand" | "It estimates household use from population and use per person." |
| "It shows live market prices" | "It uses a fixed price set from 29 December 2026." |
| "It increases income" or "reduces waste" | "It is meant to support decisions. We have not measured income or waste." |

Prepare these hard questions. Short, direct answers are best.

**"Bharat-VISTAAR and Plantix exist. Why build this?"**
"They are much stronger for farmer advice. We studied a different step: helping a broker compare places to send a crop. We learned that this part needs real price tests."

**"Why is demand 20% and price 15%?"**
"We chose the weights by hand. In our test, four of the seven factors did not change the best market. That is a weakness." If you finish the price test described below, add its result here.

**"Your demand model learned your own formula. Why use machine learning?"**
"You are right. It adds no knowledge about real demand. The formula alone would be clearer." The best answer is to make this change before the viva.

**"You missed your own 70% target. Why show the leaf tool?"**
"We report the miss. The app gives a possibility, not a diagnosis. It names no chemical and tells the farmer to ask an expert."

**"What happens if I upload a picture of a logo?"**
"It can wrongly give a disease name. The model never saw pictures without leaves." Say this before they try it.

**"If everyone follows your advice, what happens to the price?"**
"The best market fills up and its price falls. Our saturation factor is meant for this, but we have not tested it with real arrivals."

**"Who has used it?"**
Today the honest answer is "no farmer, broker or expert yet". Change this first.

## The plan before deployment

All times are **estimates** for a team of two to four students. They are not based on a review of your code.

### Must do, to call the project complete

| Order | Task | Effort (estimate) |
|---|---|---|
| 1 | **Correct the claims.** Rewrite sections 2.1 and 15.1. Rename "demand" to "estimated household use". Show the date beside every price. | 1–2 days |
| 2 | **Get an expert check.** Ask a Krishi Vigyan Kendra scientist or an agriculture teacher to mark 20 to 30 advice texts as correct, partly correct or unsafe. Fix the unsafe ones and publish the counts. | 1–2 weeks, mostly waiting |
| 3 | **Talk to brokers and farmers.** Ask 10 to 15 brokers how they choose a market now, and if they would share stock and price. Watch some farmers use the app. | 1–2 weeks |
| 4 | **Fix soil and rainfall.** Let farmers type their Soil Health Card values first. Then add sourced district values, for example [IMD rainfall](https://imdpune.gov.in/cmpg/Griddata/Rainfall_25_NetCDF.html)†. If you cannot find a source, remove the automatic values. | 4–7 days |
| 5 | **Check on a real phone.** Test the full journey, the camera and a slow connection. | 1–2 days |

A better leaf model is **not** needed to call ALIP complete. A missed target that you report clearly is acceptable. A hidden one is not.

### Makes it stand out

**First choice: test the market advice on past prices (2–3 weeks, estimate).** This is the most valuable step in the whole plan. Take tomato, onion and potato in a few states. Use at least three past years, and keep the last year only for the final test. For each week, ask: would ALIP's first choice have earned more than selling at home, after transport and spoilage?

Compare ALIP with simple rules: the nearest market, the highest price, and **the highest price minus transport**. The last one is the hard test. If ALIP cannot beat it, use the simple rule and say so.

A similar study tested onion price forecasts for 84 markets, so work at this scale is possible ([Smart Kanda](https://zenodo.org/records/19853878)). CEDA at Ashoka University offers market data through a free key ([CEDA](https://api.ceda.ashoka.edu.in/)). Spend the first half day checking that it has the crops, years and quantities you need. We could not confirm the quantities.

| Next choices | Effort (estimate) |
|---|---|
| **Road distances.** Save one table from openrouteservice, then report how much the ranking changes. | 1–2 days |
| **Telugu and Hindi screens.** Start with the farmer pages. Native speakers must check every text. | 1 week |
| **Indian leaf photos.** First test the present model, unchanged, on [15,519 potato photos from Uttar Pradesh](https://data.mendeley.com/datasets/3j4nfkvp2n/1). Retrain only after that. | 1–2 weeks |
| **A measured user test.** At least 12 people, 4 or 5 tasks, and a standard usability score. If classmates take part, call them classmates. | 1–2 weeks |

If you have only four weeks, do the five must-do tasks and the price test. Start the expert and broker contacts on day one, because other people will be slow to reply.

### Skip for now

Skip new modules, a bigger chatbot, IoT, blockchain, payments and a native mobile app. Do not spend time raising the 99.3% crop score. Do not tune the demand model, because its target is not real.

## Conclusion

You do not need a new idea to have an excellent project. You need one question that you answer with proof. "We built seven modules" is easy to forget. **"We checked our market advice against three years of real prices, and here is where it failed"** is not.

The price test can also change this verdict. If ALIP beats the simple rule, you have the start of a small student paper. If it does not, you have an honest finding and a simpler product. Either result is worth more than an eighth module.
