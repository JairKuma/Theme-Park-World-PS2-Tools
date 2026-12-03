#!/usr/bin/env python3
"""
sdt_ps2_spanish.py - Theme Park World: put the PC Spanish narrator lines into a PS2 advisor .SDT (+ its SPCHSFX .MAP)

Formats (reverse-engineered, rebuild of the German PS2 SDT is byte-identical to the original):
  PC  .SDT : u32 count | u32 offsets[count] | at each offset: u32 40 (header size) | u32 data size | char name[16]
             | u32 0x24105622 | u32 0 | u32 DUR | u32 0 | <MPEG-2 Layer II mono 22050 Hz 48 kbps data>
  PS2 .SDT : u16 count | u16 12345 | u32 offsets[count] | index records of 40 bytes
             (u32 40 | u32 size | char name[16] | u32 0x24105622 | u32 0 | u32 DUR | first 4 bytes of the audio) | audio blobs
  DUR      : decoded length in PCM bytes (22050 Hz, 16 bit)
  .MAP     : 52-byte header | count*20 bytes | count*58 bytes; in each 58-byte row the u16 at +50 = round(DUR / 44.1) (milliseconds)
Both platforms use the very same mp2 data, so no transcoding is needed: entries are matched by NAME (sp_NNN.mp2).
Lines that exist only on PS2 (Adds_*, PS_*, Tut_*) have no Spanish version and stay as they are.
PC lines that are tiny placeholders (below --min-bytes, default 4000) are NOT copied (they would silence the PS2 line).

Usage:
  python sdt_ps2_spanish.py PS2.SDT PS2_SPCHSFX.MAP PC_SPANISH_speechHD.SDT OUTDIR [--min-bytes 4000] [--exclude sp_044.mp2,sp_045.mp2,...] [--map Adds_03.mp2=sp_005.mp2,...]
Writes OUTDIR/<same names as the PS2 files> and OUTDIR/report.txt
"""
import sys, os, struct

def parse_pc(path):
    d = open(path, 'rb').read(); n = struct.unpack('<I', d[:4])[0]; offs = struct.unpack('<%dI' % n, d[4:4 + 4 * n]); out = []
    for o in offs:
        hs, sz = struct.unpack('<II', d[o:o + 8]); name = d[o + 8:o + 24].split(b'\0')[0].decode('latin1')
        out.append({'name': name, 'data': d[o + hs:o + hs + sz], 'dur': struct.unpack('<I', d[o + 32:o + 36])[0]})
    return out

def parse_ps2(path):
    d = open(path, 'rb').read(); n, magic = struct.unpack('<HH', d[:4]); offs = struct.unpack('<%dI' % n, d[4:4 + 4 * n]); p = 4 + 4 * n; out = []
    for i in range(n):
        hs, sz = struct.unpack('<II', d[p:p + 8]); name = d[p + 8:p + 24].split(b'\0')[0].decode('latin1')
        out.append({'name': name, 'data': d[offs[i]:offs[i] + sz], 'dur': struct.unpack('<I', d[p + 32:p + 36])[0], 'rate': d[p + 24:p + 28]}); p += hs
    return d, magic, out

def build_ps2(magic, ents):
    n = len(ents); index = b''
    for e in ents:
        index += (struct.pack('<II', 40, len(e['data'])) + e['name'].encode('latin1').ljust(16, b'\0') + e['rate'] +
                  struct.pack('<I', 0) + struct.pack('<I', e['dur']) + e['data'][:4].ljust(4, b'\0'))
    pos = 4 + 4 * n + len(index); offs = []
    for e in ents: offs.append(pos); pos += len(e['data'])
    return struct.pack('<HH', n, magic) + struct.pack('<%dI' % n, *offs) + index + b''.join(e['data'] for e in ents)

def patch_map(mapbytes, ents):
    n = len(ents); b = bytearray(mapbytes); t2 = 52 + 20 * n
    assert len(b) == 52 + 78 * n, 'unexpected .MAP size'
    for i, e in enumerate(ents): struct.pack_into('<H', b, t2 + 58 * i + 50, int(round(e['dur'] / 44.1)))
    return bytes(b)

def main():
    import argparse
    ap = argparse.ArgumentParser(description='Copy PC Spanish narrator lines into a PS2 advisor SDT (+MAP)')
    ap.add_argument('ps2_sdt'); ap.add_argument('ps2_map'); ap.add_argument('pc_sdt'); ap.add_argument('outdir')
    ap.add_argument('--min-bytes', type=int, default=4000, help='PC lines smaller than this are placeholders and are not copied')
    ap.add_argument('--exclude', default='', help='comma separated entry names to keep as they are, e.g. sp_044.mp2,sp_045.mp2')
    ap.add_argument('--map', default='', help='manual pairs PS2name=PCname (comma separated): the PS2 entry gets the audio of that PC line, e.g. Adds_03.mp2=sp_005.mp2')
    a = ap.parse_args(); excl = {x.strip() for x in a.exclude.split(',') if x.strip()}
    excl |= {x + '.mp2' for x in list(excl) if not x.endswith('.mp2')}
    d, magic, ents = parse_ps2(a.ps2_sdt); pc = {e['name']: e for e in parse_pc(a.pc_sdt)}
    manual = {}
    for pair in [x for x in a.map.split(',') if x.strip()]:
        k, v = [t.strip() for t in pair.split('=')]
        manual[k if k.lower().endswith('.mp2') else k + '.mp2'] = v if v.lower().endswith('.mp2') else v + '.mp2'
    for k, v in manual.items():
        if v not in pc: raise SystemExit('PC SDT has no entry named %s' % v)
        if k not in {e['name'] for e in ents}: raise SystemExit('PS2 SDT has no entry named %s' % k)
    replaced, placeholder, ps2only, excluded = [], [], [], []
    for e in ents:
        if e['name'] in manual:
            p = pc[manual[e['name']]]; e['data'] = p['data']; e['dur'] = p['dur']; replaced.append('%s<=%s' % (e['name'], manual[e['name']])); continue
        p = pc.get(e['name'])
        if p is None: ps2only.append(e['name']); continue
        if e['name'] in excl: excluded.append(e['name']); continue
        if len(p['data']) < a.min_bytes: placeholder.append((e['name'], len(e['data']), len(p['data']))); continue
        replaced.append(e['name']); e['data'] = p['data']; e['dur'] = p['dur']
    new = build_ps2(magic, ents); newmap = patch_map(open(a.ps2_map, 'rb').read(), ents)
    os.makedirs(a.outdir, exist_ok=True)
    open(os.path.join(a.outdir, os.path.basename(a.ps2_sdt)), 'wb').write(new)
    open(os.path.join(a.outdir, os.path.basename(a.ps2_map)), 'wb').write(newmap)
    rep = ['PS2 SDT: %s (%d bytes) -> new %d bytes' % (os.path.basename(a.ps2_sdt), len(d), len(new)),
           'replaced with PC Spanish: %d' % len(replaced),
           'kept because you excluded them: %d  %s' % (len(excluded), excluded),
           'kept (PC line is a placeholder < %d bytes): %d  %s' % (a.min_bytes, len(placeholder), [(n, 'ps2=%d' % s, 'pc=%d' % z) for n, s, z in placeholder]),
           'kept (PS2-only lines, no Spanish available): %d' % len(ps2only), '  ' + ', '.join(ps2only)]
    open(os.path.join(a.outdir, 'report.txt'), 'w').write('\n'.join(rep) + '\n'); print('\n'.join(rep[:4]))

if __name__ == '__main__': main()
