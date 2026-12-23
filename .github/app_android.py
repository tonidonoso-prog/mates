"""Dins de l'emulador: obre els 16 jocs a l'app de debò, sona un MP3, el botó «enrere» funciona i el progrés hi és en tornar a obrir."""
import subprocess
import time

from playwright.sync_api import sync_playwright

APP = "cat.aventuramatematica.app"


def adb(*a):
    return subprocess.run(["adb", *a], capture_output=True, check=True).stdout


def captura(nom):
    open(f"captures/android-{nom}.png", "wb").write(adb("exec-out", "screencap", "-p"))


def pagina(p):
    for _ in range(20):
        pid = subprocess.run(["adb", "shell", "pidof", APP], capture_output=True, text=True).stdout.strip()
        if pid:
            break
        time.sleep(1)
    adb("forward", "tcp:9222", f"localabstract:webview_devtools_remote_{pid}")
    b = p.chromium.connect_over_cdp("http://127.0.0.1:9222"); pg = b.contexts[0].pages[0]; pg.locator(".gominola").first.wait_for(timeout=30000); return pg


JOCS = """async () => {
  const espera = (ms) => new Promise((r) => setTimeout(r, ms)), $ = (s) => document.querySelector(s), mal = [];
  const ids = [...document.querySelectorAll("button[data-fa='bloc']")].map((b) => b.dataset.arg);
  for (const id of ids) {
    $(`button[data-fa='bloc'][data-arg='${id}']`).click(); await espera(1200);
    if ($(".graella") || $(".carregant")) mal.push([id, "no s'obre"]);
    const im = [...document.images].filter((i) => i.complete && !i.naturalWidth).map((i) => i.src); if (im.length) mal.push([id, im]);
    let n = 0; while (!$(".graella") && n++ < 6) { window.__enrere(); await espera(500); }
    if (!$(".graella")) { mal.push([id, "no torna"]); break; }
  }
  return [ids.length, mal];
}"""
with sync_playwright() as p:
    captura("portada"); pg = pagina(p)
    n, mal = pg.evaluate(JOCS); print(n, "jocs | mal:", mal); assert n == 16 and not mal
    dur = pg.evaluate("() => new Promise((r) => { const a = new Audio('veu_k/' + window.VEUK.sencers[0] + '.mp3'); a.onloadedmetadata = () => r(a.duration); a.onerror = () => r(0); a.load(); })")
    print("MP3:", dur, "s"); assert dur > .3
    assert pg.evaluate("() => fetch('https://example.com').then(() => 'surt', () => 'tallat')") == "tallat", "l'app pot sortir a internet"
    pg.locator("[data-arg='Concurs']").click(); pg.wait_for_timeout(1200); captura("kahoot")
    adb("shell", "input", "keyevent", "4"); pg.wait_for_timeout(1200); assert pg.locator(".graella").count() == 1, "el botó enrere no torna a la portada"
    pg.locator("[data-arg='Concurs']").click(); pg.locator("[data-arg='Normal']").click(); pg.wait_for_timeout(1500)
    adb("shell", "input", "keyevent", "4"); pg.wait_for_timeout(1000); adb("shell", "input", "keyevent", "4"); time.sleep(3)
    assert APP not in adb("shell", "dumpsys", "activity", "activities").decode().split("ResumedActivity")[1][:200], "enrere a la portada no surt de l'app"
    adb("shell", "am", "force-stop", APP); adb("shell", "am", "start", "-W", "-n", APP + "/.MainActivity"); time.sleep(8)
    pg = pagina(p); assert "Normal" in pg.evaluate("() => localStorage.am_progres"), "no recorda el nivell"
    pg.locator("[data-fa='app_info']").click(); pg.wait_for_timeout(1000); captura("families")
print("APP ANDROID OK")
