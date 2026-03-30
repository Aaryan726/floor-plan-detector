print("Starting test...")

import cv2
import numpy as np
from utils.detector import detect_structure, get_structure_stats

print("Imports done!")

# Create test image
test_image = np.ones((500, 500, 3), dtype=np.uint8) * 255
cv2.rectangle(test_image, (50, 50), (200, 200), (0, 0, 0), 3)
cv2.rectangle(test_image, (250, 50), (450, 300), (0, 0, 0), 3)
cv2.rectangle(test_image, (50, 250), (200, 450), (0, 0, 0), 3)

print("Test image created!")

result, count, summary = detect_structure(test_image)

print(f"✅ Detected {count} structures")
print(f"📊 Summary: {summary}")

stats = get_structure_stats(summary)
for s in stats:
    print(s)

print("Test complete!")