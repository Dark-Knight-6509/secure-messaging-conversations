@echo off
REM ---------------------------------------------------------------
REM  Start Openfire in the foreground so its log is captured.
REM  A .cmd wrapper is used because PowerShell 5.1 mangles the
REM  -D system-property arguments when they are passed through.
REM  AnyDesk already owns TCP 7070, so Openfire's BOSH ports are
REM  moved to 7080/7483 to avoid the clash. XMPP c2s stays on 5222.
REM ---------------------------------------------------------------
set "JAVA_HOME=D:\SecureMessagingProject\tools\jdk21\jdk-21.0.12.1+1"
set "OPENFIRE_HOME=D:\SecureMessagingProject\tools\openfire"

"%JAVA_HOME%\bin\java" -server ^
 -Djdk.tls.ephemeralDHKeySize=matched ^
 -Djsse.SSLEngine.acceptLargeFragments=true ^
 -DopenfireHome="%OPENFIRE_HOME%" ^
 -Dlog4j.configurationFile="%OPENFIRE_HOME%\lib\log4j2.xml" ^
 -Dlog4j2.formatMsgNoLookups=true ^
 -Dopenfire.lib.dir="%OPENFIRE_HOME%\lib" ^
 -jar "%OPENFIRE_HOME%\lib\startup.jar"
