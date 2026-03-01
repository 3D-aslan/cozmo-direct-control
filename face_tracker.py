"""
Cozmo Face Tracker Module  (MediaPipe BlazeFace)

Importable FaceTracker class that runs face detection in a background thread.
Provides pause/resume for Ollama action overrides and start/stop for toggle control.

Usage:
    from face_tracker import FaceTracker
    tracker = FaceTracker(cli)
    tracker.start()       # begin tracking
    tracker.pause()       # temporarily stop (for animations)
    tracker.resume()      # resume tracking
    tracker.stop()        # fully stop tracking
    tracker.face_visible  # True if a face is currently detected

Can also be run standalone:  python face_tracker.py
"""

import pycozmo
import cv2
import numpy as np
import time
import threading
import os
import urllib.request

from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision as mp_vision
import mediapipe as mp


# ═══════════════════════════════════════════════════════════════════════════
#  SETTINGS
# ═══════════════════════════════════════════════════════════════════════════

TURN_SPEED      = 80.0    # max wheel speed (mm/s) for tracking turns
DEAD_ZONE       = 20      # pixels from center where Cozmo won't turn
HEAD_TRACK      = True    # also tilt head up/down to follow face
MIN_CONFIDENCE  = 0.7     # minimum detection confidence (0.0 – 1.0) # treshold
START_TRACKING_DELAY  = 0.5   # start tracking after N seconds
LOST_FACE_TIMEOUT     = 1.0   # if face lost for < N s, resume immediately
SHOW_CAMERA     = True    # show the 'Cozmo View' window (can be disabled when integrated)
UPSCALE         = 2       # display scale multiplier

MODEL_URL  = "https://storage.googleapis.com/mediapipe-models/face_detector/blaze_face_short_range/float16/latest/blaze_face_short_range.tflite"
MODEL_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "blaze_face_short_range.tflite")


# ═══════════════════════════════════════════════════════════════════════════
#  AUTO-DOWNLOAD MODEL
# ═══════════════════════════════════════════════════════════════════════════

def _ensure_model():
    """Download the BlazeFace model if it doesn't exist."""
    if os.path.exists(MODEL_PATH):
        return
    print(f"   ⬇  Downloading BlazeFace model...")
    urllib.request.urlretrieve(MODEL_URL, MODEL_PATH)
    print(f"   ✅  Model saved to {MODEL_PATH}")


# ═══════════════════════════════════════════════════════════════════════════
#  FACE TRACKER CLASS
# ═══════════════════════════════════════════════════════════════════════════

class FaceTracker:
    """
    Background face tracker for Cozmo.
    
    Runs a loop that:
      1. Grabs frames from Cozmo's camera (via pycozmo event handler)
      2. Detects faces using MediaPipe BlazeFace
      3. Sends proportional wheel/head commands to follow the largest face
    
    Can be paused (for Ollama animations) and toggled on/off.
    """

    def __init__(self, cli):
        self.cli = cli
        
        # State
        self._face_visible = False
        self._enabled = False          # tracking is active
        self._active = threading.Event()  # set = tracking runs, clear = paused
        self._running = False          # thread alive
        self._thread = None
        self._last_wheel_speed = 0.0   # For smooth stopping when face is lost
        self._first_seen_time = None   # Timestamp for tracking delay
        self._last_seen_time = None    # Timestamp when face was last visible
        
        # Frame storage (thread-safe)
        self._latest_frame = None
        self._frame_lock = threading.Lock()
        
        # MediaPipe detector
        _ensure_model()
        base_options = mp_python.BaseOptions(model_asset_path=MODEL_PATH)
        options = mp_vision.FaceDetectorOptions(
            base_options=base_options,
            min_detection_confidence=MIN_CONFIDENCE,
        )
        self._detector = mp_vision.FaceDetector.create_from_options(options)
        
        # Register camera handler
        cli.enable_camera(enable=True, color=True)
        cli.add_handler(pycozmo.event.EvtNewRawCameraImage, self._on_camera_image)
        
        # Camera is enabled here, but we don't move the head anymore
        # so Cozmo can stay in his current posture (e.g. sleeping).
        
        print("   📷 FaceTracker initialized (BlazeFace)")

    # ── Properties ────────────────────────────────────────────────────────

    @property
    def face_visible(self) -> bool:
        """True if a face is currently detected."""
        return self._face_visible

    @property
    def enabled(self) -> bool:
        """True if tracking is turned on."""
        return self._enabled

    # ── Control Methods ───────────────────────────────────────────────────

    def start(self):
        """Start face tracking (background thread)."""
        if self._running:
            return
        self._enabled = True
        self._running = True
        self._active.set()
        self._thread = threading.Thread(target=self._tracking_loop, daemon=True)
        self._thread.start()
        print("   👁  Face tracking ON")

    def stop(self):
        """Fully stop face tracking."""
        self._enabled = False
        self._running = False
        self._active.set()  # unblock the thread so it can exit
        if self._thread:
            self._thread.join(timeout=2.0)
            self._thread = None
        self._face_visible = False
        self._last_wheel_speed = 0.0
        # Stop any tracking motors
        self.cli.drive_wheels(0, 0)
        self.cli.move_head(0.0)
        print("   👁  Face tracking OFF")

    def pause(self):
        """Temporarily pause tracking (e.g. during Ollama animations)."""
        self._active.clear()
        self._last_wheel_speed = 0.0
        # Stop tracking motors immediately
        self.cli.drive_wheels(0, 0)
        self.cli.move_head(0.0)

    def resume(self):
        """Resume tracking after a pause."""
        if self._enabled:
            self._active.set()

    def cleanup(self):
        """Release resources."""
        self.stop()
        try:
            self._detector.close()
        except Exception:
            pass
        cv2.destroyAllWindows()

    # ── Camera Handler ────────────────────────────────────────────────────

    def _on_camera_image(self, cli, image):
        """Called by pycozmo whenever a new camera frame arrives."""
        frame = np.array(image)
        frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
        with self._frame_lock:
            self._latest_frame = frame

    # ── Tracking Loop ─────────────────────────────────────────────────────

    def _tracking_loop(self):
        """Background thread: detect faces and steer Cozmo."""
        while self._running:
            # Wait until tracking is active (blocks if paused)
            self._active.wait(timeout=0.5)
            if not self._running:
                break
            if not self._active.is_set():
                continue

            # Grab latest frame
            with self._frame_lock:
                frame = self._latest_frame.copy() if self._latest_frame is not None else None

            if frame is None:
                time.sleep(0.05)
                continue

            # Detect and track
            display_frame = self._detect_and_track(frame)

            # Show camera window if enabled
            if SHOW_CAMERA and display_frame is not None:
                if UPSCALE > 1:
                    display_frame = cv2.resize(display_frame, None, fx=UPSCALE, fy=UPSCALE,
                                               interpolation=cv2.INTER_NEAREST)
                cv2.imshow("Cozmo View", display_frame)
                cv2.waitKey(1)

            time.sleep(0.03)  # ~30 FPS

    def _detect_and_track(self, frame):
        """Detect faces and send tracking commands. Returns annotated frame."""
        h, w = frame.shape[:2]
        center_x = w // 2
        center_y = h // 2

        # Convert for MediaPipe
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)

        # Detect
        try:
            result = self._detector.detect(mp_image)
            detections = result.detections
        except Exception:
            detections = []

        if detections:
            now = time.time()
            # If we saw a face very recently, skip the startup delay
            recently_seen = (self._last_seen_time is not None and (now - self._last_seen_time) < LOST_FACE_TIMEOUT)
            
            if self._first_seen_time is None:
                if recently_seen:
                    # Fake the start time so it's already past the delay
                    self._first_seen_time = now - START_TRACKING_DELAY
                else:
                    self._first_seen_time = now
            
            self._face_visible = True
            self._last_seen_time = now
            
            # Check delay
            elapsed = now - self._first_seen_time
            is_ready = elapsed >= START_TRACKING_DELAY

            # Largest face
            largest = max(detections, key=lambda d: d.bounding_box.width * d.bounding_box.height)
            bbox = largest.bounding_box
            x, y, fw, fh = bbox.origin_x, bbox.origin_y, bbox.width, bbox.height
            confidence = largest.categories[0].score

            # Draw
            cv2.rectangle(frame, (x, y), (x + fw, y + fh), (0, 255, 0), 2)
            cv2.putText(frame, f"{confidence:.0%}", (x, y - 8),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 255, 0), 1)

            # Other faces in blue
            for det in detections:
                if det is not largest:
                    b = det.bounding_box
                    cv2.rectangle(frame, (b.origin_x, b.origin_y),
                                  (b.origin_x + b.width, b.origin_y + b.height),
                                  (255, 180, 0), 1)

            face_cx = x + fw // 2
            face_cy = y + fh // 2
            cv2.circle(frame, (face_cx, face_cy), 4, (0, 255, 0), -1)

            offset_x = face_cx - center_x
            offset_y = face_cy - center_y
            cv2.line(frame, (center_x, center_y), (face_cx, center_y), (255, 0, 0), 2)

            # Horizontal tracking (wheels)
            if is_ready and abs(offset_x) > DEAD_ZONE:
                speed = (offset_x / center_x) * TURN_SPEED
                self._last_wheel_speed = speed
                self.cli.drive_wheels(speed, -speed)
            else:
                self._last_wheel_speed = 0.0
                self.cli.drive_wheels(0, 0)

            # Vertical tracking (head)
            if is_ready and HEAD_TRACK and abs(offset_y) > DEAD_ZONE:
                head_speed = -(offset_y / center_y) * 2.0
                head_speed = max(-5.0, min(5.0, head_speed))
                self.cli.move_head(head_speed)
            elif HEAD_TRACK:
                self.cli.move_head(0.0)

            status_txt = f"Tracking" if is_ready else f"Ready in {max(0, START_TRACKING_DELAY-elapsed):.1f}s"
            cv2.putText(frame, f"{status_txt}  offset:{offset_x}px  [{len(detections)} faces]",
                        (5, h - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (0, 255, 0), 1)
        else:
            self._face_visible = False
            self._first_seen_time = None
            
            # Decay wheel speed to smoothly stop (allows looking beyond bounds)
            if abs(self._last_wheel_speed) > 6.0:
                self._last_wheel_speed *= 0.96  # Decay factor: lower = stops faster, higher = spins longer
                self.cli.drive_wheels(self._last_wheel_speed, -self._last_wheel_speed)
            else:
                self._last_wheel_speed = 0.0
                self.cli.drive_wheels(0, 0)

            if HEAD_TRACK:
                self.cli.move_head(0.0)
            cv2.putText(frame, "No face detected", (5, h - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 0, 255), 1)

        # Center crosshair
        cv2.line(frame, (center_x - 10, center_y), (center_x + 10, center_y), (0, 0, 255), 1)
        cv2.line(frame, (center_x, center_y - 10), (center_x, center_y + 10), (0, 0, 255), 1)

        return frame


# ═══════════════════════════════════════════════════════════════════════════
#  STANDALONE MODE  (python face_tracker.py)
# ═══════════════════════════════════════════════════════════════════════════

def main():
    print("=" * 55)
    print("  COZMO FACE TRACKER  (standalone)")
    print("  Press 'q' in the Cozmo View window to exit.")
    print("=" * 55)

    try:
        with pycozmo.connect() as cli:
            print("--- Connected to Cozmo ---")
            tracker = FaceTracker(cli)
            tracker.start()

            print("   Press 'q' to quit...")
            while True:
                key = cv2.waitKey(100) & 0xFF
                if key == ord('q'):
                    break

            tracker.cleanup()
            print("\n--- Face tracker stopped ---")

    except pycozmo.exception.ConnectionTimeout:
        print("ERROR: Could not connect to Cozmo.")
    except Exception as e:
        print(f"ERROR: {e}")
        import traceback
        traceback.print_exc()
    finally:
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
