"""Passa una prova de la web (feta per a l'iframe de Streamlit) dins del mode APP, sense servidor:

    python3 tests/en_app.py navegador_classics.py [arguments de la prova després de l'adreça]

Serveix per a classics, logica, recta i llegir. navegador_jocs.py no: compta el joc del micròfon, que a l'app no hi és.
"""
import functools
import http.server
import runpy
import sys
import threading
from pathlib import Path

from playwright.sync_api import Page

ARREL = Path(__file__).resolve().parent.parent


class Mut(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


class Marc:
    """Fa d'iframe: el joc és la pàgina mateixa."""

    def __init__(self, pg):
        self.pg = pg

    def content_frame(self):
        return self.pg.main_frame

    def element_handle(self):
        return self


_espera, _loc = Page.wait_for_selector, Page.locator
Page.locator = lambda self, sel, **k: Marc(self) if sel.startswith("iframe") else _loc(self, sel, **k)
Page.wait_for_selector = lambda self, sel, **k: Marc(self) if sel.startswith("iframe") else _espera(self, sel, **k)
Page.frame_locator = lambda self, sel: self.main_frame
serv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Mut, directory=str(ARREL / "web/juego")))
threading.Thread(target=serv.serve_forever, daemon=True).start()
prova = ARREL / "tests" / sys.argv[1]
sys.path.insert(0, str(prova.parent))
sys.argv = [str(prova), f"http://127.0.0.1:{serv.server_port}/index.html?app=1"] + sys.argv[2:]
runpy.run_path(str(prova), run_name="__main__")
