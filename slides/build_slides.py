"""Build the current decks from committed figures and result tables.

    python slides/build_slides.py

Writes
  slides/Weekly_Report_2026-12-01.pptx          weekly mentor report, weeks 13-14
  slides/Research_Update_Full_Storyline.pptx    overall storyline deck

Design rules (from the advisor's feedback and the 23 Nov advisor deck):
  * one message per slide, stated as the title; a subtitle gives the context in one line;
  * size and power are shown in separate tables, with size defined as false alarms when nothing changes
    and power as detections when loadings change;
  * few boxes, large type (Calibri, body >= 16 pt), formulas typeset with Computer Modern;
  * every number is typed from a committed result file named in the slide notes.

The previous builders are kept in slides/legacy/ for the record.
"""
from pathlib import Path

from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
FIG = ROOT / "figures"
ASSET = HERE / "assets"

PAPER, NAVY, TEAL, INK, MUTED = "F6F3EC", "172554", "0F766E", "1E293B", "64748B"
LINE, MIST, PALE, RED, WHITE = "CBD5E1", "E7ECF3", "D8EAE7", "B4473B", "FFFFFF"
FONT = "Calibri"
W, H = 13.333, 7.5
LM, CW = 0.75, 11.83


def rgb(h):
    return RGBColor.from_string(h)


class Deck:
    def __init__(self, footer):
        self.prs = Presentation()
        self.prs.slide_width, self.prs.slide_height = Inches(W), Inches(H)
        self.footer = footer
        self.slides = []

    # ------------------------------------------------------------------ text
    def text(self, s, txt, x, y, w, h, size=18, color=INK, bold=False, align=PP_ALIGN.LEFT,
             anchor=MSO_ANCHOR.TOP, spacing=1.1, italic=False, para_space=6):
        """txt: str or list of str (paragraphs). **bold** and {red}/{teal} spans are supported."""
        tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        tf.vertical_anchor = anchor
        for k, line in enumerate([txt] if isinstance(txt, str) else txt):
            p = tf.paragraphs[0] if k == 0 else tf.add_paragraph()
            p.alignment = align
            p.line_spacing = spacing
            if k:
                p.space_before = Pt(para_space)
            self._runs(p, line, size, color, bold, italic)
        return tb

    @staticmethod
    def _runs(p, line, size, color, bold, italic):
        import re
        for part in re.split(r"(\*\*.*?\*\*|\{red\}.*?\{/\}|\{teal\}.*?\{/\})", line):
            if not part:
                continue
            c, b = color, bold
            if part.startswith("**"):
                part, b = part[2:-2], True
            elif part.startswith("{red}"):
                part, c, b = part[5:-3], RED, True
            elif part.startswith("{teal}"):
                part, c, b = part[6:-3], TEAL, True
            r = p.add_run()
            r.text = part
            f = r.font
            f.name, f.size, f.bold, f.italic, f.color.rgb = FONT, Pt(size), b, italic, rgb(c)

    def rect(self, s, x, y, w, h, fill, shape=MSO_SHAPE.RECTANGLE):
        sh = s.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
        sh.fill.solid()
        sh.fill.fore_color.rgb = rgb(fill)
        sh.line.fill.background()
        sh.shadow.inherit = False
        return sh

    def image(self, s, path, x, y, w=None, h=None):
        im = Image.open(path)
        ar = im.width / im.height
        if w and h:
            if w / h > ar:
                x, w = x + (w - h * ar) / 2, h * ar
            else:
                h = w / ar
        elif w:
            h = w / ar
        else:
            w = h * ar
        return s.shapes.add_picture(str(path), Inches(x), Inches(y), Inches(w), Inches(h))

    # ------------------------------------------------------------------ slide frame
    def new(self, section, title, sub=None, notes="", source=None):
        s = self.prs.slides.add_slide(self.prs.slide_layouts[6])
        s.background.fill.solid()
        s.background.fill.fore_color.rgb = rgb(PAPER)
        self.slides.append(s)
        if section:
            self.text(s, section, LM, .42, CW, .3, 13, TEAL, bold=True)
        if title:
            self.text(s, title, LM, .7, CW, .65, 30, NAVY, bold=True, spacing=1.0)
        if sub:
            self.text(s, sub, LM, 1.38, CW, .45, 17, MUTED)
        if source:
            self.text(s, source, LM, 7.0, 10.6, .3, 10, MUTED)
        if notes or source:
            s.notes_slide.notes_text_frame.text = (notes + (" Source: " + source if source else "")).strip()
        return s

    def take(self, s, txt, y=6.2):
        """The one sentence the reader should remember: a teal bar and bold navy text."""
        self.rect(s, LM, y, .07, .55, TEAL)
        self.text(s, txt, LM + .25, y, CW - .25, .55, 19, NAVY, bold=True, anchor=MSO_ANCHOR.MIDDLE)

    def points(self, s, items, x, y, w, size=18, gap=.18, num=True, color=TEAL):
        """Numbered (or bulleted) points: (headline, body) tuples. Returns the y after the last one."""
        for k, it in enumerate(items):
            head, body = it if isinstance(it, tuple) else (it, None)
            if num:
                self.rect(s, x, y + .02, .42, .42, color, MSO_SHAPE.OVAL)
                self.text(s, str(k + 1), x, y + .02, .42, .42, 16, WHITE, bold=True, align=PP_ALIGN.CENTER,
                          anchor=MSO_ANCHOR.MIDDLE)
            else:
                self.rect(s, x + .12, y + .17, .11, .11, color, MSO_SHAPE.OVAL)
            tx = x + .62
            lines = [f"**{head}**"] + ([body] if body else [])
            cpl = (w - .62) * 72 / (size * .5)  # Calibri: about half an em per character
            n_lines = sum(-(-len(l) // int(cpl)) for l in lines)
            hh = n_lines * size * 1.2 / 72 + .04 * len(lines)
            self.text(s, lines, tx, y, w - .62, hh, size, INK, para_space=2)
            y += hh + gap
        return y

    def stat(self, s, x, y, w, big, label, color=NAVY, big_size=40):
        self.text(s, big, x, y, w, .7, big_size, color, bold=True)
        self.text(s, label, x, y + .72, w, .8, 15, MUTED)

    def table(self, s, rows, x, y, col_w, size=16, row_h=.42, tint_cols=(), groups=None):
        """rows[0] is the header. Cell text may use {red}..{/} / {teal}..{/} / **..**.
        groups: list of (row index, label) to insert a full-width group label before that row."""
        n_r, n_c = len(rows), len(rows[0])
        gt = s.shapes.add_table(n_r, n_c, Inches(x), Inches(y), Inches(sum(col_w)), Inches(row_h * n_r))
        t = gt.table
        tblPr = t._tbl.tblPr
        for a in ("firstRow", "bandRow"):
            tblPr.set(a, "0")
        style = tblPr.find(qn("a:tableStyleId"))
        if style is None:
            style = etree.SubElement(tblPr, qn("a:tableStyleId"))
        style.text = "{2D5ABB26-0587-4C30-8999-92F81FD0307C}"  # "No Style, No Grid"
        for j, cw in enumerate(col_w):
            t.columns[j].width = Inches(cw)
        group_rows = dict(groups or [])
        for i in range(n_r):
            t.rows[i].height = Inches(row_h)
            for j in range(n_c):
                c = t.cell(i, j)
                c.margin_left = c.margin_right = Inches(.1)
                c.margin_top = c.margin_bottom = Inches(.03)
                c.vertical_anchor = MSO_ANCHOR.MIDDLE
                fill = MIST if i == 0 else (PALE if j in tint_cols else None)
                if i in group_rows:
                    fill = None
                if fill:
                    c.fill.solid()
                    c.fill.fore_color.rgb = rgb(fill)
                else:
                    c.fill.background()
                tf = c.text_frame
                tf.word_wrap = True
                p = tf.paragraphs[0]
                p.alignment = PP_ALIGN.LEFT if j == 0 else PP_ALIGN.CENTER
                val = rows[i][j]
                if i == 0:
                    self._runs(p, val, size - 2, NAVY, True, False)
                elif i in group_rows:
                    self._runs(p, val, size - 3, TEAL, True, False)
                else:
                    self._runs(p, val, size, INK, False, False)
                self._border(c, "a:lnB", LINE if i < n_r - 1 else MUTED, 9525 if i else 12700)
        return gt

    @staticmethod
    def _border(cell, tag, color, width):
        tcPr = cell._tc.get_or_add_tcPr()
        for t in ("a:lnL", "a:lnR", "a:lnT", "a:lnB"):
            old = tcPr.find(qn(t))
            if old is not None:
                tcPr.remove(old)
        for t in ("a:lnL", "a:lnR", "a:lnT", "a:lnB"):
            ln = etree.SubElement(tcPr, qn(t), w=str(width if t == tag else 0))
            if t == tag:
                sf = etree.SubElement(ln, qn("a:solidFill"))
                etree.SubElement(sf, qn("a:srgbClr"), val=color)
            else:
                etree.SubElement(ln, qn("a:noFill"))

    def title_slide(self, kicker, title, sub, line, date):
        s = self.new(None, None)
        self.rect(s, 0, 0, W, H, NAVY)
        self.text(s, kicker, LM, 1.7, CW, .4, 15, "9FD8CF", bold=True)
        self.text(s, title, LM, 2.2, CW, 1.5, 40, WHITE, bold=True, spacing=1.0)
        self.text(s, sub, LM, 3.75, CW, .9, 22, "D8DEE8")
        if line:
            self.rect(s, LM, 5.0, .07, .5, "9FD8CF")
            self.text(s, line, LM + .25, 5.0, CW - .25, .5, 17, "D8DEE8", anchor=MSO_ANCHOR.MIDDLE)
        if date:
            self.text(s, date, LM, 6.6, CW, .4, 14, "AEB8C8")
        return s

    def divider(self, part, title, sub):
        s = self.new(None, None)
        self.rect(s, 0, 0, 4.2, H, NAVY)
        self.text(s, part, .6, 3.0, 3.2, 1.0, 54, "9FD8CF", bold=True)
        self.text(s, title, 4.8, 2.7, 7.8, .9, 34, NAVY, bold=True)
        self.text(s, sub, 4.8, 3.6, 7.8, 1.6, 19, MUTED)
        return s

    def save(self, name):
        n = len(self.slides)
        for k, s in enumerate(self.slides[1:], start=2):
            self.text(s, f"{k} / {n}", W - 1.9, 7.0, 1.15, .3, 10, MUTED, align=PP_ALIGN.RIGHT)
        self.prs.save(HERE / name)
        print(HERE / name, n, "slides")


# ====================================================================== shared slides
WK14 = "time-varying-treasury-factors/wk14/BT_GLS_SUWANG_FINAL_ZH.md"


def slide_question(d, section="The question"):
    s = d.new(section, "Are the loadings of the Treasury yield curve stable over time?",
              "Level, slope and curvature explain yields well. We ask whether the maturity loadings on them move.",
              source="figures/01_treasury_yields.png; JKV = Jungbacker, Koopman and van der Wel (2014) CRSP/Fama–Bliss panel; "
                     "Treasury = H.15 constant-maturity par yields.")
    d.image(s, FIG / "01_treasury_yields.png", LM, 1.95, w=6.6)
    d.image(s, ASSET / "cm_model.png", LM + 7.0, 2.05, w=4.8)
    d.points(s, [("Data: two monthly panels", "JKV: 17 zero-coupon maturities, 1970–2009. Treasury: 8 par-yield maturities, 1982–2026."),
                 ("Factor model with r = 3 or 4", "λᵢ(t) is the loading of maturity i at month t; Fₜ are the factors."),
                 ("Test H₀: loadings constant", "If rejected, the curve’s shape responds differently over time.")],
             LM + 7.0, 2.8, 4.85, size=16, num=True)
    d.take(s, "Before reading any rejection on real data, the test must have correct size on yield-like data.")


def slide_suwang(d, section="The base test"):
    s = d.new(section, "Su and Wang (2017): compare local and fixed loadings",
              "If loadings are constant, loadings estimated from a moving window match the full-sample ones.",
              source="Su and Wang (2017), J. Econometrics 198(1), Section 4; code/sw_test.py, checked against the authors’ MATLAB "
                     "(results/serial/matlab_equivalence.csv).")
    d.image(s, ASSET / "cm_suwang.png", LM, 2.05, w=10.2)
    d.points(s, [("Local fit", "At each month, principal components on a kernel-weighted window of nearby months."),
                 ("Fixed fit", "One principal-component fit on the whole sample."),
                 ("Statistic and p-value", "Ĵ is the centred and scaled distance between the two fits; the paper’s bootstrap draws errors "
                                          "independently month by month.")],
             LM, 3.05, CW, size=17)
    d.take(s, "The test assumes errors that are unpredictable from one month to the next.")


def slide_problem(d, section="The problem"):
    s = d.new(section, "Yield errors are persistent, and then the original test fails",
              "Size = how often the test rejects when nothing changes. It should be about 5%.",
              source="results/serial/residual_acf_summary.csv; results/serial/ar_bootstrap_study_summary.csv (paper_iid, T = 240, "
                     "200 panels); results/serial/suwang_dgp_replication.csv (Su–Wang DGP 1).")
    y = 2.2
    d.stat(s, LM, y, 3.7, "0.6–0.7", "Lag-1 autocorrelation of real yield residuals (three fixed factors), median over maturities")
    d.stat(s, LM + 4.05, y, 3.7, "3.5%", "Size with independent errors: the test works", color=TEAL)
    d.stat(s, LM + 8.1, y, 3.7, "95–100%", "Size with AR(0.3)–AR(0.6) errors on JKV: almost always a false alarm", color=RED)
    d.text(s, ["**Why.** A run of high noise in one maturity looks like a temporary new loading, so the local fit moves. "
               "The bootstrap draws errors independently and never produces such runs.",
               "**Not our code.** Adding AR(0.3) errors to Su and Wang’s own simulation design raises size from 2% to 88%."],
           LM, 3.95, CW, 1.6, 18)
    d.take(s, "So a rejection on yields is not yet evidence of moving loadings. We need a test that allows persistent errors.")


def slide_bt_steps(d, section="The new test"):
    s = d.new(section, "BT-GLS J: remove the persistence, then compare as Su–Wang do",
              "Built on Breitung and Tenhofen (2011): GLS estimation of factor models with autocorrelated errors.",
              source=f"{WK14} Section 3; code/serial_robust.py::bt_gls_j_test. AR order by pooled AIC (p ≤ 6); h = 2 × Su–Wang rule.")
    xs = [LM, LM + 4.0, LM + 8.0]
    steps = [("1  Whiten the errors", "Fit an AR model to each maturity’s errors and estimate loadings and factors by GLS "
                                       "(Breitung–Tenhofen)."),
             ("2  Compare", "Local vs fixed loadings on the whitened data, centred and scaled like Su–Wang’s Ĵ."),
             ("3  Calibrate", "A bootstrap that puts the persistence back and repeats every step, including standardising the data.")]
    for x, (h, b) in zip(xs, steps):
        d.rect(s, x, 2.05, 3.75, .06, TEAL)
        d.text(s, h, x, 2.25, 3.75, .45, 20, NAVY, bold=True)
        d.text(s, b, x, 2.75, 3.65, 1.4, 16, INK)
    d.image(s, ASSET / "cm_gls.png", LM, 4.25, w=6.3)
    d.image(s, ASSET / "cm_jbt.png", LM + 6.8, 4.05, h=.95)
    d.text(s, "Step 1: quasi-differencing removes the predictable part of the errors.", LM, 4.85, 6.3, .5, 14, MUTED)
    d.text(s, "Step 2: dropping the diagonal plays the role of B̂; the denominator plays V̂.", LM + 6.8, 5.1, 5.0, .5, 14, MUTED)
    d.take(s, "Same null, same comparison and same kernel as Su–Wang; only the error model and the calibration are new.")


def slide_bug(d, section="A bug we found"):
    s = d.new(section, "Our earlier bootstraps were too cautious, and now they are not",
              "The real data are demeaned and standardised before testing; the bootstrap samples were not.",
              source="time-varying-treasury-factors/wk14/results/diag_quantiles.csv (JKV, 24–40 panels, B = 99); "
                     "results/serial/bt_gls_wk14_rejections.csv.")
    y = 2.2
    d.stat(s, LM, y, 3.7, "−0.48", "Average J on data with no change")
    d.stat(s, LM + 4.05, y, 3.7, "+0.27", "Average J in the old bootstrap: shifted right, so the cut-off was too high", color=RED)
    d.stat(s, LM + 8.1, y, 3.7, "−0.47", "Average J in the fixed bootstrap: matches the data", color=TEAL)
    d.text(s, ["**Effect.** Every earlier bootstrap test had size of only 0–3% and lost power.",
               "**Fix.** Standardise each bootstrap sample exactly as the data. In the hardest power design (loading shift plus rising "
               "volatility) detection rises from 38% to 69%."],
           LM, 3.95, CW, 1.4, 18)
    d.take(s, "The power loss we reported in week 13 came from this bug, not from the Breitung–Tenhofen factors.")


SIZE_ROWS = [["Errors in the simulated data (no change)", "JKV, 17 maturities", "Treasury, 8 maturities"],
             ["Size close to 5%", "", ""],
             ["Independent", "5.0", "6.0"],
             ["AR(0.6)", "3.0", "4.0"],
             ["AR(0.9)", "6.5", "2.0"],
             ["AR coefficient 0.2–0.7, differs by maturity", "6.0", "6.5"],
             ["Correlated across maturities, correlation changes", "4.0", "6.5"],
             ["Volatility × 1.5 at all maturities", "5.0", "7.0"],
             ["Still too high", "", ""],
             ["Volatility rises unevenly (×1 short end, ×2 long end)", "5.0–8.5", "{red}14.5–15.5{/}"],
             ["ARMA(1,1) errors", "{red}14.5{/}", "{red}8.5{/}"],
             ["Persistent error plus measurement noise", "{red}16.5{/}", "{red}11.0{/}"]]


def slide_size(d, section="Size"):
    s = d.new(section, "Size: false alarms are close to 5% in most designs",
              "Share of 200 simulated panels with constant loadings that the test rejects at the 5% level (%).",
              source="results/serial/bt_gls_wk14_rejections.csv (bt_wp+std); T = 240, B = 199. "
                     "Monte Carlo 95% band around 5% with 200 panels: about 2–8%.")
    d.table(s, SIZE_ROWS, LM, 1.95, [6.6, 2.6, 2.6], size=16, row_h=.345, groups=[(1, ""), (8, "")])
    d.take(s, "18 of 28 designs fall within 2–7.5%. We count p < 0.01 as a robust rejection on real data.", 6.35)


POWER_ROWS = [["Change in the simulated data (AR(0.6) errors)", "JKV · week 12", "JKV · now", "Treasury · week 12", "Treasury · now"],
              ["Loading shift, 0.25 strength", "6.5", "**19.5**", "8.3", "**18.0**"],
              ["Loading shift, 0.5 strength", "20.8", "**41.0**", "44.4", "**63.0**"],
              ["Loading shift, 0.75 strength", "43.9", "**69.0**", "70.1", "**85.5**"],
              ["Loading shift, full strength", "57.9", "**80.0**", "96.3", "**99.0**"],
              ["Loading shift plus volatility × 1.5", "48.4", "**69.0**", "83.2", "**93.0**"],
              ["A fourth factor appears, full strength", "72.9", "**88.5**", "72.9", "**80.0**"]]


def slide_power(d, section="Power"):
    s = d.new(section, "Power: the test now detects 10–30 points more changes",
              "Share of 200 simulated panels with a mid-sample change that the test rejects at the 5% level (%).",
              source="results/serial/bt_gls_wk14_rejections.csv; size-adjusted power in bt_gls_wk14_size_adjusted_power.csv. "
                     "Week 12 = sieve-AR GLS-J (107–250 panels).")
    d.table(s, POWER_ROWS, LM, 1.95, [4.2, 1.9, 1.9, 1.9, 1.9], size=17, row_h=.5, tint_cols=(2, 4))
    d.text(s, "Most of the gain comes from the corrected calibration: at equal size, power is close to week 13 "
              "(JKV half strength 36% vs 36%).", LM, 5.6, CW, .5, 15, MUTED)
    d.take(s, "Correct size and higher power: the test can now detect moderate loading changes.", 6.35)


EMP_ROWS = [["Sample", "Months", "r = 3", "r = 4", "Reading"],
            ["JKV 1970–2009 (across the Volcker years)", "480", "{teal}< 0.002{/}", "{teal}< 0.002{/}", "Robust rejection"],
            ["Treasury 1982–2007", "312", "{teal}< 0.002{/}", "{teal}0.008{/}", "Robust rejection"],
            ["Treasury 2010–2026 (after 2008)", "201", "{teal}< 0.002{/}", "0.094", "Robust for r = 3"],
            ["JKV 1990–2009", "240", "0.130", "0.346", "Not rejected"],
            ["Treasury 1990–2009", "240", "0.032", "0.116", "Only at 5%, not robust"],
            ["Treasury 1990–2009, leave-one-out factors", "240", "0.056", "0.300", "Not rejected"]]


def slide_empirics(d, section="Real data"):
    s = d.new(section, "Real data: loadings shift across regimes, not within 1990–2009",
              "Bootstrap p-values of the final test (B = 499, standardised yields). Green: robust rejection, p < 0.01.",
              source=f"results/serial/empirical_bt_wk14.csv; {WK14} Tables E–G. Treasury = H.15 CMT, 8 maturities. "
                     "Not pre-registered.")
    d.table(s, EMP_ROWS, LM, 1.95, [5.0, 1.2, 1.55, 1.55, 2.5], size=17, row_h=.52)
    d.text(s, "Robust rejections hold under all three AR-order rules (AIC with up to 6 or 12 lags, BIC with up to 12).",
           LM, 5.75, CW, .4, 15, MUTED)
    d.take(s, "Loadings shift across regimes; within 1990–2009 three stable factors are not rejected.", 6.35)


def slide_loo(d, section="Appendix"):
    s = d.new(section, "Treasury has only 8 maturities: a leave-one-out check",
              "With few maturities, each maturity’s own noise leaks into the estimated factors and can look like a loading change.",
              source=f"{WK14} Section 4.2; wk14/results/loo_summary.csv (100 panels per cell).")
    d.table(s, [["Treasury design (% rejected at 5%)", "Final test", "Leave-one-out factors"],
                ["No change, AR(0.6)", "4.0", "1.0"],
                ["No change, volatility rises unevenly, AR(0.3)", "{red}14.5{/}", "0.0"],
                ["No change, volatility rises unevenly, AR(0.6)", "{red}15.5{/}", "0.0"],
                ["Loading shift, 0.5 strength", "63.0", "43.0"],
                ["Loading shift, 0.75 strength", "85.5", "69.0"]], LM, 1.95, [6.4, 2.6, 2.8], size=17, row_h=.5, tint_cols=(2,))
    d.text(s, "Leave-one-out: when testing maturity i, estimate the factors without maturity i.", LM, 5.2, CW, .5, 15, MUTED)
    d.take(s, "We report the leave-one-out version as the robustness check for 8-maturity panels.", 6.2)


def slide_bt_check(d, section="Appendix"):
    s = d.new(section, "We checked our steps against the Breitung–Tenhofen paper",
              "Source: the Bonn working-paper version (about 2008); the JASA (2011) text is behind a paywall.",
              source=f"{WK14} Section 2. Breitung–Eickmeier, Bundesbank DP 05/2009, confirms the loading step.")
    d.image(s, ASSET / "cm_btload.png", LM, 2.1, h=.42)
    d.image(s, ASSET / "cm_btfac.png", LM + 6.0, 1.95, h=.7)
    d.points(s, [("Loading step (eq. 14): matches ours", "Quasi-differenced regressions on principal-component factors."),
                 ("Factor step (eq. 18, 21): week 13 used a variant", "BT weight each maturity by its total error variance and ignore "
                                                                         "serial correlation. The final test now does the same."),
                 ("Result does not depend on it", "Both factor steps give the same size and power within simulation error.")],
             LM, 3.0, CW, size=17)
    d.take(s, "Open: check the JASA version through the library.", 6.2)


def slide_theory(d, section="Appendix"):
    s = d.new(section, "Theory sketch: why we rely on the bootstrap",
              "Proposition with a proof sketch; two steps are still missing.",
              source=f"{WK14} Section 5.")
    d.points(s, [("Without estimation error, J → N(0,1)", "The numerator is a martingale-difference sum (as in Su–Wang)."),
                 ("Estimation error is of order 1/√(Nh)", "From the estimated factors and AR coefficients. N(0,1) needs Nh → ∞."),
                 ("Our panels have Nh ≈ 3–6", "So N(0,1) over-rejects (10–19% in hard designs); the bootstrap repeats every step at fixed N."),
                 ("Missing", "A conditional-variance step for the whitened data, and a uniform bound on the factor error.")],
             LM, 2.0, CW, size=17)
    d.take(s, "The same √(Nh) term explains the size of the bootstrap bug: a shift of about 0.75 standard deviations.", 6.2)


def slide_bt_adds(d, section="What Breitung–Tenhofen adds"):
    s = d.new(section, "Breitung–Tenhofen, assessed on its own: each step fixes one failure",
              "Size on the same simulated panels with each Breitung–Tenhofen step switched off and on.",
              source="results/serial/ar_bootstrap_study_summary.csv (paper_iid); bt_gls_wk14_rejections.csv (pca+std 100, bt_wp+std 200 panels).")
    d.table(s, [["Size (%), no change in loadings", "JKV · without", "JKV · with BT", "Treasury · without", "Treasury · with BT"],
                ["Loading step (quasi-differencing)", "", "", "", ""],
                ["AR(0.6) errors", "{red}100{/}", "3.0", "{red}100{/}", "4.0"],
                ["AR coefficient 0.2–0.7, differs by maturity", "{red}100{/}", "6.0", "{red}97{/}", "6.5"],
                ["Factor step (weighted factors)", "", "", "", ""],
                ["Volatility rises unevenly, AR(0.3)", "{red}26.0{/}", "8.5", "15.0", "14.5"],
                ["Volatility rises unevenly, AR(0.6)", "{red}30.0{/}", "5.0", "15.0", "15.5"],
                ["Volatility × 1.5 at all maturities", "8.0", "5.0", "10.0", "7.0"]],
            LM, 1.95, [4.3, 1.85, 1.85, 1.9, 1.9], size=16, row_h=.43, tint_cols=(2, 4), groups=[(1, ""), (4, "")])
    d.text(s, "Without the loading step = original Su–Wang test. Without the factor step = principal-component factors. "
              "Power at equal size is similar or higher with BT (JKV half-strength shift 36% vs 32%, Treasury 61% vs 53%).",
           LM, 5.5, CW, .7, 15, MUTED)
    d.take(s, "Both steps matter: one removes the AR false alarms, the other the uneven-volatility ones.", 6.35)


def slide_sizepower_combined(d, section="Size and power"):
    s = d.new(section, "Size near 5% in most designs, and 10–30 points more power",
              "After fixing the bootstrap (it now standardises each sample like the data). 200 simulated panels per cell, 5% level, %.",
              source="results/serial/bt_gls_wk14_rejections.csv; T = 240, B = 199. Before = week-12 sieve-AR GLS-J with the old bootstrap. Tsy = Treasury.")
    d.text(s, "SIZE · loadings constant (want ≈ 5)", LM, 1.95, 5.9, .35, 14, TEAL, bold=True)
    d.table(s, [["Errors", "JKV", "Treasury"],
                ["Independent", "5.0", "6.0"],
                ["AR(0.6)", "3.0", "4.0"],
                ["AR(0.9)", "6.5", "2.0"],
                ["AR 0.2–0.7, by maturity", "6.0", "6.5"],
                ["Volatility × 1.5, all maturities", "5.0", "7.0"],
                ["Volatility rises unevenly", "5.0–8.5", "{red}14.5–15.5{/}"],
                ["ARMA(1,1)", "{red}14.5{/}", "{red}8.5{/}"],
                ["Persistent + measurement noise", "{red}16.5{/}", "{red}11.0{/}"]],
            LM, 2.35, [3.5, 1.15, 1.25], size=15, row_h=.37)
    x = LM + 6.25
    d.text(s, "POWER · loadings shift mid-sample, AR(0.6) errors", x, 1.95, 5.6, .35, 14, TEAL, bold=True)
    d.table(s, [["Shift strength", "JKV before", "JKV now", "Tsy before", "Tsy now"],
                ["0.25", "6.5", "**19.5**", "8.3", "**18.0**"],
                ["0.5", "20.8", "**41.0**", "44.4", "**63.0**"],
                ["0.75", "43.9", "**69.0**", "70.1", "**85.5**"],
                ["Full", "57.9", "**80.0**", "96.3", "**99.0**"],
                ["Shift + vol. × 1.5", "48.4", "**69.0**", "83.2", "**93.0**"]],
            x, 2.35, [1.75, .95, .95, .97, .96], size=15, row_h=.45, tint_cols=(2, 4))
    d.text(s, "18 of 28 no-change designs within 2–7.5%. Red: still too high (mis-specified error dynamics; 8 Treasury maturities).",
           LM, 5.75, CW, .4, 14, MUTED)
    d.take(s, "Correct size in most designs and clearly higher power. On real data we count only p < 0.01 as robust.", 6.3)


def slide_open(d, section="Next", questions=True):
    s = d.new(section, "What is still open" + (", and two questions for you" if questions else " and the next steps"),
              None, source=f"{WK14} Section 8.")
    d.text(s, "STILL OPEN", LM, 1.55, 5.6, .35, 14, TEAL, bold=True)
    d.points(s, [("Size 8.5–16.5% under ARMA or measurement-error noise", None),
                 ("Two proof steps of the theory", None),
                 ("JASA version of Breitung–Tenhofen not yet checked", None),
                 ("Compare with Mikkelsen–Hillebrand–Urga (2019)", None),
                 ("Lock the empirical specification, run once with B = 999", None)],
             LM, 2.0, 5.6, size=17, num=False, gap=.12)
    if questions:
        d.rect(s, LM + 6.2, 1.55, 5.6, 4.2, WHITE)
        d.text(s, "QUESTIONS FOR YOU", LM + 6.5, 1.8, 5.0, .35, 14, TEAL, bold=True)
        d.text(s, ["**1.** For the paper, is a proposition with a proof sketch enough, or should the theory be complete first?",
                   "**2.** Under ARMA or measurement-error noise size is still 8.5–16.5%. State it as a limit and use p < 0.01, "
                   "or keep working on the error model?"],
               LM + 6.5, 2.25, 5.0, 3.3, 18, INK, para_space=14)


# ====================================================================== weekly mentor report
def weekly_deck():
    d = Deck("weekly")
    s = d.title_slide("WEEKLY REPORT · WEEKS 13–14 · 1 DECEMBER 2026", "A Breitung–Tenhofen version of the Su–Wang test",
                      "Following your suggestion: GLS for factor models with persistent errors", "", "")
    for k, (head, body) in enumerate([
            ("Breitung–Tenhofen helps, and we assessed it step by step.", "Its two steps remove two separate sources of false alarms."),
            ("Our earlier bootstraps were too cautious (samples not standardised); fixed.", "Size is now close to 5% in most designs and power is 10–30 points higher."),
            ("Real data: loadings shift across regimes, not within 1990–2009.", "Week 13’s claim that 1970–2009 is no longer rejected is withdrawn.")]):
        y = 4.55 + k * .78
        d.text(s, f"{k + 1}", LM, y, .4, .4, 20, "9FD8CF", bold=True)
        d.text(s, [f"**{head}**", body], LM + .45, y, CW - .45, .75, 16, "E2E8F0", para_space=1)
    slide_bt_steps(d)
    slide_bt_adds(d)
    slide_sizepower_combined(d)
    slide_empirics(d)
    d.save("Weekly_Report_2026-12-01.pptx")


# ====================================================================== overall storyline deck
def main_deck():
    d = Deck("main")
    d.title_slide("TREASURY YIELD-CURVE FACTOR STABILITY · RESEARCH UPDATE",
                  "Are Treasury yield loadings time-varying?",
                  "A Su–Wang test that stays valid when yield errors are persistent",
                  "Benchmark  →  why persistent errors break the test  →  BT-GLS J  →  size and power  →  real data",
                  "Working draft, updated 1 December 2026")
    s = d.new("Summary", "The answer so far, in four points", None)
    d.points(s, [("With independent errors the Su–Wang test works on yields", "Size 3.8%, power 100% for a strong fourth factor."),
                 ("Yield errors are persistent, and then it fails", "No change, AR(0.3) errors: 95% false alarms."),
                 ("Our BT-GLS J test fixes this", "Size close to 5% in 18 of 28 designs; 10–30 points more power than our week-12 test."),
                 ("Real data", "Loadings shift across regimes (1970–2009, 1982–2007, after 2008); not robustly within 1990–2009.")],
             LM, 1.7, CW, size=19, gap=.3)

    d.divider("1", "Question and benchmark", "What we test, and how the test behaves when errors are independent.")
    slide_question(d, "1 · Question")
    slide_suwang(d, "1 · Question")
    s = d.new("1 · Benchmark", "Benchmark design: fake yield curves with a known answer",
              "Calibrated to JKV: three Nelson–Siegel factors with fixed loadings (size); a fourth factor switches on mid-sample (power).",
              source="figures/02_simulation_design.png; calibration/model_jkv.npz. T = 480, N = 17; 500 final-seed panels.")
    d.image(s, FIG / "02_simulation_design.png", LM, 1.95, w=7.6)
    d.points(s, [("Size", "No change: how often the test rejects. Want about 5%."),
                 ("Power", "A fourth factor appears at month 160, 240 or 320: how often the test detects it."),
                 ("Errors independent", "The setting of the Su–Wang paper.")],
             LM + 7.9, 2.0, 3.95, size=16)
    d.take(s, "Size and power are the criteria for every method in this deck.")
    s = d.new("1 · Benchmark", "Size: the original test is correctly sized with independent errors",
              "Rejection rate with no change (%), JKV calibration, 500 panels.",
              source="results/final_tables.md, Table G.")
    d.table(s, [["Nominal level", "1%", "5%", "10%"], ["Rejection rate, no change", "1.2", "3.8", "7.6"]],
            LM, 2.0, [5.0, 2.2, 2.2, 2.2], size=20, row_h=.6)
    d.take(s, "Slightly conservative, as in the Su–Wang paper.", 3.6)
    s = d.new("1 · Benchmark", "Power: the original test detects a new factor",
              "Rejection rate when a fourth factor appears at month τ (%), 5% level, JKV calibration, 500 panels.",
              source="results/final_tables.md, Table G.")
    d.table(s, [["Fourth factor appears at", "τ = 160", "τ = 240", "τ = 320"],
                ["Full strength", "100", "100", "100"], ["Half strength", "91.6", "91.4", "82.4"]],
            LM, 2.0, [5.0, 2.2, 2.2, 2.2], size=20, row_h=.6)
    d.text(s, "Dating the change is a second step: test first, then a least-squares split places strong middle and late breaks "
              "within ±24 months in 80–87% of panels.", LM, 4.0, CW, .8, 17, INK)
    d.take(s, "With independent errors the method is fine. The question is what happens with real, persistent errors.", 5.4)

    d.divider("2", "The problem", "Persistent errors make the original test reject when nothing changes.")
    slide_problem(d, "2 · Problem")
    s = d.new("2 · Problem", "What we tried before the final test",
              "Each attempt judged by size (want ≈ 5%) and power, on the same simulated panels.",
              source="results/serial/ar_bootstrap_study_summary.csv; bandwidth_original_test_summary.csv; shape_test_key_results.csv; "
                     "final_method_size_power.csv.")
    d.table(s, [["Attempt", "Size with AR errors", "Power", "Verdict"],
                ["Narrower bandwidth h", "{red}62–99%{/}", "–", "Makes it worse"],
                ["AR(1) bootstrap of the original J", "1–4.5%", "{red}7.5–35%{/}", "Size fixed, power lost"],
                ["Shape test for a new Nelson–Siegel factor", "4–6%", "73–90%", "{red}99% size if volatility changes{/}"],
                ["Sieve-AR GLS-J (week 12)", "1–8%", "21–44%", "Good, but bootstrap too cautious"],
                ["BT-GLS J (final, weeks 13–14)", "2–7.5% in 18 of 28", "41–63%", "{teal}Adopted{/}"]],
            LM, 2.0, [4.6, 2.3, 1.8, 3.1], size=16, row_h=.52)
    d.text(s, "Power: half-strength loading shift, AR(0.6) errors, JKV–Treasury range. Week 12 numbers use the old, too cautious bootstrap.",
           LM, 5.25, CW, .5, 14, MUTED)
    d.take(s, "The original statistic cannot be rescued by the bootstrap alone; the errors must be modelled in the test.")
    s = d.new("2 · Problem", "Identification: some error changes look exactly like a new factor",
              "If the error covariance may change freely, “a fourth factor appears” and “errors gain a common part” are the same thing.",
              source="results/serial/shape_test_key_results.csv (500 panels).")
    d.image(s, ASSET / "eq_ident.png", LM, 2.1, h=.32)
    d.text(s, ["Any test must restrict how the errors can change.",
               "BT-GLS J allows error persistence, cross-maturity correlation and volatility changes over time. It still over-rejects "
               "when error dynamics are mis-specified (ARMA, measurement noise)."], LM, 2.8, CW, 2.0, 19)
    d.take(s, "This is why we report a robust-rejection rule (p < 0.01) and the leave-one-out check.")

    d.divider("3", "The final test", "BT-GLS J: Breitung–Tenhofen GLS plus a centred Su–Wang statistic.")
    slide_bt_steps(d, "3 · Method")
    slide_bt_adds(d, "3 · Method")
    slide_bug(d, "3 · Method")
    slide_size(d, "3 · Size")
    slide_power(d, "3 · Power")
    slide_loo(d, "3 · Robustness")
    slide_theory(d, "3 · Theory")

    d.divider("4", "Real data and conclusions", "What the final test says about Treasury yields.")
    slide_empirics(d, "4 · Real data")
    s = d.new("4 · Contribution", "What is new in this work", None)
    d.points(s, [("A Su–Wang-type test that stays valid with persistent errors",
                  "Breitung–Tenhofen GLS, a centred and scaled statistic, and a bootstrap that repeats every step."),
                 ("Evidence that the original test fails, in its own design", "AR(0.3) errors raise size from 2% to 88% in Su–Wang’s DGP 1."),
                 ("A theory sketch that explains small-sample behaviour", "N(0,1) needs Nh → ∞; our panels have Nh ≈ 3–6."),
                 ("A real-data result", "Treasury loadings shift across monetary regimes, not within 1990–2009.")],
             LM, 1.6, CW, size=18, gap=.3)
    slide_open(d, "4 · Next", questions=False)

    d.divider("A", "Appendix", "Checks and details behind the main slides.")
    slide_bt_check(d, "Appendix")
    s = d.new("Appendix", "Size across all 14 no-change designs", "Final test vs earlier versions; the shaded band is the Monte Carlo range around 5%.",
              source="figures/12_bt_size.png; results/serial/bt_gls_wk14_rejections.csv.")
    d.image(s, FIG / "12_bt_size.png", LM, 1.9, w=CW)
    s = d.new("Appendix", "Real data: all samples, ranks and AR-order rules", "Bootstrap p-values on a log scale; shaded: p < 0.01.",
              source="figures/14_bt_empirical.png; results/serial/empirical_bt_wk14.csv.")
    d.image(s, FIG / "14_bt_empirical.png", LM, 1.9, w=CW)
    s = d.new("Appendix", "The Su–Wang implementation matches the authors’ code",
              None, source="results/serial/matlab_equivalence.csv; figures/08_suwang_dgp_serial.png.")
    d.image(s, FIG / "08_suwang_dgp_serial.png", LM, 1.55, w=7.0)
    d.points(s, [("Same numbers", "Our statistic equals the authors’ MATLAB output to 12 digits."),
                 ("A finding", "B̂ and V̂ depend on the sign of local eigenvectors; we align them."),
                 ("Their own design", "With AR(0.3) errors, size goes from 2% to 88%.")],
             LM + 7.3, 1.7, 4.5, size=16)
    s = d.new("Appendix", "Where everything is", None)
    d.table(s, [["Item", "Location"],
                ["Main working record (figures, tables, conclusions)", "notebook/research_notebook.ipynb"],
                ["Final test bt_gls_j_test, simulation designs", "code/serial_robust.py"],
                ["Figures 01–14", "python code/run.py figures"],
                ["Week-14 tables", "results/serial_robust_tables.md (Table T), results/serial/*wk14*.csv"],
                ["Full write-up (Chinese)", WK14],
                ["Paper draft", "paper/working_draft.pdf"]], LM, 1.6, [5.2, 6.6], size=15, row_h=.5)
    d.save("Research_Update_Full_Storyline.pptx")


if __name__ == "__main__":
    weekly_deck()
    main_deck()
