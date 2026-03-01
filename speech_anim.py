import pycozmo
import time
import random

def play_speech_animation(cli, duration_seconds, tension, locked_parts=None):
    """
    Procedural body language for Cozmo while he speaks.
    Runs concurrently with the audio playback.
    
    Args:
        cli: The pycozmo client.
        duration_seconds (float): How long the audio is playing.
        tension (int): 1-10 scale. 1 = sleepy/chill, 10 = aggressive/fast.
        locked_parts (set): Body parts locked by explicit actions (e.g. {"wheel", "arm", "head"}).
                            Speech anim will skip any locked body part.
    """
    if locked_parts is None:
        locked_parts = set()
    
    # Ensure tension is within bounds
    tension = max(1, min(10, tension))
    
    print(f"   [Speech Anim] Started: Tension={tension}, Duration={duration_seconds:.2f}s")
    
    start_time = time.time()
    
    # ── Map Tension to Animation Parameters ──
    # Low tension = small movements, long delays, slow speeds
    # High tension = large movements, short delays, high speeds
    
    # Head range: 0.0 (down) to 1.0 (up, roughly translates to PyCozmo angles later if needed, but we'll use raw action commands or direct move functions)
    # Actually, we will just use small relative movements or randomize absolute target points appropriate for the tension.
    # The actual speed parameter isn't directly exposed in all pycozmo helpers easily without digging into low-level, 
    # but we can modulate HOW OFTEN he moves (frequency) and HOW FAR (amplitude).

    # Time between movements (seconds)
    min_interval = 0.5 - (tension * 0.04)  # 1: 0.46s, 10: 0.1s
    max_interval = 2.0 - (tension * 0.15)  # 1: 1.85s, 10: 0.5s

    # How fast to move (speed ranges based on tension)
    # Uses exponential scaling so tension 10 feels MUCH faster than tension 1
    t = tension / 10.0  # normalize to 0.1 - 1.0
    
    head_base_speed = 0.05 + (t ** 2) * 1.5   # 1: ~0.06,  10: ~1.55
    head_amp_speed  = (t ** 2) * 2.0           # 1: ~0.02,  10: ~2.0
    
    arm_base_speed  = 0.1 + (t ** 2) * 2.0    # 1: ~0.11,  10: ~2.1
    arm_amp_speed   = (t ** 2) * 3.0           # 1: ~0.03,  10: ~3.0
    
    # Keep track of when we should start the next movement
    next_move_time = start_time

    while (time.time() - start_time) < duration_seconds:
        current_time = time.time()
        
        if current_time >= next_move_time:
            time_left = duration_seconds - (time.time() - start_time)
            # At high tension, twitch is short & snappy. At low tension, longer & gentle.
            base_twitch = 0.3 - (t * 0.2)  # 1: ~0.28s, 10: ~0.1s
            twitch_dur = min(base_twitch + (random.random() * 0.15), time_left / 2.0)
            
            if twitch_dur > 0:
                # 1. OUTWARD MOVEMENT (only unlocked parts)
                head_speed = 0
                lift_speed = 0
                
                if "head" not in locked_parts:
                    head_dir = random.choice([-1.0, 1.0])
                    head_speed = head_dir * (head_base_speed + random.random() * head_amp_speed)
                    cli.move_head(head_speed)
                
                if "arm" not in locked_parts:
                    lift_dir = random.choice([-1.0, 1.0])
                    lift_speed = lift_dir * (arm_base_speed + random.random() * arm_amp_speed)
                    cli.move_lift(lift_speed)
                
                wheel_speed = 0
                if "wheel" not in locked_parts and tension >= 3 and random.random() > 0.4:
                    wheel_dir = random.choice([-1.0, 1.0])
                    # Higher tension makes it roll faster: 14 to 50 mm/s
                    wheel_speed = wheel_dir * (10.0 + tension * 4.0)
                    cli.drive_wheels(lwheel_speed=wheel_speed, rwheel_speed=wheel_speed)
                    
                time.sleep(twitch_dur)
                
                # 2. INWARD MOVEMENT (Return towards previous position)
                if "head" not in locked_parts and head_speed != 0:
                    cli.move_head(-head_speed * 0.8)
                if "arm" not in locked_parts and lift_speed != 0:
                    cli.move_lift(-lift_speed * 0.8)
                if wheel_speed != 0 and "wheel" not in locked_parts:
                     cli.drive_wheels(lwheel_speed=-wheel_speed * 0.8, rwheel_speed=-wheel_speed * 0.8)
                
                # Sleep the return duration, but cap it at remaining time
                time_left_for_return = max(0, duration_seconds - (time.time() - start_time))
                time.sleep(min(twitch_dur / 0.8, time_left_for_return)) 
                
                # 3. STOP
                if "head" not in locked_parts:
                    cli.move_head(0.0)
                if "arm" not in locked_parts:
                    cli.move_lift(0.0)
                if wheel_speed != 0 and "wheel" not in locked_parts:
                    cli.drive_wheels(0.0, 0.0)
            
            # Schedule next movement
            interval = random.uniform(min_interval, max_interval)
            next_move_time = time.time() + interval

        # Sleep a tiny bit to prevent pegging the CPU
        time.sleep(0.05)

    # ── Cleanup ──
    # Only reset body parts that were NOT locked by explicit actions
    if "head" not in locked_parts:
        cli.move_head(0.0)
    if "arm" not in locked_parts:
        cli.set_lift_height(32.0, accel=8.0, max_speed=8.0)
    if "wheel" not in locked_parts and tension >= 5:
         cli.drive_wheels(0.0, 0.0)
    
    print("   [Speech Anim] Finished.")
