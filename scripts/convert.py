"""PNG duotone -> SVG (24x24, currentColor).

Camada primaria (azul-marinho no original) -> fill="currentColor"
Camada secundaria (cinza)                  -> fill="currentColor" opacity=".5"
Escala normalizada para que o traco tenha 1.5 unidades (padrao da familia Solar).

Uso: python -I convert.py <pasta-origem> <pasta-saida> [--report]
"""
import sys, os, re, glob, json, shutil, unicodedata
import numpy as np, cv2
from PIL import Image

Image.MAX_IMAGE_PIXELS = None
WORK = 1024          # lado maior no raster de trabalho
STROKE_UNITS = 1.5   # espessura alvo do traco
MAX_UNITS = 22.0     # caixa maxima do icone no canvas 24
SECONDARY_OPACITY = "0.5"

CATS = {"1. Ícones Clima": "clima", "2. Ícones Roteiro": "roteiro", "3. Ícones Corporativos": "corporativo"}


def slug(name):
    s = unicodedata.normalize("NFD", name)
    s = "".join(c for c in s if unicodedata.category(c) != "Mn").lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s


def load(path):
    im = Image.open(path).convert("RGBA")
    w, h = im.size
    k = WORK / max(w, h)
    nw, nh = max(1, round(w * k)), max(1, round(h * k))
    pad = 24
    a = np.array(im).astype(np.float32)
    if (a[..., 3] > 250).mean() > 0.9:      # PNG sem transparencia: deriva alpha do fundo
        border = np.concatenate([a[0, :, :3], a[-1, :, :3], a[:, 0, :3], a[:, -1, :3]])
        bg = np.median(border, axis=0)
        ref = np.linalg.norm(np.array([163., 165., 175.]) - bg)    # distancia do cinza secundario
        a[..., 3] = np.clip(np.linalg.norm(a[..., :3] - bg, axis=2) / ref, 0, 1) * 255
        print("  fundo opaco:", os.path.basename(path), bg.astype(int).tolist())
    # alpha-premultiplied resize evita franjas
    al = a[..., 3:4] / 255.0
    pm = np.concatenate([a[..., :3] * al, al * 255], axis=2)
    interp = cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC
    pm = cv2.resize(pm, (nw, nh), interpolation=interp)
    alpha = np.clip(pm[..., 3] / 255.0, 0, 1)
    rgb = pm[..., :3] / np.maximum(alpha[..., None], 1e-3)
    alpha = np.pad(alpha, pad)
    rgb = np.pad(rgb, ((pad, pad), (pad, pad), (0, 0)))
    return alpha, rgb


def masks(alpha, rgb):
    alpha = cv2.GaussianBlur(alpha, (0, 0), 1.0)
    ink = alpha > 0.5
    luma = rgb @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
    luma = cv2.GaussianBlur(luma.astype(np.float32), (0, 0), 1.2)
    prim = ink & (luma < 100)
    # speckles
    def clean(m, minarea=40):
        m = m.astype(np.uint8)
        n, lab, st, _ = cv2.connectedComponentsWithStats(m, connectivity=8)
        keep = np.zeros(n, bool); keep[1:] = st[1:, cv2.CC_STAT_AREA] >= minarea
        return keep[lab]
    return clean(ink), clean(prim)


def stroke_px(ink):
    d = cv2.distanceTransform(ink.astype(np.uint8), cv2.DIST_L2, 5)
    mx = cv2.dilate(d, np.ones((5, 5), np.uint8))
    ridge = (d >= mx - 1e-3) & (d > 3)
    v = d[ridge] * 2
    if v.size == 0:
        return 40.0
    hist, edges = np.histogram(v, bins=np.arange(4, v.max() + 3, 2))
    i = int(np.argmax(hist))
    return float((edges[i] + edges[i + 1]) / 2)


def contours(mask):
    m = cv2.GaussianBlur(mask.astype(np.float32), (0, 0), 1.5)
    m = (m > 0.5).astype(np.uint8)
    cs, hier = cv2.findContours(m, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    out = []
    for c in cs:
        if cv2.contourArea(c) < 40:
            continue
        ap = cv2.approxPolyDP(c, 1.3, True)[:, 0, :].astype(np.float64)
        if len(ap) >= 3:
            out.append(ap)
    return out


def to_path(poly, tf):
    p = tf(poly)
    n = len(p)
    nxt = np.roll(p, -1, 0); prv = np.roll(p, 1, 0)
    lo = np.linalg.norm(p - prv, axis=1); ln = np.linalg.norm(nxt - p, axis=1)
    tan = np.zeros_like(p)
    for i in range(n):
        a, b = p[i] - prv[i], nxt[i] - p[i]
        la, lb = lo[i], ln[i]
        if la < 1e-9 or lb < 1e-9:
            continue
        cosang = np.dot(a, b) / (la * lb)
        if cosang < 0.5:                    # curva > 60 graus: canto vivo
            continue
        if la > 3.5 * lb:   tan[i] = a / la          # segue o lado longo
        elif lb > 3.5 * la: tan[i] = b / lb
        else:
            t = nxt[i] - prv[i]; tl = np.linalg.norm(t)
            tan[i] = t / tl if tl > 1e-9 else 0
    f = lambda v: ("%.2f" % v).rstrip("0").rstrip(".")
    d = "M%s %s" % (f(p[0][0]), f(p[0][1]))
    for i in range(n):
        j = (i + 1) % n
        L = np.linalg.norm(p[j] - p[i])
        c1 = p[i] + tan[i] * L / 3
        c2 = p[j] - tan[j] * L / 3
        if not tan[i].any() and not tan[j].any():
            d += "L%s %s" % (f(p[j][0]), f(p[j][1]))
        else:
            d += "C%s %s %s %s %s %s" % (f(c1[0]), f(c1[1]), f(c2[0]), f(c2[1]), f(p[j][0]), f(p[j][1]))
    return d + "Z"


def convert(path):
    alpha, rgb = load(path)
    ink, prim = masks(alpha, rgb)
    sp = stroke_px(ink)
    scale = STROKE_UNITS / sp                      # unidades por px
    ys, xs = np.nonzero(ink)
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    w, h = (x1 - x0) * scale, (y1 - y0) * scale
    clamp = 1.0
    if max(w, h) > MAX_UNITS:
        clamp = MAX_UNITS / max(w, h); scale *= clamp
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    tf = lambda P: (P - np.array([cx, cy])) * scale + 12
    sec_only = ink & ~cv2.dilate(prim.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    has_sec = sec_only.sum() > 400
    paths = {}
    paths["primary"] = " ".join(to_path(c, tf) for c in contours(prim)) if prim.any() else ""
    # secundario desenhado por baixo: tinta inteira (sem frestas); so se existir cinza de verdade
    paths["secondary"] = " ".join(to_path(c, tf) for c in contours(ink)) if has_sec else ""
    return paths, dict(stroke_px=round(sp, 1), clamp=round(clamp, 3), bbox=(round(w * clamp, 1), round(h * clamp, 1)), has_sec=bool(has_sec))


def svg_of(paths):
    parts = []
    if paths["secondary"]:
        parts.append('<path fill="currentColor" opacity="%s" fill-rule="evenodd" d="%s"/>' % (SECONDARY_OPACITY, paths["secondary"]))
    if paths["primary"]:
        parts.append('<path fill="currentColor" fill-rule="evenodd" d="%s"/>' % paths["primary"])
    return '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none">%s</svg>\n' % "".join(parts)


if __name__ == "__main__":
    src, dst = sys.argv[1], sys.argv[2]
    manifest, report, used = [], {}, set()
    for folder, cat in CATS.items():
        os.makedirs(os.path.join(dst, cat), exist_ok=True)
        for f in sorted(glob.glob(os.path.join(src, folder, "*"))):
            base, ext = os.path.splitext(os.path.basename(f))
            ext = ext.lower()
            if ext == ".png":
                if re.search(r"\sN$", base):      # variantes "negativas": currentColor ja cobre
                    continue
                paths, info = convert(f)
                out = svg_of(paths)
                report[cat + "/" + base] = info
            elif ext == ".svg":
                out = open(f, encoding="utf-8").read()
                out = re.sub(r"<\?xml.*?\?>|<!--.*?-->", "", out, flags=re.S).strip()
                out = re.sub(r'\s(width|height)="800px"', "", out)
                out = out.replace("#1C274C", "currentColor")
                out = re.sub(r"\s+", " ", out).replace("> <", "><") + "\n"
            else:
                continue
            name = slug(base)
            if name in used:                  # mesmo nome em outra categoria
                name = name + "-" + cat
            used.add(name)
            open(os.path.join(dst, cat, name + ".svg"), "w", encoding="utf-8").write(out)
            manifest.append({"name": name, "label": base, "category": cat})
    json.dump(manifest, open(os.path.join(dst, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(report, open(os.path.join(dst, "report.json"), "w"), indent=1)
    print(len(manifest), "icones")
