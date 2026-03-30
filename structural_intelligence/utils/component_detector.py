"""
utils/component_detector.py
Detects building components from floor plan images using image processing.
Components: Walls, Rooms, Windows, Doors, Stairs, Columns
Reference: Geometric analysis based on architectural drawing conventions
"""

import cv2
import numpy as np


# ── Color map for drawing each component ─────────────────────────────────────
COMPONENT_COLORS = {
    "wall":    (40,  40,  40),   # near-black
    "room":    (50,  180, 80),   # green
    "window":  (0,   200, 255),  # cyan
    "door":    (255, 140, 0),    # orange
    "stair":   (180, 0,   255),  # purple
    "column":  (255, 60,  60),   # red
}

COMPONENT_LABELS = {
    "wall":   "Wall",
    "room":   "Room",
    "window": "Window",
    "door":   "Door",
    "stair":  "Stair",
    "column": "Column",
}


# ════════════════════════════════════════════════════════════════════════
# 1. WALL DETECTION  (long horizontal / vertical Hough lines)
# ════════════════════════════════════════════════════════════════════════
def detect_walls(gray):
    """
    Returns list of wall line segments [(x1,y1,x2,y2), ...].
    Uses Hough probabilistic line transform on a thinned edge image.
    """
    blurred = cv2.GaussianBlur(gray, (3, 3), 0)
    edges   = cv2.Canny(blurred, 30, 100)

    lines = cv2.HoughLinesP(
        edges,
        rho=1,
        theta=np.pi / 180,
        threshold=80,
        minLineLength=40,
        maxLineGap=12
    )

    walls = []
    if lines is None:
        return walls

    for line in lines:
        x1, y1, x2, y2 = line[0]
        angle = (abs(np.degrees(np.arctan2(y2 - y1, x2 - x1)))
                 if x2 != x1 else 90)
        # Keep only structural (horizontal or vertical) lines
        if angle < 15 or angle > 75:
            length = np.hypot(x2 - x1, y2 - y1)
            if length > 35:
                walls.append((x1, y1, x2, y2))

    return walls


# ════════════════════════════════════════════════════════════════════════
# 2. ROOM DETECTION  (rectangular contours with min area)
# ════════════════════════════════════════════════════════════════════════
def detect_rooms(gray):
    """
    Returns list of room bounding boxes [(x,y,w,h), ...] with size category.
    """
    _, thresh = cv2.threshold(gray, 0, 255,
                              cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    kernel  = np.ones((5, 5), np.uint8)
    closed  = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, kernel)
    contours, _ = cv2.findContours(closed,
                                   cv2.RETR_EXTERNAL,
                                   cv2.CHAIN_APPROX_SIMPLE)

    rooms = []
    for cnt in contours:
        area = cv2.contourArea(cnt)
        if area < 3000:
            continue
        epsilon = 0.02 * cv2.arcLength(cnt, True)
        approx  = cv2.approxPolyDP(cnt, epsilon, True)
        if 4 <= len(approx) <= 8:
            x, y, w, h = cv2.boundingRect(approx)
            if w > 25 and h > 25:
                rooms.append({"x": x, "y": y, "w": w, "h": h, "area": w * h})

    # Remove duplicates (heavily overlapping boxes)
    rooms = _deduplicate_rects(rooms)
    return rooms


def _deduplicate_rects(rects, iou_thresh=0.5):
    kept = []
    for r in rects:
        dominated = False
        for k in kept:
            if _iou(r, k) > iou_thresh:
                dominated = True
                break
        if not dominated:
            kept.append(r)
    return kept


def _iou(a, b):
    ax1, ay1, ax2, ay2 = a["x"], a["y"], a["x"]+a["w"], a["y"]+a["h"]
    bx1, by1, bx2, by2 = b["x"], b["y"], b["x"]+b["w"], b["y"]+b["h"]
    ix = max(0, min(ax2, bx2) - max(ax1, bx1))
    iy = max(0, min(ay2, by2) - max(ay1, by1))
    inter = ix * iy
    union = a["w"]*a["h"] + b["w"]*b["h"] - inter
    return inter / max(union, 1)


# ════════════════════════════════════════════════════════════════════════
# 3. WINDOW DETECTION  (short gap on a wall line + parallel thin lines)
# ════════════════════════════════════════════════════════════════════════
def detect_windows(gray, walls):
    """
    Windows appear as short parallel double-lines on an outer wall.
    Strategy: scan wall segments for short sections of high edge density
    with a characteristic double-line pattern.
    Returns list of dicts {x, y, w, h, orientation}.
    """
    blurred = cv2.GaussianBlur(gray, (3, 3), 0)
    edges   = cv2.Canny(blurred, 20, 80)

    windows = []

    # Sliding window along each detected wall segment
    for (x1, y1, x2, y2) in walls:
        length = np.hypot(x2 - x1, y2 - y1)
        if length < 20:
            continue

        is_horizontal = abs(x2 - x1) > abs(y2 - y1)
        step = 8
        win_size = 30   # minimum window opening width (pixels)
        perpendicular = 12  # how far to look perpendicular to wall

        if is_horizontal:
            y_base = min(y1, y2)
            for x in range(min(x1, x2), max(x1, x2) - win_size, step):
                # Count edge pixels in a thin strip perpendicular to wall
                x_end = x + win_size
                strip = edges[
                    max(0, y_base - perpendicular):y_base + perpendicular,
                    x:x_end
                ]
                edge_density = np.sum(strip > 0) / max(strip.size, 1)
                # A window shows as dense edges (the frame lines)
                if 0.12 < edge_density < 0.55:
                    windows.append({
                        "x": x, "y": y_base - perpendicular // 2,
                        "w": win_size, "h": perpendicular,
                        "orientation": "horizontal"
                    })
        else:
            x_base = min(x1, x2)
            for y in range(min(y1, y2), max(y1, y2) - win_size, step):
                y_end = y + win_size
                strip = edges[
                    y:y_end,
                    max(0, x_base - perpendicular):x_base + perpendicular
                ]
                edge_density = np.sum(strip > 0) / max(strip.size, 1)
                if 0.12 < edge_density < 0.55:
                    windows.append({
                        "x": x_base - perpendicular // 2, "y": y,
                        "w": perpendicular, "h": win_size,
                        "orientation": "vertical"
                    })

    windows = _deduplicate_component_rects(windows)
    return windows[:20]   # cap at 20 to avoid noise


# ════════════════════════════════════════════════════════════════════════
# 4. DOOR DETECTION  (arc / quarter-circle contour near a wall gap)
# ════════════════════════════════════════════════════════════════════════
def detect_doors(gray):
    """
    Doors in floor plans are drawn as a line + quarter-circle arc.
    Strategy: detect circular arc contours with low solidity.
    Returns list of dicts {x, y, r, cx, cy}.
    """
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)
    edges   = cv2.Canny(blurred, 20, 80)
    contours, _ = cv2.findContours(edges,
                                   cv2.RETR_LIST,
                                   cv2.CHAIN_APPROX_SIMPLE)

    doors = []
    for cnt in contours:
        area = cv2.contourArea(cnt)
        if area < 200 or area > 15000:
            continue

        perimeter = cv2.arcLength(cnt, True)
        if perimeter < 20:
            continue

        # Circularity — a quarter circle has ~0.4–0.8
        circularity = 4 * np.pi * area / (perimeter ** 2)
        if not (0.3 < circularity < 0.85):
            continue

        # Solidity (area / convex hull area) — arc has low solidity
        hull    = cv2.convexHull(cnt)
        h_area  = cv2.contourArea(hull)
        solidity = area / max(h_area, 1)
        if not (0.25 < solidity < 0.75):
            continue

        # Aspect ratio of bounding rect — door arcs are roughly square
        x, y, w, h = cv2.boundingRect(cnt)
        aspect = max(w, h) / max(min(w, h), 1)
        if aspect > 2.5:
            continue

        r  = (w + h) // 4
        cx = x + w // 2
        cy = y + h // 2
        doors.append({"x": x, "y": y, "w": w, "h": h, "r": r,
                       "cx": cx, "cy": cy})

    # Deduplicate
    doors = _deduplicate_component_rects(doors)
    return doors[:15]


# ════════════════════════════════════════════════════════════════════════
# 5. STAIR DETECTION  (parallel lines with consistent spacing = steps)
# ════════════════════════════════════════════════════════════════════════
def detect_stairs(gray):
    """
    Stairs appear as a series of closely-spaced parallel lines.
    Strategy: find rectangular regions with high parallel-line density.
    Returns list of dicts {x, y, w, h, step_count, orientation}.
    """
    blurred = cv2.GaussianBlur(gray, (3, 3), 0)
    edges   = cv2.Canny(blurred, 30, 100)

    # Dilate to connect nearby parallel lines
    kernel_h = np.ones((1, 15), np.uint8)
    kernel_v = np.ones((15, 1), np.uint8)
    h_lines  = cv2.dilate(edges, kernel_h, iterations=1)
    v_lines  = cv2.dilate(edges, kernel_v, iterations=1)

    stairs = []

    for orientation, line_img in [("horizontal", h_lines),
                                   ("vertical",   v_lines)]:
        # Find contours of the dilated line regions
        contours, _ = cv2.findContours(line_img,
                                       cv2.RETR_EXTERNAL,
                                       cv2.CHAIN_APPROX_SIMPLE)
        for cnt in contours:
            x, y, w, h = cv2.boundingRect(cnt)
            area = w * h

            if area < 1500 or area > 80000:
                continue

            # Aspect ratio check — stair block is elongated in one direction
            aspect = max(w, h) / max(min(w, h), 1)
            if aspect < 1.8:
                continue

            # Count parallel lines inside the bounding box
            roi = edges[y:y+h, x:x+w]
            if orientation == "horizontal":
                # Project horizontally — each step = a peak in row sum
                row_sums   = np.sum(roi, axis=1).astype(float)
                normalized = row_sums / (np.max(row_sums) + 1)
                peaks      = np.sum(normalized > 0.3)
                step_count = max(1, peaks)
                if step_count < 3:
                    continue
            else:
                col_sums   = np.sum(roi, axis=0).astype(float)
                normalized = col_sums / (np.max(col_sums) + 1)
                peaks      = np.sum(normalized > 0.3)
                step_count = max(1, peaks)
                if step_count < 3:
                    continue

            stairs.append({
                "x": x, "y": y, "w": w, "h": h,
                "step_count": int(step_count),
                "orientation": orientation
            })

    stairs = _deduplicate_component_rects(stairs)
    return stairs[:8]


# ════════════════════════════════════════════════════════════════════════
# 6. COLUMN DETECTION  (small solid squares / circles at wall intersections)
# ════════════════════════════════════════════════════════════════════════
def detect_columns(gray):
    """
    Structural columns appear as small solid squares or circles,
    typically at wall intersections or room corners.
    Returns list of dicts {x, y, w, h, cx, cy, shape}.
    """
    _, thresh = cv2.threshold(gray, 0, 255,
                              cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    kernel = np.ones((3, 3), np.uint8)
    eroded = cv2.erode(thresh, kernel, iterations=1)

    contours, _ = cv2.findContours(eroded,
                                   cv2.RETR_LIST,
                                   cv2.CHAIN_APPROX_SIMPLE)

    columns = []
    for cnt in contours:
        area = cv2.contourArea(cnt)
        # Columns are small (50–800 px²) and compact
        if not (50 < area < 1200):
            continue

        x, y, w, h = cv2.boundingRect(cnt)
        aspect = max(w, h) / max(min(w, h), 1)
        # Must be roughly square
        if aspect > 2.0:
            continue

        # Solidity — columns are solid (filled)
        hull    = cv2.convexHull(cnt)
        h_area  = cv2.contourArea(hull)
        solidity = area / max(h_area, 1)
        if solidity < 0.70:
            continue

        # Circularity check — distinguish circle vs square
        perimeter    = cv2.arcLength(cnt, True)
        circularity  = 4 * np.pi * area / (perimeter ** 2)
        shape = "circle" if circularity > 0.75 else "square"

        cx = x + w // 2
        cy = y + h // 2
        columns.append({
            "x": x, "y": y, "w": w, "h": h,
            "cx": cx, "cy": cy, "shape": shape
        })

    columns = _deduplicate_component_rects(columns)
    return columns[:30]


# ════════════════════════════════════════════════════════════════════════
# HELPER — deduplicate component rectangles
# ════════════════════════════════════════════════════════════════════════
def _deduplicate_component_rects(items, dist_thresh=20):
    """Remove items whose centers are within dist_thresh pixels of each other."""
    kept = []
    for item in items:
        cx = item.get("cx", item.get("x", 0) + item.get("w", 0) // 2)
        cy = item.get("cy", item.get("y", 0) + item.get("h", 0) // 2)
        too_close = False
        for k in kept:
            kx = k.get("cx", k.get("x", 0) + k.get("w", 0) // 2)
            ky = k.get("cy", k.get("y", 0) + k.get("h", 0) // 2)
            if np.hypot(cx - kx, cy - ky) < dist_thresh:
                too_close = True
                break
        if not too_close:
            kept.append(item)
    return kept


# ════════════════════════════════════════════════════════════════════════
# MAIN ENTRY POINT — run all detections on a single BGR image
# ════════════════════════════════════════════════════════════════════════
def detect_all_components(cv_image):
    """
    Takes a BGR OpenCV image.
    Returns a dict with all detected components and an annotated image.
    """
    gray = cv2.cvtColor(cv_image, cv2.COLOR_BGR2GRAY)

    walls   = detect_walls(gray)
    rooms   = detect_rooms(gray)
    windows = detect_windows(gray, walls)
    doors   = detect_doors(gray)
    stairs  = detect_stairs(gray)
    columns = detect_columns(gray)

    annotated = _draw_all_components(
        cv_image.copy(), walls, rooms, windows, doors, stairs, columns
    )

    summary = {
        "walls":   len(walls),
        "rooms":   len(rooms),
        "windows": len(windows),
        "doors":   len(doors),
        "stairs":  len(stairs),
        "columns": len(columns),
    }

    return {
        "annotated": annotated,
        "summary":   summary,
        "walls":     walls,
        "rooms":     rooms,
        "windows":   windows,
        "doors":     doors,
        "stairs":    stairs,
        "columns":   columns,
    }


# ════════════════════════════════════════════════════════════════════════
# DRAWING — annotate the image with all components
# ════════════════════════════════════════════════════════════════════════
def _draw_all_components(img, walls, rooms, windows, doors, stairs, columns):
    h_img, w_img = img.shape[:2]

    # 1 — Walls (thick dark lines)
    for (x1, y1, x2, y2) in walls:
        cv2.line(img, (x1, y1), (x2, y2), COMPONENT_COLORS["wall"], 3)

    # 2 — Rooms (semi-transparent fill + border)
    for room in rooms:
        x, y, w, h = room["x"], room["y"], room["w"], room["h"]
        overlay = img.copy()
        cv2.rectangle(overlay, (x, y), (x+w, y+h),
                      COMPONENT_COLORS["room"], -1)
        cv2.addWeighted(overlay, 0.08, img, 0.92, 0, img)
        cv2.rectangle(img, (x, y), (x+w, y+h),
                      COMPONENT_COLORS["room"], 2)

    # 3 — Windows (cyan double-line)
    for win in windows:
        x, y, w, h = win["x"], win["y"], win["w"], win["h"]
        color = COMPONENT_COLORS["window"]
        # Draw as a colored rectangle with label
        cv2.rectangle(img, (x, y), (x+w, y+h), color, 2)
        _draw_label(img, "W", x + w//2, y + h//2, color, 0.35)

    # 4 — Doors (orange arc approximation using ellipse)
    for door in doors:
        x, y, w, h = door["x"], door["y"], door["w"], door["h"]
        cx, cy = door["cx"], door["cy"]
        color  = COMPONENT_COLORS["door"]
        r      = door["r"]
        # Draw quarter-circle arc
        cv2.ellipse(img, (cx, cy), (r, r), 0, 0, 90, color, 2)
        # Door leaf line
        cv2.line(img, (cx, cy), (cx + r, cy), color, 2)
        _draw_label(img, "D", cx, cy - r - 6, color, 0.35)

    # 5 — Stairs (purple striped rectangle)
    for stair in stairs:
        x, y, w, h = stair["x"], stair["y"], stair["w"], stair["h"]
        color = COMPONENT_COLORS["stair"]
        cv2.rectangle(img, (x, y), (x+w, y+h), color, 2)
        # Draw step lines inside
        steps = min(stair["step_count"], 12)
        if stair["orientation"] == "horizontal" and steps > 0:
            step_h = h // steps
            for i in range(1, steps):
                yy = y + i * step_h
                cv2.line(img, (x, yy), (x+w, yy), color, 1)
        elif steps > 0:
            step_w = w // steps
            for i in range(1, steps):
                xx = x + i * step_w
                cv2.line(img, (xx, y), (xx, y+h), color, 1)
        _draw_label(img, "ST", x + w//2, y + h//2, color, 0.35)

    # 6 — Columns (red solid square or circle)
    for col in columns:
        cx, cy = col["cx"], col["cy"]
        color  = COMPONENT_COLORS["column"]
        if col["shape"] == "circle":
            r = max(col["w"], col["h"]) // 2
            cv2.circle(img, (cx, cy), max(r, 4), color, -1)
        else:
            hw = max(col["w"] // 2, 4)
            cv2.rectangle(img, (cx-hw, cy-hw), (cx+hw, cy+hw), color, -1)

    # 7 — Legend box (bottom-right)
    _draw_component_legend(img, h_img, w_img)

    return img


def _draw_label(img, text, cx, cy, color, scale=0.4):
    font  = cv2.FONT_HERSHEY_SIMPLEX
    (tw, th), _ = cv2.getTextSize(text, font, scale, 1)
    tx, ty = cx - tw//2, cy + th//2
    cv2.rectangle(img, (tx-2, ty-th-3), (tx+tw+2, ty+3), color, -1)
    cv2.putText(img, text, (tx, ty), font, scale, (255, 255, 255), 1)


def _draw_component_legend(img, h_img, w_img):
    items = [
        ("Wall",    COMPONENT_COLORS["wall"]),
        ("Room",    COMPONENT_COLORS["room"]),
        ("Window",  COMPONENT_COLORS["window"]),
        ("Door",    COMPONENT_COLORS["door"]),
        ("Stair",   COMPONENT_COLORS["stair"]),
        ("Column",  COMPONENT_COLORS["column"]),
    ]
    box_w  = 115
    box_h  = len(items) * 22 + 14
    bx     = w_img - box_w - 6
    by     = h_img - box_h - 6

    cv2.rectangle(img, (bx-4, by-4), (bx+box_w, by+box_h),
                  (15, 15, 15), -1)
    cv2.rectangle(img, (bx-4, by-4), (bx+box_w, by+box_h),
                  (70, 70, 70), 1)

    for i, (name, color) in enumerate(items):
        yp = by + i * 22 + 14
        cv2.rectangle(img, (bx, yp-10), (bx+16, yp+4), color, -1)
        cv2.putText(img, name, (bx+22, yp+3),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.36,
                    (210, 210, 210), 1)