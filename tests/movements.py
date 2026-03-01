import pycozmo
import time

with pycozmo.connect() as cli:
    # 1. Lift Arms (height is 0.0 to 1.0)
    cli.set_lift_height(height=0.8) 
    time.sleep(1)
    
    # 2. Look Around (angle is in radians)
    cli.set_head_angle(angle=-0.5) # Look down
    time.sleep(1)
    cli.set_head_angle(angle=0.7)  # Look up
    
    # 3. Drive and Turn
    cli.drive_wheels(lwheel_speed=50.0, rwheel_speed=-50.0, duration=1.0) # Spin