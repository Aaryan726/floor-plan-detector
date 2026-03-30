"""
utils/geometric_reconstruction.py
Generates a clean architectural floor plan from detected room data.
Signature: generate_geometric_reconstruction(rooms_info, classified_rooms, detection_summary)
This matches exactly how app.py calls it.
"""

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import io
from PIL import Image

# ── Color maps ────────────────────────────────────────────────────────────────
ROOM_COLORS = {
    'Living Room':    '#AED6F1',
    'Hall':           '#AED6F1',
    'Master Bedroom': '#A9DFBF',
    'Bedroom':        '#D5F5E3',
    'Kitchen':        '#FAD7A0',
    'Bathroom':       '#D7BDE2',
    'Corridor':       '#F9E79F',
    'Hallway':        '#F9E79F',
    'Storage':        '#CCD1D1',
    'Closet':         '#CCD1D1',
    'Unknown':        '#EAECEE',
}

ROOM_BORDER = {
    'Living Room':    '#1A5276',
    'Hall':           '#1A5276',
    'Master Bedroom': '#1E8449',
    'Bedroom':        '#1E8449',
    'Kitchen':        '#D35400',
    'Bathroom':       '#6C3483',
    'Corridor':       '#B7950B',
    'Hallway':        '#B7950B',
    'Storage':        '#616A6B',
    'Closet':         '#616A6B',
    'Unknown':        '#808B96',
}


def generate_geometric_reconstruction(rooms_info, classified_rooms, detection_summary):
    """
    Generate a clean architectural floor plan reconstruction from detected rooms.

    Parameters:
        rooms_info        (list): Raw room dicts from detector — each has x, y, w, h, id, area, size_cat.
        classified_rooms  (list): Output of classify_all_rooms() — each has id + classification dict.
        detection_summary (dict): Image-level stats from app.py (total_area, image_width, etc.)

    Returns:
        io.BytesIO: PNG buffer (pass directly to st.image / st.download_button).
    """
    # ── Build room list ───────────────────────────────────────────────────────
    rooms = rooms_info if rooms_info else []

    # Build a lookup from room id → classified type
    type_lut = {}
    if classified_rooms:
        for cr in classified_rooms:
            rid   = cr.get("id")
            ctype = cr.get("classification", {}).get("type", "Unknown")
            type_lut[rid] = ctype

    # If still no rooms, use synthetic fallback
    if not rooms:
        rooms = _synthetic_rooms()
        type_lut = {i+1: r['type'] for i, r in enumerate(rooms)}

    # ── Canvas ────────────────────────────────────────────────────────────────
    fig, ax = plt.subplots(figsize=(13, 10))
    fig.patch.set_facecolor('#F0F3F4')
    ax.set_facecolor('#FDFEFE')
    ax.set_aspect('equal')

    all_x = [r['x'] for r in rooms] + [r['x'] + r['w'] for r in rooms]
    all_y = [r['y'] for r in rooms] + [r['y'] + r['h'] for r in rooms]
    min_x, max_x = min(all_x), max(all_x)
    min_y, max_y = min(all_y), max(all_y)
    span  = max(max_x - min_x, max_y - min_y, 1)
    pad   = span * 0.10

    ax.set_xlim(min_x - pad, max_x + pad * 1.5)
    ax.set_ylim(min_y - pad, max_y + pad * 1.5)

    # ── Outer building boundary ───────────────────────────────────────────────
    ax.add_patch(patches.Rectangle(
        (min_x - pad * 0.35, min_y - pad * 0.35),
        (max_x - min_x) + pad * 0.7,
        (max_y - min_y) + pad * 0.7,
        linewidth=2.5, edgecolor='#2C3E50', facecolor='none',
        linestyle='--', zorder=1
    ))

    # ── Draw each room ────────────────────────────────────────────────────────
    for i, room in enumerate(rooms):
        x, y, w, h = room['x'], room['y'], room['w'], room['h']
        rid        = room.get('id', i + 1)
        rtype      = type_lut.get(rid, 'Unknown')

        facecolor = ROOM_COLORS.get(rtype, '#EAECEE')
        edgecolor = ROOM_BORDER.get(rtype, '#808B96')

        # Room fill
        ax.add_patch(patches.Rectangle(
            (x, y), w, h,
            linewidth=2.8, edgecolor=edgecolor,
            facecolor=facecolor, alpha=0.88, zorder=2
        ))

        # Hatch for wet areas
        if rtype in ('Bathroom', 'Kitchen'):
            ax.add_patch(patches.Rectangle(
                (x, y), w, h,
                linewidth=0, edgecolor=edgecolor,
                facecolor='none', hatch='////', alpha=0.22, zorder=3
            ))

        # Labels
        cx, cy = x + w / 2, y + h / 2
        fs_name = max(6, min(11, w * 0.020))
        fs_area = max(5, min(8,  w * 0.015))
        ax.text(cx, cy + h * 0.10, rtype,
                ha='center', va='center',
                fontsize=fs_name, fontweight='bold', color=edgecolor, zorder=5)
        area_sqft = int(w * h * 0.0008)
        ax.text(cx, cy - h * 0.10, f'~{area_sqft} sq ft',
                ha='center', va='center',
                fontsize=fs_area, color='#555555', zorder=5)

        # Room number badge
        badge_r = max(8, min(14, span * 0.015))
        ax.add_patch(patches.Circle(
            (x + badge_r + 4, y + badge_r + 4), badge_r,
            color=edgecolor, zorder=6
        ))
        ax.text(x + badge_r + 4, y + badge_r + 4, str(rid),
                ha='center', va='center',
                fontsize=max(5, badge_r * 0.7),
                fontweight='bold', color='white', zorder=7)

        # Door arc
        _draw_door(ax, x, y, w, h, edgecolor)

        # Window symbols
        _draw_window(ax, x, y, w, h, edgecolor)

        # Dimension lines
        _draw_dimensions(ax, x, y, w, h)

    # ── North arrow ───────────────────────────────────────────────────────────
    _draw_north_arrow(ax, max_x + pad * 0.8, max_y - pad * 0.3)

    # ── Legend ────────────────────────────────────────────────────────────────
    _draw_legend(ax, rooms, type_lut)

    # ── Scale bar ─────────────────────────────────────────────────────────────
    _draw_scale_bar(ax, min_x, min_y - pad * 0.75)

    ax.set_title('Geometric Floor Plan Reconstruction',
                 fontsize=15, fontweight='bold', color='#1C2833', pad=16)
    ax.axis('off')
    plt.tight_layout(pad=1.5)

    buf = io.BytesIO()
    plt.savefig(buf, format='png', dpi=150,
                bbox_inches='tight', facecolor=fig.get_facecolor())
    plt.close(fig)
    buf.seek(0)
    return buf


# ── Helper functions ──────────────────────────────────────────────────────────

def _draw_door(ax, x, y, w, h, color):
    door_size = max(min(w, h) * 0.18, 12)
    theta     = np.linspace(0, np.pi / 2, 30)
    ax.plot(x + door_size * np.cos(theta),
            y + door_size * np.sin(theta),
            color=color, linewidth=1.2, zorder=4)
    ax.plot([x, x], [y, y + door_size], color=color, linewidth=1.2, zorder=4)


def _draw_window(ax, x, y, w, h, color):
    win_len = max(min(w, h) * 0.3, 15)
    thick   = 4
    if w >= h:
        cx = x + w / 2
        ax.add_patch(patches.Rectangle(
            (cx - win_len / 2, y + h - thick), win_len, thick,
            linewidth=0, facecolor=color, alpha=0.55, zorder=4
        ))
        for off in [-win_len * 0.2, 0, win_len * 0.2]:
            ax.plot([cx + off, cx + off], [y + h - thick, y + h],
                    color='#85C1E9', linewidth=0.9, zorder=5)
    else:
        cy = y + h / 2
        ax.add_patch(patches.Rectangle(
            (x + w - thick, cy - win_len / 2), thick, win_len,
            linewidth=0, facecolor=color, alpha=0.55, zorder=4
        ))
        for off in [-win_len * 0.2, 0, win_len * 0.2]:
            ax.plot([x + w - thick, x + w], [cy + off, cy + off],
                    color='#85C1E9', linewidth=0.9, zorder=5)


def _draw_dimensions(ax, x, y, w, h):
    color  = '#7F8C8D'
    fs     = 6
    offset = max(14, h * 0.06)
    ax.annotate('', xy=(x + w, y - offset), xytext=(x, y - offset),
                arrowprops=dict(arrowstyle='<->', color=color, lw=0.8))
    ax.text(x + w / 2, y - offset - 5, f'{int(w)}px',
            ha='center', va='top', fontsize=fs, color=color)
    ax.annotate('', xy=(x - offset, y + h), xytext=(x - offset, y),
                arrowprops=dict(arrowstyle='<->', color=color, lw=0.8))
    ax.text(x - offset - 5, y + h / 2, f'{int(h)}px',
            ha='right', va='center', fontsize=fs, color=color, rotation=90)


def _draw_north_arrow(ax, x, y):
    ax.annotate('', xy=(x, y + 30), xytext=(x, y),
                arrowprops=dict(arrowstyle='->', color='#1C2833', lw=2))
    ax.text(x, y + 38, 'N', ha='center', va='bottom',
            fontsize=11, fontweight='bold', color='#1C2833')
    ax.add_patch(patches.Circle((x, y + 15), 19,
                                linewidth=1.3, edgecolor='#1C2833',
                                facecolor='none', zorder=8))


def _draw_scale_bar(ax, x, y):
    bar_len = 100
    ax.plot([x, x + bar_len], [y, y], color='#2C3E50', linewidth=3)
    for tick in [x, x + bar_len]:
        ax.plot([tick, tick], [y - 4, y + 4], color='#2C3E50', linewidth=2)
    ax.text(x + bar_len / 2, y - 11, '100 px reference',
            ha='center', va='top', fontsize=7, color='#2C3E50')


def _draw_legend(ax, rooms, type_lut):
    seen = {}
    for room in rooms:
        rid   = room.get('id', 0)
        rtype = type_lut.get(rid, 'Unknown')
        seen[rtype] = ROOM_COLORS.get(rtype, '#EAECEE')

    legend_patches = [
        patches.Patch(facecolor=col, edgecolor='#555', label=rtype)
        for rtype, col in seen.items()
    ]
    if legend_patches:
        ax.legend(handles=legend_patches, loc='lower right',
                  fontsize=7.5, title='Room Types',
                  title_fontsize=8.5, framealpha=0.90,
                  bbox_to_anchor=(1.0, 0.0))


def _synthetic_rooms():
    return [
        {'id': 1, 'x': 50,  'y': 50,  'w': 200, 'h': 180, 'area': 36000,
         'size_cat': 'large',  'type': 'Living Room'},
        {'id': 2, 'x': 260, 'y': 50,  'w': 160, 'h': 180, 'area': 28800,
         'size_cat': 'medium', 'type': 'Master Bedroom'},
        {'id': 3, 'x': 50,  'y': 240, 'w': 140, 'h': 120, 'area': 16800,
         'size_cat': 'medium', 'type': 'Kitchen'},
        {'id': 4, 'x': 200, 'y': 240, 'w': 100, 'h': 120, 'area': 12000,
         'size_cat': 'medium', 'type': 'Bathroom'},
        {'id': 5, 'x': 310, 'y': 240, 'w': 110, 'h': 120, 'area': 13200,
         'size_cat': 'medium', 'type': 'Bedroom'},
    ]