from __future__ import annotations

import argparse
import csv
import re
import sys
from collections import Counter
from pathlib import Path

TOKEN_RE = re.compile(r"<[^<>]+>")

# Caracteres normais que o encoder atual costuma aceitar sem mexer na fonte.
# Mantemos sem acentos por enquanto.
ALLOWED_CHARS = set(
    "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    "abcdefghijklmnopqrstuvwxyz"
    "0123456789"
    " .,!?;:'\"-_/\\()[]{}&+*=#%$@~…"
)

# Alguns tokens podem aparecer como texto de sistema e DEVEM ser preservados.
# O validador compara todos os tokens <...> como multiconjunto.

def strip_tokens(text: str) -> str:
    return TOKEN_RE.sub("", text)


def tokens(text: str) -> list[str]:
    return TOKEN_RE.findall(text)


def visible_lines(text: str) -> list[str]:
    # Divide em linhas/paginas como o jogo geralmente exibiria.
    temp = text.replace("<PAGE>", "<NL>").replace("<NL2>", "<NL>")
    parts = temp.split("<NL>")
    return [strip_tokens(p) for p in parts]


def bad_chars(text: str) -> list[str]:
    cleaned = strip_tokens(text)
    return sorted({ch for ch in cleaned if ch not in ALLOWED_CHARS})


def validate_row(block: str, msg: str, original: str, translation: str, max_line: int, require_translation: bool):
    issues = []
    effective = translation if translation else original

    if require_translation and not translation:
        issues.append(("ERRO", "translation_vazia", "A coluna translation esta vazia."))

    original_tokens = tokens(original)
    trans_tokens = tokens(effective)

    if Counter(original_tokens) != Counter(trans_tokens):
        missing = list((Counter(original_tokens) - Counter(trans_tokens)).elements())
        extra = list((Counter(trans_tokens) - Counter(original_tokens)).elements())
        msg_parts = []
        if missing:
            msg_parts.append("faltando: " + " ".join(missing[:20]))
        if extra:
            msg_parts.append("sobrando: " + " ".join(extra[:20]))
        issues.append(("ERRO", "tokens_diferentes", "; ".join(msg_parts)))

    # Fim de mensagem: se o original termina com <END> ou <EOF>, o efetivo tambem deve terminar.
    if original.endswith("<END>") and not effective.endswith("<END>"):
        issues.append(("ERRO", "fim_invalido", "Original termina com <END>, mas translation nao."))
    if original.endswith("<EOF>") and not effective.endswith("<EOF>"):
        issues.append(("ERRO", "eof_invalido", "Original termina com <EOF>, mas translation nao."))

    bc = bad_chars(effective)
    if bc:
        issues.append(("ERRO", "caractere_nao_suportado", "Caracteres: " + " ".join(repr(c) for c in bc)))

    # Aviso de linha longa. Nao bloqueia, porque cada caixa do jogo varia.
    for i, line in enumerate(visible_lines(effective), start=1):
        if len(line) > max_line:
            issues.append(("AVISO", "linha_longa", f"Linha visual {i} tem {len(line)} chars: {line[:80]!r}"))

    return issues


def main() -> int:
    ap = argparse.ArgumentParser(description="Valida TSV de traducao do Harvest Moon DS Grand Bazaar.")
    ap.add_argument("tsv", help="Arquivo .tsv exportado/traduzido")
    ap.add_argument("--report", default=None, help="Arquivo de relatorio .tsv a gerar")
    ap.add_argument("--max-line", type=int, default=34, help="Tamanho de linha visual para aviso")
    ap.add_argument("--require-translation", action="store_true", help="Marca como erro qualquer linha sem translation")
    args = ap.parse_args()

    path = Path(args.tsv)
    if not path.exists():
        print(f"ERRO: arquivo nao encontrado: {path}")
        return 2

    report_path = Path(args.report) if args.report else path.with_name(path.stem + "_validation_report.tsv")

    errors = 0
    warnings = 0
    rows_checked = 0
    report_rows = []

    with path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.reader(f, delimiter="\t")
        header = next(reader, None)
        if header is None:
            print("ERRO: arquivo vazio")
            return 2
        if len(header) < 4 or header[:4] != ["block", "msg", "original", "translation"]:
            print("ERRO: cabecalho esperado: block\tmsg\toriginal\ttranslation")
            print("Cabecalho encontrado:", header)
            return 2

        for line_no, row in enumerate(reader, start=2):
            if not row or all(not c for c in row):
                continue
            if len(row) != 4:
                errors += 1
                report_rows.append([line_no, "????", "????", "ERRO", "colunas", f"Esperado 4 colunas, veio {len(row)}"])
                continue
            block, msg, original, translation = row
            rows_checked += 1
            issues = validate_row(block, msg, original, translation, args.max_line, args.require_translation)
            for level, code, detail in issues:
                if level == "ERRO":
                    errors += 1
                else:
                    warnings += 1
                report_rows.append([line_no, block, msg, level, code, detail])

    with report_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, delimiter="\t", lineterminator="\n")
        writer.writerow(["line", "block", "msg", "level", "code", "detail"])
        writer.writerows(report_rows)

    print(f"Linhas verificadas: {rows_checked}")
    print(f"Erros: {errors}")
    print(f"Avisos: {warnings}")
    print(f"Relatorio: {report_path}")

    if errors:
        print("Resultado: FALHOU. Corrija os ERROS antes de gerar o .bin. Avisos podem ser revisados depois.")
        return 1
    print("Resultado: OK. Sem erros criticos.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
