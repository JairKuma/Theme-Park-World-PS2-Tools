QUICKBMS - Scripts used in the project
======================================

QuickBMS is a program by Luigi Auriemma for extracting and reimporting game
files using scripts (.bms). Download it from the official website:
https://aluigi.altervista.org/quickbms.htm

SCRIPTS

- quake3_revolution wad theme ps2.bms (by Luigi Auriemma):
    Extracts the .WAD files of the PS2 version (DATA.WAD, FRONTEND.WAD,
    JUNGLE.WAD, HALLOW.WAD, FANTASY.WAD, SPACE.WAD...). Theme Park World PS2
    uses the same .WAD format as Quake III Revolution, which is why this
    script works. It is also the one used with reimport2 to put the edited
    files (texts, signs, textures...) back in.

- PC Theme_Park_World_WAD.bms (by Luigi Auriemma):
    Extracts the .WAD files of the PC version (for example, each ride's .wad
    with its .sgn sign, which tpw_sign.py uses).

- sdt ascii tpw pc.bms (by Ascii):
    Extracts the sounds from the PC version's .SDT files.

- sdtps2asc.bms (by Ascii): 
    Extracts the sounds from the PS2 version's .SDT files.

EXTRACTING
  1. Open quickbms.exe.
  2. Select the .bms script.
  3. Select the file to extract (.WAD or .SDT).
  4. Select the folder where the extracted files will be saved.

REIMPORTING FILES INTO A .WAD (reimport2)
  reimport2 comes with QuickBMS (reimport2.bat).
  1. Extract the .WAD as explained above.
  2. In the extracted folder, replace the files you have edited, keeping the
     SAME name and the SAME subfolder. Delete the files you have not changed
     from that folder, so only the new ones are reimported.
  3. Run reimport2.bat and select: the same .bms script, the original .WAD
     and the folder with the edited files.
  4. The .WAD is modified directly. Unlike reimport, reimport2 accepts files
     that are larger than the original ones.

After that, the edited .WAD has to be put back into the ISO (in this project
the ISO was rebuilt with CD/DVD-ROM Generator).