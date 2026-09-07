"""
Forensic inspection of the Conversations local database pulled off the device.

Purpose: verify the project requirement "Configure secure encrypted storage on
both client devices and backend systems". This script reports what an attacker
with filesystem access to the app sandbox would actually be able to read.
"""
import sqlite3
import sys
import os

db = sys.argv[1] if len(sys.argv) > 1 else \
    r"D:\SecureMessagingProject\evidence\forensics\alice-history.sqlite"

print("#" * 70)
print("#  LOCAL STORAGE FORENSICS - Conversations 'history' database")
print("#  file : %s" % db)
print("#  size : %d bytes" % os.path.getsize(db))
print("#" * 70)

con = sqlite3.connect(db)
cur = con.cursor()

cur.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
tables = [r[0] for r in cur.fetchall()]
print("\n[1] TABLES PRESENT (%d)" % len(tables))
for t in tables:
    try:
        cur.execute('SELECT COUNT(*) FROM "%s"' % t)
        n = cur.fetchone()[0]
    except sqlite3.Error as e:
        n = "err: %s" % e
    print("    %-32s %s rows" % (t, n))

# ------------------------------------------------------------------
print("\n[2] ACCOUNT ROW - are credentials stored in the clear?")
try:
    cur.execute("PRAGMA table_info(accounts)")
    cols = [c[1] for c in cur.fetchall()]
    print("    columns: %s" % ", ".join(cols))
    cur.execute("SELECT * FROM accounts")
    for row in cur.fetchall():
        for c, v in zip(cols, row):
            s = str(v)
            if len(s) > 68:
                s = s[:68] + "..."
            flag = ""
            if c.lower() in ("password", "pinned_mechanism", "fast_token"):
                flag = "   <-- SENSITIVE"
            print("      %-22s = %s%s" % (c, s, flag))
except sqlite3.Error as e:
    print("    (no accounts table: %s)" % e)

# ------------------------------------------------------------------
print("\n[3] OMEMO / AXOLOTL KEY MATERIAL")
for t in tables:
    if "identities" in t or "session" in t or "prekey" in t or "signed" in t:
        try:
            cur.execute('PRAGMA table_info("%s")' % t)
            cols = [c[1] for c in cur.fetchall()]
            cur.execute('SELECT COUNT(*) FROM "%s"' % t)
            n = cur.fetchone()[0]
            print("    %-28s rows=%-4s cols=%s" % (t, n, ",".join(cols)))
            if n:
                cur.execute('SELECT * FROM "%s" LIMIT 2' % t)
                for row in cur.fetchall():
                    for c, v in zip(cols, row):
                        s = str(v)
                        if len(s) > 60:
                            s = s[:60] + "...(%d chars)" % len(str(v))
                        print("        %-20s = %s" % (c, s))
                    print("        ---")
        except sqlite3.Error as e:
            print("    %s -> %s" % (t, e))

# ------------------------------------------------------------------
print("\n[4] MESSAGE BODIES STORED ON DISK")
try:
    cur.execute("SELECT COUNT(*) FROM messages")
    total = cur.fetchone()[0]
    print("    messages rows: %d" % total)
    cur.execute("SELECT body, encryption FROM messages ORDER BY timeSent DESC LIMIT 10")
    rows = cur.fetchall()
    if not rows:
        print("    (no messages yet)")
    for body, enc in rows:
        # encryption: 0=none 1=pgp 2=decrypted 3=otr 5=axolotl(OMEMO)
        names = {0: "NONE(plaintext)", 1: "PGP", 2: "DECRYPTED", 3: "OTR",
                 4: "AXOLOTL", 5: "AXOLOTL(OMEMO)", 6: "AXOLOTL_FAILED"}
        print("      [%s] %r" % (names.get(enc, enc), (body or "")[:70]))
except sqlite3.Error as e:
    print("    (%s)" % e)

con.close()
print("\n" + "#" * 70)
