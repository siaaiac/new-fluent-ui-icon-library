# Fluent Color Icon Library

Biblioteca personalizável de ícones vetoriais baseada em **Fluent UI System Color** (`16px` a `48px`), com **Web Component nativo `<f-icon>`**, zero dependências externas e recoloração dinâmica via paleta configurável (`palette.json`).

## Estrutura
```
.
├── palette.json                 # Paleta configurável de cores da biblioteca
├── icons.json                   # Prefixo e lista de ícones incluídos no build
├── src/fluentui-system-icons/   # 890 SVGs originais importados localmente
├── src/custom/                  # SVGs próprios (24×24, sobrescrevem os importados)
├── build.py                     # Compila dist/icons.js, dist/icons.json, dist/preview.html e index.html
├── index.html                   # Catálogo visual offline (publicado no GitHub Pages)
└── dist/                        # Artefatos prontos para uso em qualquer projeto
```

## Como usar no seu projeto web
Carregue apenas `dist/icons.js` (nenhuma CDN externa necessária):

```html
<script src="./dist/icons.js" defer></script>

<!-- Web Component nativo -->
<f-icon name="home-24" size="24"></f-icon>
<f-icon name="wallet-24" size="32"></f-icon>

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
1. **Gerar a biblioteca e o catálogo:**
   ```bash
   python3 build.py
   ```
2. **Visualizar e personalizar cores:** abra [index.html](index.html) (ou `dist/preview.html`) no navegador.
   - Busca em tempo real, filtros por categoria e dimensão nativa (`16px` a `48px`)
   - Aba **Colorido** com os 890 SVGs originais da Microsoft
   - Gerador rápido (Primária/Destaque), presets prontos e exportação de `palette.json`
   - Cópia direta de `<f-icon>`, SVG inline e download `.svg`
3. **Adicionar novo ícone:** salve um SVG em `src/custom/meu-icone-24.svg` e rode `python3 build.py`.
4. **Aplicar uma nova paleta no build:** substitua `palette.json` pelo arquivo exportado e rode `python3 build.py`.
