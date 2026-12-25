"""Dins de l'emulador: obre els 16 jocs a l'app de debò, sona un MP3, el botó «enrere» funciona i el progrés hi és en tornar a obrir."""
import json
import subprocess
import time
import urllib.request

import websocket

APP = "cat.aventuramatematica.app"


def adb(*a):
    return subprocess.run(["adb", *a], capture_output=True, check=True).stdout


def captura(nom):
    open(f"captures/android-{nom}.png", "wb").write(adb("exec-out", "screencap", "-p"))


class Pagina:
    """La pàgina de dins de l'app, pel protocol de DevTools (Playwright no es pot connectar a un WebView)."""

    def __init__(self):
        for _ in range(20):
            pid = subprocess.run(["adb", "shell", "pidof", APP], capture_output=True, text=True).stdout.strip()
            if pid:
                break
            time.sleep(1)
        adb("forward", "tcp:9222", f"localabstract:webview_devtools_remote_{pid}")
        url = next(t for t in json.load(urllib.request.urlopen("http://127.0.0.1:9222/json")) if t["type"] == "page")["webSocketDebuggerUrl"]
        self.ws = websocket.create_connection(url, timeout=90, suppress_origin=True); self.n = 0
        assert self.fins("document.querySelector('.gominola, .animal')"), "la portada no surt"

    def js(self, codi):
        self.n += 1; self.ws.send(json.dumps({"id": self.n, "method": "Runtime.evaluate", "params": {"expression": codi, "awaitPromise": True, "returnByValue": True, "userGesture": True}}))
        while True:
            r = json.loads(self.ws.recv())
            if r.get("id") == self.n:
                assert "exceptionDetails" not in r["result"], r["result"]["exceptionDetails"]; return r["result"]["result"].get("value")

    def fins(self, codi, s=20):
        for _ in range(s * 4):
            if self.js(f"!!({codi})"):
                return True
            time.sleep(.25)
        return False

    def toca(self, sel, llavors):
        self.js(f'document.querySelector("{sel}").click()'); assert self.fins(llavors), (sel, llavors); time.sleep(.5)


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
captura("portada"); pg = Pagina()
n, mal = pg.js(f"({JOCS})()"); print(n, "jocs | mal:", mal); assert n == 16 and not mal
dur = pg.js("new Promise((r) => { const a = new Audio('veu_k/' + window.VEUK.sencers[0] + '.mp3'); a.onloadedmetadata = () => r(a.duration); a.onerror = () => r(0); a.load(); })")
print("MP3:", dur, "s"); assert dur > .3
assert pg.js("fetch('https://example.com', { mode: 'no-cors' }).then(() => 'surt', () => 'tallat')") == "tallat", "l'app pot sortir a internet"
pg.toca("[data-arg='Concurs']", "document.querySelector('.categories')"); captura("kahoot")
adb("shell", "input", "keyevent", "4"); assert pg.fins("document.querySelector('.graella')", 5), "el botó enrere no torna a la portada"
pg.toca("[data-arg='Concurs']", "document.querySelector('.categories')"); pg.toca("[data-arg='Normal']", "document.querySelector(\"[data-arg='Normal'][aria-pressed='true']\")"); time.sleep(1.5)
adb("shell", "input", "keyevent", "4"); assert pg.fins("document.querySelector('.graella')", 5)
adb("shell", "input", "keyevent", "4"); time.sleep(3)
davant = [x for x in adb("shell", "dumpsys", "activity", "activities").decode().splitlines() if "ResumedActivity" in x]; assert davant and not any(APP in x for x in davant), ("enrere a la portada no surt de l'app", davant)
adb("shell", "am", "force-stop", APP); adb("shell", "am", "start", "-W", "-n", APP + "/.MainActivity"); time.sleep(6)
pg = Pagina(); assert pg.js("JSON.parse(localStorage.am_app || '{}').nv.Concurs.n") == "Normal", "no recorda el nivell"
pg.toca("[data-fa='app_info']", "document.querySelector('.info')"); captura("families")
# germans: el segon comença de zero, i en tornar a obrir l'app pregunta qui juga
pg.toca("[data-fa='qui_afegeix']", "document.querySelectorAll('.animal').length === 12"); pg.toca("[data-arg='guineu']", "document.querySelectorAll('.animal').length === 11"); pg.toca("[data-arg='gos']", "document.querySelectorAll('.animal').length === 2")
pg.toca("[data-arg='@2']", "document.querySelector('.qui-soc img[src*=an_gos]')"); assert not pg.js("localStorage['am_app@2']"); captura("germans")
pg.toca("[data-fa='avui']", "document.querySelector('.avui-que')"); captura("avui")
adb("shell", "am", "force-stop", APP); adb("shell", "am", "start", "-W", "-n", APP + "/.MainActivity"); time.sleep(6)
pg = Pagina(); assert pg.js("document.querySelectorAll('.animal').length") == 2, "no pregunta qui juga"; captura("qui")
pg.toca("[data-arg='']", "document.querySelector('.qui-soc img[src*=an_guineu]')"); assert pg.js("JSON.parse(localStorage.am_app).nv.Concurs.n") == "Normal"
print("APP ANDROID OK")
