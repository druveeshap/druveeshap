"""Stacks terminal.svg, snake.svg and stats.svg into ONE image (profile.svg), so the whole
profile appears at once instead of the small pictures popping in before the big terminal.

Each part keeps its own animations: its class names, keyframes and ids get a prefix
(t-, s-, a-) so the three stylesheets can't clash. Standard library only.

  python combine.py terminal.svg dist/snake.svg dist/stats.svg dist/profile.svg
"""
import re, sys

W, GAP = 1200, 28


def css_scope(css, p):
    """prefix class selectors + keyframe names, and scope rules to this part's root"""
    out, i, kf = [], 0, set(re.findall(r"@keyframes\s+([\w-]+)", css))
    while i < len(css):
        j = css.find("{", i)
        if j < 0:
            out.append(css[i:]); break
        head = css[i:j].strip()
        if head.startswith("@keyframes"):           # copy block, nested braces
            depth, k = 1, j + 1
            while depth:
                depth += {"{": 1, "}": -1}.get(css[k], 0); k += 1
            name = head.split()[1]
            out.append(f"@keyframes {p}{name}" + css[j:k]); i = k; continue
        k = css.find("}", j)
        body = css[j + 1:k]
        body = re.sub(r"(animation(?:-name)?\s*:\s*)([^;]*)",
                      lambda m: m.group(1) + " ".join(f"{p}{t}" if t in kf else t for t in m.group(2).split(" ")), body)
        sels = []
        for sel in head.split(","):
            sel = sel.strip()
            if sel.startswith(":root") or not sel:
                sels.append(sel); continue
            sel = re.sub(r"\.([A-Za-z_][\w-]*)", lambda m: f".{p}{m.group(1)}", sel)
            sels.append(f".{p}root {sel}")
        out.append(",".join(sels) + "{" + body + "}")
        i = k + 1
    return "".join(out)


def part(path, p, y):
    s = open(path, encoding="utf-8").read()
    s = re.sub(r"<\?xml[^>]*>", "", s).strip()
    root = re.match(r"<svg\b[^>]*>", s).group(0)
    vb = [float(v) for v in re.search(r'viewBox="([^"]+)"', root).group(1).replace(",", " ").split()]
    h = W * vb[3] / vb[2]
    inner = s[len(root):s.rfind("</svg>")]
    inner = re.sub(r"<style>(.*?)</style>", lambda m: "<style>" + css_scope(m.group(1), p) + "</style>", inner, flags=re.S)
    inner = re.sub(r'class="([^"]*)"', lambda m: 'class="' + " ".join(p + c for c in m.group(1).split()) + '"', inner)
    inner = re.sub(r'\bid="([^"]+)"', lambda m: f'id="{p}{m.group(1)}"', inner)
    inner = re.sub(r"url\(#([^)]+)\)", lambda m: f"url(#{p}{m.group(1)})", inner)
    inner = re.sub(r'href="#([^"]+)"', lambda m: f'href="#{p}{m.group(1)}"', inner)
    wrap = (f'<svg class="{p}root" x="0" y="{y:.1f}" width="{W}" height="{h:.1f}" '
            f'viewBox="{" ".join(f"{v:g}" for v in vb)}" overflow="hidden">{inner}</svg>')
    return wrap, h


def main(terminal, snake, stats, out):
    y, chunks = 0.0, []
    for path, p in ((terminal, "t-"), (snake, "s-"), (stats, "a-")):
        svg, h = part(path, p, y)
        chunks.append(svg); y += h + GAP
    H = y - GAP
    doc = (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
           f'width="{W}" height="{H:.0f}" viewBox="0 0 {W} {H:.0f}">' + "".join(chunks) + "</svg>")
    open(out, "w", encoding="utf-8").write(doc)
    print(f"profile.svg: {W}x{H:.0f}, {len(doc.encode()) // 1024} KB")


if __name__ == "__main__":
    main(*sys.argv[1:5])
