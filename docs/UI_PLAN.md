# ALIP screens: what is on them, where, and what moves

**Date:** 31 December 2026
**Covers:** every screen in `frontend/alip-frontend`, for farmers and brokers.

---

## 1. Who uses it

| | Farmer | Broker |
|---|---|---|
| Where | On a phone, outdoors, in sunlight, often with a weak connection | At a desk with a laptop, and on a phone on the road |
| Opens ALIP to | Get one answer and go back to work | Compare numbers and move goods |
| First question | Can I spray, water or harvest today? | What is waiting for me? |
| Then | Is this leaf ill? Has a broker made an offer? | Which crop is cheap where? Where do I send it? Has the truck arrived? |
| So the screen needs | Few words, large buttons, pictures of crops, answers before numbers | More on one screen, numbers in columns, filters, clear next steps |

What was wrong before: both home pages were a set of equal cards without any information, the pages had three different looks, there was no menu (only "← Back"), the login page made people wait 4 seconds, leaves drifted behind the text without end, and the profile page showed invented figures and switches that did nothing.

---

## 2. The frame around every page

- **Phone:** a top bar with ALIP, alerts and profile, and a menu with five entries at the bottom, within reach of the thumb.
- **Computer:** the same entries in a menu on the left, with alerts, profile and log out below.
- **Farmer menu:** Home, Weather, **Check leaf** (in the middle, raised), Sell, Crops.
- **Broker menu:** Home, Buy, Markets, Shipments, Supply.
- The two roles differ in colour (farmer leaf green, broker ink blue). Everything else is the same.

---

## 3. What belongs on each screen

### Farmer

| Screen | First | Then |
|---|---|---|
| Home | Today's weather at the farm, with the answers for spraying, watering and harvesting | Check a leaf, Sell a crop. Offers that need an answer. Crops for sale. Leaf problems to follow up. Newest alerts. Kisan Call Centre |
| Weather | The same answers with reasons, and dangerous weather | Next 24 hours, plan for the diseased crop, 5 days, plan by time of day, disease risk, charts |
| Check leaf | Which crop, then the photo | The result, signs to check, what to do now, treatment, a person to call |
| Sell | Offers that need an answer | My listings with status and end date, add a crop |
| Add a crop | What, where, how much, price | The usual price next to the price field, the total before saving |
| Crops | Place and season | Best crop with the reasons, other crops, soil values used |

### Broker

| Screen | First | Then |
|---|---|---|
| Home | What needs you now: accept, send, confirm, find a market | Open supply by crop, trucks on the way, newest alerts |
| Buy | Filters, then listings in columns: crop, place, quantity, price | Request form, my requests with the farmer's answer |
| Markets | Choose a crop you bought | Best places with profit, reasons, plan, price projection |
| Shipments | Each shipment as a road with a truck at its present step | Next action, rating, my reliability |
| Supply | One region, or one crop in all regions | Quantity bars, price range, comparison with the past |

### Both

Alerts: newest first, with a mark for unread. Profile: own details, storage (broker), text size, animations on or off, log out. Login and registration: the form is ready at once.

**Left out on purpose:** the invented activity figures, the switches without a function, the opening screen that made people wait, moving backgrounds, and outside fonts and icon files.

---

## 4. Movement

### Rules

1. Something moves only to explain: where you are, what is happening, or what has changed.
2. Short: 150 to 300 ms for the interface, at most 700 ms for a figure or a truck.
3. Nothing moves behind text.
4. Nothing runs for more than 5 seconds by itself. Weather scenes then stand still, which also saves the battery. Only "please wait" signs continue, and only while there is something to wait for.
5. The page can be used while something moves.
6. If the phone is set to "reduce motion", or animations are off in the profile, everything appears at once.

### Places

| Place | What moves | How long | Why |
|---|---|---|---|
| Change of page | The new page fades in and rises a little | 0.2 s | Shows that the page has changed |
| Menu | The mark slides to the chosen entry | 0.25 s | Shows where you are |
| Lists and cards | Appear one after the other, at most eight steps | 0.25 s each | Leads the eye from top to bottom |
| Loading | Grey shapes with the size of the content | While loading | The page does not jump |
| Weather picture | Sun, clouds or rain, as the weather really is | 5 s, then still | The weather is understood without reading |
| Leaf check | A line passes over the photo | While checking | Shows that the photo is being checked |
| Leaf result, offer accepted, listing saved, shipment created | A tick is drawn | 0.4 s | Confirms that it worked |
| Offer or alert answered | The row closes | 0.25 s | It has left the list |
| Totals | Count up once | 0.7 s | Draws the eye to the main figure |
| Bars and scores | Grow once from the left | 0.5 s | Makes the comparison visible |
| Shipment | The truck drives to its present step | 0.7 s | Shows how far it is |
| Alerts bell | Swings once when something new arrives | 0.6 s | Noticeable without a sound |
| Buttons | Give way slightly when pressed | 0.1 s | The touch was felt |
| Login | The rows of the field grow once | 1 s | A greeting. The form can be used at once |

---

## 5. Look

- Light background and dark text, because a phone is hard to read in sunlight. Contrast is at least 4.5 to 1 for text.
- Text is at least 14 px, and "Large text" in the profile makes everything bigger.
- Buttons are at least 44 px high.
- Turmeric yellow is only used for "this needs you". Green, yellow and red are always shown with a word and a sign, never by colour alone.
- The fonts of the phone are used. They load at once and also contain Telugu and Hindi letters for later translations.
- Pages are loaded one by one, so the first page appears sooner on a weak connection. The login and the farmer home page load 181 to 186 kB (compressed) instead of 278 kB. Charts are loaded only when they are shown.

---

## 6. Decided while building

- **Offers:** the farmer sees new offers without loading the page again. After "Accept", a window with a tick shows the total and the phone number. "Remove" asks first when offers are waiting.
- **Markets:** a "Find a market" link starts the comparison by itself. The place with the most money left after all costs comes first. It is marked "Our suggestion", or selling at home is, if that leaves more. The cheapest truck is chosen first.
- **Weather:** advice is never cut off. If no rain is expected, a sentence replaces the empty chart.
- **Leaf photos:** the date is right in Indian time, and the reasons use plain words.
- **Login:** after the login the wanted page opens, but after "Log out" the home page.
- **Keyboard:** the first Tab key offers "Skip the menu". After a window closes, the focus returns to its button.

## 7. Checks on 31 December 2026

- All pages were opened in a browser as farmer and as broker, at 320 to 1280 px, also with large text and with animations off.
- One full trade was made in the app, from the request to the agreed deal. Shipments and ratings were checked too.
- Automated tests: 676 backend tests passed and 14 were skipped, 12 frontend tests passed.
- **Not checked:** a real phone, a real MongoDB database, live weather and Gemini.
