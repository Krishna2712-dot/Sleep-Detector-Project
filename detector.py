# detector.py — Face & Eye Detection Logic using MediaPipe Face Mesh

import cv2
import numpy as np
import mediapipe as mp
from scipy.spatial import distance as dist

import config


class DrowsinessDetector:
    """Detects drowsiness using MediaPipe Face Mesh and EAR/MAR calculations."""

    def __init__(self):
        self.mp_face_mesh = mp.solutions.face_mesh
        self.face_mesh = self.mp_face_mesh.FaceMesh(
            max_num_faces=1,
            refine_landmarks=True,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5,
        )
        self.mp_drawing = mp.solutions.drawing_utils
        self.mp_drawing_styles = mp.solutions.drawing_styles

    @staticmethod
    def eye_aspect_ratio(eye_points):
        """
        Calculate the Eye Aspect Ratio (EAR).

        EAR = (||p2 - p6|| + ||p3 - p5||) / (2 * ||p1 - p4||)

        Args:
            eye_points: numpy array of shape (6, 2) — the 6 eye landmark coordinates.
                        Order: [p1, p2, p3, p4, p5, p6]
                        p1 = left corner, p4 = right corner
                        p2, p3 = upper lid;  p5, p6 = lower lid

        Returns:
            float: EAR value. Lower = more closed.
        """
        # Vertical distances
        v1 = dist.euclidean(eye_points[1], eye_points[5])  # p2 - p6
        v2 = dist.euclidean(eye_points[2], eye_points[4])  # p3 - p5

        # Horizontal distance
        h = dist.euclidean(eye_points[0], eye_points[3])   # p1 - p4

        if h == 0:
            return 0.0

        ear = (v1 + v2) / (2.0 * h)
        return ear

    @staticmethod
    def mouth_aspect_ratio(mouth_upper, mouth_lower, mouth_left, mouth_right):
        """
        Calculate the Mouth Aspect Ratio (MAR) for yawn detection.

        Args:
            mouth_upper: list of (x, y) coords for upper inner lip points
            mouth_lower: list of (x, y) coords for lower inner lip points
            mouth_left:  (x, y) of left mouth corner
            mouth_right: (x, y) of right mouth corner

        Returns:
            float: MAR value. Higher = mouth more open.
        """
        # Average vertical distance between upper and lower inner lip points
        vertical_sum = 0.0
        for upper, lower in zip(mouth_upper, mouth_lower):
            vertical_sum += dist.euclidean(upper, lower)
        vertical_avg = vertical_sum / len(mouth_upper)

        # Horizontal distance between mouth corners
        horizontal = dist.euclidean(mouth_left, mouth_right)

        if horizontal == 0:
            return 0.0

        mar = vertical_avg / horizontal
        return mar

    def _get_landmarks_coords(self, landmarks, indices, frame_w, frame_h):
        """Extract (x, y) pixel coordinates for given landmark indices."""
        coords = []
        for idx in indices:
            lm = landmarks[idx]
            x = int(lm.x * frame_w)
            y = int(lm.y * frame_h)
            coords.append((x, y))
        return np.array(coords)

    def process_frame(self, frame):
        """
        Process a single video frame for drowsiness detection.

        Args:
            frame: BGR image from OpenCV.

        Returns:
            dict with keys:
                'left_ear': float — left eye EAR
                'right_ear': float — right eye EAR
                'avg_ear': float — average EAR
                'mar': float — mouth aspect ratio
                'face_detected': bool
                'landmarks': raw landmark list (or None)
                'annotated_frame': frame with landmark drawings
        """
        result = {
            'left_ear': 0.0,
            'right_ear': 0.0,
            'avg_ear': 0.0,
            'mar': 0.0,
            'face_detected': False,
            'landmarks': None,
            'annotated_frame': frame,
        }

        h, w, _ = frame.shape
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        rgb_frame.flags.writeable = False

        results = self.face_mesh.process(rgb_frame)

        if not results.multi_face_landmarks:
            return result

        face_landmarks = results.multi_face_landmarks[0]
        landmarks = face_landmarks.landmark
        result['face_detected'] = True
        result['landmarks'] = landmarks

        # ── Extract eye coordinates ──────────────────────────────────────
        left_eye_pts = self._get_landmarks_coords(
            landmarks, config.LEFT_EYE, w, h
        )
        right_eye_pts = self._get_landmarks_coords(
            landmarks, config.RIGHT_EYE, w, h
        )

        # ── Calculate EAR ────────────────────────────────────────────────
        left_ear = self.eye_aspect_ratio(left_eye_pts)
        right_ear = self.eye_aspect_ratio(right_eye_pts)
        avg_ear = (left_ear + right_ear) / 2.0

        result['left_ear'] = round(left_ear, 3)
        result['right_ear'] = round(right_ear, 3)
        result['avg_ear'] = round(avg_ear, 3)

        # ── Calculate MAR (yawn detection) ───────────────────────────────
        mouth_upper = self._get_landmarks_coords(
            landmarks, config.MOUTH_UPPER_INNER, w, h
        )
        mouth_lower = self._get_landmarks_coords(
            landmarks, config.MOUTH_LOWER_INNER, w, h
        )
        mouth_left = self._get_landmarks_coords(
            landmarks, [config.MOUTH_LEFT], w, h
        )[0]
        mouth_right = self._get_landmarks_coords(
            landmarks, [config.MOUTH_RIGHT], w, h
        )[0]

        mar = self.mouth_aspect_ratio(mouth_upper, mouth_lower, mouth_left, mouth_right)
        result['mar'] = round(mar, 3)

        # ── Draw bounding boxes around eyes on frame ────────────────────
        annotated = frame.copy()

        # Draw big green bounding box around left eye
        padding = 25  # Big padding around the eye region
        lx_min = int(left_eye_pts[:, 0].min()) - padding
        lx_max = int(left_eye_pts[:, 0].max()) + padding
        ly_min = int(left_eye_pts[:, 1].min()) - padding
        ly_max = int(left_eye_pts[:, 1].max()) + padding
        cv2.rectangle(annotated, (lx_min, ly_min), (lx_max, ly_max),
                      config.COLOR_GREEN, 1)

        # Draw big green bounding box around right eye
        rx_min = int(right_eye_pts[:, 0].min()) - padding
        rx_max = int(right_eye_pts[:, 0].max()) + padding
        ry_min = int(right_eye_pts[:, 1].min()) - padding
        ry_max = int(right_eye_pts[:, 1].max()) + padding
        cv2.rectangle(annotated, (rx_min, ry_min), (rx_max, ry_max),
                      config.COLOR_GREEN, 1)

        result['annotated_frame'] = annotated
        return result

    def release(self):
        """Release MediaPipe resources."""
        self.face_mesh.close()
