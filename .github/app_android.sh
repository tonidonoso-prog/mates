#!/bin/bash
# Arrenca un emulador, instal·la l'app i hi passa .github/app_android.py
set -euo pipefail
sudo chmod 666 /dev/kvm
export ANDROID_AVD_HOME=$HOME/.android/avd; mkdir -p "$ANDROID_AVD_HOME"          # si no, avdmanager i emulator miren carpetes diferents
trap 'tail -30 emulador.log 2>/dev/null || true' ERR
T=$ANDROID_HOME/cmdline-tools/latest/bin; IMG="system-images;android-35;google_apis;x86_64"
(yes || true) | $T/sdkmanager --install "$IMG" emulator platform-tools | tail -2
echo no | $T/avdmanager create avd -n prova -k "$IMG" -d pixel_6 --force
export PATH=$ANDROID_HOME/platform-tools:$PATH; mkdir -p captures
$ANDROID_HOME/emulator/emulator -avd prova -no-window -no-audio -no-boot-anim -no-snapshot -gpu swiftshader_indirect >emulador.log 2>&1 &
sleep 5; $ANDROID_HOME/emulator/emulator -list-avds; pgrep -f qemu >/dev/null || { cat emulador.log; exit 1; }
timeout 300 adb wait-for-device shell 'while [ "$(getprop sys.boot_completed)" != 1 ]; do sleep 2; done'
adb install mobil/android/app/build/outputs/apk/debug/app-debug.apk
adb shell am start -W -n cat.aventuramatematica.app/.MainActivity; sleep 15
python .github/app_android.py
