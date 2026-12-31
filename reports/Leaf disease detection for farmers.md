# Name possible diseases, never certain ones

ALIP should answer with a **possible** disease, say how often such answers were right on field photos, and refuse when the photo is unclear. The reason is the gap between laboratory and field. In one 2026 preprint, EfficientNet-B0 trained only on PlantVillage scored 99.0% in the laboratory and 29.4% on PlantDoc; adding PlantDoc photos to the training raised the field score to 65.3% ([Thushari 2026](https://arxiv.org/pdf/2612.08154)). The pipeline therefore needs photo checks, an "other" class, certainty measured on field photos, and a clear way to say "we cannot tell". The farmer should see the possible disease, signs to check by eye, safe steps without chemicals, and a phone number for a human expert. Chemical advice needs the most care: in the Indian government lists of 30 September 2026, we found **no approved product for four of the 15 problems** (corn gray leaf spot, bell pepper bacterial spot, tomato target spot and tomato mosaic virus), and for leaf curl only products against the whitefly that carries it. Several lines in ALIP's current advice text do not match those lists. No field trial with Indian farmers was found for such a model on these four crops, so its real accuracy in India is unknown.

**How to read this report.** The notes behind it were checked on 30 December 2026. "(Search only)" means that the fact was seen in a search result and the page was not opened. "(Our proposal)" marks design advice that no study has tested. The approval tables were extracted from PDFs by script, so **a person must check each row against the PDF by eye** before farmers see it. "No approved product" means that none was found in the list, not that none exists.

## Field accuracy near 65% shapes every design choice

The low field score has known causes. PlantVillage photos show single leaves on plain backgrounds, and the background gives the answer away: a simple model that saw only eight background pixels reached 49.0% on 38 classes, where guessing gives 2.6% ([Noyan 2022](https://ar5iv.labs.arxiv.org/html/2206.04374)). The labels are not perfect either. In a check of 100 PlantVillage photos labelled common rust or northern leaf blight, 44 also showed gray leaf spot ([Craze 2022](https://www.mdpi.com/2223-7747/11/15/1942)). PlantDoc's own authors say that some of their labels may be wrong, because they lacked expert knowledge ([Singh 2020](https://ar5iv.labs.arxiv.org/html/1911.10317)).

A realistic goal for EfficientNet-B0 on the full PlantDoc test is **about 64-70%**. Three sources report 65.3% ([Thushari 2026](https://arxiv.org/pdf/2612.08154)), 64.4% ([DebuggerCafe, a tutorial blog](https://debuggercafe.com/?p=27707)) and 69.49% ([MDPI J 2025](https://www.mdpi.com/2571-8800/8/1/4)). None of them used ALIP's 19 classes, so ALIP's own number is not directly comparable. The PlantDoc test part is also small. With 236 photos and 65% accuracy, the margin is about ±6 points (our calculation), and ALIP uses only some of those photos.

Refusing helps a lot. In the same preprint, a model that answered only about half of the field photos was right on **83.5%** of them, compared with 64.0% on all photos ([Thushari 2026](https://arxiv.org/pdf/2612.08154)). That model also used constructed weather data, so 83.5% is a guide and not a promise. It still means one wrong answer in six, which is why spraying must wait for an expert.

Some classes have even weaker evidence. ALIP's script `ml_models/disease/prepare_images.py` has no PlantDoc folder for **healthy corn, healthy potato and tomato target spot**. One PlantDoc copy has only two training photos of spider mites and none for testing ([Sapkota 2026](https://arxiv.org/html/2608.24934)). For any class without field test photos, ALIP should say "not tested on field photos". The same script also uses the broad PlantDoc folders "Corn leaf blight" and "Bell_pepper leaf spot" as northern leaf blight and bacterial spot. Those folder names do not name one disease, so an expert should look at the photos.

## Nine steps lead from photo to answer, and most can stop safely

The table shows the recommended pipeline. The order and the limits are our proposal, built on the evidence below it.

| Step | What happens | What the farmer sees if it stops |
|---|---|---|
| 1. Capture | The farmer chooses the crop and sees an example photo and short tips | - |
| 2. File check | Can the file be read? Is it under 40 million pixels? Phone rotation is corrected | "This file cannot be read" |
| 3. Photo quality | Size, blur and brightness are checked | "Too blurred" or "too dark", with tips |
| 4. Preparation | The same resizing and colour steps as in training | - |
| 5. Known plant? | If the "other" class wins, stop | "We cannot check this plant yet" |
| 6. Classification | EfficientNet-B0 gives a probability for each class | - |
| 7. Decision | Probabilities are corrected on field photos, then compared with the limits | "We cannot tell from this photo" |
| 8. Answer | Possible disease, certainty, look-alikes, safe steps, help | - |
| 9. Log and feedback | The result is saved without personal data; the farmer can say "not right" | - |

**Photo quality.** The guidance can be short: one leaf filling most of the picture, daylight without glare, focus on the sick part, move closer instead of zooming, and photograph the underside too. Clemson Extension gives similar advice and notes that mites may show only underneath ([Clemson](https://hgic.clemson.edu/factsheet/tips-for-taking-good-photos-to-send-to-your-extension-agent/)). No tested limit for blur or darkness in leaf photos was found. The common blur limit of 100 comes from a tutorial whose author calls it subjective ([PyImageSearch](https://pyimagesearch.com/2015/09/07/blur-detection-with-opencv/)). As starting values, we suggest refusing photos whose shorter side is under 224 pixels, and warning when average brightness is under about 40 or over about 220 (scale 0-255). For blur, shrink every photo to the same size first, then warn under about 100. **Warn about blur more often than you refuse**, because a smooth healthy leaf also looks "blurred" to this check. Tune all these values on about 100 good and 100 bad phone photos.

**Crop choice.** Many field errors were the right disease on the wrong crop. The model named the disease correctly in 75.0% of photos, but disease and crop together in only 65.3% ([Thushari 2026](https://arxiv.org/pdf/2612.08154)). Asking for the crop should help, but the gain must be measured. If the photo looks like a different crop, ask again instead of forcing an answer. If ALIP limits the classes to the chosen crop, the correction and limits in step 7 must be set again in the same way, because the probabilities change.

**Certainty.** A model's raw probability is not its accuracy. Temperature scaling corrects this with one number, without changing which class wins ([Guo 2017](https://ar5iv.labs.arxiv.org/html/1706.04599)). The number must come from **field** photos. For the laboratory-trained model, field photos reduced the calibration error from 0.087 to 0.077, while laboratory photos raised it to 0.348 ([Thushari 2026](https://arxiv.org/pdf/2612.08154)). ALIP's export script already uses field photos for this, which is right. For the mixed model, though, scaling did not help (0.053 before, 0.059 after), so ALIP should compare the error before and after.

**Unknown pictures.** A certainty limit alone does not catch them. In one study a limit of 0.70 refused 45.7% of unknown photos, but also 37.8% of the known ones ([Xiang 2026](https://www.frontiersin.org/articles/10.3389/fpls.2026.1826962/full)). A trained "other" class worked almost perfectly in an apple study, but its authors call that an upper limit ([preprint 2605.08618](https://arxiv.org/html/2605.08618)). ALIP should test "other" with kinds of pictures that were not used in training. One gap remains: a disease outside the 19 classes, a nutrient shortage or spray damage can still get a confident wrong answer.

**Several leaves.** In a cassava study in East Africa, using six leaves instead of one raised correct answers from 59% to 93% for one disease and from 21% to 73% for another ([Mrisho 2020](https://pmc.ncbi.nlm.nih.gov/articles/PMC7775399)). That is indirect evidence for ALIP's crops, but strong enough to ask for two or three leaves of the same plant. If the leaves disagree, lower the certainty.

**What to leave out for now.** Removing the background before prediction gave no benefit in one corn study, 73.4% before and 72.6% after ([Craze 2022](https://www.mdpi.com/2223-7747/11/15/1942)), although another study reports a gain ([Ahmad 2023, abstract only](https://docs.lib.purdue.edu/fund/58)). Weather data did not improve the diagnosis either ([Thushari 2026](https://arxiv.org/pdf/2612.08154)). Use weather only for advice about spread.

**Feedback.** A farmer's "yes" or "no" is useful but is not a true label. In the cassava study trained farmers got 23% of test pictures right and extension officers 49% ([Mrisho 2020](https://pmc.ncbi.nlm.nih.gov/articles/PMC7775399)). Only photos confirmed by an expert should enter training or testing.

## Five separate screens keep "unclear" from looking like "healthy"

ALIP needs five outcomes that cannot be mixed up. The screens are our proposal.

| Outcome | Headline | Must show | Must never show |
|---|---|---|---|
| Problem found | "Likely early blight on tomato" or "This may be early blight" | The photo, how sure, up to two other possibilities, signs to check, steps, help | "Confirmed"; treatment for the other possibilities |
| No disease seen | "No disease seen in this photo" | Early disease can be missed; check upper and lower leaves; look again in a few days | "Your crop is healthy"; any spray |
| Unclear photo | "We cannot tell from this photo" | The reason if known, three photo tips, retake button; expert call after a second failure | Disease name or treatment |
| Plant not supported | "We cannot check this plant yet" | The four crops, a way to correct the crop, expert call | The nearest disease |
| Service failure | "The check did not work. This is not about your crop." | Try again, expert call | An old, default or "healthy" result |

The careful healthy message has a reason: in the cassava study mild symptoms were recognised only 13-37% of the time ([Mrisho 2020](https://pmc.ncbi.nlm.nih.gov/articles/PMC7775399)).

**Say how sure in words and a number together.** Words alone are imprecise, and numbers alone are hard for people who are not used to them ([CDC](https://cdc.gov/health-literacy/php/research-summaries/numeracy.html)). Overconfident AI does real harm: in one experiment people relied on it too much 41.3% of the time, compared with 28.2% for well-calibrated AI, and about 64% did not notice ([Li et al.](https://arxiv.org/html/2402.07632v4)). No study was found with Indian farmers or people with low literacy, so test the wording with a few farmers in their own language.

| Level | Wording | What follows |
|---|---|---|
| Likely | "Likely early blight. In our field tests, about X of 10 answers like this were right." | Signs, safe steps, then chemical information if it is verified |
| Possible | "This may be early blight. It could also be Septoria leaf spot." | Signs to check, more leaves, safe steps only, no chemical |
| Cannot tell | "We cannot tell from this photo." | Photo tips and expert call |

Fill in X only from ALIP's own field test for that level. Small tests give shaky numbers: 27 right out of 30 looks like 90%, but the true value could lie anywhere between about 74% and 97% (our calculation). If too few photos reach the "likely" level, do not use it. Avoid decimals such as "87.3%", which suggest more precision than exists.

Look-alikes belong on the screen. Early blight, target spot, Septoria and bacterial spot on tomato are easily confused, and so are corn gray leaf spot and northern leaf blight. When two of these are close, show both with one simple check. **Late blight is a special case**: if it is a close second, say so and advise a call the same day, but show no treatment for it.

A finished result could read like this:

> **Likely early blight on tomato.** In our field tests, about X of 10 answers like this were right.
> **It could also be:** Septoria leaf spot.
> **Check:** Large brown spots with rings, mostly on older leaves? That fits early blight. Many small spots with grey centres? That fits Septoria.
> **Do now:** Remove the affected lower leaves and take them out of the field. Keep the leaves dry. Check nearby plants.
> **Before you spray:** This is a computer's guess from a photo. It can be wrong. Ask an expert which product is approved.
> **Free help:** Kisan Call Centre 1800-180-1551, 6 am to 10 pm, every day.

The Kisan Call Centre number and hours are on the government's page, which also says that it answers in 22 local languages and passes hard questions to specialists ([mKisan](https://mkisan.gov.in/Home/KCCFeature)). It is a phone line, so give farmers words to read out: crop, age, signs, number of plants and what was sprayed. The second route is the local KVK (farm science centre) or agriculture officer, with a fresh sick leaf. Not every KVK can be assumed to diagnose plants, and no verified national list of officers was found.

## Advice must follow the crop, the disease and the Indian list

### Signs and first steps that need no chemicals

Put these steps first, because they are cheap and do little harm if the diagnosis is wrong. In Odisha, farmers followed 49.11% of the advice from the government's pest app, and simple, low-cost steps were followed most ([IJEE, search only](https://epubs.icar.org.in/index.php/IJEE/article/view/170703)). The "ask help" column is our own grading; no Indian source gives one.

| Problem | Signs to check | Do now and prevent | Ask help |
|---|---|---|---|
| Tomato early blight | Dark spots with rings, older leaves first ([NIPHM](https://www.niphm.gov.in/IPMPackages/Tomato.pdf)) | Remove the lowest leaves, mulch, support plants ([NC State, US](https://content.ces.ncsu.edu/early-blight-of-tomato)) | If it spreads |
| Tomato late blight | Dark, water-soaked patches that grow fast, white growth ([TNAU](https://agritech.tnau.ac.in/crop_protection/tomato_diseases_8.html)) | Clear infected material, water lightly ([NIPHM](https://www.niphm.gov.in/IPMPackages/Tomato.pdf)); improve drainage ([TNAU](https://agritech.tnau.ac.in/crop_protection/tomato_diseases_8.html)) | **Same day** |
| Tomato Septoria leaf spot | Many small spots with grey centre and dark edge | Remove affected parts and old crop remains ([NIPHM](https://www.niphm.gov.in/IPMPackages/Tomato.pdf)) | If it spreads |
| Tomato bacterial spot | Small water-soaked spots with yellow edge; rough spots on fruit ([NIPHM](https://www.niphm.gov.in/IPMPackages/Tomato.pdf)) | Do not touch wet plants; reject sick seedlings; clean tools. No product cures it ([NC State, US](https://content.ces.ncsu.edu/bacterial-spot-of-pepper-and-tomato)) | Within days |
| Tomato leaf mold | Light green spots, then olive growth; lower leaves first | Lower the humidity, remove sick plants, clean equipment ([Cornell, US](https://vegetables.cornell.edu/crops/tomatoes/tomato-leaf-mold)) | If it spreads |
| Tomato target spot | Tiny spots with yellow edge; some grow to about 10 mm with rings | Remove lower leaves, avoid overhead watering, clear remains ([Pacific Pests](https://apps.lucidcentral.org/pppw_v12/text/web_full/entities/tomato_target_spot_163.htm)) | If it spreads |
| Tomato mosaic virus | Light and dark green pattern, small twisted leaflets ([NIPHM](https://www.niphm.gov.in/IPMPackages/Tomato.pdf)) | Remove sick plants without touching others, wash hands, no tobacco nearby ([Ohio State, US](https://u.osu.edu/vegetablediseasefacts/?p=1381)) | Within days |
| Tomato leaf curl | Strong stunting, curled leaves, bushy plant | Remove sick plants, use yellow sticky traps, grow seedlings under nets ([NIPHM](https://www.niphm.gov.in/IPMPackages/Tomato.pdf)) | Within days |
| Tomato spider mites (a pest) | Yellow specks, bronze leaves, webs, moving dots underneath | Strong stream of water; less dust and drought stress; no malathion or pyrethroids, which can help mites ([Utah State, US](https://extension.usu.edu/pests/ipm/notes_ag/veg-spider-mites)) | If it spreads |
| Pepper bacterial spot | Round water-soaked spots, brown centre with yellow edge, leaf drop | Field hygiene, seed only from healthy plants ([NIPHM](https://niphm.gov.in/IPMPackages/Chilli.pdf)) | Within days |
| Potato early blight | Dry brown-black spots with rings | Destroy infected remains, plant healthy tubers ([TNAU](https://agritech.tnau.ac.in/crop_protection/crop_prot_crop%20diseases_veg_potato_2.html)) | If it spreads |
| Potato late blight | Water-soaked spots with pale edge; white growth on dewy mornings ([PAU](https://www.pau.edu/potato/lb_disease.php)) | Check the whole field; do not move sick plants or tubers; no sprinklers ([PAU, search only](https://news.agropages.com/News/NewsDetail---33372.htm)) | **Same day** |
| Corn common rust | Cinnamon-brown powdery spots on both leaf sides | Remove Oxalis weeds and crop remains ([TNAU](https://agritech.tnau.ac.in/crop_protection/maize_disease_new/maize_4.html)) | If it spreads before flowering |
| Corn northern (Turcicum) leaf blight | Long cigar-shaped grey-green to tan patches | Destroy infected remains ([TNAU](https://agritech.tnau.ac.in/crop_protection/maize_disease_new/maize_2.html)); rotate crops ([NCIPM](https://niphm.gov.in/IPMPackages/Maize.pdf)) | Soon, if at or before silking |
| Corn gray leaf spot | Tan to grey rectangles between the leaf veins | Plough in remains, rotate crops ([NC State, US](https://content.ces.ncsu.edu/gray-leaf-spot-in-corn)) | Always, before any spray |

Late blight deserves its urgency. In potato one disease cycle can finish in 4-5 days at 16-18°C ([PAU](https://www.pau.edu/potato/lb_disease.php)), and tomato plants can collapse rapidly ([Utah State](https://extension.usu.edu/vegetableguide/tomato-pepper-eggplant/late-blight.php)).

Three names need a note for India. Indian sources name **tomato leaf curl virus**, not yellow leaf curl virus ([NIPHM](https://www.niphm.gov.in/IPMPackages/Tomato.pdf)), so show "tomato leaf curl". Leaf mold and target spot are missing from both the NIPHM and TNAU tomato lists, so their advice comes from foreign sources. And gray leaf spot is not among the main maize diseases in the [NCIPM package](https://niphm.gov.in/IPMPackages/Maize.pdf). A "gray leaf spot" answer in India could really be Maydis leaf blight, which ALIP's model does not know.

### What the Indian lists allow

This table uses the government's "Major Uses" lists up to 30.09.2026 for [fungicides](https://ppqs.gov.in/sites/default/files/Fungicide%20MUP%20%20as%20on%2030.09.2026.pdf) and [insecticides](https://ppqs.gov.in/sites/default/files/MUP%20%28insecticide%29%20%2030.09.2026.pdf). The lists say that they are for guidance and not for legal purposes. The label on the product decides. **All rows were extracted by script and need a check by eye.**

| Problem | Examples with a claim for this crop and problem |
|---|---|
| Tomato early blight | Mancozeb 35 SC or 75 WG, copper oxychloride 50 WP, azoxystrobin 23 SC, others |
| Tomato late blight | Mancozeb 35 SC or 75 WP, cymoxanil 8 + mancozeb 64 WP, mandipropamid 23.4 SC, others |
| Tomato Septoria leaf spot | Five mixtures only, such as azoxystrobin 25 + boscalid 35 WG |
| Tomato bacterial spot | Thiophanate methyl 38 + kasugamycin 2.21 SC; also an antibiotic mix that ALIP should not suggest |
| Tomato leaf mold | Zineb 75 WP only, printed as "Grey leaf mould"; that this means leaf mold is our reading |
| Tomato target spot | **None found by name**; only general "leaf spot" claims |
| Tomato mosaic virus | **None found** |
| Tomato leaf curl | **None found against the virus**; some products against whitefly, such as spiromesifen 22.9 SC |
| Tomato spider mites | Mite products only, such as fenazaquin 10 EC and spiromesifen 22.9 SC |
| Pepper bacterial spot | **None found**; a claim for chilli is not a claim for capsicum |
| Potato early blight | Mancozeb 75 WP, chlorothalonil 75 WP, propineb 70 WP, others |
| Potato late blight | Mancozeb 75 WP, mandipropamid 23.4 SC, cymoxanil 8 + mancozeb 64 WP, metalaxyl-M 4 + mancozeb 64 WP, others |
| Corn common rust | Three products: kresoxim-methyl 44.3 SC, azoxystrobin 18.2 + cyproconazole 7.3 SC, fluxapyroxad + pyraclostrobin SC |
| Corn northern leaf blight | Seven products, such as pyraclostrobin 20 WG and kresoxim-methyl 44.3 SC |
| Corn gray leaf spot | **None found** |

The exact product form matters. Mancozeb 75 WG is listed for early blight on tomato, but 75 WP is listed for late blight. Chlorothalonil alone has a claim on potato but none on tomato. Waiting periods before harvest also differ by product: for mancozeb on potato the list prints 3-5 days, 35 days or nothing. So ALIP should name only the active ingredient and its form, give **no dose and no number of days**, and say "follow your product's label". Until a person has checked a row, the safe text is "Ask the officer which product is approved".

### Where ALIP's current text needs correction

As read on 30 December 2026, `backend/services/disease_guide.py` conflicts with the lists in these places.

| Entry | Problem in the text | Better text |
|---|---|---|
| Corn gray leaf spot | Suggests a strobilurin or triazole; no product found | Remove; ask an expert first |
| Corn common rust | Suggests mancozeb or a triazole; no claim for mancozeb on rust or for a triazole alone | Remove both |
| Corn northern leaf blight | Triazoles have claims only in mixtures | Name listed products or ask the officer |
| Pepper and tomato bacterial spot | Suggests copper; no copper claim for this disease on either crop | Remove copper; ask the officer |
| Tomato early blight, Septoria, leaf mold, target spot | Suggest chlorothalonil, which alone has no tomato claim | Use the table above; no product for target spot |
| Tomato late blight | "Metalaxyl-M products" is too broad: on tomato only the mixture with chlorothalonil is listed | Name cymoxanil + mancozeb |
| Spider mites | Suggests soap sprays; no source found | Rinse with water |
| Healthy leaves | "No treatment is needed" sounds too certain | "No disease seen in this photo" |

The severity shown ("High", "Medium") is fixed for each disease. It does not come from the photo, so call it "how urgent this disease usually is".

Do not copy older extension advice without checking. NIPHM's tomato package still lists phorate, which is now banned, and malathion, which is now banned on tomato. A TNAU bulletin from December 2026 advises dimethoate on tomato ([TNAU](https://agritech.tnau.ac.in/crop_protection/pdf/2026/PDSR%20Dec%2026.pdf)), although the official list bans it on vegetables eaten raw ([PPQS, 31.10.2026](https://ppqs.gov.in/sites/default/files/list_of_pesticides_which_are_banned_refused_registration_and_restricted_in_use%20%2831.10.26%29.pdf)). **ALIP should not suggest antibiotics.** A 2021 draft order proposed ending their use on crops from January 2024 ([Down To Earth](https://www.downtoearth.org.in/agriculture/union-agriculture-ministry-prohibits-use-of-tb-antibiotics-on-crops-80785)). Some sources say that the ban is in force, but the 2026 official lists do not show it.

## Safety warnings belong beside the advice, not in a footer

Whenever ALIP mentions a chemical, it should show the same short list. The farmer should:

| Moment | Warning | Source |
|---|---|---|
| Before buying | Ask an expert to confirm the disease. Check that the label names your crop and this disease | Our proposal |
| Buying | Use a licensed shop and original packing; take a bill | [ICAR-NIBSM, read on a copy](https://www.slideshare.net/RajeshKumarRapolu/currentstatusandguidelinesforsafeuseofpesticidesin-agriculturepdf), [Rule 15](https://www.advocatekhoj.com/library/rules/insecticides/15.php) |
| Reading the label | Colours from most to least toxic: red, yellow, blue, green | [Rule 19](https://www.advocatekhoj.com/library/rules/insecticides/19.php) |
| Dressing | Cover nose, mouth, eyes and hands; wear gloves, goggles, full clothes and boots | [NCIPM](https://niphm.gov.in/IPMPackages/Maize.pdf), [Rule 39](https://www.advocatekhoj.com/library/rules/insecticides/39.php) |
| Mixing | Use only the label dose. Do not eat, drink or smoke. Never blow a blocked nozzle with your mouth | [NCIPM](https://niphm.gov.in/IPMPackages/Maize.pdf) |
| Spraying | Not in strong wind, against the wind, in hot sun, or just before or after rain | [NCIPM](https://niphm.gov.in/IPMPackages/Maize.pdf) |
| Protecting others | Keep children and animals away; avoid harm to bees, birds and fish | [ICAR-NIBSM copy](https://www.slideshare.net/RajeshKumarRapolu/currentstatusandguidelinesforsafeuseofpesticidesin-agriculturepdf) |
| Pregnancy | Pregnant and breastfeeding people should avoid spraying and treated fields | [NIOSH, US](https://www.cdc.gov/niosh/reproductive-health/prevention/pesticides.html); no Indian source found |
| Afterwards | Wash yourself and your clothes. Do not enter or harvest before the label's periods end | [NCIPM](https://niphm.gov.in/IPMPackages/Maize.pdf), [ICAR-NIBSM copy](https://www.slideshare.net/RajeshKumarRapolu/currentstatusandguidelinesforsafeuseofpesticidesin-agriculturepdf) |
| Empty packs | Never reuse them; do not pour leftovers into water | [NCIPM](https://niphm.gov.in/IPMPackages/Maize.pdf) |

If someone feels ill after contact with a chemical, they should stop, take off the clothes, wash the skin, and go to a health facility with the label. They should not wait for worse signs ([AIIMS](https://aiims.edu/index.php/en/npic_intro)). AIIMS lists a free 24-hour poison line, **1800 116 117**, but that page is from 2015 and nobody has test-called the number. Call it once before ALIP goes live.

Photos need care too. A leaf photo can carry the farm's location, and with an account or phone number it should be treated as personal data. Remove the location data, do not keep the photo by default, and ask separately before using it for training. Saying no must not block the result. India's notice and consent duties start on 13 May 2027 according to a commentary site ([dpdpa.com](https://www.dpdpa.com/dpdparules/rule3.html)); the official text could not be read, so this is not legal advice.

## Eight points are still open before farmers rely on ALIP

| Open point | Why it matters |
|---|---|
| Approval rows not checked by eye | A crop name that the script missed could hide an approved product or make a wrong claim |
| Approvals after 30.09.2026 not covered | Minutes of a committee meeting on 23.10.2026 exist, but could not be opened |
| Antibiotic ban unresolved | Sources conflict |
| Poison line not test-called | A wrong emergency number is dangerous |
| No Indian field test | PlantDoc is a stand-in, not proof for Indian farms |
| Unknown diseases on known crops | No study was found that tests an "other" class on this case |
| Wording not tested with farmers | No study with low-literacy or Indian users was found |
| Some official sites closed | The potato and maize institutes' pages and the NIPHM potato package were not read |

## Conclusion

The strongest part of ALIP will not be the name of the disease. It will be how well it handles doubt. A model that is right about two times in three can still help if it refuses unclear photos, shows the look-alike, starts with steps that do little harm, and leads to a person before any spray. The same model with a "97% confident" label and a product name could cost a farmer money, health or a crop.

The advice text also carries more risk than the team might expect, and it can be corrected without retraining anything. Two pieces of outside help would improve ALIP more than a larger model: an agriculture expert who checks the advice and the approval rows, and a small set of Indian field photos with labels confirmed by an expert.
