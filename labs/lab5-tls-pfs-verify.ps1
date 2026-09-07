# =====================================================================
#  LAB 5 - LIVE TLS / PERFECT FORWARD SECRECY VERIFICATION
#  Project Task 6 - "Set up TLS for all client-server communications"
#                   "Implement Perfect Forward Secrecy (PFS)"
#
#  Probes the RUNNING Openfire server with OpenSSL s_client and records
#  what is actually negotiated on the wire - not what the config claims.
#
#  Ports: 5222 = XMPP c2s with STARTTLS,  5223 = direct (implicit) TLS
#
#  NOTE ON PARSING: OpenSSL 3.5's s_client prints a compact summary
#  ("New, TLSv1.3, Cipher is TLS_AES_256_GCM_SHA384") rather than the
#  classic "SSL-Session:" block, so that is what is matched below.
# =====================================================================
. D:\SecureMessagingProject\env.ps1
$PKI = "D:\SecureMessagingProject\labs\pki"
Set-Location $PKI
$H = "localhost"

function Invoke-SClient([string]$sslArgs) {
    cmd /c "echo Q | `"$OPENSSL`" s_client $sslArgs > _o.txt 2> _e.txt" | Out-Null
    return ((Get-Content "$PKI\_o.txt" -Raw) + "`n" + (Get-Content "$PKI\_e.txt" -Raw))
}
function Get-Negotiated([string]$txt) {
    if ($txt -match 'New,\s*(TLSv[0-9.]+),\s*Cipher is\s*(\S+)') {
        return @{ ok = ($matches[2] -ne '(NONE)'); proto = $matches[1]; cipher = $matches[2] }
    }
    return @{ ok = $false; proto = "-"; cipher = "-" }
}
function Rule([string]$t) { Write-Output ""; Write-Output ("-" * 72); Write-Output "  $t"; Write-Output ("-" * 72) }

Write-Output "############################################################"
Write-Output "#  LAB 5 : LIVE TLS + PFS VERIFICATION AGAINST OPENFIRE 4.9.2"
Write-Output "#  Target : $H  (XMPP domain secure.lab)"
Write-Output "#  Date   : $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')"
Write-Output "############################################################"

# ---------------------------------------------------------------------
Rule "[1] STARTTLS ON THE XMPP c2s PORT 5222"
Write-Output "  Plain XMPP starts in cleartext and is upgraded by <starttls/>."
$txt = Invoke-SClient "-connect ${H}:5222 -starttls xmpp -xmpphost secure.lab -CAfile ca.crt"
$n = Get-Negotiated $txt
Write-Output ""
Write-Output "     Negotiated protocol : $($n.proto)"
Write-Output "     Negotiated cipher   : $($n.cipher)"
($txt -split "`n" | Where-Object { $_ -match 'Verify return code|^subject=|^issuer=' }) | Select-Object -First 3 | ForEach-Object { "     " + $_.Trim() }

# ---------------------------------------------------------------------
Rule "[2] DIRECT TLS ON PORT 5223"
$txt = Invoke-SClient "-connect ${H}:5223 -CAfile ca.crt"
$n = Get-Negotiated $txt
Write-Output "     Negotiated protocol : $($n.proto)"
Write-Output "     Negotiated cipher   : $($n.cipher)"
($txt -split "`n" | Where-Object { $_ -match 'Verify return code' }) | Select-Object -First 1 | ForEach-Object { "     " + $_.Trim() }

# ---------------------------------------------------------------------
Rule "[3] PROTOCOL VERSION MATRIX - legacy TLS must be REFUSED"
foreach ($v in @("tls1","tls1_1","tls1_2","tls1_3")) {
    $t = Invoke-SClient "-connect ${H}:5223 -$v -CAfile ca.crt"
    $r = Get-Negotiated $t
    if ($r.ok) {
        Write-Output ("     {0,-8} ACCEPTED   {1,-8} {2}" -f $v, $r.proto, $r.cipher)
    } else {
        $why = if ($t -match 'no protocols available') { "disabled in this OpenSSL build" }
               elseif ($t -match 'unsupported protocol|protocol version') { "server refused: unsupported protocol" }
               elseif ($t -match 'handshake failure') { "server refused: handshake failure" }
               else { "refused" }
        Write-Output ("     {0,-8} REFUSED    {1}" -f $v, $why)
    }
}

# ---------------------------------------------------------------------
Rule "[4] PERFECT FORWARD SECRECY - non-PFS suites must be REFUSED"
Write-Output "  A static-RSA suite encrypts the session key TO the server's long-term"
Write-Output "  key. Whoever later obtains that one private key can decrypt every"
Write-Output "  recorded past session. ECDHE derives a throwaway key per session, so"
Write-Output "  a stolen server key cannot unlock yesterday's traffic."
Write-Output ""
$suites = @(
    @{n="AES256-SHA";                  d="TLS_RSA_WITH_AES_256_CBC_SHA  - static RSA, NO PFS"},
    @{n="AES128-SHA";                  d="TLS_RSA_WITH_AES_128_CBC_SHA  - static RSA, NO PFS"},
    @{n="DES-CBC3-SHA";                d="TLS_RSA_WITH_3DES_EDE_CBC_SHA - static RSA + weak 3DES"},
    @{n="ECDHE-RSA-AES128-GCM-SHA256"; d="ECDHE_RSA_AES_128_GCM_SHA256  - PFS + AEAD"},
    @{n="ECDHE-RSA-AES256-GCM-SHA384"; d="ECDHE_RSA_AES_256_GCM_SHA384  - PFS + AEAD"}
)
foreach ($s in $suites) {
    $t = Invoke-SClient "-connect ${H}:5223 -tls1_2 -cipher $($s.n) -CAfile ca.crt"
    $r = Get-Negotiated $t
    $verdict = if ($r.ok) { "NEGOTIATED" } else { "REFUSED   " }
    Write-Output ("     {0}  {1,-30} {2}" -f $verdict, $s.n, $s.d)
}

# ---------------------------------------------------------------------
Rule "[5] EPHEMERAL KEY PROOF - TLS secrets must differ per session"
Write-Output "  Three separate handshakes to the SAME server, dumping the derived"
Write-Output "  TLS 1.3 traffic secrets with -keylogfile. Identical secrets would"
Write-Output "  mean the key exchange is static; different secrets prove PFS."
Write-Output ""
foreach ($i in 1..3) {
    Remove-Item "$PKI\keylog$i.txt" -ErrorAction SilentlyContinue
    Invoke-SClient "-connect ${H}:5223 -CAfile ca.crt -keylogfile keylog$i.txt" | Out-Null
    $line = Get-Content "$PKI\keylog$i.txt" -ErrorAction SilentlyContinue |
            Where-Object { $_ -match '^SERVER_TRAFFIC_SECRET_0' } | Select-Object -First 1
    if ($line) {
        $parts  = $line -split '\s+'
        $secret = $parts[2]
        Write-Output ("     session #{0}  SERVER_TRAFFIC_SECRET_0 = {1}..." -f $i, $secret.Substring(0,56))
    } else {
        Write-Output ("     session #{0}  (no key material captured)" -f $i)
    }
}
$secrets = 1..3 | ForEach-Object {
    (Get-Content "$PKI\keylog$_.txt" -ErrorAction SilentlyContinue |
     Where-Object { $_ -match '^SERVER_TRAFFIC_SECRET_0' } | Select-Object -First 1) -split '\s+' | Select-Object -Last 1
}
$unique = ($secrets | Where-Object { $_ } | Select-Object -Unique).Count
Write-Output ""
Write-Output "     distinct secrets across 3 sessions : $unique of 3"
Write-Output ("     PFS verdict : " + $(if ($unique -eq 3) { "PASS - every session uses fresh key material" } else { "FAIL - key material was reused" }))

# ---------------------------------------------------------------------
Rule "[6] CERTIFICATE CHAIN AS PRESENTED BY THE SERVER"
$txt = Invoke-SClient "-connect ${H}:5223 -showcerts -CAfile ca.crt"
($txt -split "`n" | Where-Object { $_ -match '^\s*\d+\s+s:|^\s*i:|Verify return code|^Verification' }) | ForEach-Object { "     " + $_.Trim() }

Remove-Item "$PKI\_o.txt","$PKI\_e.txt" -ErrorAction SilentlyContinue
Write-Output ""
Write-Output "############ LAB 5 COMPLETE ############"
