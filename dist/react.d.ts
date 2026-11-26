import type { SVGProps } from "react";
import type { IconName } from "./index";
export function Icon(props: { name: IconName; size?: number | string; title?: string } & Omit<SVGProps<SVGSVGElement>, "name">): JSX.Element | null;
