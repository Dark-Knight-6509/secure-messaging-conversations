"""
Point a Conversations account at a specific host/port by editing the
app's own 'accounts' table. Used to route the client through the
TLS-intercepting proxy without fighting the on-screen keyboard.

    python set_account_endpoint.py <db> <hostname> <port>
"""
import sqlite3
import sys

db, host, port = sys.argv[1], sys.argv[2], int(sys.argv[3])
con = sqlite3.connect(db)
cur = con.cursor()
cur.execute("SELECT username, server, hostname, port FROM accounts")
print("before:", cur.fetchall())
cur.execute("UPDATE accounts SET hostname=?, port=?", (host, port))
con.commit()
cur.execute("SELECT username, server, hostname, port FROM accounts")
print("after :", cur.fetchall())
con.close()
