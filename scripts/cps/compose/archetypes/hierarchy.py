"""Hierarchies from the third reference study (references/infographic-study.md): the org-chart and bracket-tree
families of the Organizational and Neobrutalism bundles, rebuilt with rounded elbows and one lit path.

tree   - an org chart, escalation path, support tiers, programme governance or a taxonomy: top-down with bus
         connectors (wide trees stack their lower levels on rails), or left to right with brackets
"""
from __future__ import annotations

from .. import living, textfit
from ..canvas import PT_PER_IN, plain
from .base import CW, L, Ctx, Motion, diagram_headline, frame_motion, source_line

BOTTOM = 6.32
MAX_NODES, MAX_DEPTH, MAX_CHILDREN = 24, 4, 6


class Node:
    def __init__(self, d: dict, depth: int, parent: "Node | None"):
        self.title = str(d.get("title") or d.get("name") or "")
        self.subtitle = d.get("subtitle") or d.get("role")
        self.lit = bool(d.get("highlight"))
        self.depth, self.parent = depth, parent
        self.children: list[Node] = []
        self.id = d.get("id")
        self.x = self.y = self.w = self.h = 0.0
        self.side = 1                       # bilateral: -1 on the left of the root, +1 on the right
        self.want_side = d.get("side")
        self.el = None

    def walk(self):
        yield self
        for ch in self.children:
            yield from ch.walk()

    @property
    def leaves(self) -> int:
        return sum(ch.leaves for ch in self.children) if self.children else 1

    @property
    def height(self) -> int:
        return 1 + max((ch.height for ch in self.children), default=0)


def _h(text: str | None, role: str, size: float, w: float) -> float:
    return textfit.measure(plain(text or ""), role, size, w * PT_PER_IN, 1.1).height_pt / PT_PER_IN if text else 0.0


def _parse(spec: dict, ctx: Ctx) -> Node:
    """A nested `root` (title, subtitle, children) or flat `nodes` (id, parent, title, subtitle)."""
    warn = ctx.warnings.append
    count = [0]

    def build(d: dict, depth: int, parent):
        count[0] += 1
        n = Node(d, depth, parent)
        kids = list(d.get("children") or [])
        if depth + 1 >= MAX_DEPTH and kids:
            warn(f"slide {ctx.slide_no}: tree is deeper than {MAX_DEPTH} levels; '{n.title}' loses its children")
            kids = []
        if len(kids) > MAX_CHILDREN:
            warn(f"slide {ctx.slide_no}: tree node '{n.title}' has {len(kids)} children; showing {MAX_CHILDREN}")
            kids = kids[:MAX_CHILDREN]
        for k in kids:
            if count[0] >= MAX_NODES:
                warn(f"slide {ctx.slide_no}: tree has more than {MAX_NODES} nodes; split it over two slides")
                break
            n.children.append(build(k, depth + 1, n))
        return n

    if spec.get("root"):
        return build(spec["root"], 0, None)
    flat = list(spec.get("nodes") or [])
    by_id = {str(d.get("id", d.get("title"))): dict(d, children=[]) for d in flat}
    roots = []
    for d in by_id.values():
        p = d.get("parent")
        if p is not None and str(p) in by_id:
            by_id[str(p)]["children"].append(d)
        else:
            roots.append(d)
    if len(roots) != 1:
        warn(f"slide {ctx.slide_no}: tree needs exactly one node without a parent (found {len(roots)}); "
             f"the first is the root")
    return build(roots[0] if roots else {"title": "?"}, 0, None)


def _lit_path(root: Node, want) -> list[Node]:
    """The nodes from the root to the highlighted one (by `highlight: true` on a node, or the spec's
    `highlight` naming a title or id)."""
    target = next((n for n in root.walk() if n.lit), None)
    if target is None and want:
        target = next((n for n in root.walk() if want in (n.title, n.id)), None)
    path = []
    while target is not None:
        path.append(target)
        target = target.parent
    return path[::-1]


def tree(spec: dict, ctx: Ctx):
    """A hierarchy with rounded elbow connectors and one lit path from the root to what matters."""
    rec = ctx.deck.add("tree", "Title Only")
    c, m = rec.canvas, Motion(rec, ctx)
    kicker, head, top = diagram_headline(rec, spec)
    frame_motion(m, kicker, head)
    root = _parse(spec, ctx)
    nodes = list(root.walk())
    lit = set(id(n) for n in _lit_path(root, spec.get("highlight")))
    want = spec.get("variant") or spec.get("direction")
    if want not in (None, "down", "right", "bilateral"):
        ctx.warnings.append(f"slide {ctx.slide_no}: tree has no variant '{want}' (down, right, bilateral)")
        want = None
    # top-down by default: the levels that fit side by side spread across the slide, the rest stack on rails
    variant = want or "down"
    rec.meta["variant"] = variant
    top += 0.15
    cut = _down(c, root, top) if variant == "down" else \
        (_bilateral(c, root, top) if variant == "bilateral" else _right(c, root, top)) or root.height

    # ---- draw: quiet connectors first, the lit path over them (it shares their trunks), then the boxes
    accent = c.s["accent"] if c.dark else c.s["brand"]
    edges = sorted(((n, ch) for n in nodes for ch in n.children), key=lambda e: id(e[1]) in lit)
    links = {}
    for n, ch in edges:
        on = id(ch) in lit
        links[id(ch)] = living.link(c, _route(n, ch, variant, cut), name=f"Link {ch.title[:24]}",
                                    color=accent if on else c.s["rule"], width=1.6 if on else 1.0, lit=on)
    path_nodes = _lit_path(root, spec.get("highlight"))
    target = path_nodes[-1] if len(path_nodes) > 1 else None
    align_of = (lambda n: "ctr" if n.depth == 0 else ("r" if n.side < 0 else "l")) if variant == "bilateral" \
        else (lambda n: "l" if variant == "right" else "ctr")   # noqa: E731
    pad = 0.12
    # one title size per level (the largest every box at that level can hold), so boxes never drift in size
    sizes: dict = {}
    for n in nodes:
        tw = n.w - 2 * pad
        sh = _h(n.subtitle, "body", 11, tw) + 0.03 if n.subtitle else 0.0
        f = textfit.fit(plain(n.title), "body_semibold", tw * PT_PER_IN, max(0.2, n.h - 0.08 - sh) * PT_PER_IN, _size(n),
                        10.5, 1.15, max_lines=2)
        sizes[n.depth] = min(sizes.get(n.depth, 99.0), f.pt)
    texts = {}
    for n in nodes:
        name = "Tree Root" if n.depth == 0 else f"Node {n.title[:24]}"
        if n.depth == 0 or n is target:
            fill = c.s["brand"] if n.depth == 0 else accent
            box = c.shape("roundRect", n.x, n.y, n.w, n.h, name=name, role="diagram", fill=fill, adj={"adj": 16000})
            ink = c.ink(fill)
        else:
            box = c.panel(n.x, n.y, n.w, n.h, name=name, radius=0.1)
            ink = None
        n.el = box
        size, tw = sizes[n.depth], n.w - 2 * pad
        th = _title_h(n.title, size, tw)
        sh = _h(n.subtitle, "body", 11, tw) if n.subtitle else 0.0
        y = n.y + max(0.04, (n.h - th - (sh + 0.03 if sh else 0)) / 2)
        title = c.text(n.x + pad, y, tw, th + 0.02, n.title, name=f"{name} Title", size=size, min_size=size,
                       font_role="body_semibold", color=ink or c.s["text"], align=align_of(n), anchor="b" if sh else "ctr",
                       max_lines=2, container=box.id)
        sub = c.text(n.x + pad, y + th + 0.05, tw, sh + 0.02, n.subtitle, name=f"{name} Role", size=11, min_size=10.5,
                     color=ink or c.s["text_secondary"], align=align_of(n), anchor="t", max_lines=2,
                     container=box.id) if sh else None
        texts[id(n)] = (title, sub)

    # ---- motion: the root lands, then level by level its links draw away from the parent and the boxes land on
    # the beat; light then runs the lit path for good
    m.add(root.el, "zoom_fade", "after", dur=550, scale_from=0.8, level="subtle")
    for t in texts[id(root)]:
        m.add(t, "fade", "with", delay=150, dur=350, level="subtle")
    direction = "left" if variant == "right" else "top"
    for depth in range(1, root.height):
        for k, n in enumerate(x for x in nodes if x.depth == depth):
            m.add(links[id(n)], "wipe", "after" if k == 0 else "with", delay=90 * k, dur=400,
                  direction=("right" if n.side < 0 else "left") if variant == "bilateral" else direction, level="subtle")
            m.add(n.el, "zoom_fade", "with", delay=90 * k + 250, dur=400, scale_from=0.85, level="subtle")
            for t in texts[id(n)]:
                m.add(t, "fade", "with", delay=90 * k + 380, dur=300, level="subtle")
    if target is not None:
        route = None
        for a, b in zip(path_nodes, path_nodes[1:]):
            p = _route(a, b, variant, cut)
            route = p if route is None else route.then(p)
        living.halo(c, m, target.el, prst="roundRect", adj={"adj": 16000}, delay=300)
        if variant == "bilateral":
            # light runs each lit link on its own, so it never crosses the words of a box on the way
            for k, (a, b) in enumerate(zip(path_nodes, path_nodes[1:])):
                living.packets(c, m, _route(a, b, variant, cut), name=f"Tree Light {k + 1}", size=0.11, tail=2,
                               speed=1.4, rest=900, t0=0.55, delay=400 + 300 * k)
        else:
            living.packets(c, m, route, name="Tree Light", size=0.12, tail=2, speed=1.6, rest=900, t0=0.4, delay=400)
    source_line(rec, spec.get("source"))
    return rec


def _size(n: Node) -> float:
    return 15 if n.depth == 0 else (13.5 if n.depth == 1 else 12.5)


def _title_h(text: str, size: float, w: float) -> float:
    """A title's height as the canvas will set it (two lines at most)."""
    m = textfit.measure(plain(text), "body_semibold", size, w * PT_PER_IN, 1.15)
    return m.height_pt / PT_PER_IN * min(1.0, 2 / max(1, len(m.lines)))


# ------------------------------------------------------------------ layouts (set x, y, w, h on every node)
def _row_heights(root: Node, widths: dict) -> dict:
    """One box height per level: the tallest title (and role) at that level's width."""
    hs = {}
    for n in root.walk():
        w = widths.get(n.depth, 2.0) - 0.24
        need = _title_h(n.title, _size(n), w)
        if n.subtitle:
            need += _h(n.subtitle, "body", 11, w) + 0.04
        hs[n.depth] = max(hs.get(n.depth, 0.42), need + 0.16)
    return hs


def _spread(n: Node, cut: int) -> int:
    """Leaves of the tree cut off below level `cut` (what the spread rows must hold side by side)."""
    return 1 if n.depth == cut or not n.children else sum(_spread(ch, cut) for ch in n.children)


def _cut(root: Node, fit: int = 6) -> int:
    """The deepest level whose rows still fit side by side; everything below it stacks on rails."""
    for cut in range(root.height - 1, 0, -1):
        if _spread(root, cut) <= fit:
            return cut
    return 1


def _down(c, root: Node, top: float) -> int:
    """Top-down rows with bus connectors; levels below the cut stack on a rail under their row's box
    (Organizational #4-#5, Neobrutalism #178). Returns the cut level."""
    cut = _cut(root)
    nleaves = _spread(root, cut)
    gap = 0.22 if cut == root.height - 1 else 0.3
    bw = min(2.35 if cut == root.height - 1 else 2.6, (CW - gap * (nleaves - 1)) / nleaves)
    widths = {d: (bw if d else min(3.0, max(bw, 2.4))) if d <= cut else bw - 0.3 * (d - cut) for d in range(root.height)}
    hs = _row_heights(root, widths)
    rows = sum(hs[d] for d in range(cut + 1))
    stacks = [list(n.walk())[1:] for n in root.walk() if n.depth == cut]
    deepest = max((len(st) for st in stacks), default=0)
    stack_h = max((hs[d] for d in range(cut + 1, root.height)), default=0.5)
    avail = BOTTOM - top
    stack = deepest * (stack_h + 0.12) + (0.16 if deepest else 0)
    vgap = max(0.32, min(0.6 if deepest else 0.85, (avail - rows - stack) / max(1, cut)))
    room = avail - rows - vgap * cut - 0.16
    step = min(stack_h + 0.12, room / deepest) if deepest else 0
    used = rows + vgap * cut + (0.16 + deepest * step - 0.12 if deepest else 0)
    ys, y = {}, top + max(0.0, (avail - used) / 2)
    for d in range(cut + 1):
        ys[d] = y
        y += hs[d] + vgap
    span = nleaves * bw + gap * (nleaves - 1)

    def place(n: Node, left: float):
        width = _spread(n, cut) * bw + gap * (_spread(n, cut) - 1)
        n.w, n.h, n.y = widths[n.depth], hs[n.depth], ys[n.depth]
        n.x = left + (width - n.w) / 2
        if n.depth == cut:
            yy = n.y + n.h + 0.16
            for d_ in list(n.walk())[1:]:
                d_.x, d_.y, d_.w, d_.h = n.x + 0.3 * (d_.depth - cut), yy, widths[d_.depth], max(0.36, step - 0.12)
                yy += step
            return
        x = left
        for ch in n.children:
            place(ch, x)
            x += _spread(ch, cut) * (bw + gap)
    place(root, L + (CW - span) / 2)
    return cut


def _right(c, root: Node, top: float) -> None:
    levels = root.height
    hgap = 0.5
    colw = min(2.8, (CW - hgap * (levels - 1)) / levels)
    widths = {d: colw for d in range(levels)}
    hs = _row_heights(root, widths)
    nleaves = root.leaves
    slot = (BOTTOM - top) / nleaves
    leaf_y = [top + slot * (i + 0.5) for i in range(nleaves)]
    span = levels * colw + hgap * (levels - 1)
    x0 = L + (CW - span) / 2
    counter = [0]

    def place(n: Node) -> float:
        n.w, n.x = colw, x0 + n.depth * (colw + hgap)
        n.h = min(hs[n.depth], max(0.42, slot - 0.1)) if not n.children else hs[n.depth]
        if n.children:
            cy = sum(place(ch) for ch in n.children) / len(n.children)
        else:
            cy = leaf_y[counter[0]]
            counter[0] += 1
        n.y = cy - n.h / 2
        return cy
    place(root)


def _bilateral(c, root: Node, top: float) -> None:
    """A mind map that fans both ways (Neobrutalism #185-#189, Diagrams #12-#16): the root at the centre, its children
    split left and right (by `side`, or the first half to the left), each side laid out as a tree growing outward."""
    kids = root.children
    left = [k for k in kids if k.want_side == "left"]
    right = [k for k in kids if k.want_side == "right"]
    rest = [k for k in kids if k.want_side not in ("left", "right")]
    half = max(0, (len(kids) + 1) // 2 - len(left))
    left += rest[:half]
    right += rest[half:]
    for side, group in ((-1, left), (1, right)):
        for k in group:
            for n in k.walk():
                n.side = side
    levels = max(1, root.height - 1)
    hgap = 0.55
    rootw = 2.3
    colw = min(2.5, (CW / 2 - rootw / 2 - hgap * levels) / levels)
    widths = {0: rootw, **{d: colw for d in range(1, root.height)}}
    hs = _row_heights(root, widths)
    cx = L + CW / 2
    for side, group in ((-1, left), (1, right)):
        leaves = sum(k.leaves for k in group) or 1
        slot = (BOTTOM - top) / leaves
        counter = [0]

        def place(n: Node) -> float:
            n.w = colw
            inner = cx + side * (rootw / 2 + hgap + (n.depth - 1) * (colw + hgap))
            n.x = inner if side > 0 else inner - colw
            n.h = min(hs[n.depth], max(0.42, slot - 0.1)) if not n.children else hs[n.depth]
            if n.children:
                yc = sum(place(ch) for ch in n.children) / len(n.children)
            else:
                yc = top + slot * (counter[0] + 0.5)
                counter[0] += 1
            n.y = yc - n.h / 2
            return yc
        for k in group:
            place(k)
    root.w, root.h = rootw, max(hs[0], 0.7)
    root.x, root.y = cx - rootw / 2, (top + BOTTOM) / 2 - root.h / 2


def _route(a: Node, b: Node, variant: str, cut: int) -> living.Path:
    """The connector from a parent to a child: a bus with rounded elbows (down), a bracket (right), an S-curve that
    leaves and lands level (bilateral), or a rail with a short tick (stacked levels)."""
    if variant == "bilateral":
        right = b.side > 0
        p0 = (a.x + a.w if right else a.x, a.y + a.h / 2)
        p1 = (b.x if right else b.x + b.w, b.y + b.h / 2)
        dx = (p1[0] - p0[0]) * 0.45
        return living.Path(p0, [((p0[0] + dx, p0[1]), (p1[0] - dx, p1[1]), p1)])
    if variant == "right":
        y0, y1 = a.y + a.h / 2, b.y + b.h / 2
        xm = a.x + a.w + (b.x - a.x - a.w) / 2
        if abs(y0 - y1) < 0.01:
            return living.Path.line((a.x + a.w, y0), (b.x, y1))
        return living.fillet([(a.x + a.w, y0), (xm, y0), (xm, y1), (b.x, y1)], radius=0.1)
    if variant == "down" and b.depth > cut:
        xr = a.x + 0.15
        return living.fillet([(xr, a.y + a.h), (xr, b.y + b.h / 2), (b.x, b.y + b.h / 2)], radius=0.08)
    x0, x1 = a.x + a.w / 2, b.x + b.w / 2
    bus = a.y + a.h + (b.y - a.y - a.h) / 2
    if abs(x0 - x1) < 0.01:
        return living.Path.line((x0, a.y + a.h), (x1, b.y))
    return living.fillet([(x0, a.y + a.h), (x0, bus), (x1, bus), (x1, b.y)], radius=0.1)
