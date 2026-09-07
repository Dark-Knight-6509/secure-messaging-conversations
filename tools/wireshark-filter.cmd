@echo off
REM  Open the XMPP capture in Wireshark with a display filter applied.
REM  A .cmd wrapper is used because the filter contains embedded quotes
REM  that PowerShell's Start-Process argument handling mangles.
REM    wireshark-filter.cmd "<pcap>" "<display filter>"
start "" "C:\Program Files\Wireshark\Wireshark.exe" -r %1 -Y %2
