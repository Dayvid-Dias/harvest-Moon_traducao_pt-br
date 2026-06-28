# HarvestMoonPTBR Tools

Ferramentas iniciais para analisar, extrair e reinserir texto em `mes_data.bin`, `event_mes_data.bin` e `font_data.bin` do **Harvest Moon DS: Grand Bazaar**.

Não coloquei nenhum arquivo original do jogo aqui. Coloque seus arquivos extraídos na pasta `original/`.

```text
HarvestMoonPTBR_tools/
├── original/
│   ├── mes_data.bin
│   ├── event_mes_data.bin
│   └── font_data.bin
├── output/
├── tools/
└── docs/
```

## Instalação

Para extrair e reinserir texto, só precisa de Python 3.

Para renderizar a fonte em PNG:

```cmd
pip install pillow
```

## 1. Inspecionar blocos

```cmd
python tools/inspect_bundle.py original/mes_data.bin
python tools/inspect_bundle.py original/event_mes_data.bin
```

## 2. Extrair texto para leitura simples

```cmd
python tools/extract_text.py original/mes_data.bin output/mes_data_decoded.txt
python tools/extract_text.py original/event_mes_data.bin output/event_mes_data_decoded.txt
```

## 3. Exportar arquivo de tradução TSV

Esse é o fluxo novo. O arquivo TSV abre no Excel, LibreOffice Calc ou VS Code.

```cmd
python tools/export_translation.py original/mes_data.bin output/mes_data.tsv
python tools/export_translation.py original/event_mes_data.bin output/event_mes_data.tsv
```

Edite só a coluna `translation`.

Por enquanto, preserve tokens como:

```text
<END> <EOF> <BOX> <NL> <PAGE> <WAIT> <2328> <1000>
```

Se a tradução ficar sem `<END>`, o importador tenta adicionar automaticamente, mas é melhor preservar os tokens.

## 4. Recriar BIN traduzido

```cmd
python tools/import_translation.py original/mes_data.bin output/mes_data.tsv output/mes_data_new.bin
python tools/import_translation.py original/event_mes_data.bin output/event_mes_data.tsv output/event_mes_data_new.bin
```

## 5. Teste de segurança

Antes de editar traduções, rode:

```cmd
python tools/roundtrip_test.py original/mes_data.bin
python tools/roundtrip_test.py original/event_mes_data.bin
```

Resultado esperado:

```text
OK: roundtrip perfeito. Sem traduções, o arquivo reconstruído é idêntico ao original.
```

Isso prova que a ferramenta consegue desmontar e remontar o arquivo sem quebrar nada quando você não altera traduções.

## 6. Renderizar fonte

```cmd
python tools/render_font.py original/font_data.bin output
```

## Estado atual

A codificação já entende:

- espaço
- números
- letras maiúsculas
- letras minúsculas
- alguns sinais de pontuação
- tokens/controles preserváveis como `<270E>`

Acentos ainda não estão implementados na fonte. O encoder converte temporariamente `á`, `ã`, `ç`, etc. para letras sem acento. Feio? Sim. Seguro? Também.
