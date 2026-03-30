"""
detector.py — Wall-Line Based Room Detection
Returns exactly 6 values: (pil_image, contour_count, rect_count, rooms_info, confidence, conf_msg)

ROOT CAUSE FIX: Colored floor plans (pink/beige fill) fool area-based detectors.
This version detects DARK WALL LINES first, then finds rooms as enclosed regions between walls.
"""

import cv2
import numpy as np
from PIL import Image

ROOM_COLORS = {
    "large":  (220,  50,  50),
    "medium": ( 50, 180,  80),
    "small":  ( 50, 120, 220),
    "tiny":   (200, 150,  50),
}

ROOM_SIZE_LABELS = {
    "large":  "Large Zone",
    "medium": "Room",
    "small":  "Small Room",
    "tiny":   "Space",
}

def classify_size(area):
    if area > 30000:   return "large"
    elif area > 10000: return "medium"
    elif area > 3000:  return "small"
    else:              return "tiny"


def extract_wall_mask(cv_image):
    """
    Extract dark wall lines from a colored floor plan.
    Walls are always the DARKEST elements on the image.
    """
    gray = cv2.cvtColor(cv_image, cv2.COLOR_BGR2GRAY)

    # Method 1: Dark pixel threshold — walls are near-black lines
    _, dark_mask = cv2.threshold(gray, 100, 255, cv2.THRESH_BINARY_INV)

    # Method 2: Edge detection on each channel
    b, g, r = cv2.split(cv_image)
    edges_b = cv2.Canny(cv2.GaussianBlur(b, (3,3), 0), 30, 90)
    edges_g = cv2.Canny(cv2.GaussianBlur(g, (3,3), 0), 30, 90)
    edges_r = cv2.Canny(cv2.GaussianBlur(r, (3,3), 0), 30, 90)
    color_edges = cv2.bitwise_or(cv2.bitwise_or(edges_b, edges_g), edges_r)

    # Method 3: HSV saturation — walls have low saturation vs colored rooms
    hsv = cv2.cvtColor(cv_image, cv2.COLOR_BGR2HSV)
    sat = hsv[:, :, 1]
    val = hsv[:, :, 2]
    wall_hsv = cv2.bitwise_and(
        cv2.threshold(sat, 40, 255, cv2.THRESH_BINARY_INV)[1],
        cv2.threshold(val, 30, 255, cv2.THRESH_BINARY)[1]
    )

    combined = cv2.bitwise_or(dark_mask, color_edges)
    combined = cv2.bitwise_or(combined, wall_hsv)

    k = np.ones((3, 3), np.uint8)
    combined = cv2.morphologyEx(combined, cv2.MORPH_CLOSE, k, iterations=2)
    combined = cv2.morphologyEx(combined, cv2.MORPH_DILATE, k, iterations=1)

    return combined


def find_rooms_from_walls(wall_mask, cv_image, sensitivity=1.0):
    """
    Rooms are the enclosed colored regions BETWEEN walls.
    Use connected components on the inverted wall mask.
    """
    h, w = wall_mask.shape[:2]
    img_area = h * w

    min_room_area = img_area * 0.003
    max_room_area = img_area * 0.80

    room_interior = cv2.bitwise_not(wall_mask)

    k_open = np.ones((5, 5), np.uint8)
    room_interior = cv2.morphologyEx(room_interior, cv2.MORPH_OPEN, k_open)

    num_labels, labels, stats, centroids = cv2.connectedComponentsWithStats(
        room_interior, connectivity=8
    )

    rooms = []
    for label_id in range(1, num_labels):
        area = stats[label_id, cv2.CC_STAT_AREA]
        x    = stats[label_id, cv2.CC_STAT_LEFT]
        y    = stats[label_id, cv2.CC_STAT_TOP]
        rw   = stats[label_id, cv2.CC_STAT_WIDTH]
        rh   = stats[label_id, cv2.CC_STAT_HEIGHT]

        if area < min_room_area or area > max_room_area:
            continue

        aspect = max(rw, rh) / max(min(rw, rh), 1)
        if aspect > 6 / sensitivity:
            continue

        margin = int(min(h, w) * 0.02)
        if x <= margin and y <= margin and (x+rw) >= (w-margin) and (y+rh) >= (h-margin):
            continue

        rooms.append((float(area), x, y, rw, rh))

    return rooms


def find_rooms_hough_fallback(cv_image, sensitivity=1.0):
    """
    Fallback: detect rooms using Hough line grid.
    """
    gray = cv2.cvtColor(cv_image, cv2.COLOR_BGR2GRAY)
    h, w = gray.shape

    blurred = cv2.GaussianBlur(gray, (5, 5), 0)
    edges   = cv2.Canny(blurred, 20, 60)

    k = np.ones((3, 3), np.uint8)
    edges = cv2.dilate(edges, k, iterations=2)

    lines = cv2.HoughLinesP(
        edges, 1, np.pi / 180,
        threshold=int(50 / sensitivity),
        minLineLength=int(min(h, w) * 0.08),
        maxLineGap=30
    )

    h_positions = []
    v_positions = []

    if lines is not None:
        for line in lines:
            x1, y1, x2, y2 = line[0]
            angle = abs(np.degrees(np.arctan2(y2 - y1, x2 - x1)))
            if angle < 20 or angle > 160:
                h_positions.append((y1 + y2) // 2)
            elif 70 < angle < 110:
                v_positions.append((x1 + x2) // 2)

    h_positions = _cluster_lines(sorted(set(h_positions)), gap=h * 0.04)
    v_positions = _cluster_lines(sorted(set(v_positions)), gap=w * 0.04)

    pad = int(min(h, w) * 0.04)
    h_positions = [pad] + h_positions + [h - pad]
    v_positions = [pad] + v_positions + [w - pad]

    img_area = h * w
    min_area = img_area * 0.003

    rooms = []
    for i in range(len(h_positions) - 1):
        for j in range(len(v_positions) - 1):
            ry   = h_positions[i]
            rx   = v_positions[j]
            rh   = h_positions[i+1] - ry
            rw   = v_positions[j+1] - rx
            area = rw * rh

            if area < min_area:
                continue
            if max(rw, rh) / max(min(rw, rh), 1) > 7:
                continue

            roi = gray[ry:ry+rh, rx:rx+rw]
            if roi.size == 0:
                continue
            if np.mean(roi) > 250:
                continue

            rooms.append((float(area), rx, ry, rw, rh))

    return rooms


def _cluster_lines(lines, gap):
    if not lines:
        return []
    clusters = [[lines[0]]]
    for val in lines[1:]:
        if val - clusters[-1][-1] < gap:
            clusters[-1].append(val)
        else:
            clusters.append([val])
    return [int(np.mean(c)) for c in clusters]


def _deduplicate_rooms(rooms):
    rooms = sorted(rooms, key=lambda r: r[0], reverse=True)
    kept  = []
    for room in rooms:
        a, x1, y1, w1, h1 = room
        dominated = False
        for _, x2, y2, w2, h2 in kept:
            ix = max(0, min(x1+w1, x2+w2) - max(x1, x2))
            iy = max(0, min(y1+h1, y2+h2) - max(y1, y2))
            inter = ix * iy
            if w1*h1 > 0 and inter / (w1*h1) > 0.55:
                dominated = True
                break
        if not dominated:
            kept.append(room)
    return kept


def draw_detections(cv_image, rooms):
    annotated  = cv_image.copy()
    rect_count = 0
    rooms_info = []

    for (area, x, y, w, h) in rooms:
        x, y, w, h = int(x), int(y), int(w), int(h)
        rect_count += 1
        size_cat   = classify_size(w * h)
        color_rgb  = ROOM_COLORS[size_cat]
        color_bgr  = (color_rgb[2], color_rgb[1], color_rgb[0])
        label      = ROOM_SIZE_LABELS[size_cat]

        overlay = annotated.copy()
        cv2.rectangle(overlay, (x, y), (x+w, y+h), color_bgr, -1)
        cv2.addWeighted(overlay, 0.20, annotated, 0.80, 0, annotated)

        cv2.rectangle(annotated, (x, y), (x+w, y+h), color_bgr, 3)

        cx, cy = x + w // 2, y + h // 2
        off_x  = -5 if rect_count < 10 else -9
        cv2.circle(annotated, (cx, cy), 18, color_bgr, -1)
        cv2.circle(annotated, (cx, cy), 18, (255, 255, 255), 2)
        cv2.putText(annotated, str(rect_count), (cx + off_x, cy + 6),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 2)

        label_text = f"{label} #{rect_count}"
        (tw, th), _ = cv2.getTextSize(label_text, cv2.FONT_HERSHEY_SIMPLEX, 0.45, 1)
        label_y = max(y - 4, th + 8)
        cv2.rectangle(annotated,
                      (x, label_y - th - 6), (x + tw + 8, label_y + 2),
                      color_bgr, -1)
        cv2.putText(annotated, label_text, (x + 4, label_y - 2),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1)

        cv2.putText(annotated, f"{(w*h)//1000}k px",
                    (cx - 20, cy + 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.35, (255, 255, 255), 1)

        rooms_info.append({
            "id": rect_count,
            "x": x, "y": y, "w": w, "h": h,
            "area": w * h,
            "size_cat": size_cat,
        })

    return annotated, rect_count, rooms_info


def draw_legend(cv_image):
    img  = cv_image.copy()
    h, w = img.shape[:2]
    items = [
        ("Large Zone", ROOM_COLORS["large"]),
        ("Room",       ROOM_COLORS["medium"]),
        ("Small Room", ROOM_COLORS["small"]),
        ("Space",      ROOM_COLORS["tiny"]),
    ]
    box_x = 10
    box_y = h - (len(items) * 26 + 20)
    cv2.rectangle(img, (box_x-4, box_y-10), (box_x+145, h-6), (20,20,20), -1)
    cv2.rectangle(img, (box_x-4, box_y-10), (box_x+145, h-6), (80,80,80),  1)
    for i, (name, rgb) in enumerate(items):
        y_pos = box_y + i * 26
        bgr   = (rgb[2], rgb[1], rgb[0])
        cv2.rectangle(img, (box_x, y_pos), (box_x+18, y_pos+15), bgr, -1)
        cv2.putText(img, name, (box_x+24, y_pos+12),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.38, (210, 210, 210), 1)
    return img


def calculate_detection_confidence(rect_count, image_shape):
    if rect_count == 0:
        return 0, "No rooms detected — try increasing sensitivity"
    count_score = min(rect_count * 8, 40)
    multi_score = 30 if rect_count >= 3 else (15 if rect_count == 2 else 5)
    base_score  = 30
    confidence  = min(count_score + multi_score + base_score, 100)
    if confidence >= 75:   message = "High confidence — multiple rooms detected"
    elif confidence >= 50: message = "Medium confidence — results are approximate"
    elif confidence >= 25: message = "Low confidence — try a clearer image"
    else:                  message = "Very low confidence — please try a clearer image"
    return confidence, message


def run_full_detection(pil_image, sensitivity=1.0):
    """
    Main entry point. ALWAYS returns exactly 6 values:
    (PIL image, contour_count, rect_count, rooms_info, confidence, conf_message)
    """
    img_array = np.array(pil_image)
    cv_image  = cv2.cvtColor(img_array, cv2.COLOR_RGB2BGR)

    h, w = cv_image.shape[:2]

    max_dim = 1000
    scale   = 1.0
    if max(h, w) > max_dim:
        scale    = max_dim / max(h, w)
        cv_small = cv2.resize(cv_image, (int(w*scale), int(h*scale)))
    else:
        cv_small = cv_image.copy()

    # Step 1: Extract wall mask
    wall_mask = extract_wall_mask(cv_small)

    # Step 2: Find rooms as enclosed regions between walls
    rooms = find_rooms_from_walls(wall_mask, cv_small, sensitivity)

    # Step 3: Fallback if too few rooms
    if len(rooms) <= 1:
        rooms = find_rooms_hough_fallback(cv_small, sensitivity)

    # Step 4: Deduplicate
    rooms = _deduplicate_rooms(rooms)

    # Step 5: Scale back to original image size
    if scale != 1.0:
        rooms = [(a / (scale*scale), int(x/scale), int(y/scale),
                  int(rw/scale), int(rh/scale))
                 for (a, x, y, rw, rh) in rooms]

    # Step 6: Draw
    annotated, rect_count, rooms_info = draw_detections(cv_image, rooms)
    annotated = draw_legend(annotated)

    confidence, conf_msg = calculate_detection_confidence(rect_count, cv_image.shape)

    annotated_rgb = cv2.cvtColor(annotated, cv2.COLOR_BGR2RGB)
    result_pil    = Image.fromarray(annotated_rgb)

    return result_pil, len(rooms), rect_count, rooms_info, confidence, conf_msg