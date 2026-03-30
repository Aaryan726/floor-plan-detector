"""
sample_manager.py
Generates realistic synthetic floor plan images programmatically.
No external files needed — samples are drawn with OpenCV.
"""
import cv2
import numpy as np
from PIL import Image

def _draw_room(img, x, y, w, h, label, thickness=3):
    cv2.rectangle(img, (x, y), (x+w, y+h), (30, 30, 30), thickness)
    cx, cy = x + w//2, y + h//2
    font  = cv2.FONT_HERSHEY_SIMPLEX
    scale = max(0.3, min(min(w, h) / 200, 0.7))
    (tw, th), _ = cv2.getTextSize(label, font, scale, 1)
    cv2.putText(img, label, (cx - tw//2, cy + th//2), font, scale, (60, 60, 60), 1)

def _draw_door(img, x, y, size=25, direction="h"):
    if direction == "h":
        cv2.line(img, (x, y), (x+size, y), (30, 30, 30), 2)
        cv2.ellipse(img, (x, y), (size, size), 0, 0, 90, (30, 30, 30), 1)
    else:
        cv2.line(img, (x, y), (x, y+size), (30, 30, 30), 2)
        cv2.ellipse(img, (x, y), (size, size), 0, 0, 90, (30, 30, 30), 1)

def _draw_window(img, x, y, w, horizontal=True):
    if horizontal:
        mid = y
        cv2.line(img, (x, mid), (x+w, mid), (255, 255, 255), 4)
        cv2.line(img, (x, mid-4), (x+w, mid-4), (30, 30, 30), 1)
        cv2.line(img, (x, mid+4), (x+w, mid+4), (30, 30, 30), 1)
        cv2.line(img, (x + w//2, mid-4), (x + w//2, mid+4), (30, 30, 30), 1)
    else:
        mid = x
        cv2.line(img, (mid, y), (mid, y+w), (255, 255, 255), 4)
        cv2.line(img, (mid-4, y), (mid-4, y+w), (30, 30, 30), 1)
        cv2.line(img, (mid+4, y), (mid+4, y+w), (30, 30, 30), 1)

def generate_simple_floorplan():
    W, H = 600, 500
    img  = np.ones((H, W, 3), dtype=np.uint8) * 250
    cv2.rectangle(img, (30, 30), (570, 470), (20, 20, 20), 4)
    _draw_room(img, 30,  30,  250, 220, "Living Room")
    _draw_room(img, 280, 30,  290, 220, "Bedroom 1")
    _draw_room(img, 30,  250, 180, 220, "Bedroom 2")
    _draw_room(img, 210, 250, 150, 120, "Kitchen")
    _draw_room(img, 360, 250, 110, 120, "Bathroom")
    _draw_room(img, 210, 370, 360, 100, "Corridor / Entrance")
    cv2.line(img, (280, 30),  (280, 250), (20,20,20), 3)
    cv2.line(img, (30,  250), (570, 250), (20,20,20), 3)
    cv2.line(img, (210, 250), (210, 470), (20,20,20), 3)
    cv2.line(img, (360, 250), (360, 370), (20,20,20), 3)
    _draw_door(img, 145, 250, 30, "h")
    _draw_door(img, 320, 250, 30, "h")
    _draw_door(img, 280, 140, 25, "v")
    _draw_window(img, 60,  30,  120, horizontal=False)
    _draw_window(img, 350, 30,  120, horizontal=False)
    _draw_window(img, 60,  470, 100, horizontal=True)
    cv2.putText(img, "Simple 2-Bedroom Floor Plan | ~600 sq ft",
                (30, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (80,80,80), 1)
    return Image.fromarray(img)

def generate_standard_floorplan():
    W, H = 750, 600
    img  = np.ones((H, W, 3), dtype=np.uint8) * 250
    cv2.rectangle(img, (25, 25), (725, 575), (20,20,20), 4)
    _draw_room(img, 25,  25,  280, 200, "Living Room")
    _draw_room(img, 305, 25,  200, 200, "Dining Room")
    _draw_room(img, 505, 25,  220, 200, "Kitchen")
    _draw_room(img, 25,  225, 200, 175, "Master Bedroom")
    _draw_room(img, 225, 225, 200, 175, "Bedroom 2")
    _draw_room(img, 425, 225, 200, 175, "Bedroom 3")
    _draw_room(img, 25,  400, 200, 175, "Bedroom 4")
    _draw_room(img, 225, 400, 120, 175, "Bath 1")
    _draw_room(img, 345, 400, 120, 175, "Bath 2")
    _draw_room(img, 465, 400, 260, 175, "Garage / Store")
    cv2.line(img, (25, 225),  (725, 225), (20,20,20), 3)
    cv2.line(img, (25, 400),  (725, 400), (20,20,20), 3)
    cv2.line(img, (305, 25),  (305, 225), (20,20,20), 3)
    cv2.line(img, (505, 25),  (505, 225), (20,20,20), 3)
    cv2.line(img, (225, 225), (225, 575), (20,20,20), 3)
    cv2.line(img, (425, 225), (425, 575), (20,20,20), 3)
    cv2.line(img, (345, 400), (345, 575), (20,20,20), 3)
    cv2.line(img, (465, 400), (465, 575), (20,20,20), 3)
    _draw_window(img, 80,  25,  120, horizontal=False)
    _draw_window(img, 550, 25,  100, horizontal=False)
    _draw_window(img, 60,  575, 80,  horizontal=True)
    _draw_window(img, 480, 575, 80,  horizontal=True)
    _draw_door(img, 130, 225, 28, "h")
    _draw_door(img, 320, 225, 28, "h")
    _draw_door(img, 520, 225, 28, "h")
    _draw_door(img, 130, 400, 28, "h")
    cv2.putText(img, "Standard 4-Bedroom House | ~1200 sq ft",
                (25, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (80,80,80), 1)
    return Image.fromarray(img)

def generate_complex_floorplan():
    W, H = 800, 650
    img  = np.ones((H, W, 3), dtype=np.uint8) * 250
    cv2.rectangle(img, (20, 20), (780, 630), (20,20,20), 4)
    _draw_room(img, 20,  20,  380, 180, "Open Plan Office / Hall")
    _draw_room(img, 400, 20,  190, 180, "Conference Room")
    _draw_room(img, 590, 20,  190, 180, "Director's Room")
    _draw_room(img, 20,  200, 180, 200, "Bedroom 1")
    _draw_room(img, 200, 200, 180, 200, "Bedroom 2")
    _draw_room(img, 380, 200, 200, 200, "Living / Lounge")
    _draw_room(img, 580, 200, 100, 200, "WC / Utility")
    _draw_room(img, 680, 200, 100, 200, "Storage")
    _draw_room(img, 20,  400, 220, 230, "Master Suite")
    _draw_room(img, 240, 400, 160, 130, "En-suite Bath")
    _draw_room(img, 400, 400, 190, 130, "Kitchen")
    _draw_room(img, 590, 400, 190, 130, "Dining Room")
    _draw_room(img, 240, 530, 350, 100, "Entrance / Foyer")
    _draw_room(img, 590, 530, 190, 100, "Parking / Garage")
    cv2.line(img, (20, 200),  (780, 200), (20,20,20), 3)
    cv2.line(img, (20, 400),  (780, 400), (20,20,20), 3)
    cv2.line(img, (240, 530), (780, 530), (20,20,20), 3)
    cv2.line(img, (400, 20),  (400, 200), (20,20,20), 3)
    cv2.line(img, (590, 20),  (590, 400), (20,20,20), 3)
    cv2.line(img, (200, 200), (200, 400), (20,20,20), 3)
    cv2.line(img, (380, 200), (380, 400), (20,20,20), 3)
    cv2.line(img, (680, 200), (680, 400), (20,20,20), 3)
    cv2.line(img, (240, 400), (240, 630), (20,20,20), 3)
    cv2.line(img, (400, 400), (400, 530), (20,20,20), 3)
    cv2.line(img, (590, 400), (590, 630), (20,20,20), 3)
    _draw_window(img, 80,  20,  150, horizontal=False)
    _draw_window(img, 450, 20,  100, horizontal=False)
    _draw_window(img, 650, 20,  100, horizontal=False)
    _draw_window(img, 20,  280, 80,  horizontal=True)
    _draw_window(img, 20,  500, 80,  horizontal=True)
    _draw_window(img, 620, 630, 100, horizontal=True)
    cv2.putText(img, "Complex 6+ Room Commercial / Villa | ~2400 sq ft",
                (20, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (80,80,80), 1)
    return Image.fromarray(img)

SAMPLES = {
    "🏠 Simple 2-Bedroom (~600 sq ft)":       generate_simple_floorplan,
    "🏡 Standard 4-Bedroom (~1200 sq ft)":     generate_standard_floorplan,
    "🏢 Complex Villa/Office (~2400 sq ft)":   generate_complex_floorplan,
}

def get_sample_image(name):
    if name in SAMPLES:
        return SAMPLES[name]()
    return None