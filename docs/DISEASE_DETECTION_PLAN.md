# Module 3: Disease detection plan

**Date:** 30 December 2026
**Evidence:** `reports/Leaf disease detection for farmers.md`, with sources. "Our choice" marks rules that have no published source.
**Task list and status:** Section 6 of `IMPLEMENTATION_PLAN.md`.

## 1. Goal and limits

A farmer takes a photo of one leaf and gets a **possible** disease, safe next steps and a person to ask. If the photo is not good enough, the app says so and names no disease.

- **Crops:** tomato, potato, corn, bell pepper.
- **Model:** EfficientNet-B0 with 20 classes: 15 diseases or pests, 4 healthy, 1 for every other picture.
- **Expected accuracy:** about 64-70% on field photos. Published EfficientNet-B0 results reach this range on PlantDoc, with other class lists. The 99% seen on laboratory photos does not carry over to farms.
- **Not known:** accuracy on farms in India. No trial for these crops was found. The app and the project report must say this.

## 2. Pipeline from photo to answer

| Step | What happens | If it fails |
|---|---|---|
| 1. Crop | The farmer chooses tomato, potato, corn or pepper | The button stays off |
| 2. Photo | Camera or gallery, with short tips | - |
| 3. File check | Image type, 10 MB, 40 million pixels, readable, turned upright | "This file is not a photo that can be read" |
| 4. Quality check | Size, sharpness and brightness | "The photo is too blurred / dark / small" |
| 5. Prepare | The same resizing and colour values as in training | - |
| 6. Model | 20 probabilities, corrected with the temperature from field validation photos | "The check did not work" |
| 7. Supported leaf? | The "other" class must not win | "We cannot check this plant yet" |
| 8. Right crop? | The best class must belong to the chosen crop | "This looks like a potato leaf. Did you choose the right crop?" |
| 9. Sure enough? | Compare with the two limits in Section 3 | "We cannot tell from this photo" |
| 10. Advice | From a fixed, sourced table. Weather only adds spray timing | Advice without weather |
| 11. Save | Result for the farmer's own history and weather page. Not the photo | The result is still shown |
| 12. Feedback | "Was this right?" yes / no / don't know | - |

**Rules**

- Every step can stop with its own message. A failure never becomes "healthy".
- The advice never comes from Gemini. Gemini may only reword our own signs and prevention, and text with numbers, product names, temperatures or seasons is rejected.
- Weather never changes the diagnosis. In one study, adding weather data gave EfficientNet-B0 no gain.

**Starting limits for step 4** (our choice, to be tuned on validation photos): shorter side under 150 pixels is refused, and under 224 pixels gives a warning. (The plan first refused everything under 224, but that also refused 13 of the 15 project photos.) Sharpness and brightness only give a warning, because a smooth healthy leaf can look "blurred" to the computer.

**Photo tips on the page:** One leaf that fills the picture. Daylight without glare. Tap to focus. No zoom. Show the sick part, and look under the leaf too.

## 3. How sure must the model be?

Both limits are chosen on field **validation** photos, never on test photos.

| Result | Rule | Wording |
|---|---|---|
| Likely | Above the upper limit, where at least 80% of validation answers are right (our choice) | "Likely early blight" |
| Possible | Between the two limits | "This may be early blight. It could also be target spot." |
| No answer | Below the lower limit | "We cannot tell from this photo" |

- If no limit reaches 80%, the app has no "likely" results.
- The percentage is rounded ("about 70%"). It is shown only if it matches how often the model is right on field photos.
- Look-alikes are shown together when the second answer is close: early blight with target spot, Septoria or late blight; bacterial spot with Septoria; gray leaf spot with northern leaf blight.
- If late blight is a close second, the page says so, because it spreads fast.

## 4. What the farmer sees

| Screen | Headline | Shows | Never shows |
|---|---|---|---|
| Disease | "Likely..." or "This may be..." | Photo, certainty, up to 2 other possibilities, signs to check, what to do now, treatment, prevention, call button, feedback | "Confirmed", doses, yield loss, recovery time |
| Healthy leaf | "No disease seen in this photo" | Early disease can be missed. Check upper and lower leaves again in a few days | "Your crop is healthy", any spray |
| Unclear photo | "We cannot tell from this photo" | The reason if known, three photo tips, try again, call button | A disease name or percentage |
| Other plant | "We cannot check this plant yet" | The four supported crops | The nearest match |
| Failure | "The check did not work. This is not about your crop." | Try again, call button | An old or healthy result |

**Order on the disease screen:** name, how sure, signs to check, do now, treatment, prevention, ask a person.

**Two rules for treatment**

1. "Possible" results show only steps without chemicals.
2. "Likely" results may name an ingredient, but only if India's official list has it for that crop **and** that disease. The safety list in Section 6 is then shown on the same screen.

**Ask a person:** a button calls the Kisan Call Centre, 1800-180-1551, 6 am to 10 pm every day. For a visit, take a fresh leaf and the photo to the Krishi Vigyan Kendra or agriculture officer.

**Answer of the backend:** `POST /disease/predict` gets the new field `crop`. Its reply gets `outcome` (`disease`, `healthy`, `unclear`, `other_plant`, `wrong_crop`), `certainty` (`likely`, `possible`), `signs`, `urgency`, `approved` and `sources`. A new `POST /disease/scan/{id}/feedback` saves the farmer's answer.

## 5. Advice and precautions for each disease

Sources: CIB&RC "Major Uses" lists of 30 September 2026, the banned list of 31 October 2026, NIPHM/NCIPM, TNAU and PAU. Foreign university pages are used only for signs and steps without chemicals.

**Before an ingredient goes into the app, a person must check its row in the PDF.** The tables were read by a script. "None found" means that our search found no entry.

| Class | Signs to check | Do now, without chemicals | Approved in India for this crop and disease | Urgency (our choice) |
|---|---|---|---|---|
| Tomato early blight | Dark spots with rings, older leaves first | Remove the lowest sick leaves and old plant remains | Yes: mancozeb (35 SC, 75 WG), azoxystrobin, copper oxychloride and others | If it spreads |
| Tomato late blight | Dark wet patches that grow fast, white growth | Take sick plants out, check the whole field | Yes: cymoxanil + mancozeb, mandipropamid and others | **Today** |
| Tomato leaf mold | Pale spots above, olive velvet below | More air, less humidity | Only zineb, listed as "grey leaf mould" | If it spreads |
| Tomato Septoria | Many small spots, grey centre, dark edge | Remove sick leaves, stay out of wet plants | Yes, mixtures such as fluxapyroxad + pyraclostrobin | If it spreads |
| Tomato target spot | Tiny spots, some grow and get rings | Remove lower leaves, no overhead watering | None found under this name | If it spreads |
| Tomato bacterial spot | Spots under 3 mm, yellow edge, rough spots on fruit | Do not touch wet plants | Listed, but includes antibiotics with an unclear legal status. The app names none | This week |
| Tomato mosaic virus | Light and dark green pattern, narrow leaves | Remove the plant, wash hands and tools, no tobacco near plants | None. No chemical cures a virus | This week |
| Tomato leaf curl | Strong curling, small bushy plant | Remove sick plants, yellow sticky traps | None against the virus, only against whiteflies | This week |
| Tomato spider mites | Yellow specks, webs, moving dots under the leaf | Rinse leaves with water, no malathion or pyrethroids | Yes: abamectin, spiromesifen, fenazaquin | If it spreads |
| Pepper bacterial spot | Wet round spots, yellow edge, leaves fall | Do not touch wet plants | None found for capsicum | This week |
| Potato early blight | Dry brown spots with rings | Remove old plant remains | Yes: mancozeb, chlorothalonil, propineb and others | If it spreads |
| Potato late blight | Wet patches with pale edge, white growth below on damp mornings | Check the whole field, no overhead watering | Yes: mancozeb, mandipropamid, cymoxanil + mancozeb and others | **Today** |
| Corn common rust | Brown powder spots on both sides of the leaf | Remove Oxalis weeds and old plant remains | Three products, such as kresoxim-methyl 44.3% SC | If it spreads before flowering |
| Corn northern leaf blight | Long cigar-shaped spots, lower leaves first | Bury old plant remains after harvest | Seven products, such as pyraclostrobin 20% WG | Soon, if before flowering |
| Corn gray leaf spot | Narrow rectangles between the leaf veins | Rotate crops, plough in old remains | None found | Ask before any spray |

**Notes that the page must show**

- **Gray leaf spot:** in India this may be Maydis leaf blight, which the model does not know.
- **Tomato leaf curl:** the model's class is called yellow leaf curl virus. Indian sources use "leaf curl", so the page does too.
- **Prevention** for each class: healthy seed or seedlings, crop rotation, dry leaves and resistant varieties, in the form each source gives.

**Mistakes in the current advice that this table corrects**

- Copper for bacterial spot, on tomato and pepper
- Chlorothalonil alone on tomato
- Mancozeb for tomato leaf mold and corn rust
- "Triazole" for corn rust and gray leaf spot
- Soap sprays for mites

`backend/services/disease_weather.py` repeats some of these and tells farmers to spray "immediately". It must use the same table.

## 6. Safety list before any chemical

Shown in full whenever an ingredient is named:

1. Ask an expert to confirm the disease. Check that the label names your crop and this disease.
2. Buy from a licensed shop, in a sealed pack, with a bill.
3. Look at the colour on the label: red is the most dangerous, then yellow, blue and green.
4. Wear gloves, mask, goggles, full clothes and boots.
5. Use the amount on the label. Do not eat, drink or smoke.
6. Do not spray in strong wind, against the wind, in hot sun or near rain.
7. Keep children, pregnant people and animals away.
8. Keep spray away from bees, ponds and wells.
9. Stay out of the field, and do not harvest, until the times on the label have passed.
10. Never use the empty container again.
11. If someone feels ill: stop, take off the clothes, wash with soap, and go to a hospital with the label. National Poisons Information Centre: 1800 116 117, day and night.

The pregnancy advice comes from a US source. The poison number is on the AIIMS page, which was last updated in 2015, so **someone must call it once before the app goes online**.

**Always shown beside a diagnosis:** "This is a computer's guess from a photo. It can be wrong. Check with an expert before you spray."

## 7. Privacy

- Do not store the photo. Use it for the answer only, so its location data is not kept either.
- Save the result, certainty, model version and district for the farmer's own account.
- Keeping photos to improve the model would need a separate yes from the farmer. This is not part of Module 3.
- India's rules on notice and consent are reported to start on 13 May 2027. We could not read the official text. Check it before the app goes online.

## 8. Training and testing

| Topic | Decision |
|---|---|
| Photos | PlantVillage (laboratory) and the training part of PlantDoc (field). At most about 1,300 PlantVillage photos for each class |
| Split | By leaf and by look, before any augmentation. No leaf is in two parts |
| Field share | Field photos are drawn more often than their number suggests |
| Augmentation | Crop, turn, flip, light, colour, blur, noise, covered areas |
| Choice of model | Best average of laboratory and field validation macro-F1 |
| If field results are weak | Replace the plain backgrounds of some laboratory photos. Keep it only if field validation improves |
| "Other" class | Leaves of other plants, plus plain pictures in the tests |
| Final test | Once: laboratory test, PlantDoc test part, 15 project photos, reported separately |

**Reported numbers:** accuracy, macro-F1, results by class with the number of photos, share answered, accuracy when answered, share of other plants refused, and the confusion table.

**Weak points to state openly**

- PlantDoc's test part has no photos for some classes, such as target spot, spider mites, healthy corn and healthy potato. The page and the report say "not tested on field photos" for them.
- With so few test photos, the result can be off by several points.
- Diseases outside the list, missing nutrients and spray damage can still get a wrong name.

**When may the app give diagnoses?** (our choice)

| Check on field photos | Needed |
|---|---|
| Accuracy when answered | At least 70% |
| Photos answered | At least 40% |
| Other plants refused | At least 80% |

If a value is missed, improve the training first. If it is still missed, the app gives no "likely" results and the report says why. Test photos are not used to try again.

**Result on 31 December 2026**

| Check on field photos | Needed | Reached |
|---|---|---|
| Accuracy when answered | 70% | **68.4%** (78 of 114), missed |
| Photos answered | 40% | 89.1% |
| Other plants refused | 80% | 98.8% |

Two models were trained and compared on validation photos before the test. Because the target was missed, the export script switched off "likely" results, so the app names no products. Without that rule, 44 of 54 "likely" answers (81%) would have been right. Replacing plain backgrounds was not tried.

The model also gives pictures without leaves a disease name. The app refuses only plain pictures so far.

## 9. Build order

| Step | Work | Files | Finished when |
|---|---|---|---|
| A | Prepare photos | `ml_models/disease/prepare_images.py` | No leaf or look-alike is in two parts |
| B | Train | `train.py` | Best state is saved with its settings |
| C | Choose both limits, test once, export | `test_and_export.py` | The model file and its results are saved, and the checksum matches |
| D | Correct the advice, with source and date for each entry | `backend/services/disease_guide.py`, `disease_weather.py` | Every named ingredient was checked in the PDF |
| E | Quality check, crop choice, certainty levels, outcomes | `backend/services/disease_service.py`, `routes/disease.py` | Every row in Section 2 has a test |
| F | Feedback | `routes/disease.py`, `disease_scan_store.py` | A farmer can answer only for their own scan |
| G | Five screens, safety list, call buttons | `frontend/.../DiseaseDetection.js` and `.css` | All five screens work at phone and desktop size |
| H | Verify and document | Tests, README, plan, project documentation | All checks in Section 10 pass |

**Later, not in Module 3**

- Several leaves of one plant. In a cassava study, six leaves instead of one raised accuracy from 59% to 93% for one disease. PlantDoc cannot test this for our crops.
- An own set of field photos from India with labels from an expert. This would help the project most.
- Advice in local languages and by voice.

## 10. Checks before commit

- [x] Without the model file, or with a changed file, there is no diagnosis.
- [x] Class list, model output and advice table match.
- [x] Each outcome has a test: likely, possible, healthy, unclear, other plant, wrong crop, failure.
- [x] A "possible" result never shows a chemical.
- [x] A named ingredient always comes with the safety list, its source and the list's date.
- [x] No doses, yield loss or recovery times appear anywhere.
- [x] Antibiotics are never named.
- [x] A farmer sees and rates only their own scans.
- [x] Field and laboratory results are shown separately, and one script repeats them.
- [x] The whole path works in a browser at phone size.
- [x] All other tests still pass.
