TESTE TEMPORARIO DE FONTE COM ACENTOS

Este pacote NAO e a solucao final. Ele serve para descobrir se o jogo esta carregando a fonte 16x16 alterada.

Ele substitui temporariamente letras raras:
q -> ã
w -> ç
x -> é
k -> ó
y -> á
j -> ê

Se na fala inicial aparecer algo como:
ã ç é ó á ê
entao a fonte alterada esta sendo lida pelo jogo.

Se aparecer q w x k y j, entao a fonte alterada nao foi aplicada na ROM ou essa tela usa outra fonte.

Se aparecer tudo bugado, volte para original/font_data.bin e nao use essa fonte como final.

Comandos:
python tools/patch_font_sacrificial_probe.py original/font_data.bin output/font_data_probe.bin
python apply_translation_patch.py output/event_mes_data.tsv accent_probe_patch_0394.tsv output/event_mes_data_probe.tsv
python tools/import_translation.py original/event_mes_data.bin output/event_mes_data_probe.tsv output/event_mes_data_probe.bin

No Tinke, trocar:
root/ftc/font_data.bin -> output/font_data_probe.bin
root/ftc/event_mes_data.bin -> output/event_mes_data_probe.bin

Salvar como uma ROM separada: HarvestMoon_PROBE_ACENTOS.nds
