import pycozmo
import time

from voice import generate_speech
from animations import head_anim, arm_anim, wheel_anim


def mood_test():
    with pycozmo.connect() as cli:
        print("--- MOOD TEST STARTING ---")

        # ── Phase 0: IDLE ───────────────────────────────────────────
        print("\n[Phase 0] Idle")
        print("  Looping idle animations for 10 seconds...")
        start = time.time()
        cycle = 0
        while time.time() - start < 10:
            head_anim.idle(cli)
            arm_anim.idle(cli)
            wheel_anim.idle(cli)
            cycle += 1
        print(f"  Idle finished ({cycle} cycles)")

        # ── Phase 1: HAPPY ──────────────────────────────────────────
        cli.wait_for_robot()
        print("\n[Phase 1] Happy")
        print("  Generating speech...")
        voice_file, _ = generate_speech("I am so happy to see you today!")
        print(f"  Playing audio: {voice_file}")
        cli.play_audio(voice_file)

        print("  Running animations...")
        head_anim.happy(cli)
        arm_anim.happy(cli)
        wheel_anim.happy(cli)

        print("  Waiting 1 seconds...")
        time.sleep(1)

        # ── Phase 2: ANGRY ──────────────────────────────────────────
        print("\n[Phase 2] Angry")
        print("  Waiting for robot...")
        cli.wait_for_robot()
        print("  Generating speech...")
        voice_file, _ = generate_speech("Actually, get away from me! You are annoying!")
        print(f"  Playing audio: {voice_file}")
        cli.play_audio(voice_file)

        print("  Running animations...")
        head_anim.angry(cli)
        arm_anim.angry(cli)
        wheel_anim.angry(cli)

        print("  Waiting 1 seconds...")
        time.sleep(1)

        # ── Phase 3: SAD ────────────────────────────────────────────
        print("\n[Phase 3] Sad")
        print("  Waiting for robot...")
        cli.wait_for_robot()
        print("  Generating speech...")
        voice_file, _ = generate_speech("I am sorry. I did not mean to yell.")
        print(f"  Playing audio: {voice_file}")
        cli.play_audio(voice_file)

        print("  Running animations...")
        head_anim.sad(cli)
        arm_anim.sad(cli)
        wheel_anim.sad(cli)

        print("  Waiting 3 seconds...")
        time.sleep(3)

        print("\n--- MOOD TEST COMPLETE ---")


if __name__ == "__main__":
    mood_test()
