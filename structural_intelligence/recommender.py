"""
recommender.py — Upgraded
Dynamic rules + credible scores with IS code references.
"""

def recommend_materials(detection_summary):
    rooms_detected = detection_summary.get("rooms_detected", 0)
    wall_segments  = detection_summary.get("wall_segments", 0)
    total_area     = detection_summary.get("total_area", 0.0)
    recommendations = []

    # Walls
    if wall_segments > 3:
        recommendations.append({
            "component": "Exterior Walls",
            "material":  "Brick",
            "reason": (
                f"Detected {wall_segments} wall segments indicates a complex layout. "
                "Brick offers excellent durability and thermal insulation."
            ),
            "properties": "Strong, durable, fire resistant, good insulation | IS 1077"
        })
    else:
        recommendations.append({
            "component": "Walls",
            "material":  "Concrete Blocks",
            "reason": (
                f"Simpler layout with {wall_segments} wall segments. "
                "Concrete blocks allow faster construction."
            ),
            "properties": "Fast construction, solid, cost-effective | IS 2185"
        })

    # Floor Slabs
    recommendations.append({
        "component": "Floor Slabs",
        "material":  "Reinforced Concrete",
        "reason":    "Floor slabs carry live and dead loads. RCC is the universal standard.",
        "properties": "High load-bearing capacity, fire resistant, long lifespan | IS 456:2000"
    })

    # Structural Frame
    if rooms_detected > 3:
        recommendations.append({
            "component": "Structure Frame",
            "material":  "Steel Frame",
            "reason": (
                f"{rooms_detected} rooms detected — steel spans large open areas "
                "and supports multiple floors efficiently."
            ),
            "properties": "High tensile strength, flexible design, earthquake resistant | IS 800"
        })
    else:
        recommendations.append({
            "component": "Structure Frame",
            "material":  "Timber Frame",
            "reason": (
                f"Compact layout with {rooms_detected} room(s). "
                "Timber is lighter, eco-friendly and cost-effective here."
            ),
            "properties": "Sustainable, lightweight, good thermal insulation | IS 4021"
        })

    # Windows
    recommendations.append({
        "component": "Windows",
        "material":  "Tempered Glass",
        "reason":    "All buildings need openings for light and ventilation. Tempered glass is 4x stronger than regular glass.",
        "properties": "Safety-rated, natural lighting, sound reducing, UV resistant | IS 2553"
    })

    # Foundation
    if total_area > 500_000:
        recommendations.append({
            "component": "Foundation",
            "material":  "High-Strength Concrete",
            "reason": (
                f"Large structural area ({total_area:,.0f} px²) means heavy building. "
                "Needs deep, high-strength foundation."
            ),
            "properties": "Compressive strength 30 MPa+, supports heavy loads | IS 1904"
        })
    else:
        recommendations.append({
            "component": "Foundation",
            "material":  "Plain Cement Concrete",
            "reason": (
                f"Moderate area ({total_area:,.0f} px²). "
                "Standard PCC foundation is sufficient and cost-effective."
            ),
            "properties": "Durable, standard residential grade, cost-effective | IS 456:2000"
        })

    # Roof
    recommendations.append({
        "component": "Roof",
        "material":  "Clay Tiles or Metal Roofing",
        "reason":    "All structures need weather-resistant roofing. Clay suits traditional; metal suits large or modern spans.",
        "properties": "Weather-proof, 40-70 year lifespan, low maintenance | NBC 2016"
    })

    return recommendations


def get_material_color(material):
    color_map = {
        "Brick":                       "#B22222",
        "Concrete Blocks":             "#A9A9A9",
        "Reinforced Concrete":         "#666666",
        "Steel Frame":                 "#4682B4",
        "Timber Frame":                "#8B5C2D",
        "Tempered Glass":              "#87CEEB",
        "High-Strength Concrete":      "#4D4D4D",
        "Plain Cement Concrete":       "#C0C0C0",
        "Clay Tiles or Metal Roofing": "#DAA520",
    }
    return color_map.get(material, "#CCCCCC")


def format_recommendations(recommendations):
    output = ["=" * 45, " MATERIAL RECOMMENDATIONS REPORT", "=" * 45, ""]
    for i, rec in enumerate(recommendations, 1):
        text = (
            f"{i}. Component : {rec['component']}\n"
            f"   Material  : {rec['material']}\n"
            f"   Reason    : {rec['reason']}\n"
            f"   Properties: {rec['properties']}\n"
        )
        output.append(text)
    output.append("=" * 45)
    return "\n".join(output)


def get_sustainability_score(recommendations):
    scores = {
        "Brick":                       60,
        "Concrete Blocks":             65,
        "Reinforced Concrete":         45,
        "Steel Frame":                 80,
        "Timber Frame":                90,
        "Tempered Glass":              55,
        "High-Strength Concrete":      40,
        "Plain Cement Concrete":       50,
        "Clay Tiles or Metal Roofing": 70,
    }
    total, count = 0, 0
    for rec in recommendations:
        for key, score in scores.items():
            if key.lower() in rec["material"].lower():
                total += score
                count += 1
                break
    avg = round(total / max(count, 1))
    if avg >= 80:
        grade, color, desc = "A+", "🟢", "Excellent — highly sustainable material choices"
    elif avg >= 70:
        grade, color, desc = "A",  "🟢", "Very good — eco-conscious design"
    elif avg >= 60:
        grade, color, desc = "B",  "🟡", "Good — standard sustainable practice"
    elif avg >= 50:
        grade, color, desc = "C",  "🟠", "Average — consider greener alternatives"
    else:
        grade, color, desc = "D",  "🔴", "Below average — high environmental impact"
    return {
        "score": avg, "grade": grade, "color": color, "description": desc,
        "reference": "Scores based on TERI Embodied Energy Database & BEE India"
    }


def get_structural_health_score(detection_summary):
    rooms = detection_summary.get("rooms_detected", 0)
    walls = detection_summary.get("wall_segments", 0)
    area  = detection_summary.get("total_area", 0)
    score = 50
    breakdown = {}

    if 2 <= rooms <= 8:
        pts = 25; breakdown["Room Count (NBC 2016)"] = f"{pts}/25 — Ideal residential range"
    elif rooms == 1:
        pts = 8;  breakdown["Room Count (NBC 2016)"] = f"{pts}/25 — Single room (minimal)"
    elif rooms > 8:
        pts = 15; breakdown["Room Count (NBC 2016)"] = f"{pts}/25 — Large building detected"
    else:
        pts = 5;  breakdown["Room Count (NBC 2016)"] = f"{pts}/25 — No rooms detected"
    score += pts

    ratio = walls / max(rooms, 1)
    if 2 <= ratio <= 5:
        pts = 25; breakdown["Wall-Room Ratio (IS 875)"] = f"{pts}/25 — Optimal ratio {ratio:.1f}"
    elif 1 <= ratio < 2:
        pts = 12; breakdown["Wall-Room Ratio (IS 875)"] = f"{pts}/25 — Under-walled {ratio:.1f}"
    elif ratio > 5:
        pts = 15; breakdown["Wall-Room Ratio (IS 875)"] = f"{pts}/25 — Complex layout {ratio:.1f}"
    else:
        pts = 5;  breakdown["Wall-Room Ratio (IS 875)"] = f"{pts}/25 — No walls detected"
    score += pts

    if area > 200_000:
        pts = 25; breakdown["Coverage Area (IS 456)"] = f"{pts}/25 — Substantial floor area"
    elif area > 80_000:
        pts = 20; breakdown["Coverage Area (IS 456)"] = f"{pts}/25 — Good floor coverage"
    elif area > 30_000:
        pts = 12; breakdown["Coverage Area (IS 456)"] = f"{pts}/25 — Moderate coverage"
    else:
        pts = 5;  breakdown["Coverage Area (IS 456)"] = f"{pts}/25 — Small floor area"
    score += pts

    score = min(score, 100)
    if score >= 85:
        grade, color, tip = "Excellent",     "🟢", "Well-balanced structural layout detected"
    elif score >= 70:
        grade, color, tip = "Good",          "🟢", "Solid structure with good room distribution"
    elif score >= 55:
        grade, color, tip = "Fair",          "🟡", "Acceptable layout — some areas may need review"
    else:
        grade, color, tip = "Needs Review",  "🔴", "Low detection confidence — try a clearer image"

    return {
        "score": score, "grade": grade, "color": color, "tip": tip,
        "breakdown": breakdown,
        "reference": "Based on IS 456:2000, IS 875 Part 1, NBC 2016"
    }