
import pycozmo
import time

def list_anims():
    with pycozmo.connect() as cli:
        print("Waiting for animations to load...")
        # Give it a moment to sync
        cli.wait_for_robot()
        
        # Animations are loaded asynchronously in the background client
        # We might need to wait a bit or ensure they are loaded
        # pycozmo loads them on connection if enable_animations=True (default)
        
        # Let's try to get them
        anims = cli.get_anim_names()
        
        if not anims:
            print("No animations found yet. Waiting 2 seconds...")
            time.sleep(2)
            anims = cli.get_anim_names()
            
        print(f"\nFound {len(anims)} animations:\n")
        for name in sorted(anims):
            print(f"- {name}")

if __name__ == "__main__":
    list_anims()
