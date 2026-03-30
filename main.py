# main.py — Entry Point for Driver Drowsiness Detection System (v2.0 Dashboard)

import argparse
import os
import sys

import cv2

# Ensure the project root is importable
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import config
from detector import DrowsinessDetector
from alert import AlertSystem
from dashboard import Dashboard


def parse_args():
    parser = argparse.ArgumentParser(
        description="Real-time Driver Drowsiness Detection System",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py                        # Run with defaults
  python main.py --camera 1             # Use second camera
  python main.py --threshold 0.22       # More sensitive detection
  python main.py --no-flash             # Disable screen flash
  python main.py --sound sounds/custom_alarm.wav
        """,
    )
    parser.add_argument(
        "--camera", type=int, default=config.CAMERA_INDEX,
        help=f"Camera index (default: {config.CAMERA_INDEX})"
    )
    parser.add_argument(
        "--sound", type=str, default=None,
        help="Path to a specific sound file or folder of sound files"
    )
    parser.add_argument(
        "--threshold", type=float, default=config.EAR_THRESHOLD,
        help=f"EAR threshold override (default: {config.EAR_THRESHOLD})"
    )
    parser.add_argument(
        "--no-flash", action="store_true",
        help="Disable screen flash alert"
    )
    return parser.parse_args()


def resolve_sound_files(sound_arg):
    """Resolve --sound argument to a list of sound file paths."""
    if sound_arg is None:
        return config.SOUND_FILES

    if os.path.isdir(sound_arg):
        # Load all supported audio files from the directory
        valid_ext = ('.wav', '.mp3', '.ogg', '.mp4')
        files = [
            os.path.join(sound_arg, f)
            for f in os.listdir(sound_arg)
            if f.lower().endswith(valid_ext)
        ]
        return files if files else config.SOUND_FILES
    elif os.path.isfile(sound_arg):
        return [sound_arg]
    else:
        print(f"[Warning] Sound path not found: {sound_arg}. Using defaults.")
        return config.SOUND_FILES


def main():
    args = parse_args()

    # ── Setup ────────────────────────────────────────────────────────────
    ear_threshold = args.threshold
    sound_files = resolve_sound_files(args.sound)

    # Apply --no-flash to mutable config
    if args.no_flash:
        config.FLASH_ENABLED["value"] = False

    print("=" * 55)
    print("   DRIVER DROWSINESS DETECTION SYSTEM  v2.0")
    print("=" * 55)
    print(f"  Camera index  : {args.camera}")
    print(f"  EAR threshold : {ear_threshold}")
    print(f"  Flash enabled : {config.FLASH_ENABLED['value']}")
    print(f"  Sound files   : {len(sound_files)} loaded")
    print("=" * 55)

    # Initialize detector and alert system
    detector = DrowsinessDetector()
    alert = AlertSystem(sound_files=sound_files)

    # Open camera
    cap = cv2.VideoCapture(args.camera)
    if not cap.isOpened():
        print(f"[Error] Cannot open camera {args.camera}")
        sys.exit(1)

    # Set camera resolution (request 640x480)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

    print("\n[INFO] Launching dashboard... Look at the camera.\n")

    # Launch the Tkinter dashboard — this runs the mainloop
    dashboard = Dashboard(cap, detector, alert, ear_threshold=ear_threshold)
    dashboard.run()

    print("[INFO] Resources released. Goodbye!")


if __name__ == "__main__":
    main()
