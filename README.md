# 🧮 Aventura Matemàtica

Una aplicació web interactiva i divertida per practicar matemàtiques, dissenyada per a nens.

## 🚀 Característiques
- **Sumes, Restes i Multiplicacions**: Diferents modes de joc per practicar diverses operacions.
- **Disseny Premium**: Interfície d'usuari moderna, vibrant i fàcil d'utilitzar.
- **Feedback Interactiu**: Animacions i missatges positius per motivar l'aprenentatge.
- **Puntuació**: Seguiment de punts per gamificar l'experiència.

## 🛠️ Instal·lació local

1. Clonar el repositori:
   ```bash
   git clone https://github.com/tonidonoso-prog/mates.git
   cd mates
   ```

2. Instal·lar les dependències:
   ```bash
   pip install -r requirements.txt
   ```

3. Executar l'aplicació:
   ```bash
   streamlit run app.py
   ```

## 🌐 Desplegament
Aquesta aplicació està optimitzada per ser desplegada a **Streamlit Cloud**.

## 🙏 Crèdits
- Animacions de felicitar: [Noto Emoji Animation](https://googlefonts.github.io/noto-emoji-animation/) de Google, llicència CC BY 4.0.
- Dibuixos per pintar: [OpenMoji](https://openmoji.org/), llicència CC BY-SA 4.0.
- Dibuixos 3D de la portada i dels jocs (el robot no; el lloro de l'anglès sí): [Fluent Emoji](https://github.com/microsoft/fluentui-emoji) de Microsoft, llicència MIT.
- Veu en anglès: gravada amb [Piper](https://github.com/rhasspy/piper) (MIT) i la veu britànica «Cori» (en_GB-cori-high, gravacions de domini públic de Cori Samuel a LibriVox). Es torna a gravar amb `eines/grava_veu.py` quan canvia el contingut.
- Dues paraules en anglès («biscuits» i «pigs»): Piper i la veu en_GB-southern_english_female-medium, entrenada amb el corpus [OpenSLR 83](http://www.openslr.org/83/), llicència CC BY-SA 4.0.
- Veu en català dels «Contes per llegir»: gravada amb Piper i la veu «Ona» (ca_ES-upc_ona-medium), entrenada amb el corpus [UPC Festcat](https://collectivat.cat/asr#upc-festcat-tts-corpora) (Universitat Politècnica de Catalunya), llicència CC BY-SA 3.0 ES. Els MP3 de `web/juego/veu_ca/` es comparteixen amb la mateixa llicència. Es grava amb `eines/grava_veu.py <model> ca`.

- Lletres del joc: [Andika](https://software.sil.org/andika/) (SIL International) i [Lilita One](https://fonts.google.com/specimen/Lilita+One) (Juan Montoreano), llicència SIL Open Font License 1.1 (`web/juego/lletres/`).

## 📱 Sense servidor
La carpeta `web/juego/` és el joc sencer: oberta directament (`index.html`), arrenca sense Streamlit, no demana res a internet i desa el nivell i els rècords al dispositiu (`am_progres`). Només el Kahoot en grup necessita la web. És la base per a l'app d'iOS i Android.

### L'app (`mobil/`)
Embolcall fet amb [Capacitor](https://capacitorjs.com) (MIT): porta `web/juego/` a dins, no demana cap permís i no es connecta a internet. GitHub la compila a cada canvi de la branca `app` i en deixa l'APK de prova i les captures a «Actions». Al navegador es pot provar amb `web/juego/index.html?app=1`.

```bash
cd mobil && npm ci && npx cap sync          # després, Xcode (mobil/ios) o Android Studio (mobil/android)
python3 eines/icones_app.py                 # torna a dibuixar la icona i la pantalla d'arrencada
```

Només a l'app (`APP` a `joc.js`; la web no canvia):
- **Nivell per joc i per operació**, que s'ajusta sol: `REGLA` diu quantes de bones seguides fan pujar i quantes de dolentes fan baixar. Es pot treure a «Per a les famílies».
- **Com va**: últims 7 dies, què li surt bé (8 respostes o més, 85 % bé) i què li costa (5 o més, 60 % o menys). Es guarda a l'aparell (`am_app`), sense noms.
- **Botó del so**, que treu les veus i els efectes (de tot l'aparell).
- **Avui**: uns 5 minuts de tot una mica, a dalt de la portada: operacions, paraules i preguntes que ha fallat, un tema nou (o que fa més de 4 setmanes que no toca) i frases per llegir. Passats 5 minuts no comença cap més bloc.
- **Germans**: fins a 6 nens o nenes al mateix aparell. Cadascú tria un animal (cap nom) i té les seves dades: les del primer, a les claus de sempre; les dels altres, amb un sufix (`am_app@2`). `am_qui` diu qui juga. S'afegeixen i es treuen a «Per a les famílies».

Els textos i les imatges per a les botigues són a `mobil/botigues/`.

## 🔒 Privacitat
L'app no demana cap nom. Cada mòbil o tauleta té un número a l'atzar (guardat al navegador, `am_dispositiu`) i al servidor només hi van aquest número, els punts i els dies jugats.

A l'**anglès**, les lliçons i els contes fets, les estrelles i els dies seguits es queden només en aquell mòbil o tauleta (al navegador, `am_angles`); a l'app només li arriba quantes respostes s'han encertat. La veu en anglès està gravada dins l'app (`web/juego/veu/`), no surt de cap servei de fora.

Al **concurs en grup** (pantalla gran) s'hi entra escanejant un QR, sense escriure res: a cadascú li toca un animal i un color a l'atzar. La partida viu només a la memòria de l'app i no es desa enlloc (ni punts ni classificació); una sala sense moviment desapareix sola al cap de 3 hores. El QR es genera a la mateixa app, sense serveis de tercers, i l'app no envia estadístiques d'ús a Streamlit.
