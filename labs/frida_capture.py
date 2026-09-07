"""
LAB 9 driver: attach Frida to the running Conversations client, load the
JCA hook, and record everything it reports while a message is sent.

  python frida_capture.py [seconds]

Prints a structured transcript and writes it to
evidence\\logs\\lab9-frida-dynamic.log. Frida-server must already be
running on the emulator and reachable over adb (-U).
"""
import sys
import time
import datetime

import frida

DURATION = int(sys.argv[1]) if len(sys.argv) > 1 else 40
SCRIPT = r"D:\SecureMessagingProject\labs\frida_omemo_hook.js"
LOG = r"D:\SecureMessagingProject\evidence\logs\lab9-frida-dynamic.log"

lines = []


def out(s):
    print(s, flush=True)
    lines.append(s)


hdr = "#" * 66
out(hdr)
out("# LAB 9 : FRIDA DYNAMIC INSTRUMENTATION - LIVE OMEMO KEY MATERIAL")
out("# frida  : %s" % frida.__version__)
out("# target : Conversations (eu.siacs.conversations)")
out("# date   : %s" % datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
out(hdr)
out("")

seen = {"SecretKeySpec": 0, "Cipher": 0, "Mac": 0}
key_hits = []


def on_message(message, data):
    if message.get("type") == "error":
        out("[frida error] %s" % message.get("description"))
        return
    p = message.get("payload", {})
    tag = p.get("tag")
    if tag == "SecretKeySpec":
        seen["SecretKeySpec"] += 1
        role = {128: "OMEMO message / MAC key", 256: "file-transfer key"}.get(
            p["bits"], "")
        out("  [KEY]    %-10s %3d-bit   %s" % (p["algo"], p["bits"], role))
        out("           %s" % p["keyHex"])
        key_hits.append(p)
    elif tag == "CipherInit":
        seen["Cipher"] += 1
        out("  [CIPHER] %-20s %s" % (p["algo"], p["op"]))
    elif tag == "MacInit":
        seen["Mac"] += 1
        out("  [MAC]    %s armed with a key" % p["algo"])
    elif tag == "XmppAxolotlMessage.encrypt":
        out("  [OMEMO]  XmppAxolotlMessage.encrypt() called - a message is being sealed")
    elif tag in ("info", "ready"):
        out("  .. %s" % p.get("msg"))


device = frida.get_usb_device(timeout=10)
# Attach by integer PID. On this emulator's frida-server, both
# enumerate_processes() and spawn() fail trying to stat system_server, but
# attach(pid) skips that path. The app must already be running; the hook is
# init-only (no hot-method override), so attaching to the live process is
# stable. PID is resolved with adb pidof.
import subprocess
ADB = r"D:\Android\Sdk\platform-tools\adb.exe"
pid = int(subprocess.check_output(
    [ADB, "-s", "emulator-5554", "shell", "pidof", "eu.siacs.conversations"]
).decode().strip().split()[0])
out("  resolved Conversations pid = %d" % pid)
session = device.attach(pid)
script = session.create_script(open(SCRIPT, encoding="utf-8").read())
script.on("message", on_message)
script.load()
out("  attached, hooks installed; capturing for %d s - send a message now" % DURATION)
out("")
time.sleep(DURATION)

out("")
out(hdr)
out("# SUMMARY")
out("#   SecretKeySpec builds observed : %d" % seen["SecretKeySpec"])
out("#   AES Cipher operations observed: %d" % seen["Cipher"])
out("#   HMAC operations observed      : %d" % seen["Mac"])
aes128 = [k for k in key_hits if k["bits"] == 128 and "AES" in k["algo"]]
aes256 = [k for k in key_hits if k["bits"] == 256 and "AES" in k["algo"]]
out("#   AES-128 keys recovered        : %d  (OMEMO payload key size)" % len(aes128))
out("#   AES-256 keys recovered        : %d  (file-transfer key size)" % len(aes256))
out("#")
out("#   Every key above was read out of the live process by code running")
out("#   inside it. This is the concrete meaning of FINDING-02/03: the app")
out("#   holds this material unprotected in its own address space.")
out(hdr)

session.detach()

with open(LOG, "w", encoding="utf-8") as fh:
    fh.write("\n".join(lines))
print("\nwritten to %s" % LOG)
