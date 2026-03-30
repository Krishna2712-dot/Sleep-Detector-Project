# config.py — Configuration Settings for Drowsiness Detection System

import os

# ─── Eye Aspect Ratio (EAR) Settings ────────────────────────────────────────
# Below this threshold = eyes are closing
EAR_THRESHOLD = 0.25

# Number of consecutive frames eyes must be closed to trigger alert
EAR_CONSEC_FRAMES = 20

# ─── Mouth Aspect Ratio (MAR) Settings (Yawn Detection) ─────────────────────
MAR_THRESHOLD = 0.75
MAR_CONSEC_FRAMES = 15

# ─── Sound Settings ─────────────────────────────────────────────────────────
SOUNDS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sounds")
_VALID_AUDIO_EXT = ('.mp3', '.wav', '.ogg')
SOUND_FILES = [
    os.path.join(SOUNDS_DIR, f)
    for f in os.listdir(SOUNDS_DIR)
    if f.lower().endswith(_VALID_AUDIO_EXT)
] if os.path.isdir(SOUNDS_DIR) else []

# ─── Screen Flash Settings ──────────────────────────────────────────────────
FLASH_ENABLED = {"value": True}   # mutable so toggle can update it at runtime
FLASH_COLOR = (0, 0, 255)  # Red in BGR
FLASH_DURATION_MS = 500

# ─── Camera ─────────────────────────────────────────────────────────────────
CAMERA_INDEX = 0

# ─── MediaPipe Face Mesh Landmark Indices ────────────────────────────────────
# Left eye landmarks (6 points for EAR calculation)
LEFT_EYE = [362, 385, 387, 263, 373, 380]
# Right eye landmarks (6 points for EAR calculation)
RIGHT_EYE = [33, 160, 158, 133, 153, 144]

# Mouth landmarks (for yawn / MAR calculation)
# Upper lip top, lower lip bottom, left corner, right corner
MOUTH_TOP = 13
MOUTH_BOTTOM = 14
MOUTH_LEFT = 78
MOUTH_RIGHT = 308
MOUTH_UPPER_INNER = [82, 13, 312]
MOUTH_LOWER_INNER = [87, 14, 317]

# ─── HUD Colors (BGR) ───────────────────────────────────────────────────────
COLOR_GREEN = (0, 255, 0)
COLOR_YELLOW = (0, 255, 255)
COLOR_RED = (0, 0, 255)
COLOR_WHITE = (255, 255, 255)
COLOR_BLACK = (0, 0, 0)
