import pycozmo
import time

# Direct connection without the phone app!
with pycozmo.connect() as cli:
    print("Direct Connection Successful!")
    
    # Move the head up to look at you
    cli.set_head_angle(angle=0.6)
    time.sleep(1)
    
    # Drive the wheels for 2 seconds
    cli.drive_wheels(lwheel_speed=50.0, rwheel_speed=50.0, duration=2.0)
    
    print("Test Complete.")