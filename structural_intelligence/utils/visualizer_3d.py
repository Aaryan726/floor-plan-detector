"""
utils/visualizer_3d.py  —  Isometric 3D Building Model
Renders open-top rooms with walls, windows, coloured floors and simple
furniture — similar to the reference architectural isometric drawing.
"""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from matplotlib.patches import Patch
import numpy as np
import io

# ── Colour palette by room size ───────────────────────────────────────────
PALETTE = {
    "large":  {"floor": "#F5E6D3", "wall": "#DFD0BC", "edge": "#7A6045"},
    "medium": {"floor": "#D0E8F5", "wall": "#BBC9DA", "edge": "#355578"},
    "small":  {"floor": "#D0F0D0", "wall": "#BBC8BB", "edge": "#357835"},
    "tiny":   {"floor": "#F5D0E8", "wall": "#DAB8CB", "edge": "#785060"},
}
WALL_ALPHA   = 0.72
FLOOR_ALPHA  = 0.92
WINDOW_COLOR = (0.53, 0.81, 0.92, 0.45)
BG_COLOR     = '#0E1228'


def _hex(h, a=1.0):
    h = h.lstrip('#')
    r, g, b = (int(h[i:i+2], 16) / 255 for i in (0, 2, 4))
    return (r, g, b, a)


def _poly(ax, verts, fc, ec='#555555', alpha=0.8, lw=0.5):
    p = Poly3DCollection([verts], alpha=alpha)
    p.set_facecolor(fc)
    p.set_edgecolor(ec)
    p.set_linewidth(lw)
    ax.add_collection3d(p)


def _floor(ax, x, y, w, h, color, z=0):
    """Draw room floor with light tile grid."""
    _poly(ax, [(x,y,z),(x+w,y,z),(x+w,y+h,z),(x,y+h,z)],
          fc=_hex(color, FLOOR_ALPHA), ec='none', alpha=FLOOR_ALPHA)
    step = max(w, h) / 5
    kw   = dict(color='#BBBBBB', lw=0.25, alpha=0.4)
    for gx in np.arange(x + step, x + w, step):
        ax.plot([gx, gx], [y, y + h], [z, z], **kw)
    for gy in np.arange(y + step, y + h, step):
        ax.plot([x, x + w], [gy, gy], [z, z], **kw)


def _wall(ax, x1, y1, x2, y2, height, color, alpha=WALL_ALPHA):
    _poly(ax, [(x1,y1,0),(x2,y2,0),(x2,y2,height),(x1,y1,height)],
          fc=_hex(color, alpha), ec='#444444', alpha=alpha, lw=0.6)


def _wall_with_window(ax, x1, y1, x2, y2, height, color, win_frac=0.35):
    """Draw a wall with a window cutout (just overlay a glass rectangle)."""
    _wall(ax, x1, y1, x2, y2, height, color)
    # Determine midpoint of the wall segment
    mx = (x1 + x2) / 2
    my = (y1 + y2) / 2
    dx = x2 - x1
    dy = y2 - y1
    seg_len = np.sqrt(dx*dx + dy*dy)
    if seg_len < 0.01:
        return
    ux, uy = dx / seg_len, dy / seg_len
    hw  = seg_len * win_frac / 2
    wz0, wz1 = height * 0.28, height * 0.72
    wx0 = mx - ux * hw;  wy0 = my - uy * hw
    wx1 = mx + ux * hw;  wy1 = my + uy * hw
    _poly(ax, [(wx0,wy0,wz0),(wx1,wy1,wz0),(wx1,wy1,wz1),(wx0,wy0,wz1)],
          fc=WINDOW_COLOR, ec='#87CEEB', alpha=0.5, lw=1.0)
    # Window frame cross
    ax.plot([wx0, wx1], [wy0, wy1], [(wz0+wz1)/2]*2,
            color='#87CEEB', lw=0.7, alpha=0.7)
    ax.plot([(wx0+wx1)/2]*2, [(wy0+wy1)/2]*2, [wz0, wz1],
            color='#87CEEB', lw=0.7, alpha=0.7)


def _edge_lines(ax, x, y, w, h, height, edge_color):
    """Draw the 12 hard edges of the room box."""
    pts = [(x,y), (x+w,y), (x+w,y+h), (x,y+h)]
    kw  = dict(color=edge_color, lw=0.8, alpha=0.9)
    # Vertical edges
    for px, py in pts:
        ax.plot([px, px], [py, py], [0, height], **kw)
    # Top edges
    for i in range(4):
        p1, p2 = pts[i], pts[(i+1)%4]
        ax.plot([p1[0], p2[0]], [p1[1], p2[1]], [height, height], **kw)
    # Bottom edges
    for i in range(4):
        p1, p2 = pts[i], pts[(i+1)%4]
        ax.plot([p1[0], p2[0]], [p1[1], p2[1]], [0, 0], **kw)


def _box(ax, bx, by, bz, bw, bd, bh, color, alpha=0.88):
    """Generic solid box for furniture."""
    faces = [
        [(bx,by,bz),(bx+bw,by,bz),(bx+bw,by+bd,bz),(bx,by+bd,bz)],         # top
        [(bx,by,0), (bx+bw,by,0), (bx+bw,by,bz),   (bx,by,bz)],            # front
        [(bx,by+bd,0),(bx+bw,by+bd,0),(bx+bw,by+bd,bz),(bx,by+bd,bz)],     # back
        [(bx,by,0),(bx,by+bd,0),(bx,by+bd,bz),(bx,by,bz)],                  # left
        [(bx+bw,by,0),(bx+bw,by+bd,0),(bx+bw,by+bd,bz),(bx+bw,by,bz)],     # right
    ]
    shades = [1.0, 0.82, 0.70, 0.75, 0.85]
    for face, sh in zip(faces, shades):
        fc = _hex(color, alpha * sh)
        _poly(ax, face, fc=fc, ec='#333333', alpha=alpha, lw=0.4)


def _add_furniture(ax, room, room_type, nz):
    x, y, w, h = room["nx"], room["ny"], room["nw"], room["nh"]
    rt = room_type.lower()

    if "bedroom" in rt or "master" in rt or room.get("size_cat") == "medium":
        # Bed
        bw = min(w * 0.52, 1.1);  bd = min(h * 0.65, 1.5)
        bx = x + (w - bw) / 2;   by = y + h - bd - 0.15
        _box(ax, bx, by, 0.38, bw, bd, 0.38, '#8B7355')        # mattress
        _box(ax, bx, by + bd - 0.15, 0.0, bw, 0.18, 0.55, '#5C4033')  # headboard
        # Pillows
        for px in [bx + 0.1, bx + bw - 0.3]:
            _box(ax, px, by + bd - 0.3, 0.39, 0.2, 0.25, 0.1, '#F5F5DC')
        # Bedside table
        _box(ax, x + 0.1, by + bd * 0.3, 0, 0.35, 0.35, 0.4, '#7A6045')

    elif "living" in rt or "lounge" in rt or room.get("size_cat") == "large":
        sw = min(w * 0.5, 1.6);  sd = min(h * 0.28, 0.65)
        sx = x + (w - sw) / 2;  sy = y + 0.25
        # Sofa seat
        _box(ax, sx, sy, 0, sw, sd, 0.38, '#6B8E9F')
        # Sofa back
        _box(ax, sx, sy + sd - 0.08, 0.38, sw, 0.14, 0.42, '#5A7A8A')
        # Sofa arms
        _box(ax, sx, sy, 0, 0.14, sd, 0.5, '#5A7A8A')
        _box(ax, sx + sw - 0.14, sy, 0, 0.14, sd, 0.5, '#5A7A8A')
        # TV stand
        tv_w = min(w * 0.45, 1.1)
        tx   = x + (w - tv_w) / 2
        _box(ax, tx, y + h - 0.22, 0, tv_w, 0.16, 0.6, '#1C1C1C')
        # Coffee table
        _box(ax, sx + 0.15, sy + sd + 0.2, 0, sw * 0.55, 0.35, 0.32, '#A0785A')

    elif "kitchen" in rt:
        # Counter L-shape
        _box(ax, x + 0.1, y + 0.1, 0, min(w*0.7,1.8), 0.45, 0.72, '#9E9E9E')
        _box(ax, x + 0.1, y + 0.55, 0, 0.45, min(h*0.5,1.0), 0.72, '#9E9E9E')
        # Sink
        _box(ax, x + 0.2, y + 0.12, 0.72, 0.45, 0.38, 0.06, '#BDBDBD')

    elif "bath" in rt:
        # Bathtub
        _box(ax, x + 0.1, y + 0.1, 0, min(w*0.55,0.9), min(h*0.65,1.1), 0.42, '#C5CAE9')
        _box(ax, x + 0.12, y + 0.12, 0.42, min(w*0.51,0.86), min(h*0.61,1.06), 0.1, '#E8EAF6')
        # Toilet
        _box(ax, x + w - 0.52, y + 0.1, 0, 0.42, 0.55, 0.38, '#EEEEEE')

    elif "corridor" in rt or "hall" in rt:
        # Door mat
        _box(ax, x + w/2 - 0.2, y + 0.05, 0, 0.4, 0.25, 0.02, '#795548')


def _normalize(rooms_info, canvas=12.0):
    if not rooms_info:
        return []
    xs  = [r["x"] for r in rooms_info]
    ys  = [r["y"] for r in rooms_info]
    xs2 = [r["x"]+r["w"] for r in rooms_info]
    ys2 = [r["y"]+r["h"] for r in rooms_info]
    sx  = max(max(xs2)-min(xs), 1)
    sy  = max(max(ys2)-min(ys), 1)
    mx, my = min(xs), min(ys)
    NZ  = {"large":3.6,"medium":3.1,"small":2.7,"tiny":2.4}
    out = []
    for r in rooms_info:
        cat = r.get("size_cat","medium")
        out.append({
            **r,
            "nx": ((r["x"]-mx)/sx)*canvas,
            "ny": ((r["y"]-my)/sy)*canvas,
            "nw": (r["w"]/sx)*canvas,
            "nh": (r["h"]/sy)*canvas,
            "nz": NZ.get(cat, 3.1),
        })
    return out


def generate_3d_model(detection_summary, rooms_info=None, classified_rooms=None):
    """
    Returns BytesIO PNG of an isometric 3D building model.
    Uses real room positions and adds simple furniture by room type.
    """
    n_rooms    = max(1, detection_summary.get("rooms_detected", 1))
    n_walls    = max(1, detection_summary.get("wall_segments",  4))
    total_area = detection_summary.get("total_area", 50000)

    fig = plt.figure(figsize=(16, 11), facecolor=BG_COLOR)
    ax  = fig.add_subplot(111, projection='3d')
    ax.set_facecolor(BG_COLOR)

    # Room-type lookup
    type_lut = {}
    if classified_rooms:
        for r in classified_rooms:
            type_lut[r["id"]] = r["classification"]["type"]

    if rooms_info and len(rooms_info) > 0:
        norm  = _normalize(rooms_info, canvas=12.0)
        max_z = max(r["nz"] for r in norm)

        for room in norm:
            cat   = room.get("size_cat", "medium")
            pal   = PALETTE.get(cat, PALETTE["medium"])
            rtype = type_lut.get(room["id"], "Room")
            x, y, w, h, nz = room["nx"], room["ny"], room["nw"], room["nh"], room["nz"]

            # Floor
            _floor(ax, x, y, w, h, pal["floor"])

            # 4 walls — front/right get windows, back/left are plain
            _wall_with_window(ax, x,   y,   x+w, y,   nz, pal["wall"])  # front
            _wall(ax, x, y+h, x+w, y+h, nz, pal["wall"])                # back
            _wall_with_window(ax, x+w, y,   x+w, y+h, nz, pal["wall"])  # right
            _wall(ax, x,   y,   x,   y+h, nz, pal["wall"])              # left

            # Hard edges
            _edge_lines(ax, x, y, w, h, nz, pal["edge"])

            # Furniture
            _add_furniture(ax, room, rtype, nz)

            # Room label on ceiling plane
            ax.text(x+w/2, y+h/2, nz+0.08,
                    f"R{room['id']}", ha='center', va='bottom',
                    fontsize=7.5, color=pal["edge"], fontweight='bold', zorder=20)

        # Bounding box
        all_x2 = [r["nx"]+r["nw"] for r in norm]
        all_y2 = [r["ny"]+r["nh"] for r in norm]
        ax.set_xlim(min(r["nx"] for r in norm)-0.8, max(all_x2)+0.8)
        ax.set_ylim(min(r["ny"] for r in norm)-0.8, max(all_y2)+0.8)
        ax.set_zlim(0, max_z + 0.6)
        title = f"3D Isometric Model — {len(norm)} Rooms  (real positions)"
    else:
        # Generic fallback box
        width, depth, height = max(4, n_rooms*2), max(3, n_walls), 3.2
        fr = {"nx":0,"ny":0,"nw":width,"nh":depth,"nz":height,"id":1,"size_cat":"large"}
        _floor(ax, 0, 0, width, depth, PALETTE["large"]["floor"])
        _wall_with_window(ax,0,0,width,0,height,PALETTE["large"]["wall"])
        _wall(ax,0,depth,width,depth,height,PALETTE["large"]["wall"])
        _wall_with_window(ax,width,0,width,depth,height,PALETTE["large"]["wall"])
        _wall(ax,0,0,0,depth,height,PALETTE["large"]["wall"])
        _edge_lines(ax,0,0,width,depth,height,PALETTE["large"]["edge"])
        ax.set_xlim(-1,width+1); ax.set_ylim(-1,depth+1); ax.set_zlim(0,height+0.5)
        title = f"3D Model — {n_rooms} Room Layout (estimated)"

    # ── Isometric camera angle (matches reference image style) ───────────
    ax.view_init(elev=38, azim=225)

    # ── Axis styling ──────────────────────────────────────────────────────
    ax.set_title(title, color='white', fontsize=12, pad=14, fontweight='bold')
    ax.set_xlabel(''); ax.set_ylabel('')
    ax.set_zlabel('Height', color='#aaa', fontsize=7, labelpad=4)
    ax.tick_params(colors='#444', labelsize=0)
    for pane in [ax.xaxis.pane, ax.yaxis.pane, ax.zaxis.pane]:
        pane.fill = False
        pane.set_edgecolor('#1e2244')
    ax.grid(False)
    ax.set_xticks([]); ax.set_yticks([])

    # Legend
    legend_els = [
        Patch(fc=PALETTE["large"]["floor"],  alpha=0.9, label='Large Zone'),
        Patch(fc=PALETTE["medium"]["floor"], alpha=0.9, label='Room'),
        Patch(fc=PALETTE["small"]["floor"],  alpha=0.9, label='Small Room'),
        Patch(fc=PALETTE["tiny"]["floor"],   alpha=0.9, label='Space'),
        Patch(fc=(0.53,0.81,0.92,0.5),       label='Window / Glass'),
    ]
    ax.legend(handles=legend_els, loc='upper left',
              facecolor=BG_COLOR, edgecolor='#333355',
              labelcolor='white', fontsize=7.5, framealpha=0.9)

    ax.text2D(0.5, 0.01,
              f"Total area: {total_area:,.0f} px²  |  {n_rooms} rooms  |  {n_walls} wall segments",
              transform=ax.transAxes, ha='center', color='#777', fontsize=7)

    plt.tight_layout()

    buf = io.BytesIO()
    plt.savefig(buf, format='png', dpi=150, bbox_inches='tight',
                facecolor=BG_COLOR)
    buf.seek(0)
    plt.close()
    return buf