from pathlib import Path
import csv
import sys

if len(sys.argv) != 4:
    print("Uso:")
    print("  python apply_translation_patch.py output/event_mes_data.tsv event_mes_data_patch_0394_0395.tsv output/event_mes_data_patched.tsv")
    raise SystemExit(1)

input_tsv = Path(sys.argv[1])
patch_tsv = Path(sys.argv[2])
output_tsv = Path(sys.argv[3])

with patch_tsv.open("r", encoding="utf-8-sig", newline="") as f:
    patch_reader = csv.DictReader(f, delimiter="\t")
    patch = {(row["block"], row["msg"]): row["translation"] for row in patch_reader}

with input_tsv.open("r", encoding="utf-8-sig", newline="") as f:
    reader = csv.DictReader(f, delimiter="\t")
    fieldnames = reader.fieldnames
    if fieldnames != ["block", "msg", "original", "translation"]:
        raise SystemExit(f"Cabecalho inesperado: {fieldnames}")
    rows = list(reader)

applied = 0
missing = []
seen = set()
for row in rows:
    key = (row["block"], row["msg"])
    if key in patch:
        row["translation"] = patch[key]
        applied += 1
        seen.add(key)

for key in patch:
    if key not in seen:
        missing.append(key)

output_tsv.parent.mkdir(parents=True, exist_ok=True)
with output_tsv.open("w", encoding="utf-8", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames, delimiter="\t", lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)

print(f"Patch aplicado em {applied} linhas.")
if missing:
    print("Aviso: estas linhas do patch nao foram encontradas:")
    for block, msg in missing:
        print(f"  {block}\t{msg}")
print(f"Arquivo gerado: {output_tsv}")
