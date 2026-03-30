"""
utils/summary_generator.py
Generates executive summary and pitch text from analysis results.
"""

def generate_executive_summary(detection_summary, recommendations,
                                cost_data, health_score, eco_score,
                                seismic_data=None, climate_info=None,
                                city_name=None):
    """
    Generates a professional 3-sentence executive summary.
    Suitable for the 'Generate Summary' button output.
    """
    rooms      = detection_summary.get("rooms_detected", 0)
    walls      = detection_summary.get("wall_segments", 0)
    sqft       = cost_data.get("sqft_area", 0)
    grand_low  = cost_data["grand_total"]["low"]
    grand_high = cost_data["grand_total"]["high"]

    # Format cost
    def fmt(amt):
        if amt >= 10_000_000: return f"₹{amt/10_000_000:.1f} Cr"
        elif amt >= 100_000:  return f"₹{amt/100_000:.1f} L"
        else:                 return f"₹{amt:,.0f}"

    top_material = recommendations[0]["material"] if recommendations else "Brick"
    frame_mat    = next((r["material"] for r in recommendations if "Frame" in r["component"]), "RCC Frame")

    # Sentence 1 — What was detected
    s1 = (f"This floor plan contains **{rooms} detected rooms** across an estimated "
          f"**{sqft:.0f} sq ft**, with {walls} structural wall lines identified "
          f"by the OpenCV analysis pipeline.")

    # Sentence 2 — What is recommended and why
    s2 = (f"Based on the structural layout, **{top_material}** is recommended for exterior "
          f"walls and **{frame_mat}** for the structural frame, "
          f"with a projected total construction cost of **{fmt(grand_low)} – {fmt(grand_high)}**.")

    # Sentence 3 — Scores + seismic/climate if available
    score_str = (f"The project scores **{health_score['score']}/100** on structural health "
                 f"(IS 456:2000 / NBC 2016) and **{eco_score['score']}/100** on sustainability "
                 f"(TERI Embodied Energy Database)")
    if seismic_data:
        score_str += (f", with a seismic safety rating of **{seismic_data['score']}/100** "
                      f"for {seismic_data['zone_name']} ({seismic_data['reference']})")
    if climate_info and city_name:
        score_str += f" — adapted for **{climate_info['name']}** conditions in {city_name.title()}"
    s3 = score_str + "."

    return f"{s1}\n\n{s2}\n\n{s3}"


def generate_pitch_text(detection_summary, recommendations, cost_data,
                        health_score, eco_score, city_name=None):
    """
    Generates a 2-minute pitch script for the project demo.
    """
    rooms     = detection_summary.get("rooms_detected", 0)
    sqft      = cost_data.get("sqft_area", 0)
    gl        = cost_data["grand_total"]["low"]
    gh        = cost_data["grand_total"]["high"]

    def fmt(amt):
        if amt >= 100_000: return f"₹{amt/100_000:.1f} Lakh"
        return f"₹{amt:,.0f}"

    city_str = f" in {city_name.title()}" if city_name else ""

    pitch = f"""**🎤 2-Minute Demo Pitch Script**

*"Good morning/afternoon. I'd like to present the Autonomous Structural Intelligence System."*

**What it does:**
Our system takes any floor plan image — a photo, a scan, a screenshot — and in under 30 seconds delivers a complete structural analysis: room detection, material recommendations, cost estimates, and a 3D building model.

**What we found in this floor plan{city_str}:**
The system detected {rooms} distinct structural spaces across approximately {sqft:.0f} square feet. Using rule-based OpenCV analysis referencing IS 456:2000, IS 875, and NBC 2016, it recommended {recommendations[0]['material'] if recommendations else 'Brick'} for exterior walls, with a total project cost estimate of {fmt(gl)} to {fmt(gh)}.

**What makes this unique:**
Three things set this apart from anything available today:
First — it works on a photograph of a floor plan, not a CAD file.
Second — it references actual Indian engineering standards: IS codes and NBC 2016.
Third — it generates seismic safety scores adapted to the city's earthquake zone under IS 1893.

**No subscription. No BIM software. No technical drawings required.**

*"Thank you."*"""
    return pitch