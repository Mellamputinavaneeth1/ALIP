"""
The only region table in ALIP. Every module must read regions from here.

The first 45 rows are the regions offered on the Demand Analysis screen. The
last 6 were already supported by the ranking or alert code, so they are kept.

Coordinates are approximate city or district centres. Population density
(people per sq km), region type, market size and primary crops are planning
estimates, not official statistics. Replace them with sourced figures before
quoting them in a report.
"""

from typing import Optional

_U, _S, _R = "urban", "semi-urban", "rural"

# name: (lat, lng, state, population_density, region_type, market_size, primary_crops)
_ROWS = {
    # Telangana
    "Hyderabad":    (17.3850, 78.4867, "Telangana", 18480, _U, "large", ["rice", "maize", "cotton"]),
    "Warangal":     (17.9784, 79.5941, "Telangana", 3100, _S, "medium", ["rice", "cotton", "maize"]),
    "Karimnagar":   (18.4386, 79.1288, "Telangana", 2900, _S, "medium", ["rice", "cotton", "maize"]),
    "Nizamabad":    (18.6725, 78.0941, "Telangana", 2700, _S, "medium", ["rice", "maize", "soybean"]),
    "Khammam":      (17.2473, 80.1514, "Telangana", 2100, _R, "small", ["rice", "cotton", "maize"]),
    "Nalgonda":     (17.0575, 79.2684, "Telangana", 2200, _S, "medium", ["rice", "cotton"]),
    "Mahabubnagar": (16.7375, 78.0081, "Telangana", 2000, _S, "medium", ["cotton", "maize", "groundnut"]),
    "Adilabad":     (19.6641, 78.5320, "Telangana", 1500, _R, "small", ["cotton", "soybean"]),
    "Medak":        (18.0453, 78.2608, "Telangana", 1400, _R, "small", ["rice", "maize", "cotton"]),
    "Rangareddy":   (17.2000, 78.3000, "Telangana", 3500, _S, "medium", ["maize", "cotton", "rice"]),
    # Andhra Pradesh
    "Vijayawada":    (16.5062, 80.6480, "Andhra Pradesh", 10100, _U, "large", ["rice", "sugarcane", "cotton"]),
    "Guntur":        (16.3067, 80.4365, "Andhra Pradesh", 4600, _S, "medium", ["cotton", "chilli", "rice"]),
    "Kurnool":       (15.8281, 78.0373, "Andhra Pradesh", 2800, _S, "medium", ["cotton", "groundnut", "maize"]),
    "Anantapur":     (14.6819, 77.6006, "Andhra Pradesh", 1750, _R, "small", ["groundnut", "cotton", "maize"]),
    "Tirupati":      (13.6288, 79.4192, "Andhra Pradesh", 3600, _S, "medium", ["rice", "groundnut", "sugarcane"]),
    "Visakhapatnam": (17.6868, 83.2185, "Andhra Pradesh", 7000, _U, "large", ["rice", "sugarcane"]),
    "Rajahmundry":   (17.0005, 81.8040, "Andhra Pradesh", 3900, _S, "medium", ["rice", "sugarcane", "coconut"]),
    "Eluru":         (16.7107, 81.0952, "Andhra Pradesh", 3300, _S, "medium", ["rice", "sugarcane", "maize"]),
    "Nellore":       (14.4426, 79.9865, "Andhra Pradesh", 3050, _S, "medium", ["rice", "sugarcane"]),
    "Ongole":        (15.5057, 80.0499, "Andhra Pradesh", 2700, _S, "medium", ["rice", "cotton"]),
    "Kadapa":        (14.4674, 78.8241, "Andhra Pradesh", 2600, _S, "medium", ["groundnut", "rice", "cotton"]),
    "Srikakulam":    (18.2949, 83.8938, "Andhra Pradesh", 2000, _R, "small", ["rice", "groundnut"]),
    "Kakinada":      (16.9891, 82.2475, "Andhra Pradesh", 4000, _S, "medium", ["rice", "coconut", "sugarcane"]),
    "Chittoor":      (13.2172, 79.1003, "Andhra Pradesh", 2400, _S, "medium", ["groundnut", "tomato", "sugarcane"]),
    "Machilipatnam": (16.1875, 81.1389, "Andhra Pradesh", 2500, _S, "small", ["rice"]),
    # Maharashtra
    "Mumbai":     (19.0760, 72.8777, "Maharashtra", 20667, _U, "large", ["rice", "vegetables", "mango"]),
    "Pune":       (18.5204, 73.8567, "Maharashtra", 5600, _U, "large", ["sugarcane", "wheat", "grapes"]),
    "Nagpur":     (21.1458, 79.0882, "Maharashtra", 4700, _U, "large", ["cotton", "soybean", "orange"]),
    "Nashik":     (19.9975, 73.7898, "Maharashtra", 5000, _U, "large", ["onion", "grapes", "tomato"]),
    "Aurangabad": (19.8762, 75.3433, "Maharashtra", 4500, _U, "medium", ["cotton", "maize", "soybean"]),
    # Tamil Nadu and Karnataka
    "Chennai":    (13.0827, 80.2707, "Tamil Nadu", 26903, _U, "large", ["rice", "groundnut", "sugarcane"]),
    "Coimbatore": (11.0168, 76.9558, "Tamil Nadu", 7200, _U, "large", ["cotton", "maize", "banana"]),
    "Madurai":    (9.9252, 78.1198, "Tamil Nadu", 6500, _U, "large", ["rice", "cotton", "banana"]),
    "Bangalore":  (12.9716, 77.5946, "Karnataka", 4378, _U, "large", ["ragi", "maize", "tomato"]),
    "Mysore":     (12.2958, 76.6394, "Karnataka", 5500, _U, "medium", ["rice", "ragi", "sugarcane"]),
    # Northern, central, eastern and western India
    "Delhi":     (28.6139, 77.2090, "Delhi", 11300, _U, "large", ["wheat", "vegetables"]),
    "Lucknow":   (26.8467, 80.9462, "Uttar Pradesh", 6900, _U, "large", ["wheat", "rice", "sugarcane"]),
    "Jaipur":    (26.9124, 75.7873, "Rajasthan", 6400, _U, "large", ["wheat", "barley", "mustard"]),
    "Indore":    (22.7196, 75.8577, "Madhya Pradesh", 5200, _U, "large", ["wheat", "soybean", "maize"]),
    "Bhopal":    (23.2599, 77.4126, "Madhya Pradesh", 3400, _U, "large", ["wheat", "soybean", "rice"]),
    "Kolkata":   (22.5726, 88.3639, "West Bengal", 24252, _U, "large", ["rice", "jute", "vegetables"]),
    "Patna":     (25.5941, 85.1376, "Bihar", 1800, _U, "medium", ["rice", "wheat", "maize"]),
    "Raipur":    (21.2514, 81.6296, "Chhattisgarh", 4500, _U, "medium", ["rice"]),
    "Ahmedabad": (23.0225, 72.5714, "Gujarat", 9800, _U, "large", ["cotton", "groundnut", "wheat"]),
    "Surat":     (21.1702, 72.8311, "Gujarat", 13000, _U, "large", ["sugarcane", "cotton", "rice"]),
    # Supported by earlier code, not on the documented list of 45
    "Ludhiana":  (30.9010, 75.8573, "Punjab", 8000, _U, "large", ["wheat", "rice", "maize"]),
    "Amritsar":  (31.6340, 74.8723, "Punjab", 7000, _U, "large", ["wheat", "rice"]),
    "Jodhpur":   (26.2389, 73.0243, "Rajasthan", 4500, _U, "medium", ["wheat", "mustard"]),
    "Kochi":     (9.9312, 76.2673, "Kerala", 6300, _U, "large", ["coconut", "rice", "banana"]),
    "Thiruvananthapuram": (8.5241, 76.9366, "Kerala", 4500, _U, "large", ["coconut", "banana"]),
    "Varanasi":  (25.3176, 82.9739, "Uttar Pradesh", 9000, _U, "large", ["wheat", "rice", "sugarcane"]),
}

REGIONS = {
    name: {
        "lat": lat, "lng": lng, "state": state,
        "population_density": density, "region_type": region_type,
        "primary_crops": crops, "market_size": market_size,
    }
    for name, (lat, lng, state, density, region_type, market_size, crops) in _ROWS.items()
}

REGION_ALIASES = {
    "bengaluru": "Bangalore",
    "mysuru": "Mysore",
    "bombay": "Mumbai",
    "madras": "Chennai",
    "calcutta": "Kolkata",
    "cochin": "Kochi",
    "trivandrum": "Thiruvananthapuram",
    "vizag": "Visakhapatnam",
    "rajamahendravaram": "Rajahmundry",
    "cuddapah": "Kadapa",
    "ananthapur": "Anantapur",
    "ranga reddy": "Rangareddy",
    "mahbubnagar": "Mahabubnagar",
    "new delhi": "Delhi",
    "banaras": "Varanasi",
    "chhatrapati sambhajinagar": "Aurangabad",
}

# Used when a listing names a whole state instead of a city.
STATE_TO_REFERENCE_REGION = {
    "telangana": "hyderabad",
    "andhra pradesh": "vijayawada",
    "tamil nadu": "chennai",
    "karnataka": "bangalore",
    "maharashtra": "pune",
    "punjab": "ludhiana",
    "uttar pradesh": "lucknow",
    "kerala": "kochi",
    "rajasthan": "jaipur",
    "west bengal": "kolkata",
    "gujarat": "ahmedabad",
    "madhya pradesh": "bhopal",
    "bihar": "patna",
    "chhattisgarh": "raipur",
}

# All Indian states and Delhi, in lowercase.
STATES = frozenset({
    "andhra pradesh", "arunachal pradesh", "assam", "bihar", "chhattisgarh", "delhi",
    "goa", "gujarat", "haryana", "himachal pradesh", "jharkhand", "karnataka",
    "kerala", "madhya pradesh", "maharashtra", "manipur", "meghalaya", "mizoram",
    "nagaland", "odisha", "punjab", "rajasthan", "sikkim", "tamil nadu",
    "telangana", "tripura", "uttar pradesh", "uttarakhand", "west bengal",
})

_BY_LOWER_NAME = {name.lower(): name for name in REGIONS}


def resolve_region(name: Optional[str]) -> Optional[str]:
    """Return the standard region name, or None if the region is unknown.

    Accepts any letter case, known aliases and a trailing state or country
    ("Guntur, Andhra Pradesh"). It never guesses from part of a name.
    """
    key = (name or "").split(",")[0].strip().lower()
    return _BY_LOWER_NAME.get(key) or REGION_ALIASES.get(key)
