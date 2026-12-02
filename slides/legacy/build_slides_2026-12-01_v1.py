"""Build the current decks from committed figures and result tables.

    python slides/build_slides.py

Writes slides/Research_Update_Full_Storyline.pptx (main deck) and
slides/Weekly_Quick_Take_2026-11-25.pptx (seven-page weekly update, kept as a record) and
slides/Weekly_Report_2026-12-01.pptx (weeks 13–14 report).
Numbers are typed from results/final_tables.md and results/serial/*.csv;
each slide's notes name its source file.
"""
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
FIG = ROOT / "figures"
ASSET = Path(__file__).resolve().parents[1] / "assets"

PAPER, CARD, NAVY, TEAL = "F6F3EC", "FDFCF8", "172554", "0F766E"
INK, MUTED, MIST, PALE, RED = "152033", "5E6878", "E7ECF3", "D8EAE7", "AA4D43"
SERIF, SANS = "Georgia", "Arial"
W, H = 13.333, 7.5
LM, CW = 0.67, 12.0  # left margin and content width (inches)


def rgb(h):
    return RGBColor.from_string(h)


class Deck:
    def __init__(self, total):
        self.prs = Presentation()
        self.prs.slide_width, self.prs.slide_height = Inches(W), Inches(H)
        self.total, self.n = total, 0

    # ---- primitives
    def new(self, eyebrow, title, notes=""):
        self.n += 1
        s = self.prs.slides.add_slide(self.prs.slide_layouts[6])
        bg = s.background.fill
        bg.solid()
        bg.fore_color.rgb = rgb(PAPER)
        if eyebrow:
            self.text(s, eyebrow.upper(), LM, .42, CW, .3, 12, TEAL, bold=True)
        if title:
            self.text(s, title, LM, .72, CW, .75, 28, NAVY, bold=True, font=SERIF)
        self.text(s, f"{self.n} / {self.total}", W - 2.0, H - .55, 1.4, .3, 11, MUTED, align=PP_ALIGN.RIGHT)
        if notes:
            s.notes_slide.notes_text_frame.text = notes
        return s

    def text(self, s, txt, x, y, w, h, size=15, color=INK, bold=False, font=SANS, align=PP_ALIGN.LEFT,
             anchor=MSO_ANCHOR.TOP, italic=False, spacing=1.12):
        tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
        tf = tb.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        tf.vertical_anchor = anchor
        self._fill(tf, txt, size, color, bold, font, align, italic, spacing)
        return tb

    @staticmethod
    def _runs(p, txt, size, color, bold, font, italic):
        """Text with **bold** segments."""
        parts = txt.split("**")
        for i, seg in enumerate(parts):
            if not seg:
                continue
            r = p.add_run()
            r.text = seg
            r.font.size, r.font.name, r.font.italic = Pt(size), font, italic
            r.font.bold = bold or (i % 2 == 1)
            r.font.color.rgb = rgb(color)

    def _fill(self, tf, txt, size, color, bold, font, align, italic=False, spacing=1.12):
        lines = txt if isinstance(txt, list) else [txt]
        for k, line in enumerate(lines):
            p = tf.paragraphs[0] if k == 0 else tf.add_paragraph()
            p.alignment = align
            p.line_spacing = spacing
            if k:
                p.space_before = Pt(size * .45)
            bullet = isinstance(line, str) and line.startswith("• ")
            self._runs(p, line, size, color, bold, font, italic)

    def box(self, s, x, y, w, h, fill=CARD, radius=.06):
        shp = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
        shp.adjustments[0] = radius
        shp.fill.solid()
        shp.fill.fore_color.rgb = rgb(fill)
        shp.line.fill.background()
        shp.shadow.inherit = False
        return shp

    def card(self, s, x, y, w, h, label=None, head=None, body=None, fill=CARD, size=14.5, big=None, big_color=RED):
        self.box(s, x, y, w, h, fill)
        cy = y + .2
        if label:
            self.text(s, label.upper(), x + .25, cy, w - .5, .3, 11.5, TEAL, bold=True)
            cy += .36
        if head:
            self.text(s, head, x + .25, cy, w - .5, .5, 17, NAVY, bold=True, font=SERIF)
            cy += .5
        if big:
            self.text(s, big, x + .25, cy, w - .5, .6, 30, big_color, bold=True, font=SERIF)
            cy += .65
        if body:
            self.text(s, body, x + .25, cy, w - .5, y + h - cy - .15, size, INK)

    def take(self, s, txt, y, h=None, x=LM, w=CW, size=15.5):
        if h is None:
            h = .62 if len(txt) <= 92 else .82
        if h > .7 and y + h > 6.5:
            y = 6.5 - h
        self.box(s, x, y, w, h, NAVY, .12)
        self.text(s, txt, x + .3, y, w - .6, h, size, PAPER, anchor=MSO_ANCHOR.MIDDLE)

    def foot(self, s, txt):
        self.text(s, txt, LM, H - .55, 10.6, .35, 11, MUTED)

    def image(self, s, path, x, y, w=None, h=None):
        im = Image.open(path)
        ar = im.width / im.height
        if w and h:
            if w / h > ar:
                w = h * ar
            else:
                h = w / ar
        elif w:
            h = w / ar
        else:
            w = h * ar
        return s.shapes.add_picture(str(path), Inches(x), Inches(y), Inches(w), Inches(h))

    def table(self, s, rows, x, y, w, col_w=None, size=13, row_h=.36, header_fill=MIST, bad=(), new_cols=(), bold_first=True):
        """rows[0] = header. Cells may contain 'RED:' prefix to colour red."""
        nr, nc = len(rows), len(rows[0])
        gt = s.shapes.add_table(nr, nc, Inches(x), Inches(y), Inches(w), Inches(row_h * nr))
        tbl = gt.table
        tbl.first_row = True
        col_w = col_w or [w / nc] * nc
        for j, cw in enumerate(col_w):
            tbl.columns[j].width = Inches(cw)
        for i in range(nr):
            tbl.rows[i].height = Inches(row_h)
            for j in range(nc):
                c = tbl.cell(i, j)
                c.fill.solid()
                c.fill.fore_color.rgb = rgb(header_fill if i == 0 else (CARD if i % 2 == 0 else PAPER))
                c.margin_left = c.margin_right = Inches(.08)
                c.margin_top = c.margin_bottom = Inches(.03)
                c.vertical_anchor = MSO_ANCHOR.MIDDLE
                val = str(rows[i][j])
                color = NAVY if i == 0 else INK
                if j in new_cols and i > 0:
                    color = TEAL
                tf = c.text_frame
                tf.word_wrap = True
                p = tf.paragraphs[0]
                p.alignment = PP_ALIGN.LEFT if j == 0 else PP_ALIGN.CENTER
                segs = val.split("RED:")
                for k, seg in enumerate(segs):
                    if not seg:
                        continue
                    if k > 0:
                        num, _, rest = seg.partition(" ")
                        for t, col in ((num, RED), ((" " + rest) if rest else "", color)):
                            if t:
                                r = p.add_run(); r.text = t
                                r.font.size, r.font.name, r.font.color.rgb = Pt(size), SANS, rgb(col)
                                r.font.bold = (col == RED) or i == 0 or (j == 0 and bold_first)
                    else:
                        r = p.add_run(); r.text = seg
                        r.font.size, r.font.name, r.font.color.rgb = Pt(size), SANS, rgb(color)
                        r.font.bold = i == 0 or (j == 0 and bold_first) or (j in new_cols)
        return gt

    def save(self, path):
        self.prs.save(path)
        print(path)


# ====================================================================== shared slides (used by both decks)
def slide_setting(d, notes_extra=""):
    s = d.new("Research setting", "Are Treasury yield loadings stable over time?",
              "Data: JKV = Jungbacker, Koopman and van der Wel (2014) CRSP unsmoothed Fama–Bliss zero yields, 17 maturities, "
              "1970–2009 (licensed, not redistributed). Treasury8 = official par curve, 8 maturities; equal to H.15 CMT in 1990–2009. "
              "Residual autocorrelation: results/serial/residual_acf_summary.csv and bandwidth_real_grid.csv (rank 3, fixed loadings). "
              "Figure: figures/01_treasury_yields.png. " + notes_extra)
    d.image(s, FIG / "01_treasury_yields.png", LM, 1.55, w=7.3)
    d.image(s, ASSET / "eq_model.png", LM + .2, 4.35, h=.33)
    x = LM + 7.6
    d.card(s, x, 1.5, 4.4, 1.25, label="JKV 17", body="CRSP / Fama–Bliss unsmoothed zero-coupon yields, 17 maturities (3 months–10 years), monthly 1970–2009.", size=12.5)
    d.card(s, x, 2.85, 4.4, 1.25, label="Treasury 8", body="Official par yields (H.15 CMT), 8 maturities (3 months–10 years), monthly 1990–2026.", size=12.5)
    d.card(s, x, 4.2, 4.4, 1.3, label="The problem", fill=PALE,
           body="Fixed three-factor residuals are persistent: median lag-1 autocorrelation **0.63** (JKV) and **0.73** (Treasury).", size=13.5)
    d.take(s, "Persistent noise can look like moving loadings, so the test must hold its 5% size before any rejection means a break.", 5.65)


def slide_literature(d):
    s = d.new("Literature", "Where this work sits",
              "Su and Wang (2017) JoE 198(1) 84–101; Su and Wang (2020) ET 36(6); Breitung and Eickmeier (2011) JoE 163(1); "
              "Chen, Dolado and Gonzalo (2014) JoE 180(1); Han and Inoue (2015) ET 31(5); Breitung and Tenhofen (2011) JASA 106(495); "
              "Kreiss (1992); Bühlmann (1997) Bernoulli 3(2); Shao (2010) JASA 105(489); Kiefer and Vogelsang (2005) ET 21(6); "
              "Shao and Zhang (2010) JASA 105(491); Litterman and Scheinkman (1991) JFI; Diebold and Li (2006) JoE; Duffee (2011) RFS 24(9); "
              "Jungbacker, Koopman and van der Wel (2014) JAE 29(1); Bauer and Hamilton (2018) RFS 31(2).")
    cols = [
        ("Testing for changing loadings", [
            "**Su & Wang (2017, JoE):** kernel-local vs fixed PCA loadings; smooth and abrupt change. Our base test.",
            "**Su & Wang (2020, ET):** regression form of the same idea.",
            "**Breitung & Eickmeier (2011); Chen, Dolado & Gonzalo (2014); Han & Inoue (2015):** break tests at a date; little power against smooth change."]),
        ("Handling serial correlation", [
            "**Breitung & Tenhofen (2011, JASA):** GLS for factor models by AR quasi-differencing. Our filter.",
            "**Kreiss (1992); Bühlmann (1997):** sieve-AR bootstrap with a data-chosen order. Our calibration.",
            "**Shao (2010)** dependent wild bootstrap; **Kiefer & Vogelsang (2005)** fixed-b; **Shao & Zhang (2010)** self-normalisation: checked or set aside."]),
        ("Yield-curve factors", [
            "**Litterman & Scheinkman (1991):** level, slope, curvature.",
            "**Diebold & Li (2006):** dynamic Nelson–Siegel loadings.",
            "**Duffee (2011, RFS):** a hidden fourth factor.",
            "**Jungbacker, Koopman & van der Wel (2014):** the JKV data.",
            "**Bauer & Hamilton (2018, RFS):** persistence distorts size in bond tests."]),
    ]
    for k, (lab, items) in enumerate(cols):
        x = LM + k * 4.07
        d.card(s, x, 1.55, 3.86, 3.95, label=lab, body=items, size=12.5)
    d.take(s, "Gap: Su–Wang’s local-vs-fixed test has no version that stays valid when errors are serially correlated, the normal case for yield residuals.", 5.7)


def slide_diagnosis(d):
    s = d.new("The original problem", "What we tested, and why it rejects",
              "Su–Wang (2017) feasible J with Epanechnikov kernel, boundary kernel, rule-of-thumb h0 = (2.35/sqrt 12) T^(-1/5) N^(-1/10); "
              "null p-value from the Section 4.6 Gaussian bootstrap, independent over months. Size: results/serial/ar_bootstrap_study_summary.csv "
              "(paper_iid): JKV 3.5 / 95 / 100%, Treasury 3.5 / 62.5 / 100% for IID / AR(0.3) / AR(0.6). Su–Wang DGP 1 with AR errors: "
              "results/serial/suwang_dgp_replication.csv. MATLAB check: results/serial/matlab_equivalence.csv.")
    d.image(s, ASSET / "eq_J.png", LM, 1.55, h=.5)
    d.image(s, ASSET / "eq_mds.png", LM + 7.7, 1.6, h=.32)
    d.text(s, "B̂ and V̂ assume unpredictable errors.", LM + 7.7, 1.98, 4.2, .3, 13, MUTED)
    w = 3.86
    d.card(s, LM, 2.5, w, 2.95, label="What we did", size=13.5,
           body="Ran Su–Wang’s full-sample J test on yields with 3 and 4 factors: kernel-local PCA loadings vs fixed ones, p-value from the paper’s Gaussian bootstrap, which draws errors independently month by month.")
    d.card(s, LM + 4.07, 2.5, w, 2.95, label="Why it rejects", big="95 / 100%", size=13.5,
           body="False rejections (JKV) with AR(0.3) / AR(0.6) noise and no change. Persistent noise makes local loadings drift; the independent-draw bootstrap never produces that drift.")
    d.card(s, LM + 8.14, 2.5, w, 2.95, label="Relation to the paper", size=13.5,
           body="Same statistic and bootstrap; our code matches the authors’ MATLAB to 12 digits. The theory assumes no serial correlation, and none of the paper’s 10 designs has it. Adding AR(0.3) to its own DGP 1: size 2% → 88%.")
    d.take(s, "So a rejection on yields is not yet evidence of a loading break: the test is used outside the conditions the paper proves it for.", 5.7)


def slide_method(d):
    s = d.new("New method", "Sieve-AR GLS-J: filter the errors, then compare",
              "Implementation: code/serial_robust.py, gls_j_test(p='aic', hmult=2). (1) PCA factors; one AR order p in 1..6 by pooled AIC, "
              "fixed in the bootstrap; quasi-difference yields and factors (Breitung–Tenhofen 2011). (2) Local loading by kernel-weighted LS on "
              "filtered data, h = 2 h0; full-sample loading by OLS. (3) Wild bootstrap: one Rademacher sign per month shared across maturities, "
              "errors rebuilt by the AR recursion, full re-estimation; B = 199 in simulations, 999 on data.")
    d.card(s, LM, 1.45, CW, 1.15, label="The idea", fill=PALE, size=14,
           body="Su–Wang’s comparison is valid when noise is unpredictable. So strip the predictable part out of each maturity’s noise with an AR filter, compare local and fixed loadings on the filtered data, and judge the gap with a bootstrap that puts the persistence back.")
    w = 3.86
    specs = [("1 · Filter", "Fit an AR(p) to each maturity’s residual, one order p chosen by AIC; quasi-difference yields and factors.", "eq_ar.png"),
             ("2 · Compare", "Kernel-local vs full-sample loadings on the filtered data, as in Su–Wang (bandwidth 2h₀, fixed in advance).", "eq_M.png"),
             ("3 · Calibrate", "Flip the sign of each month’s filtered residuals at random, rebuild noise through the fitted AR, refit, recompute. p = share of draws above the data.", "eq_boot.png")]
    for k, (lab, body, eq) in enumerate(specs):
        x = LM + k * 4.07
        d.card(s, x, 2.75, w, 2.4, label=lab, body=body, size=13)
        d.image(s, ASSET / eq, x + .25, 4.45, w=w - .5, h=.55)
    d.card(s, LM, 5.3, 5.9, 1.1, label="Kept from Su–Wang", size=13.5, body="The null λᵢ(t) = λᵢ, the local-vs-fixed comparison, the kernel, and the 3- and 4-factor tests.")
    d.card(s, LM + 6.1, 5.3, 5.9, 1.1, label="New", size=13.5, body="Noise is whitened first, the AR order comes from the data, and the bootstrap carries the dynamics.")


def slide_bandwidth(d):
    s = d.new("Bandwidth", "Tuning h first, with the number of factors fixed",
              "Advisor feedback: if Su–Wang residuals stay strongly serially correlated, either h is too large or there are too few factors; "
              "with the rank fixed at 3 or 4, tune h before testing. Real data: results/serial/bandwidth_real_grid.csv (rank 3; JKV 1970–2009, "
              "CMT 1981–2026). Simulation: bandwidth_original_test_summary.csv (200 panels, T = 240, B = 199). New-test row: AR(1)-filtered "
              "GLS-J at 0.5, 1, 2 h0 (250 panels; simulation_all_runs_summary.csv, gls_h05 / gls_M_wild / gls_h2); the sieve version picks order 1 here. "
              "The two power columns use different alternatives; the like-for-like comparison is the next slide.")
    d.text(s, "With r fixed at 3, h = c·h₀ around Su–Wang’s rule h₀. Narrower h lowers residual autocorrelation, but the original test then over-rejects more; the new test holds size at every h (we fix h = 2h₀).",
           LM, 1.42, CW, .6, 14, MUTED)
    d.text(s, "REAL DATA · MEDIAN LAG-1 AUTOCORRELATION OF RESIDUALS", LM, 2.08, CW, .3, 11.5, TEAL, bold=True)
    d.table(s, [["Loadings", "Fixed", "Local, c = 2", "Local, c = 1", "Local, c = 0.5", "Local, c = 0.25"],
                ["JKV", "0.63", "0.54", "0.45", "0.36", "0.22"],
                ["Treasury", "0.73", "0.69", "0.62", "0.52", "0.36"]], LM, 2.38, CW,
            [2.6] + [1.88] * 5, size=13, row_h=.34)
    d.text(s, "SIMULATION · EACH CELL = SIZE % / POWER %", LM, 3.55, CW, .3, 11.5, TEAL, bold=True)
    d.table(s, [["Test · true noise", "JKV c = 0.5", "JKV c = 1", "JKV c = 2", "Treas. c = 0.5", "Treas. c = 1", "Treas. c = 2"],
                ["Original · independent", "3.5 / 51", "3.5 / 46.5", "2.5 / 40.5", "2.5 / 54.5", "0.5 / 36.5", "0 / 26.5"],
                ["Original · AR(0.3)", "RED:98.5 / 100", "RED:92 / 99.5", "RED:62.5 / 93", "RED:89.5 / 98.5", "RED:60 / 88.5", "RED:28.5 / 65"],
                ["New GLS-J · AR(0.6)", "2.8 / 17.6", "2.4 / 19.2", "2.4 / 20.8", "4.0 / 30.4", "1.6 / 34.0", "1.2 / 44.4"]],
            LM, 3.85, CW, [2.82] + [1.53] * 6, size=13, row_h=.36, new_cols=())
    d.text(s, "Size: loadings constant, want ≈ 5. Power, original test: a 4th factor appears mid-sample at half strength; new test: loadings shift by half the calibrated scale. Red: size far above 5%, so the power next to it is mostly false alarms.",
           LM, 5.4, CW, .6, 12, MUTED)


def slide_sizepower(d):
    s = d.new("Size and power", "The new test keeps size and gains power",
              "All cells: T = 240, 5% level, B = 199; same calibration and the same change in every column (half the calibrated scale, "
              "loadings shift from mid-sample). Original and + AR bootstrap: 200 panels (results/serial/ar_bootstrap_study_summary.csv; "
              "paper_iid, ar1_global). New: sieve-AR GLS-J, AIC order, h = 2h0, 250 panels (simulation_all_runs_summary.csv, gls_aic_h2). "
              "Heterogeneous AR 0.2–0.7: size 100/97 original, 3.5/3.5 AR bootstrap, 1.6/3.2 new; new-test power 28.0/47.2.")
    d.text(s, "Simulations calibrated to each yield panel. **Each cell = size % / power %**: size wants ≈ 5, power wants high.", LM, 1.42, CW, .4, 14, MUTED)
    d.table(s, [["True noise", "Original · JKV", "Original · Treasury", "+ AR boot · JKV", "+ AR boot · Treasury", "New GLS-J · JKV", "New GLS-J · Treasury"],
                ["Independent", "3.5 / 44", "3.5 / 72.5", "3.5 / 39", "3.5 / 68", "2.4 / 49.6", "1.2 / 76.8"],
                ["AR(0.3)", "RED:95 / 99.5", "RED:62.5 / 97", "3.0 / 18", "4.5 / 35", "1.6 / 26.4", "1.2 / 55.2"],
                ["AR(0.6)", "RED:100 / 100", "RED:100 / 100", "1.0 / 7.5", "1.5 / 23", "2.4 / 20.8", "2.0 / 44.4"]],
            LM, 1.95, CW, [1.86] + [1.69] * 6, size=15, row_h=.62, new_cols=(5, 6))
    d.text(s, "**Size**: loadings constant. **Power**: loadings shift mid-sample by half the calibrated scale. Red: size far above 5%; the power next to it is mostly false alarms. **Original**: Su–Wang J, bootstrap noise independent over months. **+ AR boot**: same J, bootstrap noise follows AR(1).",
           LM, 4.6, CW, .8, 12.5, MUTED)
    d.take(s, "The AR bootstrap fixes size but loses power; the new test keeps size under every AR design and detects more changes.", 5.65)


def slide_next(d, page_question=True):
    s = d.new("Limits and next steps", "One open limit, a first real-data read, and the plan",
              "Limit: results/serial/final_method_size_power.csv (null_volslope_ar03/ar06: after T/2 the noise SD multiplier rises linearly "
              "from 1 at the short end to 2 at the long end, loadings fixed). Quick checks (100 panels): T-growing AR cap changes nothing; "
              "two-half weighted PCA raises size to 21–84%. Real data: results/serial/empirical_frozen_pmax6.csv (JKV, licensed panel) and "
              "empirical_treasury8_public.csv (rerun through Aug 2026). Not pre-registered.")
    d.card(s, LM, 1.5, 3.9, 3.95, label="Remaining limit", size=13, body=[
        "If noise volatility rises unevenly across maturities (short ×1, long ×2), size is 14–15% (JKV) and 8–10% (Treasury).",
        "Two quick fixes failed: a T-growing AR order changes nothing; two-half weighted PCA is worse (up to 84%).",
        "In 1990–2009 the residual SD ratio, 2nd vs 1st half, is 1.0–1.9 (JKV) and 1.05–1.5 (Treasury)."])
    d.box(s, LM + 4.08, 1.5, 4.25, 3.95)
    d.text(s, "REAL DATA · BOOTSTRAP p-VALUES", LM + 4.3, 1.7, 3.9, .3, 11.5, TEAL, bold=True)
    d.table(s, [["Sample", "r = 3", "r = 4"], ["JKV 1990–2009", "0.026", "0.196"], ["Treasury 1990–2009", "0.005", "0.350"],
                ["Treasury 1990–2026", "0.003", "0.108"], ["JKV 1970–89", "0.007", "0.001"]],
            LM + 4.3, 2.05, 3.85, [2.05, .9, .9], size=13, row_h=.4)
    d.text(s, "Exploratory, B = 999. 1970–89 moves to ≈ 0.05 if the AR order may reach 12.", LM + 4.3, 4.2, 3.85, .7, 12, MUTED)
    d.card(s, LM + 8.5, 1.5, 3.5, 3.95, label="Next steps", fill=PALE, size=13, body=[
        "1. Lock the specification: samples, r = 3 then 4, AIC order rule, h = 2h₀, B = 999.",
        "2. Date the break: track where the local-vs-fixed gap builds up over t.",
        "3. Theory: bootstrap validity with fixed N, T → ∞."])
    d.take(s, "Question for you: can we assume maturity-specific noise volatility is stable within each test window, or should we split windows at known regime changes?", 5.65, h=.75)


# ====================================================================== main deck
# ====================================================================== weeks 13–14: BT-GLS J (shared by the main and weekly decks)
SRC14 = "Full write-up (Chinese): time-varying-treasury-factors/wk14/BT_GLS_SUWANG_FINAL_ZH.md. "


def slide_bt_check(d):
    s = d.new("Weeks 13–14 · Breitung–Tenhofen check", "BT equations checked against the working paper",
              SRC14 + "Section 2. Source used: Breitung and Tenhofen, 'GLS estimation of dynamic factor models', Bonn working paper (c. 2008); "
              "Breitung–Eickmeier Bundesbank DP 05/2009 confirms the loading step. JASA 2011 full text not accessible.")
    d.image(s, ASSET / "eq_BTload.png", LM, 1.62, h=.4)
    d.image(s, ASSET / "eq_BTfac.png", LM + 6.3, 1.5, h=.62)
    d.card(s, LM, 2.3, 3.86, 3.15, label="Loading step", size=13.5, body=[
        "Quasi-differenced OLS on PC factors (BT eq. 14).",
        "Matches our sieve-AR step exactly."])
    d.card(s, LM + 4.07, 2.3, 3.86, 3.15, label="Factor step", size=13.5, body=[
        "BT eq. 18/21: cross-section WLS with weight 1/ω̂ᵢ², ω̂ᵢ² = total residual variance; serial correlation ignored.",
        "Week 13 used innovation variances and removed the AR part: a variant, not BT."])
    d.card(s, LM + 8.14, 2.3, 3.86, 3.15, label="What we did", fill=PALE, size=13.5, body=[
        "Final method uses BT eq. 18/21 (bt_wp).",
        "Week-13 variant and full two-way GLS kept as checks: bt_wp ≈ bt_ar within MC error; full GLS kills Treasury power (0% vs 52%)."])
    d.take(s, "Still open: the JASA version is unverified; results do not depend on it, since both factor steps give the same size and power.", 5.7)


def slide_bt_method(d):
    s = d.new("Final method", "BT-GLS J: a centred GLS version of Su–Wang",
              SRC14 + "Section 3. Code: code/serial_robust.py::bt_gls_j_test (default = final method). Bandwidth h = 2 × Su–Wang rule; "
              "AR order by pooled AIC, p ≤ 6; B = 199 (simulation) / 499 (data).")
    d.image(s, ASSET / "eq_JBT.png", LM, 1.55, h=1.2)
    steps = [("1 · BT two-step GLS", "Standardise each maturity; PC start; AR(p) per maturity; quasi-differenced loadings; WLS factors (1/ω̂ᵢ²)."),
             ("2 · Statistic", "Local-minus-fixed fit is linear in GLS residuals. Dropping the diagonal centres it (Su–Wang’s B̂); the denominator is the plug-in variance (Su–Wang’s V̂)."),
             ("3 · Wild sieve bootstrap", "Rademacher signs shared across maturities; AR recursion; the bootstrap sample is demeaned and standardised like the data, then steps 1–2 are redone.")]
    for k, (a, b) in enumerate(steps):
        d.card(s, LM + k * 4.07, 2.95, 3.86, 2.5, label=a, size=13, body=b)
    d.take(s, "Robust to cross-maturity correlation and time-varying innovation variance by construction; one-sided, reject for large J.", 5.7)


def slide_bt_bootfix(d):
    s = d.new("Diagnosis", "Week-13 power loss was a bootstrap bug",
              SRC14 + "Section 4.1; wk14/results/diag_quantiles.csv (JKV, 24–40 reps per row, B = 99, no early stopping).")
    d.table(s, [["Case (JKV)", "Bootstrap", "Mean J (data)", "Mean J*", "95% of J*", "Reject %"],
                ["No change, AR(0.3)", "Week 13", "−0.48", "RED:+0.27", "1.96", "0"],
                ["Shift + vol ×1.5", "Week 13", "1.92", "RED:+0.31", "2.07", "30"],
                ["No change, AR(0.3)", "Fixed", "−0.31", "−0.47", "1.01", "8"],
                ["Shift + vol ×1.5", "Fixed", "1.95", "−0.53", "0.98", "67"]],
            LM, 1.55, 7.4, [2.0, 1.1, 1.15, 1.0, 1.05, 1.1], size=12.5, row_h=.5)
    d.card(s, LM + 7.6, 1.55, 4.4, 3.9, label="Why", size=13, body=[
        "Real data are demeaned and standardised; week-12/13 bootstrap samples were not.",
        "A persistent e* has a non-zero sample mean; the fixed fit has no intercept, so J* gains an O(√(Nh)) positive term: about +0.75 SD.",
        "Every earlier bootstrap test was therefore conservative (size 0.4–3%)."])
    d.take(s, "Fix: repeat the full preprocessing in each bootstrap draw. JKV shift + volatility power: 38% (wk13) → 69%.", 5.7)


def slide_bt_size(d):
    s = d.new("Size", "Size after the fix: 18 of 28 null cells within 2–7.5%",
              "figures/12_bt_size.png; results/serial/bt_gls_wk14_rejections.csv. 200 panels per final cell, T = 240, B = 199. "
              "Worst-case nominal-1% size: 3.5% JKV, 5.5% Treasury.")
    d.image(s, FIG / "12_bt_size.png", LM, 1.4, w=8.3)
    d.card(s, LM + 8.5, 1.45, 3.5, 4.0, label="Reading", size=12.5, body=[
        "Fixed: JKV uneven volatility change 14–15% → 5–8.5%.",
        "Still high: ARMA(1,1) 14.5 / 8.5, measurement noise 16.5 / 11, JKV rank-4 IID 13.5, Treasury uneven volatility 14.5–15.5.",
        "Older tests looked better only because their bootstrap was conservative."])
    d.take(s, "Rule for the data: p < 0.01 is a robust rejection; 0.01–0.05 is only suggestive.", 5.7)


def slide_bt_power(d):
    s = d.new("Power", "Power rises 10–30 points at every strength",
              "figures/13_bt_power.png; size-adjusted power in results/serial/bt_gls_wk14_size_adjusted_power.csv (same seeds, null = matching no-change design).")
    d.image(s, FIG / "13_bt_power.png", LM, 1.4, w=CW)
    d.take(s, "Most of the raw gain is calibration: size-adjusted power is close to week 13 (JKV half-strength 36% vs 36%).", 5.95, h=.6)


def slide_bt_loo(d):
    s = d.new("Treasury, N = 8", "Leave-one-out factors fix the N = 8 volatility case",
              SRC14 + "Sections 4.2 and 5.3; wk14/results/loo_summary.csv (100 panels per cell).")
    d.table(s, [["Treasury8 design (% rejected at 5%)", "Final", "Leave-one-out"],
                ["No change, AR(0.6)", "4.0", "1.0"],
                ["Uneven volatility (×1 → ×2), AR(0.3)", "RED:14.5", "0.0"],
                ["Uneven volatility, AR(0.6)", "RED:15.5", "0.0"],
                ["Loading shift 0.5, AR(0.6)", "63.0", "43.0"],
                ["Loading shift 0.75, AR(0.6)", "85.5", "69.0"],
                ["Shift + volatility ×1.5", "93.0", "78.0"]], LM, 1.55, 7.2, [4.4, 1.4, 1.4], size=13, row_h=.48)
    d.card(s, LM + 7.4, 1.55, 4.6, 3.9, label="Why it works", size=13, body=[
        "F̂ₜ contains maturity i’s own noise with weight about 1/N. If that maturity’s variance changes over time, the term does not cancel between local and fixed fits.",
        "Using F̂⁽⁻ⁱ⁾ (factors estimated without maturity i) removes it, at a cost of 15–20 points of power."])
    d.take(s, "Main method for N = 17; for N = 8 we report the leave-one-out version as the robustness check.", 5.7)


def slide_bt_theory(d):
    s = d.new("Theory sketch", "Why N(0,1) needs Nh → ∞, and why we bootstrap",
              SRC14 + "Section 5 (proposition and proof sketch; two steps missing).")
    d.card(s, LM, 1.5, 5.9, 3.95, label="Argument", size=13, body=[
        "Infeasible statistic: numerator is a degenerate U-statistic, a martingale-difference sum; martingale CLT as in Su–Wang (de Jong 1987).",
        "Feasible: three error terms. AR coefficients need N/(T²h) → 0; factor estimation error (incl. own-noise term) is 1/√(Nh) relative to the SD.",
        "Missing: conditional-variance step for quasi-differenced W, and a uniform bound on F̂ − HF under kernel sums."])
    d.card(s, LM + 6.1, 1.5, 5.9, 3.95, label="Implications", fill=PALE, size=13, body=[
        "Our panels have Nh ≈ 3–6, so N(0,1) over-rejects (10–19% in hard cells).",
        "The wild bootstrap redoes the factor step, so it copies these terms at fixed N; its consistency is supported by simulation only.",
        "The preprocessing bug is the same order, √(Nh): the theory predicts the 0.75 SD shift."])
    d.take(s, "We would write this as a proposition with proof sketch, not a theorem, until the two steps are closed.", 5.7)


def slide_bt_empirical(d):
    s = d.new("Real data · final", "Cross-regime rejection, none within 1990–2009",
              "figures/14_bt_empirical.png; results/serial/empirical_bt_wk14.csv (B = 499, standardised data, h = 2h0). "
              "Leave-one-out Treasury: time-varying-treasury-factors/wk14/results/empirical14.md Table G. Not pre-registered.")
    d.image(s, FIG / "14_bt_empirical.png", LM, 1.4, w=8.1)
    d.card(s, LM + 8.3, 1.45, 3.7, 4.0, label="Reading", size=12.5, body=[
        "p < 0.01 for r = 3 in 1970–2009, 1982–2007 and 2010–2026, for every lag rule and panel.",
        "1990–2009: JKV p = 0.13; Treasury 0.032 (leave-one-out 0.056). No robust evidence.",
        "Week 13’s ‘1970–2009 not rejected’ came from the bootstrap bug: withdrawn."])
    d.take(s, "Loading instability is a cross-regime fact; within the Great Moderation the data do not reject three stable factors.", 5.7)


def main_deck():
    d = Deck(32)
    # 1 title
    s = d.new("", "", "Main storyline deck. Sources: figures/ and results/; reproducible with python code/run.py figures and the notebook.")
    d.box(s, 0, 0, W, H, NAVY, 0)
    d.text(s, "TREASURY YIELD-CURVE FACTOR STABILITY · RESEARCH UPDATE", LM, 1.6, CW, .4, 13, "9FD8CF", bold=True)
    d.text(s, "Are Treasury yield loadings time-varying?", LM, 2.1, CW, .8, 34, PAPER, bold=True, font=SERIF)
    d.text(s, "From the Su–Wang benchmark to a test that stays valid with persistent errors", LM, 3.05, CW, .6, 20, "D8DEE8", font=SERIF, italic=True)
    d.text(s, ["Benchmark under independent errors  →  why yields break it  →  bandwidth, AR bootstraps, identification",
               "→  Su–Wang audit  →  sieve-AR GLS-J  →  BT-GLS J (final)  →  size, power, theory, real data  →  open questions"], LM, 4.3, CW, 1.0, 15, "D8DEE8")
    d.text(s, "Working draft, updated 1 December 2026 (weeks 13–14). All numbers are simulation or exploratory results unless stated.", LM, 6.3, CW, .4, 12, "AEB8C8")

    # 2 answer first
    s = d.new("Summary", "The answer so far, in four lines",
              "Each line is backed by a later slide: benchmark (6–8), the problem (10–14), sieve-AR GLS-J (16–21), final BT-GLS J (22–29).")
    rows = [("1", "Under independent errors the Su–Wang test works on yields:", "5% size 3.8%, power 100% for a strong fourth factor."),
            ("2", "Yield residuals are persistent (lag-1 ≈ 0.6–0.7), and then it fails:", "AR(0.3) noise with no change is rejected 62–95% of the time, in Su–Wang’s own DGP too."),
            ("3", "Final test, BT-GLS J (Breitung–Tenhofen GLS + centred Su–Wang statistic + corrected bootstrap):", "size 2–7.5% in 18 of 28 null cells; power up 10–30 points."),
            ("4", "Real data:", "three stable factors robustly rejected (p < 0.01) across the Volcker years and after 2010; not robustly within 1990–2009.")]
    for k, (n, a, b) in enumerate(rows):
        y = 1.6 + k * 1.0
        d.box(s, LM, y, .55, .55, TEAL, .5)
        d.text(s, n, LM, y, .55, .55, 18, PAPER, bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        d.text(s, [a, b], LM + .8, y - .03, CW - .8, .9, 15.5, INK)
    d.take(s, "Open: size 8.5–16.5% under ARMA or measurement-error noise, and two proof steps of the theory.", 5.7)

    slide_setting(d)
    slide_literature(d)

    # 5 Su-Wang test
    s = d.new("The base test", "Su–Wang (2017): compare local and fixed loadings",
              "Equations from Su and Wang (2017), Section 4. Implementation: code/sw_test.py (equation-based, checked against the authors' MATLAB; "
              "see results/serial/matlab_equivalence.csv). Bandwidth rule h0 = (2.35/sqrt 12) T^(-1/5) N^(-1/10).")
    d.image(s, ASSET / "eq_model.png", LM, 1.6, h=.36)
    d.image(s, ASSET / "eq_J.png", LM, 2.2, h=.5)
    w = 3.86
    d.card(s, LM, 3.0, w, 2.35, label="Local fit", size=13.5, body="At each month t, PCA on kernel-weighted covariance of nearby months (Epanechnikov kernel, boundary-corrected, h = rule of thumb).")
    d.card(s, LM + 4.07, 3.0, w, 2.35, label="Fixed fit", size=13.5, body="One PCA on the whole sample. M̂ is the mean squared gap between the two common components; B̂ and V̂ centre and scale it.")
    d.card(s, LM + 8.14, 3.0, w, 2.35, label="p-value", size=13.5, body="Paper’s bootstrap (Section 4.6): fixed common component plus Gaussian errors with the residual covariance, drawn independently month by month.")
    d.take(s, "Why this test: it targets smooth and abrupt loading change without assuming a shape for λᵢ(t).", 5.7)

    # 6 benchmark design
    s = d.new("Benchmark · design", "Calibrated fake curves with a known answer",
              "figures/02_simulation_design.png. JKV calibration (calibration/model_jkv.npz): Nelson–Siegel loadings, AR(1) factors; "
              "fourth factor from the Svensson fit. T = 480, N = 17. Seeds: tune for exploring, final used once.")
    d.image(s, FIG / "02_simulation_design.png", LM, 1.5, w=8.0)
    d.card(s, LM + 8.25, 1.5, 3.75, 3.95, label="Design", size=13.5, body=[
        "No change: three Nelson–Siegel factors, fixed loadings, independent errors.",
        "Change: a fourth (Svensson) factor switches on at month 160, 240 or 320; full or half strength.",
        "Size = rejections with no change; power = rejections with the change."])
    d.take(s, "This alternative tests whether three factors stay adequate; a fixed-rank loading shift is tested separately later.", 5.7)

    # 7 benchmark results
    s = d.new("Benchmark · result", "With independent errors, size is fine and power is high",
              "results/final_tables.md Table G (500 final-seed panels) and Table C (300 tune panels). figures/03 and 04.")
    d.image(s, FIG / "03_fullsample_size_power.png", LM, 1.5, w=6.3)
    d.image(s, FIG / "04_bandwidth.png", LM + 6.5, 1.5, w=5.5)
    d.table(s, [["Full-sample test", "1%", "5%", "10%"], ["Size, no change", "1.2", "3.8", "7.6"],
                ["Power, full strength, τ = 160/240/320", "100 / 100 / 99.8", "100 / 100 / 100", "100 / 100 / 100"],
                ["Power, half strength, τ = 160/240/320", "76.6 / 80.2 / 68.4", "91.6 / 91.4 / 82.4", "95.8 / 94.2 / 89.0"]],
            LM, 3.95, CW, [3.9, 2.7, 2.7, 2.7], size=13, row_h=.38)
    d.take(s, "Narrower bandwidth trades a little size for power; the paper’s rule (c = 1) is acceptable and slightly conservative.", 5.7)

    # 8 dating
    s = d.new("Benchmark · dating", "Detecting a change is not dating it",
              "results/final_tables.md Tables B and G; figures/06_dating.png. Scan: month-by-month windows, first rejection = date. "
              "Gated split: full-sample test first, then least-squares split (Bai 1997; Baltagi, Kao and Wang 2017).")
    d.image(s, FIG / "06_dating.png", LM, 1.5, w=7.6)
    d.card(s, LM + 7.85, 1.5, 4.15, 3.95, label="What we learned", size=13.5, body=[
        "Sequential scan: procedure size 7–13% at nominal 1%; strong breaks dated about 20 months late.",
        "Test, then split: size = the test’s size; strong middle/late breaks within ±24 months in 80–87% of panels.",
        "Dating is only as good as the first-stage test, so the rest of the work fixes the test."])
    d.take(s, "Dating is secondary: it needs a valid first-stage test, which persistent errors take away.", 5.7)

    # 9 original empirical
    s = d.new("First real-data result", "The original test rejects constant loadings",
              "paper/working_draft.tex Table 'Full-sample tests of constant loadings' (B = 9,999, rule-of-thumb h).")
    d.table(s, [["Panel", "d = 3", "d = 4", "d = 5"],
                ["JKV 1970–2009 (N = 17, T = 480): Ĵ / 99% crit.", "91.0 / 24.7", "65.1 / 86.8", "79.3 / 92.1"],
                ["   p-value", "≤ 0.0001", "0.342", "0.247"],
                ["Treasury 1981–2026 (N = 8, T = 540): Ĵ / 99% crit.", "108.8 / 6.9", "92.2 / 19.9", "117.1 / 99.8"],
                ["   p-value", "≤ 0.0001", "≤ 0.0001", "0.0012"]], LM, 1.6, CW, [5.4, 2.2, 2.2, 2.2], size=14, row_h=.5)
    d.card(s, LM, 4.3, CW, 1.15, label="But", fill=PALE, size=14,
           body="These p-values come from a bootstrap that draws errors independently over months. Before reading them as loading change, we need to know what the test does when the errors are persistent.")
    d.take(s, "Strong rejections, but only as reliable as the independent-error assumption behind the bootstrap.", 5.7)

    # 10 persistence
    s = d.new("The problem · data", "Real residuals are strongly persistent",
              "results/serial/residual_acf_summary.csv (standardised PCA; JKV 1970–2009, CMT 1981–2026). All maturities have positive lag-1 autocorrelation.")
    d.table(s, [["Panel", "Fixed loadings, r = 3", "Local fit, r = 3", "Fixed loadings, r = 4", "Local fit, r = 4"],
                ["JKV 17, 1970–2009", "0.63", "0.45", "0.49", "0.33"],
                ["Treasury CMT 8, 1981–2026", "0.73", "0.62", "0.55", "0.47"]], LM, 1.6, CW, [3.6, 2.1, 2.1, 2.1, 2.1], size=14, row_h=.5)
    d.card(s, LM, 3.35, 5.9, 2.1, label="What it means", size=13.5,
           body="Month-to-month noise in each maturity is predictable from last month. A run of high noise looks like a temporary new level of that maturity, which the local fit can absorb as a loading change.")
    d.card(s, LM + 6.1, 3.35, 5.9, 2.1, label="What the bootstrap assumes", size=13.5,
           body="Errors are independent across months (Assumption A.7(i), martingale difference). Its null distribution has no such runs, so the observed gap looks extreme.")
    d.take(s, "The question becomes: how badly does persistence alone mislead the test?", 5.7)

    # 11 stress test
    s = d.new("The problem · simulation", "Persistence alone makes the original test reject",
              "results/final_tables.md Table H (gated split at 5%, 200 tune panels, τ = 240); figures/05_serial_dependence.png.")
    d.image(s, FIG / "05_serial_dependence.png", LM, 1.5, w=8.0)
    d.card(s, LM + 8.25, 1.5, 3.75, 3.95, label="Reading", size=13.5, big="100%", body=[
        "No-change panels rejected once the error AR coefficient is 0.3 or more.",
        "AR(1) bootstrap on global residuals: size fine, power collapses. On local residuals: power back, size 7.5–24.5%."])
    d.take(s, "Neither first AR(1) bootstrap is acceptable, so we went back to the design of the test.", 5.7)

    # 12 AR bootstraps
    s = d.new("Fix attempt 1", "AR-aware bootstraps fix size but lose power",
              "results/serial/ar_bootstrap_study_summary.csv: T = 240, 200 panels, B = 199; power = half-strength loading shift.")
    d.table(s, [["Method", "Independent · JKV", "Independent · Treas.", "AR(0.3) · JKV", "AR(0.3) · Treas.", "AR(0.6) · JKV", "AR(0.6) · Treas."],
                ["Original", "3.5 / 44", "3.5 / 72.5", "RED:95 / 99.5", "RED:62.5 / 97", "RED:100 / 100", "RED:100 / 100"],
                ["AR(1) bootstrap, global residual", "3.5 / 39", "3.5 / 68", "3.0 / 18", "4.5 / 35", "1.0 / 7.5", "1.5 / 23"],
                ["AR(1) bootstrap, local residual", "RED:11 / –", "6.0 / –", "RED:11 / –", "9.0 / –", "RED:14.5 / –", "RED:16 / –"]],
            LM, 1.6, CW, [3.0] + [1.5] * 6, size=13, row_h=.55)
    d.text(s, "Each cell = size % / power %. Red: size well above 5%. Local-residual power was not run on the loading-shift design.", LM, 3.9, CW, .4, 12, MUTED)
    d.card(s, LM, 4.3, CW, 1.25, label="Why", size=13.5,
           body="The AR coefficient is estimated from residuals that still contain any loading change, so under the alternative the bootstrap noise becomes too persistent and swallows the signal.")
    d.take(s, "We need a test whose statistic, not only its bootstrap, accounts for persistence.", 5.7)

    slide_bandwidth(d)  # 13

    # 14 identification
    s = d.new("Identification limit", "Some error changes look exactly like a new factor",
              "results/serial/shape_test_key_results.csv (500 panels unless noted). The shape test assumes the first 120 months are stable and asks "
              "whether a fourth Nelson–Siegel-type curvature appears later.")
    d.image(s, ASSET / "eq_ident.png", LM, 1.6, h=.3)
    d.card(s, LM, 2.2, 5.9, 3.25, label="Consequence", size=13.5, body=[
        "If the error covariance may change arbitrarily, “a fourth common factor appears” and “the errors gain a common component” are observationally equivalent.",
        "Any test must therefore assume something about how the noise can change."])
    d.box(s, LM + 6.1, 2.2, 5.9, 3.25)
    d.text(s, "A CONDITIONAL SHAPE TEST (REJECTION %)", LM + 6.3, 2.4, 5.5, .3, 11.5, TEAL, bold=True)
    d.table(s, [["Case", "JKV", "Treasury"], ["No change, AR(0.3)", "4.0", "5.4"], ["No change, AR(0.6)", "4.8", "5.6"],
                ["Half-strength 4th factor, AR(0.3)", "90.4", "72.6"], ["Noise ×1.5 after month 120, no change", "RED:99", "RED:99"]],
            LM + 6.3, 2.75, 5.5, [3.3, 1.1, 1.1], size=13, row_h=.45)
    d.take(s, "This is why the new test assumes noise volatility changes, if any, in the same proportion across maturities.", 5.7)

    # 15 Su-Wang audit
    s = d.new("Back to Su–Wang", "The failure is in the method, not in our code",
              "results/serial/matlab_equivalence.csv (Octave run of the authors' test_common_component.m on the same matrices); "
              "results/serial/suwang_dgp_replication.csv (N = T = 100, R = 2, 200 panels, B = 199); figures/08_suwang_dgp_serial.png.")
    d.card(s, LM, 1.5, 4.7, 3.95, label="Implementation check", size=13, body=[
        "SM1 and SM2 equal the authors’ MATLAB to 12 significant digits on JKV and on Su–Wang DGP 1.",
        "Finding: the paper’s B̂ and V̂ depend on the sign convention of local eigenvectors (Ĵ = 60.9 vs 71.3 on the same JKV matrix). Procrustes alignment recommended."])
    d.image(s, FIG / "08_suwang_dgp_serial.png", LM + 4.9, 1.5, w=7.1)
    d.take(s, "In Su–Wang’s own design, AR(0.3) errors raise size from 2% to 88%: the over-rejection is the method, not our data or code.", 5.7)

    slide_method(d)  # 16
    slide_sizepower(d)  # 17

    # 18 robust size
    s = d.new("Robustness of size", "Size holds across 16 error designs, with one exception",
              "figures/09_sieve_gls_size.png; results/serial/final_method_size_power.csv and simulation_all_runs_summary.csv (gls_aic_h2), "
              "250 panels each; Monte Carlo 95% band around 5% is about 2.3–7.7%.")
    d.image(s, FIG / "09_sieve_gls_size.png", LM, 1.45, h=4.1)
    d.card(s, LM + 7.2, 1.5, 4.8, 3.95, label="Reading", size=13, body=[
        "Holds: AR(0.3–0.9), AR by maturity, AR(2), ARMA(1,1), persistent + measurement noise, cross-maturity correlation (constant or switching on), volatility ×1.5 at every maturity, rank 4.",
        "Fails: volatility rising unevenly across maturities (8–15%), the identification limit of slide 14.",
        "JKV rank 4 with IID errors: 10.4% (weak fourth factor)."])
    d.take(s, "27 of 32 null cells between 0.8% and 7.6%.", 5.7)

    # 19 power and choices
    s = d.new("Power and design choices", "Why AIC, why h = 2h₀, and how power grows",
              "figures/10_sieve_gls_power.png; ablations in results/serial/simulation_all_runs_summary.csv (same seeds): gls_M_wild (AR(1), h0), "
              "gls_sieve (BIC), gls_aic_h2 (final), gls_h2, swqd_J_r, dwb_J_l12.")
    d.image(s, FIG / "10_sieve_gls_power.png", LM + .5, 1.4, w=11.0)
    d.table(s, [["Variant (JKV / Treasury, %)", "ARMA(1,1) size", "Meas. noise size", "AR(0.6) power, half"],
                ["Fixed AR(1) filter", "RED:73.6 / 47.6", "RED:100 / 98", "19.2 / 34.0"],
                ["Sieve, BIC order", "RED:13.2 / 16.8", "RED:55.6 / 34.4", "19.2 / 33.6"],
                ["Sieve, AIC order, h = 2h₀ (final)", "4.0 / 3.6", "7.6 / 4.8", "20.8 / 44.4"]],
            LM, 5.0, CW, [4.2, 2.6, 2.6, 2.6], size=12.5, row_h=.32)


    # 20 open limit
    s = d.new("Open limit", "The open case: uneven volatility change",
              "final_method_size_power.csv (null_volslope_ar03/06); quick checks in simulation_all_runs_summary.csv run quick8 "
              "(gls_aicT_h2, gls_split_h2; 100 panels). SD ratios: fixed three-factor residuals, 1990–2009.")
    d.table(s, [["No-change design (size %)", "JKV", "Treasury"], ["Volatility ×1.5 at all maturities, AR(0.3)", "2.0", "2.8"],
                ["Volatility ×1 (short) → ×2 (long), AR(0.3)", "RED:14.4", "RED:8.4"], ["Volatility ×1 (short) → ×2 (long), AR(0.6)", "RED:15.2", "RED:10.4"],
                ["Same, AR(0.6), T-growing AR order (pmax = 14)", "RED:16", "RED:9"], ["Same, AR(0.6), two-half weighted PCA", "RED:57", "RED:21"]],
            LM, 1.6, 7.3, [4.9, 1.2, 1.2], size=13, row_h=.48)
    d.card(s, LM + 7.5, 1.6, 4.5, 3.85, label="Interpretation", size=13, body=[
        "Uneven volatility change rotates the PCA factor space, which the statistic reads as a loading change.",
        "Real 1990–2009 residual SD ratio (2nd / 1st half): 1.03–1.92 JKV, 1.05–1.48 Treasury, the same order as the simulated case.",
        "So r = 3 rejections cannot be attributed to loadings alone."])
    d.take(s, "Week 14 update: the corrected bootstrap fixes this for N = 17; leave-one-out factors fix it for N = 8 (slides 25 and 27).", 5.7)

    # 21 empirical
    s = d.new("Real data · first read (week 12)", "First read: r = 3 rejected, r = 4 not, in 1990–2009",
              "figures/11_empirical_pvalues.png; JKV: results/serial/empirical_frozen_pmax6.csv / pmax12.csv (licensed panel). Treasury: "
              "results/serial/empirical_treasury8_public.csv (committed H.15 file through Aug 2026; the exploratory run also had a partial Sep 2026 row). "
              "B = 999, AIC order, h = 2h0. Not pre-registered.")
    d.image(s, FIG / "11_empirical_pvalues.png", LM, 1.45, w=7.3)
    d.card(s, LM + 7.5, 1.5, 4.5, 3.95, label="Reading", size=13, body=[
        "1990–2009: r = 3 rejected (0.026 JKV, 0.005 Treasury); r = 4 not (0.196, 0.350). Part of the three-factor “loading change” may be a missing fourth factor (Duffee 2011).",
        "1970–89 is sensitive to the AR order cap (p ≈ 0.05 at pmax = 12).",
        "2010–2026 rejects at both ranks but sits on the zero lower bound: the open-limit case, not interpreted."])
    d.take(s, "Superseded by slide 29: with the corrected bootstrap, 1990–2009 is no longer a robust rejection.", 5.7)

    slide_bt_check(d)  # 22
    slide_bt_method(d)  # 23
    slide_bt_bootfix(d)  # 24
    slide_bt_size(d)  # 25
    slide_bt_power(d)  # 26
    slide_bt_loo(d)  # 27
    slide_bt_theory(d)  # 28
    slide_bt_empirical(d)  # 29

    # 22 contributions
    s = d.new("Contribution", "What is new in this work",
              "Comparisons: results/serial/*.csv; earlier candidates: AR bootstraps (slide 12), bandwidth (13), shape test (14).")
    items = [("1", "BT-GLS J: a Su–Wang-type test that holds size with persistent errors", "Same null and local-vs-fixed comparison; BT GLS, centred and standardised statistic, bootstrap that repeats preprocessing."),
             ("2", "Robust to error-covariance change", "Cross-maturity correlation, proportional and (for N = 17) uneven volatility change: size 3.5–8.5%; leave-one-out factors for N = 8."),
             ("3", "A theory sketch that explains the small-sample behaviour", "J → N(0,1) needs Nh → ∞; our Nh ≈ 3–6 explains why N(0,1) over-rejects."),
             ("4", "Informative negative results", "Dependent wild bootstrap on original J (size 12–50%); two-way GLS factors (no power at N = 8)."),
             ("5", "Implementation audit of Su–Wang", "MATLAB equivalence, sign-convention dependence of B̂ and V̂, failure in the paper’s own DGP.")]
    for k, (n, a, b) in enumerate(items):
        y = 1.5 + k * .82
        d.box(s, LM, y, .5, .5, TEAL, .5)
        d.text(s, n, LM, y, .5, .5, 16, PAPER, bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        d.text(s, [f"**{a}**", b], LM + .75, y - .04, CW - .75, .8, 14, INK)

    # 23 limits & next
    s = d.new("Limits and plan", "What we cannot claim yet, and the next four steps",
              "Limits are listed in notebook/research_notebook.ipynb, Section 15, and wk14/BT_GLS_SUWANG_FINAL_ZH.md Section 8.")
    d.card(s, LM, 1.5, 5.9, 3.95, label="Not yet", size=13.5, body=[
        "Theory: two proof steps missing; bootstrap consistency only by simulation.",
        "Size 8.5–16.5% under ARMA or measurement-error noise; JKV r = 4 IID 13.5%.",
        "Treasury (N = 8) uneven volatility 15% unless leave-one-out is used.",
        "JASA version of Breitung–Tenhofen not yet checked.",
        "Empirical results not pre-registered."])
    d.card(s, LM + 6.1, 1.5, 5.9, 3.95, label="Next", fill=PALE, size=13.5, body=[
        "1. Check the JASA version of BT §2–3 through the library.",
        "2. Close the two proof steps; write the proposition into the paper draft.",
        "3. Compare with Mikkelsen–Hillebrand–Urga (2019) on the same designs.",
        "4. Date the cross-regime breaks with the time profile of the statistic."])
    d.take(s, "Question for you: is a proposition with proof sketch enough for the paper, or should we close the theory before writing?", 5.7, h=.75)

    # 24 reproducibility
    s = d.new("Appendix", "Where everything is",
              "Repository layout. The notebook is the main working record; the paper is an AI-written draft.")
    d.table(s, [["Item", "Location"],
                ["Main working record (figures, tables, conclusions)", "notebook/research_notebook.ipynb"],
                ["Original Su–Wang test and week-9 benchmark", "code/sw_test.py, code/simulation.py, code/dating.py"],
                ["Final BT-GLS J test (bt_gls_j_test), sieve-AR GLS-J, DGPs", "code/serial_robust.py"],
                ["Figures 01–14", "python code/run.py figures  →  figures/"],
                ["Frozen week-9 tables / new result tables", "results/final_tables.md  ·  results/serial/"],
                ["Week-14 tables (BT-GLS J size, power, empirics)", "results/serial_robust_tables.md Table T; results/serial/*wk14*.csv"],
                ["Paper draft", "paper/working_draft.pdf"]], LM, 1.6, CW, [6.0, 6.0], size=13.5, row_h=.48)
    d.save(Path(__file__).resolve().parent / "Research_Update_Full_Storyline.pptx")


# ====================================================================== weekly deck (current seven-page update, unchanged storyline)
def weekly_deck():
    d = Deck(7)
    slide_setting(d)
    slide_literature(d)
    slide_diagnosis(d)
    slide_method(d)
    slide_bandwidth(d)
    slide_sizepower(d)
    slide_next(d)
    d.save(Path(__file__).resolve().parent / "Weekly_Quick_Take_2026-11-25.pptx")


# ====================================================================== weekly mentor report, 1 December 2026 (weeks 13–14)
def weekly_deck_1201():
    d = Deck(11)
    s = d.new("", "", "Weekly report for 1 December 2026, covering weeks 13–14. Full write-up (Chinese): time-varying-treasury-factors/wk14/BT_GLS_SUWANG_FINAL_ZH.md.")
    d.box(s, 0, 0, W, H, NAVY, 0)
    d.text(s, "WEEKLY REPORT · 1 DECEMBER 2026 · WEEKS 13–14", LM, 1.6, CW, .4, 13, "9FD8CF", bold=True)
    d.text(s, "BT-GLS J: the final serial-correlation-robust Su–Wang test", LM, 2.1, CW, 1.4, 34, PAPER, bold=True, font=SERIF)
    d.text(s, "Breitung–Tenhofen check  →  final method  →  bootstrap fix  →  size and power  →  N = 8  →  theory  →  real data", LM, 3.75, CW, .6, 16, "D8DEE8")
    d.text(s, "All numbers are simulation results (200 panels per cell) or exploratory real-data results.", LM, 6.3, CW, .4, 12, "AEB8C8")

    s = d.new("Summary", "Four things changed since 25 November",
              "Details on the following slides; full write-up wk14/BT_GLS_SUWANG_FINAL_ZH.md Section 0.")
    rows = [("1", "BT check:", "loading step matches; our week-13 factor step was a variant. Final method uses BT eq. 18/21."),
            ("2", "Bootstrap bug found and fixed:", "bootstrap samples were not demeaned/standardised, making every earlier test conservative."),
            ("3", "After the fix:", "size 2–7.5% in 18 of 28 null cells; power up 10–30 points; leave-one-out factors handle Treasury (N = 8)."),
            ("4", "Real data:", "robust rejection (p < 0.01) across the Volcker years and after 2010; no robust evidence within 1990–2009.")]
    for k, (n, a, b) in enumerate(rows):
        y = 1.6 + k * 1.0
        d.box(s, LM, y, .55, .55, TEAL, .5)
        d.text(s, n, LM, y, .55, .55, 18, PAPER, bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        d.text(s, [a, b], LM + .8, y - .03, CW - .8, .9, 15.5, INK)
    d.take(s, "Withdrawn: week 13’s claim that 1970–2009 is no longer rejected (it came from the bootstrap bug).", 5.7)

    slide_bt_check(d)
    slide_bt_method(d)
    slide_bt_bootfix(d)
    slide_bt_size(d)
    slide_bt_power(d)
    slide_bt_loo(d)
    slide_bt_theory(d)
    slide_bt_empirical(d)

    s = d.new("Next and questions", "Plan for next week, and two questions for you",
              "Open items: wk14/BT_GLS_SUWANG_FINAL_ZH.md Section 8.")
    d.card(s, LM, 1.5, 5.9, 3.95, label="Next", size=13.5, body=[
        "1. Check the JASA version of Breitung–Tenhofen §2–3 (library access).",
        "2. Close the two missing proof steps.",
        "3. Compare with Mikkelsen–Hillebrand–Urga (2019) on the same designs.",
        "4. Lock the empirical specification and run once with B = 999."])
    d.card(s, LM + 6.1, 1.5, 5.9, 3.95, label="Questions", fill=PALE, size=13.5, body=[
        "Is a proposition with proof sketch enough for the paper, or should the theory be closed first?",
        "Size is still 8.5–16.5% under ARMA or measurement-error noise. Accept as a stated limit with the p < 0.01 rule, or try a longer sieve / pre-whitening?"])
    d.take(s, "Everything is reproducible from code/serial_robust.py and the notebooks in both repositories.", 5.7)
    d.save(Path(__file__).resolve().parent / "Weekly_Report_2026-12-01.pptx")


if __name__ == "__main__":
    main_deck()
    weekly_deck()
    weekly_deck_1201()
