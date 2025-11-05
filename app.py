# app.py — one Streamlit app with two tabs (Color & Fit + Capsule Generator)
import io, csv, random, os
from typing import List, Dict
import numpy as np
from PIL import Image
import streamlit as st

# ------------------ Page config ------------------
st.set_page_config(page_title="StyleMatch Coach — All-in-One", page_icon="🧩", layout="wide")

# ------------------ UI helpers -------------------
def badge(text: str, emoji: str):
    st.markdown(
        f"""
        <div style="
            display:inline-block;padding:.35rem .65rem;border-radius:999px;
            background:#1f2937;color:#e5e7eb;font-weight:600;font-size:.90rem;
            border:1px solid #374151">{emoji}&nbsp;{text}</div>
        """,
        unsafe_allow_html=True,
    )

def section_title(title: str, emoji: str = "🧩", help_text: str | None = None):
    cols = st.columns([1, 6])
    with cols[0]:
        badge("Section", emoji)
    with cols[1]:
        st.subheader(title)
        if help_text:
            st.caption(help_text)

def pill(text: str):
    st.markdown(
        f"""<span style="
            display:inline-block;margin:.25rem .35rem .25rem 0;padding:.35rem .6rem;
            background:#111827;border:1px solid #2a2f3a;color:#e5e7eb;
            border-radius:999px;font-size:.90rem;">{text}</span>""",
        unsafe_allow_html=True,
    )

def show_chip(label: str):
    st.markdown(
        f"""
        <div style="display:inline-block;padding:6px 10px;border-radius:999px;
                    background:#171a1f;border:1px solid #2a2f3a;margin:2px 6px 8px 0;
                    font-size:13px">{label}</div>
        """,
        unsafe_allow_html=True,
    )

def download_csv_button(rows: List[List[str]], filename: str, label: str):
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerows(rows)
    st.download_button(label=label, data=buf.getvalue(), file_name=filename, mime="text/csv")

# ------------------ Sidebar ----------------------
with st.sidebar:
    st.markdown("### App settings")
    SHOW_IMAGES = st.toggle("Show outfit images", value=False)
    st.caption("Images are optional. Turn ON only if you added product images in /assets.")

# ------------------ Data -------------------------
ITEM_IMAGES: Dict[str, str] = {
    "Silk blouse": "assets/silk_blouse.jpg",
    "Striped tee": "assets/striped_tee.jpg",
    "Blue straight jeans": "assets/blue_straight_jeans.jpg",
    "Black tailored trousers": "assets/black_tailored_trousers.jpg",
    "Trench coat": "assets/trench_coat.jpg",
    "Denim jacket": "assets/denim_jacket.jpg",
    "Ballet flats": "assets/ballet_flats.jpg",
    "White sneakers": "assets/white_sneakers.jpg",
    "Silk scarf": "assets/silk_scarf.jpg",
}

STYLE_PRESETS = {
    "Classic Chic": {
        "palette": ["Navy", "Ivory", "Camel"],
        "cuts": ["tailored", "slim", "straight"],
        "textures": ["wool", "silk", "cotton"],
    },
    "Minimalist": {
        "palette": ["Black", "White", "Beige", "Gray"],
        "cuts": ["straight", "boxy", "slim"],
        "textures": ["cotton", "wool", "denim"],
    },
}

CATALOG = {
    "Tops": ["peplum top", "White tee", "Silk blouse", "Striped tee"],
    "Bottoms": ["pleated trouser", "Blue straight jeans", "Black tailored trousers"],
    "Layers": ["Trench coat", "Cardigan", "Denim jacket"],
    "Shoes": ["Ankle boots", "Ballet flats", "White sneakers"],
    "Accessories": ["Silk scarf", "Gold hoops", "Leather belt", "Minimal tote"],
}

# ------------------ Tab 1: Color & Fit -----------

def page_color_fit():
    st.title("🎨 StyleMatch Coach — Color & Fit Advisor")

    n_colors = st.slider("Number of palette colors", 3, 8, 6)
    uploaded = st.file_uploader("Upload a photo (JPG/PNG)", type=["jpg", "jpeg", "png"])
    if not uploaded:
        st.info("Upload an outfit photo to analyze colors and get quick tips.")
        return

    img = Image.open(uploaded).convert("RGB")
    colL, colR = st.columns([1.2, 1])
    with colL:
        st.image(img, caption="Uploaded image", use_column_width=True)

    # mini k-means on central crop (offline)
    arr = np.array(img)
    h, w, _ = arr.shape
    y0, y1 = int(0.15 * h), int(0.85 * h)
    x0, x1 = int(0.15 * w), int(0.85 * w)
    crop = arr[y0:y1, x0:x1, :].reshape(-1, 3).astype(np.float32)

    k = n_colors
    centers = crop[np.random.choice(len(crop), k, replace=False)]
    for _ in range(8):
        d = ((crop[:, None, :] - centers[None, :, :]) ** 2).sum(axis=2)
        lab = d.argmin(axis=1)
        for i in range(k):
            pts = crop[lab == i]
            if len(pts):
                centers[i] = pts.mean(axis=0)

    with colR:
        st.subheader("Dominant color palette (outfit-focused)")
        cols = st.columns(k)
        hexes = []
        for i, c in enumerate(centers.astype(np.uint8)):
            hxc = '#%02x%02x%02x' % (c[0], c[1], c[2])
            hexes.append(hxc)
            with cols[i]:
                st.markdown(
                    f"""
                    <div style="width:100%;height:56px;border-radius:8px;background:{hxc};
                                border:1px solid #2a2f3a"></div>
                    <div style="font-size:12px;margin-top:4px">{hxc}</div>
                    """,
                    unsafe_allow_html=True,
                )

        avg = centers.mean()
        tone = "dark" if avg < 110 else "light" if avg > 170 else "balanced"
        warmth = (
            "warm"
            if (centers[..., 0].mean() - centers[..., 2].mean()) > 10
            else "cool"
            if (centers[..., 2].mean() - centers[..., 0].mean()) > 10
            else "neutral"
        )

        st.subheader("Quick styling tips")
        tips = []
        if tone == "dark":
            tips.append("Outfit skews **dark** → add a light accessory (cream/beige bag, silver jewelry).")
        if tone == "light":
            tips.append("Outfit skews **light** → add a darker anchor (belt, shoes).")
        if warmth == "warm":
            tips.append("Palette feels **warm** → pair with gold jewelry, tan leather, warm nude makeup.")
        elif warmth == "cool":
            tips.append("Palette feels **cool** → pair with silver jewelry, black leather, soft pink makeup.")
        else:
            tips.append("Palette is **neutral** → mix metals; both silver and gold work.")
        for t in tips:
            st.markdown("– " + t)

        st.markdown("**Palette hex codes**")
        st.code(", ".join(hexes))
        download_csv_button([[h] for h in hexes], "palette.csv", "📥 Download palette (CSV)")

# ------------------ Tab 2: Capsule Generator -----

def page_capsule():
    st.title("🧩 Capsule Wardrobe Generator")

    # controls
    colA, colB, colC = st.columns(3)
    with colA:
        style_vibe = st.selectbox("Your style vibe", list(STYLE_PRESETS.keys()), index=0)
        body_shape = st.selectbox("Body shape (for cut suggestions)",
                                  ["Rectangle", "Hourglass", "Pear", "Inverted triangle"])
        climate = st.selectbox("Climate", ["Mild", "Warm", "Cold"])
    with colB:
        work_ratio = st.slider("Work vs. Casual balance (%)", 0, 100, 50)
        travel_ready = st.checkbox("Make it travel-ready (fits in carry-on)", value=True)
        target_looks = st.slider("Target number of outfits", 6, 24, 12)
    with colC:
        budget = st.slider("Budget tier", 1, 3, 2, format="$$")
        accent = st.multiselect("Accent colors (optional)", ["Red", "Forest", "Teal", "Burgundy", "Soft pink"])

    # summary
    base_colors = STYLE_PRESETS[style_vibe]["palette"]
    st.markdown("### Capsule summary")
    st.write(f"**Style**: {style_vibe} | **Body**: {body_shape} | **Climate**: {climate} | **Budget**: {'$'*budget}")
    st.write("**Base colors:**")
    for c in base_colors:
        show_chip(c)

    # items listing
    section_title("Capsule items", "📦", "These are the key pieces your wardrobe will be built around.")
    left, right = st.columns(2)
    with left:
        st.markdown("#### Tops")
        for t in CATALOG["Tops"]:
            pill(t)
        st.markdown("#### Layers")
        for t in CATALOG["Layers"]:
            pill(t)
        st.markdown("#### Accessories")
        for t in CATALOG["Accessories"]:
            pill(t)
    with right:
        st.markdown("#### Bottoms")
        for t in CATALOG["Bottoms"]:
            pill(t)
        st.markdown("#### Shoes")
        for t in CATALOG["Shoes"]:
            pill(t)

    st.divider()

    # generate outfits
    st.markdown("### Generated outfits")
    tops, bottoms = CATALOG["Tops"], CATALOG["Bottoms"]
    layers, shoes, accs = CATALOG["Layers"], CATALOG["Shoes"], CATALOG["Accessories"]

    rng = random.Random(42)
    looks: list[list[str]] = []
    for _ in range(target_looks):
        top = rng.choice(tops)
        bottom = rng.choice(bottoms)
        layer = rng.choice(layers) if rng.random() < 0.65 else None
        shoe = rng.choice(shoes)
        acc = rng.choice(accs)
        looks.append([x for x in [top, bottom, layer, shoe, acc] if x])

    # render looks
    cols = st.columns(3)
    for i, look in enumerate(looks, start=1):
        with cols[(i - 1) % 3]:
            st.markdown(f"**Look #{i}**")
            for item in look:
                st.write("• " + item)
                if SHOW_IMAGES:
                    p = ITEM_IMAGES.get(item)
                    if p and os.path.exists(p):
                        st.image(p, width=140)

    # downloads
    st.markdown("---")
    capsule_rows = [["Category", "Item"]]
    for cat, items_list in CATALOG.items():
        for it in items_list:
            capsule_rows.append([cat, it])
    download_csv_button(capsule_rows, "capsule.csv", "📥 Download capsule (CSV)")

    outfit_rows = [["Look #", "Item"]]
    for i, look in enumerate(looks, start=1):
        for it in look:
            outfit_rows.append([i, it])
    download_csv_button(outfit_rows, "outfits.csv", "📥 Download outfits (CSV)")

# ------------------ Main (two tabs) --------------
tab1, tab2 = st.tabs(["🎨 Color & Fit Advisor", "🧩 Capsule Wardrobe Generator"])
with tab1:
    page_color_fit()
with tab2:
    page_capsule()



