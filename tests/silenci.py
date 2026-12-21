"""Proves de navegador SEMPRE en silenci (21 des 2026). El Toni sentia pels altaveus del Mac la veu, els MP3 i els efectes
(Web Audio) dels jocs que provàvem: «me estás rallando con la música de los juegos que pruebas».
Només cal `import silenci` al principi de cada tests/navegador_*.py: tot navegador que s'obri queda mut
(Chromium amb --mute-audio; a tots, també WebKit: àudio i vídeo muts, Web Audio a volum 0 i la veu del sistema callada)."""
from playwright.sync_api import Browser, BrowserType

JS = """(() => {
  const P = HTMLMediaElement.prototype, pl = P.play;
  P.play = function () { this.muted = true; this.volume = 0; return pl.call(this); };
  const AC = window.AudioContext || window.webkitAudioContext;
  if (AC) {
    const Mut = function () { const c = new AC(); const g = c.createGain(); g.gain.value = 0; g.connect(c.destination);
      Object.defineProperty(c, "destination", { get: () => g }); return c; };
    window.AudioContext = Mut; window.webkitAudioContext = Mut;
  }
  try { if (window.speechSynthesis) window.speechSynthesis.speak = () => {}; } catch (e) {}
})();"""

_launch = BrowserType.launch


def _launch_mut(self, *a, **k):
    if self.name == "chromium":
        k["args"] = list(k.get("args") or []) + ["--mute-audio"]
    return _launch(self, *a, **k)


_new_context = Browser.new_context


def _new_context_mut(self, *a, **k):
    ctx = _new_context(self, *a, **k)
    ctx.add_init_script(JS)
    return ctx


_new_page = Browser.new_page


def _new_page_mut(self, *a, **k):
    pg = _new_page(self, *a, **k)
    pg.context.add_init_script(JS)
    return pg


BrowserType.launch = _launch_mut
Browser.new_context = _new_context_mut
Browser.new_page = _new_page_mut
