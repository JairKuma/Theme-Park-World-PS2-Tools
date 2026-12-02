TPW SIGNS GENERATOR
===================

Creates the signs for the rides and park gates with the same style as the
PC version (same fonts, fills, relief and shadows), starting from the .sgn
file inside each PC .wad, and prepares them at the PS2 size (128x64).

The composer is a Python translation of the code of Sander's OpenTPW
project (MIT license): https://github.com/meneerkrabs/OpenTPW

FILES
- tpw_sign.py      : the sign creator (used from the command line).
- tpw_sign_gui.py  : window to create signs, showing the result instantly
                     and comparing it with the original PS2 sign.
- *.TTF            : the fonts used by the game's signs.

REQUIREMENTS
  Python 3.6 or newer and these libraries:
    pip install numpy pillow fonttools scipy
  (scipy is only needed for the outline, thick shadow, stroke and hollow
  letter options).
  To load a PS2 .ssh as a reference in the window, also copy ssh_gm.py
  (Textures folder) into this folder. Without it, the reference can be
  loaded as a PNG.

USING THE WINDOW (recommended)
  1. Open tpw_sign_gui.py with a double click.
  2. "Abrir .wad" (Open .wad): select the ride's PC .wad (extracted with
     QuickBMS and the PC Theme_Park_World_WAD.bms script).
  3. Type the two lines of the sign. The preview updates by itself.
  4. "Cargar referencia" (Load reference): select the PS2 sign_eng /
     sign_ger to compare it below.
  5. Adjust size, position, font, shadow, etc. in the "Línea 1" and
     "Línea 2" (Line 1 / Line 2) tabs.
  6. "Exportar PS2" (Export PS2) saves the sign at 128x64, ready to be put
     into the .ssh.
  "Guardar ajustes" (Save settings) saves each sign's configuration to a
  .json file so you can continue later. "Copiar comando" (Copy command)
  gives the equivalent tpw_sign.py command line.

USING THE COMMAND LINE
  python tpw_sign.py ride.wad "LINE 1" "LINE 2" big.png --ps2 sign_ger.png [options]

  big.png is the PC sign (256x128) and sign_ger.png the PS2 one (128x64).
  An empty line ("") is not drawn. Without options, the sign looks the same
  as in the PC version. To see all the options:
    python tpw_sign.py

  Most used options:
    --ajustar-ancho        narrows and centres the line if it goes off the sides
    --tam1 / --tam2 P      line size in %
    --mover1 / --mover2 N  moves the line down (+) or up (-) N pixels
    --fuente1 / --fuente2  uses another game font for that line
    --sombra1 / --sombra2  adds a shadow (as PS2 did on some signs)

PUTTING THE SIGN INTO THE GAME
  1. Extract the PS2 park .WAD with QuickBMS (JUNGLE, HALLOW, FANTASY,
     SPACE) or DATA.WAD (roller coasters of the Ultimate mode).
  2. Find the ride's folder (rides) and its sign_ger.ssh, or the sign of
     the language you are going to replace.
  3. Put your PNG into the .ssh with ssh_gui.py (Textures folder), or with:
       python ssh_gm.py encode sign_ger.ssh png_folder new_sign_ger.ssh
     (with ssh_gm.py the PNG must be named like the texture, e.g. sign_ger.png)
  4. Reimport the .ssh into the .WAD with reimport2 (see the QuickBMS folder).

  The new .ssh can never be bigger than the original one. If a sign does
  not fit, ssh_gm.py lowers the quality just enough for it to fit.

TIPS
  - Always compare with the PS2 sign_eng / sign_fre / sign_ger: on some
    signs PS2 changed fonts and shadows, and I had to make manual touch-ups
    using this tool.
  - Light fills come out dull; use saturated colours or the light option
    (--luz1 / --luz2).
  - Also check the original's alpha channel (some signs have hollow letters).

FONTS
  BIGLA Big Limbo | BIGLOA Big Limbo hollow | CLUNA/CLUNAB Clunker |
  EGGITAOE EggIt | GARGA/GARGSA/GARGSAI Gargamel | HAUNTAOE Haunt |
  INTRA/INTRAB Intruder | KRELA/KRELAB Krelesanta | LINUPA LinusPlay |
  TANNA/TANNAO Tannarin | YOUNIA Young Itch