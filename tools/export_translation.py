from pathlib import Path
import csv
import sys

from bundle_format import split_container, looks_like_message_block, split_messages
from text_codec import decode_raw_to_markup


def export_translation(input_path, output_path):
    data = Path(input_path).read_bytes()
    blocks = split_container(data)

    rows = []
    for block_id, block in enumerate(blocks):
        if not looks_like_message_block(block):
            continue
        messages = split_messages(block)
        for msg_id, raw in enumerate(messages):
            rows.append({
                'block': f'{block_id:04d}',
                'msg': f'{msg_id:04d}',
                'original': decode_raw_to_markup(raw),
                'translation': '',
            })

    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=['block', 'msg', 'original', 'translation'], delimiter='\t')
        writer.writeheader()
        writer.writerows(rows)

    print(f'OK: {len(rows)} mensagens exportadas para {output_path}')
    print('Edite apenas a coluna translation. Não apague tokens como <END>, <BOX>, <NL>, <2390>.')


def main():
    if len(sys.argv) < 3:
        print('Uso:')
        print('  python tools/export_translation.py original/mes_data.bin output/mes_data.tsv')
        print('  python tools/export_translation.py original/event_mes_data.bin output/event_mes_data.tsv')
        sys.exit(1)
    export_translation(sys.argv[1], sys.argv[2])


if __name__ == '__main__':
    main()
