"""
Direct Drive — Real-time Keyboard + Mouse Control for Cozmo

Position-based control: mouse displacement = position change,
regardless of mouse speed (like an FPS game).

Controls:
    WASD        Move / Turn
    Shift       Speed boost (turbo)
    Mouse X     Turn amount (position-based, like FPS)
    Mouse Y     Head tilt amount (position-based)
    Scroll      Arm / Lift position
    Space       Emergency stop
    ESC         Release mouse / re-grab / quit (double-tap to quit)

    1 / 2       Decrease / Increase  Mouse X (turn) sensitivity
    3 / 4       Decrease / Increase  Mouse Y (head) sensitivity
    5 / 6       Decrease / Increase  Scroll  (arm)  sensitivity

Usage:
    1. Connect to Cozmo's Wi-Fi
    2. python direct_drive.py
"""

import sys
import os
import time
import math
import json
import struct
import threading

import pygame
import pyaudio
import numpy as np

# Add parent directory to path so we can import pycozmo from the local install
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pycozmo
from pycozmo import protocol_encoder
from pycozmo.audio import u_law_encoding

# ═══════════════════════════════════════════════════════════════════════════
# CONSTANTS
# ═══════════════════════════════════════════════════════════════════════════

# -- Wheel speeds (mm/s) --
NORMAL_SPEED    = 100.0     # base forward/backward speed
TURBO_SPEED     = 600.0     # shift held speed (MAX_WHEEL_SPEED)
TURN_SPEED      = 80.0      # key-based turn differential

# -- Robot geometry --
TRACK_WIDTH_MM  = 45.0      # distance between wheels (from pycozmo robot.py)

# -- Mouse sensitivity defaults (POSITION-BASED) --
# These are now: how many radians/mm per pixel of mouse movement
DEFAULT_MOUSE_TURN_SENS  = 0.003   # radians of turn per pixel of mouse dx
DEFAULT_MOUSE_HEAD_SENS  = 0.003   # radians of head angle per pixel of mouse dy
DEFAULT_SCROLL_SENS      = 5.0     # mm of lift height per scroll tick
MOUSE_DEADZONE           = 1       # pixels of mouse movement to ignore

# -- Sensitivity adjustment --
SENS_STEP_TURN   = 0.001   # how much +/- changes turn sensitivity
SENS_STEP_HEAD   = 0.001   # how much +/- changes head sensitivity
SENS_STEP_SCROLL = 1.0     # how much +/- changes scroll sensitivity
SENS_MIN         = 0.0005  # minimum sensitivity (don't go to zero)

# -- Head limits (radians) --
HEAD_MIN = math.radians(-25.0)
HEAD_MAX = math.radians(44.5)

# -- Lift/Arm limits (mm) --
LIFT_MIN = 32
LIFT_MAX = 92

# -- Turn control --
TURN_PROPORTIONAL_GAIN = 8.0   # how aggressively to consume turn accumulator
TURN_MIN_SPEED = 15.0          # minimum wheel differential to overcome friction
KEY_TURN_RATE  = 1.5           # radians/second of turn from A/D keys

# -- Display --
WINDOW_W = 640
WINDOW_H = 1000
FPS      = 60

# Colors
BG_COLOR        = (18, 18, 24)
PANEL_COLOR     = (30, 30, 42)
ACCENT          = (0, 200, 150)
ACCENT_DIM      = (0, 100, 75)
TEXT_COLOR       = (220, 220, 230)
TEXT_DIM         = (120, 120, 140)
BAR_BG          = (50, 50, 65)
WARN_COLOR      = (255, 80, 80)
TURBO_COLOR     = (255, 180, 0)
SENS_COLOR      = (100, 160, 255)

# Settings file path (save/load sensitivity)
SETTINGS_FILE = os.path.join(os.path.dirname(__file__), "settings.json")


# ═══════════════════════════════════════════════════════════════════════════
# SENSITIVITY SETTINGS
# ═══════════════════════════════════════════════════════════════════════════

class SensitivitySettings:
    """Manages adjustable sensitivity values with save/load."""

    def __init__(self):
        self.mouse_turn = DEFAULT_MOUSE_TURN_SENS
        self.mouse_head = DEFAULT_MOUSE_HEAD_SENS
        self.scroll     = DEFAULT_SCROLL_SENS
        
        # Voice Settings
        self.v_pitch = 1.3
        self.v_mod = 50.0
        self.v_vol = 1.5
        
        self.load()

    def adjust_turn(self, delta):
        self.mouse_turn = max(SENS_MIN, self.mouse_turn + delta)
        self.save()

    def adjust_head(self, delta):
        self.mouse_head = max(SENS_MIN, self.mouse_head + delta)
        self.save()

    def adjust_scroll(self, delta):
        self.scroll = max(SENS_MIN, self.scroll + delta)
        self.save()

    def adjust_v_pitch(self, delta):
        self.v_pitch = max(0.5, self.v_pitch + delta)
        self.save()

    def adjust_v_mod(self, delta):
        self.v_mod = max(0.0, self.v_mod + delta)
        self.save()

    def adjust_v_vol(self, delta):
        self.v_vol = max(0.0, self.v_vol + delta)
        self.save()

    def save(self):
        try:
            data = {
                "mouse_turn": round(self.mouse_turn, 4),
                "mouse_head": round(self.mouse_head, 4),
                "scroll": round(self.scroll, 2),
                "v_pitch": round(self.v_pitch, 2),
                "v_mod": round(self.v_mod, 1),
                "v_vol": round(self.v_vol, 1),
            }
            with open(SETTINGS_FILE, "w") as f:
                json.dump(data, f, indent=2)
        except Exception:
            pass

    def load(self):
        try:
            with open(SETTINGS_FILE, "r") as f:
                data = json.load(f)
            self.mouse_turn = data.get("mouse_turn", self.mouse_turn)
            self.mouse_head = data.get("mouse_head", self.mouse_head)
            self.scroll     = data.get("scroll", self.scroll)
            self.v_pitch    = data.get("v_pitch", self.v_pitch)
            self.v_mod      = data.get("v_mod", self.v_mod)
            self.v_vol      = data.get("v_vol", self.v_vol)
        except Exception:
            pass


# ═══════════════════════════════════════════════════════════════════════════
# HUD RENDERER
# ═══════════════════════════════════════════════════════════════════════════

class HUD:
    """Renders a heads-up display showing current motor states."""

    def __init__(self, surface):
        self.surface = surface
        pygame.font.init()
        self.font_big   = pygame.font.SysFont("Consolas", 22, bold=True)
        self.font_med   = pygame.font.SysFont("Consolas", 16)
        self.font_small = pygame.font.SysFont("Consolas", 13)

    def draw(self, state, sens):
        self.surface.fill(BG_COLOR)

        # Title bar
        pygame.draw.rect(self.surface, PANEL_COLOR, (0, 0, WINDOW_W, 48))
        title = self.font_big.render("COZMO DIRECT DRIVE", True, ACCENT)
        self.surface.blit(title, (20, 12))

        # Connection status
        conn_text = "CONNECTED" if state["connected"] else "DISCONNECTED"
        conn_color = ACCENT if state["connected"] else WARN_COLOR
        conn = self.font_med.render(conn_text, True, conn_color)
        self.surface.blit(conn, (WINDOW_W - conn.get_width() - 20, 14))

        # Turbo indicator
        if state["turbo"]:
            turbo = self.font_med.render("TURBO", True, TURBO_COLOR)
            self.surface.blit(turbo, (WINDOW_W // 2 - turbo.get_width() // 2, 14))

        # Mic indicator
        if state.get("mic_active", False):
            mic_lbl = self.font_med.render("MIC", True, WARN_COLOR)
            self.surface.blit(mic_lbl, (WINDOW_W - mic_lbl.get_width() - 20, 30))

        # -- Camera Feed --
        cam_y = 55
        cam_h = 480
        if state.get("camera_surface"):
            # Upscale 320x240 to 640x480
            big_cam = pygame.transform.scale(state["camera_surface"], (640, 480))
            self.surface.blit(big_cam, (0, cam_y))
        else:
            # Placeholder box
            cam_rect = pygame.Rect(0, cam_y, 640, cam_h)
            pygame.draw.rect(self.surface, PANEL_COLOR, cam_rect)
            wait_lbl = self.font_small.render("WAITING FOR CAMERA...", True, TEXT_DIM)
            self.surface.blit(wait_lbl, (cam_rect.centerx - wait_lbl.get_width()//2, cam_rect.centery))

        # Offset downward for everything else
        y = cam_y + cam_h + 15

        # -- Speed bars -- -----BARS------------------------------------
        self._draw_bar(y, "L WHEEL", state["left_speed"], 400, "mm/s", symmetric=True)
        y += 50
        self._draw_bar(y, "R WHEEL", state["right_speed"], 400, "mm/s", symmetric=True)
        y += 50
        self._draw_bar(y, "HEAD", math.degrees(state["head_angle"]), 44.5, "deg",
                       min_val=-25, symmetric=True)
        y += 50
        self._draw_bar(y, "ARM", state["lift_height"], 0.8, "mm",
                       min_val=-0.2, symmetric=False)

        y += 55

        # -- Sensitivity panel --
        pygame.draw.rect(self.surface, PANEL_COLOR, (0, y, WINDOW_W, 80), border_radius=0)
        lbl = self.font_med.render("SENSITIVITY", True, SENS_COLOR)
        self.surface.blit(lbl, (20, y + 5))

        sy = y + 28
        sens_items = [
            ("Turn X:", sens.mouse_turn, "turn_x"),
            ("Head Y:", sens.mouse_head, "head_y"),
            ("Scroll:", sens.scroll, "scroll"),
        ]
        
        sx = 30
        self.button_rects = {} # Stores screen rects for buttons: {id: Rect}

        for label, val, key in sens_items:
            # Label
            l = self.font_small.render(label, True, TEXT_DIM)
            self.surface.blit(l, (sx, sy))
            
            # Value
            if key == "scroll":
                val_str = f"{val:.1f}"
            else:
                val_str = f"{val:.4f}"
            v = self.font_small.render(val_str, True, SENS_COLOR)
            
            # Draw [-] button
            minus_rect = pygame.Rect(sx + l.get_width() + 5, sy - 4, 24, 24)
            pygame.draw.rect(self.surface, BAR_BG, minus_rect, border_radius=4)
            m_text = self.font_med.render("-", True, TEXT_COLOR)
            self.surface.blit(m_text, (minus_rect.centerx - m_text.get_width()//2, minus_rect.centery - m_text.get_height()//2 - 2))
            self.button_rects[f"{key}_minus"] = minus_rect

            # Value centered between buttons
            v_x = minus_rect.right + 10
            self.surface.blit(v, (v_x, sy))

            # Draw [+] button
            plus_rect = pygame.Rect(v_x + v.get_width() + 10, sy - 4, 24, 24)
            pygame.draw.rect(self.surface, BAR_BG, plus_rect, border_radius=4)
            p_text = self.font_med.render("+", True, TEXT_COLOR)
            self.surface.blit(p_text, (plus_rect.centerx - p_text.get_width()//2, plus_rect.centery - p_text.get_height()//2 - 2))
            self.button_rects[f"{key}_plus"] = plus_rect
            
            sx = plus_rect.right + 40

        y += 85

        # -- Voice Settings Panel --
        pygame.draw.rect(self.surface, PANEL_COLOR, (0, y, WINDOW_W, 80), border_radius=0)
        lbl2 = self.font_med.render("VOICE ROBOT FILTER (Hold C)", True, SENS_COLOR)
        self.surface.blit(lbl2, (20, y + 5))

        sy = y + 28
        voice_items = [
            ("Pitch:", sens.v_pitch, "v_pitch"),
            ("Mod(Hz):", sens.v_mod, "v_mod"),
            ("Vol:", sens.v_vol, "v_vol"),
        ]
        
        sx = 30
        for label, val, key in voice_items:
            l = self.font_small.render(label, True, TEXT_DIM)
            self.surface.blit(l, (sx, sy))
            val_str = f"{val:.1f}"
            v = self.font_small.render(val_str, True, SENS_COLOR)
            
            minus_rect = pygame.Rect(sx + l.get_width() + 5, sy - 4, 24, 24)
            pygame.draw.rect(self.surface, BAR_BG, minus_rect, border_radius=4)
            m_text = self.font_med.render("-", True, TEXT_COLOR)
            self.surface.blit(m_text, (minus_rect.centerx - m_text.get_width()//2, minus_rect.centery - m_text.get_height()//2 - 2))
            self.button_rects[f"{key}_minus"] = minus_rect

            v_x = minus_rect.right + 10
            self.surface.blit(v, (v_x, sy))

            plus_rect = pygame.Rect(v_x + v.get_width() + 10, sy - 4, 24, 24)
            pygame.draw.rect(self.surface, BAR_BG, plus_rect, border_radius=4)
            p_text = self.font_med.render("+", True, TEXT_COLOR)
            self.surface.blit(p_text, (plus_rect.centerx - p_text.get_width()//2, plus_rect.centery - p_text.get_height()//2 - 2))
            self.button_rects[f"{key}_plus"] = plus_rect
            
            sx = plus_rect.right + 40

        y += 85

        # -- Control hints area (Capture Zone) --
        self.capture_zone = pygame.Rect(0, y, WINDOW_W, WINDOW_H - y)
        pygame.draw.rect(self.surface, (25, 25, 35), self.capture_zone)
        hints = [
            "WASD: Move",
            "Mouse: Look",
            "Shift: Turbo",
            "ESC: Release",
        ]
        hx = 20
        for hint in hints:
            h = self.font_small.render(hint, True, TEXT_DIM)
            self.surface.blit(h, (hx, y + 12))
            hx += h.get_width() + 20

        # Mouse capture status (in the capture zone)
        status_text = "DRIVE MODE ACTIVE (ESC to release)" if state["mouse_grabbed"] else "CLICK HERE TO START DRIVING"
        status_color = ACCENT if state["mouse_grabbed"] else TEXT_COLOR
        status = self.font_med.render(status_text, True, status_color)
        self.surface.blit(status, (WINDOW_W // 2 - status.get_width() // 2, self.capture_zone.centery + 10))

    def _draw_bar(self, y, label, value, max_val, unit, min_val=0, symmetric=False):
        """Draw a labeled horizontal bar."""
        # Label
        lbl = self.font_med.render(label, True, TEXT_COLOR)
        self.surface.blit(lbl, (20, y))

        # Value text
        val_text = f"{value:+.1f} {unit}" if symmetric else f"{value:.1f} {unit}"
        val = self.font_med.render(val_text, True, ACCENT)
        self.surface.blit(val, (WINDOW_W - val.get_width() - 20, y))

        # Bar background
        bar_x = 120
        bar_w = WINDOW_W - 260
        bar_h = 14
        bar_y = y + 22
        pygame.draw.rect(self.surface, BAR_BG, (bar_x, bar_y, bar_w, bar_h), border_radius=4)

        # Bar fill
        if symmetric:
            center = bar_x + bar_w // 2
            total_range = max_val - min_val if min_val != 0 else max_val * 2
            if min_val != 0:
                ratio = (value - min_val) / total_range
                fill_x = bar_x
                fill_w = int(bar_w * ratio)
            else:
                ratio = value / max_val if max_val != 0 else 0
                ratio = max(-1.0, min(1.0, ratio))
                fill_w = int(abs(ratio) * (bar_w // 2))
                if ratio >= 0:
                    fill_x = center
                else:
                    fill_x = center - fill_w
            color = WARN_COLOR if abs(value) > max_val * 0.9 else ACCENT
            pygame.draw.rect(self.surface, color, (fill_x, bar_y, fill_w, bar_h), border_radius=4)
            pygame.draw.line(self.surface, TEXT_DIM, (center, bar_y - 2), (center, bar_y + bar_h + 2), 1)
        else:
            ratio = abs(value) / max_val if max_val != 0 else 0
            ratio = min(1.0, ratio)
            fill_w = int(bar_w * ratio)
            color = TURBO_COLOR if abs(value) > max_val * 0.85 else ACCENT
            if value >= 0:
                pygame.draw.rect(self.surface, color, (bar_x, bar_y, fill_w, bar_h), border_radius=4)
            else:
                pygame.draw.rect(self.surface, WARN_COLOR,
                                 (bar_x + bar_w - fill_w, bar_y, fill_w, bar_h), border_radius=4)


# ═══════════════════════════════════════════════════════════════════════════
# COZMO CONTROLLER
# ═══════════════════════════════════════════════════════════════════════════

class CozmoDriver:
    """Manages the pycozmo connection and sends motor commands."""

    def __init__(self):
        self.cli = None
        self.connected = False
        self._last_lw = 0.0
        self._last_rw = 0.0
        self._last_head_target = None
        self._last_lift_target = None
        # Track current state from telemetry
        self.head_angle = 0.0    # radians, from robot
        self.lift_height = 32.0  # mm, from robot
        # Camera surface safely updated by PyCozmo's background thread
        self.camera_surface = None

    def _on_camera_image(self, cli, image):
        """Handle new camera images from robot."""
        try:
            # Convert PIL Image to Pygame Surface
            im = image.convert('RGB')
            raw_str = im.tobytes("raw", 'RGB')
            self.camera_surface = pygame.image.fromstring(raw_str, im.size, 'RGB')
        except Exception as e:
            pass

    def connect(self):
        """Connect to Cozmo in a background-friendly way."""
        try:
            self.cli = pycozmo.Client()
            self.cli.start()
            self.cli.connect()
            self.cli.wait_for_robot()

            # Subscribe to robot state for telemetry
            self.cli.add_handler(pycozmo.event.EvtRobotStateUpdated, self._on_state)

            # Enable and listen for camera
            self.cli.add_handler(pycozmo.event.EvtNewRawCameraImage, self._on_camera_image)
            self.cli.enable_camera(enable=True, color=True)

            # Disable cliff stop for more freedom (be careful on tables!)
            pkt = protocol_encoder.EnableStopOnCliff(enable=False)
            self.cli.conn.send(pkt)

            self.connected = True
            print("[CozmoDriver] Connected!")
            return True
        except Exception as e:
            print(f"[CozmoDriver] Connection failed: {e}")
            self.connected = False
            return False

    def _on_state(self, cli):
        """Receive robot state telemetry at ~30 Hz."""
        self.head_angle = cli.head_angle.radians
        self.lift_height = cli.lift_position.height.mm

    def drive_wheels(self, left_speed, right_speed):
        """Set wheel speeds (mm/s). Only sends if changed."""
        if not self.connected:
            return
        lw = round(left_speed, 1)
        rw = round(right_speed, 1)
        if lw == self._last_lw and rw == self._last_rw:
            return
        self._last_lw = lw
        self._last_rw = rw
        
        # Use extremely high acceleration (10,000 mm/s^2) for snappier wheel response
        # This ensures Cozmo stops instantly when you release the keys, even from 600 mm/s
        self.cli.drive_wheels(lwheel_speed=lw, rwheel_speed=rw,
                              lwheel_acc=10000.0, rwheel_acc=10000.0)

    def set_head_target(self, angle_rad, max_speed=90.0):
        """Position-target head control. Firmware interpolates to angle."""
        if not self.connected:
            return
        angle = max(HEAD_MIN, min(HEAD_MAX, angle_rad))
        angle_r = round(angle, 3)
        if angle_r == self._last_head_target:
            return
        self._last_head_target = angle_r
        # Speed must be at least 1.0 to avoid getting stuck
        speed = max(1.0, float(max_speed))
        self.cli.set_head_angle(angle_r, max_speed=speed, accel=speed * 14)

    def set_lift_target(self, height_mm, max_speed=90.0):
        """Position-target lift control. Firmware interpolates to height."""
        if not self.connected:
            return
        height = max(LIFT_MIN, min(LIFT_MAX, height_mm))
        height_r = round(height, 1)
        if height_r == self._last_lift_target:
            return
        self._last_lift_target = height_r
        speed = max(1.0, float(max_speed))
        # High acceleration multiplier to make arm snap to target
        self.cli.set_lift_height(height_r, max_speed=speed, accel=speed * 4)

    def stop_all(self):
        """Emergency stop all motors."""
        if self.connected:
            self.cli.stop_all_motors()
            self._last_lw = 0.0
            self._last_rw = 0.0
            self._last_head_target = None
            self._last_lift_target = None

    def disconnect(self):
        """Clean disconnect."""
        if self.connected:
            self.stop_all()
            time.sleep(0.1)
            self.cli.disconnect()
            self.cli.stop()
            self.connected = False
            print("[CozmoDriver] Disconnected.")


# ═══════════════════════════════════════════════════════════════════════════
# INPUT PROCESSOR
# ═══════════════════════════════════════════════════════════════════════════

class InputProcessor:
    """Processes keyboard + mouse input into position-based motor commands."""

    def __init__(self, sens, initial_head=0.0, initial_lift=32.0):
        self.sens = sens
        # Position targets
        self.target_head_angle = initial_head   # radians (accumulated from mouse Y)
        self.target_lift_height = initial_lift  # mm (accumulated from scroll)
        # Turn accumulator (radians of turn remaining)
        self.turn_accumulator = 0.0
        # Dynamic speed tracking
        self.head_speed_cmd = 10.0
        self.lift_speed_cmd = 10.0
        # Keyboard state
        self.forward = 0.0      # -1.0 to 1.0
        self.turn_key = 0.0     # -1.0 to 1.0  (A/D keys)
        self.turbo = False

    def process_keys(self, keys, dt):
        """Read current keyboard state."""
        self.turbo = keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT]

        # Forward / Backward
        if keys[pygame.K_w]:
            self.forward = 1.0
        elif keys[pygame.K_s]:
            self.forward = -1.0
        else:
            self.forward = 0.0

        # Turn (keys) — A = turn left, D = turn right
        # Keys add to turn accumulator continuously (like holding a joystick)
        if keys[pygame.K_a]:
            self.turn_accumulator -= KEY_TURN_RATE * dt   # turn left (negative = left)
        elif keys[pygame.K_d]:
            self.turn_accumulator += KEY_TURN_RATE * dt   # turn right (positive = right)

    def process_mouse(self, dx, dy, dt):
        """Process mouse relative motion into position deltas."""
        # Turn from mouse X — mouse right = positive dx = turn right (positive accumulator)
        self.turn_accumulator += dx * self.sens.mouse_turn  # radians

        # Head from mouse Y — mouse up = negative dy = head up (positive angle)
        delta_head = (-dy) * self.sens.mouse_head
        if delta_head != 0:
            self.target_head_angle += delta_head
            # Clamp to head limits
            self.target_head_angle = max(HEAD_MIN, min(HEAD_MAX, self.target_head_angle))
            # Calculate how fast we are asking the head to move (rad/s), add a base speed
            self.head_speed_cmd = min(15.0, max(5.0, abs(delta_head) / dt))
        else:
            self.head_speed_cmd = 5.0

    def process_scroll(self, scroll_y, dt):
        """Process mouse scroll into lift position delta."""
        if scroll_y != 0:
            delta_lift = scroll_y * self.sens.scroll
            self.target_lift_height += delta_lift  # mm
            self.target_lift_height = max(LIFT_MIN, min(LIFT_MAX, self.target_lift_height))
            self.lift_speed_cmd = min(50.0, max(10.0, abs(delta_lift) / dt))
        else:
            self.lift_speed_cmd = 10.0

    def get_wheel_speeds(self, dt):
        """Compute wheel speeds from forward input + turn accumulator."""
        base = TURBO_SPEED if self.turbo else NORMAL_SPEED

        # Forward component
        fwd = self.forward * base

        # Turn component from accumulator (proportional controller)
        # turn_accumulator is in radians. Convert to wheel speed differential.
        if abs(self.turn_accumulator) > 0.001:  # ~0.06 degrees
            # Compute desired turn speed (rad/s) using P-gain
            turn_rate = self.turn_accumulator * TURN_PROPORTIONAL_GAIN  # rad/s

            # Convert angular rate to wheel speed differential
            # angular_velocity = (right - left) / TRACK_WIDTH
            # So wheel_diff = angular_velocity * TRACK_WIDTH / 2
            turn_speed = turn_rate * TRACK_WIDTH_MM / 2.0

            # Apply minimum speed floor to overcome friction
            if 0 < abs(turn_speed) < TURN_MIN_SPEED:
                turn_speed = TURN_MIN_SPEED * (1 if turn_speed > 0 else -1)

            # Clamp wheel differential to max
            turn_speed = max(-TURBO_SPEED, min(TURBO_SPEED, turn_speed))

            # Consume from accumulator based on actual commanded turn
            actual_angular_vel = (turn_speed * 2.0) / TRACK_WIDTH_MM  # rad/s
            self.turn_accumulator -= actual_angular_vel * dt
        else:
            turn_speed = 0.0
            self.turn_accumulator = 0.0

        # Differential drive
        left  = fwd + turn_speed   # positive turn_speed = turn right = left wheel faster
        right = fwd - turn_speed

        # Preserve turn differential if we hit maximum speed boundaries
        max_spd = TURBO_SPEED
        
        if left > max_spd:
            right -= (left - max_spd)
            left = max_spd
        elif left < -max_spd:
            right += (-max_spd - left)
            left = -max_spd
            
        if right > max_spd:
            left -= (right - max_spd)
            right = max_spd
        elif right < -max_spd:
            left += (-max_spd - right)
            right = -max_spd

        # Final safety clamp
        left  = max(-max_spd, min(max_spd, left))
        right = max(-max_spd, min(max_spd, right))

        return left, right

    def reset(self):
        """Emergency stop — zero all accumulators."""
        self.forward = 0
        self.turn_accumulator = 0.0


# ═══════════════════════════════════════════════════════════════════════════
# VOICE PASSTHROUGH  (Hold C to talk through Cozmo's speaker)
# ═══════════════════════════════════════════════════════════════════════════

class VoicePassthrough:
    """
    Streams microphone audio to Cozmo's speaker in near-real-time.
    Records at 22050Hz 16-bit mono, converts to µ-law OutputAudio packets,
    and pushes them into the anim_controller's speech queue.
    """
    RATE = 22050
    CHANNELS = 1
    FORMAT = pyaudio.paInt16       # 16-bit signed PCM
    CHUNK = 744 * 2                # ~1488 samples ≈ 2 OutputAudio packets ≈ 67ms

    def __init__(self, sens):
        self.sens = sens
        self._pa = pyaudio.PyAudio()
        self._stream = None
        self._running = False
        self._thread = None

    @property
    def active(self):
        return self._running

    def start(self, cli):
        """Begin streaming mic → Cozmo speaker."""
        if self._running:
            return
        self._running = True
        self._cli = cli
        try:
            self._stream = self._pa.open(
                format=self.FORMAT,
                channels=self.CHANNELS,
                rate=self.RATE,
                input=True,
                frames_per_buffer=self.CHUNK,
            )
            self._thread = threading.Thread(target=self._loop, daemon=True)
            self._thread.start()
        except Exception as e:
            print(f"[VoicePassthrough] Mic open failed: {e}")
            self._running = False

    def _apply_dsp(self, pcm_bytes):
        """Apply explicit DSP robotic effects in real time."""
        samples = np.frombuffer(pcm_bytes, dtype=np.int16).astype(np.float32)
        
        # 1. Granular Pitch Shift (Dalek/Robotic overtone generator)
        pitch = self.sens.v_pitch
        if pitch != 1.0:
            grain_size = 512
            out = np.zeros_like(samples)
            for i in range(0, len(samples), grain_size):
                grain = samples[i:i+grain_size]
                indices = np.arange(0, len(grain), pitch)
                if len(indices) == 0: continue
                resampled = np.interp(indices, np.arange(len(grain)), grain)
                if len(resampled) > 0:
                    # Tiling the resampled grain creates classic 8-bit robotic buzzing
                    reps = int(np.ceil(len(grain) / len(resampled)))
                    out[i:i+len(grain)] = np.tile(resampled, reps)[:len(grain)]
            samples = out
            
        # 2. Ring Modulation (Tremolo effect)
        mod_freq = self.sens.v_mod
        if mod_freq > 0:
            t = np.arange(len(samples)) / self.RATE
            modulation = (1.0 + np.sin(2 * np.pi * mod_freq * t)) / 2.0
            samples = samples * modulation
            
        # 3. Volume
        samples = samples * self.sens.v_vol
        
        np.clip(samples, -32767, 32767, out=samples)
        return samples.astype(np.int16).tobytes()

    def _pcm_to_packets(self, pcm_bytes):
        """Convert raw 16-bit PCM bytes into OutputAudio packets (744 µ-law samples each)."""
        # Apply robotic filters first
        pcm_bytes = self._apply_dsp(pcm_bytes)
        
        # Unpack 16-bit samples
        n_samples = len(pcm_bytes) // 2
        samples = struct.unpack(f'{n_samples}h', pcm_bytes)

        packets = []
        for offset in range(0, n_samples, 744):
            chunk = samples[offset:offset + 744]
            out = bytearray(744)
            for i, s in enumerate(chunk):
                out[i] = u_law_encoding(s)
            # Pad remainder with silence (µ-law silence = 0xFF)
            for i in range(len(chunk), 744):
                out[i] = 0xFF
            pkt = protocol_encoder.OutputAudio(samples=out)
            packets.append(pkt)
        return packets

    def _loop(self):
        """Background thread: read mic → encode → push to Cozmo."""
        while self._running:
            try:
                pcm_data = self._stream.read(self.CHUNK, exception_on_overflow=False)
                pkts = self._pcm_to_packets(pcm_data)
                # Push directly into the anim controller's speech queue
                with self._cli.anim_controller.speech_lock:
                    self._cli.anim_controller.speech_queue.extend(pkts)
            except Exception:
                break

    def stop(self):
        """Stop streaming."""
        self._running = False
        if self._stream:
            try:
                self._stream.stop_stream()
                self._stream.close()
            except Exception:
                pass
            self._stream = None

    def cleanup(self):
        """Release PyAudio resources."""
        self.stop()
        self._pa.terminate()


# ═══════════════════════════════════════════════════════════════════════════
# MAIN APP
# ═══════════════════════════════════════════════════════════════════════════

def main():
    pygame.init()
    screen = pygame.display.set_mode((WINDOW_W, WINDOW_H))
    pygame.display.set_caption("Cozmo Direct Drive")
    clock = pygame.time.Clock()

    sens = SensitivitySettings()
    hud = HUD(screen)
    driver = CozmoDriver()
    inp = InputProcessor(sens, initial_head=0.0, initial_lift=32.0)
    mic = VoicePassthrough(sens)

    state = {
        "connected": False,
        "left_speed": 0.0,
        "right_speed": 0.0,
        "head_angle": 0.0,
        "lift_height": 32.0,
        "turbo": False,
        "mouse_grabbed": False,
        "mic_active": False,
        "camera_surface": None,
    }

    running = True
    mouse_grabbed = False
    esc_time = 0.0  # for double-ESC quit

    def connect_bg():
        if driver.connect():
            state["connected"] = True
            # Initialize targets from actual robot state
            inp.target_head_angle = driver.head_angle
            inp.target_lift_height = driver.lift_height

    threading.Thread(target=connect_bg, daemon=True).start()

    print("=== Cozmo Direct Drive ===")
    print("Click the window to grab mouse, ESC to release, double-ESC to quit.")
    print("1/2 = Turn sens,  3/4 = Head sens,  5/6 = Scroll sens")
    print("Connecting to Cozmo...")

    while running:
        dt = clock.tick(FPS) / 1000.0

        # ── Events ──
        scroll_y = 0
        mouse_dx, mouse_dy = 0, 0

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    now = time.time()
                    if mouse_grabbed:
                        pygame.event.set_grab(False)
                        pygame.mouse.set_visible(True)
                        mouse_grabbed = False
                        esc_time = now
                    else:
                        if now - esc_time < 0.5:
                            running = False
                        else:
                            esc_time = now

                elif event.key == pygame.K_SPACE:
                    driver.stop_all()
                    inp.reset()

                # ── Sensitivity adjustments ──
                elif event.key == pygame.K_1:
                    sens.adjust_turn(-SENS_STEP_TURN)
                elif event.key == pygame.K_2:
                    sens.adjust_turn(+SENS_STEP_TURN)
                elif event.key == pygame.K_3:
                    sens.adjust_head(-SENS_STEP_HEAD)
                elif event.key == pygame.K_4:
                    sens.adjust_head(+SENS_STEP_HEAD)
                elif event.key == pygame.K_5:
                    sens.adjust_scroll(-SENS_STEP_SCROLL)
                elif event.key == pygame.K_6:
                    sens.adjust_scroll(+SENS_STEP_SCROLL)

                elif event.key == pygame.K_c:
                    # Start voice passthrough
                    if driver.connected and driver.cli:
                        mic.start(driver.cli)

            elif event.type == pygame.KEYUP:
                if event.key == pygame.K_c:
                    mic.stop()

            elif event.type == pygame.MOUSEBUTTONDOWN:
                if not mouse_grabbed and event.button == 1:
                    # Check for button clicks
                    clicked_btn = None
                    for name, rect in hud.button_rects.items():
                        if rect.collidepoint(event.pos):
                            clicked_btn = name
                            break
                    
                    if clicked_btn:
                        if "turn_x" in clicked_btn:
                            sens.adjust_turn(SENS_STEP_TURN if "plus" in clicked_btn else -SENS_STEP_TURN)
                        elif "head_y" in clicked_btn:
                            sens.adjust_head(SENS_STEP_HEAD if "plus" in clicked_btn else -SENS_STEP_HEAD)
                        elif "scroll" in clicked_btn:
                            sens.adjust_scroll(SENS_STEP_SCROLL if "plus" in clicked_btn else -SENS_STEP_SCROLL)
                        elif "v_pitch" in clicked_btn:
                            sens.adjust_v_pitch(0.1 if "plus" in clicked_btn else -0.1)
                        elif "v_mod" in clicked_btn:
                            sens.adjust_v_mod(5.0 if "plus" in clicked_btn else -5.0)
                        elif "v_vol" in clicked_btn:
                            sens.adjust_v_vol(0.5 if "plus" in clicked_btn else -0.5)
                    # Check for capture zone click
                    elif hud.capture_zone.collidepoint(event.pos):
                        pygame.event.set_grab(True)
                        pygame.mouse.set_visible(False)
                        mouse_grabbed = True

            elif event.type == pygame.MOUSEWHEEL:
                scroll_y = event.y

            elif event.type == pygame.MOUSEMOTION and mouse_grabbed:
                mouse_dx, mouse_dy = event.rel

        # ── Process Input ──
        keys = pygame.key.get_pressed()
        inp.process_keys(keys, dt)

        if mouse_grabbed:
            inp.process_mouse(mouse_dx, mouse_dy, dt)

        inp.process_scroll(scroll_y, dt)

        # ── Get motor commands ──
        left_spd, right_spd = inp.get_wheel_speeds(dt)

        # ── Send to Cozmo ──
        driver.drive_wheels(left_spd, right_spd)
        driver.set_head_target(inp.target_head_angle, max_speed=inp.head_speed_cmd)
        driver.set_lift_target(inp.target_lift_height, max_speed=inp.lift_speed_cmd)

        # ── Update HUD state ──
        state["left_speed"] = left_spd
        state["right_speed"] = right_spd
        state["head_angle"] = driver.head_angle
        state["lift_height"] = driver.lift_height
        state["turbo"] = inp.turbo
        state["mouse_grabbed"] = mouse_grabbed
        state["mic_active"] = mic.active
        state["camera_surface"] = driver.camera_surface

        # ── Draw ──
        hud.draw(state, sens)
        pygame.display.flip()

    # ── Cleanup ──
    mic.cleanup()
    driver.disconnect()
    pygame.quit()
    print("Goodbye!")


if __name__ == "__main__":
    main()
