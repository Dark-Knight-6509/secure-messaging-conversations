"""
=====================================================================
 XMPP TLS-INTERCEPTING PROXY  ("Burp Suite for XMPP")
 Project Task: "Ensure calls/messages remain encrypted between sender
 and receiver with no intermediary decryption" + intercepting proxy
 analysis of the communication channel.

 This is a deliberate, fully-privileged man-in-the-middle:

     Conversations  <--TLS-->  [THIS PROXY]  <--TLS-->  Openfire
                                    |
                              plaintext XMPP
                              written to disk

 The proxy holds the REAL server private key (labs/pki/server.key), so
 the client's certificate check passes and TLS gives us nothing to
 break. Every XMPP stanza is therefore recovered in full cleartext.

 The point of the exercise is what remains unreadable EVEN SO: the
 message bodies are OMEMO <encrypted> blobs, because end-to-end
 encryption is independent of the transport.

 Usage:  python xmpp_mitm_proxy.py [listen_port] [upstream_port]
=====================================================================
"""
import os
import re
import socket
import ssl
import sys
import threading
import time
from datetime import datetime

LISTEN_HOST = "0.0.0.0"
LISTEN_PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 5333
UPSTREAM_HOST = "127.0.0.1"
UPSTREAM_PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 5222

PKI = r"D:\SecureMessagingProject\labs\pki"
SERVER_CRT = os.path.join(PKI, "server.crt")
SERVER_KEY = os.path.join(PKI, "server.key")
CA_CRT = os.path.join(PKI, "ca.crt")

OUT_DIR = r"D:\SecureMessagingProject\evidence\intercept"
os.makedirs(OUT_DIR, exist_ok=True)
LOG_PATH = os.path.join(OUT_DIR, "xmpp-plaintext-stanzas.log")

PROCEED = b"<proceed xmlns='urn:ietf:params:xml:ns:xmpp-tls'/>"
_log_lock = threading.Lock()


def log(direction, data):
    """Append a decrypted XMPP chunk to the transcript."""
    try:
        text = data.decode("utf-8", errors="replace")
    except Exception:
        text = repr(data)
    stamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
    arrow = "C->S" if direction == "c2s" else "S->C"
    with _log_lock:
        with open(LOG_PATH, "a", encoding="utf-8") as fh:
            fh.write("\n[%s] %s  (%d bytes)\n%s\n" % (stamp, arrow, len(data), text))
    # Console: flag the interesting stanzas
    if b"<encrypted" in data or b"axolotl" in data:
        print("  [%s] %s  *** OMEMO <encrypted> stanza (%d bytes) ***" % (stamp, arrow, len(data)))
    elif b"<body" in data:
        print("  [%s] %s  *** PLAINTEXT <body> SEEN (%d bytes) ***" % (stamp, arrow, len(data)))


def pump(src, dst, direction, stop):
    """Relay one direction, logging everything that passes through."""
    try:
        while not stop.is_set():
            try:
                data = src.recv(65535)
            except (ssl.SSLWantReadError, socket.timeout):
                continue
            except OSError:
                break
            if not data:
                break
            log(direction, data)
            try:
                dst.sendall(data)
            except OSError:
                break
    finally:
        stop.set()


def handle(client_sock, addr):
    print("\n[+] client connected from %s" % (addr,))
    server_sock = socket.create_connection((UPSTREAM_HOST, UPSTREAM_PORT))

    # ---- Phase 1: relay cleartext until the client asks for STARTTLS ----
    client_sock.settimeout(15)
    server_sock.settimeout(15)
    buf = b""
    while True:
        try:
            data = client_sock.recv(65535)
        except socket.timeout:
            print("[-] timed out waiting for STARTTLS")
            client_sock.close(); server_sock.close(); return
        if not data:
            client_sock.close(); server_sock.close(); return
        log("c2s", data)
        buf += data

        if b"<starttls" in buf:
            # Do NOT forward the client's starttls. Answer it ourselves,
            # then negotiate our own TLS session with the real server.
            print("[*] client requested STARTTLS -> intercepting")
            client_sock.sendall(PROCEED)
            log("s2c", PROCEED + b"   (injected by proxy)")
            break

        # forward to the real server and pass its reply back
        server_sock.sendall(data)
        try:
            reply = server_sock.recv(65535)
        except socket.timeout:
            reply = b""
        if reply:
            log("s2c", reply)
            client_sock.sendall(reply)

    # ---- Phase 2: bring up TLS with the real server ----
    server_sock.sendall(
        b"<?xml version='1.0'?><stream:stream to='secure.lab' "
        b"xmlns='jabber:client' xmlns:stream='http://etherx.jabber.org/streams' "
        b"version='1.0'>"
    )
    time.sleep(0.6)
    try:
        server_sock.recv(65535)
    except socket.timeout:
        pass
    server_sock.sendall(b"<starttls xmlns='urn:ietf:params:xml:ns:xmpp-tls'/>")
    time.sleep(0.6)
    try:
        server_sock.recv(65535)   # <proceed/>
    except socket.timeout:
        pass

    # The proxy is playing the attacker, so it does not validate the server it
    # is relaying to. (Also note: the lab root CA was generated without an
    # explicit keyUsage extension, and OpenSSL 3.5's strict CA checks reject
    # such a CA with "CA cert does not include key usage extension" - see
    # FINDING-07 in the report. Re-issue the CA with
    # keyUsage = critical, keyCertSign, cRLSign to make it verifiable.)
    up_ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    up_ctx.check_hostname = False
    up_ctx.verify_mode = ssl.CERT_NONE
    server_tls = up_ctx.wrap_socket(server_sock, server_hostname="secure.lab")
    print("[*] upstream TLS established: %s %s"
          % (server_tls.version(), server_tls.cipher()[0]))

    # ---- Phase 3: present the REAL server certificate to the client ----
    down_ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    down_ctx.load_cert_chain(certfile=SERVER_CRT, keyfile=SERVER_KEY)
    client_tls = down_ctx.wrap_socket(client_sock, server_side=True)
    print("[*] downstream TLS established: %s %s"
          % (client_tls.version(), client_tls.cipher()[0]))
    print("[*] full duplex plaintext capture is now running")

    client_tls.settimeout(1.0)
    server_tls.settimeout(1.0)
    stop = threading.Event()
    t1 = threading.Thread(target=pump, args=(client_tls, server_tls, "c2s", stop), daemon=True)
    t2 = threading.Thread(target=pump, args=(server_tls, client_tls, "s2c", stop), daemon=True)
    t1.start(); t2.start()
    while not stop.is_set():
        time.sleep(0.5)
    for s in (client_tls, server_tls):
        try:
            s.close()
        except OSError:
            pass
    print("[-] session closed")


def main():
    open(LOG_PATH, "w", encoding="utf-8").close()
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind((LISTEN_HOST, LISTEN_PORT))
    srv.listen(8)
    print("=" * 66)
    print(" XMPP TLS-INTERCEPTING PROXY")
    print(" listening : %s:%d   ->   upstream %s:%d"
          % (LISTEN_HOST, LISTEN_PORT, UPSTREAM_HOST, UPSTREAM_PORT))
    print(" identity  : %s" % SERVER_CRT)
    print(" transcript: %s" % LOG_PATH)
    print("=" * 66)
    while True:
        c, a = srv.accept()
        threading.Thread(target=handle, args=(c, a), daemon=True).start()


if __name__ == "__main__":
    main()
