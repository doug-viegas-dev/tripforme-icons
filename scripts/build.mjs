// Gera dist/ (icons.js, index.d.ts, react.js) a partir de svg/**
import { readFileSync, writeFileSync, readdirSync, mkdirSync } from "node:fs";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const icons = {};
for (const cat of readdirSync(join(root, "svg"), { withFileTypes: true }).filter(d => d.isDirectory())) {
  for (const f of readdirSync(join(root, "svg", cat.name)).filter(f => f.endsWith(".svg"))) {
    const name = f.slice(0, -4);
    const svg = readFileSync(join(root, "svg", cat.name, f), "utf8");
    const body = svg.replace(/^[\s\S]*?<svg[^>]*>/, "").replace(/<\/svg>\s*$/, "");
    if (icons[name]) throw new Error("nome duplicado: " + name);
    icons[name] = { category: cat.name, body };
  }
}
const names = Object.keys(icons).sort();
mkdirSync(join(root, "dist"), { recursive: true });
writeFileSync(join(root, "dist/icons.js"),
  `export const icons = ${JSON.stringify(Object.fromEntries(names.map(n => [n, icons[n]])))};\n` +
  `export const viewBox = "0 0 24 24";\nexport const getIcon = (name) => icons[name];\n`);
writeFileSync(join(root, "dist/index.js"), `export * from "./icons.js";\n`);
writeFileSync(join(root, "dist/index.d.ts"),
  `export type IconName =\n${names.map(n => `  | "${n}"`).join("\n")};\n` +
  `export const icons: Record<IconName, { category: "clima" | "roteiro" | "corporativo" | "senses"; body: string }>;\n` +
  `export const viewBox: string;\nexport function getIcon(name: IconName): { category: string; body: string };\n`);
writeFileSync(join(root, "dist/react.js"),
  `import { createElement } from "react";\nimport { icons } from "./icons.js";\n` +
  `export function Icon({ name, size = 24, title, ...props }) {\n` +
  `  const i = icons[name];\n  if (!i) return null;\n` +
  `  return createElement("svg", { xmlns: "http://www.w3.org/2000/svg", viewBox: "0 0 24 24", width: size, height: size, fill: "none", role: title ? "img" : undefined, "aria-hidden": title ? undefined : true, "aria-label": title, ...props, dangerouslySetInnerHTML: { __html: i.body } });\n}\n`);
writeFileSync(join(root, "dist/react.d.ts"),
  `import type { SVGProps } from "react";\nimport type { IconName } from "./index";\n` +
  `export function Icon(props: { name: IconName; size?: number | string; title?: string } & Omit<SVGProps<SVGSVGElement>, "name">): JSX.Element | null;\n`);
console.log(names.length + " icones em dist/");
