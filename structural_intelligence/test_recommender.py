print("Testing recommender...")

from utils.recommender import recommend_materials, format_recommendations

test_summary = {
    "rooms_detected": 4,
    "wall_segments": 8,
    "total_area": 15000
}

recommendations = recommend_materials(test_summary)

for rec in recommendations:
    print(f"✅ {rec['component']} → {rec['material']}")

print("\nAll recommendations working!")