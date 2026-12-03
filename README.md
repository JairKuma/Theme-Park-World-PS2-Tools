<div align="center">

----------------THEME PARK WORLD PS2 TOOLS----------------

</div>

Este repositorio contiene herramientas de edición para Theme Park World PS2 PAL (Eng, Fre, Ger)

En el repositorio de las herramientas (tools) verás un texto en español e inglés sobre cómo usar cada herramienta para futuras ediciones ya sea
sobre la misma edición al Castellano o incluso para otros idiomas que no fueron incluidos en PS2.

LISTA DE HERRAMIENTAS UTILIZADAS (ordenadas alfabéticamente)

Adobe Illustrator Portable: Usado para añadir el texto de las texturas de los menús  "Cargando..." para poner el nuevo LangGER 
con una nueva forma creada para el idioma castellano.

Adobe Photoshop CS6 Portable: Usado para limpiar el background de "Lang" (FRE, GER, UK) y así obtener uno limpio.

bfst_decode.py: Decodifica los textos .str del PC (OBJECT_NAMES.str, UITEXT.str...) a un .txt legible. Usado para consultar los nombres oficiales de las atracciones en la versión de PC en español.

CD_DVD-ROM Generator 2.0 English: Usado para regenerar la ISO.

Claude: Usado para crear algunas herramientas de edición y reverse engineering del formato .SSH que usa una compresión custom "GM".

Ghidra 11.1.2: Usado para ver cómo el juego descomprime y comprime el .SSH GM y cómo el juego lee los .SDT de audio.

iso_find_audio.py: Busca en qué archivo y posición de la ISO están guardados los audios de un .SDT.

Molly Square font: La fuente que usa Theme Park World en los archivos de carga y seleccionar lenguaje.

Notepad++: Usado para editar spa.dat.

pantalla_iso.py: Cambia la posición horizontal de la imagen (modo PAL) directamente dentro de la ISO, sin tener que extraer ni reconstruir nada. La versión traducida usa el valor 24 para que la imagen quede centrada en una TV real.

pantalla_pos.py: Cambia la posición horizontal de la imagen en el SLES_500.32 (modo PAL). La versión traducida usa el valor 24 para que la imagen quede centrada en una TV real.

Python 3.6.8 (32 bits): Versión de Python usada para ejecutar todas las herramientas .py. Algunas necesitan librerías extra (numpy, pillow, scipy, fonttools, opencv-python), indicadas en el LÉEME de cada carpeta.

Quickbms: Usado para extraer los archivos .WAD y .SDT, también para volver a compilar los archivos .WAD con los nuevos archivos cambiados usando reimport2.

quitar_texto.py: Quita el texto "Loading..." de los fondos de carga combinando las versiones inglesa, francesa, japonesa y alemana, para obtener el fondo limpio.

sdt_extract.py: Extrae los audios .mp2 de un archivo .SDT de PC o de PS2.

sdt_montar.py: Monta el .SDT de voz del asesor de PS2 sustituyendo por nombre las frases por las versiones en español.

sdt_ps2_import.py: Mete grabaciones propias (wav, mp3, ogg...) en el .SDT del asesor de PS2 y actualiza su .MAP.

sdt_ps2_spanish.py: Lee y reconstruye el formato .SDT/.MAP del asesor de PS2 y pasa las voces del PC en español al formato de PS2.

sgn_info.py: Extrae el .sgn de los .wad de atracciones de PC y muestra su estilo (fuentes, rellenos, sombras).

ssh_gm.py: Convierte las texturas .SSH con compresión "GM" de PS2 a PNG y de PNG a .SSH.

ssh_gui.py: Ventana sencilla para cambiar la textura de un .SSH usando ssh_gm.py.

stringtables.php: En la web de https://puo.dy.fi/e/stringtables.php para corregir los offsets del texto ger.dat una vez fue editado (también es posible usarlo localmente subiendo el .php a tu servidor con PHP)

tpw_sign.py: Crea los carteles de las atracciones y de las puertas con el mismo estilo que en la versión de PC (basado en el código de OpenTPW).

tpw_sign_gui.py: Ventana para crear los carteles con tpw_sign.py viendo el resultado al momento y comparándolo con el original de PS2.

unir_voz.py: Une todas las frases del asesor en un solo MP3 con pausas entre ellas.

voces_extra.py: Añade al asesor de PS2 voces del PC que PS2 no trae y las engancha a sus mensajes en el SLES_500.32.

voz_a_mp2.py: Convierte grabaciones al formato de las voces del asesor de PS2 (MPEG-2 Layer II, mono, 22050 Hz, 48 kbps), recorta silencios e iguala el volumen. Necesita ffmpeg con libtwolame.

wct_decode.py: Convierte las texturas .WCT del PC a PNG.

xa_extract.py: Extrae los canales de voz de un archivo CD-XA de PS1 (ADVISOR.TPW) a WAV.


---------CRÉDITOS---------

Ascii: Por hacer los scripts .BMS para extraer .SDT y por stringtables.php para corregir el offset del texto.

Claude: Reverse engineering y herramientas para editar el juego.

Ghidra: Reverse engineering del formato .SSH con compresión GM y funcionamiento del formato .SDT.

Jaime Roca: Se usó sus voces originales de PC y PS1 para reemplazar las voces alemanas en PS2.

Sander: Por compartir el código de su proyecto OPENTPW con el cual se hizo la herramienta para crear los carteles de las atracciones y de las puertas con el mismo estilo que en la versión de PC.

<div align="center">

Si te ha gustado el proyecto y quieres apoyarme, puedes invitarme a un café en Ko-fi.

[![Ko-fi](https://img.shields.io/badge/Ko--fi-Apóyame-FF5E5B?logo=ko-fi&logoColor=white)](https://ko-fi.com/hdflsite)

</div>



