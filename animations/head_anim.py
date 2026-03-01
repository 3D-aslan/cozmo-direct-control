"""
Head animations for Cozmo.

Each function accepts the PyCozmo client (cli) and issues a sequence of
set_head_angle() commands with short sleeps between them so the robot
has time to execute each movement.

Head angle range: ~ -0.44 rad (-25°) to ~ 0.78 rad (44.5°)
"""

import time
import random
import pycozmo.expressions as expressions


# ===========================  FACE EXPRESSION HELPERS  ======================

def _set_face(cli, expr_class):
    """Set a static face expression (disables procedural face)."""
    try:
        cli.enable_procedural_face(False)
        factory = expr_class()
        im = factory.render()
        im = im.resize((128, 32))
        cli.display_image(im)
    except Exception:
        pass

def _restore_face(cli):
    """Restore normal procedural face (blinking etc)."""
    try:
        cli.enable_procedural_face(True)
    except Exception:
        pass


# ===========================  ACTION COMMANDS  ==============================

def head_set(cli, level):
    """Set head angle. Level 0 (look down) to 10 (look up)."""
    level = max(0, min(10, level))  # clamp
    angle = -0.44 + (level / 10.0) * 1.22  # -0.44 to 0.78 rad
    cli.set_head_angle(angle, accel=5.0, max_speed=4.0)
    time.sleep(0.3)


# ===========================  IDLE  =========================================

def idle(cli):
    """Randomly play one of the idle head animations."""
    fn = random.choice([idle1, idle2, idle3])
    fn(cli)
    return f"head_{fn.__name__}"

def idle1(cli):
    """Tiny, barely-perceptible head sway — calm resting state."""
    cli.set_head_angle(0.0, accel=0.5, max_speed=0.3)
    time.sleep(0.2)
    cli.set_head_angle(0.05, accel=0.5, max_speed=0.3)
    time.sleep(0.2)
    cli.set_head_angle(-0.05, accel=0.5, max_speed=0.3)
    time.sleep(0.2)
    cli.set_head_angle(0.0, accel=0.5, max_speed=0.3)
    time.sleep(0.2)

def idle2(cli):
    """Slow glance up then back to center — curious scan."""
    cli.set_head_angle(0.15, accel=0.8, max_speed=0.5)
    time.sleep(0.2)
    cli.set_head_angle(0.3, accel=0.8, max_speed=0.5)
    time.sleep(0.2)
    cli.set_head_angle(0.15, accel=0.6, max_speed=0.4)
    time.sleep(0.2)
    cli.set_head_angle(-0.05, accel=0.6, max_speed=0.4)
    time.sleep(0.2)
    cli.set_head_angle(0.0, accel=0.5, max_speed=0.3)
    time.sleep(0.2)

def idle3(cli):
    """Head slowly droops then snaps back — falling asleep."""
    cli.set_head_angle(0.0, accel=0.4, max_speed=0.3)
    time.sleep(0.2)
    cli.set_head_angle(-0.08, accel=0.3, max_speed=0.2)
    time.sleep(0.2)
    cli.set_head_angle(-0.18, accel=0.3, max_speed=0.2)
    time.sleep(0.2)
    cli.set_head_angle(-0.25, accel=0.2, max_speed=0.15)
    time.sleep(0.2)
    cli.set_head_angle(0.1, accel=2.0, max_speed=1.5)
    time.sleep(0.2)
    cli.set_head_angle(0.0, accel=0.5, max_speed=0.3)
    time.sleep(0.2)


# ===========================  HAPPY  ========================================

def happy(cli):
    """Randomly play one of the happy head animations."""
    _set_face(cli, expressions.Happiness)
    fn = random.choice([happy1, happy2, happy3])
    fn(cli)
    _restore_face(cli)
    return f"head_{fn.__name__}"

def happy1(cli):
    """Quick upward tilts with a playful bounce."""
    cli.set_head_angle(0.6, accel=6.0, max_speed=5.0)
    time.sleep(0.2)
    cli.set_head_angle(0.2, accel=6.0, max_speed=5.0)
    time.sleep(0.2)
    cli.set_head_angle(0.7, accel=7.0, max_speed=6.0)
    time.sleep(0.2)
    cli.set_head_angle(0.3, accel=6.0, max_speed=5.0)
    time.sleep(0.2)
    cli.set_head_angle(0.6, accel=6.0, max_speed=5.0)
    time.sleep(0.2)
    cli.set_head_angle(0.35, accel=5.0, max_speed=4.0)
    time.sleep(0.2)

def happy2(cli):
    """Excited rapid nods — like agreeing enthusiastically."""
    cli.set_head_angle(0.4, accel=8.0, max_speed=7.0)
    time.sleep(0.2)
    cli.set_head_angle(0.1, accel=8.0, max_speed=7.0)
    time.sleep(0.2)
    cli.set_head_angle(0.5, accel=8.0, max_speed=7.0)
    time.sleep(0.2)
    cli.set_head_angle(0.15, accel=8.0, max_speed=7.0)
    time.sleep(0.2)
    cli.set_head_angle(0.45, accel=7.0, max_speed=6.0)
    time.sleep(0.2)

def happy3(cli):
    """Slow, proud head raise — confident and pleased."""
    cli.set_head_angle(0.1, accel=3.0, max_speed=2.5)
    time.sleep(0.2)
    cli.set_head_angle(0.35, accel=3.0, max_speed=2.5)
    time.sleep(0.2)
    cli.set_head_angle(0.55, accel=3.5, max_speed=3.0)
    time.sleep(0.2)
    cli.set_head_angle(0.7, accel=3.0, max_speed=2.5)
    time.sleep(0.2)
    cli.set_head_angle(0.5, accel=4.0, max_speed=3.0)
    time.sleep(0.2)
    cli.set_head_angle(0.65, accel=3.0, max_speed=2.5)
    time.sleep(0.2)


# ===========================  ANGRY  ========================================

def angry(cli):
    """Randomly play one of the angry head animations."""
    _set_face(cli, expressions.Anger)
    fn = random.choice([angry1, angry2, angry3])
    fn(cli)
    _restore_face(cli)
    return f"head_{fn.__name__}"

def angry1(cli):
    """Aggressive, jerky head snaps — looks agitated."""
    cli.set_head_angle(-0.4, accel=10.0, max_speed=10.0)
    time.sleep(0.2)
    cli.set_head_angle(0.5, accel=10.0, max_speed=10.0)
    time.sleep(0.2)
    cli.set_head_angle(-0.3, accel=10.0, max_speed=10.0)
    time.sleep(0.2)
    cli.set_head_angle(0.6, accel=10.0, max_speed=10.0)
    time.sleep(0.2)
    cli.set_head_angle(-0.4, accel=10.0, max_speed=10.0)
    time.sleep(0.2)
    cli.set_head_angle(0.0, accel=10.0, max_speed=10.0)
    time.sleep(0.2)

def angry2(cli):
    """Furious head-down charge stance — ready to ram."""
    cli.set_head_angle(-0.4, accel=10.0, max_speed=10.0)
    time.sleep(0.2)
    cli.set_head_angle(-0.3, accel=10.0, max_speed=10.0)
    time.sleep(0.2)
    cli.set_head_angle(-0.44, accel=10.0, max_speed=10.0)
    time.sleep(0.2)
    cli.set_head_angle(0.3, accel=10.0, max_speed=10.0)
    time.sleep(0.2)
    cli.set_head_angle(-0.44, accel=10.0, max_speed=10.0)
    time.sleep(0.2)

def angry3(cli):
    """Twitchy side-to-side rage tremor — barely contained fury."""
    cli.set_head_angle(0.1, accel=10.0, max_speed=10.0)
    time.sleep(0.2)
    cli.set_head_angle(-0.1, accel=10.0, max_speed=10.0)
    time.sleep(0.2)
    cli.set_head_angle(0.15, accel=10.0, max_speed=10.0)
    time.sleep(0.2)
    cli.set_head_angle(-0.15, accel=10.0, max_speed=10.0)
    time.sleep(0.2)
    cli.set_head_angle(0.2, accel=10.0, max_speed=10.0)
    time.sleep(0.2)
    cli.set_head_angle(-0.2, accel=10.0, max_speed=10.0)
    time.sleep(0.2)
    cli.set_head_angle(0.0, accel=10.0, max_speed=10.0)
    time.sleep(0.2)


# ===========================  SAD  ==========================================

def sad(cli):
    """Randomly play one of the sad head animations."""
    _set_face(cli, expressions.Sadness)
    fn = random.choice([sad1, sad2, sad3])
    fn(cli)
    _restore_face(cli)
    return f"head_{fn.__name__}"

def sad1(cli):
    """Slow, heavy head droop — dejected look."""
    cli.set_head_angle(0.1, accel=1.5, max_speed=1.0)
    time.sleep(0.2)
    cli.set_head_angle(-0.1, accel=1.0, max_speed=0.8)
    time.sleep(0.2)
    cli.set_head_angle(-0.25, accel=0.8, max_speed=0.6)
    time.sleep(0.2)
    cli.set_head_angle(-0.35, accel=0.6, max_speed=0.4)
    time.sleep(0.2)
    cli.set_head_angle(-0.40, accel=0.5, max_speed=0.3)
    time.sleep(0.2)

def sad2(cli):
    """Slow look up then heavy drop — hoping then giving up."""
    cli.set_head_angle(0.2, accel=1.0, max_speed=0.8)
    time.sleep(0.2)
    cli.set_head_angle(0.35, accel=0.8, max_speed=0.6)
    time.sleep(0.2)
    cli.set_head_angle(0.1, accel=0.6, max_speed=0.4)
    time.sleep(0.2)
    cli.set_head_angle(-0.2, accel=0.5, max_speed=0.3)
    time.sleep(0.2)
    cli.set_head_angle(-0.38, accel=0.4, max_speed=0.25)
    time.sleep(0.2)

def sad3(cli):
    """Tiny defeated shivers — trembling sadness."""
    cli.set_head_angle(-0.15, accel=1.5, max_speed=1.0)
    time.sleep(0.2)
    cli.set_head_angle(-0.12, accel=1.5, max_speed=1.0)
    time.sleep(0.2)
    cli.set_head_angle(-0.18, accel=1.5, max_speed=1.0)
    time.sleep(0.2)
    cli.set_head_angle(-0.13, accel=1.5, max_speed=1.0)
    time.sleep(0.2)
    cli.set_head_angle(-0.20, accel=1.0, max_speed=0.8)
    time.sleep(0.2)
    cli.set_head_angle(-0.30, accel=0.5, max_speed=0.3)
    time.sleep(0.2)


# ===========================  YAWN  =========================================

def yawn(cli):
    """Yawning head tilt — head slowly tilts back, holds, then drifts to resting. ~3 seconds."""
    _set_face(cli, expressions.Tiredness)
    # Phase 1: Slow tilt back (~1.2s)
    cli.set_head_angle(0.1, accel=0.8, max_speed=0.5)
    time.sleep(0.3)
    cli.set_head_angle(0.3, accel=0.8, max_speed=0.5)
    time.sleep(0.3)
    cli.set_head_angle(0.5, accel=0.6, max_speed=0.4)
    time.sleep(0.3)
    cli.set_head_angle(0.7, accel=0.5, max_speed=0.35)
    time.sleep(0.3)

    # Phase 2: Hold tilted back with slight drift (~0.6s)
    cli.set_head_angle(0.65, accel=0.3, max_speed=0.2)
    time.sleep(0.3)
    cli.set_head_angle(0.7, accel=0.3, max_speed=0.2)
    time.sleep(0.3)

    # Phase 3: Slowly drift back to resting (~1.2s)
    cli.set_head_angle(0.5, accel=0.6, max_speed=0.4)
    time.sleep(0.3)
    cli.set_head_angle(0.25, accel=0.5, max_speed=0.35)
    time.sleep(0.3)
    cli.set_head_angle(0.05, accel=0.4, max_speed=0.3)
    time.sleep(0.3)
    cli.set_head_angle(-0.1, accel=0.3, max_speed=0.2)
    time.sleep(0.3)
    _restore_face(cli)


# ===========================  SLEEP  ========================================

def sleep(cli):
    """Sleeping — head drops down, eyes closed. Persists until mood changes."""
    _set_face(cli, expressions.Asleep)
    cli.set_head_angle(-0.44, accel=0.8, max_speed=0.5)
    time.sleep(0.5)
