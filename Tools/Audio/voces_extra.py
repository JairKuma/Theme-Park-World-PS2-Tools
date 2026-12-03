#!/usr/bin/env python3
"""
voces_extra.py - Añade al asesor de PS2 voces del PC que PS2 no trae y las engancha a sus mensajes.

El SLES_500.32 tiene una tabla de 275 mensajes del asesor en 0x002A6AC8 (registros de 0x38 bytes):
  +0 puntero al nombre (STR_ADVMES_...) | +4 u16 texto, u16 nº de ranuras
  +8, +0x14, +0x20, +0x2C ranuras de 12 bytes: u16 fila del SPCHSFX.MAP + 1 (0 = sin voz) | u16 ? |
                          puntero al nombre de la voz | u32 0
Las voces del PC van numeradas en el mismo orden que esa tabla, así que a cada mensaje sin voz
le corresponden unos sp_NNN del PC (LISTA, comprobadas a oído).

Uso:
  1) SDT de cada idioma (mismas filas nuevas en el mismo orden en TODOS, porque el exe es uno):
     python voces_extra.py sdt SPCHHD.SDT SPCHSFX.MAP speechHD_PC.SDT SALIDA [CARPETA_MP2_PS1_DEL_IDIOMA]
     (las voces de PS1 se convierten antes con voz_a_mp2.py: es --lufs -19.5, en -16.6, fr -16.9)
  2) Ejecutable (una sola vez):
     python voces_extra.py exe SLES_500.32 SPCHHD.SDT_de_la_SALIDA SLES_nuevo
El SDT/MAP de partida es el de 170 filas (el de PS2 original, o el v3 en español).
Si una voz ya está en el SDT con ese nombre (p. ej. sp_185), se usa esa fila y no se duplica.
"""
import sys, os, struct, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sdt_ps2_spanish import parse_pc, parse_ps2, build_ps2
from sdt_montar import tramas, RETARDO

R = lambda a, b: list(range(a, b + 1))
LISTA = [  # (mensaje, voces del PC)  -- el orden de esta lista fija las filas nuevas: NO cambiarlo, solo añadir al final
    ('STR_ADVMES_ADD_PARK_NOW_OPEN', [342, 343]),
    ('STR_ADVMES_STAFF_MECHANIC_COVERAGE', R(55, 57)),
    ('STR_ADVMES_STAFF_HANDYMAN_COVERAGE', R(61, 63)),
    ('STR_ADVMES_STAFF_ENTERTAINER_COVERAGE', R(77, 79)),
    ('STR_ADVMES_STAFF_TRAIN_MECHANICS', R(80, 82)),
    ('STR_ADVMES_STAFF_TRAIN_HANDYMEN', R(83, 85)),
    ('STR_ADVMES_STAFF_TRAIN_GUARDS', R(86, 88)),
    ('STR_ADVMES_STAFF_TRAIN_ENTERTAINERS', R(89, 91)),
    ('STR_ADVMES_STAFF_TRAIN_RESEARCHERS', R(92, 94)),
    ('STR_ADVMES_STAFF_VERY_UNHAPPY_MECHANICS', R(110, 112)),
    ('STR_ADVMES_STAFF_VERY_UNHAPPY_HANDYMEN', R(113, 115)),
    ('STR_ADVMES_STAFF_VERY_UNHAPPY_GUARDS', R(116, 118)),
    ('STR_ADVMES_STAFF_VERY_UNHAPPY_ENTERTAINERS', R(119, 121)),
    ('STR_ADVMES_STAFF_VERY_UNHAPPY_RESEARCHERS', R(122, 124)),
    ('STR_ADVMES_STAFF_STRIKING_MECHANICS', R(125, 127)),
    ('STR_ADVMES_STAFF_STRIKING_HANDYMEN', R(128, 130)),
    ('STR_ADVMES_STAFF_STRIKING_GUARDS', R(131, 133)),
    ('STR_ADVMES_STAFF_STRIKING_ENTERTAINERS', R(134, 136)),
    ('STR_ADVMES_STAFF_STRIKING_RESEARCHERS', R(137, 139)),
    ('STR_ADVMES_STAFF_STRIKE_END_BAD_MECHANICS', R(155, 157)),
    ('STR_ADVMES_STAFF_STRIKE_END_BAD_HANDYMEN', R(158, 160)),
    ('STR_ADVMES_STAFF_STRIKE_END_BAD_GUARDS', R(161, 163)),
    ('STR_ADVMES_STAFF_STRIKE_END_BAD_ENTERTAINERS', R(164, 166)),
    ('STR_ADVMES_STAFF_STRIKE_END_BAD_RESEARCHERS', R(167, 169)),
    ('STR_ADVMES_RIDES_LONG_QUEUES_BORED_VISITORS', R(170, 172)),
    ('STR_ADVMES_RIDES_POOR_SELECTION', R(173, 175)),
    ('STR_ADVMES_RIDES_BUILD_RIDES', R(179, 181)),
    ('STR_ADVMES_RIDES_MORE_UPGRADES', R(185, 187)),
    # --- v7: segunda lista, transcrita a oído (06/11/2026) ---
    ('STR_ADVMES_STAFF_HIRE_MECHANICS_1', [13, 14, 15]),
    ('STR_ADVMES_STAFF_GUARD_COVERAGE', [70, 71, 72]),
    ('STR_ADVMES_RIDES_BREAKDOWN_IMMINENT', [191, 192, 193]),
    ('STR_ADVMES_RIDES_BREAKDOWN_BUSY_MECHANICS', [199, 200, 201]),
    ('STR_ADVMES_RIDES_BREAKDOWN_MECHANIC_ON_IT', [202, 203]),
    ('STR_ADVMES_SHOPS_POOR_SELECTION', [205, 206]),
    ('STR_ADVMES_SHOPS_RESEARCH_MORE', [207, 208]),
    ('STR_ADVMES_SHOPS_BUILD_SHOPS', [209, 210]),
    ('STR_ADVMES_SHOPS_BUILD_MORE_SHOPS', [211, 212]),
    ('STR_ADVMES_SIDESHOWS_POOR_SELECTION', [213, 214]),
    ('STR_ADVMES_SIDESHOWS_RESEARCH_MORE', [215, 216]),
    ('STR_ADVMES_SIDESHOWS_BUILD_SIDESHOWS', [217, 218]),
    ('STR_ADVMES_SIDESHOWS_BUILD_MORE_SIDESHOWS', [219, 220]),
    ('STR_ADVMES_FEATURES_POOR_SELECTION', [221, 222]),
    ('STR_ADVMES_FEATURES_RESEARCH_MORE', [223]),
    ('STR_ADVMES_FEATURES_BUILD_FEATURES', [224]),
    ('STR_ADVMES_FEATURES_FAR_TO_TOILETS', [229, 230]),
    ('STR_ADVMES_FEATURES_NOT_ENOUGH_TOILETS', [231, 232]),
    ('STR_ADVMES_PRICING_TICKET_TOO_EXPENSIVE', [242, 243]),
    ('STR_ADVMES_PRICING_TICKET_TOO_CHEAP', [244, 245]),
    ('STR_ADVMES_RESEARCH_RIDE_RESEARCHED', [282, 283]),
    ('STR_ADVMES_RESEARCH_ADDON_RESEARCHED', [284]),
    ('STR_ADVMES_RESEARCH_SHOP_RESEARCHED', [285, 286]),
    ('STR_ADVMES_RESEARCH_SIDESHOW_RESEARCHED', [287, 288]),
    ('STR_ADVMES_RESEARCH_FEATURE_RESEARCHED', [289, 290]),
    ('STR_ADVMES_GENERAL_LAX_SECURITY', [291, 292]),
    ('STR_ADVMES_MINI_GAME_WIN_GOLD_TICKET', ['PS1_billet']),        # PS1 p108 (inglés p107)
    ('STR_ADVMES_ADD_WEALTH_HIGH', [296, 297]),
    ('STR_ADVMES_ADD_LOTS_HANDYMAN', [302, 303]),
    ('STR_ADVMES_ADD_LOTS_ENTERTAINERS', [304, 305]),
    ('STR_ADVMES_ADD_LOTS_MECHANICS', [306, 307]),
    ('STR_ADVMES_ADD_LOTS_SECURITY', [308, 309]),
    ('STR_ADVMES_ADD_LOTS_RESEARCHERS', [310, 311]),
    # máximo de personal: la 1 es la de PS1 (dice 5, como el límite de PS2); la _V2 es la del PC sin número
    ('STR_ADVMES_ADD_MAX_HANDYMEN', ['PS1_mlimp']), ('STR_ADVMES_ADD_MAX_HANDYMEN_V2', [325]),
    ('STR_ADVMES_ADD_MAX_ENTERTAINERS', ['PS1_manim']), ('STR_ADVMES_ADD_MAX_ENTERTAINERS_V2', [327]),
    ('STR_ADVMES_ADD_MAX_MECHANICS', ['PS1_mmec']), ('STR_ADVMES_ADD_MAX_MECHANICS_V2', [329]),
    ('STR_ADVMES_ADD_MAX_GUARDS', ['PS1_mguar']), ('STR_ADVMES_ADD_MAX_GUARDS_V2', [331]),
    ('STR_ADVMES_ADD_MAX_RESEARCHERS', ['PS1_minv']), ('STR_ADVMES_ADD_MAX_RESEARCHERS_V2', [333]),
    ('STR_ADVMES_ADD_HYPE_NEWPARK', [334, 335]),
    ('STR_ADVMES_CONGRAT_STAFF_HAPPY', [346, 347]),
    ('STR_ADVMES_CONGRAT_VISITORS_HAPPY', [348, 349]),
    ('STR_ADVMES_CONGRAT_SECURITY_TRAINED', [350]),
    ('STR_ADVMES_CONGRAT_RESEARCHERS_TRAINED', [351, 352]),
    ('STR_ADVMES_CONGRAT_HANDYMEN_TRAINED', [353, 354]),
    ('STR_ADVMES_CONGRAT_ENTERTAINERS_TRAINED', [355, 356]),
    ('STR_ADVMES_CONGRAT_MECHANICS_TRAINED', [357, 358]),
    ('STR_ADVMES_CONGRAT_BIG_COASTER', [359, 360]),
    ('STR_ADVMES_CONGRAT_FUN_COASTER', [361, 362]),
    ('STR_ADVMES_CONGRAT_FUN_GOKART', [363, 364]),
    ('STR_ADVMES_CONGRAT_FUN_WATERRIDE', [365, 366]),
    ('STR_ADVMES_CONGRAT_BALLOONS', [372, 373]),
    ('STR_ADVMES_CONGRAT_GIFTS', [375]),
    ('STR_ADVMES_ADD_WEALTH_HIGH_REPAY_LOAN', [414, 415]),
    ('STR_ADVMES_ADD_TAKE_LOAN', [416, 417]),
    ('STR_ADVMES_ADD_IN_THE_RED_SIX_MONTHS', [418, 419]),
    ('STR_ADVMES_ADD_IN_THE_RED_THREE_MONTHS', [420, 421]),
    ('STR_ADVMES_ADD_IN_THE_RED_MONTH_LEFT', [422, 423]),
    ('STR_ADVMES_ADD_BANKRUPTED', [424, 425]),
    ('STR_ADVMES_ADD_UPGRADE_HIRE_MECHANIC', [426, 427]),
    ('STR_ADVMES_ADD_UPGRADE_STRIKING_MECHANICS', [428, 429]),
    ('STR_ADVMES_ADD_NEW_UPGRADE_HIRE_MECHANIC', [430, 431]),
    ('STR_ADVMES_ADD_VISITORS_TOO_SCARED', [440, 441]),
    ('STR_ADVMES_RIDE_CONDEMNED', [481, 482, 483]),
    ('STR_ADVMES_ADVISOR_PRICING_FOOD_POOR_VALUE', [506]),
    ('STR_ADVMES_ADVISOR_PRICING_SHOPS_POOR_VALUE', [507]),
    ('STR_ADVMES_ADVISOR_PRICING_RESTAURANT_POOR_VALUE', [508]),
    ('STR_ADVMES_ADVISOR_PRICING_DRINKS_POOR_VALUE', [509]),
    ('STR_ADVMES_ADVISOR_PRICING_SIDESHOWS_POOR_VALUE', [510]),
    ('STR_ADVMES_ADVISOR_PRICING_FOOD_POOR_SATISFACTION', [511]),
    ('STR_ADVMES_ADVISOR_PRICING_SHOPS_POOR_SATISFACTION', [512]),
    ('STR_ADVMES_ADVISOR_PRICING_RESTAURANT_POOR_SATISFACTION', [513]),
    ('STR_ADVMES_ADVISOR_PRICING_DRINKS_POOR_SATISFACTION', [514]),
    ('STR_ADVMES_ADVISOR_PRICING_SIDESHOWS_POOR_SATISFACTION', [515]),
    ('STR_ADVMES_ADVISOR_CONGRAT_PRICING_FOOD_GREAT_VALUE', [516]),
    ('STR_ADVMES_ADVISOR_CONGRAT_PRICING_SHOPS_GREAT_VALUE', [517]),
    ('STR_ADVMES_ADVISOR_CONGRAT_PRICING_RESTAURANT_GREAT_VALUE', [518]),
    ('STR_ADVMES_ADVISOR_CONGRAT_PRICING_DRINKS_GREAT_VALUE', [519]),
    ('STR_ADVMES_ADVISOR_CONGRAT_PRICING_SIDESHOWS_GREAT_VALUE', [520]),
    ('STR_ADVMES_ADVISOR_CONGRAT_PRICING_FOOD_GREAT_SATISFACTION', [521]),
    ('STR_ADVMES_ADVISOR_CONGRAT_PRICING_SHOPS_GREAT_SATISFACTION', [522]),
    ('STR_ADVMES_ADVISOR_CONGRAT_PRICING_RESTAURANT_GREAT_SATISFACTION', [523]),
    ('STR_ADVMES_ADVISOR_CONGRAT_PRICING_DRINKS_GREAT_SATISFACTION', [524]),
    ('STR_ADVMES_ADVISOR_CONGRAT_PRICING_SIDESHOWS_GREAT_SATISFACTION', [525]),
    # --- v8: voces de PS1 (ADVISOR.TPW; es 4/12/20/28, en 0/8/16/24, fr 1/9/17/25) y bebidas repetidas ---
    ('STR_ADVMES_PRICING_DRINKS_TOO_CHEAP', [519]),                   # en PS1 dice lo mismo que "bebidas buen valor"
    ('STR_ADVMES_PRICING_DRINKS_TOO_EXPENSIVE', [509]),               # en PS1 dice lo mismo que "bebidas mal valor"
    ('STR_ADVMES_CONGRATS_COSTUMES', ['PS1_disfr']),              # p084
    ('STR_ADVMES_CASH_LOW', ['PS1_saldo1']),                          # p013
    ('STR_ADVMES_CASH_LOW_2', ['PS1_saldo2']),                        # p058
    ('STR_ADVMES_ADD_HIRE_STAFF_GENERAL', ['PS1_person']),          # p056
    ('STR_ADVMES_TUT_FINANCE_NEW_LOAN', ['PS1_prest']),            # p034
]
TABLA, NREG, TAM = 0x002A6AC8, 275, 0x38
VA2OFF = lambda v: v - 0xFF000
NOMBRE_VOZ = 0x00358790          # "PS2_" (lo usa ya WELCOME_MAIN; solo sirve para buscar un .lip que no existe)

def voz(s):
    """sp del PC (número) o voz suelta (nombre, p. ej. 'PS1_disfr' -> PS1_disfraces.mp2 de la carpeta extra)."""
    n = 'sp_%03d.mp2' % s if isinstance(s, int) else s + '.mp2'
    assert len(n) <= 15, 'nombre demasiado largo para el SDT (máx. 15 con .mp2): ' + n
    return n

def filas_nuevas(nombres_existentes):
    """Devuelve [(nombre_voz, fila)] en el orden fijo, reutilizando las que ya existen."""
    idx = {n.lower(): i for i, n in enumerate(nombres_existentes)}; n = len(nombres_existentes); out = []
    for _, sps in LISTA:
        for s in sps:
            nm = voz(s)
            if nm.lower() not in idx: idx[nm.lower()] = n; n += 1
            out.append((nm, idx[nm.lower()]))
    return out

def cmd_sdt(sdt, mapa, pc_sdt, salida, extra=None):
    d, magic, ents = parse_ps2(sdt); n0 = len(ents)
    m = open(mapa, 'rb').read()
    assert struct.unpack_from('<I', m, 28)[0] == n0 and len(m) == 52 + 78 * n0, 'el .MAP no cuadra con el SDT'
    pc = {e['name'].lower(): e for e in parse_pc(pc_sdt)}
    nombres = [e['name'] for e in ents]; faltan = []
    for nm, fila in filas_nuevas(nombres):
        if fila < len(ents): continue
        if nm.lower().startswith('sp_'):
            p = pc.get(nm.lower())
            if p is None or len(p['data']) < 4000: faltan.append(nm); continue
            b = p['data']
        else:
            f = os.path.join(extra or '', nm)
            if not extra or not os.path.exists(f): faltan.append(nm); continue
            b = open(f, 'rb').read()
        k = tramas(b)
        ents.append({'name': nm, 'data': b, 'dur': max(2, (k * 2304 - RETARDO) // 2 * 2), 'rate': ents[-1]['rate']})
    if faltan: sys.exit('ERROR: el SDT del PC no tiene: ' + ', '.join(faltan))
    N = len(ents)
    hdr = bytearray(m[:52]); struct.pack_into('<I', hdr, 28, N)
    t1 = [m[52 + 20 * i:72 + 20 * i] for i in range(n0)]
    t2 = [bytearray(m[52 + 20 * n0 + 58 * i:52 + 20 * n0 + 58 * (i + 1)]) for i in range(n0)]
    for k in range(n0, N):
        a = bytearray(t1[-1]); struct.pack_into('<I', a, 0, k + 1); t1.append(bytes(a))
        r = bytearray(t2[-1]); struct.pack_into('<HH', r, 40, k + 1, k + 1); t2.append(r)
    for i, e in enumerate(ents): struct.pack_into('<I', t2[i], 50, int(round(e['dur'] / 44.1)))
    os.makedirs(salida, exist_ok=True)
    open(os.path.join(salida, os.path.basename(sdt)), 'wb').write(build_ps2(magic, ents))
    open(os.path.join(salida, os.path.basename(mapa)), 'wb').write(bytes(hdr) + b''.join(t1) + b''.join(bytes(r) for r in t2))
    bank = os.path.join(os.path.dirname(os.path.abspath(sdt)), 'SPCHBANK.MAP')
    if os.path.exists(bank): shutil.copy(bank, salida)
    print('%d filas -> %d (%d nuevas)' % (n0, N, N - n0))

def cmd_exe(sles, sdt_nuevo, salida):
    x = bytearray(open(sles, 'rb').read())
    _, _, ents = parse_ps2(sdt_nuevo); fila = {e['name'].lower(): i for i, e in enumerate(ents)}
    regs = {}
    for i in range(NREG):
        a = TABLA + TAM * i; p = struct.unpack_from('<I', x, VA2OFF(a))[0]; o = VA2OFF(p)
        regs[x[o:x.index(b'\0', o)].decode('latin1')] = a
    for msg, sps in LISTA:
        a = regs[msg]; n = struct.unpack_from('<I', x, VA2OFF(a + 4))[0] >> 16
        assert n == len(sps), '%s tiene %d ranuras' % (msg, n)
        for k, s in enumerate(sps):
            o = VA2OFF(a + 8 + 12 * k); w = struct.unpack_from('<I', x, o)[0]
            f = fila[voz(s).lower()]
            if w & 0xFFFF and (w & 0xFFFF) != f + 1: sys.exit('%s ranura %d ya tiene voz (%d)' % (msg, k, (w & 0xFFFF) - 1))
            struct.pack_into('<II', x, o, (w & 0xFFFF0000) | (f + 1), NOMBRE_VOZ)
    open(salida, 'wb').write(x); print('exe parcheado:', len(LISTA), 'mensajes')

if __name__ == '__main__':
    if len(sys.argv) in (6, 7) and sys.argv[1] == 'sdt': cmd_sdt(*sys.argv[2:])
    elif len(sys.argv) == 5 and sys.argv[1] == 'exe': cmd_exe(*sys.argv[2:])
    else: print(__doc__)
