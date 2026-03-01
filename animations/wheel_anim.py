"""
Wheel animations for Cozmo.

Each function accepts the PyCozmo client (cli) and issues a sequence of
drive_wheels() commands with short sleeps between them so the robot
has time to execute each movement.

Wheel speed range: -200 mmps (reverse) to +200 mmps (forward).
"""

import time
import random
import math


# ===========================  ACTION COMMANDS  ==============================

def move(cli, distance_mm):
    """Drive forward (positive) or backward (negative) by distance_mm."""
    # Calibration from real measurements (50→15mm, 100→73mm, 200→210mm):
    # Linear fit with offset: duration = (distance + 50) / 46.0
    # The +50 accounts for ~1s acceleration dead time.
    duration = (abs(distance_mm) + 50) / 46.0
    speed = 50.0 if distance_mm >= 0 else -50.0
    cli.drive_wheels(speed, speed, lwheel_acc=20.0, rwheel_acc=20.0)
    time.sleep(duration)
    cli.drive_wheels(0.0, 0.0)  # Stop only wheels, not head/arm
    time.sleep(0.1)


def turn_left(cli, degrees):
    """Turn left in place by the given number of degrees (0-360)."""
    # Calibration for speed 160.0, acc 180.0:
    # 45 deg -> ~0.68s, 90 deg -> ~0.89s
    duration = (abs(degrees) + 100) / 213.0
    
    speed = 160.0
    # Left wheel backward, right wheel forward
    cli.drive_wheels(-speed, speed, lwheel_acc=180.0, rwheel_acc=180.0)
    time.sleep(duration)
    cli.drive_wheels(0.0, 0.0)  # Stop only wheels, not head/arm
    time.sleep(0.1)


def turn_right(cli, degrees):
    """Turn right in place by the given number of degrees (0-360)."""
    # Calibration for speed 160.0, acc 180.0:
    duration = (abs(degrees) + 100) / 213.0
    
    speed = 160.0
    # Left wheel forward, right wheel backward
    cli.drive_wheels(speed, -speed, lwheel_acc=180.0, rwheel_acc=180.0)
    time.sleep(duration)
    cli.drive_wheels(0.0, 0.0)  # Stop only wheels, not head/arm
    time.sleep(0.1)



# ===========================  IDLE  =========================================

def idle(cli):
    """Randomly play one of the idle wheel animations."""
    fn = random.choice([idle1, idle2, idle3])
    fn(cli)
    return f"wheel_{fn.__name__}"

def idle1(cli):
    """Subtle rocking — 3.0s total. Balanced front/back and turns."""
    # Step 1-2: Linear Rock (1.0s)
    cli.drive_wheels(35.0, 35.0, lwheel_acc=40.0, rwheel_acc=40.0)
    time.sleep(0.5)
    cli.drive_wheels(-35.0, -35.0, lwheel_acc=40.0, rwheel_acc=40.0)
    time.sleep(0.5)
    
    # Step 3-4: Small Wiggle (1.0s)
    cli.drive_wheels(30.0, -30.0, lwheel_acc=50.0, rwheel_acc=50.0)
    time.sleep(0.5)
    cli.drive_wheels(-30.0, 30.0, lwheel_acc=50.0, rwheel_acc=50.0)
    time.sleep(0.5)
    
    # Step 5-6: Tiny Drift (1.0s)
    cli.drive_wheels(20.0, 20.0, lwheel_acc=30.0, rwheel_acc=30.0)
    time.sleep(0.5)
    cli.drive_wheels(-20.0, -20.0, lwheel_acc=30.0, rwheel_acc=30.0)
    time.sleep(0.5)
    cli.drive_wheels(0.0, 0.0)

def idle2(cli):
    """Nervous scanning — 3.0s total. Balanced turns and linear."""
    # Step 1-2: Quick look left (0.8s)
    cli.drive_wheels(-40.0, 40.0, lwheel_acc=60.0, rwheel_acc=60.0)
    time.sleep(0.4)
    cli.drive_wheels(40.0, -40.0, lwheel_acc=60.0, rwheel_acc=60.0)
    time.sleep(0.4)
    
    # Step 3-4: Quick look right (0.8s)
    cli.drive_wheels(40.0, -40.0, lwheel_acc=60.0, rwheel_acc=60.0)
    time.sleep(0.4)
    cli.drive_wheels(-40.0, 40.0, lwheel_acc=60.0, rwheel_acc=60.0)
    time.sleep(0.4)
    
    # Step 5-6: Hesitant forward (0.7s)
    cli.drive_wheels(30.0, 30.0, lwheel_acc=40.0, rwheel_acc=40.0)
    time.sleep(0.35)
    cli.drive_wheels(-30.0, -30.0, lwheel_acc=40.0, rwheel_acc=40.0)
    time.sleep(0.35)
    
    # Step 7-8: Small twitch (0.7s)
    cli.drive_wheels(50.0, -50.0, lwheel_acc=100.0, rwheel_acc=100.0)
    time.sleep(0.35)
    cli.drive_wheels(-50.0, 50.0, lwheel_acc=100.0, rwheel_acc=100.0)
    time.sleep(0.35)
    cli.drive_wheels(0.0, 0.0)

def idle3(cli):
    """Random-style fidgeting — 3.0s total. Balanced asymmetrical moves."""
    # Step 1-2: Asymmetrical curve (1.0s)
    cli.drive_wheels(15.0, 45.0, lwheel_acc=50.0, rwheel_acc=50.0)
    time.sleep(0.5)
    cli.drive_wheels(-15.0, -45.0, lwheel_acc=50.0, rwheel_acc=50.0)
    time.sleep(0.5)
    
    # Step 3-4: Fast back-forth (0.8s)
    cli.drive_wheels(60.0, 60.0, lwheel_acc=120.0, rwheel_acc=120.0)
    time.sleep(0.4)
    cli.drive_wheels(-60.0, -60.0, lwheel_acc=120.0, rwheel_acc=120.0)
    time.sleep(0.4)
    
    # Step 5-6: Inverse curve (1.2s)
    cli.drive_wheels(50.0, 20.0, lwheel_acc=50.0, rwheel_acc=50.0)
    time.sleep(0.6)
    cli.drive_wheels(-50.0, -20.0, lwheel_acc=50.0, rwheel_acc=50.0)
    time.sleep(0.6)
    cli.drive_wheels(0.0, 0.0)


# ===========================  HAPPY  ========================================

def happy(cli):
    """Randomly play one of the happy wheel animations."""
    fn = random.choice([happy1, happy2, happy3])
    fn(cli)
    return f"wheel_{fn.__name__}"

def happy1(cli):
    """Quick left-right wiggles — excited little dance."""
    cli.drive_wheels(100.0, -100.0, lwheel_acc=80.0, rwheel_acc=80.0)
    time.sleep(0.3)
    cli.drive_wheels(-100.0, 100.0, lwheel_acc=80.0, rwheel_acc=80.0)
    time.sleep(0.3)
    cli.drive_wheels(120.0, -120.0, lwheel_acc=90.0, rwheel_acc=90.0)
    time.sleep(0.3)
    cli.drive_wheels(-120.0, 120.0, lwheel_acc=90.0, rwheel_acc=90.0)
    time.sleep(0.3)
    cli.drive_wheels(80.0, -80.0, lwheel_acc=70.0, rwheel_acc=70.0)
    time.sleep(0.3)
    cli.drive_wheels(0.0, 0.0, lwheel_acc=50.0, rwheel_acc=50.0)
    time.sleep(0.3)

def happy2(cli):
    """Quick forward burst then spin — playful zoomies."""
    cli.drive_wheels(150.0, 150.0, lwheel_acc=100.0, rwheel_acc=100.0)
    time.sleep(0.3)
    cli.drive_wheels(80.0, 80.0, lwheel_acc=60.0, rwheel_acc=60.0)
    time.sleep(0.3)
    cli.drive_wheels(120.0, -120.0, lwheel_acc=100.0, rwheel_acc=100.0)
    time.sleep(0.3)
    cli.drive_wheels(-80.0, 80.0, lwheel_acc=80.0, rwheel_acc=80.0)
    time.sleep(0.3)
    cli.drive_wheels(0.0, 0.0, lwheel_acc=50.0, rwheel_acc=50.0)
    time.sleep(0.3)

def happy3(cli):
    """Little victory circles — happy spinning."""
    cli.drive_wheels(90.0, -40.0, lwheel_acc=60.0, rwheel_acc=60.0)
    time.sleep(0.3)
    cli.drive_wheels(-40.0, 90.0, lwheel_acc=60.0, rwheel_acc=60.0)
    time.sleep(0.3)
    cli.drive_wheels(100.0, -50.0, lwheel_acc=70.0, rwheel_acc=70.0)
    time.sleep(0.3)
    cli.drive_wheels(-50.0, 100.0, lwheel_acc=70.0, rwheel_acc=70.0)
    time.sleep(0.3)
    cli.drive_wheels(60.0, 60.0, lwheel_acc=50.0, rwheel_acc=50.0)
    time.sleep(0.3)
    cli.drive_wheels(0.0, 0.0, lwheel_acc=40.0, rwheel_acc=40.0)
    time.sleep(0.3)


# ===========================  ANGRY  ========================================

def angry(cli):
    """Randomly play one of the angry wheel animations."""
    fn = random.choice([angry1, angry2, angry3])
    fn(cli)
    return f"wheel_{fn.__name__}"

def angry1(cli):
    """Hard, sharp direction changes — aggressive and threatening."""
    cli.drive_wheels(-10.0, -10.0, lwheel_acc=200.0, rwheel_acc=200.0)
    time.sleep(0.4)
    cli.drive_wheels(10.0, 10.0, lwheel_acc=200.0, rwheel_acc=200.0)
    time.sleep(0.4)
    cli.drive_wheels(-10.0, -10.0, lwheel_acc=200.0, rwheel_acc=200.0)
    time.sleep(0.4)
    cli.drive_wheels(20.0, 20.0, lwheel_acc=200.0, rwheel_acc=200.0)
    time.sleep(0.4)
    cli.drive_wheels(-15.0, -15.0, lwheel_acc=200.0, rwheel_acc=200.0)
    time.sleep(0.4)
    cli.drive_wheels(0.0, 0.0, lwheel_acc=200.0, rwheel_acc=200.0)
    time.sleep(0.4)

def angry2(cli):
    """Charging forward then slamming back — ramming motion."""
    cli.drive_wheels(20.0, 20.0, lwheel_acc=200.0, rwheel_acc=200.0)
    time.sleep(0.4)
    cli.drive_wheels(-20.0, -20.0, lwheel_acc=200.0, rwheel_acc=200.0)
    time.sleep(0.4)
    cli.drive_wheels(10.0, 10.0, lwheel_acc=200.0, rwheel_acc=200.0)
    time.sleep(0.4)
    cli.drive_wheels(-15.0, -15.0, lwheel_acc=200.0, rwheel_acc=200.0)
    time.sleep(0.4)
    cli.drive_wheels(0.0, 0.0, lwheel_acc=200.0, rwheel_acc=200.0)
    time.sleep(0.4)

def angry3(cli):
    """Violent spinning in place — out of control fury."""
    cli.drive_wheels(10.0, 10.0, lwheel_acc=200.0, rwheel_acc=200.0)
    time.sleep(0.4)
    cli.drive_wheels(0.0, 0.0, lwheel_acc=200.0, rwheel_acc=200.0)
    time.sleep(0.4)
    cli.drive_wheels(-10.0, -10.0, lwheel_acc=200.0, rwheel_acc=200.0)
    time.sleep(0.4)
    cli.drive_wheels(20.0, 20.0, lwheel_acc=200.0, rwheel_acc=200.0)
    time.sleep(0.4)
    cli.drive_wheels(10.0, 10.0, lwheel_acc=200.0, rwheel_acc=200.0)
    time.sleep(0.4)
    cli.drive_wheels(0.0, 0.0, lwheel_acc=200.0, rwheel_acc=200.0)
    time.sleep(0.4)


# ===========================  SAD  ==========================================

def sad(cli):
    """Randomly play one of the sad wheel animations."""
    fn = random.choice([sad1, sad2, sad3])
    fn(cli)
    return f"wheel_{fn.__name__}"

def sad1(cli):
    """Sluggish, dragging wheel motion — reluctant and defeated."""
    cli.drive_wheels(15.0, 12.0, lwheel_acc=3.0, rwheel_acc=3.0)
    time.sleep(0.2)
    cli.drive_wheels(10.0, 8.0, lwheel_acc=2.0, rwheel_acc=2.0)
    time.sleep(0.2)
    cli.drive_wheels(6.0, 4.0, lwheel_acc=1.5, rwheel_acc=1.5)
    time.sleep(0.2)
    cli.drive_wheels(3.0, 2.0, lwheel_acc=1.0, rwheel_acc=1.0)
    time.sleep(0.2)
    cli.drive_wheels(0.0, 0.0, lwheel_acc=0.5, rwheel_acc=0.5)
    time.sleep(0.2)

def sad2(cli):
    """Slow retreat backwards — backing away in shame."""
    cli.drive_wheels(-10.0, -10.0, lwheel_acc=2.0, rwheel_acc=2.0)
    time.sleep(0.2)
    cli.drive_wheels(-15.0, -12.0, lwheel_acc=2.0, rwheel_acc=2.0)
    time.sleep(0.2)
    cli.drive_wheels(-8.0, -8.0, lwheel_acc=1.5, rwheel_acc=1.5)
    time.sleep(0.2)
    cli.drive_wheels(-4.0, -4.0, lwheel_acc=1.0, rwheel_acc=1.0)
    time.sleep(0.2)
    cli.drive_wheels(0.0, 0.0, lwheel_acc=0.5, rwheel_acc=0.5)
    time.sleep(0.2)

def sad3(cli):
    """Aimless slow drift with pause — lost and confused."""
    cli.drive_wheels(8.0, 3.0, lwheel_acc=1.5, rwheel_acc=1.5)
    time.sleep(0.2)
    cli.drive_wheels(3.0, 8.0, lwheel_acc=1.5, rwheel_acc=1.5)
    time.sleep(0.2)
    cli.drive_wheels(0.0, 0.0, lwheel_acc=1.0, rwheel_acc=1.0)
    time.sleep(0.2)
    cli.drive_wheels(5.0, 2.0, lwheel_acc=1.0, rwheel_acc=1.0)
    time.sleep(0.2)
    cli.drive_wheels(0.0, 0.0, lwheel_acc=0.5, rwheel_acc=0.5)
    time.sleep(0.2)


# ===========================  SLEEP  ========================================

def sleep(cli):
    """Sleeping — no wheel movement."""
    time.sleep(0.5)
