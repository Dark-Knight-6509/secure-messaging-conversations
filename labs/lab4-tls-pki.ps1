# =====================================================================
#  LAB 4 - TLS PKI FOR THE XMPP SERVER
#  Project Task 6 - "Set up TLS for all client-server communications"
#                   "Implement Perfect Forward Secrecy (PFS)"
#
#  Builds a two-tier PKI with OpenSSL 3.5 and installs the server
#  identity into Openfire's JKS keystore:
#
#      Secure Messaging Lab Root CA  (RSA-4096, self-signed)
#            |
#            +--  secure.lab  (RSA-2048, server certificate)
#
#  The root CA certificate is also exported in the hashed form Android
#  requires so it can be pushed into the emulator's system trust store.
# =====================================================================
. D:\SecureMessagingProject\env.ps1
$PKI = "D:\SecureMessagingProject\labs\pki"
New-Item -ItemType Directory -Force $PKI | Out-Null
Set-Location $PKI

$DOMAIN   = "secure.lab"
$STOREPW  = "changeit"
$KEYTOOL  = "$env:JAVA_HOME\bin\keytool.exe"

Write-Output "############################################################"
Write-Output "#  LAB 4 : TLS PKI + PERFECT FORWARD SECRECY"
Write-Output "#  OpenSSL : $(& $OPENSSL version)"
Write-Output "#  Domain  : $DOMAIN"
Write-Output "############################################################"

# ---------------------------------------------------------------------
Write-Output "`n[1] ROOT CERTIFICATE AUTHORITY (RSA-4096, 10 years)"
# ---------------------------------------------------------------------
& $OPENSSL genrsa -out ca.key 4096 2>$null
& $OPENSSL req -x509 -new -nodes -key ca.key -sha256 -days 3650 -out ca.crt `
    -subj "/C=IN/ST=Telangana/L=Hyderabad/O=Secure Messaging Lab/OU=PKI/CN=Secure Messaging Lab Root CA"
Write-Output "  Root CA created:"
& $OPENSSL x509 -in ca.crt -noout -subject -issuer -dates

# ---------------------------------------------------------------------
Write-Output "`n[2] SERVER KEY + CSR FOR $DOMAIN (RSA-2048)"
# ---------------------------------------------------------------------
# SANs matter: the Android emulator reaches the host through 10.0.2.2,
# so that address must be in the certificate or TLS verification fails.
@"
[req]
distinguished_name = dn
req_extensions     = v3_req
prompt             = no

[dn]
C  = IN
ST = Telangana
L  = Hyderabad
O  = Secure Messaging Lab
CN = $DOMAIN

[v3_req]
basicConstraints = CA:FALSE
keyUsage         = critical, digitalSignature, keyEncipherment
extendedKeyUsage = serverAuth, clientAuth
subjectAltName   = @alt

[alt]
DNS.1 = $DOMAIN
DNS.2 = *.$DOMAIN
DNS.3 = conference.$DOMAIN
DNS.4 = upload.$DOMAIN
DNS.5 = localhost
IP.1  = 127.0.0.1
IP.2  = 10.0.2.2
"@ | Out-File -FilePath "server.cnf" -Encoding ascii

& $OPENSSL genrsa -out server.key 2048 2>$null
& $OPENSSL req -new -key server.key -out server.csr -config server.cnf
Write-Output "  CSR subject / requested SANs:"
& $OPENSSL req -in server.csr -noout -subject
& $OPENSSL req -in server.csr -noout -text | Select-String -Pattern "DNS:|IP Address:" | ForEach-Object { "   $($_.ToString().Trim())" }

# ---------------------------------------------------------------------
Write-Output "`n[3] CA SIGNS THE SERVER CERTIFICATE (825 days)"
# ---------------------------------------------------------------------
& $OPENSSL x509 -req -in server.csr -CA ca.crt -CAkey ca.key -CAcreateserial `
    -out server.crt -days 825 -sha256 -extfile server.cnf -extensions v3_req 2>$null
Write-Output "  Issued certificate:"
& $OPENSSL x509 -in server.crt -noout -subject -issuer -dates -serial

Write-Output "`n  Chain verification against the root CA:"
& $OPENSSL verify -CAfile ca.crt server.crt

# ---------------------------------------------------------------------
Write-Output "`n[4] PACKAGE AS PKCS#12 AND IMPORT INTO OPENFIRE'S JKS KEYSTORE"
# ---------------------------------------------------------------------
Remove-Item "$PKI\server.p12" -ErrorAction SilentlyContinue
& $OPENSSL pkcs12 -export -out server.p12 -inkey server.key -in server.crt `
    -certfile ca.crt -name $DOMAIN -passout "pass:$STOREPW"
Write-Output "  PKCS#12 bundle contents:"
cmd /c "`"$OPENSSL`" pkcs12 -in server.p12 -info -nokeys -passin pass:$STOREPW -noout 2> _p12.txt"
Get-Content "$PKI\_p12.txt" | Select-Object -First 6 | ForEach-Object { "  $_" }
Remove-Item "$PKI\_p12.txt" -ErrorAction SilentlyContinue

$OFSEC = "D:\SecureMessagingProject\tools\openfire\resources\security"
Copy-Item "$OFSEC\keystore" "$OFSEC\keystore.orig" -Force -ErrorAction SilentlyContinue
Remove-Item "$OFSEC\keystore" -ErrorAction SilentlyContinue

cmd /c "`"$KEYTOOL`" -importkeystore -srckeystore server.p12 -srcstoretype PKCS12 -srcstorepass $STOREPW -destkeystore `"$OFSEC\keystore`" -deststoretype JKS -deststorepass $STOREPW -destkeypass $STOREPW -alias $DOMAIN -noprompt 2> _kt.txt"
Get-Content "$PKI\_kt.txt" | Where-Object { $_ -notmatch 'Warning|migrate' } | ForEach-Object { "  $_" }

Write-Output "`n  Openfire identity keystore now contains:"
cmd /c "`"$KEYTOOL`" -list -keystore `"$OFSEC\keystore`" -storepass $STOREPW 2> nul" | Select-String -Pattern "Your keystore|$DOMAIN|PrivateKeyEntry" | ForEach-Object { "  $($_.ToString().Trim())" }

# Trust the CA in Openfire's client truststore as well
Copy-Item "$OFSEC\client.truststore" "$OFSEC\client.truststore.orig" -Force -ErrorAction SilentlyContinue
cmd /c "`"$KEYTOOL`" -importcert -alias securelabca -file ca.crt -keystore `"$OFSEC\client.truststore`" -storepass $STOREPW -noprompt 2> nul" | Out-Null
Write-Output "  Root CA added to Openfire client truststore."

# ---------------------------------------------------------------------
Write-Output "`n[5] EXPORT ROOT CA IN ANDROID SYSTEM-TRUST-STORE FORMAT"
#     Android names system CA files <subject_hash_old>.0
# ---------------------------------------------------------------------
$hash = (& $OPENSSL x509 -inform PEM -subject_hash_old -in ca.crt -noout).Trim()
& $OPENSSL x509 -in ca.crt -out "$hash.0" -outform PEM
# Android also wants the human-readable text appended to the file
& $OPENSSL x509 -inform PEM -text -in ca.crt -out /dev/null 2>$null
$txt = & $OPENSSL x509 -in ca.crt -noout -text -fingerprint
Add-Content "$hash.0" $txt
Write-Output "  Android system CA file : $hash.0"
Write-Output "  SHA-256 fingerprint    :"
& $OPENSSL x509 -in ca.crt -noout -fingerprint -sha256 | ForEach-Object { "   $_" }

Write-Output "`n############ LAB 4 PKI COMPLETE ############"
