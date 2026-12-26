# New Fluent UI Icon Library (`v3.15.1`)

Biblioteca personalizável de ícones vetoriais baseada em **Fluent UI System Color**, com **2.484 ícones** em **duas versões** (**Coloridos** com gradiente e **Sólidos** sem gradientes), cobrindo todos os tamanhos (`16px`, `20px`, `24px`, `28px`, `32px` e `48px`), **paleta enxuta de 8 cores base + 2 tons semânticos vermelhos para exclusão** (`palette.json`) e **Web Component nativo `<f-icon>`** (zero dependências externas).

**Catálogo público (GitHub Pages):** https://siaaiac.github.io/new-fluent-ui-icon-library/

## Destaques
- **Paleta enxuta e semântica** (`primary_dark`, `primary`, `primary_mid`, `primary_light`, `accent_dark`, `accent`, `accent_light`, `neutral` + `danger` e `danger_dark` para ícones de exclusão/cancelamento) — fácil de personalizar e recolorir.
- **2.484 ícones Coloridos (Gradiente)** (`dist/icons.js` / `dist/icons.json`) — `414` ícones base × `6` tamanhos (`16`, `20`, `24`, `28`, `32` e `48px`).
- **2.484 ícones Sólidos (sem gradientes)** (`dist/icons-solid.js` / `dist/icons-solid.json`) — prontos para uso leve e recoloração limpa.
- **890 SVGs originais** da Microsoft preservados localmente na aba **Microsoft**.
- **Zero dependências externas / sem CDN:** substitui totalmente o Iconify pelo Web Component nativo `<f-icon>`.
- **Recoloração ao vivo:** altere qualquer cor da paleta, gere tons automaticamente por cor **Primária** + **Destaque** ou aplique presets prontos no catálogo.
- **15 categorias organizadas** no catálogo (incluindo **Educação**; sem categoria `custom` separada — todos os ícones compõem a biblioteca).

## Estrutura
```
.
├── palette.json                 # Paleta configurável de cores da biblioteca
├── icons.json                   # Prefixo e lista de ícones incluídos no build
├── src/fluentui-system-icons/   # 890 SVGs originais importados localmente (MIT)
├── src/custom/                  # 248 SVGs próprios (24×24, sobrescrevem os importados)
├── build.py                     # Compila dist/icons*.js/json, dist/preview.html e index.html
├── index.html                   # Catálogo visual offline (publicado no GitHub Pages)
└── dist/                        # Artefatos prontos para uso em qualquer projeto
```

## Como usar no seu projeto web
Carregue `dist/icons.js` (versão **Gradiente**) ou `dist/icons-solid.js` (versão **Sólido**, sem gradientes) — nenhuma CDN externa necessária:

```html
<!-- Versão com gradientes -->
<script src="./dist/icons.js" defer></script>

<!-- Ou versão com cores sólidas (sem gradientes) -->
<!-- <script src="./dist/icons-solid.js" defer></script> -->

<!-- Web Component nativo -->
<f-icon name="home-24" size="24"></f-icon>
<f-icon name="wallet-32" size="32"></f-icon>

<!-- Ou via atributo data-icon -->
<span data-icon="document-pdf-24" data-size="24"></span>
```

### API JavaScript (`window.FIconLibrary`)
```js
// Renderizar SVG inline
const svg = FIconLibrary.render("home-24", { size: 24 });

// Recolorir todos os ícones <f-icon> e [data-icon] da página em tempo real
FIconLibrary.setPalette({ primary: "#0B5CAD", accent: "#00C2B8" });

// Restaurar paleta padrão
FIconLibrary.resetPalette();

// Listar ou checar existência
FIconLibrary.list();
FIconLibrary.has("wallet-24"); // true
```

## Desenvolvimento e build
1. **Gerar a biblioteca e o catálogo (100% offline):**
   ```bash
   python3 build.py
   ```
   O script preserva todas as variantes nativas existentes e gera automaticamente qualquer tamanho ausente em `16`, `20`, `24`, `28`, `32` e `48px`.
2. **Visualizar e personalizar cores:** abra [index.html](index.html) (ou `dist/preview.html`) no navegador.
   - Busca em tempo real, filtros por categoria com contagem e filtro por dimensão nativa (`16px` a `48px`)
   - Aba **Microsoft** com os 890 SVGs originais da Microsoft
   - Gerador rápido (Primária/Destaque), presets prontos e exportação de `palette.json`
   - Modal com régua de escalas, cópia direta de `<f-icon>`, SVG inline e download `.svg`
3. **Adicionar novo ícone:** salve um SVG em `src/custom/meu-icone-24.svg` e rode `python3 build.py` — todos os 6 tamanhos serão gerados automaticamente.
4. **Aplicar uma nova paleta no build:** substitua `palette.json` pelo arquivo exportado e rode `python3 build.py`.
