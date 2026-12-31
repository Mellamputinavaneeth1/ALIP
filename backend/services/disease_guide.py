"""
What the app says about each disease class of the model.

Signs and steps without chemicals come from Indian sources (NIPHM, NCIPM, TNAU,
PAU) and, where these say nothing, from foreign university pages. The sources
are listed in "reports/Leaf disease detection for farmers.md".

Products are only named if the row for that crop and that disease was seen by
eye in the government list. The number is the page of that list. No product
means that none was found, or that the app does not name it on purpose. There
are no doses, waiting days, yield losses or recovery times: the product label
decides, and there is no source for the rest. No agriculture expert has checked
this file yet.
"""

LIST_DATE = "30 September 2026"
FUNGICIDES = ("CIB&RC Major Uses of Pesticides, Fungicides",
              "https://ppqs.gov.in/sites/default/files/Fungicide%20MUP%20%20as%20on%2030.09.2026.pdf")
INSECTICIDES = ("CIB&RC Major Uses of Pesticides, Insecticides",
                "https://ppqs.gov.in/sites/default/files/MUP%20%28insecticide%29%20%2030.09.2026.pdf")

DISCLAIMER = "This is a computer's guess from a photo. It can be wrong. Check with an expert before you spray."
HELPLINE = {"name": "Kisan Call Centre", "number": "1800-180-1551", "hours": "6 am to 10 pm, every day"}
POISON_LINE = {"name": "National Poisons Information Centre", "number": "1800 116 117", "hours": "Day and night"}

# Shown in full whenever a product is named
SAFETY = [
    "Ask an expert to confirm the disease. Check that the label names your crop and this disease.",
    "Buy from a licensed shop, in a sealed pack, and take a bill.",
    "Look at the colour on the label. Red is the most dangerous, then yellow, blue and green.",
    "Wear gloves, a mask, goggles, full clothes and boots.",
    "Use only the amount on the label. Do not eat, drink or smoke.",
    "Do not spray in strong wind, against the wind, in hot sun, or just before or after rain.",
    "Keep children, pregnant people and animals away.",
    "Keep the spray away from bees, ponds and wells.",
    "Stay out of the field, and do not harvest, until the times on the label have passed.",
    "Never use the empty container again.",
    "If someone feels ill: stop, take off the clothes, wash with soap, and go to a hospital with the label.",
]

# Our own grading. No Indian source gives one.
URGENCY = {
    "today": "Ask an expert today. This disease can spread through a field in days.",
    "week": "Ask an expert this week.",
    "spreading": "Ask an expert if it spreads.",
    "before_spray": "Ask an expert before you use any spray.",
}

_ASK = "We found no approved product for this crop and disease in the government list. Ask your agriculture officer."
_VIRUS = "No chemical cures a plant virus."


def _entry(name, cause, urgency, signs, actions, prevention, products=(), ask=None, note=None):
    return {"name": name, "cause": cause, "urgency": urgency, "signs": signs, "actions": actions, "prevention": prevention,
            "products": [{"name": product, "page": page, "list": source[0], "url": source[1]} for product, page, source in products],
            "ask": ask, "note": note}


def _healthy(crop):
    return _entry(f"{crop} - Healthy", None, None, [],
                  ["Check upper and lower leaves again in a few days.", "Take a new photo if spots, curling or yellow areas appear."],
                  ["Keep the leaves dry when you water.", "Rotate crops.", "Remove old plant remains and weeds."],
                  note="A disease at an early stage can be missed.")


GUIDE = {
    "corn_cercospora_leaf_spot": _entry(
        "Corn - Gray Leaf Spot (Cercospora)", "fungus", "before_spray",
        ["Narrow tan or gray rectangles.", "The spots stop at the leaf veins.", "Lower leaves are affected first."],
        ["Check more plants, starting with the lower leaves.", "Show a leaf to an expert, because other leaf blights look similar."],
        ["Rotate with other crops.", "Plough in old plant remains.", "Choose partly resistant varieties."],
        ask=_ASK, note="In India this may be Maydis leaf blight, which ALIP does not know."),
    "corn_common_rust": _entry(
        "Corn - Common Rust", "fungus", "spreading",
        ["Brown, powdery spots.", "The spots are on both sides of the leaf.", "They turn darker as the crop ripens."],
        ["Remove Oxalis weeds, which also carry this rust.", "Check the plants nearby, above all before flowering."],
        ["Choose resistant varieties.", "Remove old plant remains."],
        [("Azoxystrobin 18.2% + cyproconazole 7.3% SC", 46, FUNGICIDES)]),
    "corn_northern_leaf_blight": _entry(
        "Corn - Northern (Turcicum) Leaf Blight", "fungus", "week",
        ["Long gray-green to tan spots, shaped like a cigar.", "Lower leaves are affected first.", "The spots grow together."],
        ["Check the lower leaves of more plants.", "Ask for advice soon if the crop has not flowered yet."],
        ["Bury old plant remains after harvest.", "Rotate crops.", "Choose resistant varieties."],
        [("Pyraclostrobin 20% WG", 26, FUNGICIDES), ("Azoxystrobin 18.2% + cyproconazole 7.3% SC", 46, FUNGICIDES)]),
    "corn_healthy": _healthy("Corn"),
    "pepper_bacterial_spot": _entry(
        "Pepper - Bacterial Spot", "bacteria", "week",
        ["Round spots that look wet at first.", "Brown centre with a yellow edge.", "Leaves turn yellow and fall."],
        ["Do not work among wet plants.", "Water at the base and keep the leaves dry.", "Clean your tools."],
        ["Use seed from healthy plants.", "Rotate crops.", "Remove weeds of the tomato and pepper family."],
        ask=_ASK),
    "pepper_healthy": _healthy("Pepper"),
    "potato_early_blight": _entry(
        "Potato - Early Blight", "fungus", "spreading",
        ["Dry, brown-black spots.", "Rings inside the spots, like a target.", "The spots grow together."],
        ["Remove badly affected leaves and take them out of the field.", "Keep the leaves dry when you water."],
        ["Plant healthy seed potatoes.", "Remove old plant remains.", "Rotate crops."],
        [("Mancozeb 75% WP", 18, FUNGICIDES), ("Chlorothalonil 75% WP", 7, FUNGICIDES)]),
    "potato_healthy": _healthy("Potato"),
    "potato_late_blight": _entry(
        "Potato - Late Blight", "water mould", "today",
        ["Wet-looking patches with a pale green edge, often at the leaf tip.", "White growth under the leaf on damp mornings.",
         "The patches turn brown or black quickly."],
        ["Check the whole field today.", "Stop overhead watering.", "Do not carry sick plants or tubers through the field."],
        ["Plant healthy seed potatoes.", "Remove leftover potatoes and plants.", "Choose resistant varieties."],
        [("Mancozeb 75% WP", 18, FUNGICIDES), ("Mandipropamid 23.4% SC", 19, FUNGICIDES),
         ("Cymoxanil 8% + mancozeb 64% WP", 60, FUNGICIDES)]),
    "tomato_bacterial_spot": _entry(  # the list has products, but also antibiotics with an unclear legal status
        "Tomato - Bacterial Spot", "bacteria", "week",
        ["Very small brown spots with a yellow edge.", "The centre can fall out and leave a hole.", "Rough, raised spots on green fruit."],
        ["Do not work among wet plants.", "Water at the base and keep the leaves dry.", "Clean your tools."],
        ["Use disease-free seed and seedlings.", "Rotate crops.", "Remove weeds of the tomato and pepper family."],
        ask="No product cures it. Ask your agriculture officer what is allowed."),
    "tomato_early_blight": _entry(
        "Tomato - Early Blight", "fungus", "spreading",
        ["Dark spots, on older leaves first.", "Rings inside the spots, like a target.", "Yellow leaf around the spots."],
        ["Remove the lowest sick leaves and take them out of the field.", "Water at the base and keep the leaves dry."],
        ["Support the plants and cover the soil.", "Remove old plant remains.", "Rotate crops."],
        [("Mancozeb 75% WG", 18, FUNGICIDES), ("Azoxystrobin 23% SC", 2, FUNGICIDES), ("Copper oxychloride 50% WP", 8, FUNGICIDES)]),
    "tomato_healthy": _healthy("Tomato"),
    "tomato_late_blight": _entry(
        "Tomato - Late Blight", "water mould", "today",
        ["Dark, wet-looking patches that grow fast.", "White growth, often under the leaf.", "Young leaves are affected too."],
        ["Check the whole field today.", "Take sick plants out of the field.", "Stop overhead watering."],
        ["Improve drainage.", "Rotate crops.", "Remove leftover tomato and potato plants."],
        [("Mancozeb 75% WP", 18, FUNGICIDES), ("Mandipropamid 23.4% SC", 19, FUNGICIDES),
         ("Cymoxanil 8% + mancozeb 64% WP", 60, FUNGICIDES)]),
    "tomato_leaf_mold": _entry(  # the list only has "grey leaf mould", which may be another disease
        "Tomato - Leaf Mold", "fungus", "spreading",
        ["Pale green or yellow spots on top of the leaf.", "Olive, velvety growth underneath.", "Most common in greenhouses."],
        ["Let in more air to lower the humidity.", "Remove sick plants and clean your tools."],
        ["Leave space between plants.", "Use clean seed.", "Rotate crops."],
        ask="More air helps most. Ask your agriculture officer which product is approved."),
    "tomato_mosaic_virus": _entry(
        "Tomato - Mosaic Virus", "virus", "week",
        ["Light and dark green pattern on the leaves.", "Small, narrow or twisted leaves.", "Pale, small plants."],
        ["Remove sick plants without touching healthy ones.", "Wash your hands and tools.", "Do not smoke or carry tobacco near the plants."],
        ["Use seed from healthy plants.", "Never plant sick seedlings.", "Do not plant after tobacco, potato, chilli or brinjal."],
        ask=_VIRUS),
    "tomato_septoria_leaf_spot": _entry(
        "Tomato - Septoria Leaf Spot", "fungus", "spreading",
        ["Many small spots.", "Gray centre with a dark edge, often with tiny black dots.", "Lower leaves are affected first."],
        ["Remove sick leaves and take them out of the field.", "Do not work among wet plants."],
        ["Remove old plant remains and weeds.", "Rotate crops.", "Keep the leaves dry when you water."],
        [("Azoxystrobin 4.8% + chlorothalonil 40% SC", 46, FUNGICIDES)]),
    "tomato_spider_mites": _entry(
        "Tomato - Spider Mites (Two-spotted)", "mites", "spreading",
        ["Tiny yellow specks on the leaves.", "Fine webs.", "Tiny moving dots under the leaf."],
        ["Rinse the underside of the leaves with a strong stream of water.", "Do not let the plants get too dry.",
         "Do not use malathion or pyrethroid sprays. They can make mites worse."],
        ["Keep dust low.", "Protect the insects that eat mites.", "Plant maize or sorghum around the field."],
        [("Fenazaquin 10% EC", 27, INSECTICIDES), ("Spiromesifen 22.9% SC", 48, INSECTICIDES)],
        note="Mites are tiny pests, not a disease. A fungicide does not help."),
    "tomato_target_spot": _entry(
        "Tomato - Target Spot", "fungus", "spreading",
        ["Tiny spots with a yellow edge.", "Some spots grow and get rings.", "Older, lower leaves are affected first."],
        ["Remove the lower sick leaves.", "Water at the base and keep the leaves dry."],
        ["Leave space between plants.", "Remove old plant remains.", "Do not plant next to old, sick crops."],
        ask=_ASK, note="It looks very much like early blight."),
    "tomato_yellow_leaf_curl_virus": _entry(
        "Tomato - Leaf Curl Virus", "virus", "week",
        ["Leaves curl and crinkle.", "The plant stays small and bushy.", "New leaves turn slightly yellow."],
        ["Remove sick plants early.", "Hang yellow sticky traps for whiteflies, which carry this virus."],
        ["Grow seedlings under insect nets.", "Never plant sick seedlings.", "Plant maize or sorghum around the field.",
         "Choose resistant varieties."],
        ask=f"{_VIRUS} Ask your agriculture officer how to control the whiteflies."),
}
