"""
utils/room_classifier.py — FIX 3: Finer classification rules
"""

def classify_room(area, width, height):
    """
    FIX 3: Uses both area AND aspect ratio with tighter bands.
    No longer over-labels everything as Bedroom/Study.
    """
    aspect = max(width, height) / max(min(width, height), 1)

    # ── Very elongated → always a corridor
    if aspect > 3.5:
        return {"type": "Corridor / Hallway", "emoji": "🚪",
                "confidence": "High",
                "description": "Very elongated shape — hallway or corridor"}

    # ── Large spaces (>35k px²)
    if area > 35000:
        if aspect < 1.4:
            return {"type": "Living Room", "emoji": "🛋️",
                    "confidence": "High",
                    "description": "Large near-square space — main living area"}
        elif aspect < 2.2:
            return {"type": "Hall / Open Plan", "emoji": "🏛️",
                    "confidence": "High",
                    "description": "Large rectangular space — hall or open plan"}
        else:
            return {"type": "Corridor / Hallway", "emoji": "🚪",
                    "confidence": "High",
                    "description": "Very wide elongated space — main corridor"}

    # ── Medium-large (15k–35k px²)
    if area > 15000:
        if aspect < 1.3:
            return {"type": "Master Bedroom", "emoji": "🛏️",
                    "confidence": "High",
                    "description": "Large near-square room — master bedroom"}
        elif aspect < 2.0:
            return {"type": "Bedroom", "emoji": "🛏️",
                    "confidence": "High",
                    "description": "Medium rectangular room — standard bedroom"}
        else:
            return {"type": "Living / Dining", "emoji": "🍽️",
                    "confidence": "Medium",
                    "description": "Wide medium room — living or dining area"}

    # ── Medium (8k–15k px²)
    if area > 8000:
        if aspect > 2.5:
            return {"type": "Kitchen", "emoji": "🍳",
                    "confidence": "High",
                    "description": "Elongated medium room — typical kitchen"}
        elif aspect < 1.4:
            return {"type": "Bedroom", "emoji": "🛏️",
                    "confidence": "Medium",
                    "description": "Compact near-square room — bedroom"}
        else:
            return {"type": "Study / Office", "emoji": "💼",
                    "confidence": "Medium",
                    "description": "Medium room — study or home office"}

    # ── Small-medium (4k–8k px²)
    if area > 4000:
        if aspect > 2.2:
            return {"type": "Kitchen", "emoji": "🍳",
                    "confidence": "Medium",
                    "description": "Narrow small room — galley kitchen or utility"}
        elif aspect < 1.5:
            return {"type": "Bathroom", "emoji": "🚿",
                    "confidence": "High",
                    "description": "Small compact room — bathroom or WC"}
        else:
            return {"type": "Utility / Store", "emoji": "📦",
                    "confidence": "Medium",
                    "description": "Small room — utility or store room"}

    # ── Small (2k–4k px²)
    if area > 2000:
        if aspect < 1.6:
            return {"type": "WC / Bathroom", "emoji": "🚽",
                    "confidence": "High",
                    "description": "Very small compact space — toilet or WC"}
        else:
            return {"type": "Closet / Passage", "emoji": "🚶",
                    "confidence": "Medium",
                    "description": "Small narrow space — closet or passage"}

    # ── Tiny (<2k px²)
    return {"type": "Storage / Alcove", "emoji": "📦",
            "confidence": "Low",
            "description": "Very small space — storage or architectural feature"}


def classify_all_rooms(rooms_info):
    return [{**room, "classification": classify_room(room["area"], room["w"], room["h"])}
            for room in rooms_info]


def get_room_summary(classified_rooms):
    if not classified_rooms:
        return ["No rooms classified."]
    return [
        f"{r['classification']['emoji']} Room {r['id']}: **{r['classification']['type']}** "
        f"({r['area']//1000}k px²) — {r['classification']['description']}"
        for r in classified_rooms
    ]


def get_room_type_counts(classified_rooms):
    """Returns dict of {room_type: count} for the summary tags."""
    counts = {}
    for r in classified_rooms:
        t = r["classification"]["type"]
        counts[t] = counts.get(t, 0) + 1
    return counts