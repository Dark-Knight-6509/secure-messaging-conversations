"""
Report slide content that runs past the footer line or off the canvas.

python-pptx knows each shape's declared box, which is what the layout code
controls. Text can still wrap beyond its box, so this catches geometry
errors rather than every possible overset line - but geometry is where the
layout bugs are.
"""
from pptx import Presentation
from pptx.util import Emu

DECK = r"D:\SecureMessagingProject\docs\Secure-Messaging-Conversations.pptx"
FOOTER_TOP = 6.98      # inches - footer text sits here
CANVAS = 7.5

prs = Presentation(DECK)
EMU_IN = 914400.0

bad = 0
for i, slide in enumerate(prs.slides, 1):
    worst = 0.0
    worst_kind = ""
    for sh in slide.shapes:
        if sh.top is None or sh.height is None:
            continue
        top = sh.top / EMU_IN
        bottom = top + sh.height / EMU_IN
        # the full-bleed background rect and the footer text are expected
        if abs(top) < 0.01 and sh.height / EMU_IN >= CANVAS - 0.01:
            continue
        if top >= FOOTER_TOP - 0.02 and sh.height / EMU_IN < 0.4:
            continue
        if bottom > worst:
            worst = bottom
            worst_kind = sh.shape_type
    flag = ""
    if worst > CANVAS:
        flag = "  <== OFF CANVAS"
    elif worst > FOOTER_TOP:
        flag = "  <== over footer"
    if flag:
        bad += 1
    print("slide %02d   lowest content bottom = %.2f in%s" % (i, worst, flag))

print("\n%d slide(s) need attention (limit %.2f in)" % (bad, FOOTER_TOP))
