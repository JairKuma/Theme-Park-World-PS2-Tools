SCREEN - Screen position (PAL, SLES-50032)
==========================================

In the PAL version the picture is shifted to the right: on a real TV part
of the right edge is lost. The game itself sets the position every frame,
which is why OPL's screen adjustment (GSM) does not move it.

These tools change that value in the game's executable.
  - Factory value: 80
  - Value used in the translation: 24 (centred picture, checked on a real TV)
  - Lower value = picture further to the left. Negative numbers allowed.
  - Roughly 3 units = 1 pixel.

REQUIREMENTS
  Python 3.6 or newer. No extra libraries needed.

PANTALLA_ISO.PY (recommended)
  Changes the value directly inside the ISO, without extracting or
  rebuilding anything (it only writes 4 bytes).
    python pantalla_iso.py game.iso          -> shows the current value
    python pantalla_iso.py game.iso 24       -> changes it to 24
    python pantalla_iso.py game.iso 80       -> back to the factory value
  The first time, it saves the original value in game.iso.pos_bak.txt.

PANTALLA_POS.PY
  Does the same, but on the SLES_500.32 already extracted from the ISO
  (useful if you are going to rebuild the ISO anyway). Before changing it,
  it saves a copy as SLES_500.32.bak.
    python pantalla_pos.py SLES_500.32       -> shows the current value
    python pantalla_pos.py SLES_500.32 24    -> changes it to 24

NOTES
  - It only affects the 50 Hz PAL mode.
  - PCSX2 1.6 cannot be used to check it because it always centres the
    picture. To measure it, use PCSX2 2.x with "Show Overscan" enabled or,
    better, a real TV.