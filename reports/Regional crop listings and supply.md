# Judge each crop by its region

Crop supply in India varies too much by region for one national rule per crop, so ALIP should judge every listing and supply figure by **crop, state and month together**. The top three states grow about 35% of the country's rice but 91% of its soybean. On late-December 2026 price pages, wheat, maize, cotton, groundnut and soybean prices differed between states by about 1.2 to 1.4 times, while tomato, onion, potato and banana differed by 3 to 5 times. Units differ too: a "bag" of paddy is 40 kg in one place and 75 kg in another. No single open source covers everything. data.gov.in gives daily prices without quantities, CEDA at Ashoka University gives prices and quantities but runs months late, and we confirmed no open interface for eNAM, Agmarknet 2.0 or the state market boards. ALIP should therefore store everything in kilograms and rupees per quintal, warn rather than block, date and label every figure, and say "not enough data" when that is the truth. The most urgent fix is in ALIP's own code: it reports "oversupply" of rice above 750 kg, which is less than one small farmer's normal season.

## How to read the evidence

Each important claim has a tag, because the sources are not equally strong.

| Tag | Meaning |
|---|---|
| **[Read]** | The researchers opened the page or document. It may still be a secondary source, and the text says so where that matters. |
| **[Extract]** | Seen only in a search-result extract. Check it before putting it in code. |
| **[Private]** | Read on a private site that says it republishes Agmarknet data. Not checked against Agmarknet. |
| **[Judgement]** | Our own suggestion or reasoning. **Not an official standard.** |
| **[Code]** | Seen in ALIP's backend files while writing this report. The frontend was not reviewed. |

One quintal is 100 kg. One lakh is 100,000. MSP is the government's minimum support price. FAQ means "fair average quality", the standard for government buying. Modal price is the price at which most trade happened.

## Three states can grow nearly everything, or only a third

Production is concentrated, but the amount of concentration depends on the crop. The shares below are for 2023-24 and come from the [Economic Survey](https://indiabudget.gov.in/budget2024-25/economicsurvey/doc/stat/tab118.pdf) **[Read]**.

| Crop | Leading states (share of India) | Top-three share |
|---|---|---|
| Rice | Telangana 12.2%, Uttar Pradesh 11.5%, West Bengal 11.1% | 34.7% |
| Maize | Karnataka 15.4%, Bihar 12.9%, Madhya Pradesh 12.1% | 40.5% |
| Wheat | Uttar Pradesh 31.4%, Madhya Pradesh 18.8%, Punjab 15.8% | 66.0% |
| Cotton | Gujarat 27.9%, Maharashtra 24.7%, Telangana 15.6% | 68.2% |
| Groundnut | Gujarat 45.1%, Rajasthan 19.6%, Madhya Pradesh 9.6% | 74.3% |
| Sugarcane | Uttar Pradesh 46.5%, Maharashtra 25.3%, Karnataka 9.5% | 81.2% |
| Soybean | Madhya Pradesh 41.9%, Maharashtra 40.1%, Rajasthan 9.0% | 91.0% |

For the other four crops the figures come from different years, so do not rank them against the table above. Uttar Pradesh (34.8%), West Bengal (23.5%) and Bihar (12.6%) led **potato** in 2024-25 ([PotatoPro](https://www.potatopro.com/node/179862)) **[Read]**. Andhra Pradesh (16.2%), Madhya Pradesh (13.0%) and Karnataka (9.2%) led **tomato** in 2018-19, the latest full state table we could open ([NHB](https://www.nhb.gov.in/statistics/Reports/Tomato-for-October-2019.pdf)) **[Read]**. Maharashtra leads **onion**, with 86 lakh tonnes of a national 242 in 2023-24 ([Lok Sabha annexure](https://static.pib.gov.in/WriteReadData/specificdocs/documents/2024/aug/doc202487368901.pdf)) **[Read]**. The top five **banana** states in 2022-23 were Andhra Pradesh, Maharashtra, Karnataka, Tamil Nadu and Uttar Pradesh ([Indusfood](https://indusfood.co.in/?p=1962)) **[Extract, trade source]**.

**These rankings change.** Uttar Pradesh passed Telangana in rice in 2024-25 ([Telangana Today, citing RBI](https://telanganatoday.com/how-did-telangana-become-second-largest-rice-producer)) **[Read]**. Andhra Pradesh cotton fell by half in one year, from 1,541 to 737 thousand bales ([Rajya Sabha annexure](https://static.pib.gov.in/WriteReadData/specificdocs/documents/2024/dec/doc2024126465501.pdf)) **[Read]**. Store the year beside every production figure.

### An empty list is sometimes normal

Some crop and state pairs barely exist. Telangana grew about 17 thousand tonnes of potato in 2025-26, against 22,770 thousand in Uttar Pradesh ([Dataful](https://dataful.in/datasets/21301/)) **[Read]**. Delhi grew no onion in the parliamentary table. A zero listing count in such places is not a farming shortage.

Local need matters as well. For onion, we divided three-year average production by household use, both from the [Lok Sabha annexure](https://static.pib.gov.in/WriteReadData/specificdocs/documents/2024/aug/doc202487368901.pdf). Maharashtra grows about **6.7 times** what its households use, Andhra Pradesh about 1.0 times, Telangana 0.4 and Uttar Pradesh 0.2. The true surplus is smaller, because household use leaves out hotels, processing, exports and losses. Diets differ just as sharply: rural Telangana eats 9.3 kg of rice per person per month and rural Rajasthan 0.3 kg ([NSS 2022-23](https://mospi.gov.in/sites/default/files/publication_reports/Report_591_HCES_2022-23New.pdf)) **[Read]**.

### The same crop peaks in different months

An RBI paper gives harvest months by state for tomato, onion and potato ([RBI working paper](https://rbi.org.in/Scripts/PublicationsView.aspx?id=22723)) **[Read]**. This is the strongest season data we have.

| Crop | Harvest months by state |
|---|---|
| Tomato | Andhra Pradesh all year; Karnataka Jul–Dec and Mar–May; Maharashtra Aug–Dec and Mar–May; Madhya Pradesh Oct–Mar; Gujarat Nov–May |
| Onion | Maharashtra Oct–Dec, Jan–Mar and Mar–May; Karnataka Sep–Nov and Mar–May; Madhya Pradesh Mar–Apr; Gujarat Jan–Feb and Mar–May; Rajasthan Nov–Dec and Mar–May |
| Potato | Uttar Pradesh, West Bengal, Bihar and Madhya Pradesh Dec–Mar; Punjab Nov–Feb; Gujarat Jan–Mar; Karnataka Sep–Oct |

Storage stretches supply past harvest. About 65% of Maharashtra's rabi (winter-sown) onion is stored and sold from July to December, according to the same paper.

Field-crop seasons are less certain. The table below is a starting calendar, not a finished one.

| Crop | Working peak months | Strength of evidence |
|---|---|---|
| Rice | Telangana Nov–Dec and Apr–May; Andhra Pradesh Nov–Dec and May–Jun; Punjab Oct to mid-Nov | Partly sourced |
| Rice | West Bengal, Uttar Pradesh, Bihar, Chhattisgarh Nov–Jan | **Assumed** |
| Wheat | Madhya Pradesh, Gujarat, Maharashtra Mar–Apr; northern states Apr–May | Partly sourced |
| Maize | Karnataka, Madhya Pradesh, Maharashtra Oct–Dec; Bihar, and the rabi crop in Telangana and Andhra Pradesh, Mar–May | **Assumed**, inside sourced national windows |
| Groundnut | Gujarat, Rajasthan Oct–Dec | Partly sourced |
| Cotton | Oct–Feb | **Assumed** |
| Soybean | Late Sep–Nov | **Assumed** |
| Sugarcane | Nov–Apr | Partly sourced |
| Banana | All year | **Assumed** |

The official calendar that could settle the assumed rows is the [DES harvest calendar](https://desagri.gov.in/wp-content/uploads/2021/04/Appendix2.pdf), seen only as an **[Extract]** because the site's security certificate had expired.

## A bag, a grade and a price mean different things in each place

### Units: always ask how many kilograms

The quintal is the common price unit, but containers are not standard.

| Container | Place | Weight | Evidence |
|---|---|---|---|
| Paddy bag | Andhra Pradesh | 75 kg | [Hans India](https://www.thehansindia.com/andhra-pradesh/farmers-forced-to-sell-paddy-below-msp-amid-procurement-delays-1071966) **[Extract]** |
| Paddy bag | Telangana | 40 kg (2020) | [Newsclick](https://www.newsclick.in/Lockdown-telangana-farmers-allege-irregularities-paddy-procurement-centres) **[Extract]** |
| Paddy bag | Tamil Nadu | 40 kg or 75 kg, depending on the department | [Prokerala](https://www.prokerala.com/news/articles/a1672502.html) **[Read]** |
| Tomato crate | Kolar, Karnataka | 15 kg | [FreshPlaza](https://www.freshplaza.com/europe/article/9867829/kolar-tomato-market-faces-space-constraints-during-peak-season/) **[Read]** |
| Tomato crate | Nashik area, Maharashtra | 20 kg | [The Hindu via inkl](https://www.inkl.com/news/tomato-prices-crash-65-in-a-week-as-drought-hit-nashik-farmers-face-a-double-blow) **[Extract]** |
| Tomato crate | Madanapalle, Andhra Pradesh | 25 kg | [Deccan Chronicle](https://www.deccanchronicle.com/southern-states/andhra-pradesh/tomato-prices-soar-to-rs-80-per-kg-in-madanapalle-market-899496) **[Extract]** |

We found no usable bag weights for wheat, soybean or groundnut, or for Punjab, Uttar Pradesh, Bihar, Chhattisgarh and Madhya Pradesh. Leave those blank instead of guessing.

### Grades: three official scales, none covering all 11 crops

eNAM sorts produce into Ranges I to III. Government buying uses FAQ limits. AGMARK has its own grades. They disagree: government buying caps **paddy moisture at 17%** ([2026-27 specification](https://www.foododisha.in/Download/uniform-specification-of-paddy-rice-and-coarse-grains.pdf)), while eNAM's Range III allows **20%** ([eNAM paddy sheet](https://wdra.gov.in/documents/d/wdra/paddy_enam)) **[both Read]**. "Grade A" paddy is not a quality award either. It means the grain's length is at least 2.5 times its breadth, as the same 2026-27 specification states.

Limits also move by state and season. The wheat limit for shrivelled and broken grain was relaxed from 6% to 15% for Punjab and Chandigarh in April 2026 ([GKToday](https://www.gktoday.in/centre-relaxes-wheat-procurement-specifications-for-punjab-and-chandigarh-for-rms-2026-27/)) **[Extract]**. On eNAM an assayer (a market quality tester) fills in the variety and uploads the photo ([eNAM onion sheet](https://wdra.gov.in/documents/d/wdra/onion_enam)) **[Read]**. A grade typed by a farmer in ALIP must therefore be shown as **"farmer-stated"**.

### Prices: grains sit close together, vegetables do not

The table shows the lowest and highest state modal prices in rupees per quintal, from pages dated 29 December 2026. All state prices are **[Private]**, from KhetiSetu. We left out states where only one or two markets reported. The "times" column is our arithmetic.

| Crop | Lowest state | Highest state | Times | Official reference price |
|---|---|---|---|---|
| [Paddy](https://khetisetu.com/mandi-bhav/paddy-common) | Chhattisgarh 2,437 | Rajasthan 4,200 | 1.7 | MSP 2,441 (common) |
| [Wheat](https://khetisetu.com/mandi-bhav/wheat) | Chhattisgarh 2,530 | Karnataka 3,518 | 1.4 | MSP 2,585 |
| [Maize](https://khetisetu.com/mandi-bhav/maize) | Chhattisgarh 2,450 | Tamil Nadu 3,125 | 1.3 | MSP 2,410 |
| [Cotton](https://khetisetu.com/mandi-bhav/cotton) | Andhra Pradesh 8,500 | Uttar Pradesh 10,500 | 1.2 | MSP 8,267 medium, 8,667 long staple |
| [Groundnut](https://khetisetu.com/mandi-bhav/groundnut) | Maharashtra 6,500 | Uttar Pradesh 7,929 | 1.2 | MSP 7,517 |
| [Soybean](https://khetisetu.com/mandi-bhav/soyabean) | Chhattisgarh 6,500 | Tamil Nadu 8,750 | 1.3 | MSP 5,708 |
| [Tomato](https://khetisetu.com/mandi-bhav/tomato) | Madhya Pradesh 800 | Kerala 3,500 | 4.4 | none found |
| [Onion](https://khetisetu.com/mandi-bhav/onion) | Madhya Pradesh 1,400 | Kerala 4,750 | 3.4 | none found |
| [Potato](https://khetisetu.com/mandi-bhav/potato) | Uttar Pradesh 700 | Tamil Nadu 3,750 | 5.4 | none found |
| [Banana](https://khetisetu.com/mandi-bhav/banana) | Maharashtra 1,400 | Kerala and Tamil Nadu 5,500 | 3.9 | none found |

The kharif (monsoon crop) MSPs come from a [copy of the government release](https://agritech.tnau.ac.in/ta/agri_info/pdf/MSP%20Kharif%202026-27%20Press%20Note.pdf) and the wheat MSP from a [PIB explainer](https://static.pib.gov.in/WriteReadData/specificdocs/documents/2026/aug/doc2026821965701.pdf) **[both Read]**. A higher wheat MSP of 2,610 applies to the crop marketed from about April 2027 ([DD News](https://ddnews.gov.in/en/cabinet-approves-msp-hike-for-all-rabi-crops-for-2027-28-marketing-season/)) **[Read]**.

Three cautions apply. The high paddy prices probably include basmati or fine varieties, which is one reason to record variety **[Judgement]**. "Average price" also depends on the method: one private site gave tomato as 1,800 all-India and [another](https://gainbyarcus.com/data/mandi-prices) gave 1,177, a day apart **[Private]**. And vegetable prices move quickly. At Lasalgaon, daily onion arrivals rose from 4,202 to 22,465 quintals in under three weeks, and the average red onion price fell 38% ([Free Press Journal](https://www.freepressjournal.in/pune/nashik-onion-arrivals-rise-over-fivefold-at-lasalgaon-prices-drop-sharply)) **[Read]**.

### Sugarcane is a special case

The law allows government to reserve a cane area for one mill and bind growers to supply it ([Sugarcane (Control) Order, clause 6](https://www.thc.nic.in/Central%20Governmental%20Ordinances/Sugarcane%20%28Control%29%20Order,%201966.pdf)) **[Read]**. The national fair price for 2026-27 is **Rs 365 per quintal** at 10.25% sugar recovery, with a floor of Rs 338.30 ([DD News](https://ddnews.gov.in/en/cabinet-approves-%e2%82%b9365-qtl-frp-for-sugarcane-for-2026-27-season/)) **[Read]**. Some states set higher prices, such as Rs 430 for general varieties in Uttar Pradesh ([ChiniMandi](https://www.chinimandi.com/up-fixes-cane-sap-at-rs-450-per-quintal-for-early-varieties-for-2026-27-season/)) **[Extract]**. We did not check which districts are reserved today, so ALIP should show a notice and never call a listing legal or illegal.

## No single source gives prices, quantities and open access

| Source | What it offers | What limits it | Use in ALIP [Judgement] |
|---|---|---|---|
| **data.gov.in** daily prices | Min, max and modal price by state, district, market, commodity, variety and grade ([tool documentation](https://apify.com/themineworks/india-data-gov-scraper.md)) **[Read, third party]** | **No quantity column.** Current day only, and often unavailable ([developer project](https://github.com/Krishna-Baldwa/agmarket-mcp)) **[Read, third party]** | Today's reference price, saved daily |
| **CEDA, Ashoka University** | Prices and quantities from over 2,700 mandis since 2000 ([portal](https://ceda.ashoka.edu.in/data-portal/)) **[Extract]**; interface with a key sent after an email code ([API page](https://api.ceda.ashoka.edu.in/)) **[Read]** | Lags by a few months **[Read, third party]**; non-commercial use with credit and logo ([terms](https://ceda.ashoka.edu.in/api-terms-conditions/)) **[Extract]** | Normal arrivals and seasons |
| **Agmarknet 2.0** | The root source: daily prices and arrivals ([Arthapedia](https://ies.gov.in/arthapedia/concept/agricultural-marketing-information-network-agmarknet)) **[Extract]** | No documented public interface or reuse terms found | Manual checks |
| **eNAM** | Quality sheets and a [commodity list](https://enam.gov.in/commodity/commodity-quality) **[Read]** | The [trade page](https://enam.gov.in/web/dashboard/trade-data) showed no export, interface or open licence **[Read]** | Model for workflow and grades |
| **DES** (government crop statistics) | Harvest calendar and state "normal" production **[Extract]** | Site certificate expired, so nothing was opened | Manual download for the season table |
| **NHB, RBI, Dataful** | Horticulture reports and state production tables | Some tables old, some previews partial, reuse terms unchecked | Dated reference tables |

Access to data.gov.in is shaky. One tool maker reports refusals since September 2026, and says the old address stopped working on 30 September before a new one worked on 11 October ([Apify](https://apify.com/themineworks/india-data-gov-scraper.md)) **[Read, one third-party source]**. An extract of the official page even says no API exists for this dataset ([data.gov.in](https://data.gov.in/resource/current-daily-price-various-commodities-various-markets-mandi)) **[Extract]**. That conflict is unresolved, and a person should check the page in a browser.

### State sources add little for a student project

| State | What we found |
|---|---|
| Maharashtra | The marketing board says its prices are updated daily ([MSAMB](https://fpc.msamb.com)) **[Extract]** |
| Telangana | A marketing department site with an online information system ([india.gov.in](https://www.india.gov.in/website-agricultural-marketing-department-telangana)) **[Extract]** |
| Karnataka | An auction platform exists ([Wikipedia](https://en.wikipedia.org/wiki/Rashtriya_e_Market_Service)) **[Read, secondary]**; no official open price feed found |
| Andhra Pradesh | Not searched for a price feed |
| Tamil Nadu, Bihar | Missing from Agmarknet arrivals in a 2019 report ([NHB](https://www.nhb.gov.in/statistics/Reports/Tomato-for-October-2019.pdf)) **[Read]**; current status unknown |
| ALIP's other nine states | No state portal research was done |

The Tamil Nadu and Bihar gap could affect four ALIP places: Chennai, Coimbatore, Madurai and Patna.

### Names need a translation table

ALIP's 51 places are a mix of cities and districts, across 15 states including Delhi, and 25 of them are in Telangana and Andhra Pradesh **[Code]**. Market data uses districts and markets. Lasalgaon, for example, is a market inside Nashik district. Boundaries also move: Andhra Pradesh has had 28 districts since 31 December 2025 ([ThePrint](https://theprint.in/india/andhra-govt-forms-two-new-districts-total-rises-to-28/2815380)) **[Extract]**, while CEDA uses 2011 districts ([CEDA notes](https://agmarknet.ceda.ashoka.edu.in/README.html)) **[Extract]**. The government's [Local Government Directory](https://lgdirectory.gov.in/downloadDirectory.do) provides official codes, but a person must download it because the page has a CAPTCHA **[Read]**.

## ALIP's fixed limits would raise false alarms

### One farmer can trigger an "oversupply" today

ALIP uses one national threshold per crop and reports oversupply at 1.5 times that number (`backend/services/demand_analysis.py`) **[Code]**. A small farm's normal season breaks it.

| Crop | ALIP alarm level | Average season's output, one small farmer | Result |
|---|---|---|---|
| Rice | above 750 kg | 2,280 kg of paddy (Telangana) | Three times the alarm level |
| Maize | above 600 kg | 1,510 kg (Telangana) | False oversupply |
| Cotton | above 450 kg | 1,190 kg (Telangana) | False oversupply |
| Sugarcane | above 1,200 kg | 106,800 kg (Maharashtra) | 89 times the alarm level |

The farmer figures come from an [ICAR-NAARM survey](https://naarm.org.in/wp-content/uploads/2021/07/2020_eNAM_Report.pdf) **[Read]**. Its samples were small (9 to 84 farmers per group), and farmers sell in several instalments, so one listing is often smaller. The conclusion still holds: the alarm levels are far too low for a district.

Five more code points matter **[Code]**:

- **Empty places look hungry.** A region with no listings counts as "undersupplied", so ALIP can suggest sending produce there only because nobody has listed yet.
- **Place names split.** Listings save the typed place name without using the alias table, so "Bengaluru" and "Bangalore" become two separate supplies.
- **History can be polluted.** The analysis page saves whatever supply number the broker types as if it were recorded supply.
- **Listings lack an owner.** The saved record holds a typed farmer name but no account ID, and quantity and price have no minimum check.
- **Seasons ignore place.** The season table is arranged by crop and season, not by state.

### Official triggers use price, not quantity

We found no official rule that says "arrivals above X% mean a glut". Under the Market Intervention Scheme, the trigger is a price at least **10% below the previous normal season** ([PIB explainer](https://static.pib.gov.in/WriteReadData/specificdocs/documents/2026/aug/doc2026821965701.pdf)) **[Read]**. Operation Greens used a price below the three-year harvest average, or more than 15% below last year ([IndiaFilings](https://www.indiafilings.com/learn/operation-greens-top-to-total)) **[Read, secondary]**; we did not confirm that it still runs. For quantity, the National Horticulture Board compares each month with last month, the same month last year and the **five-year average for that month** ([NHB](https://www.nhb.gov.in/statistics/Reports/Tomato-for-October-2019.pdf)) **[Read]**.

That practice suggests this rule for ALIP **[Judgement]**. Compare supply with the median for the same crop, place and month over three to five years. Call it "lower than usual" under 0.7 times, "usual" from 0.7 to 1.3, and "higher than usual" above 1.3. Use the word "glut" only when price has also fallen. The 0.7 and 1.3 cut-offs are assumptions to be tuned on real data.

Two traps remain. **Market arrivals are not production**: Delhi grew no onion but received 37,149 tonnes in May 2019 ([NHB](https://www.nhb.gov.in/statistics/Reports/Monthly%20Report%20on%20Onion%20for%20May,%202020.pdf)) **[Read]**. And **ALIP listings are neither**. They show who uses the app, so early growth in listings will mostly reflect new users.

### Listing checks should warn far more often than they block

The limits below are **[Judgement]**, based on December 2026 prices. They are not official and need regular review. Prices are in rupees per quintal.

| Crop, as shown on the form | Reject below / above (likely typing error) | Moisture note above |
|---|---|---|
| Paddy (unmilled) | 1,000 / 7,000 | 17% |
| Wheat | 1,500 / 6,500 | 12% |
| Maize | 1,000 / 4,500 | 14% |
| Kapas (raw cotton) | 4,000 / 16,000 | 12% |
| Groundnut (in pods) | 2,500 / 15,000 | no confirmed figure |
| Soybean | 3,000 / 12,500 | 12% |
| Sugarcane | 250 / 600 | hide field |
| Tomato | 100 / 12,000 | hide field |
| Onion | 75 / 19,500 | hide field |
| Potato | 100 / 8,000 | hide field |
| Banana | 200 / 16,000 | hide field |

Inside those limits, compare with the nearest recent modal price: district first, then state, then all-India. Warn outside about 0.5 to 2 times for vegetables and banana, and 0.7 to 1.4 times for the rest. Skip the comparison if the price is older than about 7 days for vegetables or 30 days for grains. MSP is a government buying price and not a legal minimum for private sales, so a price below it deserves a note and not a block.

For the sale process, eNAM offers a good model: the farmer accepts or rejects the winning bid, and weighing comes **after** acceptance ([ICAR-NAARM](https://naarm.org.in/wp-content/uploads/2021/07/2020_eNAM_Report.pdf)) **[Read]**. ALIP should keep expected and final quantity separate, and let only the farmer mark a listing reserved or sold. "Reserved" and "expired" are our design ideas. We found no platform that documents them.

## What we still do not know

| Gap | Effect on ALIP |
|---|---|
| No live data call was made; official data.gov.in limits and exact place spellings are unverified | Build the alias list from the first real download |
| State prices were not checked against Agmarknet | Do not present them as official |
| No month-by-month arrivals by state for all 11 crops | "Usual supply" cannot be calculated yet |
| Several field-crop seasons and the banana season are assumed | Mark them as assumed in the data file |
| Full 2024-25 and 2025-26 state tables were not obtained for rice, wheat, maize and groundnut | Production classes rest on older data |
| Little or no sourced market evidence for Hyderabad, Vijayawada, Nagpur and Pune city | Use state-level information there |
| No eNAM quality numbers for cotton, groundnut, potato, tomato, banana or sugarcane | Do not invent grade limits |
| No average size for a single sale | Quantity limits are judgement |
| Reuse terms unchecked for Agmarknet, RBI and Dataful | Check before copying tables into the app |

One statement in the research notes should not be reused. They suggest Madhya Pradesh's low June tomato arrivals show that much of its crop bypasses reporting markets. June falls outside that state's October–March harvest, so the season alone could explain the low figure.

## Conclusion

The hard part of this module is honesty, not arithmetic. ALIP can measure its own listings exactly, estimate normal seasons roughly, and know true regional supply hardly at all. If the screens keep those three things apart, the module is useful from the first day and improves as data is saved.

This also changes the order of work. A better prediction model will not help while the thresholds, place names and saved history are unreliable. Fix the inputs first, and start saving daily prices early, because the open daily feed was described as covering only the current day.

## Design recommendations, in priority order

All of these are **[Judgement]**, based on the evidence above.

**Do first: correctness**

1. **Remove the fixed national thresholds** as the source of oversupply and undersupply alerts. Until there is history, show "not enough data" with the harvest calendar.
2. **Never treat zero listings as a shortage.** Label totals "listings on ALIP", not "regional supply".
3. **Standardise names when saving.** Pass every place through the alias table, reject unknown places, and use one crop name each for paddy, kapas and groundnut in pods.
4. **Store kilograms and rupees per quintal.** Let farmers enter kg, quintal or tonne. Allow bags or crates only with a "kg per bag" value, and show the converted total before saving.
5. **Link each listing to the farmer's account**, require positive quantity and price, and let only that farmer change its status.
6. **Stop saving typed "what if" numbers as supply history.** Record daily totals from real listings.

**Do next: regional sense**

7. **Add one reference table by crop, state and month** holding production class, peak months, source, year and a "sourced or assumed" flag.
8. **Add price checks that warn by state** and block only likely typing errors. Always show the comparison price's date, place and source.
9. **Extend the listing form** with variety, farmer-stated grade, optional moisture for grains, oilseeds and cotton, harvest date, and expected versus final quantity.
10. **Give sugarcane its own notice** about mill areas and the fair price, and leave it out of supply alerts.

**Do later: live data**

11. **Fetch data.gov.in once a day on the server**, store it, and serve users from the stored copy. Keep the key and address in settings, credit the source, and treat a missing market as "no report".
12. **Use CEDA for three-to-five-year normals**, after confirming its terms. Then switch on the 0.7 and 1.3 bands and confirm any "glut" with price.
13. **Keep at least three years of daily totals.** The current clean-up function defaults to 90 days, which is too short to compare the same month across years.
