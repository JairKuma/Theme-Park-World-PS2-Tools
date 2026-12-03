<div align="center">

# THEME PARK WORLD PS2 TOOLS

**Herramientas de la traducción al castellano de Theme Park World (PS2, PAL)**
**Tools from the Spanish translation of Theme Park World (PS2, PAL)**

Español · English

[![Descargar / Download](https://img.shields.io/badge/Descargar%20parche%20%2F%20Download%20patch-v1.0-2ea44f?logo=github)](https://github.com/JairKuma/Theme-Park-World-PS2-Tools/releases/latest)

</div>

---

## Español

Este repositorio contiene las herramientas de edición usadas para traducir Theme Park World PS2 PAL (SLES-50032, Eng, Fre, Ger) al castellano.

En la carpeta de herramientas (Tools) cada herramienta tiene un texto en español e inglés sobre cómo usarla, para futuras ediciones, ya sea sobre la misma traducción al castellano o incluso para otros idiomas que no se incluyeron en PS2.

### Descarga de la traducción

Los parches (.xdelta) están en **[Releases](https://github.com/JairKuma/Theme-Park-World-PS2-Tools/releases/latest)**, con instrucciones en `LEEME.txt`. Hay dos versiones: la normal (170 voces) y la de voces extra (402 voces).

### Carpetas

| Carpeta | Contenido |
|---|---|
| [Tools/Text](Tools/Text) | Textos del juego (.dat) y textos de PC (.str) |
| [Tools/TPW Signs generator](Tools/TPW%20Signs%20generator) | Creador de carteles de atracciones y puertas |
| [Tools/Textures](Tools/Textures) | Texturas .SSH de PS2 y .WCT de PC |
| [Tools/Audio](Tools/Audio) | Voces del asesor (.SDT / .MAP) |
| [Tools/Screen](Tools/Screen) | Posición de pantalla (PAL) |
| [Tools/Quickbms](Tools/Quickbms) | Scripts de QuickBMS para extraer y reinsertar |
| [Menu textures](Menu%20textures) | Pantallas de carga y de selección de idioma |

### Lista de herramientas utilizadas (orden alfabético)

**Adobe Illustrator Portable:** usado para añadir el texto de las texturas de los menús ("Cargando...") y para el nuevo LangGER, con una forma nueva creada para el castellano.

**Adobe Photoshop CS6 Portable:** usado para limpiar el fondo de "Lang" (FRE, GER, UK) y así obtener uno limpio.

**bfst_decode.py:** decodifica los textos .str del PC (OBJECT_NAMES.str, UITEXT.str...) a un .txt legible. Usado para consultar los nombres oficiales de las atracciones en la versión de PC en español.

**CD_DVD-ROM Generator 2.0 English:** usado para regenerar la ISO.

**Claude:** usado para crear algunas herramientas de edición y para el reverse engineering del formato .SSH, que usa una compresión propia "GM".

**Delta Patcher:** usado para crear los parches .xdelta.

**Ghidra 11.1.2:** usado para ver cómo el juego descomprime y comprime el .SSH GM y cómo lee los .SDT de audio.

**Molly Square font:** la fuente que usa Theme Park World en las pantallas de carga y de selección de idioma.

**Notepad++:** usado para editar spa.dat.

**pantalla_iso.py:** cambia la posición horizontal de la imagen (modo PAL) directamente dentro de la ISO, sin tener que extraer ni reconstruir nada. La versión traducida usa el valor 24 para que la imagen quede centrada en una TV real.

**pantalla_pos.py:** igual que pantalla_iso.py, pero sobre el SLES_500.32 ya extraído de la ISO.

**Python 3.6.8 (32 bits):** versión de Python usada para ejecutar todas las herramientas .py. Algunas necesitan librerías extra (numpy, pillow, scipy, fonttools, opencv-python), indicadas en el LÉEME de cada carpeta.

**QuickBMS:** usado para extraer los archivos .WAD y .SDT, y para volver a compilar los .WAD con los archivos cambiados usando reimport2.

**quitar_texto.py:** quita el texto "Loading..." de los fondos de carga combinando las versiones inglesa, francesa y alemana, para obtener el fondo limpio.

**sdt_extract.py:** extrae los audios .mp2 de un archivo .SDT de PC o de PS2.

**sdt_montar.py:** monta el .SDT de voz del asesor de PS2 sustituyendo por nombre las frases por las versiones en español.

**sdt_ps2_import.py:** mete grabaciones propias (wav, mp3, ogg...) en el .SDT del asesor de PS2 y actualiza su .MAP.

**sdt_ps2_spanish.py:** lee y reconstruye el formato .SDT/.MAP del asesor de PS2 y pasa las voces del PC en español al formato de PS2.

**ssh_gm.py:** convierte las texturas .SSH con compresión "GM" de PS2 a PNG y de PNG a .SSH.

**ssh_gui.py:** ventana sencilla para cambiar la textura de un .SSH usando ssh_gm.py.

**stringtables.php:** en la web https://puo.dy.fi/e/stringtables.php, corrige los offsets del texto ger.dat una vez editado (también se puede usar localmente subiendo el .php a un servidor con PHP).

**tpw_sign.py:** crea los carteles de las atracciones y de las puertas con el mismo estilo que en la versión de PC (basado en el código de OpenTPW).

**tpw_sign_gui.py:** ventana para crear los carteles con tpw_sign.py viendo el resultado al momento y comparándolo con el original de PS2.

**voces_extra.py:** añade al asesor de PS2 voces del PC que PS2 no trae y las engancha a sus mensajes en el SLES_500.32.

**voz_a_mp2.py:** convierte grabaciones al formato de las voces del asesor de PS2 (MPEG-2 Layer II, mono, 22050 Hz, 48 kbps), recorta silencios e iguala el volumen. Necesita ffmpeg con libtwolame.

**wct_decode.py:** convierte las texturas .WCT del PC a PNG.

**xa_extract.py:** extrae los canales de voz de un archivo CD-XA de PS1 (ADVISOR.TPW) a WAV.

### Créditos

- **Ascii:** por los scripts .BMS para extraer los .SDT y por stringtables.php para corregir los offsets del texto.
- **Claude:** reverse engineering y herramientas para editar el juego.
- **Ghidra:** reverse engineering del formato .SSH con compresión GM y del funcionamiento del formato .SDT.
- **Jaime Roca:** se usaron sus voces originales de PC y PS1 para reemplazar las voces alemanas en PS2.
- **Luigi Auriemma:** por QuickBMS y sus scripts para los .WAD.
- **Sander:** por compartir el código de su proyecto [OpenTPW](https://github.com/meneerkrabs/OpenTPW), con el que se hizo la herramienta para crear los carteles de las atracciones y de las puertas con el mismo estilo que en la versión de PC.
- **Sefhriloff:** por probar la posición de pantalla con el parche en la última versión de PCSX2.

---

## English

This repository contains the editing tools used to translate Theme Park World PS2 PAL (SLES-50032, Eng, Fre, Ger) into Spanish.

In the tools folder (Tools) each tool has a text in Spanish and English explaining how to use it, for future edits, either on this same Spanish translation or even for other languages that were not included in the PS2 version.

### Translation download

The patches (.xdelta) are in **[Releases](https://github.com/JairKuma/Theme-Park-World-PS2-Tools/releases/latest)**, with instructions in `README.txt`. There are two versions: the normal one (170 voices) and the extra voices one (402 voices).

### Folders

| Folder | Contents |
|---|---|
| [Tools/Text](Tools/Text) | Game texts (.dat) and PC texts (.str) |
| [Tools/TPW Signs generator](Tools/TPW%20Signs%20generator) | Ride and gate sign creator |
| [Tools/Textures](Tools/Textures) | PS2 .SSH and PC .WCT textures |
| [Tools/Audio](Tools/Audio) | Advisor voices (.SDT / .MAP) |
| [Tools/Screen](Tools/Screen) | Screen position (PAL) |
| [Tools/Quickbms](Tools/Quickbms) | QuickBMS scripts to extract and reimport |
| [Menu textures](Menu%20textures) | Loading screens and language selection screen |

### List of tools used (alphabetical order)

**Adobe Illustrator Portable:** used to add the text of the menu textures ("Cargando...") and for the new LangGER, with a new shape created for Spanish.

**Adobe Photoshop CS6 Portable:** used to clean the background of "Lang" (FRE, GER, UK) to get a clean one.

**bfst_decode.py:** decodes the PC .str texts (OBJECT_NAMES.str, UITEXT.str...) into a readable .txt. Used to look up the official names of the rides in the Spanish PC version.

**CD_DVD-ROM Generator 2.0 English:** used to rebuild the ISO.

**Claude:** used to create some of the editing tools and for the reverse engineering of the .SSH format, which uses a custom "GM" compression.

**Delta Patcher:** used to create the .xdelta patches.

**Ghidra 11.1.2:** used to see how the game decompresses and compresses the .SSH GM textures and how it reads the .SDT audio files.

**Molly Square font:** the font Theme Park World uses on the loading and language selection screens.

**Notepad++:** used to edit spa.dat.

**pantalla_iso.py:** changes the horizontal position of the picture (PAL mode) directly inside the ISO, without extracting or rebuilding anything. The translated version uses the value 24 so the picture is centred on a real TV.

**pantalla_pos.py:** same as pantalla_iso.py, but on the SLES_500.32 already extracted from the ISO.

**Python 3.6.8 (32-bit):** Python version used to run all the .py tools. Some need extra libraries (numpy, pillow, scipy, fonttools, opencv-python), listed in each folder's README.

**QuickBMS:** used to extract the .WAD and .SDT files, and to rebuild the .WAD files with the changed files using reimport2.

**quitar_texto.py:** removes the "Loading..." text from the loading backgrounds by combining the English, French and German versions, to get a clean background.

**sdt_extract.py:** extracts the .mp2 audio from a PC or PS2 .SDT file.

**sdt_montar.py:** builds the PS2 advisor voice .SDT, replacing the lines by name with the Spanish versions.

**sdt_ps2_import.py:** puts your own recordings (wav, mp3, ogg...) into the PS2 advisor .SDT and updates its .MAP.

**sdt_ps2_spanish.py:** reads and rebuilds the PS2 advisor .SDT/.MAP format and converts the Spanish PC voices to the PS2 format.

**ssh_gm.py:** converts PS2 .SSH textures with "GM" compression to PNG and from PNG back to .SSH.

**ssh_gui.py:** simple window to replace the texture of an .SSH using ssh_gm.py.

**stringtables.php:** on the website https://puo.dy.fi/e/stringtables.php, fixes the offsets of the ger.dat text after editing it (it can also be used locally by uploading the .php to a server with PHP).

**tpw_sign.py:** creates the ride and gate signs with the same style as the PC version (based on the OpenTPW code).

**tpw_sign_gui.py:** window to create signs with tpw_sign.py, showing the result instantly and comparing it with the original PS2 sign.

**voces_extra.py:** adds PC voices that the PS2 version does not have to the PS2 advisor and links them to their messages in the SLES_500.32.

**voz_a_mp2.py:** converts recordings to the PS2 advisor voice format (MPEG-2 Layer II, mono, 22050 Hz, 48 kbps), trims silences and evens out the volume. Needs ffmpeg with libtwolame.

**wct_decode.py:** converts PC .WCT textures to PNG.

**xa_extract.py:** extracts the voice channels of a PS1 CD-XA file (ADVISOR.TPW) to WAV.

### Credits

- **Ascii:** for the .BMS scripts to extract the .SDT files and for stringtables.php to fix the text offsets.
- **Claude:** reverse engineering and tools to edit the game.
- **Ghidra:** reverse engineering of the .SSH format with GM compression and of how the .SDT format works.
- **Jaime Roca:** his original PC and PS1 voices were used to replace the German voices on PS2.
- **Luigi Auriemma:** for QuickBMS and its .WAD scripts.
- **Sander:** for sharing the code of his [OpenTPW](https://github.com/meneerkrabs/OpenTPW) project, which was used to make the tool that creates the ride and gate signs with the same style as the PC version.
- **Sefhriloff:** for testing the screen position with the patch on the latest version of PCSX2.

---

<div align="center">

Si te ha gustado el proyecto y quieres apoyarme, puedes invitarme a un café en Ko-fi.
If you enjoyed the project and want to support me, you can buy me a coffee on Ko-fi.

[![Ko-fi](https://img.shields.io/badge/Ko--fi-Apóyame%20%2F%20Support%20me-FF5E5B?logo=ko-fi&logoColor=white)](https://ko-fi.com/hdflsite)

</div>
