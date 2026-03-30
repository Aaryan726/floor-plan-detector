"""
validator.py
Checks if an uploaded image is likely a floor plan.
"""
import cv2
import numpy as np

def is_likely_floor_plan(image_array):
    gray     = cv2.cvtColor(image_array, cv2.COLOR_RGB2GRAY)
    h, w     = gray.shape
    img_area = h * w
    score    = 0
    reasons  = []
    tips     = []

    blurred     = cv2.GaussianBlur(gray, (5, 5), 0)
    edges       = cv2.Canny(blurred, 50, 150)
    edge_pixels = np.sum(edges > 0)
    edge_density = edge_pixels / img_area
    if 0.02 < edge_density < 0.30:
        score += 30
        reasons.append("✅ Good edge density — matches floor plan pattern")
    elif edge_density <= 0.02:
        reasons.append("⚠️ Very few edges — image may be too simple or blank")
        tips.append("Use a higher-contrast floor plan image")
    else:
        reasons.append("⚠️ Very high edge density — image may be too noisy or photographic")
        tips.append("Try a cleaner architectural drawing instead of a photo")

    lines = cv2.HoughLinesP(edges, rho=1, theta=np.pi/180,
                             threshold=50, minLineLength=30, maxLineGap=10)
    if lines is not None:
        total_lines = len(lines)
        straight    = 0
        for line in lines:
            x1, y1, x2, y2 = line[0]
            angle = 90 if x2 == x1 else abs(np.degrees(np.arctan2(y2-y1, x2-x1)))
            if angle < 10 or angle > 80:
                straight += 1
        straight_ratio = straight / max(total_lines, 1)
        if straight_ratio > 0.5:
            score += 35
            reasons.append(f"✅ {int(straight_ratio*100)}% straight lines — architectural drawing detected")
        elif straight_ratio > 0.25:
            score += 18
            reasons.append(f"⚠️ {int(straight_ratio*100)}% straight lines — partial match")
            tips.append("A top-down architectural drawing works best")
        else:
            reasons.append("❌ Few straight lines — may be a photo or sketch")
            tips.append("Use a digital floor plan image, not a photograph")
    else:
        reasons.append("❌ No lines detected — image may be blank or too dark")
        tips.append("Ensure the floor plan has clear black lines on white background")

    if len(image_array.shape) == 3:
        pixels    = image_array.reshape(-1, 3).astype(float)
        color_std = np.std(pixels, axis=0).mean()
        if color_std < 40:
            score += 20
            reasons.append("✅ Low color variation — matches monochrome floor plan")
        elif color_std < 80:
            score += 10
            reasons.append("⚠️ Moderate color — could be a colored floor plan")
        else:
            reasons.append("⚠️ High color variation — likely a photograph, not a drawing")
            tips.append("Floor plans work best as black-and-white or simple line drawings")

    aspect = w / max(h, 1)
    if 0.5 < aspect < 3.0:
        score += 15
        reasons.append("✅ Good aspect ratio for a floor plan")
    else:
        reasons.append("⚠️ Unusual aspect ratio — very tall or very wide image")
        tips.append("Standard floor plan proportions work best (landscape or square)")

    is_valid = score >= 40
    if score >= 70:
        verdict = "High confidence this is a floor plan"
    elif score >= 40:
        verdict = "Moderate confidence — results may vary"
    else:
        verdict = "Low confidence — this may not be a floor plan"
    return is_valid, score, verdict, reasons, tips


def get_confidence_warning(confidence, rect_count, contour_count):
    tips = []
    if contour_count > 80:
        tips.append("The image has too much detail/noise. Try a simpler line drawing.")
    if rect_count == 0:
        return ("error",
                "❌ No structural rooms detected. The system could not identify any rectangular rooms or spaces in this image.",
                ["Use a clean, high-contrast floor plan", "Ensure the image is not too dark or blurry",
                 "Try one of the sample floor plans below", "Black lines on white background work best"])
    if rect_count == 1:
        tips.append("Only 1 room detected — try a more complex floor plan for better results")
        return ("warning", f"⚠️ Only 1 room detected (confidence: {confidence}/100). Results may be limited.", tips)
    if confidence < 40:
        tips.append("Try uploading a cleaner, higher-resolution image")
        tips.append("Architectural drawings in PNG format give best results")
        return ("warning", f"⚠️ Low detection confidence ({confidence}/100). Found {rect_count} rooms but accuracy may be limited.", tips)
    if confidence < 65:
        return ("warning", f"⚠️ Medium confidence ({confidence}/100). Detected {rect_count} rooms — results are approximate.", tips)
    return ("success", f"✅ Detection successful! Found {rect_count} rooms with {confidence}/100 confidence.", [])