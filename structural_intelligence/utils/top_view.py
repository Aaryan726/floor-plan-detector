"""
utils/top_view.py
Generates an orthographic top-down (bird's-eye) view of the floor plan.
Shows exterior building footprint, room divisions, and compass.
"""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import numpy as np
import io

SIZE_COLORS = {
    "large":  "#FFE0B2",
    "medium": "#B3E5FC",
    "small":  "#C8E6C9",
    "tiny":   "#F8BBD0",
}

def generate_top_view(rooms_info, detection_summary, classified_rooms=None):
    """
    Generates a clean orthographic top-down floor view.
    Returns BytesIO PNG buffer.
    """
    if not rooms_info:
        return None

    # ── Normalise to canvas ───────────────────────────────────────────────
    xs  = [r["x"] for r in rooms_info]
    ys  = [r["y"] for r in rooms_info]
    xs2 = [r["x"]+r["w"] for r in rooms_info]
    ys2 = [r["y"]+r["h"] for r in rooms_info]
    sx  = max(max(xs2)-min(xs), 1)
    sy  = max(max(ys2)-min(ys), 1)
    mx, my = min(xs), min(ys)

    CW, CH = 11.0, 8.5
    norm = []
    for r in rooms_info:
        norm.append({
            **r,
            "nx": ((r["x"]-mx)/sx)*CW,
            "ny": ((r["y"]-my)/sy)*CH,
            "nw": (r["w"]/sx)*CW,
            "nh": (r["h"]/sy)*CH,
        })

    type_lut = {}
    if classified_rooms:
        for r in classified_rooms:
            type_lut[r["id"]] = r["classification"]["type"]

    fig, ax = plt.subplots(figsize=(15, 11))
    fig.patch.set_facecolor('#0E1228')
    ax.set_facecolor('#FAFAF7')

    # ── Exterior boundary shadow ──────────────────────────────────────────
    bx0 = min(r["nx"] for r in norm) - 0.2
    by0 = min(r["ny"] for r in norm) - 0.2
    bx1 = max(r["nx"]+r["nw"] for r in norm) + 0.2
    by1 = max(r["ny"]+r["nh"] for r in norm) + 0.2
    ax.add_patch(patches.FancyBboxPatch(
        (bx0+0.2, by0-0.2), bx1-bx0, by1-by0,
        boxstyle='round,pad=0', facecolor='#BBBBBB',
        alpha=0.3, zorder=0
    ))

    # ── Rooms ─────────────────────────────────────────────────────────────
    for room in norm:
        x, y, w, h = room["nx"], room["ny"], room["nw"], room["nh"]
        cat   = room.get("size_cat","medium")
        fill  = SIZE_COLORS.get(cat,"#E0E0E0")
        rtype = type_lut.get(room["id"], f"Room {room['id']}")
        cx, cy = x+w/2, y+h/2

        # Hatch pattern for floor texture
        ax.add_patch(patches.Rectangle(
            (x, y), w, h,
            facecolor=fill, edgecolor='none',
            hatch='....', linewidth=0, alpha=0.35, zorder=1
        ))
        # Clean fill
        ax.add_patch(patches.Rectangle(
            (x+0.05, y+0.05), w-0.1, h-0.1,
            facecolor=fill, edgecolor='none', alpha=0.85, zorder=2
        ))
        # Wall border
        ax.add_patch(patches.Rectangle(
            (x, y), w, h,
            facecolor='none', edgecolor='#263238',
            linewidth=3.5, zorder=3
        ))

        # ── Window symbols ────────────────────────────────────────────────
        WIN = '#29B6F6'
        LW  = 4.5
        if w > 1.0:
            ww = min(w*0.4, 1.3)
            ax.plot([cx-ww/2, cx+ww/2], [y, y],         WIN, lw=LW, solid_capstyle='round', zorder=5)
            ax.plot([cx-ww/2, cx+ww/2], [y+h, y+h],     WIN, lw=LW, solid_capstyle='round', zorder=5)
        if h > 1.0:
            wh = min(h*0.4, 1.1)
            ax.plot([x, x],     [cy-wh/2, cy+wh/2],     WIN, lw=LW, solid_capstyle='round', zorder=5)
            ax.plot([x+w, x+w], [cy-wh/2, cy+wh/2],     WIN, lw=LW, solid_capstyle='round', zorder=5)

        # ── Door arc ──────────────────────────────────────────────────────
        dr = min(w, h) * 0.15
        th = np.linspace(0, np.pi/2, 25)
        ax.plot(x+0.06 + dr*np.cos(th), y+0.06 + dr*np.sin(th),
                color='#263238', lw=1.3, alpha=0.55, zorder=4)
        ax.plot([x+0.06, x+0.06+dr], [y+0.06, y+0.06],
                color='#263238', lw=1.3, alpha=0.55, zorder=4)

        # ── Labels ───────────────────────────────────────────────────────
        fs = max(7.0, min(10.5, w*1.4))
        ax.text(cx, cy+0.1, rtype,
                ha='center', va='center', fontsize=fs,
                fontweight='bold', color='#1A237E', zorder=6,
                bbox=dict(facecolor='white', alpha=0.72, edgecolor='none',
                          boxstyle='round,pad=0.2'))
        ax.text(cx, cy-0.35, f"#{room['id']}  ·  {room['area']//1000}k px²",
                ha='center', va='center', fontsize=5.8, color='#555', zorder=6)

    # ── Exterior dashed outline ───────────────────────────────────────────
    ax.add_patch(patches.Rectangle(
        (bx0, by0), bx1-bx0, by1-by0,
        facecolor='none', edgecolor='#1A237E',
        linewidth=3.5, linestyle='--', zorder=7
    ))

    # ── Dimension annotations ─────────────────────────────────────────────
    aw = dict(arrowstyle='<->', color='#1A237E', lw=1.8)
    # Width
    ax.annotate('', xy=(bx1, by0-0.55), xytext=(bx0, by0-0.55), arrowprops=aw)
    ax.text((bx0+bx1)/2, by0-0.75,
            f'Building width: {sx} px  ({CW:.0f} u)',
            ha='center', va='top', fontsize=7.5, color='#1A237E')
    # Depth
    ax.annotate('', xy=(bx1+0.55, by1), xytext=(bx1+0.55, by0), arrowprops=aw)
    ax.text(bx1+0.65, (by0+by1)/2,
            f'Building depth: {sy} px  ({CH:.0f} u)',
            ha='left', va='center', fontsize=7.5, color='#1A237E', rotation=90)

    # ── Compass rose ──────────────────────────────────────────────────────
    cx_c, cy_c = bx1+1.2, by1-0.8
    for deg, lbl, cl in [(90,'N','white'),(0,'E','#aaa'),(270,'S','#aaa'),(180,'W','#aaa')]:
        rad = np.radians(deg)
        ax.annotate('', xy=(cx_c+0.55*np.cos(rad), cy_c+0.55*np.sin(rad)),
                    xytext=(cx_c, cy_c),
                    arrowprops=dict(arrowstyle='->', color=cl, lw=2.0))
        ax.text(cx_c+0.78*np.cos(rad), cy_c+0.78*np.sin(rad), lbl,
                ha='center', va='center', color=cl,
                fontsize=9 if lbl=='N' else 7, fontweight='bold')
    ax.add_patch(plt.Circle((cx_c, cy_c), 0.5, ec='white', fc='none', lw=1.5))

    # ── Scale bar ─────────────────────────────────────────────────────────
    sb_x, sb_y = bx0, by0-1.15
    ax.plot([sb_x, sb_x+2.0], [sb_y, sb_y], color='#263238', lw=3, solid_capstyle='butt')
    for tick in [sb_x, sb_x+1.0, sb_x+2.0]:
        ax.plot([tick, tick], [sb_y-0.08, sb_y+0.08], color='#263238', lw=2)
    ax.fill_betweenx([sb_y-0.07, sb_y+0.07], sb_x, sb_x+1.0, color='#263238', alpha=0.9)
    ax.text(sb_x+1.0, sb_y-0.18, '5 u', ha='center', va='top', fontsize=7, color='#aaa')
    ax.text(sb_x+2.0, sb_y-0.18, '10 u', ha='center', va='top', fontsize=7, color='#aaa')

    # ── Legend ────────────────────────────────────────────────────────────
    items = [
        ("Large Zone",  "#FFE0B2"),
        ("Room",        "#B3E5FC"),
        ("Small Room",  "#C8E6C9"),
        ("Space",       "#F8BBD0"),
    ]
    lx, ly = bx0, by1+0.4
    ax.text(lx, ly+0.28, "Size categories:", fontsize=8.5,
            color='white', fontweight='bold')
    for i, (nm, cl) in enumerate(items):
        rx = lx + i * 2.1
        ax.add_patch(patches.Rectangle((rx, ly-0.22), 0.35, 0.35,
                                        facecolor=cl, edgecolor='#263238', lw=1, zorder=8))
        ax.text(rx+0.44, ly-0.05, nm, fontsize=7.5, color='#ddd', va='center')

    ax.plot([lx+4*2.1, lx+4*2.1+0.35], [ly-0.05, ly-0.05],
            color='#29B6F6', lw=4.5, solid_capstyle='round')
    ax.text(lx+4*2.1+0.44, ly-0.05, "Window / opening",
            fontsize=7.5, color='#ddd', va='center')

    # ── Title ─────────────────────────────────────────────────────────────
    rooms_n = len(norm)
    area    = detection_summary.get('total_area', 0)
    ax.text((bx0+bx1)/2, by1+0.92,
            'Top View — External Floor Plan (Orthographic)',
            ha='center', va='center', fontsize=14, fontweight='bold', color='white')
    ax.text((bx0+bx1)/2, by1+0.62,
            f'{rooms_n} rooms detected  ·  {area:,.0f} px² total  ·  Walls at 1:1 relative scale',
            ha='center', va='center', fontsize=8.5, color='#aaa')

    ax.set_xlim(bx0-0.8, bx1+2.0)
    ax.set_ylim(by0-1.6, by1+1.1)
    ax.set_aspect('equal')
    ax.axis('off')
    plt.tight_layout(pad=0)

    buf = io.BytesIO()
    plt.savefig(buf, format='png', dpi=150, bbox_inches='tight',
                facecolor='#0E1228')
    buf.seek(0)
    plt.close()
    return buf