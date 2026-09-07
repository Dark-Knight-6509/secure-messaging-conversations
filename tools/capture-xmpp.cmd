@echo off
REM ---------------------------------------------------------------
REM  Capture the XMPP c2s session between the Android emulator and
REM  Openfire. The emulator reaches the host as 10.0.2.2, which qemu
REM  translates to a real socket on the host's loopback interface,
REM  so the traffic is visible on Npcap's loopback adapter.
REM  Ports: 5222 STARTTLS c2s, 5223 direct TLS, 5333 the MITM proxy.
REM ---------------------------------------------------------------
"C:\Program Files\Wireshark\dumpcap.exe" -i \Device\NPF_Loopback -f "tcp port 5222 or tcp port 5223 or tcp port 5333" -w "%~1"
