import pycozmo
import time

def move_robot(cli, move_cmd):
    """Handles driving logic"""
    if move_cmd == "forward":
        cli.drive_wheels(lwheel_speed=50.0, rwheel_speed=50.0, duration=1.0)
    elif move_cmd == "backward":
        cli.drive_wheels(lwheel_speed=-50.0, rwheel_speed=-50.0, duration=1.0)
    elif move_cmd == "turn_left":
        cli.drive_wheels(lwheel_speed=-30.0, rwheel_speed=30.0, duration=0.8)
    elif move_cmd == "turn_right":
        cli.drive_wheels(lwheel_speed=30.0, rwheel_speed=-30.0, duration=0.8)

def set_posture(cli, lift_pos, head_pos):
    """Handles arms and head independently"""
    # Lift logic (0.0 to 1.0)
    height = 0.8 if lift_pos == 'up' else (0.1 if lift_pos == 'down' else 0.4)
    cli.set_lift_height(height)
    
    # Head logic (Radians)
    angle = 0.6 if head_pos == 'up' else (-0.4 if head_pos == 'down' else 0.1)
    cli.set_head_angle(angle)