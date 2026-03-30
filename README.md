# 🚗 Driver Drowsiness Detection System

Real-time drowsiness detection using your webcam. Monitors eye closure and yawning patterns, then triggers audio + visual alerts to keep you awake.

Built with **MediaPipe Face Mesh**, **OpenCV**, and **Pygame**.

---

## 📁 Project Structure

```
sleep_detector/
├── main.py                  # Entry point — runs the detection loop
├── detector.py              # Face & eye detection (EAR algorithm)
├── alert.py                 # Sound + screen flash alert system
├── config.py                # Tunable settings (thresholds, paths, etc.)
├── sounds/
│   ├── generate_alarm.py    # Script to create placeholder alarm sounds
│   ├── alarm1.wav           # Generated or user-provided
│   └── alarm2.wav           # Generated or user-provided
├── requirements.txt
└── README.md
```

---

## 🛠️ Installation

### 1. Clone / Download the project

```bash
cd sleep_detector
```

### 2. Create a virtual environment (recommended)

```bash
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS / Linux
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Generate placeholder alarm sounds

```bash
python sounds/generate_alarm.py
```

This creates `alarm1.wav` and `alarm2.wav` in the `sounds/` folder.

---

## ▶️ How to Run

```bash
python main.py
```

### CLI Options

| Flag | Description | Default |
|------|-------------|---------|
| `--camera N` | Camera index | `0` |
| `--threshold F` | EAR threshold (lower = more sensitive) | `0.25` |
| `--sound PATH` | Path to a sound file or folder | `sounds/` |
| `--no-flash` | Disable red screen flash | enabled |

### Examples

```bash
# Use second camera, more sensitive threshold
python main.py --camera 1 --threshold 0.22

# Use a custom alarm sound, no screen flash
python main.py --sound my_alarm.wav --no-flash

# Point to a folder of sounds (picks randomly)
python main.py --sound /path/to/my_sounds/
```

Press **Q** to quit.

---

## 🎵 Custom Sound Files

Drop `.wav`, `.mp3`, or `.ogg` files into the `sounds/` folder. The system will randomly pick one when an alarm triggers.

You can also point to any file or folder using `--sound`:

```bash
python main.py --sound "C:\Music\loud_alarm.mp3"
```

---

## 🎛️ Tuning Sensitivity

Edit `config.py` to adjust detection behavior:

### EAR Threshold (`EAR_THRESHOLD`)

The **Eye Aspect Ratio** measures how open your eyes are:
- **~0.30** = eyes wide open
- **~0.25** = default threshold (works well for most people)  
- **~0.20** = eyes nearly closed

**Lower threshold** = less sensitive (needs eyes to be more closed).  
**Higher threshold** = more sensitive (triggers earlier).

### Consecutive Frames (`EAR_CONSEC_FRAMES`)

How many frames in a row eyes must be below the threshold before the alarm fires.
- Default: **20 frames** (~0.7 seconds at 30 FPS)
- Increase for fewer false positives
- Decrease for faster alerts

### Yawn Detection (`MAR_THRESHOLD`)

The **Mouth Aspect Ratio** detects yawning. Default `0.75` works well.

---

## 📊 On-Screen Display (HUD)

The live video feed shows:
- **Status**: `AWAKE ✅` / `DROWSY ⚠️` / `SLEEPING 🚨`
- **EAR values**: Left eye, right eye, and average
- **Frame counter**: Consecutive closed-eye frames vs. threshold
- **FPS**: Current processing speed
- **YAWNING**: Displayed when mouth is wide open

---

## ⚙️ How It Works

1. **Face Mesh Detection** — MediaPipe identifies 468 facial landmarks
2. **EAR Calculation** — Measures eye openness using 6 landmarks per eye:
   ```
   EAR = (||p2-p6|| + ||p3-p5||) / (2 × ||p1-p4||)
   ```
3. **State Machine** — Tracks drowsiness progression:
   ```
   NORMAL → DROWSY_WARNING → ALARM_TRIGGERED → NORMAL (when eyes reopen)
   ```
4. **Alerts** — Audio alarm plays on a background thread + red screen flash overlay

---

## 📋 Requirements

- Python 3.8+
- Webcam
- Speakers / headphones (for audio alerts)

### Dependencies

- `opencv-python` — Video capture and display
- `mediapipe` — Face landmark detection
- `pygame` — Audio playback
- `numpy` — Array operations
- `scipy` — Euclidean distance calculations
