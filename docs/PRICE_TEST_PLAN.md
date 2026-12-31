# Price test: plan written before the first run

**Written on 31 December 2026, before any result was seen.** Only the completeness of the data was known. Later changes go into the list at the end, with a reason.

## Question

If a broker had followed ALIP's market ranking for onions, would they have earned more than with a simple rule?

- **Main comparison:** ALIP's present score (F) against "highest money left after all costs" (E).
- **Measure:** average difference in Rs per 100 kg on the same days, with a 95% range.

## Data

Onion prices by market and day, 2014–2024: [Mendeley Data ds9jmxp9zy, version 1](https://data.mendeley.com/datasets/ds9jmxp9zy/1), CC BY 4.0. The file is not in Git. Its checksum is tested before each run.

| Period | Use |
|---|---|
| 2014–2018 | Training: choosing markets, and rule B |
| 2019 | First results, and choosing settings |
| 2020–2022 | Reported separately, because of the lockdowns |
| **2023–2024** | **Final test. Opened once, after everything is fixed** |

2023 is included because the markets of Madhya Pradesh stop before 2024.

## Cleaning

1. Remove prices of zero or less, and rows where the usual price is outside the day's range.
2. Remove a price that is more than 5 times, or less than one fifth of, the median of the 28 days **before** it (if there are at least 5 reports).
3. Per market, use only the variety and grade with the most days in 2014–2018.
4. Never fill in a missing price.

## Markets

ALIP's real scoring code runs in the test, so each market must belong to an ALIP region. A region takes part if one of its markets has:

- a valid price in at least 75% of the weeks of 2014–2018, and in 75% of the weeks of 2019, and
- a median arrival of at least 10 tonnes a day in 2014–2018.

If several markets qualify, the one with the largest arrivals is used.

## One case

A broker in a home region has 10 tonnes of onion on day *t*. They know prices up to day *t − 1*, not older than 7 days. They sell at home, or send the whole load to one region within 500 km (straight line, ALIP's rule).

- **Trip:** road distance = straight line × 1.3. One day for each 400 km, at least one day.
- **Sale:** at the real price of the arrival day. If there is none, the next price within 2 days counts.
- **No price even then:** the case is left out of the main result. A second result counts the trip as failed: the load earns the home price, and the truck is still paid.

## Costs

`money left = weight that arrives × price × (1 − commission and fee) − truck − extra handling`

| Value | Main | Also tested |
|---|---|---|
| Commission and market fee | 7% | 1%, 5%, 9% |
| Truck | ALIP's rates, cheapest type, one way | × 0.5, 0.75, 1.25, 1.5 and 2 (2 = empty return trip) |
| Extra handling, only if sent | Rs 30 per 100 kg | 9 and 100 |
| Weight lost at the market | 1.96% | 0.98%, 3.92% |
| Weight lost on the road | 1% a day | 0.5%, 2% |
| Weight lost while waiting for a sale | 1% a day | – |
| Load | 10 tonnes | 2 and 25 tonnes |

The road loss, waiting loss, handling and the factor 1.3 are assumptions. Truck rates are ALIP's present ones and are not adjusted to old prices.

## Rules

| Rule | Decision |
|---|---|
| A | Sell at home |
| B | The market with the best average result in 2014–2018 |
| C | Highest last price |
| D | Highest last price minus the truck |
| **E** | **Highest money left after all costs, using the last prices** |
| **F** | **ALIP's present ranking: the first region in its order that earns something by its own formula, otherwise home** |
| F2 | ALIP's full plan: it splits the load by estimated need, and the rest is sold at home |
| H | The best choice if the future were known. Only an upper limit |

For F, reliability, storage and weather get the same value everywhere, and no other listings exist, because no past values are available.

## Result

- The 95% range comes from a block bootstrap: 2,000 draws of blocks of 14 days. Blocks of 7 and 28 days are a check. All regions of a day stay together.
- **F wins** if the whole range of F − E is above zero. **E wins** if it is below zero. Otherwise the result is **unclear**.
- **Quality check:** markets sell different onions. In a second run, each market's price is divided by its own average level in 2014–2018. Permanent differences between markets then disappear.
- **Old price check:** a third run removes prices that were already equal 5 times in a row.

## Changes after this plan

The years after 2019 were still unopened when the first two changes were made. **The third was made after the final years had been opened.**

| Date | Change | Reason |
|---|---|---|
| 31 December 2026 | Check added: only markets with at least 100 tonnes on a usual day, also with the quality check | Seen in the first run: some gains came from sending 10 tonnes to a market that receives about 13 tonnes a day. That would lower the price, and the test does not count it |
| 31 December 2026 | Check added: without Bangalore and Mysore as home regions | Most of the difference in 2019 came from these two |
| 31 December 2026, **after the first final run** | Fault corrected in cleaning step 2. The code compared many prices with the median of another onion series; only 362,101 of 466,905 rows up to 2019 had the right one. Both periods were run again, once | The code did not do what this plan says. It was noticed because the variety chosen for Bangalore changed when later years were loaded. The results of the faulty runs are kept in `price_test_2019_first_run.json` and `price_test_final.json` |

The main comparison, the rules and all values did not change.
