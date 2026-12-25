"""Add realistic scan noise to scanned PDFs: one noise type per paper.

The papers are split at random into equal groups, one per noise. The split is
written to a CSV (paper, noise, seed) and reused if it exists, so the same noisy
PDFs can be made again and the scores grouped by noise. All pages of a paper get
the same noise, with a different random pattern on each page.



Usage:
  add_noise.py <scanned_pdf_dir> <out_dir> --split split.csv [--seed 42]
      [--workers 4] [--only names.txt]
"""

import os

for _var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMBA_NUM_THREADS"):
    os.environ[_var] = "1"

import argparse  # noqa: E402
import csv  # noqa: E402
import random  # noqa: E402
import warnings  # noqa: E402
from concurrent.futures import ProcessPoolExecutor, as_completed  # noqa: E402
from pathlib import Path  # noqa: E402

import cv2  # noqa: E402
import fitz  # noqa: E402
import numpy as np  # noqa: E402

NOISES = [
    "ShadowCast",
    "LightingGradient",
    "Letterpress",
    "BadPhotoCopy",
    "DirtyDrum",
    "BleedThrough",
    "Geometric",
]


def rotate(image):
    angle = random.choice([-1, 1]) * random.uniform(1, 2)
    h, w = image.shape[:2]
    matrix = cv2.getRotationMatrix2D((w / 2, h / 2), angle, 1)
    return cv2.warpAffine(
        image, matrix, (w, h), flags=cv2.INTER_CUBIC, borderValue=(255, 255, 255)
    )


def augmentation(noise, h, w):
    import augraphy as ag

    if noise == "ShadowCast":
        return ag.ShadowCast(
            shadow_side=random.choice(["left", "right"]),
            shadow_width_range=(0.6, 0.9),
            shadow_height_range=(0.6, 0.9),
            shadow_opacity_range=(0.4, 0.6),
            shadow_iterations_range=(1, 1),
        )
    if noise == "LightingGradient":
        return ag.LightingGradient(
            light_position=(random.choice([0, w]), random.choice([0, h])),
            direction=random.choice([45, 135, 225, 315]),
            max_brightness=255,
            min_brightness=30,
            mode="gaussian",
            transparency=0.5,
        )
    if noise == "Letterpress":
        return ag.Letterpress(
            n_samples=(600, 1000),
            n_clusters=(600, 1000),
            value_range=(235, 255),
            value_threshold_range=(200, 200),
        )
    if noise == "BadPhotoCopy":
        return ag.BadPhotoCopy(
            noise_type=1,
            noise_side=random.choice(["left", "right", "top", "bottom"]),
            noise_iteration=(2, 2),
            noise_size=(1, 2),
            noise_value=(32, 128),
            noise_sparsity=(0.6, 0.7),
            noise_concentration=(0.4, 0.5),
            blur_noise=0,
            wave_pattern=0,
            edge_effect=0,
        )
    if noise == "DirtyDrum":
        return ag.DirtyDrum(
            line_width_range=(1, 2),
            line_concentration=0.04,
            direction=1,
            noise_intensity=0.2,
            noise_value=(65, 125),
        )
    if noise == "BleedThrough":
        return ag.BleedThrough(intensity_range=(0.2, 0.3), alpha=0.3, offsets=(20, 20))
    raise ValueError(noise)


def add_noise(image, noise, seed):
    """The BGR page image with the noise, same size."""
    random.seed(seed)
    np.random.seed(seed % 2**32)
    cv2.setRNGSeed(seed % 2**31)
    if noise == "Geometric":
        return rotate(image)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        noisy = augmentation(noise, *image.shape[:2])(image, force=True)
    if noisy.shape != image.shape:
        raise ValueError(f"{noise}: shape {noisy.shape} instead of {image.shape}")
    return noisy


def noisy_pdf(pdf, out, noise, seed, quality):
    cv2.setNumThreads(1)
    tmp = out.with_suffix(".tmp")
    with fitz.open(pdf) as source, fitz.open() as noisy:
        for number, page in enumerate(source):
            images = page.get_images()
            if len(images) != 1:
                raise ValueError(f"page {number + 1} has {len(images)} images")
            data = source.extract_image(images[0][0])["image"]
            image = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
            image = add_noise(image, noise, seed * 1000 + number)
            _, jpeg = cv2.imencode(".jpg", image, [cv2.IMWRITE_JPEG_QUALITY, quality])
            new_page = noisy.new_page(width=page.rect.width, height=page.rect.height)
            new_page.insert_image(new_page.rect, stream=jpeg.tobytes())
        noisy.save(tmp)
        pages = len(source)
    os.replace(tmp, out)
    return pages


def load_split(path, pdfs, seed):
    if not path.exists():
        names = sorted(p.stem for p in pdfs)
        rng = random.Random(seed)
        rng.shuffle(names)
        rows = [
            (name, NOISES[i % len(NOISES)], rng.randrange(10**6))
            for i, name in enumerate(names)
        ]
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", newline="") as f:
            csv.writer(f).writerows([("paper", "noise", "seed"), *sorted(rows)])
    with path.open(newline="") as f:
        split = {r["paper"]: (r["noise"], int(r["seed"])) for r in csv.DictReader(f)}
    missing = [p.stem for p in pdfs if p.stem not in split]
    if missing:
        raise SystemExit(f"{len(missing)} papers are not in {path}: {missing[:3]}")
    return split


def main():
    ap = argparse.ArgumentParser(description="Add one scan noise to each paper.")
    ap.add_argument("pdf_dir", type=Path)
    ap.add_argument("out_dir", type=Path)
    ap.add_argument("--split", type=Path, required=True)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--jpeg-quality", type=int, default=95)
    ap.add_argument("--only", type=Path, help="file with the paper names to process")
    a = ap.parse_args()
    a.out_dir.mkdir(parents=True, exist_ok=True)

    pdfs = sorted(a.pdf_dir.glob("*.pdf"))
    split = load_split(a.split, pdfs, a.seed)
    if a.only:
        names = set(a.only.read_text().splitlines())
        pdfs = [p for p in pdfs if p.stem in names]
    todo = [p for p in pdfs if not (a.out_dir / p.name).exists()]
    print(f"{len(todo)} of {len(pdfs)} PDFs to process -> {a.out_dir}", flush=True)

    failed = pages = 0
    with ProcessPoolExecutor(a.workers) as pool:
        jobs = {
            pool.submit(
                noisy_pdf, p, a.out_dir / p.name, *split[p.stem], a.jpeg_quality
            ): p
            for p in todo
        }
        for i, job in enumerate(as_completed(jobs), 1):
            try:
                pages += job.result()
            except Exception as e:  # noqa: BLE001 - keep going, report the failure
                failed += 1
                print(f"FAILED {jobs[job].name}: {e}", flush=True)
            if i % 100 == 0:
                print(f"{i}/{len(todo)}", flush=True)
    print(f"DONE ok={len(todo) - failed} failed={failed} pages={pages}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
