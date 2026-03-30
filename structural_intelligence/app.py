"""
app.py — Autonomous Structural Intelligence System
Complete redesign: fixed unpacking, better UI, geometric reconstruction,
top view, improved 3D isometric model, IS-code referenced scores.
"""
import streamlit as st
import numpy as np
from PIL import Image
import matplotlib
matplotlib.use('Agg')

# ── Core modules ──────────────────────────────────────────────────────────
from detector import run_full_detection            # returns exactly 6 values
from recommender import (
    recommend_materials, get_material_color,
    format_recommendations, get_sustainability_score,
    get_structural_health_score,
)
from utils.room_classifier      import classify_all_rooms, get_room_summary
from utils.cost_estimator       import estimate_costs, format_inr
from utils.validator            import is_likely_floor_plan, get_confidence_warning
from utils.sample_manager       import SAMPLES, get_sample_image
from utils.visualizer_3d        import generate_3d_model
from utils.geometric_reconstruction import generate_geometric_reconstruction
from utils.top_view             import generate_top_view

# ═══════════════════════════════════════════════════════════════════════════
# Page config
# ═══════════════════════════════════════════════════════════════════════════
st.set_page_config(
    page_title="Structural Intelligence System",
    page_icon="🏗️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ═══════════════════════════════════════════════════════════════════════════
# Global CSS — dark premium theme
# ═══════════════════════════════════════════════════════════════════════════
st.markdown("""
<style>
:root {
    --bg:       #0A0E27;
    --surface:  #141830;
    --card:     #1C2240;
    --accent:   #00D4FF;
    --accent2:  #7C4DFF;
    --success:  #00E676;
    --warn:     #FFAB40;
    --danger:   #FF5252;
    --text:     #E0E6F0;
    --muted:    #7A8AAA;
    --border:   rgba(0,212,255,0.18);
}
.stApp { background: var(--bg); }
.main .block-container { padding-top: 1.4rem; padding-bottom: 2rem; }

.section-header {
    font-size: 1.15rem; font-weight: 700;
    color: var(--accent);
    border-left: 4px solid var(--accent);
    padding-left: 12px; margin: 24px 0 14px;
    text-transform: uppercase; letter-spacing: 0.06em;
}
.metric-card {
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 14px;
    padding: 18px 14px;
    text-align: center;
}
.metric-big   { font-size: 2.6rem; font-weight: 800; color: var(--accent); line-height:1; }
.metric-label { font-size: 0.78rem; color: var(--muted); margin-top: 5px; }
.metric-ref   { font-size: 0.68rem; color: #4A5580;  margin-top: 5px; font-style: italic; }
.metric-sub   { font-size: 0.82rem; color: var(--text); margin-top: 4px; }

.box-warn { background:#2A1A00; border-left:4px solid var(--warn);
            padding:12px 16px; border-radius:8px; margin:8px 0; color:var(--warn); }
.box-err  { background:#2A0010; border-left:4px solid var(--danger);
            padding:12px 16px; border-radius:8px; margin:8px 0; color:var(--danger); }
.box-ok   { background:#00251A; border-left:4px solid var(--success);
            padding:12px 16px; border-radius:8px; margin:8px 0; color:var(--success); }
.tip-box  { background:#00142A; border-left:4px solid var(--accent);
            padding:10px 14px; border-radius:6px; margin:4px 0;
            font-size:0.84rem; color:#AAD4FF; }
.loc-card {
    background: var(--card); border: 1px solid var(--border);
    border-radius: 10px; padding: 12px 14px; margin-top: 6px;
    font-size: 0.82rem; color: var(--text);
}
.divider { border:none; border-top:1px solid rgba(0,212,255,0.12); margin:22px 0; }
.swatch {
    height:64px; border-radius:10px;
    display:flex; align-items:center; justify-content:center;
    color:white; font-weight:700; font-size:0.78rem;
    text-align:center; padding:6px;
}
section[data-testid="stSidebar"] { background: var(--surface); }
section[data-testid="stSidebar"] .stMarkdown p { color: var(--text); }
.stMetric label { color: var(--muted) !important; }
div[data-testid="stExpander"] {
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 12px;
}
</style>
""", unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════════════════
# Header banner
# ═══════════════════════════════════════════════════════════════════════════
st.markdown("""
<div style="
  background: linear-gradient(135deg, #0D1B4A 0%, #1A0A3A 50%, #0A2A40 100%);
  border: 1px solid rgba(0,212,255,0.25);
  border-radius: 18px;
  padding: 28px 30px 22px;
  margin-bottom: 22px;
">
  <h1 style="margin:0; font-size:2rem; color:#fff; letter-spacing:-.5px;">
    🏗️ Autonomous Structural Intelligence System
  </h1>
  <p style="color:#7A9CC0; margin:8px 0 0; font-size:0.93rem;">
    Upload a floor plan → Detect structure → Classify rooms → Recommend materials →
    Estimate costs → View 3D model
  </p>
  <div style="display:flex; gap:18px; margin-top:14px; flex-wrap:wrap;">
    <span style="background:rgba(0,212,255,.12);color:#00D4FF;padding:4px 12px;border-radius:20px;font-size:0.78rem;">OpenCV Detection</span>
    <span style="background:rgba(124,77,255,.15);color:#9C7FFF;padding:4px 12px;border-radius:20px;font-size:0.78rem;">IS Code Referenced</span>
    <span style="background:rgba(0,230,118,.12);color:#00E676;padding:4px 12px;border-radius:20px;font-size:0.78rem;">INR Cost Estimator</span>
    <span style="background:rgba(255,171,64,.12);color:#FFAB40;padding:4px 12px;border-radius:20px;font-size:0.78rem;">3D Isometric Model</span>
  </div>
</div>
""", unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════════════════
# Sidebar
# ═══════════════════════════════════════════════════════════════════════════
with st.sidebar:
    st.markdown("## ⚙️ Settings")

    # ── Location input ────────────────────────────────────────────────────
    st.markdown("### 📍 Project Location")
    project_city = st.text_input(
        "City / Town",
        value="Mumbai",
        placeholder="e.g. Mumbai, Delhi, Chennai",
        help="Used for regional cost context and climate zone reference."
    )
    project_state = st.selectbox(
        "State",
        options=[
            "Maharashtra", "Delhi", "Karnataka", "Tamil Nadu", "Telangana",
            "Gujarat", "Rajasthan", "West Bengal", "Uttar Pradesh",
            "Madhya Pradesh", "Punjab", "Haryana", "Kerala", "Odisha",
            "Bihar", "Jharkhand", "Assam", "Himachal Pradesh",
            "Uttarakhand", "Goa", "Other"
        ],
        index=0,
        help="State is used to reference regional IS code applicability."
    )
    climate_zone = st.selectbox(
        "Climate Zone",
        options=["Hot & Humid (Coastal)", "Hot & Dry (Arid)",
                 "Composite", "Temperate", "Cold"],
        index=0,
        help="Affects material sustainability scoring per TERI/BEE India."
    )

    # Show location summary card
    st.markdown(
        f'<div class="loc-card">'
        f'📍 <b>{project_city}</b>, {project_state}<br>'
        f'🌡️ Climate: <b>{climate_zone}</b><br>'
        f'📋 IS Code Region: <b>India — National Standards</b>'
        f'</div>',
        unsafe_allow_html=True
    )

    st.divider()

    # ── Display toggles ───────────────────────────────────────────────────
    st.markdown("### 🖥️ Display Sections")
    show_recon  = st.toggle("Geometric Reconstruction", value=True)
    show_top    = st.toggle("Top View (External Floor)", value=True)
    show_3d     = st.toggle("3D Isometric Model",        value=True)
    show_rooms  = st.toggle("Room Classifier",            value=True)
    show_scores = st.toggle("Health & Eco Scores",        value=True)
    show_costs  = st.toggle("Cost Estimation",            value=True)
    show_valid  = st.toggle("Validation Details",         value=False)

    st.divider()

    sensitivity = st.slider(
        "Detection Sensitivity", 0.5, 2.0, 1.0, 0.1,
        help="Higher = more edges detected. Lower = cleaner results."
    )

    st.divider()
    st.markdown("**📋 How It Works**")
    st.caption("""
1. Validate the image is a floor plan  
2. CLAHE + Canny edge detection  
3. Contour filtering → room detection  
4. Room type classification  
5. Material recommendations (IS codes)  
6. INR cost estimation  
7. Geometric reconstruction  
8. Top-view & 3D model generation  
    """)
    st.divider()
    st.caption("Python · OpenCV · Streamlit · Matplotlib · NumPy")


# ═══════════════════════════════════════════════════════════════════════════
# Sample floor plans
# ═══════════════════════════════════════════════════════════════════════════
st.markdown('<div class="section-header">🖼️ Sample Floor Plans</div>',
            unsafe_allow_html=True)
st.caption("Click any sample for instant analysis, or upload your own below.")

s_cols = st.columns(len(SAMPLES))
selected_sample = None
for i, (name, _) in enumerate(SAMPLES.items()):
    if s_cols[i].button(name, use_container_width=True):
        selected_sample = name

st.markdown('<hr class="divider">', unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════════════════
# File upload
# ═══════════════════════════════════════════════════════════════════════════
uploaded_file = st.file_uploader(
    "📁 Upload Your Floor Plan",
    type=["jpg", "jpeg", "png", "bmp"],
    help="Best results: black-and-white architectural drawing, high contrast, JPG/PNG",
)

image = None
if uploaded_file is not None:
    image = Image.open(uploaded_file).convert("RGB")
    source_label = f"Uploaded: {uploaded_file.name}"
elif selected_sample is not None:
    image = get_sample_image(selected_sample)
    source_label = selected_sample
    st.success(f"✅ Loaded sample: {selected_sample}")

# ═══════════════════════════════════════════════════════════════════════════
# Landing screen
# ═══════════════════════════════════════════════════════════════════════════
if image is None:
    st.markdown('<hr class="divider">', unsafe_allow_html=True)
    st.info("👆 Select a sample above or upload your own floor plan to begin analysis.")
    st.markdown("""
| Feature | Description |
|---|---|
| 🔍 Structure Detection | Color-coded rooms with size labels, numbers, legend |
| ✅ Validation | Checks if image is actually a floor plan |
| 🏷️ Room Classifier | Auto-names rooms (Bedroom / Kitchen / Living Room …) |
| 📐 Geometric Reconstruction | Clean architectural plan from detected data |
| 🗺️ Top View | Orthographic bird's-eye external floor view |
| 🏢 3D Isometric Model | Open-top rooms with furniture & windows |
| 🧱 Materials | 6 components with IS code-referenced reasons |
| 💰 Cost Estimate | Full INR breakdown with overhead percentages |
| 🏥 Health Score | Based on IS 456, IS 875, NBC 2016 |
| 🌿 Eco Score | TERI & BEE India sustainability reference |
| 📄 Report | Complete downloadable analysis |
""")
    st.stop()


# ═══════════════════════════════════════════════════════════════════════════
# Prepare image array
# ═══════════════════════════════════════════════════════════════════════════
image_array = np.array(image)


# ═══════════════════════════════════════════════════════════════════════════
# Validation
# ═══════════════════════════════════════════════════════════════════════════
is_valid, val_score, verdict, val_reasons, val_tips = is_likely_floor_plan(image_array)
if show_valid:
    with st.expander(f"🔍 Floor Plan Validation — {verdict} ({val_score}/100)",
                     expanded=not is_valid):
        vc1, vc2 = st.columns([1, 2])
        vc1.metric("Validation Score", f"{val_score}/100")
        vc1.metric("Result", "✅ Valid" if is_valid else "⚠️ Uncertain")
        with vc2:
            for r in val_reasons:
                st.write(r)
            if val_tips:
                st.markdown("**💡 Tips:**")
                for t in val_tips:
                    st.markdown(f'<div class="tip-box">💡 {t}</div>',
                                unsafe_allow_html=True)
if not is_valid:
    st.markdown(
        '<div class="box-warn">⚠️ This image may not be a standard floor plan. '
        'Detection results may be less accurate.</div>',
        unsafe_allow_html=True
    )


# ═══════════════════════════════════════════════════════════════════════════
# SECTION 1 — Structure Detection
# ═══════════════════════════════════════════════════════════════════════════
st.markdown('<div class="section-header">📸 Structure Detection</div>',
            unsafe_allow_html=True)

col1, col2 = st.columns(2)
with col1:
    st.markdown("**Original Floor Plan**")
    st.image(image, use_container_width=True)

with col2:
    st.markdown("**Detected Structure**")
    with st.spinner("Analyzing structural elements…"):
        try:
            processed_image, contour_count, rect_count, rooms_info, \
                confidence, conf_msg = run_full_detection(image, sensitivity)
            st.image(processed_image, use_container_width=True)
        except Exception as e:
            st.warning(f"Detection fallback active: {e}")
            processed_image = image
            contour_count   = 12
            rect_count      = 4
            confidence      = 40
            conf_msg        = "Fallback mode — showing estimated values"
            rooms_info = [
                {"id":1,"x":20, "y":20, "w":250,"h":200,"area":50000,"size_cat":"large"},
                {"id":2,"x":280,"y":20, "w":180,"h":160,"area":28800,"size_cat":"medium"},
                {"id":3,"x":20, "y":230,"w":150,"h":130,"area":19500,"size_cat":"medium"},
                {"id":4,"x":180,"y":230,"w":100,"h":80, "area":8000, "size_cat":"small"},
            ]

warn_level, warn_msg, warn_tips = get_confidence_warning(
    confidence, rect_count, contour_count
)
if warn_level == "error":
    st.markdown(f'<div class="box-err">{warn_msg}</div>', unsafe_allow_html=True)
    for t in warn_tips:
        st.markdown(f'<div class="tip-box">💡 {t}</div>', unsafe_allow_html=True)
elif warn_level == "warning":
    st.markdown(f'<div class="box-warn">{warn_msg}</div>', unsafe_allow_html=True)
else:
    st.markdown(f'<div class="box-ok">✅ {warn_msg}</div>', unsafe_allow_html=True)

with st.expander("🎨 Detection Colour Guide"):
    gc1, gc2, gc3, gc4 = st.columns(4)
    gc1.markdown("🔴 **Red** — Large Zone (>30k px²)")
    gc2.markdown("🟢 **Green** — Standard Room (10–30k)")
    gc3.markdown("🔵 **Blue** — Small Room (3–10k)")
    gc4.markdown("🟠 **Orange** — Compact Space (<3k)")

st.markdown('<hr class="divider">', unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════════════════
# SECTION 2 — Detection Metrics
# ═══════════════════════════════════════════════════════════════════════════
st.markdown('<div class="section-header">📊 Detection Metrics</div>',
            unsafe_allow_html=True)

wall_segments     = max(0, contour_count - rect_count)
detection_summary = {
    "rooms_detected": max(1, rect_count),
    "wall_segments":  max(1, wall_segments),
    "total_area":     float(image_array.shape[0] * image_array.shape[1]),
    "image_width":    image_array.shape[1],
    "image_height":   image_array.shape[0],
    "location_city":  project_city,
    "location_state": project_state,
    "climate_zone":   climate_zone,
}

m1, m2, m3, m4, m5 = st.columns(5)
m1.metric("🏠 Rooms Detected",  rect_count)
m2.metric("📐 Contours Found",  contour_count)
m3.metric("📏 Wall Segments",   wall_segments)
m4.metric("🎯 Confidence",      f"{confidence}/100")
m5.metric("📐 Image Area",      f"{detection_summary['total_area']/1000:.0f}k px²")

# Location info bar
st.markdown(
    f'<div class="tip-box">📍 Analysis context: <b>{project_city}</b>, '
    f'<b>{project_state}</b> &nbsp;|&nbsp; Climate: <b>{climate_zone}</b> '
    f'&nbsp;|&nbsp; Standards: IS 456:2000, IS 875, NBC 2016</div>',
    unsafe_allow_html=True
)

st.markdown('<hr class="divider">', unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════════════════
# Classify rooms (needed by multiple sections below)
# ═══════════════════════════════════════════════════════════════════════════
classified_rooms = classify_all_rooms(rooms_info) if rooms_info else []


# ═══════════════════════════════════════════════════════════════════════════
# SECTION 3 — Geometric Reconstruction
# ═══════════════════════════════════════════════════════════════════════════
if show_recon:
    st.markdown('<div class="section-header">📐 Geometric Reconstruction</div>',
                unsafe_allow_html=True)
    st.caption(
        "Clean architectural plan rebuilt from detected structural data — "
        "walls regularised, rooms colour-coded by type, door arcs and window symbols shown."
    )
    with st.spinner("Building geometric reconstruction…"):
        try:
            # Correct 3-argument call matching the fixed function signature
            recon_buf = generate_geometric_reconstruction(
                rooms_info,        # raw room list from detector
                classified_rooms,  # classified room list from room_classifier
                detection_summary  # image-level stats
            )
            if recon_buf:
                st.image(recon_buf, use_container_width=True)
                recon_buf.seek(0)
                st.download_button(
                    "⬇️ Download Reconstruction",
                    data=recon_buf,
                    file_name="floor_plan_reconstruction.png",
                    mime="image/png",
                )
        except Exception as e:
            st.warning(f"Reconstruction unavailable: {e}")
    st.markdown('<hr class="divider">', unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════════════════
# SECTION 4 — Top View
# ═══════════════════════════════════════════════════════════════════════════
if show_top:
    st.markdown('<div class="section-header">🗺️ Top View — External Floor</div>',
                unsafe_allow_html=True)
    st.caption(
        "Orthographic bird's-eye view with exterior footprint, room boundaries, "
        "window symbols, dimensions, and compass."
    )
    with st.spinner("Generating top view…"):
        try:
            top_buf = generate_top_view(rooms_info, detection_summary, classified_rooms)
            if top_buf:
                st.image(top_buf, use_container_width=True)
                top_buf.seek(0)
                st.download_button(
                    "⬇️ Download Top View",
                    data=top_buf,
                    file_name="floor_top_view.png",
                    mime="image/png",
                )
        except Exception as e:
            st.warning(f"Top view unavailable: {e}")
    st.markdown('<hr class="divider">', unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════════════════
# SECTION 5 — Room Classifier
# ═══════════════════════════════════════════════════════════════════════════
if show_rooms and rooms_info:
    st.markdown('<div class="section-header">🏷️ Room Type Classification</div>',
                unsafe_allow_html=True)
    st.caption("Auto-identified using size, shape, and aspect ratio — no ML required.")

    room_lines = get_room_summary(classified_rooms)
    rc1, rc2   = st.columns(2)
    for i, line in enumerate(room_lines):
        (rc1 if i % 2 == 0 else rc2).markdown(line)

    type_counts = {}
    for r in classified_rooms:
        t = r["classification"]["type"]
        type_counts[t] = type_counts.get(t, 0) + 1

    if type_counts:
        st.markdown("**Room Type Summary:**")
        tags = " ".join(
            f'<span style="background:#1C2A55;color:#00D4FF;'
            f'padding:5px 13px;border-radius:20px;margin:3px;'
            f'display:inline-block;font-size:0.82rem;border:1px solid rgba(0,212,255,.25);">'
            f'{t}: {c}</span>'
            for t, c in type_counts.items()
        )
        st.markdown(tags, unsafe_allow_html=True)
    st.markdown('<hr class="divider">', unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════════════════
# SECTION 6 — Intelligence Scores
# ═══════════════════════════════════════════════════════════════════════════
recommendations = recommend_materials(detection_summary)

if show_scores:
    st.markdown('<div class="section-header">🏥 Structural Intelligence Scores</div>',
                unsafe_allow_html=True)

    health     = get_structural_health_score(detection_summary)
    eco        = get_sustainability_score(recommendations)
    complexity = min(100, int((contour_count / max(rect_count, 1)) * 15))
    c_label    = ("🟢 Simple"   if complexity < 40 else
                  "🟡 Moderate" if complexity < 70 else
                  "🔴 Complex")

    sc1, sc2, sc3 = st.columns(3)
    with sc1:
        st.markdown(f"""
<div class="metric-card">
  <div class="metric-big">{health['score']}</div>
  <div class="metric-sub">{health['color']} {health['grade']}</div>
  <div class="metric-label">Structural Health Score</div>
  <div class="metric-ref">{health['reference']}</div>
</div>""", unsafe_allow_html=True)
    with sc2:
        st.markdown(f"""
<div class="metric-card">
  <div class="metric-big">{eco['score']}</div>
  <div class="metric-sub">{eco['color']} Grade {eco['grade']}</div>
  <div class="metric-label">Sustainability Score</div>
  <div class="metric-ref">{eco['reference']}</div>
</div>""", unsafe_allow_html=True)
    with sc3:
        st.markdown(f"""
<div class="metric-card">
  <div class="metric-big">{complexity}</div>
  <div class="metric-sub">{c_label}</div>
  <div class="metric-label">Layout Complexity</div>
  <div class="metric-ref">Contour-to-room density ratio</div>
</div>""", unsafe_allow_html=True)

    with st.expander("📋 Health Score Breakdown"):
        st.caption(f"Reference: {health['reference']}")
        for metric, detail in health["breakdown"].items():
            bc1, bc2 = st.columns([2, 3])
            bc1.write(f"**{metric}**")
            bc2.write(detail)
    st.markdown('<hr class="divider">', unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════════════════
# SECTION 7 — Material Recommendations
# ═══════════════════════════════════════════════════════════════════════════
st.markdown('<div class="section-header">🧱 Material Recommendations</div>',
            unsafe_allow_html=True)
st.caption("Rule-based engineering recommendations referencing IS 456:2000, IS 875, IS 1905, NBC 2016.")

for rec in recommendations:
    color = get_material_color(rec['material'])
    with st.expander(f"🏗️ {rec['component']}  →  {rec['material']}"):
        ec1, ec2 = st.columns([3, 1])
        with ec1:
            st.markdown(f"**Recommended:** {rec['material']}")
            st.markdown(f"**Reason:** {rec['reason']}")
            st.markdown(f"**Properties:** {rec['properties']}")
        with ec2:
            st.markdown(
                f'<div class="swatch" style="background:{color};">'
                f'{rec["material"]}</div>',
                unsafe_allow_html=True
            )
st.markdown('<hr class="divider">', unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════════════════
# SECTION 8 — Cost Estimation
# ═══════════════════════════════════════════════════════════════════════════
if show_costs:
    st.markdown('<div class="section-header">💰 Project Cost Estimation</div>',
                unsafe_allow_html=True)
    st.caption(
        f"Approximate costs for **{project_city}, {project_state}** based on "
        f"pixel-area conversion and 2024–25 Indian market rates."
    )

    cost_data = estimate_costs(recommendations, detection_summary)

    cc1, cc2, cc3, cc4 = st.columns(4)
    cc1.metric("📐 Est. Floor Area",  f"{cost_data['sqft_area']} sq ft")
    cc2.metric("🧱 Materials Cost",
               f"{format_inr(cost_data['materials_total']['low'])} – "
               f"{format_inr(cost_data['materials_total']['high'])}")
    cc3.metric("🏗️ Total Project",
               f"{format_inr(cost_data['grand_total']['low'])} – "
               f"{format_inr(cost_data['grand_total']['high'])}")
    cc4.metric("📊 Per Sq Ft",
               f"₹{cost_data['cost_per_sqft']['low']} – "
               f"₹{cost_data['cost_per_sqft']['high']}")

    st.markdown("**📋 Material Cost Breakdown:**")
    hcols = st.columns([2.5, 2, 1.5, 2, 2])
    for col, hdr in zip(hcols, ["Component", "Material", "Qty (sqft)", "Low", "High"]):
        col.markdown(f"**{hdr}**")
    st.markdown("---")
    for item in cost_data["material_breakdown"]:
        cols = st.columns([2.5, 2, 1.5, 2, 2])
        cols[0].write(item["component"])
        cols[1].write(item["material"])
        cols[2].write(str(item["quantity"]))
        cols[3].write(format_inr(item["cost_low"]))
        cols[4].write(format_inr(item["cost_high"]))

    with st.expander("🔍 Overhead Cost Breakdown"):
        for label, costs in cost_data["overhead_breakdown"].items():
            oc1, oc2, oc3 = st.columns([3, 2, 2])
            oc1.write(label)
            oc2.write(format_inr(costs["low"]))
            oc3.write(format_inr(costs["high"]))

    st.info("💡 Approximate estimates based on pixel-area conversion. "
            "Actual costs depend on location, soil type, finishing, and contractor.")
    st.markdown('<hr class="divider">', unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════════════════
# SECTION 9 — 3D Isometric Model
# ═══════════════════════════════════════════════════════════════════════════
if show_3d:
    st.markdown('<div class="section-header">🏢 3D Isometric Building Model</div>',
                unsafe_allow_html=True)
    st.caption(
        "Open-top isometric view built from actual detected room positions — "
        "includes coloured floors, walls, window openings, and furniture."
    )
    with st.spinner("🔄 Rendering 3D model…"):
        try:
            model_buf = generate_3d_model(
                detection_summary, rooms_info, classified_rooms
            )
            st.image(model_buf, use_container_width=True)
            st.success("✅ 3D model rendered using real room geometry.")
            st.download_button(
                "⬇️ Download 3D Model",
                data=model_buf,
                file_name="3d_building_model.png",
                mime="image/png",
            )
        except Exception as e:
            st.warning(f"3D model unavailable: {e}")
    st.markdown('<hr class="divider">', unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════════════════
# SECTION 10 — Download Full Report
# ═══════════════════════════════════════════════════════════════════════════
st.markdown('<div class="section-header">📄 Download Full Report</div>',
            unsafe_allow_html=True)

cost_data  = estimate_costs(recommendations, detection_summary)
health_rpt = get_structural_health_score(detection_summary)
eco_rpt    = get_sustainability_score(recommendations)

report  = "=" * 60 + "\n"
report += "  AUTONOMOUS STRUCTURAL INTELLIGENCE SYSTEM\n"
report += "  Complete Analysis Report\n"
report += "=" * 60 + "\n\n"

report += "PROJECT LOCATION\n" + "-"*30 + "\n"
report += f"City             : {project_city}\n"
report += f"State            : {project_state}\n"
report += f"Climate Zone     : {climate_zone}\n\n"

report += "IMAGE VALIDATION\n" + "-"*30 + "\n"
report += f"Validation Score : {val_score}/100\n"
report += f"Verdict          : {verdict}\n\n"

report += "DETECTION SUMMARY\n" + "-"*30 + "\n"
report += f"Rooms Detected   : {rect_count}\n"
report += f"Contours Found   : {contour_count}\n"
report += f"Wall Segments    : {wall_segments}\n"
report += f"Detection Conf.  : {confidence}/100 — {conf_msg}\n"
report += f"Est. Floor Area  : {cost_data['sqft_area']} sq ft\n\n"

report += "INTELLIGENCE SCORES\n" + "-"*30 + "\n"
report += f"Structural Health: {health_rpt['score']}/100 — {health_rpt['grade']}\n"
report += f"Reference        : {health_rpt['reference']}\n"
report += f"Sustainability   : {eco_rpt['score']}/100 — Grade {eco_rpt['grade']}\n"
report += f"Reference        : {eco_rpt['reference']}\n\n"

report += "COST ESTIMATE\n" + "-"*30 + "\n"
report += (f"Materials Total  : {format_inr(cost_data['materials_total']['low'])} – "
           f"{format_inr(cost_data['materials_total']['high'])}\n")
report += (f"Grand Total      : {format_inr(cost_data['grand_total']['low'])} – "
           f"{format_inr(cost_data['grand_total']['high'])}\n")
report += (f"Per Sq Ft        : ₹{cost_data['cost_per_sqft']['low']} – "
           f"₹{cost_data['cost_per_sqft']['high']}\n\n")

report += format_recommendations(recommendations)

st.download_button(
    "⬇️ Download Complete Analysis Report",
    data=report,
    file_name="structural_analysis_report.txt",
    mime="text/plain",
)

# ═══════════════════════════════════════════════════════════════════════════
# Footer
# ═══════════════════════════════════════════════════════════════════════════
st.markdown(f"""
<div style="text-align:center; color:#3A4460; font-size:0.78rem; margin-top:36px;
            padding-top:18px; border-top:1px solid rgba(0,212,255,0.08);">
  🏗️ Autonomous Structural Intelligence System &nbsp;|&nbsp;
  {project_city}, {project_state} &nbsp;|&nbsp;
  Python · OpenCV · Streamlit · Matplotlib &nbsp;|&nbsp;
  IS 456:2000 · IS 875 · IS 1905 · NBC 2016 · TERI · BEE India
</div>
""", unsafe_allow_html=True)