#!/usr/bin/env python3
"""
1. Polishes the official County Government of Garissa crest into a crisp 3D emblem
   (assets/img/garissa_logo_3d.png + favicon.png) preserving 100% of the real heraldry.
2. Generates two publication-grade, map-illustrated PDF reports:
   - assets/reports/Garissa_NBSOS_Final_Data_Analysis_Report.pdf
   - assets/reports/Garissa_Town_Tree_Planting_Action_Plan.pdf
"""

import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import geopandas as gpd
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance

from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Image as RLImage,
    Table, TableStyle, PageBreak, HRFlowable
)

REPO_DIR = Path("/Users/james/CURRENT PROJECTS/GNBS/Garissa_Final_Deliveries/portal_repo")
DATA_DIR = REPO_DIR / "data"
IMG_DIR = REPO_DIR / "assets" / "img"
REPORT_DIR = REPO_DIR / "assets" / "reports"
CHART_DIR = REPO_DIR / "assets" / "reports" / "_charts"
REPORT_DIR.mkdir(parents=True, exist_ok=True)
CHART_DIR.mkdir(parents=True, exist_ok=True)

# Corporate colors extracted from Garissa County Logo
RUST = colors.HexColor("#8C2D0D")
RUST_DARK = colors.HexColor("#5E1C07")
GREEN = colors.HexColor("#1E5631")
GOLD = colors.HexColor("#C99738")
CREAM = colors.HexColor("#FAF7F0")
INK = colors.HexColor("#172026")
MUTED = colors.HexColor("#566573")


def polish_garissa_3d_logo():
    """Create a crisp 3D-beveled, clean-edged emblem from the official garissa_logo.png."""
    src = Image.open(IMG_DIR / "garissa_logo.png").convert("RGBA")
    size = 1024
    # Crop slightly inside jagged outer black dashed artifact (radius ~46.5% of original)
    w, h = src.size
    src_up = src.resize((size, size), Image.Resampling.LANCZOS)
    src_up = ImageEnhance.Sharpness(src_up).enhance(1.25)
    src_up = ImageEnhance.Contrast(src_up).enhance(1.06)

    # Create circular mask slightly inside the noisy dashed edge
    pad = 44
    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))

    # 1. Soft 3D drop shadow
    shadow = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.ellipse([pad + 6, pad + 18, size - pad + 6, size - pad + 18], fill=(15, 20, 18, 95))
    shadow = shadow.filter(ImageFilter.GaussianBlur(18))
    canvas = Image.alpha_composite(canvas, shadow)

    # 2. Metallic Gold 3D outer bezel ring
    bezel = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    bd = ImageDraw.Draw(bezel)
    bd.ellipse([pad, pad, size - pad, size - pad], fill=(201, 151, 56, 255))
    # Inner dark rust trim
    bd.ellipse([pad + 14, pad + 14, size - pad - 14, size - pad - 14], fill=(94, 28, 7, 255))
    canvas = Image.alpha_composite(canvas, bezel)

    # 3. Mask the official seal cleanly inside the bezel
    inner_pad = pad + 20
    seal_mask = Image.new("L", (size, size), 0)
    md = ImageDraw.Draw(seal_mask)
    md.ellipse([inner_pad, inner_pad, size - inner_pad, size - inner_pad], fill=255)
    # Resize official seal to fit snugly without the noisy outer dashed border
    crop_margin = int(w * 0.042)
    cropped = src.crop((crop_margin, crop_margin, w - crop_margin, h - crop_margin))
    seal_fit = cropped.resize((size - 2 * inner_pad, size - 2 * inner_pad), Image.Resampling.LANCZOS)
    seal_fit = ImageEnhance.Sharpness(seal_fit).enhance(1.2)
    seal_layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    seal_layer.paste(seal_fit, (inner_pad, inner_pad))
    seal_layer.putalpha(seal_mask)
    canvas = Image.alpha_composite(canvas, seal_layer)

    # 4. Subtle 3D top specular glass highlight arc
    gloss = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    gd = ImageDraw.Draw(gloss)
    gd.pieslice(
        [pad + 16, pad + 16, size - pad - 16, int(size * 0.68)],
        start=195, end=345, fill=(255, 255, 255, 36)
    )
    gloss = gloss.filter(ImageFilter.GaussianBlur(14))
    # Clip gloss to circle
    gmask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(gmask).ellipse([pad, pad, size - pad, size - pad], fill=255)
    gloss.putalpha(Image.composite(gloss.split()[3], Image.new("L", (size, size), 0), gmask))
    canvas = Image.alpha_composite(canvas, gloss)

    # Save 3D polished emblem (512px for crisp retina web use) & 64px favicon
    out_3d = canvas.resize((512, 512), Image.Resampling.LANCZOS)
    out_3d.save(IMG_DIR / "garissa_logo_3d.png", optimize=True)
    # Also create a 128px lightweight version for fast mobile navbar
    canvas.resize((160, 160), Image.Resampling.LANCZOS).save(IMG_DIR / "garissa_logo_nav.png", optimize=True)
    canvas.resize((64, 64), Image.Resampling.LANCZOS).save(REPO_DIR / "favicon.png", optimize=True)
    print("Polished 3D Garissa logo saved to assets/img/garissa_logo_3d.png & favicon.png")


def make_charts(stats, tree_zones):
    """Generate crisp Matplotlib charts & map figures for the PDF reports."""
    plt.rcParams["font.sans-serif"] = "DejaVu Sans"

    # Chart 1: 6 MCA Scenarios Stacked Horizontal Bar
    scenarios = [
        ("Flood-Heavy (80%)", "flood_heavy"),
        ("Heat-Heavy (80%)", "heat_heavy"),
        ("Equal-Weight (20% ea)", "equal_weight"),
        ("Biodiversity-Heavy", "biodiversity_heavy"),
        ("Erosion-Heavy", "erosion_heavy"),
        ("Health & Rec-Heavy", "health_rec_heavy"),
    ]
    families = [
        ("Open Green Spaces", 13, "#1E5631"),
        ("Bioretention Areas", 10, "#C241B8"),
        ("River Renaturation", 14, "#E67E22"),
        ("Green Corridors", 11, "#2E8B57"),
        ("Urban Farming", 16, "#8C2D0D"),
    ]
    fig, ax = plt.subplots(figsize=(8.2, 3.8), dpi=200)
    y_pos = np.arange(len(scenarios))
    lefts = np.zeros(len(scenarios))
    for fname, code, col in families:
        vals = []
        for _, key in scenarios:
            cls_map = {c["code"]: c["hectares"] for c in stats["mca_scenarios"][key]["classes"]}
            vals.append(cls_map.get(code, 0.0))
        vals = np.array(vals)
        ax.barh(y_pos, vals, left=lefts, label=fname, color=col, height=0.58, edgecolor="white", linewidth=0.5)
        lefts += vals
    ax.set_yticks(y_pos)
    ax.set_yticklabels([s[0] for s in scenarios], fontsize=9, fontweight="bold")
    ax.invert_yaxis()
    ax.set_xlabel("Recommended Urban Intervention Area (Hectares)", fontsize=9, fontweight="bold")
    ax.set_title("Garissa Urban NBSOS — 6 Multi-Criteria Analysis (MCA) Scenarios (1,032.8 ha Total)", fontsize=10.5, fontweight="bold", color="#8C2D0D", pad=10)
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, -0.34), ncol=3, frameon=False, fontsize=8)
    ax.grid(axis="x", linestyle="--", alpha=0.35)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    plt.tight_layout()
    c1 = CHART_DIR / "mca_scenarios.png"
    plt.savefig(c1, bbox_inches="tight")
    plt.close()

    # Chart 2: Tree-Planting Priority Map (Garissa Town)
    urb = gpd.read_file(DATA_DIR / "urban_boundary.geojson")
    fld = gpd.read_file(DATA_DIR / "urban_flood_extent_1500yr.geojson")
    ww = gpd.read_file(DATA_DIR / "urban_waterways.geojson")
    tz = gpd.read_file(DATA_DIR / "tree_planting_zones.geojson")
    sch = gpd.read_file(DATA_DIR / "schools.geojson")
    bh = gpd.read_file(DATA_DIR / "boreholes.geojson")
    urb_poly = urb.union_all()
    sch_u = sch[sch.geometry.within(urb_poly.buffer(0.01))]
    bh_u = bh[bh.geometry.within(urb_poly.buffer(0.01))]

    fig, ax = plt.subplots(figsize=(7.2, 6.2), dpi=220)
    urb.plot(ax=ax, facecolor="#FAF7F0", edgecolor="#8C2D0D", linewidth=1.5, label="Garissa Urban AOI")
    fld.plot(ax=ax, facecolor="#62A6FB", alpha=0.28, edgecolor="#1D6FB8", linewidth=0.7)
    ww.plot(ax=ax, color="#0E9AA7", linewidth=1.2)
    tz.plot(ax=ax, facecolor="#1E5631", alpha=0.72, edgecolor="#C99738", linewidth=1.4)
    if len(sch_u):
        sch_u.plot(ax=ax, color="#D97706", markersize=22, marker="^", edgecolor="white", linewidth=0.4, zorder=5, label="Schools")
    if len(bh_u):
        bh_u.plot(ax=ax, color="#0284C7", markersize=20, marker="o", edgecolor="white", linewidth=0.4, zorder=5, label="Boreholes")
    for _, row in tz.iterrows():
        c = row.geometry.centroid
        ax.annotate(
            f"Z{row['rank']}",
            xy=(c.x, c.y),
            ha="center", va="center",
            fontsize=7.5, fontweight="bold", color="white",
            bbox=dict(boxstyle="circle,pad=0.22", fc="#8C2D0D", ec="#C99738", lw=0.8),
            zorder=6,
        )
    ax.set_title("Garissa Town — Top 12 Priority Tree-Planting & Urban Greening Zones\n(Overlay: 1,500-yr Fluvial Floodplain, Waterways, Schools & Boreholes)", fontsize=10, fontweight="bold", color="#1E5631", pad=10)
    ax.set_xlabel("Longitude (°E)", fontsize=8)
    ax.set_ylabel("Latitude (°N)", fontsize=8)
    ax.tick_params(labelsize=7.5)
    ax.grid(True, linestyle=":", alpha=0.4)
    from matplotlib.patches import Patch
    from matplotlib.lines import Line2D
    handles = [
        Patch(facecolor="#1E5631", edgecolor="#C99738", alpha=0.75, label="Top 12 Tree-Planting Zones (90.9 ha)"),
        Patch(facecolor="#62A6FB", alpha=0.35, edgecolor="#1D6FB8", label="1,500-yr Fluvial Floodplain"),
        Line2D([0], [0], color="#0E9AA7", lw=1.5, label="Waterways / Laghas"),
        Line2D([0], [0], marker="^", color="w", markerfacecolor="#D97706", markersize=7, label="Schools"),
        Line2D([0], [0], marker="o", color="w", markerfacecolor="#0284C7", markersize=7, label="Boreholes (Irrigation)"),
    ]
    ax.legend(handles=handles, loc="lower right", fontsize=7.5, framealpha=0.92)
    plt.tight_layout()
    c2 = CHART_DIR / "tree_planting_map.png"
    plt.savefig(c2, bbox_inches="tight")
    plt.close()

    return c1, c2


def build_header_footer(canvas, doc, title_text):
    canvas.saveState()
    w, h = A4
    # Top accent bar
    canvas.setFillColor(RUST)
    canvas.rect(0, h - 10 * mm, w, 10 * mm, stroke=0, fill=1)
    canvas.setFillColor(GOLD)
    canvas.rect(0, h - 11.2 * mm, w, 1.2 * mm, stroke=0, fill=1)
    canvas.setFillColor(colors.white)
    canvas.setFont("Helvetica-Bold", 8.5)
    canvas.drawString(16 * mm, h - 6.8 * mm, "COUNTY GOVERNMENT OF GARISSA  |  " + title_text)
    # Footer
    canvas.setStrokeColor(GOLD)
    canvas.setLineWidth(0.6)
    canvas.line(16 * mm, 15 * mm, w - 16 * mm, 15 * mm)
    canvas.setFillColor(MUTED)
    canvas.setFont("Helvetica", 7.2)
    canvas.drawString(16 * mm, 10.5 * mm, "Directorate of ICT and GIS, County Government of Garissa  •  Feedback: james.mukoma@garissa.go.ke")
    canvas.drawRightString(w - 16 * mm, 10.5 * mm, f"Page {doc.page}")
    canvas.restoreState()


def generate_pdfs():
    stats = json.load(open(DATA_DIR / "final_nbsos_stats.json"))
    tree_zones = json.load(open(DATA_DIR / "tree_planting_zones.json"))
    c1, c2 = make_charts(stats, tree_zones)

    styles = getSampleStyleSheet()
    h1 = ParagraphStyle("H1", parent=styles["Heading1"], fontSize=18, leading=22, textColor=RUST, spaceAfter=6)
    h2 = ParagraphStyle("H2", parent=styles["Heading2"], fontSize=13, leading=16, textColor=GREEN, spaceBefore=10, spaceAfter=5)
    body = ParagraphStyle("Body", parent=styles["BodyText"], fontSize=9.5, leading=13.5, textColor=INK, spaceAfter=5)
    somali_box = ParagraphStyle("Somali", parent=body, backColor=CREAM, borderColor=GOLD, borderWidth=0.8, borderPadding=7, leftIndent=2, rightIndent=2)

    logo_path = str(IMG_DIR / "garissa_logo_3d.png")

    # ---------------- PDF 1: DATA ANALYSIS REPORT ----------------
    pdf1 = REPORT_DIR / "Garissa_NBSOS_Final_Data_Analysis_Report.pdf"
    doc1 = SimpleDocTemplate(str(pdf1), pagesize=A4, topMargin=18 * mm, bottomMargin=20 * mm, leftMargin=16 * mm, rightMargin=16 * mm)
    story1 = []
    # Cover Header
    hdr_tbl = Table([[
        RLImage(logo_path, width=26 * mm, height=26 * mm),
        Paragraph(
            "<b>COUNTY GOVERNMENT OF GARISSA</b><br/>"
            "<font size=15 color='#8C2D0D'><b>Nature-Based Solutions Opportunity Scan (NBSOS)</b></font><br/>"
            "<font size=10 color='#1E5631'>Final Spatial Data Analysis, Ground-Truthing & Decision-Support Report (December 2026)</font>",
            body
        )
    ]], colWidths=[30 * mm, 146 * mm])
    hdr_tbl.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
    story1.append(hdr_tbl)
    story1.append(Spacer(1, 4 * mm))
    story1.append(HRFlowable(width="100%", thickness=1.2, color=GOLD))
    story1.append(Spacer(1, 3 * mm))

    story1.append(Paragraph(
        "<b>Soo Koobid (Af-Soomaali):</b> Warbixintan waxay soo bandhigaysaa natiijooyinka kama dambaysta ah ee sahanka Xalalka Dabeecadda ku Salaysan (NBSOS) ee Magaalada iyo Gobolka Garissa. Waxay muujinaysaa 1,032.8 hektar oo dhul ku habboon dhir-beerista iyo maaraynta daadadka, 979.7 hektar oo kaymo iyo dhul-daad ah oo u baahan ilaalinta degdegga ah, iyo 66.0 hektar oo u baahan hubinta geedka qalaad ee Mathenge (Prosopis juliflora) ee Webiga Tana.",
        somali_box
    ))
    story1.append(Spacer(1, 3 * mm))

    story1.append(Paragraph("1. Executive Summary & Verified Spatial Metrics", h2))
    gt = stats["groundtruthing"]
    op = stats["urban_opportunities"]
    cs = stats["catchment_summary"]
    kpi_data = [
        ["Indicator / Spatial Metric", "Verified Final Result", "Operational Significance for Garissa"],
        ["Urban Study Area (AOI)", f"{stats['metadata']['urban_aoi_km2']} km² ({stats['metadata']['urban_aoi_ha']:,.0f} ha)", "10m resolution pluvial, heat, biodiversity & erosion scan"],
        ["Catchment Study Area (AOI)", f"{stats['metadata']['catchment_aoi_km2']:,.1f} km²", "Upstream–downstream fluvial & lagha flood hydrology"],
        ["Urban NbS Creation Potential", f"{op['urban_creation']['total_ha']:,.2f} ha", "Open Green Spaces dominate (59%–78% across MCA scenarios)"],
        ["Urban NbS Protection Assets", f"{op['urban_protection']['total_ha']:,.2f} ha", "Existing urban greenery; 51.3% needs Prosopis ground-truthing"],
        ["1,500-yr Floodplain Protection", f"{op['floodplain_protection']['total_ha']:,.2f} ha", "Safeguard riparian wetlands & halt floodplain encroachment"],
        ["1,500-yr Floodplain Creation", f"{op['floodplain_creation']['total_ha']:,.2f} ha", "Targeted riparian restoration & setback buffers"],
        ["Urban Buildings Audited (CRS Fixed)", f"{gt['total_urban_buildings']:,} ({gt['buildings_in_1500yr_floodplain']} in floodplain)", "13.7% of town buildings face fluvial flood exposure"],
        ["Catchment River Renaturation", f"{cs['catchment_river_renat']['total_ha']:,.1f} ha", "Restoring seasonal laghas & northern tributaries"],
    ]
    t_kpi = Table(kpi_data, colWidths=[54 * mm, 44 * mm, 78 * mm])
    t_kpi.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), RUST),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8.2),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, CREAM]),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#D5D8DC")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("PADDING", (0, 0), (-1, -1), 5),
    ]))
    story1.append(t_kpi)
    story1.append(Spacer(1, 4 * mm))

    story1.append(Paragraph("2. Multi-Criteria Analysis (MCA) — Comparing All 6 Planning Scenarios", h2))
    story1.append(Paragraph(
        "Across all six weighting scenarios evaluated at 10m resolution, <b>Open Green Spaces</b> consistently emerge as Garissa Town's dominant multifunctional NbS family (543.7 ha to 809.5 ha; 52.7% to 78.4% of creation area). Under the Flood-Heavy scenario, <b>Bioretention Areas</b> expand to 257.9 ha (25.0%), while <b>River & Stream Renaturation</b> anchors ~124 ha (12.0%) along northern laghas in every scenario.",
        body
    ))
    story1.append(RLImage(str(c1), width=174 * mm, height=82 * mm))
    story1.append(Spacer(1, 3 * mm))

    story1.append(Paragraph("3. Algorithmic Ground-Truthing & Ecological Safeguards", h2))
    story1.append(Paragraph(
        f"Because satellite-derived NBSOS layers had not yet undergone physical field verification, the Directorate of ICT & GIS ran automated spatial ground-truthing against repaired building footprints (EPSG:32737), schools, health facilities, boreholes, and River Tana buffers:<br/>"
        f"• <b>Coordinate System Repair:</b> Assigned missing EPSG:32737 projection to <i>Buildings.shp</i> (6,769 footprints) and <i>Waterways.shp</i> (31 channels) and aligned all 63 GeoTIFF rasters to WGS 84 web maps.<br/>"
        f"• <b>Prosopis juliflora (Mathenge / Geed-yuhuud) Confounding Flag:</b> <b>{gt['prosopis_riparian_verification_ha']} ha ({gt['prosopis_verification_pct']}%)</b> of urban protection pixels fall within 500m of River Tana & waterways where optical NDVI mistakes invasive Mathenge thickets for native woodland. Field teams must clear Prosopis selectively and replace with native Acacia/Doum Palm.<br/>"
        f"• <b>Built-Up Conflict Filtering:</b> Only <b>{gt['building_footprint_conflict_ha']} ha ({gt['building_conflict_pct']}%)</b> of creation pixels intersect existing structures—filtered out of tree-planting targets and redirected to rooftop/courtyard rain-barrels.<br/>"
        f"• <b>Institutional Exposure:</b> Of {gt['urban_schools_analyzed']} urban/peri-urban schools and {gt['urban_health_analyzed']} health facilities analyzed, <b>{gt['schools_in_high_heat']} schools</b> and <b>{gt['health_in_high_heat']} health facilities</b> sit in High/Very High Urban Heat Stress zones, and <b>{gt['schools_in_floodplain']} schools + {gt['health_in_floodplain']} health facilities</b> sit inside the 1,500-year floodplain.",
        body
    ))
    story1.append(Paragraph("4. Strategic Implementation Roadmap (Short, Medium & Long Term)", h2))
    story1.append(Paragraph(
        "<b>Short-Term (0–12 Months):</b> Gazette & safeguard the 979.7 ha floodplain protection zone; verify Prosopis hotspots; launch pilot Open Green Spaces & Bioretention demonstrations in Makhanu Phase Two, Riig Phase I, and high-heat schools.<br/>"
        "<b>Medium-Term (1–3 Years):</b> Scale multifunctional shaded parks across central & southern Garissa; integrate roadside bioretention swales into urban drainage; restore northern seasonal laghas and community urban farms.<br/>"
        "<b>Long-Term (3–10 Years):</b> Establish integrated Urban–Catchment governance across 9,822 km², linking upstream retention, Seven Forks dam early warnings, sustainable borehole/rainwater O&M, and community-led preparedness.",
        body
    ))
    story1.append(Spacer(1, 4 * mm))
    story1.append(Paragraph(
        "<i><b>Ownership & Acknowledgements:</b> This system and spatial analysis are owned by the County Government of Garissa and produced by the Directorate of ICT and GIS (james.mukoma@garissa.go.ke). Technical methodology and baseline Earth Observation scan inputs from the World Bank GFDRR/GPNBS NBSOS framework, European Space Agency (ESA), and University of Turku are gratefully acknowledged.</i>",
        ParagraphStyle("Ack", parent=body, fontSize=8.2, textColor=MUTED)
    ))
    doc1.build(story1, onFirstPage=lambda c, d: build_header_footer(c, d, "FINAL NBSOS DATA ANALYSIS REPORT"),
               onLaterPages=lambda c, d: build_header_footer(c, d, "FINAL NBSOS DATA ANALYSIS REPORT"))

    # ---------------- PDF 2: GARISSA TOWN TREE-PLANTING ACTION PLAN ----------------
    pdf2 = REPORT_DIR / "Garissa_Town_Tree_Planting_Action_Plan.pdf"
    doc2 = SimpleDocTemplate(str(pdf2), pagesize=A4, topMargin=18 * mm, bottomMargin=20 * mm, leftMargin=16 * mm, rightMargin=16 * mm)
    story2 = []
    hdr_tbl2 = Table([[
        RLImage(logo_path, width=26 * mm, height=26 * mm),
        Paragraph(
            "<b>COUNTY GOVERNMENT OF GARISSA</b><br/>"
            "<font size=15 color='#1E5631'><b>Garissa Town Tree-Planting & Urban Greening Action Plan</b></font><br/>"
            "<font size=10 color='#8C2D0D'>Where to Plant Trees, Native Somali Species & Step-by-Step Community Implementation Guide</font>",
            body
        )
    ]], colWidths=[30 * mm, 146 * mm])
    hdr_tbl2.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
    story2.append(hdr_tbl2)
    story2.append(Spacer(1, 3 * mm))
    story2.append(HRFlowable(width="100%", thickness=1.2, color=GREEN))
    story2.append(Spacer(1, 3 * mm))

    story2.append(Paragraph(
        "<b>Hagaha Dhir-Beerista Magaalada Garissa (Af-Soomaali):</b> Qorshahani wuxuu tilmaamayaa 12-ka goobood ee ugu muhiimsan Magaalada Garissa ee laga beeri karo 27,279 geed oo adkaysi u leh kulaylka iyo abaarta (sida Qudhac, Geed Hindi/Neem, Raqay, Gob iyo Moringa). Dhir-beeristu waa Sadaqo Jaariyo ah oo hoos u dhigta kulaylka, joojisa nabaad-guurka, kana ilaalisa daadadka xaafadaha iyo dugsiyada.",
        somali_box
    ))
    story2.append(Spacer(1, 2 * mm))
    story2.append(RLImage(str(c2), width=165 * mm, height=142 * mm))
    story2.append(PageBreak())

    story2.append(Paragraph("Top 12 Priority Tree-Planting Zones in Garissa Town (Verified Coordinates)", h2))
    tz_rows = [["ID", "Sector & Optimal NbS", "Coords (Lat, Lon)", "Area (ha)", "Seedlings", "Nearest Borehole / Water", "Prosopis Check"]]
    for z in tree_zones:
        tz_rows.append([
            z["zone_id"],
            f"{z['sector']}\n({z['dominant_nbs']})",
            f"{z['lat']:.4f},\n{z['lon']:.4f}",
            f"{z['plantable_ha']:.1f}",
            f"{z['target_seedlings']:,}",
            z["nearest_borehole"][:28],
            f"{z['prosopis_risk_pct']:.0f}% risk" if z["prosopis_risk_pct"] >= 20 else "Low risk",
        ])
    t_tz = Table(tz_rows, colWidths=[18 * mm, 39 * mm, 24 * mm, 15 * mm, 18 * mm, 41 * mm, 21 * mm])
    t_tz.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), GREEN),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 7.5),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, CREAM]),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#D5D8DC")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("PADDING", (0, 0), (-1, -1), 4),
    ]))
    story2.append(t_tz)
    story2.append(Spacer(1, 4 * mm))

    story2.append(Paragraph("Recommended Drought-Tolerant Tree Species for Garissa (English & Somali)", h2))
    sp_rows = [
        ["Botanical Name", "Somali / Local Name", "Best Zone", "Water Need & Benefit"],
        ["Acacia tortilis", "Qudhac / Abaq", "Open Green Spaces", "Ultra drought-tolerant; deep shade & livestock fodder"],
        ["Azadirachta indica", "Geed Hindi (Neem)", "Schools & Corridors", "Fast shade canopy; cools urban heat islands by 2–4°C"],
        ["Tamarindus indica", "Raqay (Mkwaju)", "Parks & Mosques", "Long-lived shade tree; nutritious fruit & income"],
        ["Ziziphus mauritiana", "Gob", "Urban Farming / Homes", "Semi-arid fruit tree; thrives with minimal rainwater"],
        ["Moringa oleifera", "Moringa", "Schools & Clinics", "Fast-growing nutrition superfood; tolerates sandy soil"],
        ["Hyphaene compressa", "Baar (Doum Palm)", "Tana Riparian Buffer", "Stabilizes riverbanks; replaces cleared Prosopis"],
    ]
    t_sp = Table(sp_rows, colWidths=[38 * mm, 36 * mm, 36 * mm, 66 * mm])
    t_sp.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), RUST),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, CREAM]),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#D5D8DC")),
        ("PADDING", (0, 0), (-1, -1), 4.5),
    ]))
    story2.append(t_sp)
    story2.append(Spacer(1, 4 * mm))

    story2.append(Paragraph("How to Start: 5-Step Community Tree-Planting Protocol", h2))
    story2.append(Paragraph(
        "<b>Step 1 — Site Verification & Prosopis Clearing:</b> Confirm land tenure with Ward Administrators & elders; uproot any invasive <i>Prosopis juliflora</i> (Mathenge) roots before planting.<br/>"
        "<b>Step 2 — Dig Micro-Catchments (Zai Pits / Half-Moons):</b> Excavate 60×60×60 cm planting pits with crescent earth bunds facing upslope to capture scarce Garissa rainfall.<br/>"
        "<b>Step 3 — Plant Right Before the Rains (March/April or October):</b> Mix topsoil with goat manure & biochar/mulch to lock moisture; plant 300 seedlings/ha in parks or 8–10m apart along corridors.<br/>"
        "<b>Step 4 — Goat Protection & Year-1 Watering:</b> Erect thorn-branch or mesh guards around every sapling; connect zones within 1.2 km of boreholes to gravity/drip watering or school greywater.<br/>"
        "<b>Step 5 — Community Stewardship (Sadaqah Jariyah):</b> Assign each block to a local school eco-club, youth group, or mosque committee with quarterly survival tracking in the Garissa NBSOS Portal.",
        body
    ))
    doc2.build(story2, onFirstPage=lambda c, d: build_header_footer(c, d, "GARISSA TOWN TREE-PLANTING ACTION PLAN"),
               onLaterPages=lambda c, d: build_header_footer(c, d, "GARISSA TOWN TREE-PLANTING ACTION PLAN"))
    print("Generated PDFs:", pdf1.name, "and", pdf2.name)


if __name__ == "__main__":
    polish_garissa_3d_logo()
    generate_pdfs()
