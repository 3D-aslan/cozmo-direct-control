"""
Arm (lift) animations for Cozmo.

Each function accepts the PyCozmo client (cli) and issues a sequence of
set_lift_height() commands with short sleeps between them so the robot
has time to execute each movement.

Lift height range: 32 mm (lowest) to 92 mm (highest).
"""

import time
import random


# ===========================  ACTION COMMANDS  ==============================

def arm_set(cli, level):
    """Set arm height. Level 0 (lowest) to 10 (highest)."""
    level = max(0, min(10, level))  # clamp
    height_mm = 32.0 + (level / 10.0) * 60.0  # 32-92mm
    cli.set_lift_height(height_mm, accel=5.0, max_speed=4.0)
    time.sleep(0.3)


# ===========================  IDLE  =========================================

def idle(cli):
    """Randomly play one of the idle arm animations."""
    fn = random.choice([idle1, idle2, idle3])
    fn(cli)
    return f"arm_{fn.__name__}"

def idle1(cli):
    """Tiny, slow arm sway — relaxed resting state."""
    cli.set_lift_height(34.0, accel=0.5, max_speed=0.4)
    time.sleep(0.2)
    cli.set_lift_height(36.0, accel=0.5, max_speed=0.4)
    time.sleep(0.2)
    cli.set_lift_height(33.0, accel=0.5, max_speed=0.4)
    time.sleep(0.2)
    cli.set_lift_height(35.0, accel=0.5, max_speed=0.4)
    time.sleep(0.2)

def idle2(cli):
    """Slow lift up then ease back down — casual stretch."""
    cli.set_lift_height(35.0, accel=0.6, max_speed=0.5)
    time.sleep(0.2)
    cli.set_lift_height(50.0, accel=0.8, max_speed=0.6)
    time.sleep(0.2)
    cli.set_lift_height(55.0, accel=0.6, max_speed=0.4)
    time.sleep(0.2)
    cli.set_lift_height(42.0, accel=0.6, max_speed=0.4)
    time.sleep(0.2)
    cli.set_lift_height(35.0, accel=0.5, max_speed=0.3)
    time.sleep(0.2)

def idle3(cli):
    """Tiny quick twitch then settle — resting fidget."""
    cli.set_lift_height(34.0, accel=0.4, max_speed=0.3)
    time.sleep(0.2)
    cli.set_lift_height(33.0, accel=0.4, max_speed=0.3)
    time.sleep(0.2)
    cli.set_lift_height(40.0, accel=2.0, max_speed=1.5)
    time.sleep(0.2)
    cli.set_lift_height(34.0, accel=1.5, max_speed=1.0)
    time.sleep(0.2)
    cli.set_lift_height(33.0, accel=0.4, max_speed=0.3)
    time.sleep(0.2)


# ===========================  HAPPY  ========================================

def happy(cli):
    """Randomly play one of the happy arm animations."""
    fn = random.choice([happy1, happy2, happy3])
    fn(cli)
    return f"arm_{fn.__name__}"

def happy1(cli):
    """Enthusiastic arm pumps — excited and playful."""
    cli.set_lift_height(80.0, accel=8.0, max_speed=7.0)
    time.sleep(0.2)
    cli.set_lift_height(45.0, accel=8.0, max_speed=7.0)
    time.sleep(0.2)
    cli.set_lift_height(90.0, accel=9.0, max_speed=8.0)
    time.sleep(0.2)
    cli.set_lift_height(50.0, accel=8.0, max_speed=7.0)
    time.sleep(0.2)
    cli.set_lift_height(85.0, accel=8.0, max_speed=7.0)
    time.sleep(0.2)
    cli.set_lift_height(60.0, accel=6.0, max_speed=5.0)
    time.sleep(0.2)

def happy2(cli):
    """Arms up celebration — victory pose."""
    cli.set_lift_height(40.0, accel=6.0, max_speed=5.0)
    time.sleep(0.2)
    cli.set_lift_height(70.0, accel=7.0, max_speed=6.0)
    time.sleep(0.2)
    cli.set_lift_height(92.0, accel=8.0, max_speed=7.0)
    time.sleep(0.2)
    cli.set_lift_height(88.0, accel=5.0, max_speed=4.0)
    time.sleep(0.2)
    cli.set_lift_height(92.0, accel=6.0, max_speed=5.0)
    time.sleep(0.2)

def happy3(cli):
    """Quick little taps — excited tapping rhythm."""
    cli.set_lift_height(45.0, accel=9.0, max_speed=8.0)
    time.sleep(0.2)
    cli.set_lift_height(55.0, accel=9.0, max_speed=8.0)
    time.sleep(0.2)
    cli.set_lift_height(45.0, accel=9.0, max_speed=8.0)
    time.sleep(0.2)
    cli.set_lift_height(60.0, accel=9.0, max_speed=8.0)
    time.sleep(0.2)
    cli.set_lift_height(48.0, accel=9.0, max_speed=8.0)
    time.sleep(0.2)
    cli.set_lift_height(58.0, accel=7.0, max_speed=6.0)
    time.sleep(0.2)


# ===========================  ANGRY  ========================================

def angry(cli):
    """Randomly play one of the angry arm animations."""
    fn = random.choice([angry1, angry2, angry3])
    fn(cli)
    return f"arm_{fn.__name__}"

def angry1(cli):
    """Furious full-range slams — like a kid throwing a tantrum."""
    cli.set_lift_height(92.0, accel=60.0, max_speed=20.0)
    time.sleep(0.3)
    cli.set_lift_height(60.0, accel=60.0, max_speed=20.0)
    time.sleep(0.3)
    cli.set_lift_height(92.0, accel=60.0, max_speed=20.0)
    time.sleep(0.3)
    cli.set_lift_height(85.0, accel=60.0, max_speed=20.0)
    time.sleep(0.3)
    cli.set_lift_height(10.0, accel=60.0, max_speed=20.0)
    time.sleep(0.3)
    cli.set_lift_height(90.0, accel=60.0, max_speed=20.0)
    time.sleep(0.3)
    cli.set_lift_height(85.0, accel=60.0, max_speed=20.0)
    time.sleep(0.3)
    cli.set_lift_height(10.0, accel=60.0, max_speed=20.0)
    time.sleep(0.3)

def angry2(cli):
    """Aggressive pounding — slam up, slam down, repeat 3 times."""
    cli.set_lift_height(90.0, accel=60.0, max_speed=20.0)
    time.sleep(0.25)
    cli.set_lift_height(10.0, accel=60.0, max_speed=20.0)
    time.sleep(0.25)
    cli.set_lift_height(40.0, accel=60.0, max_speed=20.0)
    time.sleep(0.25)
    cli.set_lift_height(32.0, accel=60.0, max_speed=20.0)
    time.sleep(0.25)
    cli.set_lift_height(92.0, accel=60.0, max_speed=20.0)
    time.sleep(0.25)
    cli.set_lift_height(32.0, accel=60.0, max_speed=20.0)
    time.sleep(0.25)

def angry3(cli):
    """Stomping tantrum — big slams with slight pause at bottom."""
    cli.set_lift_height(85.0, accel=60.0, max_speed=80.0)
    time.sleep(0.3)
    cli.set_lift_height(32.0, accel=60.0, max_speed=80.0)
    time.sleep(0.4)
    cli.set_lift_height(92.0, accel=60.0, max_speed=80.0)
    time.sleep(0.3)
    cli.set_lift_height(32.0, accel=60.0, max_speed=80.0)
    time.sleep(0.4)
    cli.set_lift_height(90.0, accel=60.0, max_speed=80.0)
    time.sleep(0.3)
    cli.set_lift_height(32.0, accel=60.0, max_speed=80.0)
    time.sleep(0.4)
    cli.set_lift_height(88.0, accel=60.0, max_speed=80.0)
    time.sleep(0.3)
    cli.set_lift_height(32.0, accel=60.0, max_speed=80.0)
    time.sleep(0.3)


# ===========================  SAD  ==========================================

def sad(cli):
    """Randomly play one of the sad arm animations."""
    fn = random.choice([sad1, sad2, sad3])
    fn(cli)
    return f"arm_{fn.__name__}"

def sad1(cli):
    """Slow descent to low position — deflated and listless."""
    cli.set_lift_height(55.0, accel=1.5, max_speed=1.0)
    time.sleep(0.2)
    cli.set_lift_height(48.0, accel=1.2, max_speed=0.8)
    time.sleep(0.2)
    cli.set_lift_height(40.0, accel=1.0, max_speed=0.6)
    time.sleep(0.2)
    cli.set_lift_height(35.0, accel=0.8, max_speed=0.4)
    time.sleep(0.2)
    cli.set_lift_height(32.0, accel=0.5, max_speed=0.3)
    time.sleep(0.2)

def sad2(cli):
    """Weak attempt to raise then gives up — no energy."""
    cli.set_lift_height(38.0, accel=1.0, max_speed=0.8)
    time.sleep(0.2)
    cli.set_lift_height(45.0, accel=0.8, max_speed=0.6)
    time.sleep(0.2)
    cli.set_lift_height(42.0, accel=0.6, max_speed=0.4)
    time.sleep(0.2)
    cli.set_lift_height(36.0, accel=0.5, max_speed=0.3)
    time.sleep(0.2)
    cli.set_lift_height(32.0, accel=0.4, max_speed=0.25)
    time.sleep(0.2)

def sad3(cli):
    """Limp arm hanging with tiny trembles — helpless."""
    cli.set_lift_height(34.0, accel=0.8, max_speed=0.5)
    time.sleep(0.2)
    cli.set_lift_height(36.0, accel=1.0, max_speed=0.8)
    time.sleep(0.2)
    cli.set_lift_height(33.0, accel=1.0, max_speed=0.8)
    time.sleep(0.2)
    cli.set_lift_height(35.0, accel=1.0, max_speed=0.8)
    time.sleep(0.2)
    cli.set_lift_height(32.0, accel=0.4, max_speed=0.3)
    time.sleep(0.2)
    cli.set_lift_height(32.0, accel=0.3, max_speed=0.2)
    time.sleep(0.2)


# ===========================  YAWN  =========================================

def yawn(cli):
    """Yawning stretch — arms slowly rise, hold at top, then drift back down. ~3 seconds."""
    # Phase 1: Slow rise (~1.2s)
    cli.set_lift_height(40.0, accel=1.0, max_speed=0.8)
    time.sleep(0.3)
    cli.set_lift_height(55.0, accel=1.2, max_speed=0.9)
    time.sleep(0.3)
    cli.set_lift_height(72.0, accel=1.0, max_speed=0.8)
    time.sleep(0.3)
    cli.set_lift_height(92.0, accel=0.8, max_speed=0.6)
    time.sleep(0.3)

    # Phase 2: Hold at top with tiny trembles (~0.6s)
    cli.set_lift_height(90.0, accel=0.5, max_speed=0.3)
    time.sleep(0.3)
    cli.set_lift_height(92.0, accel=0.5, max_speed=0.3)
    time.sleep(0.3)

    # Phase 3: Slow drift back down (~1.2s)
    cli.set_lift_height(78.0, accel=0.8, max_speed=0.6)
    time.sleep(0.3)
    cli.set_lift_height(58.0, accel=0.8, max_speed=0.6)
    time.sleep(0.3)
    cli.set_lift_height(42.0, accel=0.6, max_speed=0.4)
    time.sleep(0.3)
    cli.set_lift_height(32.0, accel=0.4, max_speed=0.3)
    time.sleep(0.3)


# ===========================  SLEEP  ========================================

def sleep(cli):
    """Sleeping — arm rests at bottom. Persists until mood changes."""
    cli.set_lift_height(32.0, accel=0.8, max_speed=0.5)
    time.sleep(0.5)
