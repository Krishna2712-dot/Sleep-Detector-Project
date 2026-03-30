# dashboard.py — Dark-themed Tkinter Dashboard for Driver Drowsiness Detection
#
# Replaces the plain OpenCV popup with a professional monitoring UI.
# All existing detection + alert logic is reused — this only wraps the visuals.

import tkinter as tk
import time
import cv2
import numpy as np
from PIL import Image, ImageTk

import config
from alert import AlertState


# ─── Color Palette ──────────────────────────────────────────────────────────
BG_DEEP   = "#0a0a0f"
BG_CARD   = "#111118"
BG_BORDER = "#1e1e2e"
BG_HEADER = "#0d0d14"

GREEN  = "#1ddc8b"
AMBER  = "#ffaa00"
RED    = "#ff3b3b"
MUTED  = "#3a3a5a"
WHITE  = "#ffffff"

# ─── Fonts ──────────────────────────────────────────────────────────────────
FONT_TITLE  = ("Segoe UI", 16, "bold")
FONT_LABEL  = ("Consolas", 10)
FONT_VALUE  = ("Consolas", 12, "bold")
FONT_STATUS = ("Segoe UI", 13, "bold")
FONT_SMALL  = ("Segoe UI", 9)

# ─── Video dimensions ──────────────────────────────────────────────────────
VIDEO_W = 480
VIDEO_H = 360


class Dashboard:
    """Tkinter-based monitoring dashboard for the drowsiness detector."""

    def __init__(self, cap, detector, alert_system, ear_threshold=None):
        """
        Args:
            cap: cv2.VideoCapture instance.
            detector: DrowsinessDetector instance.
            alert_system: AlertSystem instance.
            ear_threshold: EAR threshold override (defaults to config).
        """
        self.cap = cap
        self.detector = detector
        self.alert = alert_system
        self.ear_threshold = ear_threshold or config.EAR_THRESHOLD

        self.frame_counter = 0
        self.yawn_counter = 0
        self._blink_visible = True
        self._blink_job = None
        self._fullscreen = False

        # ── Build the window ────────────────────────────────────────────────
        self.root = tk.Tk()
        self.root.title("Driver Sleep Monitor v2.0")
        self.root.configure(bg=BG_DEEP)
        self.root.resizable(False, False)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.root.bind("<F11>", self._toggle_fullscreen)
        self.root.bind("<Escape>", self._exit_fullscreen)

        self._build_header()
        self._build_body()

        # Placeholder photo (black frame) until first real frame arrives
        black = Image.new("RGB", (VIDEO_W, VIDEO_H), (0, 0, 0))
        self._photo = ImageTk.PhotoImage(black)
        self.video_label.configure(image=self._photo)

    # ─── Header Bar ────────────────────────────────────────────────────────
    def _build_header(self):
        header = tk.Frame(self.root, bg=BG_HEADER, height=50)
        header.pack(fill=tk.X, side=tk.TOP)
        header.pack_propagate(False)

        # Bottom border line
        tk.Frame(self.root, bg=BG_BORDER, height=2).pack(fill=tk.X, side=tk.TOP)

        tk.Label(
            header,
            text="🚕  DRIVER SLEEP MONITOR",
            font=FONT_TITLE, fg=WHITE, bg=BG_HEADER,
            anchor="w",
        ).pack(side=tk.LEFT, padx=16)

        tk.Label(
            header,
            text="v2.0",
            font=FONT_SMALL, fg=MUTED, bg=BG_HEADER,
            anchor="e",
        ).pack(side=tk.RIGHT, padx=16)

        # Fullscreen button
        self.fs_btn = tk.Label(
            header,
            text="⛶ Fullscreen (F11)",
            font=FONT_SMALL, fg=GREEN, bg=BG_HEADER,
            cursor="hand2",
        )
        self.fs_btn.pack(side=tk.RIGHT, padx=(0, 10))
        self.fs_btn.bind("<Button-1>", self._toggle_fullscreen)

    # ─── Body (two-column) ─────────────────────────────────────────────────
    def _build_body(self):
        self.body = tk.Frame(self.root, bg=BG_DEEP)
        self.body.pack(fill=tk.BOTH, expand=True, padx=12, pady=12)

        # ── Left column — video feed ────────────────────────────────────────
        self.left_col = tk.Frame(self.body, bg=BG_DEEP)
        self.left_col.pack(side=tk.LEFT, padx=(0, 10))

        self.video_border = tk.Frame(self.left_col, bg=BG_BORDER, padx=2, pady=2)
        self.video_border.pack()

        self.video_label = tk.Label(self.video_border, bg="#000000", width=VIDEO_W, height=VIDEO_H)
        self.video_label.pack()

        # ── Right column — gauges + status ──────────────────────────────────
        self.right_col = tk.Frame(self.body, bg=BG_DEEP, width=300)
        self.right_col.pack(side=tk.LEFT, fill=tk.Y, padx=(10, 0))
        self.right_col.pack_propagate(False)

        self._build_ear_section(self.right_col)
        self._build_status_card(self.right_col)
        self._build_flash_toggle(self.right_col)

    # ─── EAR Gauge Bars ────────────────────────────────────────────────────
    def _build_ear_section(self, parent):
        section = tk.Frame(parent, bg=BG_DEEP)
        section.pack(fill=tk.X, pady=(0, 16))

        # Left eye
        tk.Label(section, text="LEFT EYE", font=FONT_LABEL, fg=MUTED, bg=BG_DEEP).pack(anchor="w")
        left_row = tk.Frame(section, bg=BG_DEEP)
        left_row.pack(fill=tk.X, pady=(2, 10))

        self.left_canvas = tk.Canvas(left_row, width=220, height=18, bg=BG_DEEP,
                                     highlightthickness=0, bd=0)
        self.left_canvas.pack(side=tk.LEFT)

        self.left_value = tk.Label(left_row, text="0.00", font=FONT_VALUE, fg=WHITE, bg=BG_DEEP)
        self.left_value.pack(side=tk.LEFT, padx=(10, 0))

        # Right eye
        tk.Label(section, text="RIGHT EYE", font=FONT_LABEL, fg=MUTED, bg=BG_DEEP).pack(anchor="w")
        right_row = tk.Frame(section, bg=BG_DEEP)
        right_row.pack(fill=tk.X, pady=(2, 0))

        self.right_canvas = tk.Canvas(right_row, width=220, height=18, bg=BG_DEEP,
                                      highlightthickness=0, bd=0)
        self.right_canvas.pack(side=tk.LEFT)

        self.right_value = tk.Label(right_row, text="0.00", font=FONT_VALUE, fg=WHITE, bg=BG_DEEP)
        self.right_value.pack(side=tk.LEFT, padx=(10, 0))

    def _draw_ear_bar(self, canvas, value):
        """Draw a filled gauge bar on the given Canvas for an EAR value."""
        canvas.delete("all")
        bar_w, bar_h = 220, 18
        track_color = "#1a1a2e"

        # Pick fill color based on EAR value
        if value >= 0.28:
            fill = GREEN
        elif value >= 0.20:
            fill = AMBER
        else:
            fill = RED

        # Clamp fill fraction (0.0–0.45 ≈ typical EAR range → 0–100 %)
        frac = min(max(value / 0.45, 0.0), 1.0)
        fill_w = int(frac * bar_w)

        # Track background (rounded rect feel)
        canvas.create_rectangle(0, 0, bar_w, bar_h, fill=track_color, outline="")
        # Fill
        if fill_w > 0:
            canvas.create_rectangle(0, 0, fill_w, bar_h, fill=fill, outline="")

    # ─── Status Card ───────────────────────────────────────────────────────
    def _build_status_card(self, parent):
        card = tk.Frame(parent, bg=BG_CARD, highlightbackground=BG_BORDER,
                        highlightthickness=1, padx=14, pady=12)
        card.pack(fill=tk.X, pady=(0, 16))

        tk.Label(card, text="STATUS", font=FONT_LABEL, fg=MUTED, bg=BG_CARD).pack(anchor="w")

        self.status_label = tk.Label(
            card, text="●  AWAKE", font=FONT_STATUS, fg=GREEN, bg=BG_CARD,
            anchor="w",
        )
        self.status_label.pack(anchor="w", pady=(6, 0))

    def _update_status(self, state):
        """Update the status card text and color. Start blinking for SLEEPING."""
        if state == AlertState.NORMAL:
            self._stop_blink()
            self.status_label.configure(text="●  AWAKE", fg=GREEN)
        elif state == AlertState.DROWSY_WARNING:
            self._stop_blink()
            self.status_label.configure(text="●  DROWSY", fg=AMBER)
        else:  # ALARM_TRIGGERED
            self.status_label.configure(text="●  SLEEPING", fg=RED)
            self._start_blink()

    def _start_blink(self):
        if self._blink_job is not None:
            return  # already blinking
        self._blink_visible = True
        self._blink_tick()

    def _blink_tick(self):
        self._blink_visible = not self._blink_visible
        if self._blink_visible:
            self.status_label.configure(fg=RED)
        else:
            self.status_label.configure(fg=BG_CARD)  # same as bg → invisible
        self._blink_job = self.root.after(400, self._blink_tick)

    def _stop_blink(self):
        if self._blink_job is not None:
            self.root.after_cancel(self._blink_job)
            self._blink_job = None
        self._blink_visible = True

    # ─── Screen Flash Toggle ───────────────────────────────────────────────
    def _build_flash_toggle(self, parent):
        card = tk.Frame(parent, bg=BG_CARD, highlightbackground=BG_BORDER,
                        highlightthickness=1, padx=14, pady=12)
        card.pack(fill=tk.X)

        row = tk.Frame(card, bg=BG_CARD)
        row.pack(fill=tk.X)

        tk.Label(row, text="Screen Flash", font=("Segoe UI", 11), fg=WHITE,
                 bg=BG_CARD).pack(side=tk.LEFT)

        # Toggle container (right side)
        toggle_frame = tk.Frame(row, bg=BG_CARD)
        toggle_frame.pack(side=tk.RIGHT)

        self.toggle_text = tk.Label(toggle_frame, text="ON", font=FONT_SMALL,
                                    fg=GREEN, bg=BG_CARD)
        self.toggle_text.pack(side=tk.LEFT, padx=(0, 6))

        self.toggle_canvas = tk.Canvas(toggle_frame, width=50, height=24,
                                       bg=BG_CARD, highlightthickness=0, bd=0)
        self.toggle_canvas.pack(side=tk.LEFT)
        self.toggle_canvas.bind("<Button-1>", self._on_toggle_click)

        self._toggle_on = config.FLASH_ENABLED["value"]
        self._toggle_anim_x = 28.0 if self._toggle_on else 12.0  # circle center x
        self._draw_toggle()

    def _draw_toggle(self):
        c = self.toggle_canvas
        c.delete("all")
        w, h = 50, 24
        r = 10  # circle radius

        if self._toggle_on:
            track = "#1a3a2e"
            circle = GREEN
        else:
            track = "#2a2a3a"
            circle = "#4a4a6a"

        # Track (rounded rect approximation)
        c.create_rectangle(0, 0, w, h, fill=track, outline="")
        # Circle
        cx = self._toggle_anim_x
        c.create_oval(cx - r, h // 2 - r, cx + r, h // 2 + r, fill=circle, outline="")

    def _on_toggle_click(self, _event):
        self._toggle_on = not self._toggle_on
        config.FLASH_ENABLED["value"] = self._toggle_on
        # Animate
        target = 28.0 if self._toggle_on else 12.0
        self._animate_toggle(target)
        # Update text
        if self._toggle_on:
            self.toggle_text.configure(text="ON", fg=GREEN)
        else:
            self.toggle_text.configure(text="OFF", fg=MUTED)

    def _animate_toggle(self, target):
        step = 2.0 if target > self._toggle_anim_x else -2.0
        self._toggle_anim_x += step
        if (step > 0 and self._toggle_anim_x >= target) or \
           (step < 0 and self._toggle_anim_x <= target):
            self._toggle_anim_x = target
            self._draw_toggle()
            return
        self._draw_toggle()
        self.root.after(12, lambda: self._animate_toggle(target))

    # ─── Frame Update Loop ─────────────────────────────────────────────────
    def _update_frame(self):
        ret, frame = self.cap.read()
        if not ret:
            self.root.after(30, self._update_frame)
            return

        # ── Mirror the frame (selfie mode — like a mobile camera) ────────
        frame = cv2.flip(frame, 1)

        # ── Run detection ────────────────────────────────────────────────
        ear_data = self.detector.process_frame(frame)
        display_frame = ear_data['annotated_frame']

        avg_ear = ear_data['avg_ear']
        left_ear = ear_data['left_ear']
        right_ear = ear_data['right_ear']

        # ── Drowsiness state machine (same logic as original main.py) ────
        if ear_data['face_detected']:
            if avg_ear < self.ear_threshold:
                self.frame_counter += 1
                if self.frame_counter >= config.EAR_CONSEC_FRAMES // 2:
                    self.alert.warn()
                if self.frame_counter >= config.EAR_CONSEC_FRAMES:
                    self.alert.trigger()
            else:
                self.frame_counter = 0
                self.alert.stop()

            mar = ear_data['mar']
            if mar > config.MAR_THRESHOLD:
                self.yawn_counter += 1
            else:
                self.yawn_counter = 0

        # ── Apply flash overlay on the frame (handled by AlertSystem) ────
        display_frame = self.alert.apply_flash(display_frame)

        # ── Update EAR bars ──────────────────────────────────────────────
        self._draw_ear_bar(self.left_canvas, left_ear)
        self.left_value.configure(text=f"{left_ear:.2f}")
        self._draw_ear_bar(self.right_canvas, right_ear)
        self.right_value.configure(text=f"{right_ear:.2f}")

        # ── Update status card ───────────────────────────────────────────
        self._update_status(self.alert.state)

        # ── Render frame in video panel ──────────────────────────────────
        rgb = cv2.cvtColor(display_frame, cv2.COLOR_BGR2RGB)
        if self._fullscreen:
            lbl_w = self.video_label.winfo_width()
            lbl_h = self.video_label.winfo_height()
            if lbl_w > 10 and lbl_h > 10:
                rgb = cv2.resize(rgb, (lbl_w, lbl_h))
            else:
                rgb = cv2.resize(rgb, (VIDEO_W, VIDEO_H))
        else:
            rgb = cv2.resize(rgb, (VIDEO_W, VIDEO_H))
        img = Image.fromarray(rgb)
        self._photo = ImageTk.PhotoImage(img)
        self.video_label.configure(image=self._photo)

        # ── Schedule next update ─────────────────────────────────────────
        self.root.after(30, self._update_frame)

    # ─── Lifecycle ─────────────────────────────────────────────────────────
    def run(self):
        """Start the dashboard (enters tk.mainloop)."""
        self.root.after(100, self._update_frame)
        self.root.mainloop()

    def _toggle_fullscreen(self, _event=None):
        """Toggle fullscreen mode."""
        self._fullscreen = not self._fullscreen
        self.root.attributes("-fullscreen", self._fullscreen)
        if self._fullscreen:
            self.root.resizable(True, True)
            self.fs_btn.configure(text="⛶ Exit Fullscreen (F11)")
            # Switch layout to expandable for fullscreen
            self.left_col.pack_configure(fill=tk.BOTH, expand=True)
            self.video_border.pack_configure(fill=tk.BOTH, expand=True)
            self.video_label.pack_configure(fill=tk.BOTH, expand=True)
            self.right_col.configure(width=400)
        else:
            self.root.resizable(False, False)
            self.fs_btn.configure(text="⛶ Fullscreen (F11)")
            # Switch layout back to fixed size
            self.left_col.pack_configure(fill=tk.NONE, expand=False)
            self.video_border.pack_configure(fill=tk.NONE, expand=False)
            self.video_label.pack_configure(fill=tk.NONE, expand=False)
            self.right_col.configure(width=300)

    def _exit_fullscreen(self, _event=None):
        """Exit fullscreen mode with Escape."""
        if self._fullscreen:
            self._toggle_fullscreen()

    def _on_close(self):
        """Clean shutdown."""
        self.alert.cleanup()
        self.detector.release()
        self.cap.release()
        self.root.destroy()
