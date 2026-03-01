import os
import sys
from pycozmo.anim_encoder import AnimClips, AnimProceduralFace
from pycozmo.anim import PreprocessedClip

# Path to the animation file
RESOURCE_DIR = r"C:\Users\pc\Desktop\Cozmo\main.11.comdigitaldreamlabs\assets\cozmo_resources"
ANIM_FILE = os.path.join(RESOURCE_DIR, "assets", "animations", "anim_cozmosays_speakloop_01.bin")

print(f"Checking file: {ANIM_FILE}")

try:
    # Load clips
    clips_container = AnimClips.from_fb_file(ANIM_FILE)
    clip = clips_container.clips[0] # Get the first clip
    
    print(f"Clip: {clip.name}")
    print(f"Keyframes: {len(clip.keyframes)}")

    # Extract procedural face keyframes
    face_kfs = [kf for kf in clip.keyframes if isinstance(kf, AnimProceduralFace)]
    print(f"Found {len(face_kfs)} procedural face keyframes.")

    if not face_kfs:
        print("No procedural face keyframes found.")
        sys.exit()

    # Create output directory
    out_dir = "debug_faces"
    os.makedirs(out_dir, exist_ok=True)

    # Render first 5 keyframes
    for i, kf in enumerate(face_kfs[:5]):
        print(f"Rendering frame {i}...")
        try:
            im = PreprocessedClip.keyframe_to_im(kf)
            filename = os.path.join(out_dir, f"face_{i}.png")
            im.save(filename)
            print(f"  Saved to {filename}")
        except Exception as e:
            print(f"  Failed directly: {e}")
            # Try exploring why
            print(f"  Params: {kf.__dict__}")

    print("Done. Check 'debug_faces' directory.")

except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc()
