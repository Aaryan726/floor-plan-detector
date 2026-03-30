"""
utils/seismic_zone.py
Maps Indian cities to IS 1893:2016 seismic zones.
Adjusts material recommendations based on earthquake risk.
"""

# IS 1893:2016 Seismic Zone Map — major Indian cities
CITY_ZONE_MAP = {
    # Zone V (Very High Risk)
    "guwahati": 5, "shillong": 5, "imphal": 5, "gangtok": 5,
    "srinagar": 5, "jammu": 5, "shimla": 5, "dharamsala": 5,
    "dehradun": 5, "rishikesh": 5, "haridwar": 5,
    # Zone IV (High Risk)
    "delhi": 4, "new delhi": 4, "noida": 4, "gurgaon": 4, "gurugram": 4,
    "chandigarh": 4, "ludhiana": 4, "amritsar": 4, "jalandhar": 4,
    "lucknow": 4, "agra": 4, "meerut": 4, "varanasi": 4,
    "patna": 4, "muzaffarpur": 4, "bhuj": 4, "rajkot": 4,
    "kochi": 4, "thiruvananthapuram": 4, "kozhikode": 4,
    "pune": 4, "nashik": 4, "kolhapur": 4,
    # Zone III (Moderate Risk)
    "mumbai": 3, "thane": 3, "navi mumbai": 3, "aurangabad": 3,
    "nagpur": 3, "amravati": 3, "solapur": 3,
    "bengaluru": 3, "bangalore": 3, "mysuru": 3, "mysore": 3,
    "hubli": 3, "dharwad": 3, "mangaluru": 3,
    "hyderabad": 3, "secunderabad": 3, "warangal": 3,
    "chennai": 3, "coimbatore": 3, "madurai": 3, "trichy": 3,
    "kolkata": 3, "howrah": 3, "durgapur": 3, "asansol": 3,
    "bhopal": 3, "indore": 3, "jabalpur": 3, "gwalior": 3,
    "raipur": 3, "bilaspur": 3,
    "bhubaneswar": 3, "cuttack": 3,
    "jaipur": 3, "jodhpur": 3, "kota": 3, "ajmer": 3,
    "ahmedabad": 3, "surat": 3, "vadodara": 3,
    # Zone II (Low Risk)
    "bikaner": 2, "jaisalmer": 2,
    "mangalore": 2, "bellary": 2,
    "vishakhapatnam": 2, "vijayawada": 2, "guntur": 2, "tirupati": 2,
    "salem": 2, "vellore": 2, "tiruchirappalli": 2,
    "ranchi": 2, "jamshedpur": 2,
}

ZONE_INFO = {
    5: {
        "name":        "Zone V — Very High Seismic Risk",
        "color":       "#FF2222",
        "emoji":       "🔴",
        "description": "Highest earthquake risk in India. IS 1893 mandates special ductile detailing.",
        "materials":   {
            "frame":       "Steel Frame (mandatory — IS 800, IS 1893)",
            "walls":       "Reinforced Brick Masonry with seismic bands",
            "foundation":  "Raft / Pile Foundation (M30 grade minimum)",
            "roof":        "RCC Slab (no heavy clay tiles — seismic load risk)",
        },
        "avoid":       ["Timber Frame", "Unreinforced Brick", "Heavy clay roof tiles"],
        "safety_score": 40,  # baseline safety without upgrades
    },
    4: {
        "name":        "Zone IV — High Seismic Risk",
        "color":       "#FF8800",
        "emoji":       "🟠",
        "description": "High earthquake risk. Ductile RCC frame required per IS 13920.",
        "materials":   {
            "frame":       "RCC Frame with ductile detailing (IS 13920)",
            "walls":       "Brick Masonry with RC bands at lintel & sill",
            "foundation":  "Combined / Raft Footing (M25 minimum)",
            "roof":        "RCC Flat Slab (preferred over sloped heavy roof)",
        },
        "avoid":       ["Timber Frame for multi-storey", "Unreinforced masonry"],
        "safety_score": 55,
    },
    3: {
        "name":        "Zone III — Moderate Seismic Risk",
        "color":       "#FFCC00",
        "emoji":       "🟡",
        "description": "Moderate earthquake risk. Standard RCC frame with IS 456 detailing.",
        "materials":   {
            "frame":       "RCC Frame (IS 456:2000)",
            "walls":       "Brick Masonry or AAC Blocks",
            "foundation":  "Isolated / Combined Footing (M20 minimum)",
            "roof":        "RCC Slab or Metal Deck Roofing",
        },
        "avoid":       ["Unreinforced stone masonry"],
        "safety_score": 70,
    },
    2: {
        "name":        "Zone II — Low Seismic Risk",
        "color":       "#44BB44",
        "emoji":       "🟢",
        "description": "Low earthquake risk. Standard construction practices apply.",
        "materials":   {
            "frame":       "RCC Frame or Load Bearing Brick",
            "walls":       "Brick / AAC Blocks / Concrete Blocks",
            "foundation":  "Isolated Footing (M20 grade)",
            "roof":        "Any standard roofing",
        },
        "avoid":       [],
        "safety_score": 88,
    },
}

def get_zone_for_city(city_name):
    """Returns zone number (2–5) for a city. Defaults to Zone III if unknown."""
    key = city_name.strip().lower()
    return CITY_ZONE_MAP.get(key, 3)

def get_zone_info(zone_number):
    """Returns full zone info dict."""
    return ZONE_INFO.get(zone_number, ZONE_INFO[3])

def get_seismic_safety_score(zone_number, detection_summary, recommendations):
    """
    Calculates a Seismic Safety Score (0–100).
    Based on zone baseline + structural layout bonus + material choice bonus.
    Reference: IS 1893:2016
    """
    info      = get_zone_info(zone_number)
    base      = info["safety_score"]
    rooms     = detection_summary.get("rooms_detected", 0)
    walls     = detection_summary.get("wall_segments", 0)
    bonus     = 0
    penalties = []
    rewards   = []

    # Wall-to-room ratio bonus (more walls relative to rooms = better lateral support)
    ratio = walls / max(rooms, 1)
    if ratio >= 3:
        bonus += 10
        rewards.append("Good wall-to-room ratio — adequate lateral support")
    elif ratio >= 1.5:
        bonus += 5
        rewards.append("Acceptable wall distribution")
    else:
        bonus -= 5
        penalties.append("Low wall-to-room ratio — may lack lateral stiffness")

    # Material bonus/penalty
    for rec in recommendations:
        mat = rec["material"].lower()
        if "steel frame" in mat:
            bonus += 8
            rewards.append("Steel Frame chosen — excellent seismic ductility")
            break
        elif "rcc frame" in mat or "reinforced concrete" in mat:
            bonus += 5
            rewards.append("RCC Frame — good seismic performance with proper detailing")
            break
        elif "timber" in mat:
            bonus -= 8
            penalties.append("Timber Frame — not recommended for high seismic zones")
            break

    # Check for avoided materials
    avoid_list = info["avoid"]
    for rec in recommendations:
        for avoid in avoid_list:
            if avoid.lower() in rec["material"].lower():
                bonus -= 5
                penalties.append(f"Warning: '{rec['material']}' is not recommended for {info['name']}")

    final_score = min(max(base + bonus, 0), 100)
    if final_score >= 80:
        grade, color = "Safe",          "🟢"
    elif final_score >= 65:
        grade, color = "Acceptable",    "🟡"
    elif final_score >= 50:
        grade, color = "Needs Review",  "🟠"
    else:
        grade, color = "High Risk",     "🔴"

    return {
        "score":     final_score,
        "grade":     grade,
        "color":     color,
        "zone":      zone_number,
        "zone_name": info["name"],
        "zone_color": info["color"],
        "zone_emoji": info["emoji"],
        "rewards":   rewards,
        "penalties": penalties,
        "recommended_materials": info["materials"],
        "avoid":     info["avoid"],
        "reference": "IS 1893:2016, IS 13920:2016, IS 456:2000",
    }