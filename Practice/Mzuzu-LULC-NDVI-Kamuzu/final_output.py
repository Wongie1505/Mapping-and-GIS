import numpy as np
import rasterio
import geopandas as gpd
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from matplotlib.colors import to_rgba
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle, FancyArrow
from matplotlib.ticker import FuncFormatter



# ---------- EDIT THESE ----------
B08 = r"C:\Users\wongi\OneDrive\Desktop\Other_people\opia_assignment\Desire\Imagery\raw\T36LYH_20250929T073619_B08_10m.tif"   # NIR  -> shown as red
B04 = r"C:\Users\wongi\OneDrive\Desktop\Other_people\opia_assignment\Desire\Imagery\raw\T36LYH_20250929T073619_B04_11.tif"   # Red  -> shown as green
B03 = r"C:\Users\wongi\OneDrive\Desktop\Other_people\opia_assignment\Desire\Imagery\raw\T36LYH_20250929T073619_B03_11.tif"   # Green -> shown as blue

LC_PATH, LC_LAYER = r"C:\Users\wongi\OneDrive\Desktop\Other_people\opia_assignment\Desire\Vector\bt_landcover.gpkg", None    # None = first layer in the file
AMB_PATH, AMB_LAYER = r"C:\Users\wongi\OneDrive\Desktop\Other_people\opia_assignment\Desire\Vector\Bt_ambiguities.gpkg", None
CLASS_FIELD, AMB_ID_FIELD = "class", "id"

SOURCE = "Sentinel-2A L2A, 29 September 2025, tile T36LYH"
BANDS = "NIR-R-G (B8, B4, B3), 10 m"
MMU = "1 ha (100 pixels)"      # must match your key and what you actually digitised
AUTHOR = "DESIRE JERE"
OUT = r"C:\Users\wongi\OneDrive\Desktop\Other_people\opia_assignment\Desire\Vector\Bt_interpretation_map"
# --------------------------------

NAVY, GREY, TEXT = "#1f2d3a", "#6b6b6b", "#4a4a4a"
plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["font.sans-serif"] = ["Arial", "DejaVu Sans"]

# fill colour, edge colour (edit to match your key names)
STYLE = {
    "Dense Vegetation": ("#1b5e20", "#0d3b12"),
    "Farmland": ("#8bc34a", "#4f7a1e"),
    "Sparse Vegetation": ("#7e57c2", "#4527a0"),
    "Built-up": ("#f5f5f5", "#ffffff"),
    "Water": ("#1e88e5", "#0d47a1"),
    "Bareland": ("#ffd54f", "#c79a00"),
}
FILL_ALPHA = 0.5

# ---------- Imagery: false colour from the three bands ----------
bands = []
for p in (B08, B04, B03):
    with rasterio.open(p) as src:
        bands.append(src.read(1, masked=True).astype("float32"))
        crs, b = src.crs, src.bounds
valid = ~np.ma.getmaskarray(bands[0]) & (bands[0].filled(0) != 0)
rgb = np.zeros(bands[0].shape + (4,), dtype="float32")
for i, band in enumerate(bands):
    arr = band.filled(0)
    lo, hi = np.percentile(arr[valid], [2, 98])
    rgb[..., i] = np.clip((arr - lo) / (hi - lo), 0, 1)
rgb[..., 3] = valid.astype("float32")
extent = (b.left, b.right, b.bottom, b.top)
w, h = b.right - b.left, b.top - b.bottom

# ---------- Vectors ----------
lc = gpd.read_file(LC_PATH, layer=LC_LAYER).to_crs(crs)
amb = gpd.read_file(AMB_PATH, layer=AMB_LAYER).to_crs(crs)
print(f"Smallest polygon: {lc.area.min() / 1e4:.2f} ha (your MMU must not be larger than this)")

# ---------- Page ----------
FW, FH = 11.69, 8.27
fig = plt.figure(figsize=(FW, FH), facecolor="white")
L, R = 0.075, 0.94
fig.text(L, 0.925, "Blantyre City: Visual Interpretation of Land Cover", fontsize=22, color=NAVY, weight="bold")
fig.text(L, 0.888, "NIR-R-G false colour composite with interpreted class polygons and ambiguity locations",
         fontsize=11, color=GREY)
fig.add_artist(Line2D([L, R], [0.868, 0.868], color=NAVY, lw=2.2, transform=fig.transFigure))

# ---------- Map ----------
MB, MH = 0.085, 0.755
MW = MH * FH * (w / h) / FW
ax = fig.add_axes([L, MB, MW, MH])
ax.imshow(rgb, extent=extent, interpolation="nearest", zorder=1)
order = [c for c in STYLE if c in set(lc[CLASS_FIELD])] + \
        [c for c in sorted(set(lc[CLASS_FIELD])) if c not in STYLE]
fallback = iter(plt.cm.tab10.colors)
for c in order:
    fill, edge = STYLE.get(c) or (next(fallback), "#333333")
    STYLE[c] = (fill, edge)
    sub = lc[lc[CLASS_FIELD] == c].copy()
    sub["_a"] = sub.area
    sub = sub.sort_values("_a", ascending=False)
    sub.plot(ax=ax, facecolor=to_rgba(fill, FILL_ALPHA), edgecolor=to_rgba(edge, 1), linewidth=0.9, zorder=2)

ax.scatter(amb.geometry.x, amb.geometry.y, marker="*", s=260, c="#e53935", edgecolors="white",
           linewidths=1.0, zorder=5)
for _, r in amb.iterrows():
    ax.text(r.geometry.x + 0.012 * w, r.geometry.y + 0.012 * h, str(r[AMB_ID_FIELD]), fontsize=9,
            weight="bold", color="white", zorder=6,
            path_effects=[pe.withStroke(linewidth=2.5, foreground="black")])

ax.set_xlabel("")
ax.set_ylabel("")
ax.set_xlim(b.left, b.right)
ax.set_ylim(b.bottom, b.top)
ax.set_xticks(np.arange(np.ceil(b.left / 5000) * 5000, b.right, 5000))
ax.set_yticks(np.arange(np.ceil(b.bottom / 5000) * 5000, b.top, 5000))
fmt = FuncFormatter(lambda v, _: f"{v:,.0f}")
ax.xaxis.set_major_formatter(fmt)
ax.yaxis.set_major_formatter(fmt)
ax.tick_params(length=0, labelsize=7.5, colors=GREY, pad=6)
ax.grid(True, color="white", lw=0.4, alpha=0.4)
ax.set_axisbelow(False)
for s in ax.spines.values():
    s.set_color("#b0b0b0")
    s.set_linewidth(0.6)

# ---------- Right panel ----------
PX = L + MW + 0.05
top = MB + MH
Y = lambda inch: top - inch / FH  # position `inch` below the map top

fig.text(R - 0.012, Y(0.08), "N", ha="center", va="top", fontsize=11, color=NAVY, weight="bold")
fig.add_artist(FancyArrow(R - 0.012, Y(0.72), 0, 0.055, width=0.006, head_width=0.02, head_length=0.024,
                          length_includes_head=True, fc=NAVY, ec=NAVY, transform=fig.transFigure))

fig.text(PX, Y(0.08), "Land cover classes", fontsize=11, color=NAVY, weight="bold", va="top")
sw_w, sw_h = 0.018, 0.022
for i, c in enumerate(order):
    y = Y(0.50 + i * 0.27)
    fig.add_artist(Rectangle((PX, y - sw_h / 2), sw_w, sw_h, fc=STYLE[c][0], ec=STYLE[c][1], lw=0.9,
                             transform=fig.transFigure))
    fig.text(PX + sw_w + 0.012, y, c, fontsize=10, color=TEXT, va="center")
y = Y(0.50 + len(order) * 0.27)
fig.add_artist(Line2D([PX + sw_w / 2], [y], marker="*", markersize=13, color="#e53935",
                      markeredgecolor="white", markeredgewidth=0.8, transform=fig.transFigure))
fig.text(PX + sw_w + 0.012, y, f"Ambiguity ({amb[AMB_ID_FIELD].iloc[0]} to {amb[AMB_ID_FIELD].iloc[-1]})",
         fontsize=10, color=TEXT, va="center")

div = Y(0.50 + len(order) * 0.27 + 0.32)
fig.add_artist(Line2D([PX, R], [div, div], color="#d0d0d0", lw=0.8, transform=fig.transFigure))
rows = [("Data", SOURCE), ("Band combination", BANDS), ("CRS", crs.to_string()),
        ("Minimum mapping unit", MMU), ("CARTOGRAPHER", AUTHOR)]
y0 = 0.50 + len(order) * 0.27 + 0.32 + 0.28
for i, (label, value) in enumerate(rows):
    yy = Y(y0 + i * 0.58)
    fig.text(PX, yy, label, fontsize=8, color=GREY, va="top")
    fig.text(PX, yy - 0.19 / FH, value, fontsize=10, color=NAVY, va="top")

# Scale bar drawn to the true map scale (2 x 2 km), bottom of the panel
km = MW * 1000 / w  # figure-width fraction per km
sy = Y(5.85)
fig.add_artist(Rectangle((PX, sy), 2 * km, 0.008, fc=NAVY, ec=NAVY, lw=0.6, transform=fig.transFigure))
fig.add_artist(Rectangle((PX + 2 * km, sy), 2 * km, 0.008, fc="white", ec=NAVY, lw=0.8, transform=fig.transFigure))
for dx, lab in [(0, "0"), (2 * km, "2"), (4 * km, "4 km")]:
    fig.text(PX + dx, sy - 0.012, lab, ha="center", va="top", fontsize=8, color=TEXT)

fig.savefig(OUT + ".png", dpi=300, facecolor="white")
fig.savefig(OUT + ".pdf", facecolor="white")
plt.show()