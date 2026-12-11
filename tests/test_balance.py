"""1.25.0: no lonely last word. Across ten rebuilt decks 39% of wrapped headlines and 47% of short texts ended on a
single word ("...nearly 40% of Q3 / bookings"). A headline of two or three lines now sets as even lines, and a short
text whose last line is one word (or under 40% of its box) is narrowed to its balanced width - the box, not hard
breaks, so the words stay editable. Synthetic content only."""
from cps import build as B
from cps.compose import textfit
from cps.compose.canvas import _balanced_w, plain


def _lines(e):
    return textfit.wrap(plain(e.text), e.font_role, e.size_pt, e.w * 72)


def _deck(slides):
    deck, _, _ = B.compose({"meta": {"title": "Balance", "mode": "technical", "look": "signal"}, "slides": slides})
    return deck


def test_a_two_line_headline_sets_as_even_lines():
    head = "Every branch office reaches the cloud through one policy and one console, wherever it is"
    deck = _deck([{"archetype": "title", "headline": "Balance"},
                  {"archetype": "pillars", "headline": head,
                   "pillars": [{"title": "One", "text": "a"}, {"title": "Two", "text": "b"}, {"title": "Three", "text": "c"}]}])
    e = next(x for x in deck.slides[1].canvas.elements if x.role == "title")
    lines = _lines(e)
    assert len(lines) == 2 and len(lines[-1].split()) > 1
    widths = [textfit.advance_pt(ln, "headline", e.size_pt) for ln in lines]
    assert min(widths) > 0.6 * max(widths)                     # even, not a full line over a stub


def test_a_short_label_loses_its_lonely_word():
    w = textfit.width_pt("AMER · 41 won of 57", "body", 13) / 72 + 0.05     # one word too narrow for "closed"
    bw = _balanced_w(["AMER · 41 won of 57 closed"], "body", 13, w)
    assert bw is not None and bw < w
    assert len(textfit.wrap("AMER · 41 won of 57 closed", "body", 13, bw * 72)[-1].split()) > 1


def test_a_column_and_an_even_text_keep_their_box():
    long = " ".join(["Cato inspects every flow once, in a single pass, at the PoP nearest the user."] * 4)
    assert _balanced_w([long], "body", 14, 3.0) is None        # five lines and more: a column, not a label
    even = "Restriction, action and the period it applies to on the account"
    w = textfit.width_pt(even, "body", 13) / 72 * 0.55           # two well-filled lines: the last runs 81% of the box
    assert len(textfit.wrap(even, "body", 13, w * 72)) == 2
    assert _balanced_w([even], "body", 13, w) is None


def test_balance_false_keeps_the_box():
    deck = _deck([{"archetype": "title", "headline": "Balance"}])
    c = deck.slides[0].canvas
    e = c.text(1.0, 2.0, 2.0, 1.0, "AMER · 41 won of 57 closed", name="Probe", size=13, balance=False)
    assert e.w == 2.0 and e.x == 1.0
    f = c.text(1.0, 3.5, 2.0, 1.0, "AMER · 41 won of 57 closed", name="Probe 2", size=13, align="ctr")
    assert f.w < 2.0 and abs((f.x + f.w / 2) - 2.0) < 1e-6     # a centred box narrows about its centre
    assert f.meta["text_w"] <= f.w and f.lines == 2             # the record measures the lines in the narrowed box


def test_balancing_never_squeezes_a_long_word():
    """A word wider than its box already breaks, so its line count holds however narrow the box gets: balancing
    halved such an agenda item ("The / converged / platform"). And a box whose lines are single words keeps its
    width - narrowing moves nothing and put "Microsoft" on PowerPoint's breaking point."""
    assert _balanced_w(["The converged platform"], "headline", 24, 1.6) is None
    assert _balanced_w(["Microsoft Copilot"], "body_semibold", 15, 1.2) is None
    bw = _balanced_w(["Browser AI apps"], "body_semibold", 15, 1.2)
    assert bw is not None and bw * 72 >= textfit.width_pt("AI apps", "body_semibold", 15) + 0.27 * 15 - 0.6
