# pages/2_Capsule_Wardrobe_Generator.py
import itertools
import io
import csv
import random
from typing import List, Dict
import streamlit as st
import itertools
import io
import csv
import random
from typing import List, Dict
import streamlit as st
SHOW_IMAGES = st.sidebar.toggle("Show outfit images", False)

ITEM_IMAGES = {
    "V-neck knit": "assets/vneck_knit.jpg",
    "Striped tee": "assets/striped_tee.jpg",
    "Silk blouse": "assets/silk_blouse.jpg",
    "Camisole": "assets/camisole.jpg",

    "high-waist trouser": "assets/high_waist_trouser.jpg",
    "Blue straight jeans": "assets/blue_straight_jeans.jpg",
    "Beige chinos": "assets/beige_chinos.jpg",

    "Trench coat": "assets/trench_coat.jpg",
    "Wool coat": "assets/wool_coat.jpg",
    "Navy blazer": "assets/navy_blazer.jpg",
    "Cardigan": "assets/cardigan.jpg",

    "Ballet flats": "assets/ballet_flats.jpg",
    "Ankle boots": "assets/ankle_boots.jpg",
    "White sneakers": "assets/white_sneakers.jpg",

    "Crossbody bag": "assets/crossbody_bag.jpg",
    "Gold hoops": "assets/gold_hoops.jpg",
    "Leather belt": "assets/leather_belt.jpg",
}

import os
def show_item(name):
    st.markdown(f"**{name}**")

    # NEW: Only show images if toggle is ON
    if SHOW_IMAGES:
        path = ITEM_IMAGES.get(name)
        if path and os.path.exists(path):
            st.image(path, width=160)
        else:
            st.write("(image coming soon)")
    else:
        # If toggle is OFF → do not show any image
        st.write("")  # Just space below item name

st.set_page_config(page_title="Capsule Wardrobe Generator 👗", page_icon="🧩", layout="wide")

# -----------------------
# Small helpers / data
# -----------------------
STYLE_PRESETS = {
    "Minimalist": {
        "palette": ["Black", "White", "Beige", "Navy", "Gray"],
        "cuts": ["straight", "boxy", "slim"],
        "textures": ["cotton", "wool", "denim", "leather"],
    },
    "Classic Chic": {
        "palette": ["Navy", "Ivory", "Camel", "Black"],
        "cuts": ["tailored", "slim", "straight"],
        "textures": ["wool", "silk", "cotton", "tweed"],
    },
    "Soft Girl": {
        "palette": ["Cream", "Blush", "Beige", "Light Gray"],
        "cuts": ["soft", "relaxed", "cropped"],
        "textures": ["knit", "cotton", "mohair"],
    },
    "Streetwear": {
        "palette": ["Black", "Gray", "White", "Olive"],
        "cuts": ["oversized", "straight", "relaxed"],
        "textures": ["fleece", "denim", "nylon"],
    },
    "Old Money": {
        "palette": ["Navy", "White", "Camel", "Forest"],
        "cuts": ["tailored", "straight", "slim"],
        "textures": ["cashmere", "wool", "cotton", "silk"],
    },
}

BODY_GUIDE = {
    "Hourglass":   {"tops": ["V-neck knit", "wrap blouse"], "bottoms": ["high-waist trouser", "A-line skirt"]},
    "Rectangle":   {"tops": ["peplum top", "structured blazer"], "bottoms": ["pleated trouser", "slim jean"]},
    "Pear":        {"tops": ["boat-neck tee", "shoulder-detail blouse"], "bottoms": ["wide-leg trouser", "A-line skirt"]},
    "Inverted triangle": {"tops": ["V-neck tee", "simple shirt"], "bottoms": ["wide-leg trouser", "straight jean"]},
    "Apple":       {"tops": ["flowy blouse", "open cardigan"], "bottoms": ["straight trouser", "bias skirt"]},
}

# Minimal “catalogue” (intentionnellement simple et offline)
CATALOGUE = {
    "Tops": [
        "White tee", "Striped tee", "Silk blouse", "Black knit", "Beige knit",
        "Oxford shirt", "Camisole", "Turtleneck"
    ],
    "Bottoms": [
        "Blue straight jeans", "Black tailored trousers", "Beige chinos", "A-line skirt", "Slip skirt"
    ],
    "Layers": [
        "Trench coat", "Navy blazer", "Denim jacket", "Cardigan", "Wool coat"
    ],
    "Shoes": [
        "White sneakers", "Loafers", "Ankle boots", "Ballet flats"
    ],
    "Accessories": [
        "Leather belt", "Silk scarf", "Minimal tote", "Crossbody bag", "Gold hoops"
    ]
}

def chip(text: str):
    st.markdown(
        f"""
        <span style="display:inline-block;padding:6px 10px;border-radius:999px;
        background:#1113; border:1px solid #fff2; margin:2px 6px 2px 0;">{text}</span>
        """,
        unsafe_allow_html=True,
    )

def section(title: str):
    st.markdown(f"### {title}")

# -----------------------
# UI – Inputs
# -----------------------
st.title("🧩 Capsule Wardrobe Generator")
st.caption("Generate a minimal mix-and-match wardrobe that fits your vibe, climate and lifestyle — no external APIs.")

colA, colB, colC = st.columns([1.2, 1, 1])

with colA:
    style = st.selectbox("Your style vibe", list(STYLE_PRESETS.keys()), index=1)
    body_shape = st.selectbox("Body shape (for cut suggestions)", list(BODY_GUIDE.keys()), index=1)
    climate = st.selectbox("Climate", ["Cold", "Mild", "Warm"], index=1)
    base_colors = st.multiselect(
        "Choose base colors (2-4)", STYLE_PRESETS[style]["palette"], default=STYLE_PRESETS[style]["palette"][:3]
    )

with colB:
    lifestyle = st.slider("Work vs. Casual balance (%)", 0, 100, 50, help="0=100% casual, 100=100% work")
    trip_ready = st.checkbox("Make it travel-ready (fits in carry-on)", value=True)
    outfits_goal = st.slider("Target number of outfits", 6, 40, 20)

with colC:
    budget = st.select_slider("Budget tier", options=["$ (lean)", "$$", "$$$"], value="$$")
    accents = st.multiselect("Accent colors (optional)", ["Red", "Forest", "Burgundy", "Powder blue", "Blush"], [])
    cuts = STYLE_PRESETS[style]["cuts"]
    textures = STYLE_PRESETS[style]["textures"]

st.divider()

# -----------------------
# Logic – Counts
# -----------------------
def compute_counts(outfits: int, work_pct: int, climate: str):
    """
    Heuristique simple :
    - Nombre de tops ≈ 40–45% des tenues cibles / 2
    - Bottoms ≈ 25–30% des tenues cibles / 2
    - Layers dépend du climat
    - Shoes toujours 2–3
    """
    tops = max(4, round(outfits * 0.45 / 2))
    bottoms = max(3, round(outfits * 0.28 / 2))
    layers = {"Cold": 4, "Mild": 3, "Warm": 2}[climate]
    shoes = 3 if climate != "Warm" else 2
    accessories = 4 if budget != "$" else 3
    # Ajuste pour le pro vs casual
    dressy_bias = 1 if work_pct >= 60 else 0
    return dict(tops=tops + dressy_bias, bottoms=bottoms, layers=layers, shoes=shoes, accessories=accessories)

counts = compute_counts(outfits_goal, lifestyle, climate)

# -----------------------
# Build capsule items
# -----------------------
def pick_items(count: int, pool: List[str]) -> List[str]:
    if count <= len(pool):
        return random.sample(pool, k=count)
    # si on demande plus que la liste, on recycle avec suffixes
    base = pool[:]
    while len(base) < count:
        base += [f"{x} (alt)" for x in pool]
    return base[:count]

def adjust_for_body(shape: str, items: List[str], kind: str) -> List[str]:
    """Insère 1–2 recommandations “morpho” si présentes."""
    guide = BODY_GUIDE.get(shape, {})
    suggestions = guide.get(kind.lower(), [])
    out = items[:]
    for s in suggestions:
        if s not in out:
            out[0] = s  # remplace 1er pour forcer au moins une pièce adaptée
            break
    return out

capsule: Dict[str, List[str]] = {}
capsule["Tops"] = adjust_for_body(body_shape, pick_items(counts["tops"], CATALOGUE["Tops"]), "tops")
capsule["Bottoms"] = adjust_for_body(body_shape, pick_items(counts["bottoms"], CATALOGUE["Bottoms"]), "bottoms")
capsule["Layers"] = pick_items(counts["layers"], CATALOGUE["Layers"])
capsule["Shoes"] = pick_items(counts["shoes"], CATALOGUE["Shoes"])
capsule["Accessories"] = pick_items(counts["accessories"], CATALOGUE["Accessories"])

# -----------------------
# Display – Summary
# -----------------------
left, right = st.columns([1.2, 1])

with left:
    section("Capsule summary")
    st.write(f"**Style**: {style}  |  **Body**: {body_shape}  |  **Climate**: {climate}  |  **Budget**: {budget}")
    st.write("**Base colors**:")
    for c in base_colors:
        chip(c)
    if accents:
        st.write("**Accents**:")
        for a in accents:
            chip(a)

    st.write("")
    st.markdown(
        f"""- **{counts['tops']} Tops**  
- **{counts['bottoms']} Bottoms**  
- **{counts['layers']} Layers**  
- **{counts['shoes']} Shoes**  
- **{counts['accessories']} Accessories**"""
    )

with right:
    section("Cut & texture guidance")
    st.write(f"- Prefer **{', '.join(cuts)}** silhouettes")
    st.write(f"- Keep textures to **{', '.join(textures[:3])}** to simplify pairing")
    st.write("- Rule of thumb: 3 bases + 1 accent is plenty for cohesion.")

st.divider()

# -----------------------
# Display – Items “cards”
# -----------------------
def show_bucket(name: str, items: List[str]):
    st.markdown(f"#### {name}")
    cols = st.columns(4)
    for i, item in enumerate(items):
        with cols[i % 4]:
            st.markdown(
                f"""
                <div style="border:1px solid #ffffff22;border-radius:14px;padding:14px;margin-bottom:10px;
                min-height:76px;background:linear-gradient(180deg,#ffffff10,#00000010);">
                <div style="font-weight:600">{item}</div>
                <div style="opacity:.7;font-size:12px">suggested color: {random.choice(base_colors)}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

c1, c2 = st.columns(2)
with c1:
    show_bucket("Tops", capsule["Tops"])
    show_bucket("Layers", capsule["Layers"])
with c2:
    show_bucket("Bottoms", capsule["Bottoms"])
    show_bucket("Shoes", capsule["Shoes"])
    show_bucket("Accessories", capsule["Accessories"])

st.divider()

# -----------------------
# Outfit generator (mix & match)
# -----------------------
section("Generated outfits")
def build_outfits(cap: Dict[str, List[str]], max_outfits: int = 20) -> List[List[str]]:
    combos = list(itertools.product(cap["Tops"], cap["Bottoms"]))
    # Optionally add layer to ~60% of looks, shoes always picked, accessories optional
    random.shuffle(combos)
    outfits = []
    for top, bottom in combos:
        look = [top, bottom]
        if random.random() < 0.6 and cap["Layers"]:
            look.append(random.choice(cap["Layers"]))
        look.append(random.choice(cap["Shoes"]))
        if random.random() < 0.5 and cap["Accessories"]:
            look.append(random.choice(cap["Accessories"]))
        outfits.append(look)
        if len(outfits) >= max_outfits:
            break
    return outfits

outfits = build_outfits(capsule, max_outfits=outfits_goal)

# Grid display
# Grid display (WITH IMAGES)
cols = st.columns(3)

for i, look in enumerate(outfits):
    with cols[i % 3]:
        st.markdown(f"### Look #{i+1}")
        for item in look:
            show_item(item)   # ← this displays image + name
        st.markdown("---")

# -----------------------
# Downloads (CSV)
# -----------------------
def to_csv_bytes(rows: List[List[str]], header: List[str]) -> bytes:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(header)
    for r in rows:
        writer.writerow(r)
    return buf.getvalue().encode("utf-8")

# Capsule CSV
capsule_rows = []
for group, items in capsule.items():
    for it in items:
        capsule_rows.append([group, it])
st.download_button(
    "⬇️ Download capsule (CSV)",
    data=to_csv_bytes(capsule_rows, ["Category", "Item"]),
    mime="text/csv",
    file_name="capsule.csv",
)

# Outfits CSV
outfit_rows = []
for i, look in enumerate(outfits, 1):
    outfit_rows.append([i, " | ".join(look)])
st.download_button(
    "⬇️ Download outfits (CSV)",
    data=to_csv_bytes(outfit_rows, ["Look#", "Items"]),
    mime="text/csv",
    file_name="outfits.csv",
)

st.caption("Built to be robust offline: all logic local, no external APIs. Add your own catalogue later if you want images.")
