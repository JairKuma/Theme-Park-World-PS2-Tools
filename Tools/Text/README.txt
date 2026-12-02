bfst_decode.py:

Converts the text files of the PC version (.str files such as OBJECT_NAMES.str,
UITEXT.str or UIHELPTEXT.str), which are encrypted, into a readable .txt file.
It cannot be used to edit the PS2 version; it is only meant for looking up the
PC texts (for example, the official Spanish names of the rides) and using them
as a reference when translating the PS2 .dat file.

Usage:
  python bfst_decode.py OBJECT_NAMES.str -> creates OBJECT_NAMES.str.txt
  python bfst_decode.py OBJECT_NAMES.str output.txt -> saves it with that name

Each line of the .txt is one string. Characters that are not letters (line
breaks, formatting codes and some accented letters) are shown as {xx}.

Requirements: Python 3.6 or newer, no extra libraries.

---------------------------------------------------------------------------------

stringtables.php:

With this file you can fix the offsets of a .dat file you have edited.
The .dat files used by the game are in DATA.WAD\Text\translations\eur
(for the Spanish version I used spa.dat and replaced ger.dat with it).
The other language files are not used by the game and were left unfinished.

Notepad++ is recommended. If a text does not fit on screen, press Enter
where you want to break it so it continues on the next line (as a guide,
help texts fit about 30 characters per line).

IMPORTANT (in Notepad++, bottom right corner):
- Line endings: it must say "Unix (LF)". If it says "Windows (CR LF)", change it
  in Edit -> EOL Conversion -> Unix (LF).
- Encoding: it must say "ANSI". Do not save it as UTF-8, or accented letters
  and ñ will be displayed incorrectly in the game.

NOTES: The .dat file contains special characters such as "NUL" or "DC1".
"NUL" marks the end of each string, and the ones at the beginning of the file
are the offset table that stringtables.php fixes. Do not delete or change
any of them.
