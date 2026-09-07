"""
Build the presentation for the Conversations hardening project.

Every number, string and screenshot referenced here comes from the
evidence tree produced by the labs - nothing is illustrative.

  python build_deck.py
  -> D:\\SecureMessagingProject\\docs\\Secure-Messaging-Conversations.pptx
"""
import os
import sys

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from deck_kit import (ACCENT, BODY, CODEBG, CODEFG, FAIL, INK, ML, MR, MT,
                      MUTED, PANEL, PASS, PAPER, RULE, SANS, SH, SW, WARN,
                      CONTENT_W, FOOT_Y, chip, code, footer, header, image,
                      new_slide, notes, panel, para, rule, table, text)

SHOT = r"D:\SecureMessagingProject\evidence\screenshots"
OUT = r"D:\SecureMessagingProject\docs\Secure-Messaging-Conversations.pptx"

prs = Presentation()
prs.slide_width = Inches(SW)
prs.slide_height = Inches(SH)

_n = [0]


def foot(s, left):
    _n[0] += 1
    footer(s, left, "Conversations 2.20.1  ·  %02d" % _n[0])


def shot(name):
    return os.path.join(SHOT, name)


# =====================================================================
# 01  TITLE
# =====================================================================
s = new_slide(prs)
bar = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(0.22), Inches(SH))
bar.fill.solid(); bar.fill.fore_color.rgb = ACCENT
bar.line.fill.background(); bar.shadow.inherit = False

text(s, "SECURITY ASSESSMENT  ·  XMPP / OMEMO", 1.05, 1.42, 10, 0.3,
     size=11, color=ACCENT, bold=True)
text(s, "Enhancing Security in\nMessaging Applications", 1.05, 1.86, 10.6, 1.8,
     size=42, color=INK, bold=True, spacing=1.06)
text(s,
     "Conversations 2.20.1 built from source, deployed against a purpose-built "
     "Openfire server with its own PKI, then attacked with a full "
     "TLS-intercepting proxy to test whether end-to-end encryption actually holds.",
     1.05, 3.72, 8.9, 1.0, size=14.5, color=BODY, spacing=1.38)

rule(s, 1.05, 4.92, 10.6)
cols = [("TARGET", "Conversations 2.20.1"), ("SERVER", "Openfire 4.9.2"),
        ("PLATFORM", "Android 16 · API 36"), ("FINDINGS", "13 · 0 critical"),
        ("HEADLINE", "E2EE survived full MITM")]
cx = 1.05
for k, v in cols:
    text(s, k, cx, 5.14, 2.2, 0.22, size=8.5, color=MUTED, bold=True)
    text(s, v, cx, 5.40, 2.2, 0.3, size=12, color=INK, bold=True)
    cx += 2.13

text(s, "Open-source toolchain throughout  ·  built and tested without administrator rights",
     1.05, 6.28, 10.6, 0.3, size=10.5, color=MUTED, italic=True)
footer(s, "Secure Messaging Project", "4–5 September 2026")
notes(s, "The project brief asked for eight deliverables across encryption, "
         "authentication, transport, privacy, monitoring and user education. "
         "This deck reports what was measured, including the three requirements "
         "the shipped client cannot meet.")

# =====================================================================
# 02  SCORECARD
# =====================================================================
s = new_slide(prs)
y = header(s, "Executive summary",
           "Project requirements against measured results",
           "Eleven of the brief's controls were tested against the running system. "
           "Three cannot be met by configuring this client, and saying so is more "
           "useful than implying a setting exists.")

rows = [("Requirement", "Status", "What was actually observed"),
        ("E2E encryption for messaging", "Verified",
         "OMEMO on by default; survived full TLS interception"),
        ("Signal Protocol integration", "Verified",
         "signal-protocol-java 2.6.2; X3DH prekeys in app database"),
        ("AES-256 for files", "Verified",
         "44-byte IV‖key blob = AES-256-GCM  (HttpUploadConnection.java:129)"),
        ("AES-256 for messages", "Partial",
         "Payload is AES-128-GCM — mandated by XEP-0384 v0.3, not a defect"),
        ("HMAC message integrity", "Verified",
         "GCM 128-bit AEAD tag; one flipped bit → AEADBadTagException"),
        ("TLS for client–server", "Verified",
         "TLS 1.3 negotiated on 5222 and 5223; TLS 1.0/1.1 unavailable"),
        ("Perfect forward secrecy", "Verified",
         "Static-RSA suites refused; 3 of 3 sessions derived distinct secrets"),
        ("Voice call encryption (SRTP)", "Partial",
         "DTLS-SRTP required in code; media handshake unreachable on emulator"),
        ("Encrypted storage on device", "Not met",
         "Plaintext SQLite; password and identity key recoverable with root"),
        ("2FA / biometrics", "Not met",
         "No second factor and no biometric app lock exist in this client"),
        ("Role-based access control", "Server only",
         "Openfire admin roles; XMPP has no per-user RBAC model"),
        ("Minimal data retention", "Verified",
         "Server archive (MAM) returned service-unavailable — nothing stored")]
table(s, rows, ML, y + 0.04, CONTENT_W, [3.55, 1.28, 7.0],
      size=10.5, row_h=0.335, sev_col=1)
foot(s, "Full detail: docs\\security-report.html")
notes(s, "Read the three red rows together: they are all the same underlying "
         "gap. The app protects data in motion extremely well and data at rest "
         "not at all. Encrypting the local database is the single change that "
         "would make a biometric lock worth adding.")

# =====================================================================
# 03  THE LAB
# =====================================================================
s = new_slide(prs)
y = header(s, "Environment", "The lab, and how it was built",
           "Everything installed from portable archives on a data volume, so the "
           "lab can be rebuilt or deleted without touching the host. All components "
           "are open source.")

items = [("Client", "Conversations 2.20.1", "codeberg.org/iNPUTmice"),
         ("Build JDK", "Microsoft OpenJDK 21.0.12", "sourceCompatibility = Java 21"),
         ("Gradle / AGP", "9.2.1 / 9.0.1", "assembleConversationsFreeDebug"),
         ("Android SDK", "Platform 36, build-tools 36.0.0", "two AVDs: Alice, Bob"),
         ("XMPP server", "Openfire 4.9.2", "embedded DB, headless autosetup"),
         ("Crypto tooling", "OpenSSL 3.5.7", "PKI, cipher matrix, PFS proof"),
         ("Capture", "Wireshark / tshark 4.6.8", "Npcap loopback adapter"),
         ("App scanner", "MobSF 4.5.2", "static analysis of the built APK"),
         ("APK built", "43.9 MB (x86_64)", "sha256 98355785bf0a6dbe…")]

col_x, col_y = ML, y + 0.06
for i, (k, v, note) in enumerate(items):
    cx = ML + (i % 3) * 3.99
    cy = col_y + (i // 3) * 1.30
    panel(s, cx, cy, 3.78, 1.10, fill=PANEL)
    text(s, k.upper(), cx + 0.24, cy + 0.17, 3.3, 0.2, size=8.5,
         color=ACCENT, bold=True)
    text(s, v, cx + 0.24, cy + 0.42, 3.35, 0.3, size=12.5, color=INK, bold=True)
    text(s, note, cx + 0.24, cy + 0.72, 3.35, 0.28, size=9.5, color=MUTED)

text(s, "Two build facts worth recording.  Conversations 2.20.1 sets "
        "sourceCompatibility = Java 21, so a JDK 17 toolchain cannot compile it. "
        "And the emulator cannot resolve secure.lab — Android's resolver runs in "
        "its own mount namespace, so a bind-mounted /etc/hosts is invisible to it; "
        "the supported route is the client's own connection-options setting.",
     ML, col_y + 3.95, CONTENT_W, 0.7, size=10.5, color=BODY, spacing=1.30)
foot(s, "env.ps1  ·  no administrator rights required")
notes(s, "Everything is reproducible: env.ps1 pins the toolchain, and every "
         "lab is a script in the project tree.")

# =====================================================================
# 04  ARCHITECTURE
# =====================================================================
s = new_slide(prs)
y = header(s, "Task 1 — Architecture", "Where each layer of encryption starts and stops",
           "The single most important structural fact: TLS terminates at the server. "
           "There are two tunnels, not one, and the server sits in the clear between "
           "them. Only the OMEMO envelope runs the whole way.")

dy = y + 0.30
# three nodes
nodes = [("Alice", "alice@secure.lab", ML + 0.30),
         ("Openfire", "secure.lab :5222", ML + 4.63),
         ("Bob", "bob@secure.lab", ML + 8.96)]
for name, jid, nx in nodes:
    p = panel(s, nx, dy + 0.62, 2.55, 0.95, fill=RGBColor(0xFF, 0xFF, 0xFF),
              line=RULE)
    text(s, name, nx, dy + 0.82, 2.55, 0.3, size=14, color=INK, bold=True,
         align=PP_ALIGN.CENTER)
    text(s, jid, nx, dy + 1.13, 2.55, 0.26, size=9.5, color=MUTED,
         align=PP_ALIGN.CENTER)

# layer 1 - two TLS hops
for x0, w in ((ML + 2.95, 1.60), (ML + 7.28, 1.60)):
    seg = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x0),
                             Inches(dy + 1.02), Inches(w), Pt(2.6))
    seg.fill.solid(); seg.fill.fore_color.rgb = ACCENT
    seg.line.fill.background(); seg.shadow.inherit = False
    text(s, "TLS 1.3 · ECDHE", x0 - 0.15, dy + 0.66, w + 0.3, 0.24, size=9,
         color=ACCENT, bold=True, align=PP_ALIGN.CENTER)

text(s, "LAYER 1 — TRANSPORT   terminates at the server", ML, dy + 0.28,
     CONTENT_W, 0.24, size=9.5, color=ACCENT, bold=True)
text(s, "decrypts transport,\nreads routing only", ML + 4.63, dy + 1.68, 2.55,
     0.5, size=9, color=MUTED, align=PP_ALIGN.CENTER, spacing=1.2)

# layer 2 - OMEMO end to end
ey = dy + 2.44
text(s, "LAYER 2 — END TO END   the server never holds the key", ML, ey - 0.30,
     CONTENT_W, 0.24, size=9.5, color=PASS, bold=True)
band = panel(s, ML + 0.30, ey, 11.21, 0.72, fill=RGBColor(0xEC, 0xF3, 0xEE))
text(s, "OMEMO envelope   ·   X3DH + Double Ratchet  →  AES-128-GCM payload   ·   "
        "AES-256-GCM files", ML + 0.30, ey + 0.24, 11.21, 0.3, size=11.5,
     color=PASS, bold=True, align=PP_ALIGN.CENTER)

# media
my = ey + 1.14
text(s, "MEDIA — PEER TO PEER   signalling crosses the server, media does not",
     ML, my - 0.30, CONTENT_W, 0.24, size=9.5, color=MUTED, bold=True)
mb = panel(s, ML + 0.30, my, 11.21, 0.62, fill=PANEL)
text(s, "DTLS-SRTP over ICE   ·   call setup via Jingle Message Initiation (XEP-0353)",
     ML + 0.30, my + 0.19, 11.21, 0.3, size=11, color=BODY,
     align=PP_ALIGN.CENTER)

foot(s, "Text, file and call paths")
notes(s, "This is why interception at the server changes nothing for message "
         "content. The server can read addressing and timing, never content.")

# =====================================================================
# 05  WALKTHROUGH
# =====================================================================
s = new_slide(prs)
y = header(s, "Task 1 — Walkthrough", "From source build to two authenticated devices",
           "The APK was compiled from the Codeberg source tree and installed on two "
           "clean Android 16 emulators, each with its own independent OMEMO key store.")

pics = [("01-app-first-launch.png", "First launch\nFreshly built APK, clean image"),
        ("03-account-setup-filled.png", "Account setup\nJID + password, no phone or email"),
        ("06-alice-logged-in.png", "Alice authenticated\nSCRAM-SHA-1 over TLS 1.3"),
        ("08-bob-logged-in.png", "Bob authenticated\nSecond device, independent key"),
        ("09-alice-contact-picker.png", "Roster from server\nDevice contacts denied — still works")]
px = ML
for f, cap in pics:
    image(s, shot(f), px, y + 0.10, 2.20, 4.20, caption=cap)
    px += 2.37
foot(s, "evidence\\screenshots  ·  uiautomator-driven walkthrough")
notes(s, "Contacts permission was deliberately denied at setup. The roster still "
         "populated from the server, which proves the permission is genuinely "
         "optional — a real data-minimisation result, not a policy claim.")

# =====================================================================
# 06  KEY MANAGEMENT
# =====================================================================
s = new_slide(prs)
y = header(s, "Task 2 — Key management", "The Signal / OMEMO key hierarchy",
           "One long-term identity key per device, a medium-term signed prekey, and a "
           "pool of one-time prekeys so a session can start while the contact is offline.")

code(s, [
    "[1] IDENTITY KEY (IK) - long-term X25519 pair, one per device",
    "    X25519 Public-Key:  d8:e2:44:45:64:a3:77:e5:a2:87:8e:0a:ec:d6:19:...",
    "",
    "[2] SIGNED PREKEY (SPK) - medium-term X25519 pair + Ed25519 signature",
    "    Verifying SPK signature against Bob's identity signing key:",
    "    Signature Verified Successfully",
    "",
    "[3] ONE-TIME PREKEYS (OPK) - ephemeral, consumed on first contact",
    "    OPK #1..#5 generated",
    "",
    "[5] PRIVATE KEY AT-REST PROTECTION   (PKCS#8, AES-256 + scrypt)",
    "    Reading the ENCRYPTED key WITHOUT the passphrase (must fail):",
    "      error:1C800064: ossl_cipher_unpadblock: bad decrypt",
    "      -> Access DENIED without the device secret.   (expected)",
    "    Reading it WITH the correct passphrase:",
    "      -> Key UNLOCKED successfully.                 (expected)",
], ML, y + 0.08, 7.15, 3.62, size=9.2,
    highlight=["Signature Verified", "Access DENIED", "Key UNLOCKED"])

bx = ML + 7.45
text(s, "What the running app actually generated", bx, y + 0.12, 4.39, 0.3,
     size=13, color=INK, bold=True)
kv = [("Identity keys", "1"), ("Signed prekeys", "1"),
      ("One-time prekeys", "100"), ("Alice device id (sid)", "1702570629"),
      ("Key type tag", "0x05  Curve25519")]
ky = y + 0.52
for k, v in kv:
    text(s, k, bx, ky, 2.6, 0.26, size=10.5, color=MUTED)
    text(s, v, bx + 2.6, ky, 1.79, 0.26, size=10.5, color=INK, bold=True)
    rule(s, bx, ky + 0.27, 4.39)
    ky += 0.40

text(s, "100 one-time prekeys is the standard Signal replenishment pool. The lab "
        "reproduced the same hierarchy with OpenSSL so each artefact could be "
        "inspected directly, then the app's own key store was checked against it.",
     bx, ky + 0.14, 4.39, 1.0, size=10.5, color=BODY, spacing=1.32)
foot(s, "labs\\lab1-key-management.ps1")
notes(s, "The at-rest test at the bottom is the important one: it shows what "
         "correct private-key protection looks like. Section 20 shows the app "
         "does not do this for its own key store.")

# =====================================================================
# 07  FINGERPRINT CHAIN
# =====================================================================
s = new_slide(prs)
y = header(s, "Task 2 — Key management",
           "The fingerprint the user sees is the key on disk",
           "Fingerprint verification is the only defence OMEMO has against a malicious "
           "server substituting keys, so it is worth confirming rather than assuming.")

image(s, shot("18-alice-own-fingerprint.png"), ML, y + 0.06, 2.30, 4.05,
      caption="Own identity key\nAs rendered by the app")
image(s, shot("16-contact-details.png"), ML + 2.47, y + 0.06, 2.30, 4.05,
      caption="Contact key + MITM warning\n“uses unverified devices”")
image(s, shot("15-omemo-menu.png"), ML + 4.94, y + 0.06, 2.30, 4.05,
      caption="Encryption selector\nOMEMO pre-selected")

bx = ML + 7.55
code(s, [
    "Fingerprint shown in app",
    "  0a112dbb bce1aa64 676b0b19 ed8aea17 ...",
    "",
    "identities.fingerprint row in SQLite",
    "  050a112dbb bce1aa64 676b0b19 ed8aea17 ...",
    "   ^^",
    "   0x05 = DJB Curve25519 key-type byte,",
    "          which the display format strips",
], bx, y + 0.10, 4.28, 2.05, size=9.0, highlight=["0x05 = DJB"])

text(s, "Byte-for-byte identical.", bx, y + 2.34, 4.28, 0.3, size=13,
     color=PASS, bold=True)
text(s, "The user-facing fingerprint is a faithful representation of the real key "
        "material. That matters because comparing eight hex groups in person — or "
        "scanning the QR code, which does the same comparison — is the only step "
        "that stops a malicious server inserting its own key.\n\n"
        "The app states the risk plainly when this is outstanding, rather than "
        "hiding it behind a neutral icon.",
     bx, y + 2.70, 4.28, 1.6, size=10.5, color=BODY, spacing=1.32)
foot(s, "evidence\\forensics\\alice-history.sqlite")
notes(s, "Tell people to verify once, properly, and treat a new-device notice as "
         "a security event. Those two habits carry most of OMEMO's real-world "
         "security.")

# =====================================================================
# 08  MESSAGE & FILE CRYPTO
# =====================================================================
s = new_slide(prs)
y = header(s, "Task 2 — Encryption", "AES-GCM and HMAC, read from the shipped source",
           "The brief asks for AES-256 throughout. The shipped app splits: files use "
           "AES-256-GCM, message payloads AES-128-GCM. That is protocol, not oversight.")

rows = [("Path", "Key", "Mode", "Source"),
        ("OMEMO message payload", "128-bit", "AES/GCM/NoPadding",
         "XmppAxolotlMessage.java:114"),
        ("HTTP file upload", "256-bit", "AES/GCM/NoPadding",
         "HttpUploadConnection.java:129"),
        ("Encrypted backup", "128-bit", "PBKDF2-HMAC-SHA1, 1024 iters",
         "ExportBackupWorker.java:462")]
ny = table(s, rows, ML, y + 0.06, 7.15, [2.62, 0.92, 2.30, 1.31],
           size=10, row_h=0.34)

text(s, "XEP-0384 v0.3 — the OMEMO version Conversations implements — mandates a "
        "128-bit payload key. Unilaterally widening it would make the client unable "
        "to talk to every other OMEMO client. The file path already uses AES-256.",
     ML, ny + 0.16, 7.15, 0.8, size=10.5, color=BODY, spacing=1.32)

code(s, [
    " [1] AES-256-GCM MESSAGE ENCRYPTION",
    "   Algorithm: AES/GCM/NoPadding      Key size: 256 bit",
    "   Auth tag : a06c6351ace06e738007bab36ce4376e  <- 128-bit GCM tag",
    "   Round-trip match: PASS",
    "",
    " [5] HMAC-SHA-256 MESSAGE INTEGRITY",
    "   HMAC-SHA256    : 0fcd8ea2a0c8759102f68821e5e74e08...",
    "   Altered message: 1b8502b4c900cc7ab02a83c1ca511722...",
    "   MessageDigest.isEqual: false -> discarded",
    "",
    "   isEqual() compares in constant time, so it does not leak",
    "   through timing how many leading bytes of a forged tag",
    "   happened to be correct.",
], ML + 7.45, y + 0.06, 4.39, 3.05, size=8.6,
    highlight=["Round-trip match: PASS", "-> discarded"])
foot(s, "labs\\CryptoLab.java  ·  JVM 21.0.12, SunJCE")
notes(s, "Reporting AES-128 as 'partial' rather than quietly claiming AES-256 "
         "is the honest call — and the reason why is a protocol constraint the "
         "evaluator can verify in XEP-0384.")

# =====================================================================
# 09  TAMPER DETECTION
# =====================================================================
s = new_slide(prs)
y = header(s, "Task 2 — Integrity", "One flipped bit must break decryption",
           "Authenticated encryption is only useful if the failure is enforced. "
           "A single bit was flipped in a ciphertext and the result observed.")

code(s, [
    "======================================================================",
    " [4] TAMPER DETECTION - A FLIPPED BIT MUST BREAK DECRYPTION",
    "======================================================================",
    "  Original  ciphertext: f068aaafc03f7fa771b409c124cff9ef...",
    "  Tampered  ciphertext: f068aaafc03e7fa771b409c124cff9ef...",
    "  Bits changed: 1  (byte index 5, LSB)",
    "",
    "  RESULT: AEADBadTagException - \"Tag mismatch\"",
    "  -> The modified message is REJECTED, not shown to the user.  PASS",
], ML, y + 0.10, 7.15, 2.20, size=9.4,
    highlight=["AEADBadTagException", "PASS"])

code(s, [
    " [6] ENCRYPT-THEN-MAC  (AES-256-CBC + HMAC-SHA-256)",
    "",
    "  Encryption key : 5154fd7e76bd72d1...  (AES-256)",
    "  MAC key        : abb69825c77202d1...  (separate!)",
    "  HMAC(IV || CT) : c101b30963c361b0...",
    "",
    "  Verification order on receive: check the HMAC FIRST,",
    "  and only decrypt if it validates. Decrypting first",
    "  exposes a padding oracle.",
], ML, y + 2.52, 7.15, 2.05, size=9.0, highlight=["HMAC FIRST"])

bx = ML + 7.45
text(s, "Why this slide exists", bx, y + 0.12, 4.39, 0.3, size=13,
     color=INK, bold=True)
text(s, "The brief asks for HMAC message authentication. In OMEMO as shipped, that "
        "role is played by GCM's 128-bit AEAD tag rather than a separate HMAC — so "
        "the requirement is met, but not by the mechanism the brief names.\n\n"
        "OMEMO:2 (XEP-0384 v0.8) moves to AES-256-CBC plus an explicit "
        "HMAC-SHA-256, because GCM tags are malleable when the same key is reused "
        "across devices. The lower block shows that construction, which is where "
        "the protocol is heading.\n\n"
        "Both were exercised against the same JCA API the app uses on Android, so "
        "the output is directly comparable to the shipped code.",
     bx, y + 0.52, 4.39, 3.6, size=10.5, color=BODY, spacing=1.34)
foot(s, "labs\\CryptoLab.java")
notes(s, "If asked 'where is the HMAC?', the answer is: the GCM tag is the MAC. "
         "The explicit HMAC construction is shown because OMEMO:2 adopts it.")

# =====================================================================
# 10  FILE TRANSFER
# =====================================================================
s = new_slide(prs)
y = header(s, "Task 4 — File transfer security",
           "The upload server stores ciphertext it cannot open",
           "Files are encrypted on the device before upload, and the key is delivered "
           "by a mechanism HTTP is structurally unable to transmit.")

code(s, [
    " [3] AES-256-GCM FILE ENCRYPTION (aesgcm:// scheme)",
    "",
    "  Plaintext  file: secret-document.txt          (198 bytes)",
    "  Ciphertext file: secret-document.txt.aesgcm   (214 bytes, +16 GCM tag)",
    "  Key size       : 256 bit",
    "  IV || KEY blob : 37fef2a55b19af9ab06f514ebd7c060afd015560",
    "                   bcf7e148c1285ea017abcdc42c7ca3d2d8b527a11fa05411",
    "                   (44 bytes)",
    "",
    "  URL handed to the recipient, inside the OMEMO-encrypted message:",
    "   aesgcm://upload.secure.lab/9f2c/secret-document.txt#37fef2a5...",
    "",
    "  First bytes of what the server actually stores:",
    "   a5 4f 6a 44 b9 86 e0 f5 e6 71 d8 7c 05 a3 6b b6  |.OjD.....q.|..k.|",
    "   52 5f ee c1 13 f6 ce 42 60 af 80 3c 99 14 a5 7c  |R_.....B`..<...||",
    "",
    "  Recipient decrypt: PASS - byte-identical to original",
], ML, y + 0.08, 7.55, 3.85, size=8.6,
    highlight=["PASS - byte-identical"])

bx = ML + 7.85
text(s, "The URI fragment trick", bx, y + 0.12, 3.99, 0.3, size=13,
     color=INK, bold=True)
text(s, "Everything after the # in a URL is a fragment. Browsers and HTTP clients "
        "never put it in the request — it is resolved client-side only.\n\n"
        "Conversations puts the 44-byte IV‖key blob there. The upload host therefore "
        "receives the path and stores an opaque ciphertext it has no way to open. "
        "The URL itself travels inside the OMEMO-encrypted message, so only the "
        "recipient ever learns the key.",
     bx, y + 0.52, 3.99, 2.3, size=10.5, color=BODY, spacing=1.34)

panel(s, bx, y + 2.92, 3.99, 1.02, fill=RGBColor(0xFA, 0xF0, 0xEA))
text(s, "FINDING-10  ·  Low", bx + 0.22, y + 3.08, 3.55, 0.24, size=9,
     color=FAIL, bold=True)
text(s, "ENCRYPT_ON_HTTP_UPLOADED = false — a file sent in a cleartext "
        "conversation uploads unencrypted.", bx + 0.22, y + 3.32, 3.55, 0.6,
     size=9.5, color=BODY, spacing=1.26)
foot(s, "labs\\CryptoLab.java  ·  HttpUploadConnection.java:127")
notes(s, "Attachments follow the conversation's encryption mode. That is the "
         "user-facing consequence of FINDING-10 and belongs in the user guidance.")

# =====================================================================
# 11  PKI
# =====================================================================
s = new_slide(prs)
y = header(s, "Task 2 — Transport", "A two-tier PKI, and a client that checks it",
           "A root CA and server certificate were issued with OpenSSL and installed "
           "into Openfire's JKS keystore, replacing its self-signed default.")

code(s, [
    "[1] ROOT CERTIFICATE AUTHORITY (RSA-4096, 10 years)",
    "  subject=O=Secure Messaging Lab, OU=PKI, CN=Secure Messaging Lab Root CA",
    "",
    "[2] SERVER KEY + CSR FOR secure.lab (RSA-2048)",
    "  DNS:secure.lab, DNS:*.secure.lab, DNS:conference.secure.lab,",
    "  DNS:upload.secure.lab, DNS:localhost,",
    "  IP Address:127.0.0.1, IP Address:10.0.2.2",
    "",
    "[3] CA SIGNS THE SERVER CERTIFICATE (825 days)",
    "  Chain verification against the root CA:   server.crt: OK",
    "",
    "[5] ANDROID SYSTEM-TRUST-STORE FORMAT",
    "  sha256 Fingerprint=1E:0A:83:6A:2E:61:9B:D5:1D:1C:91:1E:77:EC:EB:6D:",
    "                     51:C6:55:9D:8B:2D:56:B4:F7:7C:25:1A:AD:79:D9:33",
], ML, y + 0.08, 7.15, 3.30, size=8.8, highlight=["server.crt: OK"])

text(s, "10.0.2.2 is in the SAN list because that is the address the Android "
        "emulator uses to reach the host. Omit it and TLS verification fails for "
        "reasons that look nothing like a certificate problem.",
     ML, y + 3.50, 7.15, 0.7, size=10.5, color=BODY, spacing=1.32)

image(s, shot("04-certificate-trust-prompt.png"), ML + 7.45, y + 0.06, 2.25, 4.05,
      caption="Certificate pinned to the user\nFull chain, SANs, both fingerprints")

bx = ML + 9.95
text(s, "The client validates,\nand says so", bx, y + 0.12, 1.88, 0.6, size=13,
     color=INK, bold=True, spacing=1.10)
text(s, "The lab CA is not in Android's trust store, so MemorizingTrustManager "
        "refused the certificate and put the decision to the user — showing the "
        "leaf and the issuer with SHA-256 fingerprints, not a bare “continue "
        "anyway” button.\n\n"
        "The CA fingerprint it displayed is byte-identical to the one OpenSSL "
        "printed at creation.",
     bx, y + 0.86, 1.88, 3.2, size=9.5, color=BODY, spacing=1.30)
foot(s, "labs\\lab4-tls-pki.ps1")
notes(s, "Independent confirmation that the chain reaching the device is the "
         "chain that was issued.")

# =====================================================================
# 12  TLS + PFS
# =====================================================================
s = new_slide(prs)
y = header(s, "Task 2 — Transport", "TLS 1.3 and perfect forward secrecy, measured",
           "Legacy protocol versions, non-forward-secret cipher suites and per-session "
           "key reuse were probed directly against the live server.")

code(s, [
    " [3] PROTOCOL VERSION MATRIX - legacy TLS must be REFUSED",
    "   tls1     REFUSED     tls1_1   REFUSED",
    "   tls1_2   ACCEPTED    TLSv1.2  ECDHE-RSA-AES256-GCM-SHA384",
    "   tls1_3   ACCEPTED    TLSv1.3  TLS_AES_256_GCM_SHA384",
    "",
    " [4] PERFECT FORWARD SECRECY - non-PFS suites must be REFUSED",
    "   REFUSED     AES256-SHA      TLS_RSA_WITH_AES_256_CBC_SHA",
    "   REFUSED     AES128-SHA      TLS_RSA_WITH_AES_128_CBC_SHA",
    "   REFUSED     DES-CBC3-SHA    TLS_RSA_WITH_3DES_EDE_CBC_SHA",
    "   NEGOTIATED  ECDHE-RSA-AES256-GCM-SHA384    PFS + AEAD",
    "",
    " [5] EPHEMERAL KEY PROOF - secrets must differ per session",
    "   session #1  SERVER_TRAFFIC_SECRET_0 = 3923bf2b2e995aa12ace73d3...",
    "   session #2  SERVER_TRAFFIC_SECRET_0 = 7f218d3bc88858036f8b1c39...",
    "   session #3  SERVER_TRAFFIC_SECRET_0 = 01b56af50ed254fc868b4b8b...",
    "",
    "   distinct secrets across 3 sessions : 3 of 3",
    "   PFS verdict : PASS - every session uses fresh key material",
], ML, y + 0.06, 7.55, 4.02, size=8.6,
    highlight=["PASS - every session", "3 of 3"])

bx = ML + 7.85
text(s, "What forward secrecy actually buys", bx, y + 0.12, 3.99, 0.3, size=13,
     color=INK, bold=True)
text(s, "A static-RSA suite encrypts the session key to the server's long-term key. "
        "Whoever later obtains that one private key can decrypt every recorded past "
        "session.\n\n"
        "ECDHE derives a throwaway key per session. Three handshakes to the same "
        "server produced three different traffic secrets — so compromising the "
        "server's key tomorrow does not decrypt a session recorded today.",
     bx, y + 0.52, 3.99, 2.3, size=10.5, color=BODY, spacing=1.34)

panel(s, bx, y + 2.95, 3.99, 1.10, fill=RGBColor(0xEC, 0xF3, 0xEE))
text(s, "INCIDENT RESPONSE CONSEQUENCE", bx + 0.22, y + 3.12, 3.55, 0.24,
     size=9, color=PASS, bold=True)
text(s, "If the server key is compromised, previously recorded traffic stays safe. "
        "Revoke, re-issue, and warn users the trust prompt will reappear.",
     bx + 0.22, y + 3.37, 3.55, 0.7, size=9.5, color=BODY, spacing=1.26)
foot(s, "labs\\lab5-tls-pfs-verify.ps1  ·  OpenSSL 3.5.7")
notes(s, "Re-verified live on 5 September against the running server: TLSv1.3, "
         "TLS_AES_256_GCM_SHA384, Verification OK.")

# =====================================================================
# 13  WIRESHARK OVERVIEW
# =====================================================================
s = new_slide(prs)
y = header(s, "Task 4 — Wireshark", "What a passive observer on the network sees",
           "The emulator reaches the host as 10.0.2.2, which qemu translates into a "
           "real socket on the host loopback — so the whole c2s session is capturable "
           "without touching the device's network stack.")

image(s, shot("40-wireshark-session-overview.png"), ML, y + 0.06, 8.05, 3.30,
      caption="143 packets captured on \\Device\\NPF_Loopback, filtered to tcp port 5222",
      center_in_box=False)

bx = ML + 8.30
text(s, "Four readable frames,\nthen nothing", bx, y + 0.10, 3.54, 0.62,
     size=14, color=INK, bold=True, spacing=1.10)
para(s, [
    ("STREAM > secure.lab  —  client opens the stream", MUTED, False),
    ("STREAM < secure.lab  —  server advertises features", MUTED, False),
    ("STARTTLS  —  client asks to upgrade", MUTED, False),
    ("PROCEED  —  server agrees", MUTED, False),
], bx, y + 0.88, 3.54, 1.2, size=10, spacing=1.26, space_after=4)

text(s, "From the Client Hello onward every frame is TLS 1.3 Application Data. "
        "Wireshark can report its length and nothing else.",
     bx, y + 2.20, 3.54, 0.9, size=10.5, color=BODY, spacing=1.32)

rows = [("Protocol hierarchy", "frames"),
        ("xmpp  (cleartext prologue)", "4"),
        ("tls   (everything after)", "66"),
        ("Application Data records", "64"),
        ("Encrypted payload bytes", "46,255")]
table(s, rows, bx, y + 3.20, 3.54, [2.52, 1.02], size=10, row_h=0.30)
foot(s, "labs\\lab7-wireshark-traffic-analysis.ps1  ·  tshark 4.6.8")
notes(s, "The cleartext prologue is the honest limit of what transport encryption "
         "hides: an observer learns that an XMPP client contacted secure.lab and "
         "which SASL mechanisms were offered. Content, credentials and metadata "
         "beyond that are inside TLS.")

# =====================================================================
# 14  WIRESHARK CANARY
# =====================================================================
s = new_slide(prs)
y = header(s, "Task 4 — Wireshark", "The decisive test: search the wire for the plaintext",
           "A canary string was typed into the chat and sent while the capture was "
           "running, then the whole file was searched for its bytes.")

image(s, shot("41-wireshark-canary-zero-hits.png"), ML, y + 0.04, 7.35, 2.42,
      caption="frame contains 57:49:52:45:53:48:41:52:4b:2d:43:41:4e:41:52:59:2d:35:45:31:41"
              "   —   valid filter, zero packets displayed",
      center_in_box=False)

code(s, [
    " [6] THE DECISIVE TEST",
    "",
    "   Canary sent from the device : \"WIRESHARK-CANARY-5E1A\"",
    "   Frames containing it        : 0",
    "   -> PASS. The message text never appears on the wire.",
    "",
    "   The same search for other sensitive strings:",
    "     AliceLabPass2026!       not present",
    "     SECRET-CANARY-9F2C      not present",
    "     jabber:client           not present",
    "     alice@secure.lab        not present",
], ML, y + 2.86, 7.35, 1.98, size=8.4, highlight=["-> PASS."])

bx = ML + 7.62
image(s, shot("32-canary-typed.png"), bx, y + 0.04, 2.05, 3.10,
      caption="Typed on the device")
image(s, shot("33-canary-sent-over-tls.png"), bx + 2.18, y + 0.04, 2.05, 3.10,
      caption="Sent under OMEMO")

panel(s, bx, y + 3.55, 4.23, 1.28, fill=RGBColor(0xEC, 0xF3, 0xEE))
text(s, "TWO INDEPENDENT PROPERTIES", bx + 0.24, y + 3.71, 3.75, 0.24, size=9,
     color=PASS, bold=True)
text(s, "The device DB records the message with encryption = 5 (OMEMO). The wire "
        "shows only TLS records. Content is protected twice over, by mechanisms "
        "that fail independently.",
     bx + 0.24, y + 3.96, 3.75, 0.8, size=9.5, color=BODY, spacing=1.26)
foot(s, "evidence\\pcap\\xmpp-tls-loopback.pcapng")
notes(s, "The byte-level filter is deliberate: searching for the hex sequence "
         "rather than the string proves the test is not defeated by encoding.")

# =====================================================================
# 15  INTERCEPTION SETUP
# =====================================================================
s = new_slide(prs)
y = header(s, "Task 4 — Interception", "Now break TLS completely, on purpose",
           "Confirming that TLS is configured well proves nothing about end-to-end "
           "encryption. The real question is what survives when transport security "
           "fails — so it was made to fail.")

dy = y + 0.34
boxes = [("Alice's device", "Conversations 2.20.1", ML + 0.20, PANEL),
         ("Intercepting proxy", "holds the server's REAL private key",
          ML + 4.20, RGBColor(0xFA, 0xE8, 0xE3)),
         ("Openfire", "secure.lab :5222", ML + 8.20, PANEL)]
for name, sub, bxx, fill in boxes:
    panel(s, bxx, dy, 3.42, 1.02, fill=fill)
    text(s, name, bxx, dy + 0.20, 3.42, 0.3, size=13, color=INK, bold=True,
         align=PP_ALIGN.CENTER)
    text(s, sub, bxx, dy + 0.53, 3.42, 0.34, size=9.5, color=MUTED,
         align=PP_ALIGN.CENTER, spacing=1.16)
for ax in (ML + 3.70, ML + 7.70):
    seg = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(ax),
                             Inches(dy + 0.49), Inches(0.48), Pt(2.4))
    seg.fill.solid(); seg.fill.fore_color.rgb = FAIL
    seg.line.fill.background(); seg.shadow.inherit = False

text(s, "The proxy answers the client's <starttls/> itself and presents the server's "
        "genuine certificate and private key, so the client's validation passes and "
        "there is nothing left for TLS to defend. This is a strictly stronger "
        "attacker than a compromised CA: it holds the real key.",
     ML, dy + 1.30, CONTENT_W, 0.7, size=11.5, color=BODY, spacing=1.34)

code(s, [
    "PROOF OF END-TO-END ENCRYPTION UNDER FULL TLS INTERCEPTION",
    "=========================================================",
    "The proxy holds the server's real private key, so TLS gave it no",
    "resistance: every byte below was recovered in cleartext.",
    "",
    "Message typed by Alice on the device:",
    "  \"SECRET-CANARY-9F2C: if you can read this in the proxy log,",
    "   E2EE has failed.\"",
    "",
    "Search of the full decrypted transcript for that string:",
    "  matches found = 0   ->  RESULT: PASS, the plaintext never",
    "                          left the device",
], ML, dy + 2.02, 7.55, 2.22, size=8.4,
    highlight=["matches found = 0", "RESULT: PASS"])

bx = ML + 7.85
image(s, shot("20-canary-message-sent.png"), bx, dy + 2.02, 2.00, 1.82,
      caption="On the sender's screen")
image(s, shot("13-bob-received.png"), bx + 2.13, dy + 2.02, 2.00, 1.82,
      caption="Decrypted on Bob's device")
foot(s, "labs\\xmpp_mitm_proxy.py")
notes(s, "This is the headline result of the whole project. Transport security "
         "and end-to-end security are genuinely independent here, which is the "
         "property the whole design depends on.")

# =====================================================================
# 16  WHAT THE ATTACKER GOT
# =====================================================================
s = new_slide(prs)
y = header(s, "Task 4 — Interception", "What the attacker captured instead",
           "With TLS fully defeated, this is the complete content of the message "
           "stanza as recovered by the proxy.")

code(s, [
    "[19:20:47.438]  C->S  (918 bytes)",
    "<message from=\"alice@secure.lab/Conversations.WgTL\"",
    "         to=\"bob@secure.lab\" type=\"chat\">",
    "  <encrypted xmlns=\"eu.siacs.conversations.axolotl\">",
    "    <header sid=\"1702570629\">",
    "      <key rid=\"1672452502\">MwohBQkeUWbcc+gZ13kbCoR+G+ZDqZziwgsx",
    "        HcBBsH2bhxhgEAAYACIwwhSkv3bC8XnAIBioyngm19NyHxs+hGrq...</key>",
    "      <iv>F9na7UBgBf8gtFw8</iv>",
    "    </header>",
    "    <payload>YC7BvlssTNNqlKfimJgjC+W4ctSGpUYD9Ee1TkHM0+MMm5mE",
    "      FXcFcOYhMEzcL5Q7TcHl2503sqoKG5Esamz/Y3hprx2PWpo9gn+k</payload>",
    "  </encrypted>",
    "  <body>I sent you an OMEMO encrypted message but your client",
    "        doesn't seem to support that...</body>",
    "</message>",
], ML, y + 0.06, 7.55, 3.55, size=8.6, highlight=["<encrypted xmlns"])

bx = ML + 7.85
text(s, "Read the device ids", bx, y + 0.10, 3.99, 0.3, size=13, color=INK,
     bold=True)
text(s, "sid=\"1702570629\" is Alice's axolotl_reg_id from her own database. "
        "rid=\"1672452502\" is Bob's.\n\n"
        "The stanza is addressed to a specific device, not to an account. That is "
        "why adding a device to an account is a security event a user should "
        "notice — and why the unverified-device warning matters.\n\n"
        "The only readable <body> is OMEMO's fallback notice for clients that "
        "cannot decrypt. It carries no content.",
     bx, y + 0.50, 3.99, 2.5, size=10.5, color=BODY, spacing=1.34)

rows = [("Visible to the server", "Hidden from the server"),
        ("Sender, recipient, device ids", "Message text and attachments"),
        ("Timestamp and message size", "File names and contents"),
        ("Presence and client resource", "Call audio and video"),
        ("Who called whom, and when", "Locally-set display names"),
        ("Typing and read markers", "—")]
table(s, rows, bx, y + 3.10, 3.99, [2.10, 1.89], size=8.8, row_h=0.265)
foot(s, "evidence\\intercept\\xmpp-plaintext-stanzas.log")
notes(s, "End-to-end encryption protects content, not metadata. Honest privacy "
         "documentation has to say so — see the retention slide.")

# =====================================================================
# 17  AUTHENTICATION
# =====================================================================
s = new_slide(prs)
y = header(s, "Task 3 — Authentication", "The password never crosses the wire",
           "Authentication was observed directly in the intercepted stream — that is, "
           "by an attacker who had already fully defeated TLS.")

code(s, [
    "  <mechanisms xmlns=\"urn:ietf:params:xml:ns:xmpp-sasl\">",
    "    <mechanism>PLAIN</mechanism>",
    "    <mechanism>SCRAM-SHA-1</mechanism>",
    "  </mechanisms>",
    "",
    "  C->S  <auth mechanism=\"SCRAM-SHA-1\">eSwsbj1hbGljZSxyPTlHSm1p...",
    "  S->C  <challenge>cj05R0ptaWtzb0xUQmdBcXpncjlDaEN4bHRKdWpn...",
    "  C->S  <response>Yz1lU3dzLHI9OUdKbWlrc29MVEJnQXF6Z3I5Q2hD...",
    "  S->C  <success>dj0vR1B1em5kQ0tYeXlJK1MvL2d6OUR3cWt1ajg9</success>",
    "",
    "  The client chose SCRAM over the offered PLAIN. Only a salted",
    "  proof crossed the wire - never the password itself.",
], ML, y + 0.08, 7.30, 2.75, size=8.8, highlight=["SCRAM-SHA-1", "never the password"])

rows = [("Control", "Status", "Detail"),
        ("Password login", "Verified", "SCRAM-SHA-1 challenge-response"),
        ("Channel binding", "Absent", "No -PLUS variant offered"),
        ("SCRAM-SHA-256", "Absent", "Server offers SHA-1 only"),
        ("SASL PLAIN offered", "Risk", "Downgrade path left open")]
table(s, rows, ML, y + 3.06, 7.30, [2.30, 1.30, 3.70], size=10, row_h=0.31)

bx = ML + 7.62
image(s, shot("06-alice-logged-in.png"), bx, y + 0.06, 2.05, 3.28,
      caption="Alice authenticated")
image(s, shot("17-manage-accounts.png"), bx + 2.18, y + 0.06, 2.05, 3.28,
      caption="Account state and server")

panel(s, bx, y + 3.72, 4.23, 1.03, fill=RGBColor(0xFA, 0xF0, 0xEA))
text(s, "FINDING-08 · Low    FINDING-09 · Low", bx + 0.24, y + 3.87, 3.75, 0.24,
     size=9, color=FAIL, bold=True)
text(s, "Disable PLAIN and enable SCRAM-SHA-256-PLUS. Channel binding is exactly "
        "what would have made the interception proxy detectable.",
     bx + 0.24, y + 4.11, 3.75, 0.62, size=9.5, color=BODY, spacing=1.24)
foot(s, "evidence\\logs\\intercept-sasl.log")
notes(s, "Worth stressing: SCRAM held even against an attacker who owned the TLS "
         "channel. But without channel binding, SASL is not cryptographically "
         "tied to that channel — which is the gap the proxy exploited undetected.")

# =====================================================================
# 18  2FA / BIOMETRICS / RBAC
# =====================================================================
s = new_slide(prs)
y = header(s, "Task 3 — Access control",
           "Honest position on 2FA, biometrics and RBAC",
           "The brief calls for password login plus 2FA, fingerprint and face unlock, "
           "and role-based access control. Conversations 2.20.1 implements none of "
           "these, and no amount of configuration will produce them.")

cards = [
    ("Second factor", "Not met",
     "XMPP's SASL layer has no interactive 2FA step. The realistic route is "
     "server-side: issue per-device application passwords through Openfire, or "
     "adopt SASL2 with FAST device tokens so the long-term password is used once "
     "at enrolment and never again."),
    ("Biometric unlock", "Not met",
     "Would be an app-level screen lock backed by BiometricPrompt, gating a key "
     "held in the Android Keystore. It only becomes meaningful once the local "
     "database is actually encrypted — which today it is not. Biometrics on top "
     "of a plaintext database protects the UI, not the data."),
    ("Role-based access control", "Server only",
     "Exists for Openfire administrators, not for messaging users. XMPP's own "
     "model is rosters, presence subscriptions and MUC affiliations "
     "(owner / admin / member / outcast), which is the closest genuine equivalent."),
]
cy = y + 0.08
for title, status, bodytxt in cards:
    panel(s, ML, cy, CONTENT_W, 1.20, fill=PANEL)
    text(s, title, ML + 0.30, cy + 0.18, 3.2, 0.3, size=13.5, color=INK, bold=True)
    chip(s, status, ML + 0.30, cy + 0.56, FAIL if status == "Not met" else WARN,
         w=1.24, h=0.26)
    text(s, bodytxt, ML + 3.85, cy + 0.20, 7.65, 0.92, size=10.8, color=BODY,
         spacing=1.30)
    cy += 1.32

text(s, "Stating what closing the gap requires is more useful than implying a "
        "setting exists. All three are engineering work on the client or the "
        "server, not configuration.",
     ML, cy + 0.12, CONTENT_W, 0.45, size=11, color=MUTED, italic=True,
     spacing=1.28)
foot(s, "Section 08 of the written report")
notes(s, "If challenged on 'you didn't implement 2FA' — the answer is that the "
         "requirement is not satisfiable in this client, the reason is "
         "structural, and the remediation path is specified.")

# =====================================================================
# 19  VOICE
# =====================================================================
s = new_slide(prs)
y = header(s, "Task 3 — Voice call protection", "Media is encrypted, but not bound to an identity",
           "Call setup was exercised end to end and captured in the proxy transcript. "
           "Conversations uses Jingle Message Initiation (XEP-0353).")

code(s, [
    "[19:23:07.895]  C->S",
    "<message to=\"bob@secure.lab\" type=\"chat\">",
    "  <propose xmlns=\"urn:xmpp:jingle-message:0\" id=\"qcivVJ7b...\">",
    "    <description xmlns=\"urn:xmpp:jingle:apps:rtp:1\" media=\"audio\"/>",
    "  </propose>",
    "</message>",
    "",
    "[19:23:07.995]  S->C",
    "<message from=\"bob@secure.lab/Conversations.yYtf\" type=\"chat\">",
    "  <ringing xmlns=\"urn:xmpp:jingle-message:0\" id=\"qcivVJ7b...\"/>",
    "</message>",
], ML, y + 0.04, 6.55, 2.05, size=8.4)

rows = [("Control", "Evidence in source", "Assessment"),
        ("Media profile is DTLS-SRTP", "SessionDescription.java:31 — UDP/TLS/RTP/SAVPF",
         "Encrypted"),
        ("Fingerprint mandatory", "JingleRtpConnection.java:1163 — requireDTLSFingerprint(true)",
         "Enforced"),
        ("Fingerprint bound to OMEMO", "JingleRtpConnection.java:1111 — OmemoVerifiedRtpContentMap",
         "Supported"),
        ("Verification required", "Config.java:101 — REQUIRE_RTP_VERIFICATION = false",
         "Optional")]
table(s, rows, ML, y + 2.25, 6.55, [1.95, 3.45, 1.15], size=8.4, row_h=0.34)

panel(s, ML, y + 4.05, 6.55, 0.80, fill=RGBColor(0xFA, 0xF0, 0xEA))
text(s, "FINDING-05 · Medium", ML + 0.24, y + 4.17, 6.0, 0.24, size=9,
     color=FAIL, bold=True)
text(s, "Verification is not required, so a malicious server can substitute its own "
        "DTLS fingerprint and terminate the media itself. Encrypted — but not "
        "provably to the right person.",
     ML + 0.24, y + 4.38, 6.0, 0.50, size=9.2, color=BODY, spacing=1.24)

bx = ML + 6.85
for i, (f, cap) in enumerate([
        ("21-call-initiate.png", "Audio and video\nover the same Jingle path"),
        ("22-audio-call-permission.png", "Microphone gated\nat call time, not install"),
        ("23-call-in-progress.png", "Session ringing\nsignalling reached Bob")]):
    image(s, shot(f), bx + i * 1.72, y + 0.04, 1.62, 3.80, caption=cap)
foot(s, "Media handshake not captured — emulator has no audio stack")
notes(s, "Be precise here: the media conclusions come from source inspection, not "
         "from observed traffic, because the callee's emulator never presented an "
         "incoming-call UI. That limitation is stated on the limitations slide.")

# =====================================================================
# 20  STORAGE FORENSICS
# =====================================================================
s = new_slide(prs)
y = header(s, "Task 3 — Storage", "What is actually on the device",
           "The brief asks for encrypted storage on client devices. This is where the "
           "app is weakest, and the result is unambiguous.")

code(s, [
    "# LOCAL STORAGE FORENSICS - Conversations 'history' database",
    "# opened with no key, no password, Python standard library only",
    "",
    "[2] ACCOUNT ROW - are credentials stored in the clear?",
    "  username        = alice",
    "  server          = secure.lab",
    "  password        = AliceLabPass2026!        <-- SENSITIVE",
    "  pinned_mechanism= SCRAM-SHA-1              <-- SENSITIVE",
    "",
    "[3] OMEMO / AXOLOTL KEY MATERIAL",
    "  identities    rows=1     fingerprint = 050a112dbbbce1aa64...",
    "                           key = CiEFChEtu7zhqmRnawsZ7YrqF9vo...",
    "  prekeys       rows=100   each an unencrypted private key",
    "  signed_prekeys rows=1",
    "",
    "  First 16 bytes of the file:",
    "  53 51 4c 69 74 65 20 66 6f 72 6d 61 74 20 33 00  |SQLite format 3.|",
], ML, y + 0.06, 7.55, 3.75, size=8.6,
    highlight=["<-- SENSITIVE", "|SQLite format 3.|"])

bx = ML + 7.85
text(s, "What this costs in practice", bx, y + 0.10, 3.99, 0.3, size=13,
     color=INK, bold=True)
text(s, "An attacker who reaches the app sandbox — root, a device-transfer image, "
        "or an unlocked device with a debug bridge — gets the account password and "
        "the OMEMO identity private key in one step.\n\n"
        "The password lets them log in. The identity key lets them impersonate the "
        "device to existing contacts without triggering a new-device warning.\n\n"
        "Android's file-based encryption protects this while the device is locked, "
        "so the practical risk is bounded — but that is the platform's guarantee, "
        "not the application's.",
     bx, y + 0.48, 3.99, 2.40, size=10.2, color=BODY, spacing=1.30)

text(s, "REMEDIATION", bx, y + 3.22, 3.99, 0.24, size=9, color=ACCENT, bold=True)
para(s, [
    "Move the database to SQLCipher with a 256-bit Android Keystore key",
    "Stop storing the password; keep a revocable SASL2 FAST token instead",
    "Gate key access behind setUserAuthenticationRequired(true)",
], bx, y + 3.50, 3.99, 1.24, size=9.5, spacing=1.26, space_after=5, bullet=True)
foot(s, "labs\\inspect_db.py  ·  FINDING-01, 02, 03")
notes(s, "This is the one requirement the project genuinely fails, and it is worth "
         "owning rather than softening. It is also the fix that unlocks the "
         "biometric requirement.")

# =====================================================================
# 21  MOBSF
# =====================================================================
s = new_slide(prs)
y = header(s, "Task 4 — MobSF", "Static analysis of the APK we built",
           "MobSF 4.5.2 was driven through its REST API so the scan is reproducible "
           "from the command line. It found a class of issue the SDK tooling missed.")

# score block
panel(s, ML, y + 0.08, 3.05, 1.72, fill=RGBColor(0xFA, 0xE8, 0xE3))
text(s, "MobSF SECURITY SCORE", ML + 0.26, y + 0.28, 2.6, 0.24, size=9,
     color=FAIL, bold=True)
text(s, "25", ML + 0.26, y + 0.55, 1.4, 0.9, size=46, color=FAIL, bold=True,
     spacing=1.0)
text(s, "/ 100", ML + 1.32, y + 1.08, 1.0, 0.3, size=14, color=FAIL)
text(s, "0 trackers detected", ML + 0.26, y + 1.44, 2.6, 0.24, size=9.5,
     color=MUTED)

rows = [("Band", "Count"), ("High", "22"), ("Warning", "19"),
        ("Secure", "1"), ("Hotspot", "1"), ("Dangerous perms", "16 of 50")]
table(s, rows, ML + 3.35, y + 0.12, 3.20, [2.10, 1.10], size=10.5, row_h=0.30)

text(s, "Highest-value findings", ML, y + 2.02, 6.55, 0.3, size=13, color=INK,
     bold=True)
para(s, [
    ("Task hijacking / StrandHogg — 16 activities use singleTask launch mode, "
     "letting a malicious app place itself in the task stack", BODY, False),
    ("12 exported components not protected by permission "
     "[android:exported=true]", BODY, False),
    ("Janus vulnerability — v1 signature only, exploitable on older Android", BODY, False),
    ("minSdk=23 allows install on Android 6.0 with unpatched vulnerabilities", BODY, False),
    ("Cleartext traffic permitted to all domains; user CAs trusted", BODY, False),
    ("Signed with the generic Android debug certificate", BODY, False),
], ML, y + 2.42, 6.55, 2.4, size=10.5, spacing=1.28, space_after=6, bullet=True)

bx = ML + 6.85
panel(s, bx, y + 0.08, 4.99, 2.42, fill=RGBColor(0xFA, 0xF0, 0xEA))
text(s, "WHY ADDING MobSF CHANGED THE RESULT", bx + 0.26, y + 0.26, 4.45, 0.24,
     size=9, color=ACCENT, bold=True)
text(s, "The earlier SDK-tooling pass reported “components explicitly exported: 0”, "
        "because its regex only matched android:exported=\"true\" written literally "
        "in the merged manifest.\n\n"
        "MobSF resolves the manifest properly and found 12 unprotected exported "
        "components plus 16 activities vulnerable to task hijacking. The first answer "
        "was wrong, and a second independent tool is what caught it.",
     bx + 0.26, y + 0.54, 4.45, 1.82, size=10.2, color=BODY, spacing=1.30)

image(s, shot("42-mobsf-appsec-scorecard.png"), bx, y + 2.56, 4.99, 1.78,
      caption="MobSF AppSec Scorecard — grade F, critical risk, 0 trackers")
foot(s, "labs\\mobsf_scan.py  ·  MobSF 4.5.2")
notes(s, "Important nuance for the viva: many of the 22 high findings are "
         "inherent to a debug build or to Conversations' UI design, not "
         "exploitable in this deployment. The score is a starting point for "
         "triage, not a verdict — which is exactly why the 12 hand-written "
         "findings are ranked by exploitability instead.")

# =====================================================================
# 21b  STRANDHOGG
# =====================================================================
s = new_slide(prs)
y = header(s, "Task 4 — MobSF", "Task hijacking: the finding the first pass missed",
           "Sixteen activities declare launchMode=\"singleTask\". MobSF flags every one; "
           "the SDK-tooling pass in Section 22 reported none of them.")

image(s, shot("43-mobsf-strandhogg-findings.png"), ML, y + 0.06, 7.55, 3.10,
      caption="Eleven of the sixteen, named. The list includes WelcomeActivity, "
              "PickServerActivity and MagicCreateActivity — the account-setup screens.")

panel(s, ML, y + 3.72, 7.55, 1.10, fill=RGBColor(0xFA, 0xF0, 0xEA))
text(s, "HOW MUCH DOES THIS ACTUALLY MATTER?", ML + 0.26, y + 3.88, 7.0, 0.24,
     size=9, color=ACCENT, bold=True)
text(s, "Less than a 22-high scorecard implies. The attack needs a malicious app already "
        "installed on the device, and MobSF is reporting a manifest pattern, not a "
        "demonstrated exploit on Android 16. It is a real weakness, not a live compromise "
        "— which is why the twelve findings in Section 24 are ranked by exploitability.",
     ML + 0.26, y + 4.14, 7.0, 0.62, size=9.5, color=BODY, spacing=1.26)

bx = ML + 7.85
text(s, "What the flag means", bx, y + 0.08, 3.99, 0.3, size=13, color=INK, bold=True)
text(s, "An activity with launchMode=\"singleTask\" can have another app's activity "
        "placed into its task. The user sees a screen they believe belongs to "
        "Conversations, but the window on top is the attacker's.\n\n"
        "That matters more here than it would in most apps, because the affected list "
        "includes the account-setup screens — exactly where the XMPP password is typed. "
        "A convincing overlay there harvests the credential that Section 20 already "
        "showed is stored in the clear.",
     bx, y + 0.48, 3.99, 2.45, size=10.2, color=BODY, spacing=1.30)

text(s, "REMEDIATION", bx, y + 3.02, 3.99, 0.24, size=9, color=ACCENT, bold=True)
para(s, [
    "Drop launchMode=\"singleTask\" where it is not needed",
    "Or set taskAffinity=\"\" on the affected activities",
    "Re-scan and confirm the manifest findings clear",
], bx, y + 3.30, 3.99, 1.20, size=9.5, spacing=1.26, space_after=5, bullet=True)
foot(s, "MobSF manifest analysis  ·  16 activities affected")
notes(s, "This is the strongest argument in the deck for running a second tool. The "
         "first pass concluded 'no IPC attack surface offered to other apps' and that "
         "was simply wrong. Be ready to say what StrandHogg needs to work — a malicious "
         "app already on the device — so the finding is not oversold.")

# =====================================================================
# 22  APK / SDK TOOLING
# =====================================================================
s = new_slide(prs)
y = header(s, "Task 4 — APK analysis", "Manifest, signing and permissions",
           "Cross-checked with the Android SDK's own aapt2, apkanalyzer and apksigner, "
           "so every result reproduces offline from the artefact we built.")

rows = [("Attribute", "Value", "Assessment"),
        ("android:debuggable", "true", "Debug build — must be false to distribute"),
        ("android:allowBackup", "true", "Mitigated — rules require clientSideEncryption"),
        ("cleartextTrafficPermitted", "true", "Permissive — plain HTTP allowed"),
        ("trust-anchors", "system + user", "Permissive — user-installed CAs trusted"),
        ("Signature schemes", "v1 + v2 only", "Dated — v3 rotation and v4 absent"),
        ("Signing identity", "CN=Android Debug", "Debug key — release signing required"),
        ("Exported components", "12 unprotected", "Per MobSF; earlier regex reported 0"),
        ("Permissions", "50 (16 dangerous)", "Large surface for a messaging client"),
        ("Trackers", "0", "Good — no analytics or ad SDKs")]
table(s, rows, ML, y + 0.08, 7.25, [2.45, 1.70, 3.10], size=10, row_h=0.355)

bx = ML + 7.55
text(s, "Checking the backup rules changed the verdict", bx, y + 0.12, 4.29, 0.6,
     size=13, color=INK, bold=True, spacing=1.10)
text(s, "Stopping at allowBackup=\"true\" would have produced a high-severity "
        "“backup exposure” finding. Reading the referenced rules instead:\n\n"
        "backup_content.xml sets requireFlags=\"clientSideEncryption\", and "
        "data_extraction_rules.xml sets disableIfNoEncryptionCapabilities=\"true\" — "
        "so cloud backup will not run without client-side encryption.\n\n"
        "A scanner reporting this as high severity would be overstating it. That "
        "is the difference between running a tool and reading its output.",
     bx, y + 0.82, 4.29, 2.62, size=10.2, color=BODY, spacing=1.30)

code(s, [
    " [5] CRYPTO LIBRARIES BUNDLED IN THE APK",
    "   /org/conscrypt/            libconscrypt_jni.so",
    "   /org/bouncycastle/",
    "",
    " [6] NATIVE LIBRARIES",
    "   /lib/x86_64/libjingle_peerconnection_so.so   (WebRTC)",
    "   /lib/x86_64/libconscrypt_jni.so",
], bx, y + 3.54, 4.29, 1.28, size=8.2)
foot(s, "labs\\lab6-apk-static-analysis.ps1")
notes(s, "Conscrypt is Google's TLS provider, BouncyCastle the general crypto "
         "library, and libjingle_peerconnection is WebRTC — which is what "
         "actually implements DTLS-SRTP for calls.")

# =====================================================================
# 22b  FRIDA
# =====================================================================
s = new_slide(prs)
y = header(s, "Task 4 — Frida", "Pulling the live OMEMO key out of the running app",
           "Section 07 showed the message is opaque on the wire and at the server. This "
           "is the other end of the story: with code running inside the process, the "
           "AES key is readable in memory the instant the message is sealed.")

code(s, [
    "$ frida -U -p <pid> -l frida_omemo_hook.js",
    "  (frida-server 17 on the emulator; JCA hooks, init/constructor-only)",
    "",
    "20:33:29.761 [KEY]    AES  128-bit  <- OMEMO message payload key",
    "                  2cf47d8b7761a0307ce8e9111258983f",
    "20:33:29.762 [OMEMO]  XmppAxolotlMessage.encrypt() - sealing a message",
    "20:33:29.764 [CIPHER] AES/GCM/NoPadding  ENCRYPT",
    "20:33:29.774 [KEY]    HmacSHA256  256-bit  <- ratchet MAC key",
    "                  3d5f4c43f75a702860647b04f309560b...",
    "20:33:29.787 [KEY]    AES  256-bit   <- Double Ratchet (AES-256-CBC)",
    "                  03983bd6fc8503eb52e609109ebe148c...",
    "",
    "SUMMARY  3 messages sent -> 3 distinct AES-128 payload keys recovered",
    "  d669d256867c25da668c8e6f9b2b47a2",
    "  7ef69e1c87c208f79d3502cf4d3ce126",
    "  2cf47d8b7761a0307ce8e9111258983f",
], ML, y + 0.06, 7.55, 3.95, size=8.2,
    highlight=["2cf47d8b7761a0307ce8e9111258983f", "3 distinct AES-128"])

bx = ML + 7.85
image(s, shot("50-frida-live-messages-sent.png"), bx, y + 0.06, 2.05, 3.55,
      caption="Three FRIDA-LIVE canaries,\nall sent under OMEMO")

tx = ML + 10.05
text(s, "What it proves", tx, y + 0.10, 1.78, 0.3, size=12.5, color=INK, bold=True)
text(s, "One AES-128 key per message, read live as encrypt() ran. This is the "
        "concrete meaning of FINDING-02/03: the key material sits unprotected in "
        "the app's own address space.",
     tx, y + 0.46, 1.78, 2.2, size=9.3, color=BODY, spacing=1.26)

panel(s, ML, y + 3.98, 7.55, 0.72, fill=RGBColor(0xEC, 0xF3, 0xEE))
text(s, "NOT A PROTOCOL BREAK", ML + 0.24, y + 4.10, 7.1, 0.22, size=8.5,
     color=PASS, bold=True)
text(s, "This needs code already running in the process (root + frida-server here). "
        "On the wire and at the server the same message stays an opaque OMEMO envelope "
        "— it shows where the residual risk is (the endpoint), not a flaw in OMEMO.",
     ML + 0.24, y + 4.32, 7.1, 0.46, size=9.0, color=BODY, spacing=1.22)
foot(s, "labs\\frida_omemo_hook.js + frida_capture.py  ·  frida 17.17.0")
notes(s, "The three keys are distinct because the Double Ratchet advances per message. "
         "Emphasise the green box in a viva: this is a post-compromise endpoint "
         "capability, and it is fully consistent with Section 07 — different layers, "
         "different threat.")

# =====================================================================
# 22c  BURP
# =====================================================================
s = new_slide(prs)
y = header(s, "Task 4 — Burp Suite", "The management plane is plaintext HTTP",
           "The XMPP proxy already covered the message channel. Burp was pointed at the "
           "other channel a real operator uses: the Openfire admin console.")

image(s, shot("51-burp-plaintext-admin-credentials.png"), ML, y + 0.06, 7.85, 4.05,
      caption="Burp Proxy > HTTP history: the admin login POST on :9090, body in the clear",
      center_in_box=False)

bx = ML + 8.15
text(s, "What Burp captured", bx, y + 0.10, 3.69, 0.3, size=13, color=INK, bold=True)
code(s, [
    "POST /login.jsp HTTP/1.1",
    "Host: 127.0.0.1:9090",
    "Content-Type: application/",
    "  x-www-form-urlencoded",
    "",
    "username=admin&password=",
    "P@ssw0rd-PLAINTEXT-DEMO-9090",
    "&url=/index.jsp",
], bx, y + 0.46, 3.69, 1.95, size=8.0, highlight=["password="])

text(s, "The console is served over plaintext HTTP on 9090 (a TLS listener exists on "
        "9091 but 9090 is not redirected to it). The password shown is a labelled "
        "demo string — the point is that whatever is submitted crosses in the clear.",
     bx, y + 2.55, 3.69, 1.2, size=9.5, color=BODY, spacing=1.28)

panel(s, bx, y + 3.78, 3.69, 1.08, fill=RGBColor(0xFA, 0xF0, 0xEA))
text(s, "FINDING-13 · Low–Medium", bx + 0.22, y + 3.92, 3.3, 0.22, size=9,
     color=FAIL, bold=True)
text(s, "Disable the 9090 HTTP listener or force redirect to 9091; make the admin "
        "console HTTPS-only. Server management plane, not the E2EE message path.",
     bx + 0.22, y + 4.14, 3.3, 0.66, size=9, color=BODY, spacing=1.22)
foot(s, "labs\\lab10-burp-admin-plaintext.log  ·  Burp Community 2026.7.3")
notes(s, "Scope this honestly: Burp cannot see the XMPP c2s traffic (not HTTP) — the "
         "purpose-written proxy did that. Burp's real contribution here is the "
         "management plane, where it found a genuine plaintext-credentials exposure "
         "on the admin console. Note .NET bypasses proxies for localhost, so the "
         "request had to be forced through Burp with curl --noproxy.")

# =====================================================================
# 23  PRIVACY
# =====================================================================
s = new_slide(prs)
y = header(s, "Task 3 — Privacy and data retention",
           "Minimisation verified on the wire, not claimed in policy",
           "When the client asked the server for its message-archive preferences, the "
           "server answered service-unavailable.")

code(s, [
    "  <iq id=\"Bpx9PdGeI0Cd\" type=\"get\">",
    "    <prefs xmlns=\"urn:xmpp:mam:2\"/>",
    "  </iq>",
    "",
    "  <iq type=\"error\" id=\"Bpx9PdGeI0Cd\" from=\"alice@secure.lab\">",
    "    <prefs xmlns=\"urn:xmpp:mam:2\"></prefs>",
    "    <error code=\"503\" type=\"cancel\">",
    "      <service-unavailable/>",
    "    </error>",
    "  </iq>",
    "",
    "  Message Archive Management is not enabled: the server keeps",
    "  no copy of conversations. Messages exist only on the two devices.",
], ML, y + 0.08, 6.85, 2.65, size=8.8, highlight=["service-unavailable"])

text(s, "Retention policy this deployment implements", ML, y + 2.94, 6.85, 0.3,
     size=13, color=INK, bold=True)
para(s, [
    "Server message store — none. MAM disabled, verified above.",
    "Server account data — JID, salted SCRAM credentials, roster. No email or phone required.",
    "Anonymous sessions — disabled, so every session is attributable. A deliberate trade "
    "of anonymity for accountability, and one users should be told about.",
    "Client history — retained on device until the user clears it. This is the retention "
    "decision that matters most, and the device owner controls it.",
    "Device contacts — access denied at setup and the roster still populated correctly.",
], ML, y + 3.20, 6.85, 1.62, size=9.6, spacing=1.24, space_after=5, bullet=True)

bx = ML + 7.15
panel(s, bx, y + 0.08, 4.69, 1.42, fill=RGBColor(0xFA, 0xF0, 0xEA))
text(s, "FINDING-06 · Medium — message length leaks", bx + 0.26, y + 0.26, 4.15,
     0.24, size=9, color=FAIL, bold=True)
text(s, "Config.OMEMO_PADDING = false, so ciphertext length tracks plaintext "
        "length closely. Where the plausible message set is small, an observer can "
        "infer content from size alone without attacking the cryptography.",
     bx + 0.26, y + 0.52, 4.15, 0.9, size=9.5, color=BODY, spacing=1.28)

text(s, "Anonymity option", bx, y + 1.68, 4.69, 0.3, size=13, color=INK, bold=True)
text(s, "The brief asks for optional anonymous communication. Two routes exist and "
        "neither was enabled here:\n\n"
        "Conversations supports routing over Tor via Orbot, which hides the network "
        "location of the client from the server. And XMPP supports SASL ANONYMOUS, "
        "which Openfire was explicitly configured to refuse — accounts in this "
        "deployment are deliberately attributable.\n\n"
        "Those two choices pull in opposite directions, and a deployment has to pick "
        "one and say which.",
     bx, y + 2.02, 4.69, 2.68, size=10.2, color=BODY, spacing=1.30)
foot(s, "evidence\\intercept\\xmpp-plaintext-stanzas.log")
notes(s, "Anonymity and accountability are in genuine tension. Saying which one "
         "this deployment chose, and why, is the deliverable — not enabling both.")

# =====================================================================
# 24  FINDINGS
# =====================================================================
s = new_slide(prs)
y = header(s, "Findings", "Thirteen findings, none critical",
           "Severity reflects exploitability in this deployment: an issue needing root on "
           "an unlocked device ranks below one the server operator can exploit — because "
           "here the server is the adversary the design exists to resist.")

rows = [("#", "Severity", "Area", "Finding"),
        ("01", "High", "Storage", "Account password stored in cleartext in the app database"),
        ("02", "High", "Key mgmt", "OMEMO identity private key + 100 prekeys stored unprotected (Frida-confirmed)"),
        ("03", "Medium", "Storage", "Local message database is not encrypted by the application"),
        ("04", "Medium", "Network", "Network security config trusts user CAs and permits cleartext"),
        ("05", "Medium", "Voice", "Call media encryption not bound to a verified identity by default"),
        ("06", "Medium", "Privacy", "OMEMO payload padding disabled, leaking message length"),
        ("07", "Medium", "Crypto", "Backup KDF is PBKDF2-HMAC-SHA1 at 1,024 iterations"),
        ("13", "Low-Med", "Mgmt plane", "Openfire admin console served over plaintext HTTP (Burp-confirmed)"),
        ("08", "Low", "Auth", "Server offers SASL PLAIN and no channel binding"),
        ("09", "Low", "Auth", "SCRAM-SHA-1 pinned rather than SCRAM-SHA-256"),
        ("10", "Low", "Files", "File uploads encrypted only when the conversation is"),
        ("11", "Info", "Build", "Assessed artefact is a debug build"),
        ("12", "Info", "Lab PKI", "Lab root CA omits the keyUsage extension")]
table(s, rows, ML, y + 0.02, CONTENT_W, [0.52, 1.12, 1.32, 8.87],
      size=9.8, row_h=0.298, sev_col=1)
foot(s, "Full remediation for each: docs\\security-report.html §13")
notes(s, "FINDING-02 and 13 carry a tool tag: Frida read the identity/message keys "
         "out of the live process, and Burp caught the admin console in plaintext. "
         "FINDING-12 is a defect in our own lab PKI — kept in the record because a CA "
         "that 'works' in one verifier is not a correctly formed CA.")

# =====================================================================
# 25  MONITORING & IR
# =====================================================================
s = new_slide(prs)
y = header(s, "Task 5 — Monitoring and incident response",
           "Detecting attacks you are not allowed to read",
           "A monitoring plan for an end-to-end encrypted service has an unusual "
           "constraint: the operator cannot inspect content, and should not want to. "
           "Detection must work from metadata, authentication events and certificate "
           "state alone.")

rows = [("Signal", "Source", "Why it matters"),
        ("Repeated SASL failures for one JID", "Openfire warn.log",
         "Credential stuffing, or a password changed elsewhere"),
        ("New OMEMO device on a PEP node", "devicelist stanza",
         "The highest-value alert — how key substitution manifests"),
        ("Server certificate fingerprint change", "Scheduled openssl s_client probe",
         "Botched renewal, or interception"),
        ("Cleartext message ratio rising", "Stanza-type counters",
         "Users being downgraded out of encryption"),
        ("Login from a new resource / geo", "Session table",
         "Compensates for the absent second factor"),
        ("Upload host storing low-entropy files", "Entropy sampling",
         "Detects the unencrypted-upload path in FINDING-10")]
table(s, rows, ML, y + 0.04, 7.30, [2.72, 2.10, 2.48], size=9.2, row_h=0.42,
      head_h=0.28)

bx = ML + 7.62
text(s, "Incident response, by scenario", bx, y + 0.06, 4.23, 0.3, size=13,
     color=INK, bold=True)
para(s, [
    ("Server private key compromised — every session used ECDHE, so recorded "
     "traffic stays safe. Revoke, re-issue, restart, and warn users the trust "
     "prompt will reappear.", BODY, False),
    ("User device lost — rotate the account password server-side to invalidate the "
     "stored credential, then remove that device id from the account's OMEMO "
     "device list.", BODY, False),
    ("Unexpected device on an account — treat as key substitution until disproven. "
     "Have the pair compare fingerprints out of band; do not accept the server's "
     "own copy as evidence.", BODY, False),
    ("Server fully compromised — content and call media remain protected. Assume "
     "metadata for the whole window is lost, and treat all future device-list "
     "publications as untrusted.", BODY, False),
], bx, y + 0.44, 4.23, 3.36, size=9.5, spacing=1.26, space_after=8, bullet=True)

panel(s, bx, y + 3.90, 4.23, 0.86, fill=PANEL)
text(s, "The response that actually matters is the second step in each case. "
        "Rotating a certificate is routine; re-establishing fingerprint trust after "
        "a compromise is the step teams skip.",
     bx + 0.24, y + 4.05, 3.75, 0.66, size=9.3, color=BODY, spacing=1.26)
foot(s, "Section 14 of the written report")
notes(s, "The device-list alert is the one to build first. It is the only signal "
         "that catches an attacker who owns the server and is substituting keys.")

# =====================================================================
# 26  USER EDUCATION
# =====================================================================
s = new_slide(prs)
y = header(s, "Task 5 — User education", "Four habits, and the errors people actually hit",
           "Written for users, not administrators, and limited to things that "
           "genuinely change their risk.")

habits = [
    ("Verify a contact once, properly",
     "OMEMO encrypts to whatever key the server hands over. Compare the eight hex "
     "groups in person, or scan the QR code. The app says when this is outstanding."),
    ("Treat a new-device notice as a security event",
     "When a contact adds a device, your client silently begins encrypting to it "
     "too. If they did not just get a new phone, ask before continuing."),
    ("Do not click through certificate warnings",
     "The prompt appears legitimately once, on first connection. If it reappears "
     "on a server you already trusted, the certificate changed — stop and check."),
    ("Encryption is per conversation",
     "It can be turned off. Check the compose field says “Send encrypted message”. "
     "Files follow the conversation's setting — in a cleartext chat, attachments "
     "upload unencrypted."),
]
hy = y + 0.06
for i, (t, d) in enumerate(habits):
    hx = ML + (i % 2) * 4.05
    yy = hy + (i // 2) * 1.26
    panel(s, hx, yy, 3.85, 1.12, fill=PANEL)
    text(s, t, hx + 0.24, yy + 0.15, 3.4, 0.3, size=11.5, color=INK, bold=True,
         spacing=1.12)
    text(s, d, hx + 0.24, yy + 0.46, 3.4, 0.6, size=9.3, color=BODY, spacing=1.24)

bx = ML + 8.25
text(s, "Troubleshooting", bx, y + 0.06, 3.59, 0.3, size=13, color=INK, bold=True)
rows = [("Symptom", "What to do"),
        ("“Server not found”", "Set hostname and port under connection options; the JID stays unchanged"),
        ("Broken padlock on a message", "Have the contact open the chat once so their device republishes prekeys"),
        ("Certificate prompt on a known server", "Do not accept. Verify the fingerprint with the operator first"),
        ("Attachment will not open", "The aesgcm:// key was in the message; ask the sender to resend"),
        ("Contact cannot read your messages", "Their client lacks OMEMO — upgrade it rather than dropping to clear text")]
table(s, rows, bx, y + 0.46, 3.59, [1.45, 2.14], size=8.6, row_h=0.62,
      head_h=0.30)

image(s, shot("14-bob-replied.png"), ML, y + 2.62, 1.85, 1.72,
      caption="Working conversation")
image(s, shot("12-alice-message-sent.png"), ML + 2.00, y + 2.62, 1.85, 1.72,
      caption="Encrypted by default")
image(s, shot("10-alice-chat-opened.png"), ML + 4.05, y + 2.62, 1.85, 1.72,
      caption="Compose hint")
image(s, shot("31-chat-opened-encrypted.png"), ML + 6.10, y + 2.62, 1.85, 1.72,
      caption="Padlock closed")
foot(s, "Section 15 of the written report")
notes(s, "The first two habits carry most of the real-world security. Everything "
         "else is the app doing its job.")

# =====================================================================
# 27  LIMITATIONS + CLOSE
# =====================================================================
s = new_slide(prs)
y = header(s, "Close", "What this assessment does not cover, and how to rebuild it",
           "Stated plainly, so the results are not read as broader than they are.")

para(s, [
    "The DTLS-SRTP media handshake was not captured. The callee's emulator never "
    "presented an incoming-call UI, so the session stopped at propose/ringing. "
    "Section 19's media conclusions come from source inspection, not observed traffic.",
    "Encrypted file transfer was demonstrated cryptographically, not end to end. "
    "Openfire ships without an HTTP File Upload (XEP-0363) component, so no "
    "attachment traversed the live server.",
    "Frida and Burp were run this round. Frida read the live OMEMO keys from the "
    "process (22b); Burp caught the admin console in plaintext (22c). Still "
    "uncovered: dynamic analysis of a release build, and Frida on a non-rooted device.",
    "Only a debug build was assessed. A release build applies R8 shrinking and "
    "ProGuard rules that change the analysis surface.",
    "No cryptographic review of libsignal itself. The Double Ratchet implementation "
    "was treated as trusted; this covers how the app uses it.",
    "Two emulated devices on one host. Real-network conditions and multi-device "
    "accounts with three or more endpoints were not exercised.",
], ML, y + 0.06, 6.85, 3.4, size=10.2, spacing=1.28, space_after=8, bullet=True)

bx = ML + 7.15
text(s, "Reproducing this", bx, y + 0.06, 4.69, 0.3, size=13, color=INK, bold=True)
code(s, [
    ". D:\\SecureMessagingProject\\env.ps1",
    "",
    "# 1. build the client from source",
    "cd src\\Conversations",
    ".\\gradlew.bat assembleConversationsFreeDebug",
    "",
    "# 2. PKI, then start the server",
    "powershell -File labs\\lab4-tls-pki.ps1",
    "tools\\start-openfire.cmd",
    "",
    "# 3. two emulators, install, walk the app",
    "emulator -avd Alice_Pixel -port 5554",
    "emulator -avd Bob_Pixel   -port 5556",
    "",
    "# 4. crypto, TLS, APK and traffic labs",
    "powershell -File labs\\lab1-key-management.ps1",
    "java labs\\CryptoLab.java",
    "powershell -File labs\\lab5-tls-pfs-verify.ps1",
    "powershell -File labs\\lab6-apk-static-analysis.ps1",
    "powershell -File labs\\lab7-wireshark-traffic-analysis.ps1",
    "python labs\\mobsf_scan.py <apk>",
    "",
    "# 5. interception + dynamic instrumentation",
    "python labs\\xmpp_mitm_proxy.py 5333 5222",
    "adb push frida-server /data/local/tmp/ ; adb shell .../frida-server",
    "frida -U -p <pid> -l labs\\frida_omemo_hook.js",
    "# Burp: admin login via proxy 8080 -> HTTP history",
    "",
    "# 6. on-device forensics",
    "python labs\\inspect_db.py history",
], bx, y + 0.44, 4.69, 4.32, size=8.0)

panel(s, ML, y + 3.62, 6.85, 1.42, fill=RGBColor(0xEC, 0xF3, 0xEE))
text(s, "THE RESULT THAT MATTERS", ML + 0.28, y + 3.82, 6.3, 0.24, size=9,
     color=PASS, bold=True)
text(s, "With TLS completely defeated by a proxy holding the server's real private "
        "key, the message content was still unreadable. Transport security and "
        "end-to-end security are genuinely independent here — which is the property "
        "the whole design depends on.",
     ML + 0.28, y + 4.10, 6.3, 0.9, size=11, color=BODY, spacing=1.32)
foot(s, "Every artefact produced by scripts in the project tree")
notes(s, "Close on the headline: the design goal was achieved, the failure is at "
         "rest rather than in motion, and the remediation for that failure is "
         "specific and known.")

# ---------------------------------------------------------------------
os.makedirs(os.path.dirname(OUT), exist_ok=True)
prs.save(OUT)
print("slides : %d" % len(prs.slides.__iter__.__self__._sldIdLst))
print("saved  : %s  (%.1f MB)" % (OUT, os.path.getsize(OUT) / 1024 / 1024))
