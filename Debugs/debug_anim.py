import os
import sys
from pycozmo.anim_encoder import AnimClips

# Set up paths
RESOURCE_DIR = r"C:\Users\pc\Desktop\Cozmo\main.11.comdigitaldreamlabs\assets\cozmo_resources"
ANIM_FILE = os.path.join(RESOURCE_DIR, "assets", "animations", "anim_cozmosays_speakloop_01.bin")

print(f"Checking file: {ANIM_FILE}")

try:
    clips_container = AnimClips.from_fb_file(ANIM_FILE)
    
    print(f"✅ Successfully parsed animation file.")
    print(f"Number of clips: {len(clips_container.clips)}")
    
    for i, clip in enumerate(clips_container.clips):
        print(f"\n--- Clip {i+1}: {clip.name} ---")
        print(f"Keyframe count: {len(clip.keyframes)}")
        
        # Calculate approximate duration
        max_trigger_time = 0
        kf_stats = []
        for kf in clip.keyframes:
            if hasattr(kf, 'trigger_time_ms'):
                 if kf.trigger_time_ms > max_trigger_time:
                     max_trigger_time = kf.trigger_time_ms
                 kf_stats.append((kf.trigger_time_ms, kf.__class__.__name__))
        
        print(f"Duration (last trigger): {max_trigger_time} ms")
        
        # Print keyframe distribution
        kf_stats.sort()
        for t, k_type in kf_stats:
             print(f"  @{t}ms: {k_type}")

except Exception as e:
    print(f"❌ Failed to parse: {e}")
    import traceback
    traceback.print_exc()
