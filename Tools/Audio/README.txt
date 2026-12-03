AUDIO - Advisor voices (.SDT / .MAP)
====================================

Tools to extract, convert and build the PS2 advisor voices.
They must all be in the SAME folder (some of them use others).

The PS2 voices are in AUDIO\ADVISOR\<LANGUAGE>\:
  SPCHHD.SDT (the audio) + SPCHSFX.MAP and SPCHBANK.MAP (the index).
In the Spanish version the GERMAN folder was replaced.
Voice format: MPEG-2 Layer II, mono, 22050 Hz, 48 kbps.

REQUIREMENTS
  Python 3.6 or newer and:
    pip install numpy
  ffmpeg and ffprobe reachable from the command line
  (check it with "ffmpeg -version"). For voz_a_mp2.py, ffmpeg must
  include libtwolame (on Windows, the "full" build, e.g. from gyan.dev).

FILES
- sdt_extract.py : extracts the .mp2 files from a PC or PS2 .SDT.
    python sdt_extract.py file.SDT output_folder
    python sdt_extract.py file.SDT --lista        (only shows the table)

- sdt_ps2_spanish.py : reads and rebuilds the PS2 .SDT/.MAP and puts the
  Spanish PC voices into the PS2 .SDT.
    python sdt_ps2_spanish.py PS2.SDT PS2_SPCHSFX.MAP PC_speechHD.SDT OUTPUT

- sdt_montar.py : builds the .SDT, replacing by name every voice that has
  an .mp2 in the given folder (sp_001.mp2...).
    python sdt_montar.py SPCHHD.SDT SPCHSFX.MAP MP2_FOLDER OUTPUT

- voz_a_mp2.py : converts recordings (wav, mp3...) to the game's format,
  trims silences and evens out the volume. The .mp2 name is taken from the
  beginning of the file name (Adds_37 ch28_p065.wav -> Adds_37.mp2).
    python voz_a_mp2.py INPUT_FOLDER OUTPUT_FOLDER [--lufs -19.5] [--presencia 2]

- sdt_ps2_import.py : puts your own recordings straight into the .SDT,
  by name (PS2_1.wav -> PS2_1.mp2).
    python sdt_ps2_import.py SPCHHD.SDT SPCHSFX.MAP WAV_FOLDER OUTPUT

- voces_extra.py : adds new voices that the PS2 version did not have (from
  PC or PS1) and links them to their messages in the executable
  (SLES_500.32).
    1) python voces_extra.py sdt SPCHHD.SDT SPCHSFX.MAP speechHD_PC.SDT OUTPUT [PS1_MP2_FOLDER]
    2) python voces_extra.py exe SLES_500.32 OUTPUT\SPCHHD.SDT new_SLES
  IMPORTANT: the executable is the same for all three languages, so step 1
  must be done for ENGLISH, FRENCH and GERMAN (same new voices in the same
  order). Never mix an SLES with extra voices with a 170-voice .SDT, or the
  other way round: the game freezes.

- xa_extract.py : extracts the PS1 voices (ADVISOR.TPW file, in CD-XA
  format) to WAV. The file must be extracted in RAW mode (2352 bytes per
  sector, e.g. with ISOBuster). In ADVISOR.TPW, Spanish is on channels
  4, 12, 20 and 28.
    python xa_extract.py ADVISOR.TPW FOLDER --channels 4,12,20,28

NOTES
  - PS1 voices (18900 Hz) have sound up to ~9 kHz, and the PS2 format goes
    up to ~11 kHz. With libtwolame everything is kept; ffmpeg's default
    "mp2" encoder cuts the high frequencies and the voice sounds "boxed in".