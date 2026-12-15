from __future__ import annotations

import pathlib
from lxml import etree
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

ROOT = pathlib.Path(__file__).resolve().parents[1]
ASSETS = ROOT / "presentation" / "assets_pptx"
OUT_PATH = ROOT / "presentation" / "Smart_Meter_Watchdog_Final_Defense.pptx"
ESI_LOGO = ROOT / "report" / "figures" / "esi_sba_logo.png"

SW, SH = 13.333, 7.5  # 16:9 widescreen

# ---------- COLOR SYSTEM (Warm Editorial Ivory + Midnight Navy) ----------
DARK_TOP    = RGBColor(0x08, 0x14, 0x26)
DARK_BOT    = RGBColor(0x11, 0x29, 0x47)
DARK_PANEL  = RGBColor(0x0C, 0x1E, 0x35)
DARK_LINE   = RGBColor(0x1F, 0x3A, 0x5A)
LIGHT_BG    = RGBColor(0xF6, 0xF2, 0xEB)
IVORY_TOP   = RGBColor(0xFA, 0xF8, 0xF4)
IVORY_BOT   = RGBColor(0xF1, 0xEC, 0xE2)
WHITE       = RGBColor(0xFF, 0xFF, 0xFF)
NAVY        = RGBColor(0x0F, 0x29, 0x42)
NAVY_MID    = RGBColor(0x33, 0x5C, 0x81)
SLATE_700   = RGBColor(0x33, 0x41, 0x55)
SLATE_500   = RGBColor(0x64, 0x74, 0x8B)
SLATE_300   = RGBColor(0xCB, 0xD5, 0xE1)
BORDER      = RGBColor(0xDA, 0xD2, 0xC5)
AMBER       = RGBColor(0xD9, 0x77, 0x06)
AMBER_L     = RGBColor(0xF5, 0x9E, 0x0B)
TEAL        = RGBColor(0x0D, 0x94, 0x88)
TEAL_L      = RGBColor(0x14, 0xB8, 0xA6)
SKY_L       = RGBColor(0x38, 0xBD, 0xF8)
CRIMSON     = RGBColor(0xDC, 0x26, 0x26)
CORAL       = RGBColor(0xF8, 0x71, 0x71)

FONT_UI   = "Segoe UI"
FONT_MONO = "Consolas"


# ---------- SHAPE & STYLING HELPERS ----------
def set_gradient_bg(slide, c1: RGBColor, c2: RGBColor, angle: float = 135.0):
    bg_fill = slide.background.fill
    bg_fill.gradient()
    bg_fill.gradient_angle = angle
    s0, s1 = bg_fill.gradient_stops[0], bg_fill.gradient_stops[1]
    s0.position = 0.0
    s0.color.rgb = c1
    s1.position = 1.0
    s1.color.rgb = c2


def add_rect(slide, x, y, w, h, fill: RGBColor | None = None, line: RGBColor | None = None,
             line_pt: float = 0.75, radius: bool = False, adj: float = 0.08):
    st = MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE
    sh = slide.shapes.add_shape(st, Inches(x), Inches(y), Inches(w), Inches(h))
    if radius:
        try:
            sh.adjustments[0] = adj
        except Exception:
            pass
    if fill is not None:
        sh.fill.solid()
        sh.fill.fore_color.rgb = fill
    else:
        sh.fill.background()
    if line is not None:
        sh.line.color.rgb = line
        sh.line.width = Pt(line_pt)
    else:
        sh.line.fill.background()
    sh.shadow.inherit = False
    return sh


def add_circle(slide, x, y, d, fill: RGBColor | None = None, line: RGBColor | None = None, line_pt: float = 1.5):
    sh = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(d), Inches(d))
    if fill is not None:
        sh.fill.solid()
        sh.fill.fore_color.rgb = fill
    else:
        sh.fill.background()
    if line is not None:
        sh.line.color.rgb = line
        sh.line.width = Pt(line_pt)
    else:
        sh.line.fill.background()
    sh.shadow.inherit = False
    return sh


def add_drop_shadow(shape, blur_pt: float = 18, dist_pt: float = 6, alpha_pct: int = 20):
    spPr = shape._element.spPr
    for old in spPr.findall(qn("a:effectLst")):
        spPr.remove(old)
    eff = etree.SubElement(spPr, qn("a:effectLst"))
    shdw = etree.SubElement(eff, qn("a:outerShdw"), {
        "blurRad": str(int(blur_pt * 12700)),
        "dist": str(int(dist_pt * 12700)),
        "dir": "5400000",
        "algn": "ctr",
        "rotWithShape": "0",
    })
    srgb = etree.SubElement(shdw, qn("a:srgbClr"), {"val": "081426"})
    etree.SubElement(srgb, qn("a:alpha"), {"val": str(alpha_pct * 1000)})


def add_text(slide, x, y, w, h, text: str, size: float = 12, color: RGBColor = NAVY,
             bold: bool = False, font: str = FONT_UI, align=PP_ALIGN.LEFT,
             valign=MSO_ANCHOR.TOP, line_spacing: float = 1.20, char_spacing: int | None = None):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Inches(0.0)
    for i, ln in enumerate(text.split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line_spacing
        r = p.add_run()
        r.text = ln
        r.font.name = font
        r.font.size = Pt(size)
        r.font.bold = bold
        r.font.color.rgb = color
        if char_spacing is not None:
            r._r.get_or_add_rPr().set("spc", str(char_spacing))
    return tb


def add_pic_fit(slide, img_path: pathlib.Path, x, y, max_w, max_h, center: bool = True, shadow: bool = False):
    with Image.open(img_path) as im:
        pw, ph = im.size
    ratio = pw / ph
    if ratio >= (max_w / max_h):
        w, h = max_w, max_w / ratio
    else:
        h, w = max_h, max_h * ratio
    px = x + (max_w - w) / 2.0 if center else x
    py = y + (max_h - h) / 2.0 if center else y
    pic = slide.shapes.add_picture(str(img_path), Inches(px), Inches(py), Inches(w), Inches(h))
    if shadow:
        add_drop_shadow(pic, blur_pt=18, dist_pt=7, alpha_pct=20)
    return pic


def add_badge_circle(slide, cx, cy, d, label: str, fill: RGBColor, text_color: RGBColor = WHITE,
                     font_size: float = 12, font: str = FONT_MONO):
    c = add_circle(slide, cx - d / 2, cy - d / 2, d, fill=fill)
    tf = c.text_frame
    tf.word_wrap = False
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = label
    r.font.name = font
    r.font.size = Pt(font_size)
    r.font.bold = True
    r.font.color.rgb = text_color
    return c


def add_light_chrome(slide, num: int, total: int, eyebrow: str, title: str, subtitle: str = "", dark_left_w: float = 0.0):
    set_gradient_bg(slide, IVORY_TOP, IVORY_BOT, angle=135)
    if dark_left_w > 0:
        add_rect(slide, 0, 0, dark_left_w, SH, fill=DARK_PANEL)
    add_rect(slide, 0, 0, SW, 0.045, fill=BORDER)
    add_rect(slide, 0, 0, SW * num / total, 0.045, fill=TEAL if num >= 8 else NAVY)
    tx = 0.62 if dark_left_w == 0 else dark_left_w + 0.52
    tw = SW - tx - 0.62
    add_rect(slide, tx, 0.36, 0.24, 0.045, fill=AMBER)
    add_text(slide, tx + 0.34, 0.29, 6.2, 0.22, eyebrow, size=9.2, color=AMBER, bold=True, font=FONT_MONO, char_spacing=80)
    add_text(slide, tx, 0.54, tw, 0.52, title, size=23.0, color=NAVY, bold=True, line_spacing=1.08)
    if subtitle:
        add_text(slide, tx, 1.06, tw, 0.36, subtitle, size=11.4, color=SLATE_500, line_spacing=1.20)
    fy = 7.08
    add_rect(slide, tx, fy - 0.08, tw, 0.012, fill=BORDER)
    add_text(slide, tx, fy, 6.5, 0.24, "Smart Meter Watchdog  ·  ESI-SBA ML Defense  ·  2026–2027", size=8.6, color=SLATE_500)
    add_text(slide, SW - 1.5, fy, 0.88, 0.24, f"{num:02d} / {total}", size=8.8, color=NAVY, bold=True, font=FONT_MONO, align=PP_ALIGN.RIGHT)


# ---------- NATIVE OOXML TRANSITIONS & STAGGERED ANIMATIONS ----------
def add_slide_transition(slide, kind: str = "fade", spd: str = "med", push_dir: str = "l"):
    sld = slide._element
    for old in sld.findall(qn("p:transition")):
        sld.remove(old)
    trans = etree.Element(qn("p:transition"), {"spd": spd, "advClick": "1"})
    if kind == "push":
        etree.SubElement(trans, qn("p:push"), {"dir": push_dir})
    else:
        etree.SubElement(trans, qn("p:fade"), {"thruBlk": "0"})
    clr = sld.find(qn("p:clrMapOvr"))
    if clr is not None:
        sld.insert(list(sld).index(clr) + 1, trans)
    else:
        sld.append(trans)


def add_staggered_entrances(slide, shapes, base_delay: int = 80, step_ms: int = 150, dur_ms: int = 420):
    valid_ids, seen = [], set()
    for sh in shapes:
        sid = sh.shape_id
        if sid and sid not in seen:
            seen.add(sid)
            valid_ids.append(sid)
    if not valid_ids:
        return
    sld = slide._element
    for old in sld.findall(qn("p:timing")):
        sld.remove(old)
    cid = [1]

    def next_id() -> str:
        v = str(cid[0]); cid[0] += 1; return v

    timing = etree.Element(qn("p:timing"))
    tnLst = etree.SubElement(timing, qn("p:tnLst"))
    root_par = etree.SubElement(tnLst, qn("p:par"))
    root_cTn = etree.SubElement(root_par, qn("p:cTn"), {"id": next_id(), "dur": "indefinite", "restart": "never", "nodeType": "tmRoot"})
    root_ch = etree.SubElement(root_cTn, qn("p:childTnLst"))

    seq = etree.SubElement(root_ch, qn("p:seq"), {"concurrent": "1", "nextAc": "seek"})
    seq_cTn = etree.SubElement(seq, qn("p:cTn"), {"id": next_id(), "dur": "indefinite", "nodeType": "mainSeq"})
    seq_ch = etree.SubElement(seq_cTn, qn("p:childTnLst"))

    outer_par = etree.SubElement(seq_ch, qn("p:par"))
    outer_cTn = etree.SubElement(outer_par, qn("p:cTn"), {"id": next_id(), "fill": "hold"})
    outer_st = etree.SubElement(outer_cTn, qn("p:stCondLst"))
    oc = etree.SubElement(outer_st, qn("p:cond"), {"evt": "onBegin", "delay": "0"})
    etree.SubElement(oc, qn("p:tn"), {"val": "1"})
    outer_ch = etree.SubElement(outer_cTn, qn("p:childTnLst"))

    grp_par = etree.SubElement(outer_ch, qn("p:par"))
    grp_cTn = etree.SubElement(grp_par, qn("p:cTn"), {"id": next_id(), "fill": "hold"})
    etree.SubElement(etree.SubElement(grp_cTn, qn("p:stCondLst")), qn("p:cond"), {"delay": "0"})
    grp_ch = etree.SubElement(grp_cTn, qn("p:childTnLst"))

    for i, spid in enumerate(valid_ids):
        delay = base_delay + i * step_ms
        item_par = etree.SubElement(grp_ch, qn("p:par"))
        item_cTn = etree.SubElement(item_par, qn("p:cTn"), {
            "id": next_id(), "presetID": "10", "presetClass": "entr", "presetSubtype": "0",
            "fill": "hold", "nodeType": "withEffect",
        })
        etree.SubElement(etree.SubElement(item_cTn, qn("p:stCondLst")), qn("p:cond"), {"delay": str(delay)})
        item_ch = etree.SubElement(item_cTn, qn("p:childTnLst"))

        p_set = etree.SubElement(item_ch, qn("p:set"))
        bhvr = etree.SubElement(p_set, qn("p:cBhvr"))
        scTn = etree.SubElement(bhvr, qn("p:cTn"), {"id": next_id(), "dur": "1", "fill": "hold"})
        etree.SubElement(etree.SubElement(scTn, qn("p:stCondLst")), qn("p:cond"), {"delay": "0"})
        etree.SubElement(etree.SubElement(bhvr, qn("p:tgtEl")), qn("p:spTgt"), {"spid": str(spid)})
        etree.SubElement(etree.SubElement(bhvr, qn("p:attrNameLst")), qn("p:attrName")).text = "style.visibility"
        etree.SubElement(etree.SubElement(p_set, qn("p:to")), qn("p:strVal"), {"val": "visible"})

        eff = etree.SubElement(item_ch, qn("p:animEffect"), {"transition": "in", "filter": "fade"})
        eb = etree.SubElement(eff, qn("p:cBhvr"))
        etree.SubElement(eb, qn("p:cTn"), {"id": next_id(), "dur": str(dur_ms)})
        etree.SubElement(etree.SubElement(eb, qn("p:tgtEl")), qn("p:spTgt"), {"spid": str(spid)})

    prevLst = etree.SubElement(seq, qn("p:prevCondLst"))
    etree.SubElement(etree.SubElement(etree.SubElement(prevLst, qn("p:cond"), {"evt": "onPrev", "delay": "0"}), qn("p:tgtEl")), qn("p:sldTgt"))
    nextLst = etree.SubElement(seq, qn("p:nextCondLst"))
    etree.SubElement(etree.SubElement(etree.SubElement(nextLst, qn("p:cond"), {"evt": "onNext", "delay": "0"}), qn("p:tgtEl")), qn("p:sldTgt"))

    ext = sld.find(qn("p:extLst"))
    if ext is not None:
        sld.insert(list(sld).index(ext), timing)
    else:
        sld.append(timing)


def set_notes(slide, text: str):
    slide.notes_slide.notes_text_frame.text = text


# ---------- BUILD 11 SIMPLE, CLEAR, NON-BOXY SLIDES ----------
def build_deck():
    prs = Presentation()
    prs.slide_width = Inches(SW)
    prs.slide_height = Inches(SH)
    blank = prs.slide_layouts[6]
    TOTAL = 11

    # === SLIDE 1: DARK GRADIENT COVER ===
    s1 = prs.slides.add_slide(blank)
    set_gradient_bg(s1, DARK_TOP, DARK_BOT, angle=135)
    cov_vis = add_pic_fit(s1, ASSETS / "cover_visual.png", 7.35, 0.52, 5.85, 5.85)
    add_text(s1, 9.30, 0.42, 3.45, 0.22, "SGCC · 42,372 METERS · 2014–2016", size=8.4, color=SLATE_300, font=FONT_MONO, align=PP_ALIGN.RIGHT, char_spacing=60)

    add_circle(s1, 0.72, 0.54, 1.02, fill=WHITE)
    add_pic_fit(s1, ESI_LOGO, 0.81, 0.63, 0.84, 0.84)
    inst = add_text(s1, 1.92, 0.70, 4.6, 0.66, "ESI-SBA\nÉcole Supérieure en Informatique · Sidi Bel Abbès", size=11.0, color=SLATE_300, line_spacing=1.28)
    inst.text_frame.paragraphs[0].runs[0].font.bold = True
    inst.text_frame.paragraphs[0].runs[0].font.color.rgb = WHITE
    inst.text_frame.paragraphs[0].runs[0].font.size = Pt(14)

    ey = add_text(s1, 0.72, 2.02, 6.2, 0.26, "—  MACHINE LEARNING MINI-PROJECT · PRESENTATION", size=9.6, color=AMBER_L, bold=True, font=FONT_MONO, char_spacing=80)
    ti = add_text(s1, 0.72, 2.38, 6.6, 1.85, "Smart Meter\nWatchdog", size=56, color=WHITE, bold=True, line_spacing=1.02)
    su = add_text(s1, 0.72, 4.30, 6.3, 0.85, "Detecting Electricity Theft from\nDaily Household Consumption Data", size=17.5, color=SLATE_300, line_spacing=1.30)

    k_shapes = []
    for i, (val, lbl, col) in enumerate([("69%", "CAUGHT IN TOP-100", TEAL_L), ("3.3%", "VACATION FALSE ALARMS", WHITE), ("+165.8%", "AUDIT ROI (100 VISITS)", AMBER_L)]):
        kx = 0.72 + i * 2.12
        add_rect(s1, kx, 5.38, 0.018, 0.56, fill=DARK_LINE)
        kv = add_text(s1, kx + 0.14, 5.30, 1.88, 0.42, val, size=23, color=col, bold=True, font=FONT_MONO)
        kl = add_text(s1, kx + 0.14, 5.72, 1.92, 0.22, lbl, size=7.8, color=SLATE_300, font=FONT_MONO, char_spacing=40)
        k_shapes.extend([kv, kl])

    add_rect(s1, 0.72, 6.46, 11.89, 0.012, fill=DARK_LINE)
    add_text(s1, 0.72, 6.62, 7.6, 0.24, "PRESENTED BY", size=7.8, color=SLATE_500, font=FONT_MONO, char_spacing=80)
    add_text(s1, 0.72, 6.84, 7.6, 0.30, "Hathout Abdeslam   ·   Nefsi Abdelouahab   ·   Kebouchi Imad", size=12.5, color=WHITE, bold=True)
    add_text(s1, 8.80, 6.62, 3.81, 0.24, "SUPERVISOR & YEAR", size=7.8, color=SLATE_500, font=FONT_MONO, align=PP_ALIGN.RIGHT, char_spacing=80)
    add_text(s1, 8.80, 6.84, 3.81, 0.30, "Dr. N. DIF   ·   2026–2027", size=12.5, color=WHITE, bold=True, align=PP_ALIGN.RIGHT)
    add_slide_transition(s1, "fade", "med")
    add_staggered_entrances(s1, [ey, ti, su, cov_vis] + k_shapes, base_delay=100, step_ms=130, dur_ms=480)
    set_notes(s1, "- Welcome! Our project is Smart Meter Watchdog.\n- Goal: help electricity companies catch electricity theft using daily smart-meter data instead of sending workers blindly to every house.\n- Next: the real-world problem we noticed.")

    # === SLIDE 2: THE PROBLEM (Simple, Clear, Full-Bleed Dark/Ivory Split) ===
    s2 = prs.slides.add_slide(blank)
    add_light_chrome(
        s2, 2, TOTAL,
        "01 · THE PROBLEM",
        "Using Daily Data Instead of Random Visits",
        "Sending workers blindly loses money — smart-meter curves spot real theft without disturbing families.",
        dark_left_w=4.95,
    )
    p_eye = add_text(s2, 0.56, 0.56, 3.9, 0.24, "WHY THIS MATTERS (E.G. SONELGAZ)", size=8.6, color=AMBER_L, bold=True, font=FONT_MONO, char_spacing=60)
    items2 = [
        (CORAL,   "01 · FINANCIAL LOSS",       "Tampered Meters Cost Millions",
         "Some homes alter their device to pay far less than they use — causing heavy financial loss to companies like Sonelgaz."),
        (AMBER_L, "02 · TECHNICAL RISK",       "Unreliable Stats → Summer Cuts",
         "Hidden usage distorts grid demand statistics, so companies cannot plan capacity or prevent power cuts in summer."),
        (TEAL_L,  "03 · WHY NO DOOR-TO-DOOR?", "Manual Visits Don't Scale",
         "Workers cannot check every home — people are away, refuse to open doors, or simply on vacation. Daily data solves this."),
    ]
    anim2 = [p_eye]
    for i, (col, tag, ttl, body) in enumerate(items2):
        yy = 1.06 + i * 1.94
        if i > 0:
            add_rect(s2, 0.56, yy - 0.18, 3.82, 0.014, fill=DARK_LINE)
        tg = add_text(s2, 0.56, yy, 3.82, 0.22, tag, size=8.6, color=col, bold=True, font=FONT_MONO, char_spacing=60)
        tt = add_text(s2, 0.56, yy + 0.26, 3.82, 0.34, ttl, size=15.6, color=WHITE, bold=True)
        bb = add_text(s2, 0.56, yy + 0.64, 3.82, 0.98, body, size=10.8, color=SLATE_300, line_spacing=1.32)
        anim2.extend([tg, tt, bb])

    ch1 = add_pic_fit(s2, ASSETS / "chart1_trans.png", 5.38, 1.62, 7.42, 4.78)
    c1_cap = add_text(s2, 5.46, 6.48, 7.25, 0.38, "A vacation drop recovers to normal; a real bypass stays flat. Random checks return −65.3% ROI.", size=10.4, color=SLATE_700, bold=True)
    anim2.extend([ch1, c1_cap])
    add_slide_transition(s2, "push", "med", "l")
    add_staggered_entrances(s2, anim2, base_delay=80, step_ms=110)
    set_notes(s2, "- Companies like Sonelgaz lose money and accurate load stats when people tamper with meters.\n- That makes summer power cuts harder to prevent.\n- Workers can't visit every house (away, won't open, vacations), so we use daily consumption data instead.\n- Point to chart: top is an honest family on vacation (recovers), bottom is a real bypass (stays low).")

    # === SLIDE 3: DATA SOURCE & CLEANING ===
    s3 = prs.slides.add_slide(blank)
    add_light_chrome(
        s3, 3, TOTAL,
        "02 · DATA GATHERING & CLEANING",
        "From Raw Time-Series Data to Clean Customer Profiles",
        "We gathered real daily consumption readings, then fixed errors without erasing signs of theft."
    )
    prov = add_rect(s3, 0.62, 1.50, 12.09, 0.64, fill=NAVY, radius=True, adj=0.22)
    add_text(s3, 0.90, 1.50, 11.55, 0.64,
             "Source: SGCC Smart Meter Dataset (Zheng et al., 2018)   ·   2014 – 2016 (1,034 days)   ·   42,372 Customers   ·   Rows = Customers · Columns = Days",
             size=11.0, color=WHITE, bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    add_rect(s3, 1.75, 2.66, 9.85, 0.036, fill=BORDER)
    add_rect(s3, 1.75, 2.66, 6.56, 0.036, fill=TEAL)
    clean_steps = [
        ("01", "Sort Dates", "Fix text-sorted columns\ninto true time order", NAVY),
        ("02", "Fill Missing Days", "25.7% empty cells filled\nper customer only", TEAL),
        ("03", "Remove Negatives", "Replace impossible negative\nvalues & sensor glitches", AMBER),
        ("04", "Cap Outliers & Zeros", "Cap extreme spikes (800k kWh)\nDrop 2,759 empty meters", CRIMSON),
    ]
    anim3 = [prov]
    for i, (num, ttl, desc, col) in enumerate(clean_steps):
        cx = 1.92 + i * 3.16
        hub = add_badge_circle(s3, cx, 2.68, 0.60, num, fill=col, font_size=12.5)
        tt = add_text(s3, cx - 1.38, 3.06, 2.76, 0.28, ttl, size=12.8, color=NAVY, bold=True, align=PP_ALIGN.CENTER)
        dd = add_text(s3, cx - 1.48, 3.36, 2.96, 0.44, desc, size=9.6, color=SLATE_700, align=PP_ALIGN.CENTER, line_spacing=1.22)
        anim3.extend([hub, tt, dd])

    add_rect(s3, 0.62, 3.88, 12.09, 0.012, fill=BORDER)
    ch2 = add_pic_fit(s3, ASSETS / "chart2_trans.png", 0.90, 3.96, 11.55, 2.86)
    c2_cap = add_text(s3, 0.62, 6.82, 12.09, 0.22, "Result: 39,613 active, clean customers ready for modeling  ·  Exact zeros preserved as clues.", size=9.4, color=SLATE_500, font=FONT_MONO, align=PP_ALIGN.CENTER)
    anim3.extend([ch2, c2_cap])
    add_slide_transition(s3, "fade", "med")
    add_staggered_entrances(s3, anim3, base_delay=80, step_ms=100)
    set_notes(s3, "- Dataset: SGCC (Zheng et al., 2018) covering 2014 to 2016 — 1,034 daily readings for 42,372 customers.\n- Format: each row is 1 customer, each column is 1 day.\n- Cleaning: sorted dates, filled missing values, removed negative values, and capped extreme 'outliers' (unusually huge spikes up to 800,003 kWh).\n- Removed 2,759 all-zero inactive meters -> 39,613 active customers.")

    # === SLIDE 4: FEATURE ENGINEERING (WHY + 5 SIMPLE CATEGORIES) ===
    s4 = prs.slides.add_slide(blank)
    add_light_chrome(
        s4, 4, TOTAL,
        "03 · FEATURE ENGINEERING",
        "Why We Created 63 Features Instead of Raw Time-Series",
        "Classical ML models work best on clear behavior summaries — not 1,034 noisy daily columns."
    )
    w_hdr = add_text(s4, 0.62, 1.72, 4.4, 0.24, "WHY NOT USE RAW TIME-SERIES?", size=9.2, color=CRIMSON, bold=True, font=FONT_MONO, char_spacing=60)
    whys = [
        ("1", "Too Many Noisy Columns", "1,034 daily readings mix real usage with daily weather & lifestyle noise — hard for ML models to learn."),
        ("2", "Theft Starts at Different Dates", "One household starts stealing in 2014, another in 2016 — comparing the same calendar day fails."),
        ("3", "Models Need Pattern Summaries", "Sudden drops, recovery speed, and volatility matter far more than any single Tuesday's kWh."),
    ]
    anim4 = [w_hdr]
    for i, (num, ttl, desc) in enumerate(whys):
        wy = 2.24 + i * 1.48
        b = add_badge_circle(s4, 0.88, wy + 0.24, 0.44, num, fill=CRIMSON if i == 0 else NAVY, font_size=12)
        t = add_text(s4, 1.28, wy, 3.85, 0.30, ttl, size=14.0, color=NAVY, bold=True)
        d = add_text(s4, 1.28, wy + 0.34, 3.85, 0.78, desc, size=10.6, color=SLATE_700, line_spacing=1.28)
        if i < 2:
            add_rect(s4, 1.28, wy + 1.22, 3.80, 0.012, fill=BORDER)
        anim4.extend([b, t, d])

    add_rect(s4, 5.42, 1.72, 0.014, 4.98, fill=BORDER)

    f_hdr = add_text(s4, 5.82, 1.72, 6.6, 0.24, "OUR 63 FEATURES  =  54 BEHAVIORAL  +  9 UNLABELLED PEER SIGNALS", size=9.0, color=TEAL, bold=True, font=FONT_MONO, char_spacing=50)
    anim4.append(f_hdr)
    cats = [
        ("07", NAVY,     "Usage Level & Volatility",      "Average, median, spread (std), and weekly/monthly consumption swings."),
        ("06", TEAL,     "Drops & Vacation Filter",       "Longest low-usage streak and whether usage rebounds afterward."),
        ("06", AMBER,    "Data Quality Clues",            "How often readings go missing, late starts, and sensor spike frequency."),
        ("35", NAVY_MID, "Trends, Seasons & Shifts",      "Summer vs. winter ratio, sudden step drops, and repeated zero days."),
        ("09", CRIMSON,  "Unlabelled Peer Signals",       "Anomaly & neighbor distance scores learned from unlabelled homes (no labels used)."),
    ]
    for i, (cnt, col, ttl, desc) in enumerate(cats):
        cy = 2.18 + i * 0.92
        cb = add_badge_circle(s4, 6.14, cy + 0.28, 0.56, cnt, fill=col, font_size=12.5)
        ct = add_text(s4, 6.64, cy, 5.95, 0.30, ttl, size=13.8, color=NAVY, bold=True)
        cd = add_text(s4, 6.64, cy + 0.32, 5.95, 0.44, desc, size=10.3, color=SLATE_700, line_spacing=1.22)
        if i < 4:
            add_rect(s4, 6.64, cy + 0.78, 5.95, 0.012, fill=BORDER)
        anim4.extend([cb, ct, cd])

    add_slide_transition(s4, "push", "med", "l")
    add_staggered_entrances(s4, anim4, base_delay=80, step_ms=80)
    set_notes(s4, "- Why not raw time-series? Too many noisy columns (1,034 days) and theft starts at random dates per home.\n- So we compressed each customer's history into 63 meaningful numbers across 5 simple categories:\n  7 level/volatility + 6 drop/vacation + 6 data-quality + 35 trend/season + 9 unlabelled peer signals.")

    # === SLIDE 5: DATA SPLIT & HOW WE JUDGE MODELS ===
    s5 = prs.slides.add_slide(blank)
    add_light_chrome(
        s5, 5, TOTAL,
        "04 · DATA SPLIT & EVALUATION",
        "Splitting 39,613 Active Meters for Realistic Testing",
        "We hide 90% of training labels to mirror real life — utilities rarely know which homes are stealing."
    )
    stream = [
        (1.52, AMBER,     "10% Labelled", "2,716 homes"),
        (6.48, NAVY,      "90% Unlabelled Pool  (labels hidden)", "24,988 homes · used by SSL & peer signals"),
        (1.48, TEAL,      "Validation", "3,995 homes"),
        (2.43, SLATE_500, "Final Test", "7,914 (locked)"),
    ]
    sx = 0.62
    anim5 = []
    for w, col, l1, l2 in stream:
        seg = add_rect(s5, sx, 1.80, w, 0.90, fill=col, radius=True, adj=0.22)
        t1 = add_text(s5, sx + 0.14, 1.98, w - 0.24, 0.28, l1, size=11.0, color=WHITE, bold=True)
        t2 = add_text(s5, sx + 0.14, 2.30, w - 0.24, 0.24, l2, size=8.6, color=SLATE_300 if col == NAVY else WHITE, font=FONT_MONO)
        anim5.extend([seg, t1, t2])
        sx += w + 0.06

    add_rect(s5, 0.62, 2.86, 8.06, 0.028, fill=NAVY)
    add_text(s5, 0.62, 2.94, 6.0, 0.24, "TRAINING: 27,704 active meters (realistic 10% audit budget)", size=9.6, color=NAVY, bold=True)
    add_rect(s5, 8.74, 2.86, 1.48, 0.028, fill=TEAL)
    add_text(s5, 8.74, 2.94, 1.56, 0.24, "TUNE & PICK MODEL", size=8.6, color=TEAL, bold=True, font=FONT_MONO)
    add_rect(s5, 10.28, 2.86, 2.43, 0.028, fill=SLATE_500)
    add_text(s5, 10.28, 2.94, 2.43, 0.24, "FINAL SCORE ONCE", size=8.6, color=SLATE_500, bold=True, font=FONT_MONO)

    add_text(s5, 0.62, 3.68, 5.0, 0.24, "HOW EACH PART IS USED", size=9.2, color=NAVY, bold=True, font=FONT_MONO, char_spacing=60)
    parts = [
        (AMBER,     "Labelled (10%)", "Verified past audits — visible to the models during training."),
        (NAVY,      "Unlabelled (90%)", "No label given — helps semi-supervised models learn real patterns."),
        (TEAL,      "Validation", "Used to compare models and tune settings fairly."),
        (SLATE_500, "Final Test (locked)", "Touched only once at the end for honest real-world results."),
    ]
    for i, (dot, h, d) in enumerate(parts):
        py = 4.10 + i * 0.68
        add_circle(s5, 0.62, py + 0.07, 0.14, fill=dot)
        add_text(s5, 0.90, py, 4.6, 0.26, h, size=12.6, color=NAVY, bold=True)
        add_text(s5, 0.90, py + 0.28, 4.6, 0.30, d, size=10.2, color=SLATE_700)

    add_rect(s5, 5.88, 3.66, 0.014, 3.00, fill=BORDER)

    add_text(s5, 6.32, 3.64, 6.0, 0.24, "HOW WE MEASURE SUCCESS", size=9.2, color=NAVY, bold=True, font=FONT_MONO, char_spacing=60)
    mb1 = add_badge_circle(s5, 6.66, 4.28, 0.54, "NO", fill=CRIMSON, font_size=11.5)
    mt1 = add_text(s5, 7.12, 4.00, 5.52, 0.28, "Why Not Simple Accuracy?", size=13.4, color=NAVY, bold=True)
    md1 = add_text(s5, 7.12, 4.30, 5.52, 0.48, "Only ~9% steal electricity. Guessing \"everyone is honest\" scores 91% accuracy while catching 0 thieves.", size=10.0, color=SLATE_700, line_spacing=1.22)

    add_rect(s5, 7.12, 4.86, 5.36, 0.012, fill=BORDER)

    mb2 = add_badge_circle(s5, 6.66, 5.28, 0.54, "OK", fill=TEAL, font_size=11.5)
    mt2 = add_text(s5, 7.12, 5.00, 5.52, 0.28, "Primary: Top-100 Hits, PR-AUC, ROI & VacFA", size=13.4, color=NAVY, bold=True)
    md2 = add_text(s5, 7.12, 5.30, 5.52, 0.48, "Measures thieves caught in 100 visits (26% breakeven), full ranking quality, net profit, and vacation safety.", size=10.0, color=SLATE_700, line_spacing=1.22)

    add_rect(s5, 7.12, 5.86, 5.36, 0.012, fill=BORDER)

    mb3 = add_badge_circle(s5, 6.66, 6.28, 0.54, "+", fill=NAVY, font_size=13.5)
    mt3 = add_text(s5, 7.12, 6.00, 5.52, 0.28, "Supporting: ROC-AUC, F1, Calibration & Drift", size=13.4, color=NAVY, bold=True)
    md3 = add_text(s5, 7.12, 6.30, 5.52, 0.48, "We also track ROC-AUC, F1, probability calibration (ECE, Brier), 5-fold CV stability, Conformal coverage & PSI.", size=10.0, color=SLATE_700, line_spacing=1.22)
    anim5.extend([mb1, mt1, md1, mb2, mt2, md2, mb3, mt3, md3])

    add_slide_transition(s5, "fade", "med")
    add_staggered_entrances(s5, anim5, base_delay=80, step_ms=70)
    set_notes(s5, "- Realistic split: 10% labelled (2,716), 90% unlabelled (24,988), val (3,995), locked test (7,914).\n- Why not accuracy? 91% of homes are honest, so guessing everyone is honest looks 91% accurate while catching 0 thieves.\n- 4 primary business metrics: Top-100 hits (26% breakeven), PR-AUC, Vacation False Alarms (VacFA@High), and 100-visit ROI.\n- 4 supporting technical checks: ROC-AUC & F1, probability calibration (ECE & Brier score), 5-fold CV stability & Conformal coverage, plus live PSI drift monitoring in the web app.")

    # === SLIDE 6: HOW OUR THREE APPROACHES WORK (Visual Conceptual Slide!) ===
    s6 = prs.slides.add_slide(blank)
    add_light_chrome(
        s6, 6, TOTAL,
        "05 · THREE APPROACHES",
        "How Each of Our Three Approaches Works",
        "All three learn from the 10% labelled homes plus the 90% unlabelled pool — zero pure-supervised shortcuts."
    )
    diag3 = add_pic_fit(s6, ASSETS / "diag_3_approaches.png", 0.56, 1.50, 12.20, 3.30)

    cols6 = [
        (0.62, TEAL,  "1 · Self-Training (RF / LightGBM)",
         "48% Test Top-100 · 0.249 Val PR-AUC",
         "Uses SelfTrainingClassifier with Random Forest (and LightGBM on 63D) on the 10% labelled set, adding only high-confidence honest predictions across rounds."),
        (4.74, NAVY,  "2 · Graph Label Spreading (k-NN)",
         "43% Val Top-100 · 0.234 Val PR-AUC",
         "Uses LabelSpreading over a k-NN similarity graph (k=100, α=0.5) so audit labels flow across similar meters. Weak when thief seeds are very sparse."),
        (8.86, AMBER, "3 · Unsupervised + Stacking ★",
         "69% Test Top-100 · 0.326 PR · +165.8% ROI",
         "Extracts 9 unlabelled peer features (IForest, PCA, K-Means, 30-NN), then stacks LightGBM, CatBoost, XGBoost, HistGradientBoosting & Logistic Regression into a Logistic Regression Meta-Model."),
    ]
    anim6 = [diag3]
    for i, (cx, col, ttl, perf, body) in enumerate(cols6):
        add_rect(s6, cx, 4.92, 3.76, 0.036, fill=col)
        t = add_text(s6, cx, 5.04, 3.76, 0.30, ttl, size=13.4, color=NAVY, bold=True)
        p = add_text(s6, cx, 5.36, 3.76, 0.22, perf, size=8.7, color=col, bold=True, font=FONT_MONO)
        b = add_text(s6, cx, 5.62, 3.76, 1.26, body, size=9.9, color=SLATE_700, line_spacing=1.22)
        anim6.extend([t, p, b])

    add_slide_transition(s6, "push", "med", "l")
    add_staggered_entrances(s6, anim6, base_delay=80, step_ms=130)
    set_notes(s6, "- Approach 1 (Self-Training): SelfTrainingClassifier wrapping Random Forest (v1 13D: 48% Test Top-100, 0.249 Val PR-AUC; 0.226 Test PR-AUC) and LightGBM (63D: 56% Val Top-100, 0.312 Val PR-AUC). Adds only high-confidence honest pseudo-labels across rounds.\n- Approach 2 (Graph Label Spreading): LabelSpreading over a k-NN similarity graph (k=100, alpha=0.5) -> 43% Val Top-100, 0.234 Val PR-AUC. Limited when thief seeds are very sparse.\n- Approach 3 (Unsupervised + Stacking — Winner): Extracts 9 peer anomaly features from the 90% unlabelled pool (Isolation Forest, PCA, K-Means, 30-NN), then stacks 5 base models (LightGBM, CatBoost, XGBoost, HistGradientBoosting, Logistic Regression) into a Logistic Regression Meta-Model (5-fold CV) -> 62% Val / 69% Test Top-100, 0.337 Val / 0.326 Test PR-AUC, +165.8% ROI.\n- Transition: Let's zoom into Approach 3, the deployed winner.")

    # === SLIDE 7: DARK CLIMAX — HOW OUR DEPLOYED STACKING MODEL WORKS ===
    s7 = prs.slides.add_slide(blank)
    set_gradient_bg(s7, DARK_TOP, DARK_BOT, angle=145)
    add_rect(s7, 0, 0, SW, 0.045, fill=DARK_LINE)
    add_rect(s7, 0, 0, SW * 7 / TOTAL, 0.045, fill=AMBER_L)

    s7_eye = add_text(s7, 0.62, 0.30, 7.6, 0.22, "—  06 · DEPLOYED SOLUTION (APPROACH 3 — STACKING)", size=9.2, color=AMBER_L, bold=True, font=FONT_MONO, char_spacing=80)
    s7_ttl = add_text(s7, 0.62, 0.56, 12.1, 0.50, "How Our Deployed Stacking Model Works Step by Step", size=23.5, color=WHITE, bold=True)

    stack_diag = add_pic_fit(s7, ASSETS / "diag_stacking_simple.png", 0.52, 1.24, 12.30, 3.85)

    add_rect(s7, 0.62, 5.26, 12.09, 0.014, fill=DARK_LINE)

    takeaways7 = [
        (0.62, SKY_L,   "WHY 5 DIFFERENT MODELS?",
         "Tree models (LightGBM, CatBoost, XGBoost, HGB) catch sharp drops and spikes, while Logistic Regression keeps predictions smooth."),
        (4.76, AMBER_L, "WHAT DOES THE META-MODEL DO?",
         "Trained via 5-fold cross-validation, a final Logistic Regression learns how much to trust each model's probability vote."),
        (8.90, TEAL_L,  "CLEAR, ACTIONABLE OUTPUT",
         "Outputs a calibrated theft risk score (Low / Watchlist / High) and keeps honest vacation false alarms at just 3.3%."),
    ]
    anim7 = [s7_eye, s7_ttl, stack_diag]
    for cx, col, tag, body in takeaways7:
        add_rect(s7, cx, 5.44, 0.38, 0.04, fill=col)
        tg = add_text(s7, cx, 5.56, 3.76, 0.24, tag, size=8.6, color=col, bold=True, font=FONT_MONO, char_spacing=50)
        bb = add_text(s7, cx, 5.84, 3.76, 0.96, body, size=10.6, color=SLATE_300, line_spacing=1.28)
        anim7.extend([tg, bb])

    add_rect(s7, 0.62, 7.00, 12.09, 0.012, fill=DARK_LINE)
    add_text(s7, 0.62, 7.08, 6.5, 0.24, "Smart Meter Watchdog  ·  ESI-SBA ML Defense", size=8.6, color=SLATE_500)
    add_text(s7, SW - 1.5, 7.08, 0.88, 0.24, "07 / 11", size=8.8, color=AMBER_L, bold=True, font=FONT_MONO, align=PP_ALIGN.RIGHT)
    add_slide_transition(s7, "fade", "med")
    add_staggered_entrances(s7, anim7, base_delay=80, step_ms=130)
    set_notes(s7, "- Walk left to right:\n  1. 54 behavioral features + 9 peer signals from unlabelled homes = 63 features.\n  2. Feed all 63 into 5 diverse base models: LightGBM, CatBoost, XGBoost, HistGradientBoosting, and Logistic Regression.\n  3. Each outputs a probability (p1..p5).\n  4. A final Logistic Regression Meta-Model combines their votes smartly (trained with 5-fold CV).\n  5. Result: Low (<0.13), Watchlist (0.13–0.32), or High Risk (>=0.32).")

    # === SLIDE 8: COMPARING THE 3 APPROACHES & WHY APPROACH 3 WON ===
    s8 = prs.slides.add_slide(blank)
    add_light_chrome(
        s8, 8, TOTAL,
        "07 · COMPARISON & WINNER",
        "Approach 3 (Stacking) Wins Clearly — 69% Precision & +165.8% ROI",
        "Evaluated on the untouched final test set (7,914 customers) using unit costs: 9,630 DZD/thief vs. 2,500 DZD/visit."
    )
    rings8 = add_pic_fit(s8, ASSETS / "rings_s8_kpis.png", 0.56, 1.44, 12.22, 1.72)
    add_rect(s8, 0.62, 3.20, 12.09, 0.012, fill=BORDER)
    ch3w = add_pic_fit(s8, ASSETS / "chart_3way_simple.png", 0.72, 3.28, 11.90, 2.94)

    # Full Evaluation Suite Ribbon (Midnight Navy)
    rib_bg = add_rect(s8, 0.62, 6.30, 12.09, 0.56, fill=NAVY, radius=True, adj=0.22)
    anim8 = [rings8, ch3w, rib_bg]
    rib_cells = [
        (1.65, "ROC-AUC (TEST)",     "0.768",                  TEAL_L,  9.8),
        (1.95, "PR-AUC · AP",        "0.326 · 0.327",          WHITE,   9.8),
        (1.65, "F1-SCORE (TEST)",    "0.352",                  WHITE,   9.8),
        (2.45, "CALIBRATION (TEST)", "ECE 0.024 · Brier 0.072", SKY_L,  9.4),
        (2.15, "5-FOLD CV AP",       "0.282 ± 0.056",          AMBER_L, 9.8),
        (2.24, "CONFORMAL · DRIFT",  "90.1% Cov · PSI Live",   TEAL_L,  9.4),
    ]
    rx = 0.62
    for idx, (cw, lbl, val, vcol, vfs) in enumerate(rib_cells):
        if idx > 0:
            add_rect(s8, rx, 6.40, 0.012, 0.36, fill=DARK_LINE)
        tl = add_text(s8, rx + 0.04, 6.35, cw - 0.08, 0.18, lbl, size=7.1, color=SLATE_300, bold=True, font=FONT_MONO, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
        tv = add_text(s8, rx + 0.04, 6.53, cw - 0.08, 0.28, val, size=vfs, color=vcol, bold=True, font=FONT_MONO, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
        anim8.extend([tl, tv])
        rx += cw

    add_slide_transition(s8, "fade", "med")
    add_staggered_entrances(s8, anim8, base_delay=80, step_ms=90)
    set_notes(s8, "- Left chart: out of 100 worker visits, random finds ~9 thieves, LabelSpreading finds 43 (val), Self-Training RF finds 48 (test), and 5-Model Stacking finds 69 (7.66x random!).\n- Right chart: random visits lose 163k DZD (-65.3% ROI), LabelSpreading makes +164k DZD (+65.6% ROI, val), Self-Training RF makes +212k DZD (+84.9% ROI, test), while 5-Model Stacking makes +414k DZD (+165.8% ROI, test).\n- Bottom navy ribbon shows our supporting checks: ROC-AUC 0.768 (vs 0.709 Self-Training RF, 0.675 LabelSpreading val), PR-AUC 0.326 / AP 0.327, F1 0.352, Calibration (ECE 0.0235, Brier 0.0724), 5-fold CV AP 0.282 ± 0.056, Mondrian Conformal coverage 90.06% (α=0.10), and live PSI drift monitoring in the web app.")

    # === SLIDE 9: OUR WEB APPLICATION (Simple General Overview!) ===
    s9 = prs.slides.add_slide(blank)
    add_light_chrome(
        s9, 9, TOTAL,
        "08 · WEB APPLICATION",
        "A Simple Interface to See Results & Help Field Teams",
        "We wrapped the winning model inside an easy-to-use web app — no code needed to inspect customers."
    )
    q_pic = add_pic_fit(s9, ASSETS / "app_queue_clean.png", 0.62, 1.68, 5.88, 3.72, center=False, shadow=True)
    i_pic = add_pic_fit(s9, ASSETS / "app_inspector_clean.png", 6.83, 1.68, 5.88, 3.72, center=False, shadow=True)

    add_rect(s9, 0.62, 5.62, 5.88, 0.036, fill=TEAL)
    qt = add_text(s9, 0.62, 5.76, 5.88, 0.30, "1 · Priority Audit Queue & ROI", size=14.8, color=NAVY, bold=True)
    qd = add_text(s9, 0.62, 6.10, 5.88, 0.72, "Lists the most suspicious meters first, lets managers pick a visit budget, and estimates expected profit automatically.", size=10.8, color=SLATE_700, line_spacing=1.28)

    add_rect(s9, 6.83, 5.62, 5.88, 0.036, fill=AMBER)
    it = add_text(s9, 6.83, 5.76, 5.88, 0.30, "2 · Meter Inspector & PDF Ticket", size=14.8, color=NAVY, bold=True)
    id_ = add_text(s9, 6.83, 6.10, 5.88, 0.72, "Shows any customer's daily curve, explains why they were flagged, tracks field checks, and downloads a 1-click PDF ticket.", size=10.8, color=SLATE_700, line_spacing=1.28)

    add_slide_transition(s9, "push", "med", "l")
    add_staggered_entrances(s9, [q_pic, qt, qd, i_pic, it, id_], base_delay=80, step_ms=140)
    set_notes(s9, "- Keep this simple! Just show the two main things a utility engineer actually uses:\n  1. Audit Queue: ranks suspicious meters and helps plan inspection budget.\n  2. Meter Inspector: click a meter to see its curve, risk score, reasons, and print a PDF ticket.\n- Mention we can open it live during the demo.")

    # === SLIDE 10: FUTURE IMPROVEMENTS (Simple Alternating Horizon Timeline) ===
    s10 = prs.slides.add_slide(blank)
    add_light_chrome(
        s10, 10, TOTAL,
        "09 · FUTURE IMPROVEMENTS",
        "How We Can Improve This Project Later",
        "Advanced deep learning and real-world techniques we hope to explore next."
    )
    spine_y = 4.18
    add_rect(s10, 0.72, spine_y - 0.025, 11.89, 0.05, fill=BORDER)
    add_rect(s10, 0.72, spine_y - 0.025, 5.95, 0.05, fill=TEAL)
    add_rect(s10, 6.67, spine_y - 0.025, 5.94, 0.05, fill=AMBER)

    roadmap = [
        (1.85, True,  "01", TEAL,    "TIME-SERIES DEEP LEARNING", "LSTM, 1D-CNN & Transformers",
         "Learn theft patterns directly from raw daily electricity curves — reducing manual feature engineering."),
        (4.92, False, "02", NAVY,    "GRAPH NEURAL NETWORKS",     "GNNs on Real Grid Maps",
         "Connect homes using real neighborhood transformer maps so nearby meters share electricity balance clues."),
        (8.18, True,  "03", AMBER,   "REAL LOCAL DATA",           "Pilot on Sonelgaz Data",
         "Adapt and test the model on real Algerian meter readings, tariffs, and summer air-conditioning peaks."),
        (11.30, False, "04", CRIMSON, "CONTINUOUS LEARNING",       "Feedback from Field Crews",
         "Retrain automatically as workers verify confirmed thefts and false alarms so the model keeps getting smarter."),
    ]
    anim10 = []
    for cx, above, num, col, tag, ttl, desc in roadmap:
        stem_y = spine_y - 0.84 if above else spine_y + 0.34
        add_rect(s10, cx - 0.014, stem_y, 0.028, 0.50, fill=col)
        hub = add_badge_circle(s10, cx, spine_y, 0.70, num, fill=col, font_size=14)
        bx = max(0.55, min(cx - 1.48, SW - 3.50))
        bw = 2.95
        if above:
            t_tag = add_text(s10, bx, 1.92, bw, 0.20, tag, size=7.8, color=col, bold=True, font=FONT_MONO, align=PP_ALIGN.CENTER, char_spacing=40)
            t_ttl = add_text(s10, bx, 2.16, bw, 0.30, ttl, size=14.0, color=NAVY, bold=True, align=PP_ALIGN.CENTER)
            t_dsc = add_text(s10, bx, 2.52, bw, 0.76, desc, size=9.9, color=SLATE_700, align=PP_ALIGN.CENTER, line_spacing=1.24)
        else:
            t_tag = add_text(s10, bx, 5.06, bw, 0.20, tag, size=7.8, color=col, bold=True, font=FONT_MONO, align=PP_ALIGN.CENTER, char_spacing=40)
            t_ttl = add_text(s10, bx, 5.30, bw, 0.30, ttl, size=14.0, color=NAVY, bold=True, align=PP_ALIGN.CENTER)
            t_dsc = add_text(s10, bx, 5.66, bw, 0.76, desc, size=9.9, color=SLATE_700, align=PP_ALIGN.CENTER, line_spacing=1.24)
        anim10.extend([hub, t_tag, t_ttl, t_dsc])

    add_slide_transition(s10, "fade", "med")
    add_staggered_entrances(s10, anim10, base_delay=80, step_ms=110)
    set_notes(s10, "- Keep it forward-looking and simple:\n  1. Deep Learning (LSTM / 1D-CNN / Transformers) directly on raw daily curves.\n  2. Graph Neural Networks (GNNs) using real neighborhood transformer maps.\n  3. Fine-tune on real Sonelgaz data.\n  4. Learn continuously from worker inspection feedback.")

    # === SLIDE 11: DARK GRADIENT CLOSING ===
    s11 = prs.slides.add_slide(blank)
    set_gradient_bg(s11, DARK_TOP, DARK_BOT, angle=135)
    add_circle(s11, 8.65, -0.55, 6.60, fill=None, line=DARK_LINE, line_pt=1.5)
    c_mid = add_circle(s11, 9.65, 0.45, 4.60, fill=None, line=TEAL_L, line_pt=1.1)
    c_in = add_circle(s11, 10.65, 1.45, 2.60, fill=None, line=AMBER_L, line_pt=1.0)
    for sh, op in [(c_mid, 28000), (c_in, 26000)]:
        ln = sh._element.spPr.find(qn("a:ln"))
        if ln is not None:
            sf = ln.find(qn("a:solidFill"))
            if sf is not None and len(sf):
                etree.SubElement(sf[0], qn("a:alpha"), {"val": str(op)})

    ey11 = add_text(s11, 0.72, 1.18, 6.5, 0.24, "—  CONCLUSION  ·  QUESTIONS & DEMO", size=9.6, color=TEAL_L, bold=True, font=FONT_MONO, char_spacing=80)
    t11 = add_text(s11, 0.72, 1.56, 8.8, 1.65, "Thank You\nQuestions & Live Demo", size=50, color=WHITE, bold=True, line_spacing=1.08)
    s11_sub = add_text(s11, 0.72, 3.22, 8.2, 0.68, "Smart Meter Watchdog — helping electricity companies reduce\nfinancial loss and prevent outages, while protecting honest families.", size=15.0, color=SLATE_300, line_spacing=1.32)

    anim11 = [ey11, t11, s11_sub]
    for i, (val, lbl, col) in enumerate([("69%", "CAUGHT IN TOP-100", TEAL_L), ("3.3%", "VACATION FALSE ALARMS", WHITE), ("+165.8%", "100-VISIT NET ROI", AMBER_L)]):
        kx = 0.72 + i * 3.12
        add_rect(s11, kx, 4.24, 0.02, 0.88, fill=col)
        kv = add_text(s11, kx + 0.18, 4.18, 2.8, 0.56, val, size=34, color=col, bold=True, font=FONT_MONO)
        kl = add_text(s11, kx + 0.18, 4.82, 2.8, 0.26, lbl, size=8.4, color=SLATE_300, font=FONT_MONO, char_spacing=30)
        anim11.extend([kv, kl])

    gh_bg = add_rect(s11, 0.72, 5.56, 5.20, 0.50, fill=DARK_PANEL, line=TEAL_L, line_pt=1.0, radius=True, adj=0.35)
    gh_txt = add_text(s11, 0.94, 5.56, 4.8, 0.50, "github.com/habdeselam/smart-meter-theft-watchdog", size=11.0, color=TEAL_L, font=FONT_MONO, valign=MSO_ANCHOR.MIDDLE)
    cta_bg = add_rect(s11, 6.14, 5.56, 3.05, 0.50, fill=AMBER_L, radius=True, adj=0.35)
    cta_txt = add_text(s11, 6.14, 5.56, 3.05, 0.50, "→  Live Demo & Q&A", size=12.5, color=DARK_TOP, bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
    anim11.extend([gh_bg, gh_txt, cta_bg, cta_txt])

    add_rect(s11, 0.72, 6.52, 11.89, 0.012, fill=DARK_LINE)
    add_text(s11, 0.72, 6.72, 7.6, 0.28, "Hathout Abdeslam   ·   Nefsi Abdelouahab   ·   Kebouchi Imad", size=12.5, color=WHITE, bold=True)
    add_text(s11, 8.60, 6.74, 4.01, 0.26, "ESI-SBA  ·  Supervisor: Dr. N. DIF  ·  2026–2027", size=10.6, color=SLATE_300, align=PP_ALIGN.RIGHT)
    add_slide_transition(s11, "fade", "med")
    add_staggered_entrances(s11, anim11, base_delay=100, step_ms=140, dur_ms=480)
    set_notes(s11, "- Thank Dr. N. DIF and the audience.\n- Open the web app live and invite questions!")

    candidates = [
        OUT_PATH,
        OUT_PATH.with_name("Smart_Meter_Watchdog_Final_Defense_v2.pptx"),
        OUT_PATH.with_name("Smart_Meter_Watchdog_Final_Defense_v3.pptx"),
        OUT_PATH.with_name("Smart_Meter_Watchdog_Final_Defense_v4.pptx"),
    ]
    save_path = None
    for cand in candidates:
        try:
            prs.save(str(cand))
            save_path = cand
            break
        except PermissionError:
            print(f"File locked, skipping: {cand.name}")
    if save_path is None:
        raise PermissionError("All candidate PPTX filenames are locked.")
    print(f"Saved simple 11-slide deck: {save_path} ({save_path.stat().st_size:,} bytes, {len(prs.slides)} slides)")


if __name__ == "__main__":
    build_deck()
