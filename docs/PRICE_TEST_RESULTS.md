# Price test: final results

**Answer: ALIP's present ranking earned less than the simple rule "most money left after all costs", in every period and in every check.** The average difference in 2023–2024 is Rs 39.8 per 100 kg (95% range 29.7 to 50.2).

The rules are in [PRICE_TEST_PLAN.md](PRICE_TEST_PLAN.md). Onions, 13 ALIP regions, one market each, a load of 10 tonnes. All values are Rs per 100 kg after all costs.

**What followed:** on 31 December 2026 the app's market page changed to the rule that won. "ALIP's present ranking" below means the ranking before that change. It is kept in `backend/ml/seven_factors.py`.

## Read this first: a fault was corrected after the final years were opened

The first final run showed that a part of the cleaning did not work. The check for impossible prices compared many prices with the median of another onion series. The code was corrected, a test for the fault was added, and both periods were run again.

No rule and no value was changed. The answer is the same in both runs:

| ALIP's ranking minus the simple rule | First run, with the fault | Corrected run |
|---|---:|---:|
| 2014–2018 | −48.8 | −56.1 |
| 2019 | −38.5 | −45.2 |
| 2020–2022 | −51.4 | −47.1 |
| **2023–2024** | **−38.7** (−49.8 to −28.5) | **−39.8** (−50.2 to −29.7) |

Strictly speaking, only the first final run was made on unseen data. Its results are kept in [price_test_final.json](../backend/evaluation/price_test_final.json). All numbers below are from the corrected run, [price_test_final_corrected.json](../backend/evaluation/price_test_final_corrected.json).

## 2023–2024

6,953 of 7,767 cases, in which every rule had a sale price.

| Rule | Money left | More than selling at home |
|---|---:|---:|
| Sell at home | 2,035 | – |
| ALIP's full plan (splits the load) | 2,172 | +137 |
| Best market of 2014–2018 | 2,212 | +178 |
| **ALIP's present ranking** | **2,238** | **+204** |
| Highest last price | 2,257 | +223 |
| Last price minus the truck | 2,272 | +237 |
| **Money left after all costs** | **2,275** | **+240** |
| Best choice if the future were known | 2,321 | +287 |

## How sure is this?

| Check, 2023–2024 | ALIP minus the simple rule | 95% range |
|---|---:|---|
| Other cost values and loads (16 checks) | −26.4 to −51.5 | always below zero |
| Failed trips counted | −34.7 | −48.1 to −20.8 |
| Same quality everywhere | −28.9 | −38.8 to −20.8 |
| Without old prices | −32.9 | −42.8 to −23.6 |
| Without Bangalore and Mysore (added after the first 2019 run) | −29.2 | −38.0 to −20.9 |
| Only large markets (added after the first 2019 run) | −6.3 | −9.8 to −3.0 |
| Only large markets, same quality (added after the first 2019 run) | −10.1 | −15.6 to −5.7 |

- **The direction is sure within this data, the size is not.** With large markets only, the difference is about Rs 6 to 10. In small markets a load of 10 tonnes would lower the price, and the test does not count that.
- **Both rules choose the same place in 77% of the cases.** The largest average losses are for loads from Bhopal, Aurangabad, Bangalore and Mysore.
- **Subtracting the truck does nearly all the work.** The other costs add only 3.2 (0.8 to 5.9).
- **Splitting the load by estimated need cost money:** −109.1 (−126.5 to −92.8) against the simple rule.
- **A forecast can add little.** Even perfect knowledge of the future adds only 45.3 to the simple rule. By the plan's stop rule, no forecasting model is built.

## What this does not show

- The gains over selling at home are **not** real profits. The usual price of a market is not what one seller gets. Quality, bargaining, credit and refusal are missing. With permanent price differences removed, the simple rule's gain over selling at home falls from 265 to 109 (all cases in which both have a price).
- Truck costs are present values, used with old prices. Several other costs are assumptions.
- Reliability, storage and weather had the same value everywhere. The test judges the ranking on an empty platform, not with real users.
- Onions only. Nothing is known about other crops.

## What may be said

> "We tested our own seven-weight ranking on eleven years of onion prices. A simpler rule, the most money left after all costs, earned more in every period, also in the final years that we had kept closed. The difference is small in large markets. We found and corrected a fault in our cleaning code after opening those years; the answer did not change."

## Repeating it

`python scripts/run_price_test.py` repeats the years up to 2019. The final run is locked, because its result files exist. The code is checked by `tests/test_price_test.py`. The cleaning of the regions' markets was also calculated a second time with separate, slower code, and so were the rules "sell at home" and "money left after all costs" for 2023–2024. Both gave the same result in every case.
