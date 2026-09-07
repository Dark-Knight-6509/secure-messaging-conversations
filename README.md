# Enhancing Security in Messaging Applications — Conversations 2.20.1 (XMPP / OMEMO)

A full security assessment and hardening exercise built around the open-source
[Conversations](https://codeberg.org/iNPUTmice/Conversations) Android XMPP client (version
2.20.1) talking to a self-hosted Openfire 4.9.2 server over a lab PKI.

Everything here is reproducible. Ten labs were run end to end against a real client, a real
server and a real Android emulator; every claim in the report is backed by a log, a packet
capture, a database dump or a screenshot committed in `evidence/`. The assessment produced
**13 findings**, four of which were confirmed dynamically against the running application
rather than inferred from source.

> **Scope.** This is a defensive assessment of software running on hardware I control, in an
> isolated lab, with throwaway accounts. The interception and instrumentation tooling here
> (`labs/xmpp_mitm_proxy.py`, `labs/frida_omemo_hook.js`) exists to demonstrate and measure the
> findings — see [Security notes](#15-security-notes-read-before-reusing-anything-here).

---

## Table of contents

1. [What the assessment set out to do](#1-what-the-assessment-set-out-to-do)
2. [Results at a glance](#2-results-at-a-glance)
3. [Repository layout](#3-repository-layout)
4. [Requirements](#4-requirements)
5. [Building the lab from scratch](#5-building-the-lab-from-scratch)
6. [The environment bootstrap (`env.ps1`)](#6-the-environment-bootstrap-envps1)
7. [Lab 1 — Key management](#7-lab-1--key-management-omemo-key-hierarchy)
8. [Labs 2 & 3 — AES-GCM and HMAC](#8-labs-2--3--aes-gcm-payload-encryption-and-hmac-integrity)
9. [Labs 4 & 5 — TLS PKI and forward secrecy](#9-labs-4--5--tls-pki-and-perfect-forward-secrecy)
10. [The MITM lab — E2EE under full interception](#10-the-mitm-lab--e2ee-under-full-interception)
11. [Lab 6 — APK static analysis](#11-lab-6--apk-static-analysis)
12. [Labs 7–10 — Wireshark, MobSF, Frida, Burp](#12-labs-710--wireshark-mobsf-frida-burp)
13. [Forensics — what is actually on the device](#13-forensics--what-is-actually-on-the-device)
14. [Findings](#14-findings)
15. [Security notes](#15-security-notes-read-before-reusing-anything-here)
16. [Building the deliverables](#16-building-the-deliverables)
17. [Traps and gotchas](#17-traps-and-gotchas-the-parts-that-cost-real-time)
18. [Evidence index](#18-evidence-index)
19. [Licensing and attribution](#19-licensing-and-attribution)

---

## 1. What the assessment set out to do

The brief was to take a real end-to-end encrypted messenger and answer, with evidence, a set of
concrete questions:

| # | Question | Where it is answered |
|---|---|---|
| 1 | How is key material generated, stored and rotated? | Lab 1, Lab 9, forensics |
| 2 | Are messages and files encrypted with AES, and integrity-protected? | Labs 2 & 3 |
| 3 | Is all client–server traffic under TLS, with Perfect Forward Secrecy? | Labs 4 & 5, Lab 7 |
| 4 | Does E2EE actually hold when the transport is fully compromised? | MITM lab |
| 5 | Is storage on the device and server encrypted at rest? | Forensics, Lab 6 |
| 6 | What does the shipped artefact expose? | Labs 6 & 8 |
| 7 | Can the claims be confirmed on a *running* process, not just in source? | Labs 9 & 10 |

An explicit design decision throughout: **prefer observation over assertion**. Where the
configuration and the wire disagree, the wire wins. Lab 5 probes the live server with
`openssl s_client` rather than reading Openfire's config; Lab 7 searches the actual packet
capture for the plaintext; Lab 9 pulls session keys out of the running app's address space.

---

## 2. Results at a glance

| Result | Evidence |
|---|---|
| OMEMO E2EE **held** under a fully-privileged TLS MITM — the proxy saw the session but never the message text | `evidence/intercept/`, `evidence/logs/intercept-canary.log` |
| Canary string sent from the device appeared in **0 of 143** captured frames | `evidence/logs/lab7-wireshark-traffic.log` |
| TLS 1.3 / `TLS_AES_256_GCM_SHA384` negotiated on both 5222 (STARTTLS) and 5223 (direct TLS); TLS 1.0/1.1 refused | `evidence/logs/lab5-tls-pfs.log` |
| Account password recovered **in cleartext** from the app's own SQLite database | `evidence/logs/forensics-local-db.log` |
| 100 unprotected one-time prekeys + identity key readable from the same database | `evidence/forensics/alice-history.sqlite` |
| MobSF security score **25/100**, 22 high-severity findings, StrandHogg task-hijacking exposure | `evidence/apk-analysis/mobsf-report.json` |
| **3 live AES-128 OMEMO payload keys** extracted from the running process with Frida | `evidence/logs/lab9-frida-dynamic.log` |
| Openfire admin credentials captured in the clear on HTTP :9090 with Burp | `evidence/logs/lab10-burp-admin-plaintext.log` |

The headline is deliberately two-sided: **the end-to-end encryption is sound, and the endpoint
is where it falls apart.** Nothing recovered above required breaking any cryptography. It
required access to the device.

---

## 3. Repository layout

```
secure-messaging-conversations/
├─ env.ps1                     # environment bootstrap — dot-source this first
├─ requirements.txt            # Python dependencies
├─ labs/                       # the reproducible labs
│  ├─ lab1-key-management.ps1        # OMEMO key hierarchy with OpenSSL
│  ├─ CryptoLab.java                 # labs 2+3: AES-256-GCM + HMAC-SHA-256
│  ├─ lab4-tls-pki.ps1               # two-tier PKI, JKS keystore install
│  ├─ lab5-tls-pfs-verify.ps1        # live TLS/PFS probing of Openfire
│  ├─ lab6-apk-static-analysis.ps1   # aapt2 / apkanalyzer / apksigner
│  ├─ lab7-wireshark-traffic-analysis.ps1
│  ├─ mobsf_scan.py                  # lab 8, driven through the MobSF REST API
│  ├─ frida_omemo_hook.js            # lab 9, JCA hooks (init-only)
│  ├─ frida_capture.py               # lab 9 driver
│  ├─ xmpp_mitm_proxy.py             # TLS-intercepting XMPP proxy
│  ├─ inspect_db.py                  # local-storage forensics
│  ├─ set_account_endpoint.py        # repoint the client without the on-screen keyboard
│  ├─ keys/                          # lab-generated OMEMO key material  (see §15)
│  ├─ pki/                           # lab-generated CA + server certs    (see §15)
│  └─ files/                         # AES-GCM file-encryption samples
├─ evidence/                   # every result, as produced by the labs
│  ├─ logs/            (14 lab transcripts)
│  ├─ pcap/            (4 captures, incl. the TLS loopback session)
│  ├─ screenshots/     (28 device + tool screenshots)
│  ├─ apk-analysis/    (manifest, permissions, signing, full MobSF JSON)
│  ├─ forensics/       (2 pulled SQLite databases)
│  └─ intercept/       (proxy transcripts)
├─ docs/
│  ├─ security-report.html           # the long-form report (self-contained)
│  ├─ report-template.html           # its styling scaffold
│  └─ Secure-Messaging-Conversations.pptx   # 30-slide deck
├─ tools/                      # helper scripts (the portable toolchain is NOT committed)
└─ artifacts/deck-png/         # the deck rendered to 30 PNGs
```

**Not committed, by design:**

| Path in the original tree | Why it is absent |
|---|---|
| `src/Conversations/` (503 MB) | A pristine upstream checkout at tag `2.20.1`, commit `78de3f7`, with **zero local modifications** — verified with `git status`. Clone it yourself (§5.3) rather than carry a copy. |
| `downloads/` (930 MB) | Third-party installers (JDK, Openfire, cmdline-tools, frida-server). Fetch from source. |
| `tools/jdk*`, `tools/git`, `tools/gradle-home`, `tools/openfire`, `tools/frida-venv` (2 GB) | Vendored portable toolchain. Reconstructed by §5. |

---

## 4. Requirements

### 4.1 Host

Windows 10/11. **No administrator rights are required at any point** — the entire toolchain is
user-scope and portable, which was a hard constraint of this build and shaped several decisions
below (notably the portable Git-for-Windows, used purely to get an OpenSSL 3.5 binary).

Roughly 8 GB of free disk for the toolchain, SDK and emulator images.

### 4.2 Toolchain and exact versions used

| Component | Version | Purpose |
|---|---|---|
| JDK (Temurin) | **21.0.12.1+1** | Build JDK. Conversations 2.20.1 sets `sourceCompatibility = 21`, so ≥21 is mandatory. |
| JDK (Temurin) | 17.0.20.1+1 | Kept only as a fallback for older Android tooling. |
| Android SDK platform | `android-36` | Compile target. |
| Android build-tools | `36.0.0` | `aapt2`, `apksigner`, `apkanalyzer`. |
| Android system image | `android-36 / google_apis / x86_64` | **Must be `google_apis`, not `google_apis_playstore`** — only the former allows `adb root`, without which nothing can be pulled off the device. |
| Openfire | 4.9.2 | XMPP server (c2s 5222 / 5223, admin 9090 / 9091). |
| Portable Git for Windows | 2.55.0 | Ships **OpenSSL 3.5.7**, used for all PKI work. |
| Python | 3.14 | Labs, deck build, forensics. |
| Python | **3.12** | MobSF only — see §17. |
| Wireshark / TShark | 4.6.8 | Lab 7. Requires Npcap with loopback capture. |
| MobSF | 4.5.2 | Lab 8. |
| Frida | **17.17.0** | Lab 9 — version-critical, see §17. |
| Burp Suite Community | 2026.7.3 | Lab 10. |
| Conversations | 2.20.1 (`78de3f7`) | The assessed application. |

### 4.3 Python dependencies

```
pip install -r requirements.txt
```

| Package | Used by |
|---|---|
| `python-pptx` | `tools/build_deck.py`, `tools/deck_kit.py`, `tools/check_overflow.py` |
| `Pillow` | deck image handling |
| `requests` | `labs/mobsf_scan.py` (MobSF REST API) |

Standard-library only: `sqlite3`, `ssl`, `socket`, `threading`, `subprocess`, `json`, `re`.

Additionally, **in a separate Python 3.12 environment**, for lab 8 and the Frida CLI:

```
pip install mobsf frida-tools
```

Optional: `wkhtmltopdf` (MobSF PDF export), Microsoft PowerPoint (for
`tools/export-deck-png.ps1`, which drives it over COM).

---

## 5. Building the lab from scratch

### 5.1 Directory skeleton

The scripts assume `D:\SecureMessagingProject`. If you use a different root, change `$PROJ` at
the top of `env.ps1` — everything else derives from it.

```powershell
mkdir D:\SecureMessagingProject
cd    D:\SecureMessagingProject
mkdir tools, labs, evidence, docs, src, downloads, artifacts
```

### 5.2 Portable toolchain

Download and unpack into `tools\` — no installers, no admin:

* Temurin JDK 21 → `tools\jdk21\jdk-21.0.12.1+1`
* Temurin JDK 17 → `tools\jdk\jdk-17.0.20.1+1`
* PortableGit    → `tools\git`   (this is where `openssl.exe` comes from)
* Openfire ZIP   → `tools\openfire`
* Android `cmdline-tools` → `D:\Android\Sdk\cmdline-tools\latest`

Then the SDK components and the two AVDs:

```powershell
. D:\SecureMessagingProject\env.ps1
sdkmanager "platform-tools" "platforms;android-36" "build-tools;36.0.0" `
           "emulator" "system-images;android-36;google_apis;x86_64"
avdmanager create avd -n Alice_Pixel -k "system-images;android-36;google_apis;x86_64" -d pixel_6
avdmanager create avd -n Bob_Pixel   -k "system-images;android-36;google_apis;x86_64" -d pixel_6
```

Two AVDs are needed because the whole point is observing a conversation *between* two parties.

### 5.3 The application

```powershell
cd D:\SecureMessagingProject\src
git clone https://codeberg.org/iNPUTmice/Conversations.git
cd Conversations
git checkout 78de3f7          # version bump to 2.20.1
.\gradlew assembleConversationsFreeDebug
```

This produces per-ABI APKs under `build\outputs\apk\`. The assessed artefact was
`eu.siacs.conversations-2.20.1-conversations-free-x86_64-debug.apk`, 43.9 MB,
SHA-256 `98355785BF0A6DBE8BB9783853329E882A3C4AA786EC15864655164F4B7D239A` — that hash appears
in the lab 6 and lab 8 logs, so the static analysis is tied to a specific binary.

Building rather than downloading a release was deliberate: it makes the artefact under
assessment byte-identical to something reproducible from source, and it is the reason
FINDING-11 (debug build) exists and is scoped as informational.

### 5.4 Server

`tools\start-openfire.cmd` starts Openfire. Complete the setup wizard at
`http://127.0.0.1:9090` with XMPP domain **`secure.lab`**, then create users `alice` and `bob`.

Openfire's BOSH bind to port 7070 fails on this machine because AnyDesk already owns that port.
It is harmless — nothing in these labs uses BOSH.

Point the emulators at the host: the Android emulator reaches the host loopback as `10.0.2.2`,
so `secure.lab` must resolve there (`labs/emulator-hosts`).

---

## 6. The environment bootstrap (`env.ps1`)

Every shell starts with:

```powershell
. D:\SecureMessagingProject\env.ps1
```

It pins `JAVA_HOME`, `ANDROID_HOME`, `ANDROID_AVD_HOME`, `GRADLE_USER_HOME` and prepends the
portable tools to `PATH`, so the lab never picks up a system JDK or a differently-versioned
`adb`. `GRADLE_USER_HOME` is redirected inside the project so the Gradle cache does not land in
the user profile.

It also defines `Save-Evidence`, which every lab uses to tee its output to
`evidence\logs\<name>.log` with a timestamp header. That single helper is why every log in this
repository has a consistent, dated provenance banner instead of ad-hoc redirection.

---

## 7. Lab 1 — Key management (OMEMO key hierarchy)

```powershell
.\labs\lab1-key-management.ps1
```

Rebuilds the complete Signal-protocol key hierarchy that OMEMO uses, with OpenSSL 3.5.7, so
that the structure the app maintains internally can be inspected in the open:

* **IK** — long-term X25519 identity pair, one per device
* **SPK** — medium-term X25519 pair, **signed by the identity key with Ed25519**
* **OPK** — one-time X25519 prekeys, consumed on first contact

The script does not just generate the keys, it **verifies the signed-prekey signature**
(`Signature Verified Successfully` in the log) — that signature is the whole reason a client can
trust a prekey bundle fetched from an untrusted server. It also demonstrates encrypting an
identity key at rest with AES-256 (`identity_key_alice.enc.pem`), which is precisely the
protection the shipped app does *not* apply (FINDING-02).

**Result:** `evidence/logs/lab1-key-management.log`, keys in `labs/keys/`.

---

## 8. Labs 2 & 3 — AES-GCM payload encryption and HMAC integrity

```powershell
javac -d labs\build labs\CryptoLab.java
java  -cp labs\build CryptoLab
```

Written in Java against **the same JCA API the app uses on Android** (`javax.crypto`,
`AES/GCM/NoPadding`), so the numbers are directly comparable to the shipped implementation
rather than to an idealised reference.

What it establishes:

* AES-256-GCM round-trip with a 128-bit authentication tag — `PASS`.
* **Tamper detection:** flipping a single ciphertext bit makes GCM refuse to decrypt.
* A side-by-side of AES-128 vs AES-256 that resolves an apparent contradiction with the brief.
  The message path uses a **128-bit** key while file transfer uses **256-bit**. This is not an
  oversight: **XEP-0384 (OMEMO v0.3) mandates a 128-bit payload key**, so the message path is
  128-bit *by protocol*. Cross-referenced to `XmppAxolotlMessage.java:114` and
  `HttpUploadConnection.java:129`.
* HMAC-SHA-256 integrity and authentication over the payload.

That distinction matters — reading "AES-128" off a hook and calling it a weakness would have
been wrong, and lab 9 later confirms the 128-bit key on the wire from the live process.

**Result:** `evidence/logs/lab2-3-crypto.log`, samples in `labs/files/`.

---

## 9. Labs 4 & 5 — TLS PKI and Perfect Forward Secrecy

### Lab 4 — build the PKI

```powershell
.\labs\lab4-tls-pki.ps1
```

Two-tier PKI with OpenSSL 3.5.7:

* Root CA — RSA-4096, 10 years, `CN=Secure Messaging Lab Root CA`
* Server key — RSA-2048, `CN=secure.lab`, with SANs covering `secure.lab`, `*.secure.lab`,
  `conference.secure.lab`, `upload.secure.lab`, `localhost`, `127.0.0.1` and **`10.0.2.2`**
  (the emulator's route to the host — without that SAN the client rejects the certificate)
* Chain verified, then packaged as PKCS#12 and imported into Openfire's JKS keystore

### Lab 5 — verify what is actually negotiated

```powershell
.\labs\lab5-tls-pfs-verify.ps1
```

This probes the **running** server with `openssl s_client` instead of trusting the config:

| Port | Mode | Result |
|---|---|---|
| 5222 | STARTTLS | **TLSv1.3**, `TLS_AES_256_GCM_SHA384`, verify code 0 |
| 5223 | Direct TLS | **TLSv1.3**, `TLS_AES_256_GCM_SHA384`, verify code 0 |

Legacy protocol versions are refused. Because TLS 1.3 removed static-RSA key exchange
altogether, every suite it can negotiate is ephemeral — **PFS is structural here, not a
configuration option that might silently regress.**

**Result:** `evidence/logs/lab4-tls-pki.log`, `evidence/logs/lab5-tls-pfs.log`.

---

## 10. The MITM lab — E2EE under full interception

```powershell
python labs\xmpp_mitm_proxy.py
python labs\set_account_endpoint.py <db> 10.0.2.2 5333
```

`labs/xmpp_mitm_proxy.py` is a deliberate, fully-privileged man-in-the-middle — "Burp Suite for
XMPP". It terminates TLS toward the client using a certificate from the lab CA (which the device
trusts, because the CA was installed into its trust store), opens its own TLS session to
Openfire, and logs every stanza in between.

This is the strongest realistic attacker position: **complete transport compromise**, with a
trusted certificate.

Getting the client to talk to it was the fiddly part. Rather than fighting the emulator's
on-screen keyboard, `labs/set_account_endpoint.py` edits the app's own `accounts` table to
repoint hostname and port directly.

**What the proxy saw:** the full XMPP session — stream negotiation, SASL exchange, stanza
routing, message envelopes, who talked to whom and when.

**What it did not see:** the message text. A canary string was sent through the proxy and never
appeared in the transcript. OMEMO's payload key never crosses the transport, so terminating TLS
buys an attacker metadata and nothing else.

That is the central positive result of the assessment, and it is why the findings concentrate on
**storage and the endpoint** rather than on the protocol.

**Result:** `evidence/intercept/xmpp-plaintext-stanzas.log`,
`evidence/intercept/tcp-stream-cleartext-to-tls.log`, `evidence/logs/intercept-canary.log`,
`evidence/logs/intercept-sasl.log`.

---

## 11. Lab 6 — APK static analysis

```powershell
.\labs\lab6-apk-static-analysis.ps1
```

Uses the Android SDK's own tooling — `aapt2`, `apkanalyzer`, `apksigner` — deliberately in
preference to a hosted scanner, so every finding is reproducible offline from an APK built
locally. It extracts the manifest security flags, enumerates all **50 requested permissions**
(flagging the runtime-dangerous ones), and dumps the signing block.

**Result:** `evidence/logs/lab6-apk-static.log` and `evidence/apk-analysis/`
(`manifest.txt`, `permissions.txt`, `signing.txt`, `files.txt`).

---

## 12. Labs 7–10 — Wireshark, MobSF, Frida, Burp

These four labs exist to confirm with independent, industry-standard tooling what the earlier
labs established with hand-built ones.

### Lab 7 — Wireshark / TShark traffic analysis

```powershell
tools\capture-xmpp.cmd            # dumpcap on the loopback adapter
.\labs\lab7-wireshark-traffic-analysis.ps1
```

The capture must be taken on **`\Device\NPF_Loopback`**, not a physical NIC: the emulator
reaches the host as `10.0.2.2`, which qemu translates into a real socket on the *host* loopback.
Capturing inside the emulator yields only Google connectivity checks and no port 5222 traffic at
all.

Over a **143-packet, 81-second** session the analysis walks the protocol hierarchy, isolates the
TLS records, and then does the decisive test — searching the capture for the plaintext:

```
Canary sent from the device : "WIRESHARK-CANARY-5E1A"
Frames containing it        : 0
-> PASS. The message text never appears on the wire.
```

The same search for the account password, a second canary, `jabber:client` and
`alice@secure.lab` also returns nothing: after STARTTLS even the XMPP protocol markers are gone.
The log ends with a hex dump of one application-data record to show there is simply no structure
left to attack.

**Result:** `evidence/logs/lab7-wireshark-traffic.log`,
`evidence/pcap/xmpp-tls-loopback.pcapng`.

### Lab 8 — MobSF static analysis

```powershell
python labs\mobsf_scan.py         # requires MobSF running on 127.0.0.1:8000
```

Driven through the **REST API** rather than clicked through the web UI, so the scan is
reproducible from the command line and diffable between runs.

| Metric | Value |
|---|---|
| Security score | **25 / 100** |
| High-severity | 22 |
| Warnings | 19 |

Headline items: signed with a debug certificate; base config permits cleartext traffic to all
domains; base config trusts user-installed CAs; installable on unpatched Android 6.0
(`minSdk=23`); and **StrandHogg** task-hijacking exposure.

**Result:** `evidence/logs/lab8-mobsf-static.log`,
`evidence/apk-analysis/mobsf-report.json` (full 6.4 MB report),
screenshots `42-` and `43-`.

### Lab 9 — Frida dynamic instrumentation

```powershell
adb shell pidof eu.siacs.conversations
frida -U -p <pid> -l labs\frida_omemo_hook.js -o evidence\logs\lab9-frida-dynamic.log
```

The static findings say the OMEMO key material sits unprotected in the app's own address space.
Lab 9 stops inferring that and **demonstrates it on the live process**, hooking the JCA
primitives the OMEMO path uses (`SecretKeySpec.$init`, `Cipher.init`, `Mac.init`, plus
`XmppAxolotlMessage.encrypt`).

While a message was sent, the hook recovered:

* **3 live AES-128 OMEMO payload keys** (e.g. `d669d256867c25da668c8e6f9b2b47a2`)
* the `AES/GCM/NoPadding` ENCRYPT operations that consumed them
* the HMAC-SHA-256 keys armed alongside them

Note the 128-bit key size — exactly what lab 2/3 predicted from XEP-0384. Static analysis and
dynamic instrumentation agreeing on that detail is what makes the finding solid.

Two constraints shaped the hook, both learned the hard way (§17): it attaches **by integer
PID**, and it is **init/constructor-only** — wrapping a hot method like `Cipher.doFinal`
mid-flight crashes the app.

**Result:** `evidence/logs/lab9-frida-dynamic.log`, screenshot `50-`.

### Lab 10 — Burp Suite interception of the management plane

With Burp Community proxying `127.0.0.1:8080`, a login was submitted to the Openfire admin
console. The console is served over **plaintext HTTP on port 9090**, and although a TLS listener
exists on 9091, 9090 is not redirected to it — so the credential crosses the wire in the clear
and Burp captures it verbatim in `POST /login.jsp`.

This is FINDING-13, and it is the finding that most changes the risk picture: the messaging
plane is TLS 1.3 with sound E2EE, while the plane that *administers* it is unencrypted.

The password in the log is a deliberately-labelled demo string (`P@ssw0rd-PLAINTEXT-DEMO-9090`),
not a real secret — the point is that whatever is typed is recoverable by anyone observing 9090.

**Result:** `evidence/logs/lab10-burp-admin-plaintext.log`, screenshot `51-`.

---

## 13. Forensics — what is actually on the device

```powershell
adb root && adb pull /data/data/eu.siacs.conversations/databases/history evidence\forensics\
python labs\inspect_db.py evidence\forensics\alice-history.sqlite
```

This is the lab that produced the most serious findings, and it needed no exploit at all — only
filesystem access to the app sandbox, which is what a rooted device, a malicious backup or a
forensic extraction gives you.

The `history` database opens **with no key**. Across its 17 tables:

* the `accounts` row holds the XMPP **password in cleartext**
* the `identities` table holds the long-term OMEMO identity key
* `prekeys` holds **100 one-time prekeys**, `signed_prekeys` the signed prekey — all unprotected

Two snapshots are committed, `alice-history.sqlite` and `alice-history-edit.sqlite`, so the
before/after of local message editing can be compared.

**Result:** `evidence/logs/forensics-local-db.log`, `evidence/forensics/`.

---

## 14. Findings

13 findings. Severity is assigned on exploitability in this deployment, not on theoretical worst
case — which is why the OMEMO key exposure is High but explicitly scoped as a
*post-compromise endpoint* capability rather than a remote break.

| ID | Severity | Category | Finding |
|---|---|---|---|
| FINDING-01 | **High** | Storage | Account password stored in cleartext in the app database |
| FINDING-02 | **High** | Key management | OMEMO identity private key and prekeys stored unprotected |
| FINDING-03 | Medium | Storage | Local message database is not encrypted by the application |
| FINDING-04 | Medium | Network | Network security config trusts user CAs and permits cleartext |
| FINDING-05 | Medium | Voice | Call media encryption is not bound to a verified identity by default |
| FINDING-06 | Medium | Privacy | OMEMO payload padding disabled, leaking message length |
| FINDING-07 | Medium | Crypto | Backup encryption uses a weak key-derivation function (PBKDF2) |
| FINDING-08 | Low | Auth | Server offers SASL PLAIN and no channel binding |
| FINDING-09 | Low | Auth | SCRAM-SHA-1 pinned rather than SCRAM-SHA-256 |
| FINDING-10 | Low | Files | File uploads encrypted only when the conversation is encrypted |
| FINDING-11 | Info | Build | Assessed artefact is a debug build |
| FINDING-12 | Info | Lab PKI | Lab root CA omits the `keyUsage` extension |
| FINDING-13 | Low–Medium | Management plane | Openfire admin console served over plaintext HTTP |

FINDING-02 was confirmed dynamically with Frida (lab 9) and FINDING-13 with Burp (lab 10).

FINDING-12 is worth calling out: it is a defect in **this exercise's own PKI**, found when the
MITM proxy rejected the CA. It is reported rather than quietly fixed, because a lab that only
reports other people's mistakes is not being honest about its own.

Full write-ups, with reproduction steps and remediation, are in `docs/security-report.html`.

---

## 15. Security notes (read before reusing anything here)

**The key material in this repository is disposable and was generated solely for this lab.**

`labs/pki/` contains `ca.key`, `server.key` and `server.p12`; `labs/keys/` contains OMEMO
demonstration private keys. They are committed so the labs are byte-for-byte reproducible. They
are:

* generated locally by `lab1-key-management.ps1` and `lab4-tls-pki.ps1`, which regenerate them
  from scratch on every run;
* scoped to the fictitious domain `secure.lab` and `127.0.0.1` / `10.0.2.2`;
* **never used to protect anything real, and never should be.**

Do not install `labs/pki/ca.crt` into a trust store you care about — a CA whose private key is
published can mint a certificate for any name. If you install it into an emulator for the MITM
lab, wipe that emulator afterwards.

Likewise, credentials appearing in `evidence/` (`alice`, `bob`,
`P@ssw0rd-PLAINTEXT-DEMO-9090`, `AliceLabPass2026!`) are throwaway lab values on a local
Openfire instance that no longer exists.

`labs/xmpp_mitm_proxy.py` and `labs/frida_omemo_hook.js` are interception and instrumentation
tools. They were run against software on hardware I control, with accounts I created, on an
isolated loopback network. Pointing them at anyone else's traffic or device is unlawful in most
jurisdictions.

---

## 16. Building the deliverables

### The report

`docs/security-report.html` is a single self-contained file — 17 screenshots are embedded as
base64 data URIs, so it can be opened or handed over with no asset folder. It is styled from
`docs/report-template.html`. Section structure: lab construction, encryption boundaries, key
management, message/file encryption, transport and PFS, E2EE under interception, authentication,
voice, on-device storage, static analysis, privacy/retention, the findings table, monitoring and
incident response, user guidance, reproduction steps, and an explicit statement of what the
assessment does **not** cover.

`tools/pack-report.ps1` handles packaging.

### The deck

```powershell
python tools\build_deck.py          # rebuild the 30-slide deck
python tools\check_overflow.py      # verify nothing runs past the footer
.\tools\export-deck-png.ps1         # render to artifacts/deck-png via PowerPoint COM
```

`docs/Secure-Messaging-Conversations.pptx` is generated, not hand-edited — `tools/build_deck.py`
constructs it with `python-pptx` from the layout primitives in `tools/deck_kit.py`. Editing the
generator rather than the file keeps the deck reproducible and consistent.

`check_overflow.py` exists because python-pptx will happily place text past the bottom of a
slide without complaint; it catches those before the deck ships. `export-deck-png.ps1` drives
PowerPoint over COM to render all 30 slides to `artifacts/deck-png/` so the layout can actually
be looked at rather than assumed. **Run both before shipping the deck.**

> The report and the deck cover the same 13 findings and must be kept in step — when new
> evidence lands, update both, or they start contradicting each other.

Screenshot helpers: `tools/shot.ps1` (device, via adb), `tools/hostshot.ps1` (host window),
`tools/ui.ps1` (UI hierarchy dump).

---

## 17. Traps and gotchas (the parts that cost real time)

Recorded because each of these silently produces a *wrong or empty* result rather than an error.

**Capture the loopback, not the NIC.** The emulator reaches the host as `10.0.2.2`, which qemu
turns into a real socket on the host loopback. Capture on `\Device\NPF_Loopback`. Capturing
inside the emulator gets Google connectivity checks and no port 5222 at all. Npcap here is
installed with `AdminOnly=0`, so `dumpcap` runs without elevation.

**The TLS 1.3 record filter.** Wireshark exposes the outer record type as
`tls.record.opaque_type == 23`. Filtering on `tls.record.content_type == 23` matches **nothing**,
silently.

**The app's stored endpoint persists.** The `accounts` row keeps whatever host/port was last
set, so after any MITM lab the client still points at the proxy on 5333. Reset it before a clean
capture, or lab 7 captures the wrong session:

```powershell
adb shell "sqlite3 <db> 'update accounts set port=5222;'"
```

**MobSF needs Python 3.12.** On 3.14 the `yara-python-dex` dependency has no wheel and its sdist
fails to build. MobSF's web UI requires a login, but the **REST API key is printed at first
startup** — which is why `labs/mobsf_scan.py` drives the API instead. PDF export additionally
needs `wkhtmltopdf`.

**Frida is version-critical on this emulator** (Android 16 / API 37.1):

* Only **frida 17** injects cleanly; frida-server 16.7.19 drops the connection at
  `script.load()`.
* But frida 17 removed the global `Java` bridge from the raw runtime, so driving it from the
  `frida` **Python module** fails with `'Java' is not defined`. The fix that works is the
  **Frida 17 CLI** (`frida.exe` in MobSF's Python 3.12 `Scripts` directory), which bundles the
  Java bridge: `frida -U -p <pid> -l hook.js -o log`.
* On this device `enumerate_processes()` and `spawn()` fail with *"unable to find process with
  name 'system_server'"*. **Attach by integer PID** (`adb shell pidof <pkg>`), never by name.
* Keep hooks **init/constructor-only**. Wrapping a hot method such as `Cipher.doFinal`
  mid-flight crashes the app; hook `SecretKeySpec.$init` / `Cipher.init` / `Mac.init` instead.

**PowerShell 5.1 quoting.** Passing filters or SQL containing embedded quotes through
`Start-Process -ArgumentList` mangles them. Use a small `.cmd` wrapper — hence
`tools/capture-xmpp.cmd` and `tools/wireshark-filter.cmd` — or a hex-byte filter that needs no
quotes at all.

**Use a `google_apis` system image.** `google_apis_playstore` blocks `adb root`, and without
root the forensics and Frida labs are impossible.

**Openfire's BOSH bind to 7070 fails** if another application owns that port (AnyDesk, here).
Harmless — nothing in these labs uses BOSH.

---

## 18. Evidence index

56 files. Every result in the report traces to one of them.

| Path | Contents |
|---|---|
| `evidence/logs/lab1-key-management.log` | OMEMO key hierarchy, SPK signature verified |
| `evidence/logs/lab2-3-crypto.log` | AES-256-GCM round trip, tamper detection, HMAC |
| `evidence/logs/lab4-tls-pki.log` | CA and server certificate issuance, chain verification |
| `evidence/logs/lab5-tls-pfs.log` | Live TLS 1.3 negotiation, protocol matrix |
| `evidence/logs/lab6-apk-static.log` | Manifest flags, 50 permissions, signing |
| `evidence/logs/lab7-wireshark-traffic.log` | 143-frame analysis, canary search, hex dump |
| `evidence/logs/lab8-mobsf-static.log` | MobSF 25/100 summary |
| `evidence/logs/lab9-frida-dynamic.log` | Live AES-128 and HMAC keys from the running app |
| `evidence/logs/lab10-burp-admin-plaintext.log` | Cleartext admin credential on HTTP :9090 |
| `evidence/logs/forensics-local-db.log` | Cleartext password, identity key, 100 prekeys |
| `evidence/logs/intercept-canary.log` | Canary absent from the MITM transcript |
| `evidence/logs/intercept-sasl.log` | SASL exchange as seen by the proxy |
| `evidence/pcap/xmpp-tls-loopback.pcapng` | The analysed TLS session |
| `evidence/pcap/alice.pcap`, `bob.pcap` | Per-endpoint captures |
| `evidence/intercept/*.log` | Full proxy stanza transcripts |
| `evidence/forensics/*.sqlite` | Pulled app databases |
| `evidence/apk-analysis/mobsf-report.json` | Complete MobSF report (6.4 MB) |
| `evidence/screenshots/` | 28 screenshots: setup (01–23), TLS session (30–33), tools (40–51) |

---

## 19. Licensing and attribution

**Conversations** is © Daniel Gultsch and contributors, licensed **GPLv3**, and is *not*
redistributed here — §5.3 clones it from the upstream Codeberg repository. This repository
contains only assessment scripts, evidence produced by running them, and the written analysis.

Third-party tools (Openfire, Wireshark, MobSF, Frida, Burp Suite, the Android SDK, Temurin JDK)
are used under their own licences and are likewise not redistributed.

The assessment targets a locally-built copy of an open-source application on infrastructure
controlled by the author, and is published for educational and defensive purposes.
