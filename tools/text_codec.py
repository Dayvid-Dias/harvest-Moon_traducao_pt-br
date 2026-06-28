import re
import struct

PUNCT_TO_CODE = {
    ' ': 0x0800,
    '!': 0x0801,
    '?': 0x0802,
    '"': 0x0803,
    '“': 0x0803,
    '”': 0x0804,
    '…': 0x0805,
    ':': 0x0806,
    "'": 0x0807,
    ',': 0x0808,
    ';': 0x0809,
    '/': 0x080A,
    '\\': 0x080B,
    '~': 0x080C,
    '-': 0x080D,
    '.': 0x080E,
}

CODE_TO_PUNCT = {v: k for k, v in PUNCT_TO_CODE.items()}
CODE_TO_PUNCT[0x0803] = '"'
CODE_TO_PUNCT[0x0804] = '"'

# Mapeamento experimental de acentos PT-BR. Precisa usar junto com
# tools/patch_font_accents.py para desenhar esses glifos no font_data.bin.
ACCENT_CODE_ORDER = [
    'á', 'à', 'â', 'ã', 'é', 'ê', 'í', 'ó', 'ô', 'õ', 'ú', 'ç',
    'Á', 'À', 'Â', 'Ã', 'É', 'Ê', 'Í', 'Ó', 'Ô', 'Õ', 'Ú', 'Ç',
]
ACCENT_TO_CODE = {ch: 0x085B + i for i, ch in enumerate(ACCENT_CODE_ORDER)}
CODE_TO_ACCENT = {code: ch for ch, code in ACCENT_TO_CODE.items()}

CONTROL_NAMES = {
    0x270E: 'END',
    0x270F: 'EOF',
    0x232F: 'BOX',
    0x2328: 'NL',
    0x232B: 'PAGE',
    0x232C: 'NL2',
    0x232D: 'WAIT2',
    0x2390: 'WAIT',
    0x206C: 'CTRL_206C',
    0x206E: 'CTRL_206E',
}
NAME_TO_CONTROL = {name: code for code, name in CONTROL_NAMES.items()}

TOKEN_RE = re.compile(r'<([^<>]+)>')

# Fallback para caracteres que ainda nao existem na fonte patchada.
ASCII_FALLBACK = str.maketrans({
    'ä': 'a',
    'Ä': 'A',
    'è': 'e', 'ë': 'e',
    'È': 'E', 'Ë': 'E',
    'ì': 'i', 'î': 'i', 'ï': 'i',
    'Ì': 'I', 'Î': 'I', 'Ï': 'I',
    'ò': 'o', 'ö': 'o',
    'Ò': 'O', 'Ö': 'O',
    'ù': 'u', 'û': 'u', 'ü': 'u',
    'Ù': 'U', 'Û': 'U', 'Ü': 'U',
    'º': 'o', 'ª': 'a',
    '–': '-', '—': '-',
})


def word_to_markup(word: int) -> str:
    high = (word >> 8) & 0xFF
    low = word & 0xFF

    if word == 0x0000:
        return '<0000>'

    if word in CODE_TO_ACCENT:
        return CODE_TO_ACCENT[word]

    if high == 0x08:
        if word in CODE_TO_PUNCT:
            return CODE_TO_PUNCT[word]
        if 0x10 <= low <= 0x19:
            return str(low - 0x10)
        if 0x21 <= low <= 0x3A:
            return chr(ord('A') + low - 0x21)
        if 0x41 <= low <= 0x5A:
            return chr(ord('a') + low - 0x41)
        return f'<{word:04X}>'

    if word in CONTROL_NAMES:
        return f'<{CONTROL_NAMES[word]}>'

    return f'<{word:04X}>'


def decode_words_to_markup(words) -> str:
    return ''.join(word_to_markup(w) for w in words)


def decode_raw_to_markup(raw: bytes) -> str:
    if len(raw) % 2 != 0:
        raw = raw[:-1]
    words = [struct.unpack_from('<H', raw, i)[0] for i in range(0, len(raw), 2)]
    return decode_words_to_markup(words)


def char_to_word(ch: str, allow_fallback=True) -> int:
    if ch in ACCENT_TO_CODE:
        return ACCENT_TO_CODE[ch]

    if allow_fallback:
        ch = ch.translate(ASCII_FALLBACK)

    if ch in PUNCT_TO_CODE:
        return PUNCT_TO_CODE[ch]
    if '0' <= ch <= '9':
        return 0x0810 + (ord(ch) - ord('0'))
    if 'A' <= ch <= 'Z':
        return 0x0821 + (ord(ch) - ord('A'))
    if 'a' <= ch <= 'z':
        return 0x0841 + (ord(ch) - ord('a'))

    raise ValueError(f'Caractere ainda sem mapeamento: {ch!r}')


def token_to_word(token: str) -> int:
    token = token.strip()
    upper = token.upper()

    if upper in NAME_TO_CONTROL:
        return NAME_TO_CONTROL[upper]

    if upper.startswith('CTRL:'):
        return int(upper.split(':', 1)[1], 16)

    # Permite <270E>, <080A>, etc.
    if re.fullmatch(r'[0-9A-Fa-f]{4}', token):
        return int(token, 16)

    raise ValueError(f'Token desconhecido: <{token}>')


def encode_markup_to_words(markup: str, ensure_end=False):
    words = []
    pos = 0

    for match in TOKEN_RE.finditer(markup):
        text = markup[pos:match.start()]
        for ch in text:
            words.append(char_to_word(ch))
        words.append(token_to_word(match.group(1)))
        pos = match.end()

    text = markup[pos:]
    for ch in text:
        words.append(char_to_word(ch))

    if ensure_end and 0x270E not in words and 0x270F not in words:
        words.append(0x270E)

    return words


def encode_markup_to_raw(markup: str, ensure_end=False) -> bytes:
    words = encode_markup_to_words(markup, ensure_end=ensure_end)
    return b''.join(struct.pack('<H', w) for w in words)
