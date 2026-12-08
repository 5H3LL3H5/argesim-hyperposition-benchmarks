"""Measure figure labels in the distributed PDFs. Run from the repository root."""
import argparse
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
import statistics
import unicodedata

import pymupdf


HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
REPORT = HERE / "druckkontrolle.json"


def text_spans(page):
    for block in page.get_text("dict", flags=0)["blocks"]:
        for line in block.get("lines", []):
            for span in line["spans"]:
                label = span["text"].strip()
                if label:
                    key = "".join(unicodedata.normalize("NFKC", label).split()).replace("\u2212", "-")
                    yield key, span["size"], label


def size_index(spans):
    index = defaultdict(list)
    for key, size, _ in spans:
        index[key].append(size)
    return index


def volume_index(path):
    with pymupdf.open(REPO / path) as document:
        pages = [size_index(text_spans(page)) for page in document]
    frequency = Counter(key for page in pages for key in page)
    return pages, frequency


def measure(target, pages, frequency):
    with pymupdf.open(REPO / target["asset"]) as asset:
        source = list(text_spans(asset[0]))
    sizes = size_index(source)
    weights = {key: 1 + math.log((len(pages) + 1) / (frequency[key] + 1))
               for key in sizes if len(key) >= 5 and frequency[key]}
    scores = sorted(((sum(weight for key, weight in weights.items() if key in page), number)
                     for number, page in enumerate(pages)), reverse=True)
    (best, number), (second, _) = scores[:2]
    if best < 8 or best < 1.17 * second:
        raise ValueError(f"No unique page for {target['asset']}")
    page = pages[number]
    ratios = [printed / sizes[key][0] for key in weights if key in page
              for printed in page[key] if 0.04 < printed / sizes[key][0] < 1.4]
    mode = Counter(round(r, 3) for r in ratios).most_common(1)[0][0]
    scale = statistics.median(r for r in ratios if abs(r - mode) < 0.008)
    labels = []
    for key, size, label in source:
        if key not in page or len(key) < 7 or sum(c.isalpha() for c in key) < 5:
            continue
        printed = min(page[key], key=lambda value: abs(value - size * scale))
        if abs(printed - size * scale) < 0.12:
            labels.append((printed, label))
    if not labels:
        raise ValueError(f"No matching labels in {target['asset']}")
    minimum, text = min(labels)
    return {
        "asset": target["asset"], "book": target["book"], "page": number + 1,
        "matched_text_labels": len(labels), "scale": round(scale, 4),
        "prior_min_reviewed_pt": target["prior_min_reviewed_pt"],
        "smallest_current_long_label": {"text": text, "size_pt": round(minimum, 2)},
        "under_six": [{"text": label, "pt": round(size, 2)} for size, label in sorted(labels)
                      if size < 5.995],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--targets", type=Path, default=REPORT)
    parser.add_argument("--output", type=Path, help="Write the measured report here")
    args = parser.parse_args()
    targets = json.loads(args.targets.read_text())["figures"]
    indexes = {path: volume_index(path) for path in {t["book"] for t in targets}}
    results = [measure(t, *indexes[t["book"]]) for t in targets]
    counts = {}
    for path in sorted((REPO / "docs").glob("ARGESIM_*.pdf")):
        with pymupdf.open(path) as document:
            counts[path.relative_to(REPO).as_posix()] = len(document)
    report = {
        "method": "Each page is identified by distinctive text shared with the source figure. "
                  "Reported sizes are read from the text spans in the distributed volume in PDF points. "
                  "Long labels have at least seven non-space characters and five letters. "
                  "Page numbers are one-based PDF positions including front matter.",
        "page_count": counts,
        "figures": results,
    }
    if args.output:
        args.output.write_text(json.dumps(report, indent=2, ensure_ascii=True) + "\n")
    print(f"{len(results)} figures, smallest matched long label "
          f"{min(r['smallest_current_long_label']['size_pt'] for r in results)} pt")
    return int(any(r["under_six"] for r in results))


if __name__ == "__main__":
    raise SystemExit(main())
