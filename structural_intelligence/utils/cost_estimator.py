"""
utils/cost_estimator.py — FIX 4: Timestamped report filenames added
"""
from datetime import datetime

MATERIAL_COSTS = {
    "Brick":                       {"unit": "per sq ft of wall",       "low": 45,  "high": 70,  "note": "First-class modular brick with cement mortar"},
    "Concrete Blocks":             {"unit": "per sq ft of wall",       "low": 38,  "high": 60,  "note": "AAC blocks with jointing mortar"},
    "Reinforced Concrete":         {"unit": "per sq ft of slab",       "low": 180, "high": 280, "note": "M25 grade concrete with Fe415 steel"},
    "Steel Frame":                 {"unit": "per sq ft",               "low": 220, "high": 380, "note": "Structural steel IS 2062"},
    "Timber Frame":                {"unit": "per sq ft",               "low": 90,  "high": 160, "note": "Seasoned hardwood or engineered timber"},
    "Tempered Glass":              {"unit": "per sq ft",               "low": 85,  "high": 140, "note": "6mm tempered safety glass"},
    "High-Strength Concrete":      {"unit": "per sq ft of foundation", "low": 150, "high": 250, "note": "M30 grade for heavy structures"},
    "Plain Cement Concrete":       {"unit": "per sq ft of foundation", "low": 80,  "high": 130, "note": "M20 grade for standard residential"},
    "Clay Tiles or Metal Roofing": {"unit": "per sq ft of roof",       "low": 55,  "high": 110, "note": "Clay tiles or Galvalume sheet roofing"},
}

OVERHEAD = {
    "Labour":         0.30,
    "Contractor Fee": 0.12,
    "Electrical":     0.08,
    "Plumbing":       0.07,
    "Finishing":      0.15,
}

PIXEL_TO_SQFT = 0.0008

def get_report_filename(prefix="structural_report", ext="txt"):
    """FIX 4: Returns timestamped filename e.g. structural_report_2026-03-30_0338.txt"""
    ts = datetime.now().strftime("%Y-%m-%d_%H%M")
    return f"{prefix}_{ts}.{ext}"

def estimate_real_area(pixel_area):
    return max(1, pixel_area * PIXEL_TO_SQFT)

def estimate_costs(recommendations, detection_summary):
    pixel_area = detection_summary.get("total_area", 50000)
    sqft_area  = estimate_real_area(pixel_area)
    rooms      = max(1, detection_summary.get("rooms_detected", 2))
    breakdown, total_low, total_high = [], 0, 0

    for rec in recommendations:
        material = rec["material"]
        comp     = rec["component"]
        if material not in MATERIAL_COSTS:
            material = next((k for k in MATERIAL_COSTS if k.lower() in material.lower()), None)
            if not material:
                continue
        cd  = MATERIAL_COSTS[material]
        qty = (sqft_area*0.35 if "Wall" in comp else
               sqft_area      if "Slab" in comp or "Floor" in comp else
               sqft_area*0.20 if "Frame" in comp else
               rooms * 25     if "Window" in comp else
               sqft_area*1.1  if "Foundation" in comp else
               sqft_area*1.05 if "Roof" in comp else
               sqft_area*0.15)
        cl, ch = round(qty * cd["low"]), round(qty * cd["high"])
        breakdown.append({"component": comp, "material": rec["material"],
                          "quantity": round(qty, 1), "unit": cd["unit"],
                          "cost_low": cl, "cost_high": ch, "note": cd["note"]})
        total_low += cl;  total_high += ch

    ovhd, ol_total, oh_total = {}, 0, 0
    for label, pct in OVERHEAD.items():
        ol, oh = round(total_low * pct), round(total_high * pct)
        ovhd[label] = {"low": ol, "high": oh}
        ol_total += ol;  oh_total += oh

    gl, gh = total_low + ol_total, total_high + oh_total
    return {
        "sqft_area":          round(sqft_area, 1),
        "material_breakdown": breakdown,
        "overhead_breakdown": ovhd,
        "materials_total":    {"low": total_low,  "high": total_high},
        "overhead_total":     {"low": ol_total,    "high": oh_total},
        "grand_total":        {"low": gl,           "high": gh},
        "cost_per_sqft":      {"low": round(gl / max(sqft_area,1)),
                               "high": round(gh / max(sqft_area,1))},
    }

def format_inr(amount):
    if amount >= 10_000_000: return f"₹{amount/10_000_000:.2f} Cr"
    elif amount >= 100_000:  return f"₹{amount/100_000:.2f} L"
    else:                    return f"₹{amount:,.0f}"