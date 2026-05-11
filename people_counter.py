#!/usr/bin/env python3
"""
House People Counter — powered by YOLOv8
=========================================
Counts people, dogs, cats, and birds in front of your house
using a CCTV camera (RTSP stream) or a recorded video file.

Usage:
  # Live RTSP stream
  python people_counter.py "rtsp://admin:password@192.168.1.100:554/stream1"

  # Recorded video file
  python people_counter.py my_footage.mp4 --start-time "2025-05-10 08:00:00"

  # Faster intervals (every 30 seconds instead of 60)
  python people_counter.py "rtsp://..." --interval 30
"""

import cv2
import csv
import sys
import argparse
from datetime import datetime, timedelta
from pathlib import Path


# ── Auto-install deps if missing ──────────────────────────────────────────────

def ensure_deps():
    import importlib, subprocess
    missing = []
    for pkg, imp in [("ultralytics", "ultralytics"), ("matplotlib", "matplotlib")]:
        try:
            importlib.import_module(imp)
        except ImportError:
            missing.append(pkg)
    if missing:
        print(f"Installing missing packages: {missing}")
        subprocess.check_call([sys.executable, "-m", "pip", "install", *missing, "--quiet"])

ensure_deps()

from ultralytics import YOLO          # noqa: E402
import matplotlib.pyplot as plt       # noqa: E402
import matplotlib.dates as mdates     # noqa: E402


# YOLOv8 class IDs to track (from the COCO dataset)
TRACKED = {0: "person", 14: "bird", 15: "cat", 16: "dog"}

COLORS = {
    "person": "#2563EB",  # blue
    "dog":    "#16A34A",  # green
    "cat":    "#D97706",  # amber
    "bird":   "#9333EA",  # purple
}


# ── Core counter ──────────────────────────────────────────────────────────────

def count_people(
    source: str,
    output_dir: str = "output",
    interval_seconds: int = 60,
    start_time: datetime = None,
    sample_every_n_frames: int = 5,
):
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    print("Loading YOLOv8n model...")
    model = YOLO("yolov8n.pt")

    cap = cv2.VideoCapture(source)
    if not cap.isOpened():
        print(f"Cannot open: {source}")
        print("    For RTSP: check IP, port, username/password")
        print("    For files: check the file path exists")
        sys.exit(1)

    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    is_live = total_frames <= 0

    print(f"Source opened: {'Live RTSP stream' if is_live else f'{total_frames} frames @ {fps:.1f} FPS'}")
    print(f"Tracking: {', '.join(TRACKED.values())}")
    if is_live:
        print("Press Ctrl+C to stop recording.\n")

    if start_time is None:
        start_time = datetime.now()

    interval_frames = max(1, int(fps * interval_seconds))
    records = []                                         # list of (datetime, {label: max_count})
    max_in_interval = {label: 0 for label in TRACKED.values()}
    interval_start = 0
    frame_idx = 0

    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                break

            if frame_idx % sample_every_n_frames == 0:
                results = model(frame, classes=list(TRACKED.keys()), verbose=False)
                boxes = results[0].boxes
                for class_id, label in TRACKED.items():
                    count = int((boxes.cls == class_id).sum()) if len(boxes) else 0
                    if count > max_in_interval[label]:
                        max_in_interval[label] = count

            if frame_idx - interval_start >= interval_frames:
                elapsed = frame_idx / fps
                ts = start_time + timedelta(seconds=elapsed)
                records.append((ts, dict(max_in_interval)))
                summary = "  ".join(f"{l}: {max_in_interval[l]}" for l in TRACKED.values())
                print(f"  [{ts.strftime('%Y-%m-%d %H:%M:%S')}]  {summary}")
                max_in_interval = {label: 0 for label in TRACKED.values()}
                interval_start = frame_idx

            frame_idx += 1

    except KeyboardInterrupt:
        print("\nStopped by user.")

    cap.release()

    # Flush final partial interval
    if frame_idx > interval_start:
        elapsed = frame_idx / fps
        ts = start_time + timedelta(seconds=elapsed)
        records.append((ts, dict(max_in_interval)))

    if not records:
        print("No data collected. The video may be too short or the stream failed.")
        return

    _save_csv(records, out / "people_count.csv")
    _save_chart(records, interval_seconds, out / "people_count_chart.png")

    peak_person = max(r[1]["person"] for r in records)
    print(f"\nDone!  {frame_idx} frames processed, {len(records)} intervals recorded.")
    print(f"Peak people: {peak_person}")
    print(f"Results saved to: {out.resolve()}/")


# ── Output helpers ─────────────────────────────────────────────────────────────

def _save_csv(records, path: Path):
    labels = list(TRACKED.values())
    with open(path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["timestamp"] + [f"max_{l}" for l in labels])
        for ts, counts in records:
            writer.writerow([ts.strftime("%Y-%m-%d %H:%M:%S")] + [counts[l] for l in labels])
    print(f"\nCSV saved  -> {path}")


def _save_chart(records, interval_seconds: int, path: Path):
    timestamps = [r[0] for r in records]
    labels = list(TRACKED.values())

    fig, ax = plt.subplots(figsize=(13, 5))

    for label in labels:
        counts = [r[1][label] for r in records]
        if max(counts) == 0:
            continue  # skip labels with no detections
        color = COLORS[label]
        ax.fill_between(timestamps, counts, alpha=0.10, color=color)
        ax.plot(timestamps, counts, "o-", color=color, linewidth=2,
                markersize=5, label=f"Max {label}s per interval")

        peak_idx = counts.index(max(counts))
        if counts[peak_idx] > 0:
            ax.annotate(
                f" Peak {label}: {counts[peak_idx]}",
                xy=(timestamps[peak_idx], counts[peak_idx]),
                xytext=(0, 12), textcoords="offset points",
                fontsize=8, color=color,
                arrowprops=dict(arrowstyle="->", color=color),
            )

    interval_label = (
        f"{interval_seconds}s" if interval_seconds < 60
        else f"{interval_seconds // 60}min"
    )
    ax.set_title("Activity in Front of House", fontsize=14, fontweight="bold", pad=14)
    ax.set_xlabel("Time")
    ax.set_ylabel(f"Max count (per {interval_label} interval)")

    span = (timestamps[-1] - timestamps[0]).total_seconds()
    if span < 86400:
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
    else:
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%m/%d %H:%M"))

    fig.autofmt_xdate()
    ax.set_ylim(bottom=0)
    ax.yaxis.set_major_locator(plt.MaxNLocator(integer=True))
    ax.grid(True, alpha=0.25)
    if ax.get_legend_handles_labels()[0]:
        ax.legend(fontsize=9)
    plt.tight_layout()
    plt.savefig(path, dpi=150)
    plt.close(fig)
    print(f"Chart saved -> {path}")


# ── CLI ────────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="Count people, dogs, cats and birds using YOLOv8",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "source",
        help='Video file path OR RTSP URL, e.g. "rtsp://admin:pass@192.168.1.100:554/stream1"',
    )
    parser.add_argument(
        "--output", "-o", default="output",
        help="Directory to save CSV + chart (default: ./output)",
    )
    parser.add_argument(
        "--interval", "-i", type=int, default=60,
        help="Summarise every N seconds (default: 60)",
    )
    parser.add_argument(
        "--start-time", "-s",
        help='Wall-clock start for file input, e.g. "2025-05-10 08:00:00"',
    )
    parser.add_argument(
        "--sample", type=int, default=5,
        help="Run detection on every Nth frame (default: 5 = faster, less accurate)",
    )

    args = parser.parse_args()

    start_time = None
    if args.start_time:
        try:
            start_time = datetime.strptime(args.start_time, "%Y-%m-%d %H:%M:%S")
        except ValueError:
            print("--start-time must be in format: 'YYYY-MM-DD HH:MM:SS'")
            sys.exit(1)

    count_people(
        source=args.source,
        output_dir=args.output,
        interval_seconds=args.interval,
        start_time=start_time,
        sample_every_n_frames=args.sample,
    )


if __name__ == "__main__":
    main()
