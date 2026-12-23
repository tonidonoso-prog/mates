#!/bin/bash
# Obre l'app en un simulador d'iPhone i en un d'iPad, dues vegades, i mira que la portada SURTI (el 23-des-2026 l'iPhone sortia buit i la prova passava).
# Una pantalla llisa ocupa molt poc en PNG; la portada, amb els dibuixos, molt més.
set -uo pipefail
APP=cat.aventuramatematica.app; mkdir -p captures; mal=0
for T in iPhone iPad; do
  ID=$(xcrun simctl list devices available | grep "$T" | head -1 | grep -oE "[0-9A-F-]{36}")
  xcrun simctl boot "$ID"; xcrun simctl bootstatus "$ID" -b >/dev/null
  xcrun simctl install "$ID" dd/Build/Products/Debug-iphonesimulator/App.app
  for V in 1 2; do
    F=captures/ios-$T-$V.png; T0=$(date +%s); xcrun simctl launch "$ID" $APP; ok=0
    while [ $(($(date +%s) - T0)) -lt 150 ]; do
      sleep 3; xcrun simctl io "$ID" screenshot "$F" >/dev/null 2>&1; B=$(stat -f %z "$F")
      if [ "$B" -gt 600000 ]; then ok=1; break; fi
    done
    echo "$T, obertura $V: $([ $ok = 1 ] && echo 'surt la portada' || echo 'BUIDA') als $(($(date +%s) - T0)) s ($B bytes)"
    if [ $ok = 0 ]; then
      mal=1; xcrun simctl spawn "$ID" log show --last 4m --style compact --predicate 'process == "App" OR process CONTAINS "WebContent"' 2>/dev/null | grep -iE "error|fail|crash|terminat|⚡️|JS" | tail -40 | cut -c1-300
    fi
    xcrun simctl terminate "$ID" $APP
  done
  xcrun simctl shutdown "$ID"
done
exit $mal
