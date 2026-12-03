TEXTURES - PS2 (.SSH) and PC (.WCT) textures
============================================

FILES
- ssh_gm.py   : converts PS2 .SSH textures ("GM" compression) to PNG
                and PNG back to .SSH.
- ssh_gui.py  : window to replace the texture of an .SSH without using
                commands. Needs ssh_gm.py in the same folder.
- wct_decode.py : converts the PC version's .WCT textures to PNG

REQUIREMENTS
  Python 3.6 or newer and:
    pip install numpy pillow

SSH_GUI.PY (recommended)
  1. Open ssh_gui.py with a double click.
  2. "Abrir .ssh" (Open .ssh): select the .ssh (e.g. sign_ger.ssh) and you
     will see what it contains.
  3. "Cargar PNG" (Load PNG): select your new PNG. If it is not the same
     size, it is adjusted.
  4. "Guardar .ssh" (Save .ssh): saves the new .ssh. It is checked
     automatically when finished.
  "Exportar PNG" (Export PNG) saves the contents of the open .ssh as a PNG.
  Double click a preview to see it at full size.

SSH_GM.PY (command line)
  python ssh_gm.py decode file.ssh folder -> extracts the textures as PNG
  python ssh_gm.py encode file.ssh png_folder new.ssh
     -> puts back every PNG named like the texture (e.g. sign_ger.png)

WCT_DECODE.PY
  python wct_decode.py file.wct output.png

NOTES
  The PS2 "GM" format was worked out with Ghidra from the game routine that
  sends the textures to the PS2's video decoder (IPU): it is an image
  compressed like an MPEG-1 frame.