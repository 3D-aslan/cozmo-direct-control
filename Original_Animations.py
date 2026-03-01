import os
import pycozmo
from dotenv import load_dotenv

load_dotenv()

# Path to the cozmo_resources folder (from Cozmo Android APK).
# Set COZMO_RESOURCE_DIR in .env, or place a 'cozmo_resources' folder next to this script.
RESOURCE_DIR = os.getenv("COZMO_RESOURCE_DIR", 
                         os.path.join(os.path.dirname(__file__), "cozmo_resources"))

def get_all_animation_names():
    """Scans the folder and returns a list of all 900+ animation names."""
    anim_path = os.path.join(RESOURCE_DIR, "assets", "animations")
    
    if not os.path.exists(anim_path):
        print(f"ERROR: Could not find animations at {anim_path}")
        return []

    anims = []
    # Look for every .bin file
    for filename in os.listdir(anim_path):
        if filename.endswith(".bin"):
            # Remove the ".bin" extension to get the real name
            clean_name = filename.replace(".bin", "")
            anims.append(clean_name)
    
    # Sort them so they are easy to find in the list
    return sorted(anims)

def play_animation(cli, anim_name):
    """Plays a specific animation by name."""
    print(f"🎬 Playing animation: {anim_name}")
    
    # PyCozmo can play the file directly if resources are loaded
    try:
        # We load the specific file from the resources
        # cli.play_anim(anim_name) returns None and plays in background
        cli.play_anim(anim_name)
        print("✅ Animation started (running in background).")
    except Exception as e:
        print(f"❌ Failed to play animation: {e}")

# Test code (Only runs if you run this file directly)
if __name__ == "__main__":
    print(f"Found {len(get_all_animation_names())} animations!")