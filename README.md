# 🏠 House People Counter

## Quick Start

```bash
cd ~/myGit/count_people/count\ people

# First time only — installs dependencies
bash install.sh

# Start counting (camera is pre-configured)
bash run.sh
```

Press `Ctrl+C` to stop. Results are saved automatically to `./output/`.

**Camera:** GALAYOU 2K outdoor @ `192.168.0.37:554` (already set in `run.sh`)

**To find your camera's RTSP URL (if it changes):**
```bash
bash run.sh --find
```

---

Count people walking in front of your house using your WiFi CCTV camera — powered by **YOLOv8**.

## What this does

- Connects to your CCTV camera via RTSP (WiFi cameras all support this)
- Detects people in each frame using YOLOv8 (runs on CPU, no GPU needed)
- Outputs a **CSV log** (timestamp → count) and a **chart** showing foot traffic over time

---

## Files

| File | Purpose |
|------|---------|
| `people_counter.py` | Main script — connects to camera, detects people, saves results |
| `find_camera.py` | Auto-scans your WiFi network to discover the camera's RTSP URL |
| `install.sh` | One-time setup — installs Python dependencies |
| `run.sh` | Quick launcher — edit your RTSP URL here, then just `bash run.sh` |

---

## Setup (one time)

```bash
cd ~/myGit/count_people/count\ people
bash install.sh
```

This installs: `ultralytics` (YOLOv8), `opencv-python`, `matplotlib`.

---

## Step 1 — Find your camera's RTSP URL

You need your camera's **local IP address** and **login credentials** (usually `admin` / your password).

**Option A — Auto-scan (recommended):**
```bash
python3 find_camera.py
```

**Option B — You know the IP:**
```bash
python3 find_camera.py --ip 192.168.1.100 --user admin --password yourpassword
```

**Option C — Known RTSP patterns by brand:**

| Brand | RTSP URL pattern |
|-------|-----------------|
| Reolink | `rtsp://admin:pass@<ip>:554/h264Preview_01_main` |
| Hikvision | `rtsp://admin:pass@<ip>:554/Streaming/Channels/101` |
| Dahua | `rtsp://admin:pass@<ip>:554/cam/realmonitor?channel=1&subtype=0` |
| TP-Link Tapo | `rtsp://admin:pass@<ip>:554/stream1` |
| Generic | `rtsp://admin:pass@<ip>:554/live` |

> **Tip:** Find your camera's IP in your router's admin page (usually http://192.168.1.1) under connected devices, or in the camera's own mobile app.

---

## Step 2 — Run the counter

**Live stream (ongoing):**
```bash
python3 people_counter.py "rtsp://admin:password@192.168.1.100:554/stream1"
```
Press `Ctrl+C` to stop. Results are saved automatically.

**Recorded video file:**
```bash
python3 people_counter.py my_footage.mp4 --start-time "2025-05-10 08:00:00"
```

**All options:**
```
python3 people_counter.py <source> [options]

  source              RTSP URL or video file path
  --output, -o        Output folder (default: ./output)
  --interval, -i      Data point every N seconds (default: 60)
  --start-time, -s    Wall-clock time for frame 0, e.g. "2025-05-10 08:00:00"
  --sample            Detect every Nth frame, higher = faster (default: 5)
```

---

## Output

Results are saved in `./output/`:

- `people_count.csv` — timestamp + max people seen each interval
- `people_count_chart.png` — foot traffic chart over time

---

## Troubleshooting

**"Cannot open source"**
- Wrong IP, port, username, or password in the RTSP URL
- Camera is offline or on a different WiFi network
- Try `find_camera.py` to rediscover

**Stream connects but no people detected**
- Camera angle too steep or people too small in frame
- Try `--sample 1` to check every frame (slower but more accurate)
- YOLOv8n (nano) is used by default for speed — swap to `yolov8s.pt` in `people_counter.py` line ~55 for better accuracy at the cost of speed

**Very slow on Mac**
- Normal on CPU — yolov8n processes ~5–10 FPS on a modern Mac
- The `--sample 5` default (check every 5th frame) helps a lot
- For Apple Silicon Macs, install: `pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu`

---

## Possible next improvements

- [ ] Add a web dashboard (Flask/Streamlit) to view the chart live
- [ ] Send a daily summary email or Slack message
- [ ] Save annotated video with bounding boxes drawn
- [ ] Alert if more than N people are seen at once
- [ ] Multi-camera support

---

## Dependencies

- Python 3.9+
- `ultralytics` — YOLOv8
- `opencv-python` — video capture
- `matplotlib` — chart generation
