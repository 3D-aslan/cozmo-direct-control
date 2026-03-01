import pycozmo
import time
# Importing your custom modules
from voice import generate_speech
from robot_body import move_robot, set_posture

def test_sync_action():
    # 1. Connect directly to Cozmo
    with pycozmo.connect() as cli:
        print("--- SYSTEM READY ---")
        
        # 2. Generate the robotic voice file
        # This uses your voice.py logic and saves it to /voices
        text_to_say = "I am moving and talking at the same time. Check this out!"
        voice_file, duration_sec = generate_speech(text_to_say)
        
        # 3. START THE ACTION
        print("Executing simultaneous action...")
        
        # A. Start the audio (This runs in the background on the robot)
        cli.play_audio(voice_file)
        
        # B. Immediately move the body while audio plays
        # He will lift arms and look up while talking
        set_posture(cli, lift_pos='up', head_pos='up')
        
        # C. Drive a little bit forward
        move_robot(cli, move_cmd='forward')
        
        # 4. SAFETY WAIT
        # We wait for the audio to finish before the connection closes
        time.sleep(duration_sec + 0.5)
        
        # Reset posture to neutral
        set_posture(cli, lift_pos='middle', head_pos='level')
        print("Test Complete.")

if __name__ == "__main__":
    test_sync_action()