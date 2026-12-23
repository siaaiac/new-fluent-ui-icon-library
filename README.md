# Fluent Color Icon Library (`custom-color`)

Biblioteca personalizável de ícones vetoriais baseada na geometria **Fluent UI System Color**, com suporte a recoloração dinâmica via paleta configurável (`palette.json`) e ícones SVG próprios (`src/custom/`).

## Estrutura
```
.
├── palette.json       # Paleta configurável de cores da biblioteca
├── icons.json         # Prefixo e lista de ícones importados de `fluent-color`
├── src/custom/        # Seus SVGs 24×24 próprios (sobrescrevem os importados)
├── build.py           # Gera dist/icons.js, dist/icons.json e dist/preview.html
└── dist/              # Artefatos prontos para uso em qualquer projeto
```

## Como usar
1. **Gerar a biblioteca e o catálogo visual:**
   ```bash
   python3 build.py
   ```
2. **Visualizar e personalizar cores:** abra `dist/preview.html` no navegador. A página é offline e inclui:
   - Busca e filtro por origem (`fluent-color` / `custom`)
   - Campos de personalização de cores (por token ou gerador rápido por cor primária/destaque)
   - Presets prontos e exportação de `palette.json`
   - Personalização do prefixo Iconify em tempo real
   - Cópia de `<iconify-icon>`, `<svg>` inline e download `.svg`
3. **Aplicar uma nova paleta no build:** substitua `palette.json` pelo arquivo exportado (ou edite diretamente) e rode `python3 build.py`.
4. **Adicionar ícone oficial do `fluent-color`:** inclua o nome (ex.: `"star-24"`) em `icons.json` e rode `python3 build.py`.
5. **Criar ícone próprio:** salve um SVG `24×24` em `src/custom/meu-icone-24.svg` e rode `python3 build.py`.

## Uso em projetos web
Inclua `dist/icons.js` após o script do `iconify-icon` (ou importe `dist/icons.json` diretamente via `addCollection`):

```html
<script src="https://code.iconify.design/iconify-icon/2.3.0/iconify-icon.min.js" defer></script>
<script src="./dist/icons.js" defer></script>
<iconify-icon icon="custom-color:home-24"></iconify-icon>
```
