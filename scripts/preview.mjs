// Gera preview.html (catalogo visual) a partir de svg/**
import { readdirSync, writeFileSync } from "node:fs";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";
const root = join(dirname(fileURLToPath(import.meta.url)), "..");
let n = 0, figs = "";
for (const cat of readdirSync(join(root, "svg"), { withFileTypes: true }).filter(d => d.isDirectory())) {
  for (const f of readdirSync(join(root, "svg", cat.name)).filter(f => f.endsWith(".svg"))) {
    n++; figs += `<figure><img src="svg/${cat.name}/${f}"><figcaption>${f.slice(0, -4)}</figcaption></figure>`;
  }
}
writeFileSync(join(root, "preview.html"),
`<!doctype html><meta charset=utf-8><title>TripForMe Icons</title>
<style>body{font:12px system-ui;margin:16px;color:#141b34}.g{display:grid;grid-template-columns:repeat(auto-fill,minmax(96px,1fr));gap:8px}
figure{margin:0;text-align:center;border:1px solid #e5e7eb;border-radius:8px;padding:8px}img{width:48px;height:48px}figcaption{font-size:10px;color:#666;word-break:break-all}</style>
<h2>${n} ícones · SVG 24×24 · currentColor</h2><div class=g>${figs}</div>`);
console.log("preview.html: " + n + " icones");
