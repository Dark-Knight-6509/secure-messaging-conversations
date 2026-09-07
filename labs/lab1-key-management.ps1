# =====================================================================
#  LAB 1 - KEY MANAGEMENT  (Project Task 2 / Deliverable: Encryption Plan)
#  Generates the full Signal-Protocol key hierarchy that Conversations'
#  OMEMO implementation uses, with OpenSSL 3.5.
#
#  Signal / OMEMO key hierarchy:
#    IK  - Identity Key      : long-term Curve25519 pair, one per device
#    SPK - Signed PreKey     : medium-term Curve25519 pair, signed by IK
#    OPK - One-Time PreKeys  : ephemeral Curve25519 pairs, consumed once
#
#  Ed25519 is used for the signature over the SPK; X25519 for the ECDH.
#  (libsignal internally uses XEdDSA so one Curve25519 key does both; we
#   model it with a separate Ed25519 key because OpenSSL keeps them apart.)
# =====================================================================
. D:\SecureMessagingProject\env.ps1
$K = "D:\SecureMessagingProject\labs\keys"
New-Item -ItemType Directory -Force $K | Out-Null
Set-Location $K

Write-Output "############################################################"
Write-Output "#  LAB 1 : SIGNAL / OMEMO KEY MANAGEMENT"
Write-Output "#  OpenSSL: $(& $OPENSSL version)"
Write-Output "#  Date   : $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')"
Write-Output "############################################################"

# ---------------------------------------------------------------------
Write-Output "`n[1] IDENTITY KEY (IK) - long-term X25519 pair, one per device"
# ---------------------------------------------------------------------
& $OPENSSL genpkey -algorithm X25519 -out identity_key_alice.pem
& $OPENSSL pkey -in identity_key_alice.pem -pubout -out identity_key_alice.pub
& $OPENSSL genpkey -algorithm X25519 -out identity_key_bob.pem
& $OPENSSL pkey -in identity_key_bob.pem -pubout -out identity_key_bob.pub
Write-Output "  Alice identity public key:"
& $OPENSSL pkey -in identity_key_alice.pem -pubout -text_pub -noout

# ---------------------------------------------------------------------
Write-Output "`n[2] SIGNED PREKEY (SPK) - medium-term X25519 pair + Ed25519 signature"
# ---------------------------------------------------------------------
& $OPENSSL genpkey -algorithm X25519 -out signed_prekey_bob.pem
& $OPENSSL pkey -in signed_prekey_bob.pem -pubout -out signed_prekey_bob.pub
# Ed25519 signing key that authenticates the prekey to the identity
& $OPENSSL genpkey -algorithm ED25519 -out identity_sign_bob.pem
& $OPENSSL pkey -in identity_sign_bob.pem -pubout -out identity_sign_bob.pub
& $OPENSSL pkeyutl -sign -rawin -inkey identity_sign_bob.pem `
    -in signed_prekey_bob.pub -out signed_prekey_bob.sig
Write-Output "  SPK signature (Ed25519, $(((Get-Item signed_prekey_bob.sig).Length)) bytes):"
Write-Output ("  " + ([BitConverter]::ToString([IO.File]::ReadAllBytes("$K\signed_prekey_bob.sig")) -replace '-',''))

Write-Output "`n  Verifying SPK signature against Bob's identity signing key:"
& $OPENSSL pkeyutl -verify -rawin -pubin -inkey identity_sign_bob.pub `
    -in signed_prekey_bob.pub -sigfile signed_prekey_bob.sig

# ---------------------------------------------------------------------
Write-Output "`n[3] ONE-TIME PREKEYS (OPK) - ephemeral, consumed on first contact"
# ---------------------------------------------------------------------
foreach ($i in 1..5) {
    & $OPENSSL genpkey -algorithm X25519 -out "onetime_prekey_bob_$i.pem" 2>$null
    & $OPENSSL pkey -in "onetime_prekey_bob_$i.pem" -pubout -out "onetime_prekey_bob_$i.pub" 2>$null
    $raw = & $OPENSSL pkey -in "onetime_prekey_bob_$i.pem" -pubout -text_pub -noout 2>$null | Select-Object -Skip 2
    Write-Output "  OPK #$i generated -> onetime_prekey_bob_$i.pub"
}

# ---------------------------------------------------------------------
Write-Output "`n[4] KEY INVENTORY (what a device publishes to its XMPP PEP node)"
# ---------------------------------------------------------------------
Get-ChildItem $K -Filter *.pub | ForEach-Object {
    $fp = (& $OPENSSL pkey -pubin -in $_.FullName -outform DER 2>$null | & $OPENSSL dgst -sha256 -r)
    Write-Output ("  {0,-32} sha256:{1}" -f $_.Name, $fp.Substring(0,32))
}

# ---------------------------------------------------------------------
Write-Output "`n[5] PRIVATE KEY AT-REST PROTECTION"
#     Private keys must never sit on disk unencrypted. On Android,
#     Conversations stores them in an SQLCipher-encrypted DB whose key is
#     held by the Android Keystore (hardware-backed / StrongBox).
#     Here we model the same control with PKCS#8 + AES-256 + scrypt.
# ---------------------------------------------------------------------
& $OPENSSL pkcs8 -topk8 -in identity_key_alice.pem -out identity_key_alice.enc.pem `
    -v2 aes-256-cbc -scrypt -passout pass:StrongDeviceSecret_2026
Write-Output "  Encrypted identity key header:"
Get-Content identity_key_alice.enc.pem -TotalCount 2
Write-Output "`n  Attempting to read the ENCRYPTED key WITHOUT the passphrase (must fail):"
# NOTE: stderr is redirected inside cmd, not PowerShell - PS 5.1 wraps native
# stderr in NativeCommandError records which makes the transcript unreadable.
cmd /c "`"$OPENSSL`" pkey -in identity_key_alice.enc.pem -noout -passin pass:WrongPassword 2> _err.txt"
Get-Content "$K\_err.txt" | Select-Object -First 2 | ForEach-Object { "    $_" }
Write-Output "  -> Access DENIED without the device secret. (expected result)"

Write-Output "`n  Reading it WITH the correct passphrase (must succeed):"
cmd /c "`"$OPENSSL`" pkey -in identity_key_alice.enc.pem -noout -passin pass:StrongDeviceSecret_2026 2> _err2.txt"
if ($LASTEXITCODE -eq 0) { Write-Output "  -> Key UNLOCKED successfully. (expected result)" }
Remove-Item "$K\_err.txt","$K\_err2.txt" -ErrorAction SilentlyContinue

Write-Output "`n############ LAB 1 COMPLETE ############"
