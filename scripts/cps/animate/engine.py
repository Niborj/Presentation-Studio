"""Native PowerPoint animation and transition emitter.

The XML produced here mirrors what PowerPoint for Mac 16.x writes itself (captured
as golden fixtures in tests/fixtures/powerpoint_golden_*.pptx):

  mainSeq
    click group  (cond delay=indefinite [+ onBegin when it auto-starts])
      timed sub-group (cond delay = when the previous sub-group ends)
        effect   (presetID/presetClass/presetSubtype, nodeType click|with|afterEffect)

Effects reference shapes by their cNvPr id (spid). Ids are only unique within a
slide, so plans are always built *after* the slide's shapes exist, and the
validator re-checks every reference (cps.validate.package.check_timing).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable

from lxml import etree

NS = {
    "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "mc": "http://schemas.openxmlformats.org/markup-compatibility/2006",
    "p14": "http://schemas.microsoft.com/office/powerpoint/2010/main",
    "p159": "http://schemas.microsoft.com/office/powerpoint/2015/09/main",
}
P = "{%s}" % NS["p"]

# UI direction ("enters from") -> (presetSubtype, wipe filter). PowerPoint names the
# filter after the direction of travel, so "from left" wipes *rightwards*.
# subtype = where the wipe starts; filter = the direction it travels (From Left wipes right, From Bottom wipes up)
WIPE_DIR = {"left": (8, "wipe(right)"), "right": (2, "wipe(left)"), "top": (1, "wipe(down)"), "bottom": (4, "wipe(up)")}

ENTRANCE = {"appear", "fade", "float_up", "float_down", "wipe", "zoom_fade", "kinetic_word", "kinetic_letter", "rise_word",
            "split", "wheel", "glide"}
EMPHASIS = {"pulse", "grow", "dim", "undim", "color_accent", "spin", "spin_slow", "ripple", "breathe"}
EXIT = {"fade_out"}
PATH = {"travel"}
MEDIA = {"media_play"}           # 'Play' on an embedded video (presetClass mediacall)


@dataclass
class Effect:
    spid: int
    kind: str
    trigger: str = "after"          # click | with | after
    delay_ms: int = 0
    dur_ms: int = 500
    direction: str = "left"         # wipe / travel origin side
    paragraph: int | None = None    # build a single paragraph of a text body
    path: str | None = None         # travel: "M 0 0 L 0.2 0 E" (fractions of slide size)
    scale_from: float = 0.7         # zoom_fade start scale
    offset: float = 0.035           # float distance (fraction of slide height)
    color: str = "00FFCC"           # color_accent target
    word_gap_pct: int = 12          # kinetic_word: delay between words, % of duration
    chart: str | None = None        # chart build: "category" | "series"
    chart_steps: int = 0            # number of categories/series for chart builds
    decel: bool = True
    is_text_shape: bool = True      # p:sp with a txBody (needs a <p:bldP>)
    is_graphic: bool = False        # graphicFrame (chart) -> <p:bldGraphic>
    repeat: int | None = None       # n repeats, or -1 for an endless loop
    ambient: bool = False           # runs alongside the build; never delays 'after previous' steps
    scale_by: float = 1.1           # grow: final scale
    turn: float = 360.0             # spin: degrees per run (negative turns anticlockwise)
    fade_ends: bool = False         # travel: fade in as it leaves, fade out as it arrives (a packet of light)
    rest_ms: int = 0                # travel: hidden pause after each run, before a loop sends it again
    depth: float = 0.6              # breathe: how far the light dims at the bottom of each breath (0-1)
    dx: float = 0.0                 # glide: start offset as a fraction of slide width (+ = from the right)
    dy: float = 0.0                 # glide: start offset as a fraction of slide height (+ = from below)
    bounce: int = 0                 # glide/float: the landing bounces for the last n% of the move (PowerPoint's
                                    # 'Bounce end', a p14 attribute: the slide's timing is then wrapped for older readers)


@dataclass
class MediaNode:
    """An embedded video's own timing: its media node, and a click on the video toggling pause."""
    spid: int
    volume: int = 80                # percent
    loop: bool = False
    fullscreen: bool = False
    click_pause: bool = True


@dataclass
class MotionPlan:
    effects: list[Effect] = field(default_factory=list)
    media: list[MediaNode] = field(default_factory=list)

    def add(self, *effects: Effect) -> "MotionPlan":
        self.effects.extend(effects)
        return self

    def __bool__(self) -> bool:
        return bool(self.effects) or bool(self.media)


class _Ids:
    def __init__(self) -> None:
        self.n = 0

    def __call__(self) -> str:
        self.n += 1
        return str(self.n)


_NSMAP = {"p": NS["p"], "a": NS["a"]}


def _x(tag: str, attrib: dict | None = None, *children) -> etree._Element:
    pfx, name = tag.split(":")
    el = etree.Element("{%s}%s" % (NS[pfx], name), nsmap=_NSMAP)
    for k, v in (attrib or {}).items():
        el.set(k, str(v))
    for c in children:
        if c is not None:
            el.append(c)
    return el


def _tgt(e: Effect, chart_cat: int | None = None, chart_bg: bool = False) -> etree._Element:
    sp = _x("p:spTgt", {"spid": e.spid})
    if e.paragraph is not None:
        sp.append(_x("p:txEl", None, _x("p:pRg", {"st": e.paragraph, "end": e.paragraph})))
    if chart_bg or chart_cat is not None:
        if chart_bg:
            attrs = {"seriesIdx": "-3", "categoryIdx": "-3", "bldStep": "gridLegend"}
        elif e.chart == "series":
            attrs = {"seriesIdx": chart_cat, "categoryIdx": "-4", "bldStep": "series"}
        else:
            attrs = {"seriesIdx": "-4", "categoryIdx": chart_cat, "bldStep": "category"}
        sp.append(_x("p:graphicEl", None, _x("a:chart", attrs)))
    return _x("p:tgtEl", None, sp)


def _cbhvr(ids: _Ids, e: Effect, dur, attr_names: Iterable[str] = (), fill_hold=True, delay=None,
           additive=None, extra_ctn: dict | None = None, **tk) -> etree._Element:
    ctn_attrs = {"id": ids(), "dur": dur}
    if fill_hold:
        ctn_attrs["fill"] = "hold"
    if extra_ctn:
        ctn_attrs.update(extra_ctn)
    ctn = _x("p:cTn", ctn_attrs)
    if delay is not None:
        ctn.append(_x("p:stCondLst", None, _x("p:cond", {"delay": delay})))
    b = _x("p:cBhvr", {"additive": additive} if additive else None, ctn, _tgt(e, **tk))
    if attr_names:
        b.append(_x("p:attrNameLst", None, *[_text(_x("p:attrName"), n) for n in attr_names]))
    return b


def _text(el, t):
    el.text = t
    return el


def _set_visibility(ids, e, value="visible", delay=0, **tk):
    s = _x("p:set", None, _cbhvr(ids, e, 1, ["style.visibility"], delay=delay, **tk))
    s.append(_x("p:to", None, _x("p:strVal", {"val": value})))
    return s


def _anim_effect(ids, e, transition, filt, dur, **tk):
    return _x("p:animEffect", {"transition": transition, "filter": filt},
              _cbhvr(ids, e, dur, fill_hold=False, **tk))


def _anim_prop(ids, e, prop, frm, to, dur, from_is_float=False):
    a = _x("p:anim", {"calcmode": "lin", "valueType": "num"}, _cbhvr(ids, e, dur, [prop]))
    v0 = _x("p:fltVal", {"val": frm}) if from_is_float else _x("p:strVal", {"val": frm})
    a.append(_x("p:tavLst", None,
                _x("p:tav", {"tm": 0}, _x("p:val", None, v0)),
                _x("p:tav", {"tm": 100000}, _x("p:val", None, _x("p:strVal", {"val": to})))))
    return a


def _behaviours(ids: _Ids, e: Effect, **tk) -> tuple[str, int, int, list]:
    """Return (presetClass, presetID, presetSubtype, behaviour elements)."""
    d = e.dur_ms
    k = e.kind
    if k == "appear":
        return "entr", 1, 0, [_set_visibility(ids, e, **tk)]
    if k in ("fade", "kinetic_word", "kinetic_letter"):
        return "entr", 10, 0, [_set_visibility(ids, e, **tk), _anim_effect(ids, e, "in", "fade", d, **tk)]
    if k in ("float_up", "float_down"):
        sign = "+" if k == "float_up" else "-"
        # PowerPoint names the effect by its preset: 42 is Ascend, 47 Descend. A part that settles from above
        # written as 42 was read back as "ascend" and failed the motion check (1.26, the portico's lintel)
        return "entr", 42 if k == "float_up" else 47, 0, [
            _set_visibility(ids, e, **tk),
            _anim_effect(ids, e, "in", "fade", d, **tk),
            _anim_prop(ids, e, "ppt_x", "#ppt_x", "#ppt_x", d),
            _anim_prop(ids, e, "ppt_y", f"#ppt_y{sign}{e.offset:g}", "#ppt_y", d),
        ]
    if k == "glide":
        # the infographic bundles' signature arrival: a part fades in while sliding home along a direction -
        # an isometric block down its diagonal, a puzzle piece into its socket, a parallax layer by its depth
        return "entr", 42, 0, [
            _set_visibility(ids, e, **tk),
            _anim_effect(ids, e, "in", "fade", d, **tk),
            _anim_prop(ids, e, "ppt_x", f"#ppt_x{e.dx:+g}", "#ppt_x", d),
            _anim_prop(ids, e, "ppt_y", f"#ppt_y{e.dy:+g}", "#ppt_y", d),
        ]
    if k == "rise_word":
        # Robin-Video's masked rise: each word is revealed upward from its own baseline
        sub, filt = WIPE_DIR["bottom"]
        return "entr", 22, sub, [_set_visibility(ids, e, **tk), _anim_effect(ids, e, "in", filt, d, **tk)]
    if k == "wipe":
        sub, filt = WIPE_DIR[e.direction]
        return "entr", 22, sub, [_set_visibility(ids, e, **tk), _anim_effect(ids, e, "in", filt, d, **tk)]
    if k == "split":
        return "entr", 16, 21, [_set_visibility(ids, e, **tk), _anim_effect(ids, e, "in", "barn(inVertical)", d, **tk)]
    if k == "wheel":
        return "entr", 21, 1, [_set_visibility(ids, e, **tk), _anim_effect(ids, e, "in", "wheel(1)", d, **tk)]
    if k == "zoom_fade":
        s = f"{e.scale_from:g}"
        return "entr", 53, 16, [
            _set_visibility(ids, e, **tk),
            _anim_prop(ids, e, "ppt_w", f"#ppt_w*{s}", "#ppt_w", d),
            _anim_prop(ids, e, "ppt_h", f"#ppt_h*{s}", "#ppt_h", d),
            _anim_effect(ids, e, "in", "fade", d, **tk),
        ]
    if k == "fade_out":
        return "exit", 10, 0, [
            _anim_effect(ids, e, "out", "fade", d, **tk),
            _set_visibility(ids, e, "hidden", delay=max(0, d - 1), **tk),
        ]
    if k == "pulse":
        fx = _x("p:animEffect", {"transition": "out", "filter": "fade"},
                _cbhvr(ids, e, d, fill_hold=False, extra_ctn={"tmFilter": "0, 0; .2, .5; .8, .5; 1, 0"}))
        sc = _x("p:animScale", None, _cbhvr(ids, e, d // 2, extra_ctn={"autoRev": "1"}),
                _x("p:by", {"x": 105000, "y": 105000}))
        return "emph", 26, 0, [fx, sc]
    if k == "grow":
        by = int(round(e.scale_by * 100000))
        return "emph", 6, 0, [_x("p:animScale", None, _cbhvr(ids, e, d), _x("p:by", {"x": by, "y": by}))]
    if k == "media_play":
        # what PowerPoint writes for Playback > Start (In Click Sequence / Automatically): a mediacall
        # whose behaviour lasts as long as the video
        cmd = _x("p:cmd", {"type": "call", "cmd": "playFrom(0.0)"}, _cbhvr(ids, e, d))
        return "mediacall", 1, 0, [cmd]
    if k in ("spin", "spin_slow"):
        return "emph", 8, 0, [_x("p:animRot", {"by": int(e.turn * 60000)}, _cbhvr(ids, e, d, ["r"]))]
    if k == "breathe":
        # a slow Flash Bulb: the light dims and swells a touch, then returns - looped, it reads as a live part
        fx = _x("p:animEffect", {"transition": "out", "filter": "fade"},
                _cbhvr(ids, e, d, fill_hold=False, extra_ctn={"tmFilter": f"0, 0; .5, {e.depth:.2f}; 1, 0"}))
        by = int(round(e.scale_by * 100000))
        sc = _x("p:animScale", None, _cbhvr(ids, e, d // 2, extra_ctn={"autoRev": "1"}), _x("p:by", {"x": by, "y": by}))
        return "emph", 26, 0, [fx, sc]
    if k == "ripple":
        # radar ripple: grow and fade out together, looped (a Grow/Shrink with a fade-out filter)
        sc = _x("p:animScale", None, _cbhvr(ids, e, d), _x("p:by", {"x": 230000, "y": 230000}))
        fx = _x("p:animEffect", {"transition": "out", "filter": "fade"}, _cbhvr(ids, e, d, fill_hold=False))
        return "emph", 6, 0, [sc, fx]
    if k in ("dim", "undim"):
        val = "0.35" if k == "dim" else "1"
        s = _x("p:set", None, _cbhvr(ids, e, "indefinite", ["style.opacity"], fill_hold=False))
        s.append(_x("p:to", None, _x("p:strVal", {"val": val})))
        fx = _x("p:animEffect", {"filter": "image", "prLst": f"opacity: {val}"},
                _cbhvr(ids, e, "indefinite", fill_hold=False))
        fx[0].set("rctx", "IE")
        return "emph", 9, 0, [s, fx]
    if k == "color_accent":
        clr = _x("p:animClr", {"clrSpc": "rgb", "dir": "cw"}, _cbhvr(ids, e, d, ["fillcolor"]))
        clr.append(_x("p:to", None, _x("a:srgbClr", {"val": e.color})))
        s1 = _x("p:set", None, _cbhvr(ids, e, d, ["fill.type"]))
        s1.append(_x("p:to", None, _x("p:strVal", {"val": "solid"})))
        s2 = _x("p:set", None, _cbhvr(ids, e, d, ["fill.on"]))
        s2.append(_x("p:to", None, _x("p:strVal", {"val": "true"})))
        return "emph", 1, 2, [clr, s1, s2]
    if k == "travel":
        path = e.path or "M 0 0 L 0.25 0 E"
        m = _x("p:animMotion", {"origin": "layout", "path": path, "pathEditMode": "relative", "ptsTypes": ""},
               _cbhvr(ids, e, d, ["ppt_x", "ppt_y"]))
        out = [m]
        if e.fade_ends or e.rest_ms:
            # one timeline for the whole cycle (run + rest): the light fades up as it leaves, out as it
            # arrives, and stays dark through the rest, so a loop never shows the jump back to the start
            cycle = d + max(0, e.rest_ms)
            f = d / cycle
            if e.fade_ends:
                tm = f"0, 1; {f * 0.12:.3f}, 0; {f * 0.86:.3f}, 0; {f:.3f}, 1; 1, 1"
            else:
                tm = f"0, 0; {f:.3f}, 0; {min(1.0, f + 0.001):.3f}, 1; 1, 1"
            out.append(_x("p:animEffect", {"transition": "out", "filter": "fade"},
                          _cbhvr(ids, e, cycle, fill_hold=False, extra_ctn={"tmFilter": tm})))
        return "path", 0, 0, out
    raise ValueError(f"unknown effect kind {k!r}")


def _effect_par(ids: _Ids, e: Effect, node_type: str, grp: int, **tk) -> etree._Element:
    ctn_id = ids()
    cls, pid, sub, behaviours = _behaviours(ids, e, **tk)
    attrs = {"id": ctn_id, "presetID": pid, "presetClass": cls, "presetSubtype": sub}
    looping = e.repeat is not None and e.repeat < 0
    if (cls == "path" and not looping) or e.decel and cls == "entr" and e.kind not in ("appear",):

        attrs["decel"] = "100000" if cls == "entr" else "50000"
        if cls == "path":
            attrs["accel"] = "50000"
    if e.repeat:
        attrs["repeatCount"] = "indefinite" if e.repeat < 0 else str(e.repeat * 1000)
    if not (cls == "emph" and e.kind in ("dim", "undim")):
        attrs["fill"] = "hold"
    if cls != "mediacall":                       # media commands carry no build group (as PowerPoint writes them)
        attrs["grpId"] = grp
    attrs["nodeType"] = node_type
    ctn = _x("p:cTn", attrs, _x("p:stCondLst", None, _x("p:cond", {"delay": e.delay_ms})))
    if e.kind in ("kinetic_word", "kinetic_letter", "rise_word"):
        ctn.append(_x("p:iterate", {"type": "lt" if e.kind == "kinetic_letter" else "wd"},
                      _x("p:tmPct", {"val": e.word_gap_pct * 1000})))
    ctn.append(_x("p:childTnLst", None, *behaviours))
    if e.bounce and e.kind in ("glide", "float_up", "float_down", "spin", "spin_slow"):
        # recorded here, written once the timing root declares the p14 prefix (see build_timing)
        ctn.set("_bounce", str(int(e.bounce) * 1000))
    return _x("p:par", None, ctn)


def _effect_span(e: Effect) -> int:
    if e.ambient or (e.repeat is not None and e.repeat < 0):
        return 0                                  # parallel/looping motion never holds up the build
    span = e.delay_ms + e.dur_ms
    if e.kind in ("kinetic_word", "rise_word"):
        span = e.delay_ms + int(e.dur_ms * 2.2)   # words overlap; ~2.2x covers a typical line
    if e.kind == "kinetic_letter":
        span = e.delay_ms + int(e.dur_ms * 3.0)
    if e.kind in ("dim", "undim"):
        span = e.delay_ms + 1
    return span


def build_timing(plan: MotionPlan) -> etree._Element | None:
    if not plan:
        return None
    ids = _Ids()
    root_ctn = _x("p:cTn", {"id": ids(), "dur": "indefinite", "restart": "never", "nodeType": "tmRoot"})
    main_ctn = _x("p:cTn", {"id": ids(), "dur": "indefinite", "nodeType": "mainSeq"})
    main_children = _x("p:childTnLst")
    main_ctn.append(main_children)

    # expand chart builds into one effect per step (background + categories)
    expanded: list[tuple[Effect, dict]] = []
    for e in plan.effects:
        if e.chart and e.chart_steps:
            expanded.append((e, {"chart_bg": True}))
            for i in range(e.chart_steps):
                step = Effect(**{**e.__dict__, "trigger": "after", "delay_ms": 0})
                expanded.append((step, {"chart_cat": i}))
        else:
            expanded.append((e, {}))

    # PowerPoint gives every whole-shape effect on a shape its own build group (grpId);
    # two effects sharing a grpId on one shape make PowerPoint silently drop the second.
    # Paragraph builds of one text body share a single group (one <p:bldP build="p">).
    next_grp: dict[int, int] = {}
    para_grp: dict[int, int] = {}
    builds: dict[tuple[int, int], Effect] = {}

    def grp_for(e: Effect, tk: dict) -> int:
        if e.paragraph is not None:
            if e.spid not in para_grp:
                para_grp[e.spid] = next_grp.get(e.spid, 0)
                next_grp[e.spid] = para_grp[e.spid] + 1
            return para_grp[e.spid]
        if tk.get("chart_cat") is not None:      # chart steps belong to the chart's build
            return next_grp.get(e.spid, 1) - 1
        g = next_grp.get(e.spid, 0)
        next_grp[e.spid] = g + 1
        return g

    click_groups: list[list[tuple[Effect, dict]]] = []
    for e, tk in expanded:
        if e.trigger == "click" or not click_groups:
            click_groups.append([])
        click_groups[-1].append((e, tk))

    for gi, group in enumerate(click_groups):
        auto = gi == 0 and group[0][0].trigger != "click"
        conds = [_x("p:cond", {"delay": "indefinite"})]
        if auto:
            conds.append(_x("p:cond", {"evt": "onBegin", "delay": 0}, _x("p:tn", {"val": main_ctn.get("id")})))
        g_ctn = _x("p:cTn", {"id": ids(), "fill": "hold"}, _x("p:stCondLst", None, *conds))
        g_children = _x("p:childTnLst")
        g_ctn.append(g_children)

        # split into timed sub-groups: 'after' starts a new one
        subs: list[list[tuple[Effect, dict]]] = []
        for idx, (e, tk) in enumerate(group):
            if idx == 0 or e.trigger == "after":
                subs.append([])
            subs[-1].append((e, tk))
        t = 0
        for si, sub in enumerate(subs):
            s_ctn = _x("p:cTn", {"id": ids(), "fill": "hold"}, _x("p:stCondLst", None, _x("p:cond", {"delay": t})))
            s_children = _x("p:childTnLst")
            s_ctn.append(s_children)
            for ei, (e, tk) in enumerate(sub):
                if ei == 0 and si == 0:
                    node = "clickEffect" if e.trigger == "click" else ("afterEffect" if e.trigger == "after" else "withEffect")
                elif ei == 0:
                    node = "afterEffect"
                else:
                    node = "withEffect"
                if e.kind in MEDIA:
                    s_children.append(_effect_par(ids, e, node, 0, **tk))
                    continue
                g = grp_for(e, tk)
                s_children.append(_effect_par(ids, e, node, g, **tk))
                builds.setdefault((e.spid, g), e)
            t += max([_effect_span(e) for e, _ in sub] + [0])
            g_children.append(_x("p:par", None, s_ctn))
        main_children.append(_x("p:par", None, g_ctn))

    root_children = _x("p:childTnLst")
    if len(main_children):
        root_children.append(_x("p:seq", {"concurrent": "1", "nextAc": "seek"}, main_ctn,
             _x("p:prevCondLst", None, _x("p:cond", {"evt": "onPrev", "delay": 0}, _x("p:tgtEl", None, _x("p:sldTgt")))),
             _x("p:nextCondLst", None, _x("p:cond", {"evt": "onNext", "delay": 0}, _x("p:tgtEl", None, _x("p:sldTgt"))))))
    # embedded video: a media node per video after the main sequence, then (as PowerPoint orders them)
    # the interactive sequences that let a click on the video pause and resume it
    for mn in plan.media:
        ctn = _x("p:cTn", {"id": ids(), "fill": "hold", "display": "0"},
                 _x("p:stCondLst", None, _x("p:cond", {"delay": "indefinite"})))
        if mn.loop:
            ctn.set("repeatCount", "indefinite")
        node = _x("p:cMediaNode", {"vol": int(mn.volume * 1000)}, ctn, _x("p:tgtEl", None, _x("p:spTgt", {"spid": mn.spid})))
        root_children.append(_x("p:video", {"fullScrn": "1"} if mn.fullscreen else None, node))
    for mn in plan.media:
        if not mn.click_pause:
            continue
        def _on_click(tag: str, spid=mn.spid):
            return _x(tag, None, _x("p:cond", {"evt": "onClick", "delay": 0}, _x("p:tgtEl", None, _x("p:spTgt", {"spid": spid}))))
        toggle = _x("p:cmd", {"type": "call", "cmd": "togglePause"},
                    _x("p:cBhvr", None, _x("p:cTn", {"id": "_", "dur": 1, "fill": "hold"}),
                       _x("p:tgtEl", None, _x("p:spTgt", {"spid": mn.spid}))))
        click = _x("p:cTn", {"id": "_", "presetID": 2, "presetClass": "mediacall", "presetSubtype": 0, "fill": "hold",
                             "nodeType": "clickEffect"}, _x("p:stCondLst", None, _x("p:cond", {"delay": 0})),
                   _x("p:childTnLst", None, toggle))
        inner = _x("p:cTn", {"id": "_", "fill": "hold"}, _x("p:stCondLst", None, _x("p:cond", {"delay": 0})),
                   _x("p:childTnLst", None, _x("p:par", None, click)))
        outer = _x("p:cTn", {"id": "_", "fill": "hold"}, _x("p:stCondLst", None, _x("p:cond", {"delay": 0})),
                   _x("p:childTnLst", None, _x("p:par", None, inner)))
        iseq = _x("p:cTn", {"id": "_", "restart": "whenNotActive", "fill": "hold", "evtFilter": "cancelBubble",
                            "nodeType": "interactiveSeq"}, _on_click("p:stCondLst"),
                  _x("p:endSync", {"evt": "end", "delay": 0}, _x("p:rtn", {"val": "all"})),
                  _x("p:childTnLst", None, _x("p:par", None, outer)))
        for el in iseq.iter("{%s}cTn" % NS["p"]):       # ids in document order, as PowerPoint numbers them
            el.set("id", ids())
        root_children.append(_x("p:seq", {"concurrent": "1", "nextAc": "seek"}, iseq, _on_click("p:nextCondLst")))
    root_ctn.append(root_children)
    timing = _x("p:timing", None, _x("p:tnLst", None, _x("p:par", None, root_ctn)))

    bld = _x("p:bldLst")
    for (spid, g), e in sorted(builds.items()):
        if e.is_graphic:
            if e.chart:
                bld.append(_x("p:bldGraphic", {"spid": spid, "grpId": g},
                              _x("p:bldSub", None, _x("a:bldChart", {"bld": e.chart, "animBg": "1"}))))
            else:
                bld.append(_x("p:bldGraphic", {"spid": spid, "grpId": g}, _x("p:bldAsOne")))
        elif e.is_text_shape:
            para_build = para_grp.get(spid) == g
            attrs = {"spid": spid, "grpId": g}
            if para_build:
                attrs["build"] = "p"
            else:
                attrs["animBg"] = "1"
            bld.append(_x("p:bldP", attrs))
    if len(bld):
        timing.append(bld)
    etree.cleanup_namespaces(timing)  # one declaration on <p:timing>, none repeated below
    bouncing = [c for c in timing.iter(P + "cTn") if c.get("_bounce")]
    if not bouncing:
        return timing
    return _with_bounce(timing, bouncing)


def _with_bounce(timing: etree._Element, bouncing: list) -> etree._Element:
    """PowerPoint 2010's bounce, exactly as PowerPoint writes it (Maps bundle, Europe #1): p14:presetBounceEnd on the
    effect and p14:bounceEnd on its motion, the whole timing in an AlternateContent whose Fallback is the same timing
    without them - so a reader that does not know p14 still plays a clean glide."""
    plain = etree.fromstring(etree.tostring(timing))
    for c in plain.iter(P + "cTn"):
        c.attrib.pop("_bounce", None)
    rich = etree.Element(P + "timing", nsmap={"p": NS["p"], "a": NS["a"], "p14": NS["p14"]})
    for child in etree.fromstring(etree.tostring(timing)):
        rich.append(child)
    for c in rich.iter(P + "cTn"):
        val = c.attrib.pop("_bounce", None)
        if not val:
            continue
        c.set("{%s}presetBounceEnd" % NS["p14"], val)
        for anim in c.iter(P + "anim"):
            names = [t.text for t in anim.iter(P + "attrName")]
            if "ppt_y" in names or "ppt_x" in names:
                anim.set("{%s}bounceEnd" % NS["p14"], val)
        for rot in c.iter(P + "animRot"):            # a needle that swings past and settles (30-60-90 #31)
            rot.set("{%s}bounceEnd" % NS["p14"], val)
    wrap = etree.fromstring(f'<mc:AlternateContent xmlns:mc="{NS["mc"]}" xmlns:p14="{NS["p14"]}">'
                            f'<mc:Choice Requires="p14"/><mc:Fallback/></mc:AlternateContent>')
    wrap[0].append(rich)
    wrap[1].append(plain)
    return wrap


def slide_timing(slide_el: etree._Element) -> etree._Element | None:
    """The slide's timing, plain or inside the AlternateContent a bounce needs (the p14 branch)."""
    t = slide_el.find(P + "timing")
    if t is None:
        t = slide_el.find("{%s}AlternateContent/{%s}Choice/%stiming" % (NS["mc"], NS["mc"], P))
    return t


# ------------------------------------------------------------------ transitions
_TRANSITION_XML = {  # (Choice XML, plain-p fallback) - from PowerPoint-authored golden files
    "fade": ('<p:fade/>', None),
    "fade_black": ('<p:fade thruBlk="1"/>', None),
    "push_up": ('<p:push dir="u"/>', None),
    "push_left": ('<p:push dir="l"/>', None),
    "wipe": ('<p:wipe dir="r"/>', None),
    "cut": ('<p:cut/>', None),
    "circle": ('<p:circle/>', None),                 # iris - echoes the Ring
    "split": ('<p:split orient="vert"/>', None),
    "zoom": ('<p:zoom/>', None),
    "reveal": ('<p14:reveal/>', '<p:fade/>'),
    "reveal_black": ('<p14:reveal thruBlk="1"/>', '<p:fade thruBlk="1"/>'),
    "flythrough": ('<p14:flythrough/>', '<p:fade/>'),
    "pan_up": ('<p14:pan dir="u"/>', '<p:push dir="u"/>'),
}



def transition_xml(kind: str, dur_ms: int = 700, advance_after_ms: int | None = None) -> etree._Element | None:
    if kind in (None, "none"):
        return None
    adv = f' advTm="{advance_after_ms}"' if advance_after_ms else ""
    ns = f'xmlns:p="{NS["p"]}" xmlns:mc="{NS["mc"]}"'
    if kind == "morph":
        xml = (f'<mc:AlternateContent {ns}><mc:Choice xmlns:p159="{NS["p159"]}" Requires="p159">'
               f'<p:transition spd="slow" xmlns:p14="{NS["p14"]}" p14:dur="{dur_ms}"{adv}><p159:morph option="byObject"/></p:transition>'
               f'</mc:Choice><mc:Fallback><p:transition spd="slow"{adv}><p:fade/></p:transition></mc:Fallback></mc:AlternateContent>')
    else:
        inner, fallback = _TRANSITION_XML[kind]
        xml = (f'<mc:AlternateContent {ns}><mc:Choice xmlns:p14="{NS["p14"]}" Requires="p14">'
               f'<p:transition spd="slow" p14:dur="{dur_ms}"{adv}>{inner}</p:transition></mc:Choice>'
               f'<mc:Fallback><p:transition spd="slow"{adv}>{fallback or inner}</p:transition></mc:Fallback></mc:AlternateContent>')

    return etree.fromstring(xml)


def apply(slide_el: etree._Element, plan: MotionPlan | None, transition: str | None = None,
          transition_ms: int = 700, advance_after_ms: int | None = None) -> None:
    """Write transition + timing into a <p:sld>, replacing any existing ones, in schema order
    (cSld, clrMapOvr, transition, timing, extLst)."""
    for old in slide_el.findall(P + "timing"):
        slide_el.remove(old)
    for old in slide_el.findall(P + "transition"):
        slide_el.remove(old)
    for old in slide_el.findall("{%s}AlternateContent" % NS["mc"]):
        if old.find(".//" + P + "transition") is not None or old.find(".//" + P + "timing") is not None:
            slide_el.remove(old)
    anchor = slide_el.find(P + "clrMapOvr")
    if anchor is None:
        anchor = slide_el.find(P + "cSld")
    pos = list(slide_el).index(anchor) + 1
    tr = transition_xml(transition, transition_ms, advance_after_ms)
    if tr is not None:
        slide_el.insert(pos, tr)
        pos += 1
    timing = build_timing(plan) if plan else None
    if timing is not None:
        slide_el.insert(pos, timing)
