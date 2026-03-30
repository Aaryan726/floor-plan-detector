"""
utils/climate_advisor.py
Maps Indian cities to climate zones and gives material adaptation advice.
Reference: NBC 2016 Climate Zones, ECBC 2017
"""

CITY_CLIMATE_MAP = {
    # Hot & Dry
    "jaisalmer": "hot_dry", "bikaner": "hot_dry", "jodhpur": "hot_dry",
    "nagpur": "hot_dry",    "ahmedabad": "hot_dry", "rajkot": "hot_dry",
    "vadodara": "hot_dry",  "aurangabad": "hot_dry", "solapur": "hot_dry",
    "hyderabad": "hot_dry", "secunderabad": "hot_dry",
    # Hot & Humid
    "mumbai": "hot_humid",  "thane": "hot_humid", "navi mumbai": "hot_humid",
    "chennai": "hot_humid", "kochi": "hot_humid",  "thiruvananthapuram": "hot_humid",
    "kozhikode": "hot_humid", "mangaluru": "hot_humid",
    "kolkata": "hot_humid", "bhubaneswar": "hot_humid",
    "vishakhapatnam": "hot_humid", "vijayawada": "hot_humid",
    "coimbatore": "hot_humid", "madurai": "hot_humid",
    "surat": "hot_humid",   "guwahati": "hot_humid",
    # Composite (moderate)
    "delhi": "composite",   "new delhi": "composite", "noida": "composite",
    "gurgaon": "composite", "gurugram": "composite",
    "bengaluru": "composite", "bangalore": "composite", "pune": "composite",
    "jaipur": "composite",  "agra": "composite", "lucknow": "composite",
    "bhopal": "composite",  "indore": "composite",
    "chandigarh": "composite", "amritsar": "composite",
    "nashik": "composite",  "kolhapur": "composite",
    # Cold
    "shimla": "cold",       "dharamsala": "cold", "manali": "cold",
    "dehradun": "cold",     "srinagar": "cold",   "jammu": "cold",
    "gangtok": "cold",      "shillong": "cold",
}

CLIMATE_INFO = {
    "hot_dry": {
        "name":        "Hot & Dry Climate",
        "emoji":       "☀️",
        "color":       "#FF8C00",
        "description": "High temperatures, low humidity, intense solar radiation.",
        "wall_advice": "Thick brick / stone walls (high thermal mass) to buffer daytime heat.",
        "roof_advice": "Light-colored reflective roof coating. Avoid dark metal roofing.",
        "window_advice": "Small windows on east/west, larger on north. Use double glazing.",
        "foundation_advice": "Standard — soil stable in dry conditions.",
        "special": [
            "🌡️ Add 50mm insulation behind external walls (ECBC 2017 requirement)",
            "🪟 Use overhangs / chajjas of min 600mm on south-facing windows",
            "🎨 Paint exterior walls with white or light yellow (SRI > 78)",
            "💨 Cross-ventilation layout preferred — align rooms N-S",
        ],
        "avoid": ["Dark colored metal roofing", "Large unshaded west-facing glass"],
    },
    "hot_humid": {
        "name":        "Hot & Humid Climate",
        "emoji":       "💧",
        "color":       "#0099CC",
        "description": "High temperatures with high humidity. Monsoon-heavy rainfall.",
        "wall_advice": "AAC Blocks or Hollow Concrete Blocks — lightweight, moisture resistant.",
        "roof_advice": "Sloped roof mandatory for drainage. Galvalume or clay tiles preferred.",
        "window_advice": "Large openings for cross ventilation. Avoid sealed glazing systems.",
        "foundation_advice": "Waterproofed foundation — add bituminous coating at DPC level.",
        "special": [
            "💧 Mandatory DPC (Damp Proof Course) at all foundation walls",
            "🌧️ Roof slope minimum 1:3 for monsoon drainage",
            "🌿 Green roof or terrace garden reduces urban heat island effect",
            "🔵 Use waterproof coating on all external walls (Dr. Fixit or equivalent)",
            "💨 Maximize window area on windward side for cross-ventilation",
        ],
        "avoid": ["Timber Frame (rot risk)", "Unsealed concrete in contact with soil"],
    },
    "composite": {
        "name":        "Composite Climate",
        "emoji":       "🌤️",
        "color":       "#7CB342",
        "description": "Moderate conditions — warm summers, mild winters, seasonal variation.",
        "wall_advice": "Brick or AAC Blocks — balanced thermal mass for seasonal variation.",
        "roof_advice": "RCC flat roof with lime terracing, or metal deck with 50mm insulation.",
        "window_advice": "Double-glazed uPVC windows — balance heat gain and ventilation.",
        "foundation_advice": "Standard isolated or combined footing per IS 1904.",
        "special": [
            "🌡️ Insulate roof with 50mm EPS board under screed (ECBC 2017)",
            "🪟 Double-glazed windows with low-E coating on west and south faces",
            "🌿 Landscape with deciduous trees on west side for summer shading",
            "♻️ Rainwater harvesting recommended for seasonal rainfall",
        ],
        "avoid": ["Single-glazed large west-facing windows"],
    },
    "cold": {
        "name":        "Cold Climate",
        "emoji":       "❄️",
        "color":       "#5599FF",
        "description": "Cold winters with low temperatures. High insulation requirement.",
        "wall_advice": "Double brick / cavity walls with 75mm insulation (IS 3809).",
        "roof_advice": "Well-insulated RCC slab with 100mm EPS + waterproofing for snow load.",
        "window_advice": "Triple-glazed / double-glazed windows. Maximize south-facing glass.",
        "foundation_advice": "Deep foundation below frost line. Anti-frost concrete mix.",
        "special": [
            "❄️ All walls require minimum 75mm thermal insulation (IS 3809)",
            "🌞 Maximize south-facing glass area for passive solar heating",
            "🔒 Airtight construction — seal all joints with weather strips",
            "🏔️ Design for snow load as per IS 875 Part 4",
            "🌡️ Underfloor heating consideration for ground floor",
        ],
        "avoid": ["AAC Blocks without insulation", "Metal roofing without insulation"],
    },
}

def get_climate_for_city(city_name):
    """Returns climate zone string for city. Defaults to composite."""
    return CITY_CLIMATE_MAP.get(city_name.strip().lower(), "composite")

def get_climate_advice(city_name):
    """Returns full climate advice dict for the city."""
    zone = get_climate_for_city(city_name)
    info = CLIMATE_INFO[zone]
    return {"zone": zone, "city": city_name, **info}