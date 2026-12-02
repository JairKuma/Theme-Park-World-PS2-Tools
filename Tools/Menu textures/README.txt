MENU TEXTURES
=============

Textures of the language selection screen ("Select Language") and of each
park's loading screen ("Loading..." -> "Cargando..."). They are in
FRONTEND.WAD in .TGA and .SSH format.

FILES
- * limpio.png  : backgrounds without text (Fantasy, Hallow, Jungle, Space
  and Lang).
- * spa.png     : the final Spanish textures.
- LangFRE/LangGER/LangUK.ai and Cargando text illustrator.ai : Adobe
  Illustrator files with the texts.
- molly square.TTF : the font the game uses in these menus.
- quitar_texto.py + mascara_texto_eng/fre/ger.png : tool to remove the
  "Loading..." text from the original loading backgrounds.

HOW IT WAS DONE
  1. I installed the Molly Square font so it could be used in Illustrator
     (double click the .TTF -> Install).
  2. I extracted FRONTEND.WAD with QuickBMS (see the QuickBMS folder) and
     converted the .TGA textures to PNG.
  3. Clean backgrounds:
     - Loading screens: quitar_texto.py combines the English, French and
       German versions to recover the background under the text (I used
       the Japanese version manually for the gaps that remained).
     - Language selection: cleaned by hand in Photoshop using the English,
       French, Japanese and German versions.
  4. In Illustrator I opened the background PNG, fitting the artboard to
     the background, and typed the new text with Molly Square over the
     original one. Once it was in the right position, I hid the original
     text using layers (everything is included in the .AI files). For
     "Español" I created a new shape.
  5. I kept only the text and the shapes (without the background),
     converted the text to outlines and saved it as .svg.
  6. I converted the .svg to a transparent PNG (with my website
     https://hdfl.website/svgtopng).
  7. In Photoshop I pasted that PNG over the clean background and saved
     the result.
  8. With ssh_gui.py (Textures folder) I opened the .SSH I wanted to
     replace, loaded the new PNG and saved the new .SSH.
  9. I reimported the files into FRONTEND.WAD with reimport2 (see the
     QuickBMS folder).

QUITAR_TEXTO.PY
  Requirements: Python 3.6 or newer and
    pip install pillow numpy scipy opencv-python
  The three masks must be in the same folder as the script.

    python quitar_texto.py ENG.tga FRE.tga GER.tga output.png [attempt.png]

  ENG/FRE/GER are the same loading texture in the three languages. Wherever
  at least one version shows the background, the real background is used.
  It also creates output_huecos.png, with the parts that could not be
  recovered marked in green. Those gaps are filled automatically, or with
  your own retouch if you pass it as attempt.png.

NOTES
  - Never save the Illustrator .svg with a PNG image inside it: the quality
    ends up terrible. Save only the text and the shapes, with the text
    converted to outlines.
  - Keep the original size of each texture.