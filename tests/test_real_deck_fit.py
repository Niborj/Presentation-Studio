"""1.23.1: what rebuilding real decks found - a rotated statement layout too narrow for long words, a dense sequence
running into the footer, a climb whose owner line wrapped past its cap. Synthetic content only."""
import json

import yaml

from cps import build as B

LONG = "Security teams want one policy that follows every prompt and every agent wherever the work happens"
# sixteen words: too long for the narrow `rule` layout at 40pt, fine in `ring` and `centered`


def _build(tmp_path, slides, look, name, mode="technical"):
    spec = {"meta": {"title": f"Fit {name}", "mode": mode, "look": look},
            "slides": [{"archetype": "title", "headline": "What the rebuild *found*"}] + slides +
                      [{"archetype": "closing", "headline": "Done"}]}
    p = tmp_path / f"{name}.yaml"
    p.write_text(yaml.safe_dump(spec, sort_keys=False, allow_unicode=True))
    out = tmp_path / f"{name}-out"
    res = B.build(p, out, render=False, history=None)
    report = (out / "qa-report.md").read_text()
    man = json.loads((out / "presentation-source" / "manifest.json").read_text())
    return res, report, man


def test_rotated_statements_hold_long_words(tmp_path):
    for seed in range(6):                        # whichever layout the seed rotates in, the words fit it
        spec_slides = [{"archetype": "statement", "text": LONG}, {"archetype": "statement", "text": LONG},
                       {"archetype": "statement", "text": LONG}]
        p = tmp_path / f"s{seed}.yaml"
        p.write_text(yaml.safe_dump({"meta": {"title": "Long statements", "mode": "technical", "look": "boardroom",
                                              "seed": seed}, "slides": spec_slides}, sort_keys=False))
        res = B.build(p, tmp_path / f"s{seed}-out", render=False, history=None)
        report = (tmp_path / f"s{seed}-out" / "qa-report.md").read_text()
        assert "text.overflow" not in report, (seed, report[:400])
    # asked for by name, the narrow layout is kept (and told when the words do not fit)
    _, _, man = _build(tmp_path, [{"archetype": "statement", "variant": "rule", "text": LONG}], "boardroom", "rule")
    assert man["slides"][1]["variant"] == "rule"


def test_a_dense_sequence_stays_above_the_footer(tmp_path):
    parts = [{"id": p, "title": t, **({"cato": True} if c else {})} for p, t, c in
             (("user", "End user", False), ("edge", "Interceptor", False), ("conn", "Connector", True),
              ("api", "Gateway", True), ("eng", "Engine", True), ("app", "AI app", False))]
    pre = [{"from": "user", "to": "edge", "text": "Send prompt"}, {"from": "edge", "to": "conn", "text": "Chain traffic"},
           {"note": "Decrypt", "at": "conn"}, {"from": "conn", "to": "api", "text": "Inspect request"},
           {"note": "Parse", "at": "api"}, {"from": "api", "to": "eng", "text": "Analyse"},
           {"note": "Classify", "at": "eng"}, {"from": "eng", "to": "api", "text": "Verdict", "return": True},
           {"from": "api", "to": "conn", "text": "Allow or block", "return": True}]
    outs = [{"guard": g, **({"risk": True} if g == "blocked" else {}),
             "messages": [{"from": "conn", "to": "app", "text": "Forward"},
                          {"from": "app", "to": "user", "text": "Response", "return": True}]}
            for g in ("allowed", "anonymised", "blocked")]
    seq = {"archetype": "sequence", "headline": "Every prompt is *inspected on the way out*", "participants": parts,
           "messages": pre, "outcomes": outs}
    res, report, man = _build(tmp_path, [seq], "boardroom", "dense")
    assert "footer_collision" not in report and "layout.overlap" not in report, report[:600]
    frame = max((e for e in man["slides"][1]["elements"] if "Frame" in e["name"]), key=lambda e: e["y"] + e["h"])
    assert frame["y"] + frame["h"] <= 6.5
    # 1.23.4: a tightened row shares its air evenly - the arrow above never runs along the next label's top
    els = {e["name"]: e for e in man["slides"][1]["elements"]}
    arrows = sorted((e["y"] + e["h"] / 2 for n, e in els.items() if n.startswith("S2 Msg ") and not n.endswith("Label")))
    for n, lab in els.items():
        if not (n.startswith("S2 Msg ") and n.endswith("Label")):
            continue
        own = els[n[:-len(" Label")]]["y"] + els[n[:-len(" Label")]]["h"] / 2
        above = [a for a in arrows if a < lab["y"]]
        below = own - (lab["y"] + lab["h"])
        assert below > 0.02, (n, below)
        if above:
            assert lab["y"] - max(above) >= below - 0.01, (n, lab["y"] - max(above), below)


def test_a_climb_owner_may_take_lines(tmp_path):
    steps = [{"title": "Architecture workshop", "owner": "Cato engineers and your architects", "when": "Week 1"},
             {"title": "Side-by-side proof with the test plan", "owner": "Joint team", "when": "Weeks 2-6"},
             {"title": "AI security alongside today's stack", "owner": "Security team", "when": "Any time"},
             {"title": "Consolidation review", "owner": "IT leadership", "when": "Week 6"}]
    cta = {"archetype": "cta", "variant": "climb", "headline": "Next step: *prove it side by side*", "steps": steps,
           "ask": "Agree the test plan and success criteria"}
    res, report, _ = _build(tmp_path, [cta], "aurora", "climb", mode="pitch")
    assert res["summary"]["fail"] == 0 and "text.overflow" not in report


LAYERS = [{"title": "Operations: XDR and AIOps", "items": ["AI-powered anomaly detection", "Analyst workbench with AI assistance",
                                                          "Incident lifecycle management"]},
          {"title": "Threat prevention and data protection", "items": ["FWaaS", "SWG", "Safe TLS", "IPS", "DNS Security",
                                                                       "CASB", "DLP", "RBI"], "highlight": True},
          {"title": "Cato PoP", "items": ["Single-pass engine", "Global control plane"]},
          {"title": "Access", "items": ["Client", "Clientless", "AI agent"]},
          {"title": "One platform", "items": ["Software stack", "Policy engine", "Management and API", "Data lake"]}]


def test_layers_fit_long_item_lists(tmp_path):
    for variant in ("bars", "stack", "glass"):
        lay = {"archetype": "layers", "variant": variant, "headline": "Every layer, *one platform*", "layers": LAYERS}
        res, report, _ = _build(tmp_path, [lay], "signal", f"layers-{variant}")
        assert "text.overflow" not in report and "layout.overlap" not in report, (variant, report[:600])


def test_a_long_feature_number_never_breaks(tmp_path):
    tiles = [{"title": "Average packet loss", "value": "0.057%", "feature": True},
             {"title": "Sites", "value": "25"}, {"title": "Users", "value": "10K"},
             {"title": "Flows per week", "value": "300M"}, {"title": "Traffic per week", "value": "20TB"}]
    bento = {"archetype": "bento", "headline": "One of our *best-performing* PoPs", "tiles": tiles,
             "facts": ["F9"]}
    spec = {"meta": {"title": "Fit bento", "mode": "technical", "look": "signal"},
            "facts": [{"id": "F9", "assumption": True, "text": "synthetic 0.057% 25 10K 300M 20TB",
                       "value": "0.057% 25 10K 300M 20TB"}],
            "slides": [{"archetype": "title", "headline": "What the rebuild *found*"}, bento,
                       {"archetype": "closing", "headline": "Done"}]}
    p = tmp_path / "bento.yaml"
    p.write_text(yaml.safe_dump(spec, sort_keys=False, allow_unicode=True))
    B.build(p, tmp_path / "bento-out", render=False, history=None)
    report = (tmp_path / "bento-out" / "qa-report.md").read_text()
    assert "broken_word" not in report and "text.overflow" not in report, report[:600]


def test_a_build_step_run_never_morphs_and_replays(tmp_path):
    """Three build steps in a row: pairing the third renames the second's parts after the second's arrivals were
    settled; a final pass keeps anything Morph carries in from also fading in."""
    def step(k, nodes):
        return {"archetype": "build_step", "kicker": f"Rollout · Step {k} of 3", "headline": f"Step {k} adds *its parts*",
                "steps": ["Identity", "Client", "Apps"], "current": k,
                "hub": {"title": "Cato SASE Platform", "rows": ["Default policies"]},
                "nodes": nodes, "panel": {"title": "This step", "sections": [{"label": "What you do", "items": ["One thing"]}]}}
    n1 = [{"id": "idp", "title": "Identity provider", "text": "SSO and SCIM", "side": "right", "slot": 0, "new": True}]
    n2 = n1[:1] + [{"id": "dev", "title": "Managed devices", "text": "Cato Client", "side": "left", "slot": 0, "new": True}]
    n3 = [dict(n, new=False) for n in n2] + [{"id": "apps", "title": "Private apps", "text": "Through ZTNA",
                                              "side": "right", "slot": 1, "new": True}]
    _, report, _ = _build(tmp_path, [step(1, n1), step(2, n2), step(3, n3)], "signal", "steps")
    assert "arrives by Morph and also has an entrance" not in report, report[:800]


def test_hive_waits_for_short_lines(tmp_path):
    long = "Inspects every flow once in the cloud, with the same policy for sites, users and agents everywhere"
    items = [{"title": t, "text": long} for t in ("FWaaS", "SWG", "CASB", "DLP", "ZTNA")]
    grid = {"archetype": "capability_grid", "headline": "Five services, *one platform*", "items": items}
    res, report, man = _build(tmp_path, [grid], "signal", "long-hive")
    assert man["slides"][1].get("variant") != "hive" and "hive holds" not in report and res["summary"]["fail"] == 0
    _, report, man = _build(tmp_path, [{**grid, "variant": "hive"}], "obsidian", "long-hive-asked")
    assert man["slides"][1].get("variant") != "hive" and "hive holds 3-6" in report


def test_hero_number_leaves_room_for_a_long_context(tmp_path):
    bn = {"archetype": "big_number", "variant": "hero", "headline": "AI is routine now: *every agent needs governance*",
          "value": "100+", "label": "AI agents built by the firm's own agent factory",
          "context": ("After Copilot, a legal AI platform reached every lawyer. The firm's own rules keep a person in "
                      "the loop and protect confidentiality: the network has to see what each agent reaches."),
          "source": "Synthetic placeholder", "facts": ["F1"]}
    spec = {"meta": {"title": "Fit hero", "mode": "pitch", "look": "aurora"},
            "facts": [{"id": "F1", "assumption": True, "text": "synthetic 100+", "value": "100+"}],
            "slides": [{"archetype": "title", "headline": "What the rebuild *found*"}, bn,
                       {"archetype": "closing", "headline": "Done"}]}
    p = tmp_path / "hero.yaml"
    p.write_text(yaml.safe_dump(spec, sort_keys=False, allow_unicode=True))
    res = B.build(p, tmp_path / "hero-out", render=False, history=None)
    report = (tmp_path / "hero-out" / "qa-report.md").read_text()
    assert res["summary"]["fail"] == 0 and "layout.overlap" not in report, report[:600]


def test_a_long_ask_fits_the_disc(tmp_path):
    cta = {"archetype": "cta", "variant": "climb", "headline": "Next steps, *one decision*",
           "steps": [{"title": "Workshop", "owner": "Architects", "when": "Week 1"},
                     {"title": "Pilot", "owner": "Network team", "when": "Weeks 2-6"}],
           "ask": "Approve the pilot with two branch offices and the remote legal team this month"}
    res, report, _ = _build(tmp_path, [cta], "aurora", "long-ask", mode="pitch")
    assert res["summary"]["fail"] == 0 and "Ask Text" not in report


def test_four_money_stats_hold_one_line(tmp_path):
    """1.24.0 (SE QBR rebuild): four cards of money - a 40pt floor wrapped "$15.64M" onto two lines in a 2.09in card.
    The row now steps down until every value sits on one line, in the cards and on glass."""
    stats = [{"value": "87", "label": "POVs started"}, {"value": "$15.64M", "label": "Associated ACV"},
             {"value": "$179.8K", "label": "Average ACV"}, {"value": "17.5", "label": "Median days to close"}]
    spec = {"archetype": "stat_row", "headline": "Volume held and *deal size led*", "stats": stats,
            "source": "Synthetic placeholder", "facts": ["F1"]}
    for look, form in (("obsidian", "cards"), ("boardroom", "glass")):     # the cards, and Boardroom's glass
        doc = {"meta": {"title": f"Fit stats {look}", "mode": "executive", "look": look},
               "facts": [{"id": "F1", "assumption": True, "text": "synthetic 87 $15.64M $179.8K 17.5",
                          "value": "87 $15.64M $179.8K 17.5"}],
               "slides": [{"archetype": "title", "headline": "What the rebuild *found*"}, {**spec, "variant": form},
                          {"archetype": "closing", "headline": "Done"}]}
        p = tmp_path / f"stats-{look}.yaml"
        p.write_text(yaml.safe_dump(doc, sort_keys=False, allow_unicode=True))
        B.build(p, tmp_path / f"stats-{look}-out", render=False, history=None)
        man = json.loads((tmp_path / f"stats-{look}-out" / "presentation-source" / "manifest.json").read_text())
        vals = [e for e in man["slides"][1]["elements"] if e["name"].endswith("Value")]
        assert len(vals) == 4 and all((e.get("lines") or 1) == 1 for e in vals), [(e["name"], e.get("lines")) for e in vals]
        assert len({e["size_pt"] for e in vals}) == 1 and vals[0]["size_pt"] < 40      # one size for the row


def test_a_long_ask_kicker_takes_two_lines(tmp_path):
    """1.24.1 (a pitch rebuild): "YOUR DECISION TODAY" in tracked capitals runs 2.2in at 11pt, past the disc's 1.8in;
    it wrapped into the ask below it. It now sets on two lines and the ask moves down under it."""
    cta = {"archetype": "cta", "variant": "climb", "headline": "Start with a *proof of value*",
           "steps": [{"title": "Discovery workshop", "owner": "Cato and IT", "when": "November"},
                     {"title": "Pilot go-live", "owner": "Cato engineering", "when": "January"}],
           "ask": "Your decision today: sponsor the discovery workshop"}
    res, report, man = _build(tmp_path, [cta], "aurora", "ask-kicker", mode="pitch")
    els = {e["name"]: e for e in man["slides"][1]["elements"]}
    k, a = els["Ask Kicker"], els["Ask Text"]
    assert res["summary"]["fail"] == 0 and "Ask Kicker" not in report, report[:600]
    assert k["lines"] == 2 and k["y"] + k["text_h"] <= a["y"] + 0.01


def test_a_wrapping_feature_title_keeps_its_two_lines(tmp_path):
    """1.25.0 (a bank deck rebuild): the bento body was fitted first and kept room for one title line only. Once its 17pt
    body fitted three lines, a feature title that wraps was left 0.67in and overflowed at its 21pt floor. The body
    now leaves the title two lines at that floor."""
    bento = {"archetype": "bento", "variant": "mosaic", "headline": "Flexible access and *one inspection engine*",
             "tiles": [{"feature": True, "title": "Converged security engines",
                        "text": "Every flow is inspected once, in a single pass, at the nearest PoP worldwide"},
                       {"value": "8", "title": "Access options", "text": "Proxy, browser, API, hooks and the client"},
                       {"title": "Edge", "text": "On-premises deployment, including sizing", "icon": "cloud-dc"},
                       {"title": "Quick delivery", "text": "Works with the partners you have", "icon": "support-all-edges"}]}
    res, report, man = _build(tmp_path, [bento], "boardroom", "bento-title", mode="executive")
    els = {e["name"]: e for e in man["slides"][1]["elements"]}
    t, b = els["Tile 1 Title"], els["Tile 1 Text"]
    assert t["lines"] == 2 and t["meta"]["fits"] and t["text_h"] <= t["h"] + 0.01, (t["h"], t["text_h"], t["size_pt"])
    assert t["y"] + t["h"] <= b["y"] + b["h"] - b["text_h"] + 0.01 and "Tile 1 Title" not in report   # body sits at the foot


def test_a_build_step_run_is_one_beat(tmp_path):
    """1.25.0 (a PoV deck rebuild): a rollout told as four build steps raised two repetition warnings, though the
    archetype exists to be told over several slides with each step Morphing into the next. A build-step run now
    counts as one beat for repetition and variety; three of any other archetype in a row still warn."""
    steps = ["Connect the sites", "Move the users", "Secure the cloud", "Retire the old WAN"]
    run = [{"archetype": "build_step", "headline": f"Step {k}: *{s.lower()}*", "steps": steps, "current": k}
           for k, s in enumerate(steps, 1)]
    res, report, man = _build(tmp_path, run, "obsidian", "build-run")
    assert "deck.repetition" not in report, report[:800]
    assert "a build-step run counts once" in report
    stats = [{"archetype": "big_number", "headline": f"Number *{k}* held", "value": f"{k}0%", "label": "synthetic"}
             for k in range(1, 4)]
    res, report, man = _build(tmp_path, stats, "obsidian", "number-run")
    assert "three 'big_number' slides in a row" in report


def test_a_tight_sequence_keeps_notes_and_labels_apart(tmp_path):
    """1.25.0 (a bank deck rebuild): a sequence tightened to fit rose each label 0.035in above its row - into the note pill
    above it ("Decrypt TLS" over "Inspect request") - and the band's dashed edge, halfway across a gap, ran through
    the label centred in that gap ("Response"). Pills now rise clear and break their lifeline; a label on the band's
    edge takes the wider side of its gap."""
    parts = [{"id": "u", "title": "End user"}, {"id": "g", "title": "Gateway"},
             {"id": "p", "title": "Connector", "cato": True}, {"id": "a", "title": "Policy API", "cato": True},
             {"id": "e", "title": "Engine", "cato": True}, {"id": "s", "title": "Web app", "subtitle": "public"}]
    msgs = [{"from": "u", "to": "g", "text": "Send request"}, {"from": "g", "to": "p", "text": "Chain traffic"},
            {"note": "Decrypt", "at": "p"}, {"from": "p", "to": "a", "text": "Inspect request"},
            {"note": "Parse", "at": "a"}, {"from": "a", "to": "e", "text": "Analyse"},
            {"note": "Classify", "at": "e"}, {"from": "e", "to": "a", "text": "Verdict", "return": True},
            {"from": "a", "to": "p", "text": "Allow or block", "return": True}]
    outs = [{"guard": g, "messages": [{"from": "p", "to": "s", "text": f"Forward {g.lower()}"},
                                      {"from": "s", "to": "u", "text": "Response", "return": True}]}
            for g in ("Allowed", "Changed", "Blocked")]
    seq = {"archetype": "sequence", "headline": "Traffic is chained from the gateway *to the engine*",
           "participants": parts, "messages": msgs, "fragment": "Scenario", "outcomes": outs,
           "band": {"from": "p", "to": "e", "label": "Edge", "text": "runs on site"}}
    res, report, man = _build(tmp_path, [seq], "boardroom", "sequence-tight")
    els = man["slides"][1]["elements"]
    notes = [e for e in els if " Note " in e["name"] and not e["name"].endswith("Text")]
    labels = [e for e in els if " Msg " in e["name"] and e["name"].endswith("Label")]
    assert len(notes) == 3 and len(labels) == 12

    def ink(e):
        tw = e["meta"].get("text_w") or e["w"]
        return e["x"] + (e["w"] - tw) / 2, e["x"] + (e["w"] + tw) / 2

    for n in notes:
        for lab in labels:
            x0, x1 = ink(lab)
            assert not (lab["y"] < n["y"] + n["h"] and lab["y"] + lab["h"] > n["y"] and x0 < n["x"] + n["w"]
                        and x1 > n["x"]), (n["name"], lab["name"])
    band = next(e for e in els if e["name"] == "Band")
    for ex in (band["x"], band["x"] + band["w"]):
        assert not any(ink(lab)[0] < ex < ink(lab)[1] for lab in labels), [lab["text"] for lab in labels]
    for n in notes:                                             # no lifeline runs through a pill
        cx = n["x"] + n["w"] / 2
        assert not any(e["name"].startswith("Lifeline") and abs(e["x"] - cx) < 0.01 and e["y"] < n["y"] + 0.02
                       and e["y"] + e["h"] > n["y"] + n["h"] - 0.02 for e in els), n["name"]


def test_callouts_and_risk_boxes_stay_on_the_palette(tmp_path):
    """1.25.1 (an access deck rebuild): QA flagged #1C1C1C six times - the screenshot callout chip's gradient. A light
    look's risk box faded to #FBF3F3. Both now draw from the Brand Hub palette (a Dark Grey sheen; Risk Red lifted
    to a blush), so a deck of captures with callouts, or an attack path on white, keeps the palette clean."""
    from PIL import Image as PILImage
    shot = tmp_path / "capture.png"
    PILImage.new("RGB", (1920, 1080), (30, 34, 38)).save(shot)
    screen = {"archetype": "screen", "headline": "The console *shows the story*", "image": str(shot),
              "callouts": [{"text": "Every site in one view", "x": 0.3, "y": 0.4},
                           {"text": "Related events in one story", "x": 0.7, "y": 0.6}]}
    topo = {"archetype": "topology", "headline": "The attacker's path ends *at the PoP*",
            "zones": [{"id": "out", "title": "Internet", "x": 0.8, "y": 2.2, "w": 4.2, "h": 3.4},
                      {"id": "cloud", "title": "Cato SASE Platform", "tone": "cato", "x": 7.2, "y": 2.2, "w": 5.0, "h": 3.4}],
            "nodes": [{"id": "bad", "title": "Phishing site", "tone": "risk", "x": 1.7, "y": 3.4, "w": 2.4, "h": 0.8},
                      {"id": "pop", "title": "Cato PoP", "tone": "cato", "x": 8.5, "y": 3.4, "w": 2.4, "h": 0.8}],
            "links": [{"from": "bad", "to": "pop"}]}
    for look, slides in (("obsidian", [screen]), ("daylight", [topo])):
        res, report, man = _build(tmp_path, slides, look, f"palette-{look}")
        assert "off-palette" not in report, report[report.find("brand.palette"):][:300]


def test_item_rows_measure_their_double_spaces():
    """1.25.2 (an access deck render): the studio joins items with "  ·  ", but wrap collapsed each run of spaces to one, so
    a balanced layer row was narrowed to a box PowerPoint needed a third line for (44pt of text in a 32pt box)."""
    from cps.compose import textfit
    from cps.compose.canvas import _balanced_w
    row = "Software stack  ·  Policy engine  ·  Management & API  ·  Data lake  ·  Co-pilot"
    assert "  ·  " in textfit.wrap(row, "body", 11, 4.35 * 72)[0]
    bw = _balanced_w([row], "body", 11, 4.35)
    assert bw is not None and len(textfit.wrap(row, "body", 11, bw * 72)) == 2
    assert textfit.wrap("a b  c", "body", 11, 999) == ["a b  c"] and textfit.wrap("", "body", 11, 99) == [""]


def test_link_lights_rest_clear_of_their_labels(tmp_path):
    """1.25.2 (Microsoft E7 render): a link's light sat mid-span in the static frame - right under the label centred
    on that span - and a two-way link's two lights sat on one spot. Lights now rest clear of every link label, and the
    return light clear of the outbound one."""
    nodes = [{"id": "hub", "title": "Cato AI Security", "tone": "cato", "x": 5.6, "y": 2.0, "w": 2.3, "h": 4.0}]
    links = []
    for i, word in enumerate(["Identity, risk", "Posture", "Labels", "Prompts"]):
        nodes.append({"id": f"n{i}", "title": f"Source {i + 1}", "x": 0.8, "y": 2.1 + 0.95 * i, "w": 3.0, "h": 0.7})
        links.append({"id": f"k{i}", "path": [[3.8, 2.45 + 0.95 * i], [5.6, 2.45 + 0.95 * i]], "label": word,
                      "both": i == 3})
    topo = {"archetype": "topology", "headline": "Keep the stack: Cato *plugs into it*", "nodes": nodes, "links": links}
    res, report, man = _build(tmp_path, [topo], "obsidian", "link-lights")
    els = man["slides"][1]["elements"]
    labels = [e for e in els if e["name"].startswith("Link") and e["name"].endswith(" Label")]
    lights = [e for e in els if ("Traffic" in e["name"] or "Return" in e["name"]) and "Trail" not in e["name"]]
    assert len(labels) == 4 and len(lights) == 5
    for d in lights:
        cx = d["x"] + d["w"] / 2
        for lb in labels:
            if abs(d["y"] - lb["y"]) < 0.4:
                assert not lb["x"] - 0.1 < cx < lb["x"] + lb["w"] + 0.1, (d["name"], lb["name"])
    out, back = (next(e for e in lights if "Link k3" in e["name"] and k in e["name"]) for k in ("Traffic", "Return"))
    assert abs(out["x"] - back["x"]) > 0.5
