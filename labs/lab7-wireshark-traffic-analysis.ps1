# =====================================================================
#  LAB 7 : WIRESHARK / TSHARK TRAFFIC ANALYSIS
#
#  Purpose: prove on the wire that the XMPP c2s session cannot be read
#  in transit. The Android emulator reaches the host as 10.0.2.2, which
#  qemu translates into a real socket on the host loopback, so the whole
#  session is capturable on Npcap's loopback adapter without touching
#  the device's own network stack.
#
#  Capture:
#    dumpcap -i \Device\NPF_Loopback -f "tcp port 5222" -w <pcapng>
#
#  Usage:  powershell -File labs\lab7-wireshark-traffic-analysis.ps1
# =====================================================================
. D:\SecureMessagingProject\env.ps1

$TSHARK   = "C:\Program Files\Wireshark\tshark.exe"
$CAPINFOS = "C:\Program Files\Wireshark\capinfos.exe"
$PCAP     = "D:\SecureMessagingProject\evidence\pcap\xmpp-tls-loopback.pcapng"
$CANARY   = "WIRESHARK-CANARY-5E1A"

$out = New-Object System.Text.StringBuilder
function W([string]$s) { [void]$out.AppendLine($s); Write-Output $s }

W "############################################################"
W "# LAB 7 : WIRESHARK TRAFFIC ANALYSIS OF THE XMPP c2s SESSION"
W ("# tshark  : " + ((& $TSHARK -v 2>$null | Select-Object -First 1) -replace '\s+$',''))
W "# Capture : $PCAP"
W ("# Date    : " + (Get-Date -Format "yyyy-MM-dd HH:mm:ss"))
W "############################################################"
W ""

# ---------------------------------------------------------------------
W "------------------------------------------------------------------------"
W " [1] CAPTURE FILE SUMMARY"
W "------------------------------------------------------------------------"
& $CAPINFOS $PCAP 2>$null |
    Select-String "File name|File type|Number of packets|File size|Data size|Capture duration|First packet time|Last packet time" |
    ForEach-Object { W ("   " + $_.Line.Trim()) }
W ""

# ---------------------------------------------------------------------
W "------------------------------------------------------------------------"
W " [2] PROTOCOL HIERARCHY - what a passive observer actually sees"
W "------------------------------------------------------------------------"
& $TSHARK -r $PCAP -q -z io,phs 2>$null | ForEach-Object { W ("   " + $_) }
W "   Reading: only 4 frames are dissectable as XMPP. Those are the"
W "   pre-encryption prologue. Every frame after the handshake is TLS,"
W "   which Wireshark cannot dissect any further without the keys."
W ""

# ---------------------------------------------------------------------
W "------------------------------------------------------------------------"
W " [3] THE CLEARTEXT PROLOGUE - what IS exposed before STARTTLS"
W "------------------------------------------------------------------------"
W "   XMPP opens in the clear and is upgraded in place by <starttls/>."
W "   These frames are readable, and they are the honest limit of what"
W "   transport encryption can hide:"
W ""
$pro = & $TSHARK -r $PCAP -Y "xmpp" -T fields -e frame.number -e tcp.srcport -e tcp.dstport -e frame.len 2>$null
foreach ($line in $pro) {
    if ($line) {
        $f = $line -split "`t"
        W ("   frame {0,-4}  {1} -> {2}   {3} bytes" -f $f[0], $f[1], $f[2], $f[3])
    }
}
W ""
W "   Server stream:features advertised in that prologue:"
$feat = & $TSHARK -r $PCAP -Y "xmpp && tcp.srcport==5222" -T fields -e text 2>$null | Select-Object -First 1
if ($feat) {
    foreach ($tok in ($feat -split ',')) {
        if ($tok -match 'STARTTLS|MECHANISM|COMPRESSION|REGISTER') { W ("     " + $tok.Trim()) }
    }
}
W ""

# ---------------------------------------------------------------------
W "------------------------------------------------------------------------"
W " [4] TLS HANDSHAKE - the point the session goes dark"
W "------------------------------------------------------------------------"
$hs = & $TSHARK -r $PCAP -Y "tls.handshake.type==1 || tls.handshake.type==2" -T fields -e frame.number -e tls.handshake.type -e tcp.srcport 2>$null
foreach ($line in $hs) {
    if ($line) {
        $f = $line -split "`t"
        $name = if ($f[1] -eq "1") { "ClientHello" } else { "ServerHello" }
        W ("   frame {0,-4}  {1}  (from port {2})" -f $f[0], $name, $f[2])
    }
}
W ""
$sh = & $TSHARK -r $PCAP -Y "tls.handshake.type==2" -V 2>$null
foreach ($l in ($sh | Select-String "Cipher Suite:|Supported Version:")) {
    W ("   " + $l.Line.Trim())
}
W ""
W "   Note the legacy_version field says TLS 1.2 - that is required by"
W "   RFC 8446 for middlebox compatibility. The supported_versions"
W "   extension is authoritative, and it says TLS 1.3."
W ""

# ---------------------------------------------------------------------
W "------------------------------------------------------------------------"
W " [5] AFTER THE HANDSHAKE - application data only"
W "------------------------------------------------------------------------"
# TLS 1.3 hides the real content type inside the encrypted record, so the
# outer type Wireshark exposes is tls.record.opaque_type, not content_type.
$appFilter = "tls.record.opaque_type==23 || tls.record.content_type==23"
$appRecs = & $TSHARK -r $PCAP -Y $appFilter -T fields -e frame.number -e tls.record.length 2>$null
$n = 0; $bytes = 0
foreach ($line in $appRecs) {
    if ($line) {
        $f = $line -split "`t"
        $n++
        foreach ($len in ($f[1] -split ',')) { if ($len -match '^\d+$') { $bytes += [int]$len } }
    }
}
W ("   Application Data records : {0}" -f $n)
W ("   Encrypted payload bytes  : {0}" -f $bytes)
W ""
W "   Every XMPP stanza of the session - SASL exchange, roster, presence,"
W "   and the OMEMO message itself - is inside those records. tshark"
W "   reports their length and nothing else."
W ""

# ---------------------------------------------------------------------
W "------------------------------------------------------------------------"
W " [6] THE DECISIVE TEST - search the wire for the plaintext"
W "------------------------------------------------------------------------"
W "   A canary string was typed into the chat and sent while this capture"
W "   was running. If transport encryption works, it is not in the file."
W ""
W ("   Canary sent from the device : `"{0}`"" -f $CANARY)
$hit = & $TSHARK -r $PCAP -Y "frame contains `"$CANARY`"" 2>$null
$hitCount = @($hit | Where-Object { $_ }).Count
W ("   Frames containing it        : {0}" -f $hitCount)
if ($hitCount -eq 0) {
    W "   -> PASS. The message text never appears on the wire."
} else {
    W "   -> FAIL. Plaintext recovered from the capture."
}
W ""
W "   The same search for other sensitive strings:"
foreach ($needle in @("AliceLabPass2026!", "SECRET-CANARY-9F2C", "jabber:client", "alice@secure.lab")) {
    $h = & $TSHARK -r $PCAP -Y "frame contains `"$needle`"" 2>$null
    $c = @($h | Where-Object { $_ }).Count
    $verdict = if ($c -eq 0) { "not present" } else { "FOUND in $c frame(s)" }
    W ("     {0,-22} {1}" -f $needle, $verdict)
}
W ""

# ---------------------------------------------------------------------
W "------------------------------------------------------------------------"
W " [7] BYTE-LEVEL VIEW OF ONE APPLICATION DATA RECORD"
W "------------------------------------------------------------------------"
W "   The first 96 bytes of an encrypted record carrying XMPP traffic:"
W ""
# Pick a frame that is purely application data - frames that also carry
# handshake records would show cleartext ServerHello bytes and muddy the point.
$pureApp = & $TSHARK -r $PCAP -Y "($appFilter) && !tls.handshake" -T fields -e frame.number 2>$null |
           Where-Object { $_ } | Select-Object -First 1
if ($pureApp) {
    W ("   (frame {0})" -f $pureApp)
    $hex = & $TSHARK -r $PCAP -Y ("frame.number==" + $pureApp) -x 2>$null
    foreach ($l in ($hex | Select-Object -First 8)) { W ("   " + $l) }
}
W ""
W "   Opaque. There is no structure here for an attacker to work with"
W "   short of the session keys, and those were never transmitted."
W ""

W "############ LAB 7 COMPLETE ############"

Save-Evidence -Name "lab7-wireshark-traffic" -Text $out.ToString()
