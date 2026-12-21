# @tripforme/icons

Biblioteca base de ícones da TripForMe: 229 SVGs 24×24, duotone, `currentColor`.

- `svg/clima`, `svg/roteiro`, `svg/corporativo`, `svg/senses` — arquivos SVG individuais
- `manifest.json` — lista (nome, rótulo original, categoria)
- `dist/` — gerado por `npm run build` (mapa `icons`, tipos `IconName`, componente React)
- `preview.html` — catálogo visual, gerado por `npm run preview` (abrir via servidor local)

## Cores
Camada principal = `currentColor`; camada secundária = `currentColor` com `opacity=".5"`.
Para colorir, basta `color: #141b34` (ou qualquer cor) no elemento/pai. Isso já cobre as versões "N" (negativas) dos PNGs originais: use `color: #fff`.

## Uso
**HTML/CSS qualquer:** `<img>` não herda cor — use inline (`dangerouslySetInnerHTML`/include) ou `mask-image`.

**React:**
```jsx
import { Icon } from "@tripforme/icons/react";
<Icon name="aviao" size={20} className="text-navy" />
```

**Bruto:** `import { icons } from "@tripforme/icons"` → `icons["aviao"].body` (conteúdo do `<svg viewBox="0 0 24 24">`).

## Instalar em um projeto
`npm i github:doug-viegas-dev/tripforme-icons` (o `dist/` é gerado no install via `prepare`). Para atualizar: `npm update @tripforme/icons`.

## Como os SVGs foram gerados
`scripts/convert.py` vetoriza os PNGs (OpenCV): separa camada navy/cinza, contorna, ajusta Béziers e normaliza a escala para traço de 1.5 unidades. 3 ícones já eram SVG (SVG Repo, traço) e só foram recoloridos para `currentColor`. Para atualizar: `python -I scripts/convert.py "<pasta dos PNGs>" svg` e `npm run build`.
Ícones muito grandes foram limitados a 22 unidades (traço fica levemente mais fino): casal, casals, caverna, circo, circo-2, lua-de-mel, praca-2, reuniao-congregacional, solo.
