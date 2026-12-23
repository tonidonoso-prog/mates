"""Proves de navegador SEMPRE en silenci (21 des 2026). El Toni sentia pels altaveus del Mac la veu, els MP3 i els efectes
(Web Audio) dels jocs que provàvem: «me estás rallando con la música de los juegos que pruebas».
Només cal `import silenci` al principi de cada tests/navegador_*.py: tot navegador que s'obri queda mut
(Chromium amb --mute-audio; a tots, també WebKit: àudio i vídeo muts, Web Audio a volum 0 i la veu del sistema callada)."""
from playwright.sync_api import Browser, BrowserType

JS = """(() => {
  const P = HTMLMediaElement.prototype, pl = P.play;
  P.play = function () { this.muted = true; this.volume = 0; return pl.call(this); };
  // Web Audio: tot el que es connecta als altaveus passa abans per un volum 0. Es fa a connect() i no canviant
  // AudioContext ni destination (a WebKit, destination no es pot redefinir i el joc petava sense dir-ho; verificador 21 des).
  if (window.AudioNode && window.AudioDestinationNode) {
    const con = AudioNode.prototype.connect;
    AudioNode.prototype.connect = function (dest, ...r) {
      if (dest instanceof AudioDestinationNode) {
        const ctx = this.context;
        if (!ctx.__mut) { ctx.__mut = ctx.createGain(); ctx.__mut.gain.value = 0; con.call(ctx.__mut, dest); }
        return con.call(this, ctx.__mut, ...r);
      }
      return con.call(this, dest, ...r);
    };
  }
  try { if (window.SpeechSynthesis) SpeechSynthesis.prototype.speak = () => {}; /* al prototip: a l'objecte, WebKit el pot perdre i sonar */ } catch (e) {}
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
