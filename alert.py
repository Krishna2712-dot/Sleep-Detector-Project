# alert.py — Sound + Screen Flash Alert System

import os
import random
import threading
import time
from enum import Enum

import cv2
import numpy as np
import pygame

import config


class AlertState(Enum):
    NORMAL = "NORMAL"
    DROWSY_WARNING = "DROWSY_WARNING"
    ALARM_TRIGGERED = "ALARM_TRIGGERED"


class AlertSystem:
    """Manages audio and visual alerts for drowsiness detection."""

    def __init__(self, sound_files=None, flash_enabled=True):
        """
        Args:
            sound_files: list of paths to sound files. Defaults to config.SOUND_FILES.
            flash_enabled: whether to flash the screen on alert.
        """
        self.sound_files = sound_files or config.SOUND_FILES
        self.flash_enabled = flash_enabled
        self.state = AlertState.NORMAL
        self._playing = False
        self._play_thread = None
        self._stop_event = threading.Event()
        self._flash_on = False
        self._last_flash_toggle = 0

        # Initialize pygame mixer
        try:
            pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
            self._mixer_ready = True
        except Exception as e:
            print(f"[AlertSystem] Warning: pygame mixer init failed: {e}")
            self._mixer_ready = False

        # Validate sound files
        self._valid_sounds = [f for f in self.sound_files if os.path.isfile(f)]
        if not self._valid_sounds:
            print("[AlertSystem] Warning: No valid sound files found!")
            print(f"  Looked for: {self.sound_files}")
            print("  Run 'python sounds/generate_alarm.py' to create placeholder sounds.")

    def trigger(self):
        """Trigger the alarm — start playing sound and enable flash."""
        if self.state == AlertState.ALARM_TRIGGERED and self._playing:
            return  # Already triggered

        self.state = AlertState.ALARM_TRIGGERED
        self._flash_on = True
        self._last_flash_toggle = time.time()

        if not self._playing:
            self._stop_event.clear()
            self._play_thread = threading.Thread(target=self._play_alarm, daemon=True)
            self._play_thread.start()

    def warn(self):
        """Set state to drowsy warning (pre-alarm)."""
        if self.state == AlertState.NORMAL:
            self.state = AlertState.DROWSY_WARNING

    def stop(self):
        """Stop the alarm and reset to normal."""
        if self._playing:
            self._stop_event.set()
            if self._mixer_ready:
                try:
                    pygame.mixer.music.stop()
                except Exception:
                    pass
            self._playing = False

        self.state = AlertState.NORMAL
        self._flash_on = False

    def _ensure_mixer(self):
        """Reinitialize pygame mixer if needed — fixes intermittent playback."""
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
            self._mixer_ready = True
        except Exception as e:
            print(f"[AlertSystem] Mixer reinit failed: {e}")
            self._mixer_ready = False

    def _play_alarm(self):
        """Play alarm sound in a loop on a background thread."""
        if not self._valid_sounds:
            self._playing = True
            # Even without sound, keep the state so visual alert works
            while not self._stop_event.is_set():
                time.sleep(0.1)
            self._playing = False
            return

        self._playing = True
        try:
            sound_file = random.choice(self._valid_sounds)

            # Reinitialize mixer each time to ensure audio works reliably
            self._ensure_mixer()
            if not self._mixer_ready:
                print("[AlertSystem] Mixer not ready, visual alert only.")
                while not self._stop_event.is_set():
                    time.sleep(0.1)
                self._playing = False
                return

            pygame.mixer.music.load(sound_file)
            pygame.mixer.music.set_volume(1.0)
            pygame.mixer.music.play(loops=-1)  # Loop indefinitely

            # Monitor playback — restart if it stops unexpectedly
            while not self._stop_event.is_set():
                time.sleep(0.2)
                if not pygame.mixer.music.get_busy() and not self._stop_event.is_set():
                    # Audio stopped unexpectedly, restart it
                    try:
                        self._ensure_mixer()
                        pygame.mixer.music.load(sound_file)
                        pygame.mixer.music.set_volume(1.0)
                        pygame.mixer.music.play(loops=-1)
                    except Exception as retry_err:
                        print(f"[AlertSystem] Retry failed: {retry_err}")

            pygame.mixer.music.stop()
        except Exception as e:
            print(f"[AlertSystem] Error playing sound: {e}")
        finally:
            self._playing = False

    def apply_flash(self, frame):
        """
        Apply visual alert overlay to the frame if alarm is triggered.

        Args:
            frame: BGR image from OpenCV.

        Returns:
            Modified frame with flash overlay applied.
        """
        if self.state != AlertState.ALARM_TRIGGERED or not config.FLASH_ENABLED["value"]:
            return frame

        now = time.time()
        # Toggle flash every FLASH_DURATION_MS
        if (now - self._last_flash_toggle) * 1000 >= config.FLASH_DURATION_MS:
            self._flash_on = not self._flash_on
            self._last_flash_toggle = now

        if self._flash_on:
            # Create red overlay
            overlay = frame.copy()
            h, w = frame.shape[:2]

            # Semi-transparent red overlay
            cv2.rectangle(overlay, (0, 0), (w, h), config.FLASH_COLOR, -1)
            frame = cv2.addWeighted(overlay, 0.3, frame, 0.7, 0)

            # Draw pulsing border
            border_thickness = 12
            cv2.rectangle(frame, (0, 0), (w - 1, h - 1),
                          config.FLASH_COLOR, border_thickness)

        # Always show warning text when alarm is triggered
        h, w = frame.shape[:2]

        # Main warning text
        text = "!! WAKE UP !!"
        font = cv2.FONT_HERSHEY_DUPLEX
        font_scale = 2.0
        thickness = 4

        text_size = cv2.getTextSize(text, font, font_scale, thickness)[0]
        text_x = (w - text_size[0]) // 2
        text_y = (h + text_size[1]) // 2

        # Text shadow
        cv2.putText(frame, text, (text_x + 3, text_y + 3), font,
                    font_scale, config.COLOR_BLACK, thickness + 2)
        # Main text
        cv2.putText(frame, text, (text_x, text_y), font,
                    font_scale, config.COLOR_WHITE, thickness)

        # Sub text
        sub_text = "DROWSINESS DETECTED"
        sub_scale = 0.8
        sub_size = cv2.getTextSize(sub_text, font, sub_scale, 2)[0]
        sub_x = (w - sub_size[0]) // 2
        sub_y = text_y + 50

        cv2.putText(frame, sub_text, (sub_x + 2, sub_y + 2), font,
                    sub_scale, config.COLOR_BLACK, 3)
        cv2.putText(frame, sub_text, (sub_x, sub_y), font,
                    sub_scale, config.COLOR_RED, 2)

        return frame

    def get_status_text(self):
        """Return a human-readable status string."""
        if self.state == AlertState.NORMAL:
            return "AWAKE", config.COLOR_GREEN
        elif self.state == AlertState.DROWSY_WARNING:
            return "DROWSY", config.COLOR_YELLOW
        else:
            return "SLEEPING", config.COLOR_RED

    def cleanup(self):
        """Clean up resources."""
        self.stop()
        if self._mixer_ready:
            try:
                pygame.mixer.quit()
            except Exception:
                pass
