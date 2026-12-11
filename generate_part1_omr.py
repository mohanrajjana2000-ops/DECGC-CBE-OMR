import json
import os
import base64

# ==========================================================
# OMR தலைப்பு மற்றும் கோப்பு அமைப்புகள்
# ==========================================================
CENTRE_TITLE = "District Employment and Career Guidance Centre, Coimbatore - 29"
OUTPUT_HTML = "tnpsc_part1_omr.html"

# ==========================================================
# A4 Portrait Geometry (Name + PSTM Split + Mobile/DOB + 5.4mm Community)
# ==========================================================
W, H = 210.0, 297.0
PINK = "#E00070"
ALT_ROW_PINK = "#FCE8F0"
BLACK = "#000000"

# 4 Corner Registration Squares (6mm x 6mm)
MARKER_SIZE = 6.0
MARKERS = {
    "TL": (12.5, 9.5),
    "TR": (197.5, 9.5),
    "BL": (12.5, 287.5),
    "BR": (197.5, 287.5),
}

# 200 Questions Capsule Size (< 3.8 mm)
CAPSULE_W = 3.60
CAPSULE_H = 2.15

# Mobile & DOB Digit Bubble Size (0-9 Grid)
DIGIT_BUBBLE_W = 3.40
DIGIT_BUBBLE_H = 2.30

# PSTM (Yes / No) Capsule Size
PSTM_OPTIONS = ["Yes", "No"]
PSTM_W = 6.20
PSTM_H = 2.75

# Right-Side Vertical Community Options (5.4 mm)
COMM_OPTIONS = ["OC", "BC", "BCM", "MBC", "SC", "SCA", "ST"]
COMM_W = 5.40
COMM_H = 2.45

# Top 3 Boxes Coordinates (y = 18.0 to 64.5 mm)
TOP_Y = 18.0
TOP_H = 46.5
NAME_PART_H = 32.5  # மேல் பகுதி: Candidate Name (y = 18.0 to 50.5), கீழ் பகுதி: PSTM (y = 50.5 to 64.5)

NAME_BOX = {"x": 18.0, "y": TOP_Y, "w": 58.0, "h": TOP_H}
MOB_BOX = {"x": 78.0, "y": TOP_Y, "w": 58.0, "h": TOP_H}
DOB_BOX = {"x": 138.0, "y": TOP_Y, "w": 54.0, "h": TOP_H}

layout_data = {
    "shape": "capsule",
    "mode": "standard_4field_omr_pstm",
    "has_qr": False,
    "id_strip_rotate": False,
    "page_mm": [W, H],
    "markers_mm": MARKERS,
    "warp_width_mm": MARKERS["TR"][0] - MARKERS["TL"][0],
    "warp_height_mm": MARKERS["BL"][1] - MARKERS["TL"][1],
    "bubble_w_mm": CAPSULE_W,
    "bubble_h_mm": CAPSULE_H,
    "digit_w_mm": DIGIT_BUBBLE_W,
    "digit_h_mm": DIGIT_BUBBLE_H,
    "pstm_w_mm": PSTM_W,
    "pstm_h_mm": PSTM_H,
    "community_w_mm": COMM_W,
    "community_h_mm": COMM_H,
    "id_strip_mm": {
        "x": round(NAME_BOX["x"] - MARKERS["TL"][0], 3),
        "y": round(NAME_BOX["y"] - MARKERS["TL"][1], 3),
        "w": NAME_BOX["w"],
        "h": NAME_PART_H,
    },
    "pstm": {},
    "mobile_digits": [],
    "dob_digits": [],
    "community": {},
    "questions": {}
}

# ==========================================================
# SVG Helper Functions
# ==========================================================
def rect(buf, x, y, w, h, stroke=PINK, fill="none", sw=0.32):
    buf.append(
        f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" '
        f'stroke="{stroke}" fill="{fill}" stroke-width="{sw}"/>'
    )

def line(buf, x1, y1, x2, y2, stroke=PINK, sw=0.32, dash=""):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    buf.append(
        f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" '
        f'stroke="{stroke}" stroke-width="{sw}"{d}/>'
    )

def text(buf, x, y, content, size=2.3, color=PINK, anchor="start", bold=False):
    weight = "bold" if bold else "normal"
    safe = (
        str(content)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )
    buf.append(
        f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size:.2f}" fill="{color}" '
        f'text-anchor="{anchor}" font-weight="{weight}">{safe}</text>'
    )

def capsule_bubble(buf, cx, cy, label, w=CAPSULE_W, h=CAPSULE_H, stroke=PINK, font_scale=1.36):
    x = cx - w / 2.0
    y = cy - h / 2.0
    r = h / 2.0
    buf.append(
        f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" '
        f'rx="{r:.2f}" ry="{r:.2f}" stroke="{stroke}" fill="#FFFFFF" stroke-width="0.26"/>'
    )
    buf.append(
        f'<text x="{cx:.2f}" y="{cy + r * 0.44:.2f}" font-size="{r * font_scale:.2f}" '
        f'fill="{stroke}" text-anchor="middle" font-weight="bold">{label}</text>'
    )

def render_tn_govt_emblem(buf, cx, cy, r=5.6, color=PINK):
    """தமிழ்நாடு அரசு இலச்சினை (Vector Emblem)."""
    buf.append(f'<g transform="translate({cx:.2f},{cy:.2f})">')
    buf.append(f'<circle cx="0" cy="0" r="{r:.2f}" stroke="{color}" fill="#FFFFFF" stroke-width="0.40"/>')
    buf.append(f'<circle cx="0" cy="0" r="{r - 0.92:.2f}" stroke="{color}" fill="none" stroke-width="0.22"/>')
    buf.append(
        f'<text x="0" y="{-r + 1.50:.2f}" font-size="0.85" fill="{color}" '
        f'text-anchor="middle" font-weight="bold">தமிழ்நாடு அரசு</text>'
    )
    for kx in (-1.05, -0.52, 0.0, 0.52, 1.05):
        buf.append(f'<line x1="{kx:.2f}" y1="-3.25" x2="{kx:.2f}" y2="-2.75" stroke="{color}" stroke-width="0.22"/>')
    tiers = [
        (-1.30, -2.75, 2.60, 0.46),
        (-1.55, -2.24, 3.10, 0.50),
        (-1.80, -1.69, 3.60, 0.53),
        (-2.05, -1.11, 4.10, 0.56),
        (-2.30, -0.50, 4.60, 0.60),
        (-2.55,  0.14, 5.10, 0.70),
    ]
    for tx, ty, tw, th in tiers:
        buf.append(f'<rect x="{tx:.2f}" y="{ty:.2f}" width="{tw:.2f}" height="{th:.2f}" stroke="{color}" fill="none" stroke-width="0.24"/>')
    buf.append(f'<rect x="-0.52" y="0.24" width="1.04" height="0.60" fill="{color}"/>')
    buf.append(f'<line x1="-2.65" y1="-1.75" x2="-3.50" y2="1.15" stroke="{color}" stroke-width="0.26"/>')
    buf.append(f'<rect x="-4.20" y="-1.70" width="1.40" height="0.90" stroke="{color}" fill="none" stroke-width="0.22"/>')
    buf.append(f'<line x1="2.65" y1="-1.75" x2="3.50" y2="1.15" stroke="{color}" stroke-width="0.26"/>')
    buf.append(f'<rect x="2.80" y="-1.70" width="1.40" height="0.90" stroke="{color}" fill="none" stroke-width="0.22"/>')
    buf.append(f'<rect x="-1.10" y="1.02" width="2.20" height="0.92" rx="0.2" stroke="{color}" fill="none" stroke-width="0.24"/>')
    buf.append(f'<circle cx="0" cy="2.28" r="0.32" stroke="{color}" fill="none" stroke-width="0.22"/>')
    buf.append(f'<rect x="-1.60" y="1.98" width="3.20" height="0.58" stroke="{color}" fill="none" stroke-width="0.24"/>')
    buf.append(
        f'<text x="0" y="{r - 0.82:.2f}" font-size="0.80" fill="{color}" '
        f'text-anchor="middle" font-weight="bold">வாய்மையே வெல்லும்</text>'
    )
    buf.append('</g>')

# ==========================================================
# OMR SVG உருவாக்குதல்
# ==========================================================
svg = []

# 1. 4 Corner Registration Squares
for _, (mx, my) in MARKERS.items():
    rect(
        svg,
        mx - MARKER_SIZE / 2,
        my - MARKER_SIZE / 2,
        MARKER_SIZE,
        MARKER_SIZE,
        stroke="none",
        fill=BLACK,
    )

# 2. Top Title Header
if os.path.exists("logo.png"):
    with open("logo.png", "rb") as lf:
        b64_logo = base64.b64encode(lf.read()).decode("utf-8")
    svg.append(
        f'<image x="18.7" y="5.6" width="11.2" height="11.2" '
        f'href="data:image/png;base64,{b64_logo}"/>'
    )
else:
    render_tn_govt_emblem(svg, cx=24.3, cy=11.2, r=5.6, color=PINK)

text(svg, 105.0, 8.7, CENTRE_TITLE, size=2.55, anchor="middle", bold=True)
text(svg, 105.0, 12.3, "Part-I / பகுதி-I  —  OMR ANSWER SHEET / விடைத்தாள்", size=2.35, anchor="middle", bold=True)
text(
    svg,
    105.0,
    15.5,
    "Section-I / பிரிவு-I (Use Black Ballpoint Pen Only)",
    size=1.95,
    anchor="middle",
    bold=True,
)

rect(svg, 176.5, 6.5, 15.5, 7.4, sw=0.45)
text(svg, 182.2, 9.8, "Page", size=2.05, anchor="middle", bold=True)
text(svg, 188.0, 10.2, "1", size=2.7, anchor="middle", bold=True)
text(svg, 184.25, 12.8, "பக்கம்", size=1.85, anchor="middle")

# ==========================================================
# 3. Top-Left Box: Split into Candidate Name (Top) + PSTM Yes/No (Bottom)
# ==========================================================
rect(svg, NAME_BOX["x"], NAME_BOX["y"], NAME_BOX["w"], NAME_BOX["h"], sw=0.4)
line(svg, NAME_BOX["x"], TOP_Y + 5.2, NAME_BOX["x"] + NAME_BOX["w"], TOP_Y + 5.2, sw=0.35)
text(svg, NAME_BOX["x"] + NAME_BOX["w"] / 2, TOP_Y + 3.6, "CANDIDATE NAME", size=2.1, anchor="middle", bold=True)

text(svg, NAME_BOX["x"] + 2.2, TOP_Y + 8.6, "Name (in CAPITAL letters):", size=1.80, bold=True)
for line_y in (TOP_Y + 18.5, TOP_Y + 28.5):
    line(svg, NAME_BOX["x"] + 2.5, line_y, NAME_BOX["x"] + NAME_BOX["w"] - 2.5, line_y, stroke="#D870A0", sw=0.28, dash="1.0,0.8")

# PSTM பிரிவு கோடு (y = 50.5 mm)
PSTM_TOP_Y = TOP_Y + NAME_PART_H
line(svg, NAME_BOX["x"], PSTM_TOP_Y, NAME_BOX["x"] + NAME_BOX["w"], PSTM_TOP_Y, sw=0.38)

text(svg, NAME_BOX["x"] + 2.2, PSTM_TOP_Y + 6.4, "PSTM :", size=2.15, bold=True)
text(svg, NAME_BOX["x"] + 2.2, PSTM_TOP_Y + 10.2, "(Tamil Medium)", size=1.65)

pstm_positions = [("Yes", 49.0), ("No", 64.0)]
pstm_cy = PSTM_TOP_Y + 7.0
for p_lbl, p_cx in pstm_positions:
    capsule_bubble(svg, p_cx, pstm_cy, p_lbl, w=PSTM_W, h=PSTM_H, font_scale=1.15)
    layout_data["pstm"][p_lbl] = [
        round(p_cx - MARKERS["TL"][0], 3),
        round(pstm_cy - MARKERS["TL"][1], 3),
    ]

# ==========================================================
# 4. Top-Middle Box: 10-Digit Mobile Number + 0-9 Shading Grid (x = 78.0 to 136.0)
# ==========================================================
rect(svg, MOB_BOX["x"], MOB_BOX["y"], MOB_BOX["w"], MOB_BOX["h"], sw=0.4)
line(svg, MOB_BOX["x"], TOP_Y + 4.8, MOB_BOX["x"] + MOB_BOX["w"], TOP_Y + 4.8, sw=0.35)
text(svg, MOB_BOX["x"] + MOB_BOX["w"] / 2, TOP_Y + 3.4, "MOBILE NUMBER", size=2.05, anchor="middle", bold=True)

MOB_COL_W = 5.20
MOB_START_X = MOB_BOX["x"] + 3.0  # 81.0 mm
WRITE_BOX_Y = TOP_Y + 5.4
WRITE_BOX_H = 4.8
GRID_START_Y = TOP_Y + 11.4
DIGIT_ROW_STEP = 3.42

line(svg, MOB_BOX["x"], TOP_Y + 10.8, MOB_BOX["x"] + MOB_BOX["w"], TOP_Y + 10.8, sw=0.32)

for col_idx in range(10):
    bx = MOB_START_X + col_idx * MOB_COL_W
    cx = bx + MOB_COL_W / 2.0
    rect(svg, bx, WRITE_BOX_Y, MOB_COL_W, WRITE_BOX_H, stroke=PINK, fill="#FFFFFF", sw=0.28)
    col_coords = {}
    for digit in range(10):
        cy = GRID_START_Y + (digit + 0.5) * DIGIT_ROW_STEP
        capsule_bubble(svg, cx, cy, str(digit), w=DIGIT_BUBBLE_W, h=DIGIT_BUBBLE_H, font_scale=1.32)
        col_coords[str(digit)] = [
            round(cx - MARKERS["TL"][0], 3),
            round(cy - MARKERS["TL"][1], 3),
        ]
    layout_data["mobile_digits"].append(col_coords)

# ==========================================================
# 5. Top-Right Box: Date of Birth (DD/MM/YYYY) + 0-9 Shading Grid (x = 138.0 to 192.0)
# ==========================================================
rect(svg, DOB_BOX["x"], DOB_BOX["y"], DOB_BOX["w"], DOB_BOX["h"], sw=0.4)
line(svg, DOB_BOX["x"], TOP_Y + 4.8, DOB_BOX["x"] + DOB_BOX["w"], TOP_Y + 4.8, sw=0.35)
text(svg, DOB_BOX["x"] + DOB_BOX["w"] / 2, TOP_Y + 3.4, "DATE OF BIRTH (DD/MM/YYYY)", size=1.95, anchor="middle", bold=True)
line(svg, DOB_BOX["x"], TOP_Y + 10.8, DOB_BOX["x"] + DOB_BOX["w"], TOP_Y + 10.8, sw=0.32)

DOB_COL_W = 5.20
dob_cur_x = DOB_BOX["x"] + 3.7  # 141.7 mm

for grp_idx, count in enumerate([2, 2, 4]):  # DD, MM, YYYY
    for _ in range(count):
        cx = dob_cur_x + DOB_COL_W / 2.0
        rect(svg, dob_cur_x, WRITE_BOX_Y, DOB_COL_W, WRITE_BOX_H, stroke=PINK, fill="#FFFFFF", sw=0.28)
        col_coords = {}
        for digit in range(10):
            cy = GRID_START_Y + (digit + 0.5) * DIGIT_ROW_STEP
            capsule_bubble(svg, cx, cy, str(digit), w=DIGIT_BUBBLE_W, h=DIGIT_BUBBLE_H, font_scale=1.32)
            col_coords[str(digit)] = [
                round(cx - MARKERS["TL"][0], 3),
                round(cy - MARKERS["TL"][1], 3),
            ]
        layout_data["dob_digits"].append(col_coords)
        dob_cur_x += DOB_COL_W

    if grp_idx < 2:
        text(svg, dob_cur_x + 1.25, WRITE_BOX_Y + 3.6, "/", size=2.3, anchor="middle", bold=True)
        line(svg, dob_cur_x + 1.25, TOP_Y + 11.2, dob_cur_x + 1.25, TOP_Y + TOP_H - 1.0, stroke="#E5A0C0", sw=0.25, dash="0.8,0.8")
        dob_cur_x += 2.5

# ==========================================================
# 6. Main 200-Question Grid (3 Columns x 50.0 mm = 150.0 mm, Capsule = 3.60 mm)
# ==========================================================
GRID_X, GRID_Y, COL_W = 18.0, 68.5, 50.0
GRID_W = COL_W * 3          # 150.0 mm (x = 18.0 to 168.0)
ROW_STEP = 3.28
GRID_H = 67 * ROW_STEP      # 219.76 mm (y = 68.50 to 288.26)
OPTIONS = ["A", "B", "C", "D", "E"]

col_specs = [
    (GRID_X, 1, 67),
    (GRID_X + COL_W, 68, 134),
    (GRID_X + 2 * COL_W, 135, 200),
]

for col_x, q_start, q_end in col_specs:
    for idx, q_num in enumerate(range(q_start, q_end + 1)):
        if q_num % 2 == 1:
            rect(svg, col_x, GRID_Y + idx * ROW_STEP, COL_W, ROW_STEP, stroke="none", fill=ALT_ROW_PINK)

rect(svg, GRID_X, GRID_Y, GRID_W, GRID_H, sw=0.4)
line(svg, GRID_X + COL_W, GRID_Y, GRID_X + COL_W, GRID_Y + GRID_H, sw=0.35)
line(svg, GRID_X + 2 * COL_W, GRID_Y, GRID_X + 2 * COL_W, GRID_Y + GRID_H, sw=0.35)

# இடது மற்றும் வலது ஓர Timing Bars
rect(svg, 10.5, 65.0, 4.0, 1.2, stroke="none", fill=BLACK)
rect(svg, 195.5, 65.0, 4.0, 1.2, stroke="none", fill=BLACK)
for r_idx in range(67):
    cy_bar = GRID_Y + (r_idx + 0.5) * ROW_STEP
    rect(svg, 10.5, cy_bar - 0.6, 4.0, 1.2, stroke="none", fill=BLACK)
    rect(svg, 195.5, cy_bar - 0.6, 4.0, 1.2, stroke="none", fill=BLACK)

for col_x, q_start, q_end in col_specs:
    text(svg, col_x + 4.8, 67.4, "Q.No.", size=2.10, anchor="middle", bold=True)
    text(svg, col_x + 29.0, 67.4, "Answer", size=2.10, anchor="middle", bold=True)

    for idx, q_num in enumerate(range(q_start, q_end + 1)):
        cy = GRID_Y + (idx + 0.5) * ROW_STEP
        text(svg, col_x + 7.2, cy + 0.72, str(q_num), size=2.10, anchor="end", bold=True)

        q_bubbles = {}
        for opt_idx, opt_lbl in enumerate(OPTIONS):
            cx = col_x + 12.5 + opt_idx * 8.4
            capsule_bubble(svg, cx, cy, opt_lbl, w=CAPSULE_W, h=CAPSULE_H)
            q_bubbles[opt_lbl] = [
                round(cx - MARKERS["TL"][0], 3),
                round(cy - MARKERS["TL"][1], 3),
            ]
        layout_data["questions"][str(q_num)] = q_bubbles

# ==========================================================
# 7. Right-Side Gap: Vertical Community Box (5.40 mm x 2.45 mm Capsules)
# ==========================================================
COMM_BOX_X = 171.0
COMM_BOX_Y = 68.5
COMM_BOX_W = 21.0
COMM_BOX_H = 72.0

rect(svg, COMM_BOX_X, COMM_BOX_Y, COMM_BOX_W, COMM_BOX_H, sw=0.4)
line(svg, COMM_BOX_X, COMM_BOX_Y + 5.8, COMM_BOX_X + COMM_BOX_W, COMM_BOX_Y + 5.8, sw=0.35)
text(svg, COMM_BOX_X + COMM_BOX_W / 2, COMM_BOX_Y + 4.0, "COMMUNITY", size=2.05, anchor="middle", bold=True)
text(svg, COMM_BOX_X + COMM_BOX_W / 2, COMM_BOX_Y + 9.2, "(Shade One)", size=1.65, anchor="middle")

for idx, comm_lbl in enumerate(COMM_OPTIONS):
    c_cx = COMM_BOX_X + COMM_BOX_W / 2.0
    c_cy = COMM_BOX_Y + 14.8 + idx * 8.2
    capsule_bubble(svg, c_cx, c_cy, comm_lbl, w=COMM_W, h=COMM_H, font_scale=1.05)
    layout_data["community"][comm_lbl] = [
        round(c_cx - MARKERS["TL"][0], 3),
        round(c_cy - MARKERS["TL"][1], 3),
    ]

# ==========================================================
# HTML & JSON கோப்புகளைச் சேமித்தல்
# ==========================================================
full_html = f"""<!DOCTYPE html>
<html lang="ta">
<head>
<meta charset="UTF-8">
<title>TNPSC Part-I 200-Q OMR Answer Sheet</title>
<style>
  @page {{
    size: A4 portrait;
    margin: 0;
  }}
  body {{
    margin: 0;
    padding: 0;
    background: #ffffff;
    font-family: "Nirmala UI", "Latha", Arial, sans-serif;
  }}
  .sheet {{
    width: 210mm;
    height: 297mm;
  }}
  svg {{
    width: 210mm;
    height: 297mm;
    display: block;
  }}
</style>
</head>
<body>
  <div class="sheet">
    <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}">
      <rect x="0" y="0" width="{W}" height="{H}" fill="#ffffff"/>
      {"".join(svg)}
    </svg>
  </div>
</body>
</html>
"""

with open(OUTPUT_HTML, "w", encoding="utf-8") as f:
    f.write(full_html)

with open("omr_part1_layout.json", "w", encoding="utf-8") as f:
    json.dump(layout_data, f, indent=2)

print(f"Success! '{OUTPUT_HTML}' மற்றும் 'omr_part1_layout.json' உருவாக்கப்பட்டுவிட்டன.")