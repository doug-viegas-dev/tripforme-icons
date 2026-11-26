import { createElement } from "react";
import { icons } from "./icons.js";
export function Icon({ name, size = 24, title, ...props }) {
  const i = icons[name];
  if (!i) return null;
  return createElement("svg", { xmlns: "http://www.w3.org/2000/svg", viewBox: "0 0 24 24", width: size, height: size, fill: "none", role: title ? "img" : undefined, "aria-hidden": title ? undefined : true, "aria-label": title, ...props, dangerouslySetInnerHTML: { __html: i.body } });
}
