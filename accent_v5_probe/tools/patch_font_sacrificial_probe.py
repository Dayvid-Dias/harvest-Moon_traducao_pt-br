from pathlib import Path
import struct
import sys

# TESTE TEMPORARIO, nao use como fonte final.
# Ele troca os glifos de letras raras por acentos:
# q->ã, w->ç, x->é, k->ó, y->á, j->ê
# Assim conseguimos provar se o jogo esta carregando a fonte alterada.

PROBE = {
    'q': ('a', 'tilde'),
    'w': ('c', 'cedilla'),
    'x': ('e', 'acute'),
    'k': ('o', 'acute'),
    'y': ('a', 'acute'),
    'j': ('e', 'circumflex'),
}

def u32(data, offset):
    return struct.unpack_from('<I', data, offset)[0]

def parse_container(data: bytes):
    count = u32(data, 0)
    base = 4 + count * 8
    entries = [struct.unpack_from('<II', data, 4 + i * 8) for i in range(count)]
    chunks = [bytearray(data[base + off:base + off + size]) for off, size in entries]
    tail_start = max(base + off + size for off, size in entries)
    return chunks, data[tail_start:]

def build_container(chunks, tail=b''):
    out = bytearray()
    out += struct.pack('<I', len(chunks))
    cursor = 0
    for chunk in chunks:
        out += struct.pack('<II', cursor, len(chunk))
        cursor += len(chunk)
    for chunk in chunks:
        out += bytes(chunk)
    out += tail
    return bytes(out)

def decode_4bpp_tile(tile_bytes):
    pixels = [[0] * 8 for _ in range(8)]
    idx = 0
    for y in range(8):
        for xpair in range(4):
            b = tile_bytes[idx]
            idx += 1
            pixels[y][xpair * 2] = b & 0x0F
            pixels[y][xpair * 2 + 1] = (b >> 4) & 0x0F
    return pixels

def encode_4bpp_tile(pixels):
    out = bytearray()
    for y in range(8):
        for xpair in range(4):
            lo = pixels[y][xpair * 2] & 0x0F
            hi = pixels[y][xpair * 2 + 1] & 0x0F
            out.append(lo | (hi << 4))
    return bytes(out)

def glyph16_to_pixels(font_data, glyph_index):
    start = glyph_index * 128
    raw = font_data[start:start + 128]
    img = [[0] * 16 for _ in range(16)]
    positions = [(0, 0), (8, 0), (0, 8), (8, 8)]
    for tile_id, (ox, oy) in enumerate(positions):
        tile = raw[tile_id * 32:(tile_id + 1) * 32]
        pixels = decode_4bpp_tile(tile)
        for y in range(8):
            for x in range(8):
                img[oy + y][ox + x] = pixels[y][x]
    return img

def pixels_to_glyph16(pixels):
    out = bytearray()
    positions = [(0, 0), (8, 0), (0, 8), (8, 8)]
    for ox, oy in positions:
        tile = [[0] * 8 for _ in range(8)]
        for y in range(8):
            for x in range(8):
                tile[y][x] = pixels[oy + y][ox + x]
        out += encode_4bpp_tile(tile)
    return bytes(out)

def char_to_glyph_index(ch):
    # Mapeamento visual ja validado para a fonte 16x16 principal.
    if 'A' <= ch <= 'Z':
        return (ord(ch) - ord('A')) + 0x5D
    if 'a' <= ch <= 'z':
        return (ord(ch) - ord('a')) + 0x77
    raise ValueError(ch)

def ink_value(pixels):
    vals = [v for row in pixels for v in row if v]
    return max(vals) if vals else 10

def put(px, x, y, v):
    if 0 <= x < 16 and 0 <= y < 16:
        px[y][x] = max(px[y][x], v)

def draw_mark(px, mark):
    v = ink_value(px)
    if mark == 'acute':
        for x, y in [(9, 0), (8, 1), (7, 2), (6, 3)]:
            put(px, x, y, v); put(px, x+1, y, v)
    elif mark == 'circumflex':
        for x, y in [(6, 2), (7, 1), (8, 0), (9, 1), (10, 2)]:
            put(px, x, y, v); put(px, x, y+1, v)
    elif mark == 'tilde':
        for x, y in [(5, 2), (6, 1), (7, 1), (8, 2), (9, 3), (10, 3), (11, 2)]:
            put(px, x, y, v)
    elif mark == 'cedilla':
        for x, y in [(7, 13), (8, 14), (7, 15), (6, 15)]:
            put(px, x, y, v)
    else:
        raise ValueError(mark)
    return px

def main():
    if len(sys.argv) != 3:
        print('Uso:')
        print('  python tools/patch_font_sacrificial_probe.py original/font_data.bin output/font_data_probe.bin')
        raise SystemExit(1)

    data = Path(sys.argv[1]).read_bytes()
    chunks, tail = parse_container(data)
    font16 = chunks[6]
    for target, (base, mark) in PROBE.items():
        src = char_to_glyph_index(base)
        dst = char_to_glyph_index(target)
        px = glyph16_to_pixels(font16, src)
        draw_mark(px, mark)
        font16[dst*128:(dst+1)*128] = pixels_to_glyph16(px)
        print(f'{target} -> {base}+{mark}: glyph 0x{dst:03X}')

    out = build_container(chunks, tail)
    out_path = Path(sys.argv[2])
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(out)
    print(f'Fonte de diagnostico salva em: {out_path}')
    print('ATENCAO: essa fonte e so para teste. Ela estraga q/w/x/k/y/j de proposito.')

if __name__ == '__main__':
    main()
