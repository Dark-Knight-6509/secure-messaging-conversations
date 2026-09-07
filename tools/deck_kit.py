"""
Slide primitives for the Conversations security deck.

Everything here is layout plumbing: a palette, a grid, and helpers that
place text, rules, chips, tables, code blocks and screenshots on a blank
16:9 canvas. build_deck.py holds the content.
"""
import os

from PIL import Image
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

# --------------------------------------------------------------------- palette
INK     = RGBColor(0x17, 0x1A, 0x1F)   # headings
BODY    = RGBColor(0x41, 0x48, 0x52)   # paragraph text
MUTED   = RGBColor(0x7A, 0x82, 0x90)   # captions, labels
ACCENT  = RGBColor(0xA8, 0x47, 0x1C)   # rust - section marks, emphasis
PASS    = RGBColor(0x2E, 0x6F, 0x4E)   # verified
WARN    = RGBColor(0xB5, 0x82, 0x2A)   # partial
FAIL    = RGBColor(0xA3, 0x33, 0x26)   # not met / high severity
RULE    = RGBColor(0xE2, 0xDE, 0xD6)   # hairlines
PAPER   = RGBColor(0xFB, 0xFA, 0xF7)   # slide background
PANEL   = RGBColor(0xF3, 0xF1, 0xEC)   # evidence panel fill
CODEBG  = RGBColor(0x1C, 0x20, 0x26)   # terminal block
CODEFG  = RGBColor(0xD8, 0xD4, 0xCC)
CODEHI  = RGBColor(0xE8, 0xA5, 0x4A)

SANS = "Segoe UI"
MONO = "Consolas"

# ------------------------------------------------------------------------ grid
SW, SH   = 13.333, 7.5      # slide size, inches
ML, MR   = 0.75, 0.75       # margins
MT       = 0.52
CONTENT_W = SW - ML - MR    # 11.833
FOOT_Y   = 6.98

SEV_COLOR = {"high": FAIL, "medium": WARN, "low": MUTED, "info": MUTED,
             "warning": WARN, "secure": PASS,
             "verified": PASS, "partial": WARN, "not met": FAIL,
             "server only": WARN, "pass": PASS, "fail": FAIL}


def new_slide(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    bg = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0,
                            Inches(SW), Inches(SH))
    bg.fill.solid(); bg.fill.fore_color.rgb = PAPER
    bg.line.fill.background(); bg.shadow.inherit = False
    return s


def text(slide, txt, x, y, w, h, size=14, color=BODY, bold=False,
         font=SANS, align=PP_ALIGN.LEFT, italic=False, spacing=1.18,
         anchor=MSO_ANCHOR.TOP, space_after=0):
    """A single-paragraph text box. Returns the shape."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    p = tf.paragraphs[0]
    p.alignment = align
    p.line_spacing = spacing
    p.space_after = Pt(space_after)
    r = p.add_run(); r.text = txt
    f = r.font
    f.name = font; f.size = Pt(size); f.bold = bold; f.italic = italic
    f.color.rgb = color
    return tb


def para(slide, lines, x, y, w, h, size=13, color=BODY, font=SANS,
         spacing=1.30, space_after=7, bullet=False):
    """Multi-paragraph block. `lines` may hold (text, color, bold) tuples."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for i, item in enumerate(lines):
        if isinstance(item, tuple):
            txt, col, bold = (list(item) + [color, False])[:3]
        else:
            txt, col, bold = item, color, False
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.line_spacing = spacing
        p.space_after = Pt(space_after)
        r = p.add_run()
        r.text = ("•  " + txt) if bullet else txt
        f = r.font
        f.name = font; f.size = Pt(size); f.bold = bold; f.color.rgb = col
    return tb


def rule(slide, x, y, w, color=RULE, weight=0.9):
    ln = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y),
                                Inches(w), Pt(weight))
    ln.fill.solid(); ln.fill.fore_color.rgb = color
    ln.line.fill.background(); ln.shadow.inherit = False
    return ln


def panel(slide, x, y, w, h, fill=PANEL, line=None):
    sh = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x),
                                Inches(y), Inches(w), Inches(h))
    sh.fill.solid(); sh.fill.fore_color.rgb = fill
    sh.adjustments[0] = 0.025
    if line:
        sh.line.color.rgb = line; sh.line.width = Pt(0.9)
    else:
        sh.line.fill.background()
    sh.shadow.inherit = False
    return sh


def chip(slide, label, x, y, color, w=1.02, h=0.245, size=8.5):
    sh = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x),
                                Inches(y), Inches(w), Inches(h))
    sh.fill.solid(); sh.fill.fore_color.rgb = color
    sh.line.fill.background(); sh.shadow.inherit = False
    sh.adjustments[0] = 0.30
    tf = sh.text_frame
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    r = p.add_run(); r.text = label.upper()
    r.font.name = SANS; r.font.size = Pt(size); r.font.bold = True
    r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    return sh


def header(slide, kicker, title, sub=None):
    """Standard slide head: kicker rule, eyebrow, title, optional standfirst."""
    if kicker:
        text(slide, kicker.upper(), ML, MT, CONTENT_W, 0.24,
             size=9.5, color=ACCENT, bold=True)
    text(slide, title, ML, MT + (0.28 if kicker else 0), CONTENT_W, 0.55,
         size=23, color=INK, bold=True, spacing=1.0)
    y = MT + (0.28 if kicker else 0) + 0.47
    if sub:
        text(slide, sub, ML, y, CONTENT_W - 0.4, 0.5, size=12,
             color=MUTED, spacing=1.26)
        y += 0.27 + 0.185 * (len(sub) // 118)
    rule(slide, ML, y + 0.08, CONTENT_W)
    return y + 0.29


def footer(slide, left, right):
    text(slide, left, ML, FOOT_Y, 8.0, 0.24, size=8.5, color=MUTED)
    text(slide, right, SW - MR - 4.0, FOOT_Y, 4.0, 0.24, size=8.5,
         color=MUTED, align=PP_ALIGN.RIGHT)


# A line of monospace text occupies roughly font_size * 1.2 (the font's own
# line box) * the paragraph line-spacing multiple. Used to shrink a code
# block to fit its panel rather than letting the text spill out the bottom.
_LINE_FACTOR = 1.2 * 1.22 / 72.0
_PAD = 0.24


def code(slide, lines, x, y, w, h, size=9.0, highlight=None):
    """Terminal-style evidence block. `highlight` = substrings to amber.

    The font shrinks if the requested size would overflow the panel, so the
    box height stays the single source of truth for the layout.
    """
    highlight = highlight or []
    if lines:
        fits = (h - _PAD) / (len(lines) * _LINE_FACTOR)
        size = min(size, fits)
    bx = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x),
                                Inches(y), Inches(w), Inches(h))
    bx.fill.solid(); bx.fill.fore_color.rgb = CODEBG
    bx.line.fill.background(); bx.shadow.inherit = False
    bx.adjustments[0] = 0.02

    tb = slide.shapes.add_textbox(Inches(x + 0.16), Inches(y + 0.12),
                                  Inches(w - 0.32), Inches(h - 0.24))
    tf = tb.text_frame
    tf.word_wrap = False
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.line_spacing = 1.22
        p.space_after = Pt(0)
        r = p.add_run(); r.text = line
        r.font.name = MONO; r.font.size = Pt(size)
        r.font.color.rgb = CODEHI if any(h in line for h in highlight) else CODEFG
    return bx


def table(slide, rows, x, y, w, col_w, size=10.5, head=True,
          row_h=0.30, sev_col=None, head_h=None):
    """Lightweight table drawn as text — real pptx tables fight the theme.

    head_h lets a tall-rowed table keep a compact header, which otherwise
    leaves an odd gap under the column labels.
    """
    cur_y = y
    for ri, row in enumerate(rows):
        cx = x
        is_head = head and ri == 0
        if is_head:
            rule(slide, x, cur_y - 0.06, w, color=RULE)
        for ci, cell in enumerate(row):
            cw = col_w[ci]
            col = MUTED if is_head else BODY
            bold = is_head
            sz = size - 1.5 if is_head else size
            val = str(cell)
            if sev_col is not None and ci == sev_col and not is_head:
                col = SEV_COLOR.get(val.strip().lower(), BODY)
                bold = True
            text(slide, val, cx, cur_y, cw, row_h, size=sz, color=col,
                 bold=bold, spacing=1.05)
            cx += cw
        cur_y += (head_h if (is_head and head_h) else row_h)
        if is_head:
            rule(slide, x, cur_y - 0.055, w, color=RULE)
    return cur_y


def image(slide, path, x, y, max_w, max_h, caption=None, cap_size=8.5,
          border=True, center_in_box=True):
    """Place an image scaled to fit inside (max_w, max_h), preserving ratio."""
    if not os.path.exists(path):
        panel(slide, x, y, max_w, max_h, fill=PANEL)
        text(slide, "[missing: %s]" % os.path.basename(path), x + 0.1,
             y + max_h / 2, max_w - 0.2, 0.3, size=9, color=FAIL,
             align=PP_ALIGN.CENTER)
        return y + max_h

    with Image.open(path) as im:
        iw, ih = im.size
    scale = min(max_w / iw, max_h / ih)
    w, h = iw * scale, ih * scale
    px = x + (max_w - w) / 2 if center_in_box else x
    py = y + (max_h - h) / 2 if center_in_box else y

    if border:
        bd = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(px - 0.022),
                                    Inches(py - 0.022), Inches(w + 0.044),
                                    Inches(h + 0.044))
        bd.fill.solid(); bd.fill.fore_color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        bd.line.color.rgb = RULE; bd.line.width = Pt(0.9)
        bd.shadow.inherit = False

    slide.shapes.add_picture(path, Inches(px), Inches(py),
                             Inches(w), Inches(h))
    if caption:
        text(slide, caption, x, py + h + 0.09, max_w, 0.42, size=cap_size,
             color=MUTED, align=PP_ALIGN.CENTER, spacing=1.20)
    return py + h


def notes(slide, txt):
    slide.notes_slide.notes_text_frame.text = txt
