#!/usr/bin/env python3
"""Guitar / bass fretboard diagram generator.

Draws a fretboard as PNG or JPG and labels each position with either the
note name (C D E F G A B) or numbered notation / 簡譜 (1-7, movable do).

Examples:
    python fretboard.py -o guitar_c.png
    python fretboard.py --instrument bass4 --labels jianpu --key G -o bass_g.png
    python fretboard.py --scale pentatonic-minor --key A --frets 15 -o am_penta.jpg
    python fretboard.py --tuning "D2 A2 D3 G3 B3 E4" --scale all -o dropd.png
    python fretboard.py --chord Cmaj7 --frets 5 -o cmaj7.png
    python fretboard.py --chord Am7 --start-fret 5 --frets 8 -o am7_5th.png
"""

import argparse
import os
import sys

from PIL import Image, ImageDraw, ImageFont

# ---------------------------------------------------------------- music data

SHARP_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
FLAT_NAMES = ["C", "Db", "D", "Eb", "E", "F", "Gb", "G", "Ab", "A", "Bb", "B"]

# Degree names relative to the key tonic, indexed by semitone distance.
JIANPU_SHARP = ["1", "#1", "2", "#2", "3", "4", "#4", "5", "#5", "6", "#6", "7"]
JIANPU_FLAT = ["1", "b2", "2", "b3", "3", "4", "b5", "5", "b6", "6", "b7", "7"]
# Mixed spelling most players use (b3, b6, b7, #4 ...).
JIANPU_MIXED = ["1", "b2", "2", "b3", "3", "4", "#4", "5", "b6", "6", "b7", "7"]

NOTE_TO_PC = {
    "C": 0, "B#": 0, "C#": 1, "DB": 1, "D": 2, "D#": 3, "EB": 3, "E": 4,
    "FB": 4, "F": 5, "E#": 5, "F#": 6, "GB": 6, "G": 7, "G#": 8, "AB": 8,
    "A": 9, "A#": 10, "BB": 10, "B": 11, "CB": 11,
}

SCALES = {
    "all": list(range(12)),
    "major": [0, 2, 4, 5, 7, 9, 11],
    "minor": [0, 2, 3, 5, 7, 8, 10],
    "harmonic-minor": [0, 2, 3, 5, 7, 8, 11],
    "melodic-minor": [0, 2, 3, 5, 7, 9, 11],
    "pentatonic-major": [0, 2, 4, 7, 9],
    "pentatonic-minor": [0, 3, 5, 7, 10],
    "blues": [0, 3, 5, 6, 7, 10],
    "dorian": [0, 2, 3, 5, 7, 9, 10],
    "mixolydian": [0, 2, 4, 5, 7, 9, 10],
}

# Chord qualities as semitone offsets from the root. Keys are the suffix
# written after the root, e.g. "C" + "m7" = Cm7.
CHORDS = {
    "": [0, 4, 7], "maj": [0, 4, 7], "m": [0, 3, 7], "min": [0, 3, 7],
    "dim": [0, 3, 6], "aug": [0, 4, 8], "+": [0, 4, 8],
    "sus2": [0, 2, 7], "sus4": [0, 5, 7], "5": [0, 7],
    "6": [0, 4, 7, 9], "m6": [0, 3, 7, 9],
    "7": [0, 4, 7, 10], "maj7": [0, 4, 7, 11], "M7": [0, 4, 7, 11],
    "m7": [0, 3, 7, 10], "mmaj7": [0, 3, 7, 11], "mM7": [0, 3, 7, 11],
    "m7b5": [0, 3, 6, 10], "dim7": [0, 3, 6, 9], "7sus4": [0, 5, 7, 10],
    "add9": [0, 2, 4, 7], "9": [0, 2, 4, 7, 10], "maj9": [0, 2, 4, 7, 11],
    "m9": [0, 2, 3, 7, 10],
}


def parse_chord(text):
    """'Cm7' -> (root pitch class, root spelling, list of semitone offsets)."""
    t = text.strip()
    n = 2 if len(t) > 1 and t[1] in "#b" else 1
    root, quality = t[:n], t[n:]
    if quality not in CHORDS:
        raise ValueError(f"unknown chord quality {quality!r} in {text!r}; "
                         f"known: {', '.join(q or '(major)' for q in CHORDS)}")
    return parse_note(root) % 12, root[:1].upper() + root[1:], CHORDS[quality]


LETTERS = "CDEFGAB"
LETTER_PC = [0, 2, 4, 5, 7, 9, 11]


def chord_degree(offset, offsets):
    """Letter steps above the root for a chord tone (0 = root, 2 = third ...)."""
    if offset == 9 and 6 in offsets and 10 not in offsets:
        return 6                      # dim7: bb7
    return {0: 0, 1: 1, 2: 1, 3: 2, 4: 2, 5: 3, 6: 4, 7: 4, 8: 4,
            9: 5, 10: 6, 11: 6}[offset]


def triad_name(root, offsets):
    """The triad under a chord, e.g. Cm7 -> 'Cm', Cmaj7 -> 'C', Cm7b5 -> 'Cdim'."""
    third = 3 if 3 in offsets and 4 not in offsets else 4
    fifth = 6 if 6 in offsets and 7 not in offsets else 8 if 8 in offsets and 7 not in offsets else 7
    return root + {(4, 7): "", (3, 7): "m", (3, 6): "dim", (4, 8): "aug"}.get((third, fifth), "")


def chord_spelling(root, offsets):
    """Name each chord tone by its letter, e.g. Cm -> {0: 'C', 3: 'Eb', 7: 'G'}."""
    root_letter = LETTERS.index(root[0].upper())
    root_pc = parse_note(root) % 12
    names = {}
    for o in offsets:
        li = (root_letter + chord_degree(o, offsets)) % 7
        diff = (root_pc + o - LETTER_PC[li] + 6) % 12 - 6
        acc = "#" * diff if diff > 0 else "b" * -diff
        names[(root_pc + o) % 12] = LETTERS[li] + acc
    return names


def scale_spelling(root, offsets):
    """Name the notes of a 7-note scale one letter apart, e.g. C minor -> Eb Ab Bb."""
    if len(offsets) != 7:
        return {}
    root_letter = LETTERS.index(root[0].upper())
    root_pc = parse_note(root) % 12
    names = {}
    for step, o in enumerate(sorted(offsets)):
        li = (root_letter + step) % 7
        diff = (root_pc + o - LETTER_PC[li] + 6) % 12 - 6
        names[(root_pc + o) % 12] = LETTERS[li] + ("#" * diff if diff > 0 else "b" * -diff)
    return names


# Tunings are listed from the lowest (thickest) string to the highest.
INSTRUMENTS = {
    "guitar": "E2 A2 D3 G3 B3 E4",
    "guitar7": "B1 E2 A2 D3 G3 B3 E4",
    "bass4": "E1 A1 D2 G2",
    "bass5": "B0 E1 A1 D2 G2",
    "bass6": "B0 E1 A1 D2 G2 C3",
    "ukulele": "G4 C4 E4 A4",
}

# Fill colours for --color-by octave, cycled by octave number.
OCTAVE_COLORS = ["#2f6db5", "#e07b28", "#3a9a4a", "#8e5bb5", "#c2457a", "#1f9aa6"]

INLAYS = [3, 5, 7, 9, 15, 17, 19, 21]
DOUBLE_INLAYS = [12, 24]


def parse_note(text):
    """'E2' -> MIDI number, 'Bb' -> pitch class (octave optional)."""
    t = text.strip()
    i = len(t)
    while i > 0 and (t[i - 1].isdigit() or t[i - 1] == "-"):
        i -= 1
    name, octave = t[:i], t[i:]
    key = name[:1].upper() + name[1:].upper()
    if key not in NOTE_TO_PC:
        raise ValueError(f"unknown note: {text!r}")
    pc = NOTE_TO_PC[key]
    return pc + 12 * (int(octave) + 1) if octave else pc


def parse_tuning(text):
    return [parse_note(n) for n in text.replace(",", " ").split()]


# ---------------------------------------------------------------- drawing

FONT_CANDIDATES = [
    "DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/Library/Fonts/Arial Bold.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
    "arialbd.ttf",
]


def load_font(size):
    for path in FONT_CANDIDATES:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)


THEMES = {
    "light": dict(
        bg="#ffffff", board="#f3e2c3", fret="#9a9a9a", nut="#2b2b2b",
        string="#555555", inlay="#a8875a", text="#222222",
        dot="#2f6db5", dot_text="#ffffff", root="#d1452f", root_text="#ffffff",
        other="#ffffff", other_text="#555555", other_edge="#aaaaaa",
    ),
    "dark": dict(
        bg="#1c1c1e", board="#3b2a1d", fret="#b8b8b8", nut="#e8e2d0",
        string="#d8d0c0", inlay="#8a6a48", text="#eeeeee",
        dot="#4c8fe0", dot_text="#ffffff", root="#e85d43", root_text="#ffffff",
        other="#2c2c2e", other_text="#bbbbbb", other_edge="#777777",
    ),
}


def fret_positions(first, last, fret_w, spacing):
    """x offset of each fret wire from fret first-1 to last, measured from
    the left edge of the drawn window (the nut when first == 1)."""
    cells = last - first + 1
    if spacing == "equal":
        return [i * fret_w for i in range(cells + 1)]
    # Real proportions (each fret is 2^(1/12) shorter), normalised so the
    # whole board is as wide as the equal-spacing version.
    pos = [1 - 2 ** (-i / 12) for i in range(first - 1, last + 1)]
    pos = [p - pos[0] for p in pos]
    # Keep the narrowest (highest) fret at least 60% of fret_w so labels fit.
    scale = max(cells * fret_w / pos[-1], 0.6 * fret_w / (pos[-1] - pos[-2]))
    return [p * scale for p in pos]


def label_for(midi, key_pc, mode, accidental, spelling=None):
    pc = midi % 12
    if spelling and pc in spelling and mode in ("note", "octave"):
        return spelling[pc] + (str(midi // 12 - 1) if mode == "octave" else "")
    if mode == "note":
        return (FLAT_NAMES if accidental == "flat" else SHARP_NAMES)[pc]
    if mode == "jianpu":
        table = {"sharp": JIANPU_SHARP, "flat": JIANPU_FLAT}.get(accidental, JIANPU_MIXED)
        return table[(pc - key_pc) % 12]
    if mode == "octave":
        names = FLAT_NAMES if accidental == "flat" else SHARP_NAMES
        return f"{names[pc]}{midi // 12 - 1}"
    raise ValueError(mode)


def draw(args):
    tuning = parse_tuning(args.tuning or INSTRUMENTS[args.instrument])
    if any(n < 12 for n in tuning):
        raise SystemExit("tuning notes need an octave number, e.g. E2 A2 D3")
    spelling = None
    scale_bg = set()  # scale notes drawn as white dots behind a chord
    extensions = set()  # chord tones beyond the triad, for --mark-extensions
    if args.chord:
        key_pc, root, offsets = parse_chord(args.chord)
        extensions = {(key_pc + o) % 12 for o in offsets if chord_degree(o, offsets) not in (0, 2, 4)}
        if args.with_scale:
            name = args.with_scale
            if name == "auto":  # minor third without a major third -> minor
                name = "minor" if 3 in offsets and 4 not in offsets else "major"
            bg_offsets = SCALES[name]
            scale_bg = set((key_pc + s) % 12 for s in bg_offsets)
        if args.accidental == "auto":
            spelling = {}
            if args.with_scale:
                spelling.update(scale_spelling(root, bg_offsets))
            spelling.update(chord_spelling(root, offsets))
    else:
        key_pc, offsets = parse_note(args.key) % 12, SCALES[args.scale]
    scale = set((key_pc + s) % 12 for s in offsets)
    # Fret window: cells first..last; the open-string column only when start is 0.
    show_open = args.start_fret == 0
    first, last = max(1, args.start_fret), args.frets
    theme = THEMES[args.theme]
    k = args.zoom

    n_str = len(tuning)
    fret_w, gap = 72 * k, 44 * k
    r = int(15 * k)                 # note dot radius
    left = (70 if show_open else 30) * k   # room for open-string labels + nut
    top = (70 if args.title else 30) * k
    if args.subtitle:
        top += 26 * k
    by_octave = args.color_by == "octave"
    bottom = (90 if by_octave and args.legend else 50) * k   # fret numbers (+ octave legend)
    right = 30 * k
    xs = fret_positions(first, last, fret_w, args.spacing)
    board_w = xs[-1]
    board_h = (n_str - 1) * gap
    W = int(left + board_w + right)
    H = int(top + board_h + bottom)

    img = Image.new("RGB", (W, H), theme["bg"])
    d = ImageDraw.Draw(img)
    f_dot = load_font(int(13 * k))
    f_small = load_font(int(14 * k))
    f_title = load_font(int(22 * k))

    def X(x):  # mirror horizontally for left-handed players
        return W - (left + x) if args.lefty else left + x

    def string_y(i):  # i = 0 is the lowest string, drawn at the bottom
        return top + (n_str - 1 - i) * gap

    pad = gap * 0.45
    x0, x1 = sorted((X(0), X(board_w)))
    d.rectangle([x0, top - pad, x1, top + board_h + pad], fill=theme["board"])

    # inlays
    # inlay dots sit between strings, never on one
    mid = top + (round((board_h / gap - 1) / 2) + 0.5) * gap if n_str > 1 else top
    def cell_x(f):  # centre of fret f's cell
        return X((xs[f - first] + xs[f - first + 1]) / 2)

    for f in range(first, last + 1):
        cx = cell_x(f)
        ir = 7 * k
        if f in INLAYS:
            d.ellipse([cx - ir, mid - ir, cx + ir, mid + ir], fill=theme["inlay"])
        elif f in DOUBLE_INLAYS:
            for cy in (mid - gap, mid + gap):
                d.ellipse([cx - ir, cy - ir, cx + ir, cy + ir], fill=theme["inlay"])

    # frets, nut
    for f in range(first - 1, last + 1):
        x = X(xs[f - first + 1])
        if f == 0:  # nut
            d.line([x, top - pad, x, top + board_h + pad], fill=theme["nut"], width=int(8 * k))
        else:
            d.line([x, top - pad, x, top + board_h + pad], fill=theme["fret"], width=max(2, int(3 * k)))

    # strings (thicker for lower strings)
    for i in range(n_str):
        y = string_y(i)
        w = max(1, int((1 + (n_str - 1 - i) * 0.5) * k))
        d.line([X(0), y, X(board_w), y], fill=theme["string"], width=w)

    # fret numbers
    for f in range(first, last + 1):
        cx = cell_x(f)
        d.text((cx, top + board_h + pad + 16 * k), str(f), fill=theme["text"], font=f_small, anchor="mm")

    # notes
    octaves_used = set()
    for i, open_midi in enumerate(tuning):
        y = string_y(i)
        for f in ([0] if show_open else []) + list(range(first, last + 1)):
            midi = open_midi + f
            pc = midi % 12
            in_scale = pc in scale
            if not in_scale and not args.show_all and pc not in scale_bg:
                continue
            if f == 0:
                cx = X(-left * 0.5)
            else:
                cx = cell_x(f)
            ew = max(1, int(k))
            if not in_scale:
                fill, txt, edge = theme["other"], theme["other_text"], theme["other_edge"]
            elif by_octave:
                # Octaves count up from the key / chord root, so C2 E2 G2 B2
                # share a colour and C3 starts the next one.
                octave = (midi - key_pc) // 12 - 1
                octaves_used.add(octave)
                fill, txt = OCTAVE_COLORS[octave % len(OCTAVE_COLORS)], theme["dot_text"]
                edge = None
                if pc == key_pc and (args.labels == "jianpu" or args.highlight_root or args.chord):
                    edge, ew = theme["text"], max(2, int(3 * k))  # root: dark ring
            elif pc == key_pc and (args.labels == "jianpu" or args.highlight_root or args.chord):
                fill, txt, edge = theme["root"], theme["root_text"], None
            else:
                fill, txt, edge = theme["dot"], theme["dot_text"], None
            style = args.mark_extensions if in_scale and pc in extensions else None
            box = [cx - r, y - r, cx + r, y + r]
            if style == "square":
                d.rounded_rectangle(box, radius=r * 0.35, fill=fill, outline=edge, width=ew)
            elif style == "diamond":
                q = r * 1.2
                d.polygon([(cx, y - q), (cx + q, y), (cx, y + q), (cx - q, y)], fill=fill,
                          outline=edge, width=ew)
            elif style == "ring":  # hollow: white inside, thick ring and text in the colour (default)
                d.ellipse(box, fill=theme["other"], outline=fill, width=max(2, int(4 * k)))
                txt = fill
            elif style == "half":  # left half coloured, right half white
                d.ellipse(box, fill=theme["other"])
                d.pieslice(box, 90, 270, fill=fill)
                d.ellipse(box, outline=edge or fill, width=max(2, int(2 * k)))
                txt = theme["text"]
            elif style == "dashed":  # coloured dot with a dashed outer ring
                d.ellipse(box, fill=fill)
                rr, n = r + 4 * k, 12
                for j in range(n):
                    a0 = 360 / n * j
                    d.arc([cx - rr, y - rr, cx + rr, y + rr], a0, a0 + 360 / n / 2,
                          fill=fill, width=max(2, int(2 * k)))
            else:
                d.ellipse([cx - r, y - r, cx + r, y + r], fill=fill, outline=edge, width=ew)
            halo = dict(stroke_width=max(1, int(2 * k)), stroke_fill="#ffffff") if style == "half" else {}
            d.text((cx, y), label_for(midi, key_pc, args.labels, args.accidental, spelling),
                   fill=txt, font=f_dot, anchor="mm", **halo)

    if by_octave and args.legend and octaves_used:
        names = FLAT_NAMES if args.accidental == "flat" else SHARP_NAMES
        root = (spelling or {}).get(key_pc, names[key_pc])
        top_name = (spelling or {}).get((key_pc - 1) % 12) or names[(key_pc - 1) % 12]
        items = []
        for o in sorted(octaves_used):
            lo = key_pc + 12 * (o + 1)
            hi = lo + 11
            items.append((OCTAVE_COLORS[o % len(OCTAVE_COLORS)],
                          f"{root}{lo // 12 - 1}-{top_name}{hi // 12 - 1}"))
        lr, sp = 8 * k, 14 * k
        widths = [2 * lr + 6 * k + d.textlength(t, font=f_small) for _, t in items]
        x = (W - sum(widths) - sp * (len(items) - 1)) / 2
        ly = top + board_h + pad + 50 * k
        for (col, text), w in zip(items, widths):
            d.ellipse([x, ly - lr, x + 2 * lr, ly + lr], fill=col)
            d.text((x + 2 * lr + 6 * k, ly), text, fill=theme["text"], font=f_small, anchor="lm")
            x += w + sp

    if args.title:
        size = 22 * k  # shrink long titles so they fit narrow (cropped) boards
        while size > 10 * k and d.textlength(args.title, font=f_title) > W - 20 * k:
            size -= k
            f_title = load_font(int(size))
        d.text((W / 2, 32 * k), args.title, fill=theme["text"], font=f_title, anchor="mm")
    if args.subtitle:
        d.text((W / 2, 64 * k), args.subtitle, fill=theme["other_text"], font=load_font(int(18 * k)), anchor="mm")

    ext = os.path.splitext(args.output)[1].lower()
    if ext in (".jpg", ".jpeg"):
        img.save(args.output, "JPEG", quality=95)
    else:
        img.save(args.output, "PNG")
    return args.output


def chord_note_names(args):
    """Chord tones as letter names, e.g. 'C E G (B)' (brackets match --mark-extensions)."""
    pc, root, offsets = parse_chord(args.chord)
    spelled = chord_spelling(root, offsets)
    parts = [spelled[(pc + o) % 12] for o in offsets]
    if args.mark_extensions:
        parts = [f"({t})" if chord_degree(o, offsets) not in (0, 2, 4) else t
                 for t, o in zip(parts, offsets)]
    return " ".join(parts)


def default_title(args):
    inst = args.tuning or args.instrument
    if args.chord:
        pc, root, offsets = parse_chord(args.chord)
        if args.labels == "jianpu":
            table = {"sharp": JIANPU_SHARP, "flat": JIANPU_FLAT}.get(args.accidental, JIANPU_MIXED)
            tones = " ".join(table[o % 12] for o in offsets)
        elif args.accidental == "auto":
            spelled = chord_spelling(root, offsets)
            tones = " ".join(spelled[(pc + o) % 12] for o in offsets)
        else:
            names = FLAT_NAMES if args.accidental == "flat" else SHARP_NAMES
            tones = " ".join(names[(pc + o) % 12] for o in offsets)
        if args.mark_extensions:
            parts = tones.split()
            ext = [chord_degree(o, offsets) not in (0, 2, 4) for o in offsets]
            if any(ext):
                tones = " ".join(f"({t})" if e else t for t, e in zip(parts, ext))
                return f"{triad_name(root, offsets)} / {args.chord}: {tones}"
        return f"{args.chord}: {tones}"
    labels = {"note": "Note names", "jianpu": "Jianpu (1 = %s)" % args.key, "octave": "Notes + octave"}
    scale = "chromatic" if args.scale == "all" else f"{args.key} {args.scale}"
    return f"{inst}  |  {scale}  |  {labels[args.labels]}"


def main(argv=None):
    p = argparse.ArgumentParser(description="Generate guitar / bass fretboard diagrams (PNG/JPG).")
    p.add_argument("-o", "--output", default="fretboard.png", help="output file (.png / .jpg)")
    p.add_argument("-i", "--instrument", choices=INSTRUMENTS, default="guitar",
                   help="preset tuning (default: guitar)")
    p.add_argument("-t", "--tuning", help='custom tuning, low to high, e.g. "D2 A2 D3 G3 B3 E4"')
    p.add_argument("-f", "--frets", type=int, default=12, help="number of frets (default 12)")
    p.add_argument("-l", "--labels", choices=["note", "jianpu", "octave"], default="note",
                   help="note = C D E..., jianpu = 簡譜 1-7, octave = C4 style")
    p.add_argument("-k", "--key", default="C", help="key / tonic, used as '1' in jianpu (default C)")
    p.add_argument("-s", "--scale", choices=SCALES, default="major",
                   help="which notes to show (default major; 'all' = every note)")
    p.add_argument("-c", "--chord",
                   help="show chord tones instead of a scale, e.g. C, Cm, Cmaj7, C7, F#m7b5 "
                        "(overrides --key / --scale; root is highlighted)")
    p.add_argument("--start-fret", type=int, default=0,
                   help="first fret to draw (default 0 = open strings + nut); "
                        "with --frets this crops the neck, e.g. --start-fret 5 --frets 8")
    p.add_argument("--show-all", action="store_true",
                   help="also show notes outside the scale as hollow dots")
    p.add_argument("--accidental", choices=["sharp", "flat", "auto"], default="auto",
                   help="spell accidentals with # or b (auto: # for notes, mixed for jianpu)")
    p.add_argument("--highlight-root", action="store_true",
                   help="colour the tonic in note mode too (always on for jianpu)")
    p.add_argument("--spacing", choices=["equal", "real"], default="equal",
                   help="equal-width frets or real fret proportions")
    p.add_argument("--color-by", choices=["degree", "octave"], default="degree",
                   help="degree = root red, others blue (default); "
                        "octave = one colour per octave counted from the root, root ringed")
    p.add_argument("--with-scale", nargs="?", const="auto", choices=["auto"] + list(SCALES),
                   help="with --chord, also mark this scale's other notes as white dots "
                        "(auto / no value: minor for minor chords, major otherwise)")
    p.add_argument("--mark-extensions", nargs="?", const="ring",
                   choices=["square", "diamond", "ring", "half", "dashed"],
                   help="with --chord, draw tones beyond the triad (7th, 9th ...) in another "
                        "style (default ring: hollow dot) so one diagram shows e.g. both C and Cmaj7")
    p.add_argument("--legend", action="store_true",
                   help="with --color-by octave, add a colour key (e.g. C2-B2) under the board")
    p.add_argument("--theme", choices=THEMES, default="light")
    p.add_argument("--lefty", action="store_true", help="mirror for left-handed players")
    p.add_argument("--zoom", type=float, default=2.0, help="image scale factor (default 2)")
    p.add_argument("--title", default=None, help="title text ('' for none; default auto)")
    args = p.parse_args(argv)

    if not 1 <= args.frets <= 36:
        p.error("--frets must be between 1 and 36")
    if not 0 <= args.start_fret <= args.frets:
        p.error("--start-fret must be between 0 and --frets")
    if args.chord:
        try:
            pc, root, _ = parse_chord(args.chord)
        except ValueError as e:
            p.error(str(e))
        args.key = root
    if args.accidental == "auto" and args.labels != "jianpu" and not args.chord:
        args.accidental = "flat" if args.key in ("F", "Bb", "Eb", "Ab", "Db", "Gb") else "sharp"
    if args.title is None:
        args.title = default_title(args)
        # jianpu chord titles get the letter names on a second line
        args.subtitle = chord_note_names(args) if args.chord and args.labels == "jianpu" else ""
    else:
        args.subtitle = ""
    try:
        out = draw(args)
    except ValueError as e:
        p.error(str(e))
    print(f"saved {out}")


if __name__ == "__main__":
    sys.exit(main())
