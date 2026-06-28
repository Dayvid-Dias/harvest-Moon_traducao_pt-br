from pathlib import Path
import csv
import sys

from bundle_format import (
    split_container,
    get_container_tail,
    build_container,
    looks_like_message_block,
    split_messages,
    build_message_block,
)
from text_codec import encode_markup_to_raw


def load_translations(tsv_path):
    translations = {}
    with Path(tsv_path).open('r', encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f, delimiter='\t')
        expected = {'block', 'msg', 'original', 'translation'}
        if not expected.issubset(set(reader.fieldnames or [])):
            raise ValueError('TSV inválido. Cabeçalho esperado: block, msg, original, translation')
        for row in reader:
            tr = (row.get('translation') or '').strip()
            if not tr:
                continue
            block_id = int(row['block'])
            msg_id = int(row['msg'])
            translations[(block_id, msg_id)] = tr
    return translations


def import_translation(original_bin, tsv_path, output_bin):
    data = Path(original_bin).read_bytes()
    blocks = split_container(data)
    tail = get_container_tail(data)
    translations = load_translations(tsv_path)

    if not translations:
        out_path = Path(output_bin)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_bytes(data)
        print('OK: 0 mensagens alteradas')
        print(f'Arquivo criado: {output_bin}')
        print(f'Tamanho original: {len(data)} bytes')
        print(f'Tamanho novo    : {len(data)} bytes')
        return

    changed = 0
    new_blocks = []

    for block_id, block in enumerate(blocks):
        # Se este bloco não tem nenhuma tradução, copiamos os bytes originais.
        # Isso garante roundtrip perfeito e evita mudar offsets sem necessidade.
        has_translation_in_block = any(b == block_id for (b, _m) in translations.keys())

        if not looks_like_message_block(block) or not has_translation_in_block:
            new_blocks.append(block)
            continue

        messages = split_messages(block)
        new_messages = []

        for msg_id, raw in enumerate(messages):
            key = (block_id, msg_id)
            if key in translations:
                try:
                    new_raw = encode_markup_to_raw(translations[key], ensure_end=True)
                except Exception as e:
                    raise ValueError(f'Erro em {block_id:04d}:{msg_id:04d}: {e}') from e
                new_messages.append(new_raw)
                changed += 1
            else:
                new_messages.append(raw)

        new_blocks.append(build_message_block(new_messages))

    out_data = build_container(new_blocks, tail=tail)
    out_path = Path(output_bin)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(out_data)

    print(f'OK: {changed} mensagens alteradas')
    print(f'Arquivo criado: {output_bin}')
    print(f'Tamanho original: {len(data)} bytes')
    print(f'Tamanho novo    : {len(out_data)} bytes')


def main():
    if len(sys.argv) < 4:
        print('Uso:')
        print('  python tools/import_translation.py original/mes_data.bin output/mes_data.tsv output/mes_data_new.bin')
        print('  python tools/import_translation.py original/event_mes_data.bin output/event_mes_data.tsv output/event_mes_data_new.bin')
        sys.exit(1)
    import_translation(sys.argv[1], sys.argv[2], sys.argv[3])


if __name__ == '__main__':
    main()
