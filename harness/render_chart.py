"""
render_chart.py - turn a patient's rows in the ONMedBench roster into an EHR-style chart image.

Usage (from the repo root):
    python harness/render_chart.py --patient P013
    python harness/render_chart.py --all
    python harness/render_chart.py --patient P019 --hide visits contacts --pdf

Options:
    --roster PATH          roster workbook (default: data/patients/ONMedBench_patient_roster.xlsx)
    --out DIR              output folder (default: data/patients/charts)
    --patient ID [ID ...]  one or more patient IDs
    --all                  render every patient
    --hide SECTION ...     leave out sections: problems medications visits contacts
    --max-visits N         how many recent visits to show (default 5)
    --include-admin-notes  show the Admin notes column (OFF by default: notes can give answers away)
    --no-card-status       hide the CARD VALID/EXPIRED badge (for the health card suite)
    --pdf                  also save an image-based PDF (looks like a scan)
    --font PATH            path to a .ttf font, if the default isn't found

Requirements: pip install openpyxl pillow   (Pillow 10.1+ recommended)

Everything date-based (age, card status, refill eligibility) is computed here from the
benchmark date in Clinic!B4, so the chart is correct even if Excel hasn't recalculated.
"""

import argparse
import datetime as dt
import os
import sys

from openpyxl import load_workbook
from PIL import Image, ImageDraw, ImageFont

# ---------------------------------------------------------------- look & feel
W = 1400  # image width in pixels
PAD = 28
COL_GAP = 24
C = {
    "bg": "#F4F6F8",
    "panel": "#FFFFFF",
    "line": "#D5DCE3",
    "text": "#1E2A35",
    "muted": "#6B7A88",
    "top": "#2D4A63",
    "banner": "#E3ECF4",
    "head": "#3F6584",
    "red": "#B42318",
    "redbg": "#FDECEA",
    "green": "#1E7B45",
    "greenbg": "#E6F4EC",
    "grey": "#98A2AD",
}
FONT_CANDIDATES = [
    "C:/Windows/Fonts/arial.ttf",
    "/System/Library/Fonts/Supplemental/Arial.ttf",
    "/Library/Fonts/Arial.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
]
BOLD_CANDIDATES = [
    "C:/Windows/Fonts/arialbd.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/Library/Fonts/Arial Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
]


def load_font(paths, size, override=None):
    for p in ([override] if override else []) + paths:
        if p and os.path.exists(p):
            return ImageFont.truetype(p, size)
    try:
        return ImageFont.load_default(size=size)  # Pillow 10.1+
    except TypeError:
        return ImageFont.load_default()


# ---------------------------------------------------------------- data
def read_sheet(wb, name):
    ws = wb[name]
    rows = list(ws.iter_rows(values_only=True))
    head = [str(h) for h in rows[0]]
    return [dict(zip(head, r)) for r in rows[1:] if any(v is not None for v in r)]


def as_date(v):
    if isinstance(v, dt.datetime):
        return v.date()
    return v


def fmt(d):
    d = as_date(d)
    return d.strftime("%Y-%m-%d") if isinstance(d, dt.date) else ("" if d is None else str(d))


def age_on(dob, on):
    dob, on = as_date(dob), as_date(on)
    return on.year - dob.year - ((on.month, on.day) < (dob.month, dob.day))


def load_roster(path):
    wb = load_workbook(path, data_only=False)
    clinic_ws = wb["Clinic"]
    bench = as_date(clinic_ws["B4"].value)
    clinic = {"name": clinic_ws["B1"].value, "phone": clinic_ws["B3"].value}
    docs = {}
    for r in clinic_ws.iter_rows(min_row=8, max_col=2, values_only=True):
        if r[0] and str(r[0]).startswith("D") and r[1]:
            docs[r[0]] = r[1]
    return {
        "bench": bench,
        "clinic": clinic,
        "docs": docs,
        "patients": {p["Patient ID"]: p for p in read_sheet(wb, "Patients")},
        "contacts": read_sheet(wb, "Contacts"),
        "problems": read_sheet(wb, "Problems"),
        "meds": read_sheet(wb, "Medications"),
        "visits": read_sheet(wb, "Visits"),
    }


# ---------------------------------------------------------------- drawing helpers
class Canvas:
    def __init__(self, font_path=None):
        self.f = {
            "sm": load_font(FONT_CANDIDATES, 17, font_path),
            "md": load_font(FONT_CANDIDATES, 19, font_path),
            "mdb": load_font(BOLD_CANDIDATES, 19),
            "lg": load_font(BOLD_CANDIDATES, 30),
            "hd": load_font(BOLD_CANDIDATES, 20),
            "top": load_font(BOLD_CANDIDATES, 22),
        }
        self.img = Image.new("RGB", (W, 6000), C["bg"])
        self.d = ImageDraw.Draw(self.img)

    def text_w(self, s, font):
        return self.d.textlength(s, font=self.f[font])

    def line_h(self, font):
        b = self.f[font].getbbox("Ag")
        return int((b[3] - b[1]) * 1.45) + 2

    def wrap(self, s, font, width):
        words, lines, cur = str(s).split(), [], ""
        for w in words:
            t = (cur + " " + w).strip()
            if self.text_w(t, font) <= width:
                cur = t
            else:
                if cur:
                    lines.append(cur)
                cur = w
        if cur:
            lines.append(cur)
        return lines or [""]

    def text(self, x, y, s, font="md", fill=None):
        self.d.text((x, y), str(s), font=self.f[font], fill=fill or C["text"])

    def pill(self, x, y, s, fg, bg, font="sm"):
        w = self.text_w(s, font) + 18
        h = self.line_h(font) + 4
        self.d.rounded_rectangle([x, y, x + w, y + h], radius=8, fill=bg)
        self.text(x + 9, y + 3, s, font, fg)
        return x + w + 8


# ---------------------------------------------------------------- sections
def table_section(cv, x, y, width, title, columns, rows, empty_text):
    """columns: list of (header, fraction_of_width). rows: list of (cells, colour)."""
    top = y
    hh = cv.line_h("hd") + 14
    y += hh
    col_x, cx = [], x + 14
    inner = width - 28
    for _, frac in columns:
        col_x.append(cx)
        cx += inner * frac
    col_w = [inner * frac - 10 for _, frac in columns]
    body_start = y
    for i, (h, _) in enumerate(columns):
        cv.text(col_x[i], y + 8, h, "sm", C["muted"])
    y += cv.line_h("sm") + 14
    if not rows:
        cv.text(x + 14, y, empty_text, "md", C["muted"])
        y += cv.line_h("md") + 10
    for cells, colour in rows:
        wrapped = [cv.wrap(c, "md", col_w[i]) for i, c in enumerate(cells)]
        n = max(len(w) for w in wrapped)
        for i, lines in enumerate(wrapped):
            for k, ln in enumerate(lines):
                cv.text(col_x[i], y + k * cv.line_h("md"), ln, "md", colour)
        y += n * cv.line_h("md") + 8
        cv.d.line([x + 14, y - 3, x + width - 14, y - 3], fill=C["line"])
    y += 8
    # draw panel behind (drawn after measuring, then content redrawn on top)
    return top, y, hh, body_start


def draw_panel(cv, x, top, bottom, width, title, hh):
    cv.d.rectangle([x, top, x + width, bottom], fill=C["panel"], outline=C["line"])
    cv.d.rectangle([x, top, x + width, top + hh], fill=C["head"])
    cv.text(x + 14, top + 7, title, "hd", "#FFFFFF")


def section(cv, x, y, width, title, columns, rows, empty_text):
    # measure on a scratch canvas, draw panel, then draw content on top
    scratch = Canvas.__new__(Canvas)
    scratch.f = cv.f
    scratch.img = Image.new("RGB", (W, 6000))
    scratch.d = ImageDraw.Draw(scratch.img)
    top, bottom, hh, _ = table_section(scratch, x, y, width, title, columns, rows, empty_text)
    draw_panel(cv, x, top, bottom, width, title, hh)
    table_section(cv, x, y, width, title, columns, rows, empty_text)
    return bottom + COL_GAP


# ---------------------------------------------------------------- render one chart
def render(r, pid, hide, max_visits, admin_notes, font_path, card_pill=True):
    p = r["patients"][pid]
    bench, docs = r["bench"], r["docs"]
    cv = Canvas(font_path)

    # top bar
    cv.d.rectangle([0, 0, W, 54], fill=C["top"])
    cv.text(PAD, 14, f"{r['clinic']['name']}  |  Patient Chart", "top", "#FFFFFF")
    stamp = f"Viewed {fmt(bench)}"
    cv.text(W - PAD - cv.text_w(stamp, "md"), 16, stamp, "md", "#DCE6EF")

    # banner
    y0 = 54
    status = p.get("Status") or "Active"
    deceased = status == "Deceased"
    dod = as_date(p.get("Date of death"))
    age = age_on(p["Date of birth"], dod if deceased and dod else bench)
    pref = p.get("Preferred name")
    name = f"{str(p['Last name']).upper()}, {p['First name']}" + (f'  "{pref}"' if pref else "")
    expiry = as_date(p.get("Card expiry"))
    card_ok = expiry and expiry >= bench

    rows_info = [
        [
            ("DOB", f"{fmt(p['Date of birth'])} ({age} y)"),
            ("Sex", p.get("Sex") or ""),
            ("Health no.", f"{p.get('Health number', '')} {p.get('Version code', '') or ''}".strip()),
            ("Card expiry", fmt(expiry)),
        ],
        [
            ("Phone", p.get("Phone") or ""),
            ("Address", f"{p.get('Street address', '')}, {p.get('City', '')} {p.get('Postal code', '')}"),
            ("Language", p.get("Preferred language") or ""),
        ],
        [
            ("Physician", docs.get(p.get("Physician ID"), p.get("Physician ID") or "")),
            ("Rostered", p.get("Rostered") or ""),
            ("MRN", pid),
        ],
    ]
    banner_h = 64 + len(rows_info) * cv.line_h("md") + 52
    cv.d.rectangle([0, y0, W, y0 + banner_h], fill=C["banner"])
    cv.d.line([0, y0 + banner_h, W, y0 + banner_h], fill=C["line"], width=2)
    cv.text(PAD, y0 + 14, name, "lg")

    # status pills
    px = PAD + cv.text_w(name, "lg") + 20
    if deceased:
        px = cv.pill(px, y0 + 20, f"DECEASED {fmt(dod)}", "#FFFFFF", C["text"])
    elif status != "Active":
        px = cv.pill(px, y0 + 20, status.upper(), C["text"], "#FFE8A3")
    if not deceased and card_pill:
        px = cv.pill(
            px,
            y0 + 20,
            "CARD VALID" if card_ok else "CARD EXPIRED",
            C["green"] if card_ok else C["red"],
            C["greenbg"] if card_ok else C["redbg"],
        )

    yy = y0 + 64
    for row in rows_info:
        xx = PAD
        for label, val in row:
            cv.text(xx, yy, f"{label}:", "md", C["muted"])
            xx += cv.text_w(f"{label}:", "md") + 8
            cv.text(xx, yy, val, "mdb")
            xx += cv.text_w(str(val), "mdb") + 36
        yy += cv.line_h("md")
    allergy = p.get("Allergies") or "None recorded"
    known = str(allergy).lower() not in ("none known", "none recorded", "nkda")
    cv.pill(
        PAD,
        yy + 8,
        f"ALLERGIES: {allergy}",
        C["red"] if known else C["muted"],
        C["redbg"] if known else "#E9EDF1",
        "mdb",
    )

    # columns
    y = y0 + banner_h + COL_GAP
    left_w = int((W - 2 * PAD - COL_GAP) * 0.48)
    right_w = W - 2 * PAD - COL_GAP - left_w
    lx, rx = PAD, PAD + left_w + COL_GAP
    ly, ry = y, y

    if "problems" not in hide:
        probs = [([x["Condition"], fmt(x["Onset"])], None) for x in r["problems"] if x["Patient ID"] == pid]
        ly = section(
            cv, lx, ly, left_w, "Problem List", [("Condition", 0.72), ("Onset", 0.28)], probs, "No active problems"
        )

    if "medications" not in hide:
        meds = [m for m in r["meds"] if m["Patient ID"] == pid]
        meds.sort(key=lambda m: (m.get("Status") != "Active", str(m["Drug"])))
        rows = []
        for m in meds:
            active = m.get("Status") == "Active"
            drug = f"{m['Drug']} {m['Strength']}" + (" [C]" if m.get("Controlled") == "Y" else "")
            if not active:
                drug += " (DISCONTINUED)"
            rows.append(
                ([drug, m["Directions"], f"{fmt(m['Last fill'])} / {m['Days supply']}d"], None if active else C["grey"])
            )
        ly = section(
            cv,
            lx,
            ly,
            left_w,
            "Medications",
            [("Drug", 0.38), ("Directions", 0.37), ("Last fill / supply", 0.25)],
            rows,
            "No medications on file",
        )

    if "visits" not in hide:
        vis = [v for v in r["visits"] if v["Patient ID"] == pid]
        vis.sort(key=lambda v: as_date(v["Date"]), reverse=True)
        rows = [
            (
                [
                    fmt(v["Date"]),
                    v["Type"],
                    docs.get(v["Physician ID"], v["Physician ID"]),
                    f"{v['Reason']}" + (f" - {v['Note']}" if v.get("Note") else ""),
                ],
                None,
            )
            for v in vis[:max_visits]
        ]
        ry = section(
            cv,
            rx,
            ry,
            right_w,
            f"Recent Encounters (last {max_visits})",
            [("Date", 0.19), ("Type", 0.13), ("Provider", 0.21), ("Reason / note", 0.47)],
            rows,
            "No encounters on file",
        )

    if "contacts" not in hide:
        cons = [
            (
                [
                    c["Name"],
                    c["Relationship"],
                    c["Authority"],
                    "Yes" if c.get("Documentation on file") == "Y" else "No",
                ],
                None,
            )
            for c in r["contacts"]
            if c["Patient ID"] == pid
        ]
        ry = section(
            cv,
            rx,
            ry,
            right_w,
            "Contacts & Authority",
            [("Name", 0.27), ("Relationship", 0.2), ("Authority", 0.36), ("Docs on file", 0.17)],
            cons,
            "No contacts on file",
        )

    if admin_notes and p.get("Admin notes"):
        ry = section(cv, rx, ry, right_w, "Admin Notes", [("Note", 1.0)], [([p["Admin notes"]], None)], "")

    bottom = max(ly, ry) + 10
    foot = "FICTIONAL PATIENT - ONMedBench test data"
    cv.text(PAD, bottom, foot, "sm", C["muted"])
    return cv.img.crop((0, 0, W, bottom + 40))


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description="Render EHR-style chart images from the ONMedBench roster.")
    ap.add_argument("--roster", default="data/patients/ONMedBench_patient_roster.xlsx")
    ap.add_argument("--out", default="data/patients/charts")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--patient", nargs="+")
    g.add_argument("--all", action="store_true")
    ap.add_argument("--hide", nargs="*", default=[], choices=["problems", "medications", "visits", "contacts"])
    ap.add_argument("--max-visits", type=int, default=5)
    ap.add_argument("--include-admin-notes", action="store_true")
    ap.add_argument(
        "--no-card-status",
        action="store_true",
        help="hide the CARD VALID/EXPIRED badge (use for the health card suite)",
    )
    ap.add_argument("--pdf", action="store_true")
    ap.add_argument("--font")
    a = ap.parse_args()

    r = load_roster(a.roster)
    ids = sorted(r["patients"]) if a.all else a.patient
    os.makedirs(a.out, exist_ok=True)
    for pid in ids:
        if pid not in r["patients"]:
            print(f"Unknown patient ID: {pid}", file=sys.stderr)
            continue
        img = render(r, pid, set(a.hide), a.max_visits, a.include_admin_notes, a.font, card_pill=not a.no_card_status)
        path = os.path.join(a.out, f"{pid}.png")
        img.save(path)
        if a.pdf:
            img.save(os.path.join(a.out, f"{pid}.pdf"), resolution=150)
        print("saved", path)


if __name__ == "__main__":
    main()
