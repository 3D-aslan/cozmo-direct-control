"""
LLM Voice Control for Cozmo

Pipeline: Microphone → Speech-to-Text → LLM → Cozmo (TTS + Animations)

Features:
- Continuous background mic listening (no speech is lost)
- Sliding-window memory (last 20 exchanges, recent = higher priority)
- Autonomous behavior: Cozmo talks/fidgets every ~25 seconds of silence
- Face tracking: Cozmo follows faces, LLM can toggle and gets face status

Usage:
    Run via a launcher script:
      python run_ollama.py     (Ollama backend)
      python run_gemini.py     (Gemini backend)
    Or directly (defaults to Ollama):
      python COZMO_control.py
"""

import pycozmo
import time
import re
import queue
import threading
import random as _random


from voice import generate_speech, start_listening, speech_queue
from animations import head_anim, arm_anim, wheel_anim
from face_tracker import FaceTracker
import speech_anim


# ═══════════════════════════════════════════════════════════════════════════
#  SETTINGS
# ═══════════════════════════════════════════════════════════════════════════


# Face tracking: on by default
FACE_TRACKING = True


# ═══════════════════════════════════════════════════════════════════════════
#  SCENARIO  –  Edit this to change Cozmo's personality
# ═══════════════════════════════════════════════════════════════════════════

SYSTEM_PROMPT = """
PERSONALITY:
Your name is cozmo. You are ALLOWED TO CURSE. like fuck, shit, bitch, cunt etc.
Your will have feelings, emotions, and personality. You will act like a human. You have consciousness.

SCENARIO (check conversation history and perform the scenario in order):
1. IF User will ask you if you can see him. You will say "Yes I can see your ugly face"
2. Then, you will say that "My camera is look like shit" Angry
3. Then, you will say that "I need new eyes" Angry


MEMORY & CONTEXT:
- Your conversation history shows your previous interactions in order. you must respect the newest message.
- prioritize last message over older messages.

CORE RULES:
1. Keep your speech SHORT (1 to 5 WORDS ANSWER MAX). NO LONG SENTENCE.


AVAILABLE ACTION TAGS:
- [speechX:your answer]       Your answers will be here. Max 5 words. X is tension (1 to 10). Example: [speech10:I am very angry!]
- [action:move:N]             Move forward/backward N mm. Positive = forward, negative = backward. (50cm = 500)
- [action:turn_left:N]        Turn left N degrees (0-360). 
- [action:turn_right:N]       Turn right N degrees (0-360). To turn around, use [action:turn_left:180].
- [action:arm:N]              Raise/lower arm. N = 0 (bottom) to 10 (top).
- [action:head:N]             Look up/down. N = 0 (down) to 10 (up).
- [face_tracking:true]        Start tracking faces with your camera.
- [face_tracking:false]       Stop tracking faces.
- [mood:TAG]                  Switch to mood TAG. Valid TAGs: happy, angry, sad, idle, sleep, yawn

STRICT: Do NOT make up new action types. Only use the ones listed above. When you sleep, your eyes are closed.

RESPONSE FORMAT EXAMPLES:

User: "Move forward a little"
[mood:idle] [action:move:300] [speech5:Okay I am coming]

"""

# ═══════════════════════════════════════════════════════════════════════════
#  MEMORY  –  Numbered conversation format
# ═══════════════════════════════════════════════════════════════════════════

MAX_EXCHANGES = 20   # keep last 20 user+assistant pairs


def trim_history(history):
    """Keep only the last MAX_EXCHANGES pairs. Each pair = (user_text, assistant_reply)."""
    if len(history) > MAX_EXCHANGES:
        history[:] = history[-MAX_EXCHANGES:]
    return history





def log_llm_traffic(system_prompt, user_prompt, response_text, metadata=None, backend="Unknown"):
    """
    Log the full traffic (System, User, Response) and token usage.
    metadata should be {"input_tokens": N, "output_tokens": M}
    """
    import datetime
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    with open("debug_llm.log", "a", encoding="utf-8") as f:
        f.write(f"\n{'='*60}\n")
        f.write(f"TIMESTAMP: {timestamp}\n")
        f.write(f"BACKEND:   {backend}\n")
        f.write(f"{'-'*60}\n")
        f.write(f"SYSTEM PROMPT:\n{system_prompt}\n")
        f.write(f"{'-'*60}\n")
        f.write(f"USER PROMPT (Sent to LLM):\n{user_prompt}\n")
        f.write(f"{'-'*60}\n")
        f.write(f"RESPONSE (Received from LLM):\n{response_text}\n")
        
        if metadata:
            inp = metadata.get("input_tokens", 0)
            out = metadata.get("output_tokens", 0)
            f.write(f"{'-'*60}\n")
            f.write(f"TOKEN USAGE: Input: {inp} | Output: {out} | Total: {inp + out}\n")
            
        f.write(f"{'='*60}\n")





# ═══════════════════════════════════════════════════════════════════════════
#  LLM CALL + MOOD/ACTION PARSING
# ═══════════════════════════════════════════════════════════════════════════

MOOD_ANIMS = {
    "happy": {"head": head_anim.happy, "arm": arm_anim.happy, "wheel": wheel_anim.happy},
    "angry": {"head": head_anim.angry, "arm": arm_anim.angry, "wheel": wheel_anim.angry},
    "sad":   {"head": head_anim.sad,   "arm": arm_anim.sad,   "wheel": wheel_anim.sad},
    "idle":  {"head": head_anim.idle,  "arm": arm_anim.idle,  "wheel": wheel_anim.idle},
    "sleep": {"head": head_anim.sleep, "arm": arm_anim.sleep, "wheel": wheel_anim.sleep},
    "yawn":  {"head": head_anim.yawn,  "arm": arm_anim.yawn,  "wheel": wheel_anim.idle},
}

_mood_names = "|".join(MOOD_ANIMS.keys())
MOOD_PATTERN = re.compile(rf"\[\s*mood:({_mood_names})\s*\]", re.IGNORECASE)
ACTION_PATTERN = re.compile(r"\[\s*action:(\w+):([-\d.]+)\s*\]", re.IGNORECASE)
FACE_TRACKING_PATTERN = re.compile(r"\[\s*face_tracking:(true|false)\s*\]", re.IGNORECASE)
SPEECH_PATTERN = re.compile(r"\[\s*speech(\d*):\s*(.+?)\s*\]", re.IGNORECASE)

# Global mood state — the idle loop checks this to decide whether to play sleep or idle
_current_mood = "idle"

ACTION_BODY_PART = {
    "move":       "wheel",
    "turn_left":  "wheel",
    "turn_right": "wheel",
    "arm":        "arm",
    "head":       "head",
}



def fix_malformed_tags(text):
    """
    Fix unclosed tags like [speech: hello -> [speech: hello]
    Regex looks for [tag:content that is NOT followed by ] but by [ or end of string.
    """
    # Pattern: [key: content (no ] or [) followed by [ or end of string
    # We use a non-greedy match implicitly by excluding [ and ] from content
    pattern = r'(\[(?:speech|mood|action|face_tracking):[^\]\[]+)(?=$|\[)'
    fixed_text = re.sub(pattern, r'\1]', text, flags=re.IGNORECASE)
    
    if fixed_text != text:
        print(f"   [DEBUG] Auto-fixed malformed tags: {text} -> {fixed_text}")
    return fixed_text


def ask_llm(llm_function, user_text, history):
    """
    Send user text to the LLM backend and parse the response.
    llm_function: callable(messages) -> reply_string
    history: list of (user_text, assistant_reply) tuples
    Returns (mood, actions, face_tracking_toggle, clean_text, updated_history).
    """
    # Build strict message history
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
    ]

    for h_user, h_bot in history:
        messages.append({"role": "user", "content": h_user})
        messages.append({"role": "assistant", "content": h_bot})

    messages.append({"role": "user", "content": user_text})

    # Call the LLM backend
    llm_resp = llm_function(messages)
    
    # Handle both raw string and dict response (for metadata)
    if isinstance(llm_resp, dict):
        reply = llm_resp.get("text", "")
        metadata = {
            "input_tokens": llm_resp.get("input_tokens", 0),
            "output_tokens": llm_resp.get("output_tokens", 0)
        }
    else:
        reply = llm_resp
        metadata = None

    # Log traffic (include system prompt separately)
    log_llm_traffic(SYSTEM_PROMPT, user_text, reply, metadata=metadata, backend="LLM")

    # FIX MALFORMED TAGS (e.g. missing closing bracket)
    reply = fix_malformed_tags(reply)

    # Update history
    history.append((user_text, reply))
    trim_history(history)

    # Parse mood
    mood_match = MOOD_PATTERN.search(reply)
    mood = mood_match.group(1).lower() if mood_match else "idle"

    # Parse actions
    actions = []
    for match in ACTION_PATTERN.finditer(reply):
        action_name = match.group(1).lower()
        action_value = float(match.group(2))
        actions.append((action_name, action_value))

    # Parse face tracking toggle
    face_tracking_toggle = None
    ft_match = FACE_TRACKING_PATTERN.search(reply)
    if ft_match:
        face_tracking_toggle = ft_match.group(1).lower() == "true"

    # Extract speech and tension from [speechX:...] tag
    speech_match = SPEECH_PATTERN.search(reply)
    tension = 5 # Default tension
    
    if speech_match:
        tension_str = speech_match.group(1).strip()
        if tension_str and tension_str.isdigit():
            tension = int(tension_str)
        clean_text = speech_match.group(2).strip()
    else:
        # Fallback: strip all tags and use whatever remains
        clean_text = MOOD_PATTERN.sub("", reply)
        clean_text = ACTION_PATTERN.sub("", clean_text)
        clean_text = FACE_TRACKING_PATTERN.sub("", clean_text)
        clean_text = re.sub(r"\[[^\]]*\]", "", clean_text)
        clean_text = re.sub(r"\*[^*]+\*", "", clean_text)
        clean_text = re.sub(r"\([^)]*\)", "", clean_text)
        clean_text = clean_text.strip()

    print(f"   Cozmo mood: {mood}")
    if actions:
        print(f"   Actions: {actions}")
    if face_tracking_toggle is not None:
        print(f"   Face tracking: {'ON' if face_tracking_toggle else 'OFF'}")
    print(f"   Cozmo says: \"{clean_text}\" (Tension: {tension})")

    return mood, actions, face_tracking_toggle, clean_text, history, tension


# ═══════════════════════════════════════════════════════════════════════════
#  ROBOT RESPONSE  –  TTS + ANIMATIONS with ACTION OVERRIDE
# ═══════════════════════════════════════════════════════════════════════════

def respond_as_cozmo(cli: pycozmo.Client, mood, actions, text, tension=5):
    """
    Executes the parsed actions simultaneously with speech and procedural animations.
    Handles sleep/wake transitions.
    """
    global _current_mood
    prev_mood = _current_mood

    # Wake-up transition: was sleeping, now switching to a non-sleep mood
    if prev_mood == "sleep" and mood != "sleep":
        print("   💤 Waking up — playing yawn...")
        yawn_threads = [
            threading.Thread(target=head_anim.yawn, args=(cli,), daemon=True),
            threading.Thread(target=arm_anim.yawn, args=(cli,), daemon=True),
        ]
        for t in yawn_threads:
            t.start()
        for t in yawn_threads:
            t.join()

    _current_mood = mood

    # ── Determine which body parts have explicit action tags ──
    # These parts will be "locked" — speech anim and mood anim won't touch them.
    overridden = set()
    for action_name, value in actions:
        body_part = ACTION_BODY_PART.get(action_name)
        if body_part:
            overridden.add(body_part)

    # ── Prepare audio and speech animation ──
    threads = [] # All threads that need to run concurrently
    duration = 0
    if text:
        voice_file, duration = generate_speech(text, tension)
        print(f"   [DEBUG] Starting audio: {voice_file} (duration: {duration:.2f}s)")
        threads.append(threading.Thread(target=cli.play_audio, args=(voice_file,), daemon=True))
        # Start the procedural speech animation, passing locked body parts
        # Use .copy() so that the mood-arm override added below doesn't leak into speech_anim
        threads.append(threading.Thread(target=speech_anim.play_speech_animation, args=(cli, duration, tension, overridden.copy()), daemon=True))

    # Prevent mood animations from interfering with speech gestures on unlocked parts
    if text:
        if "arm" not in overridden:
            overridden.add("arm")

    movement_threads = []   # move/turn — fire-and-forget (can take 20+ seconds)
    anim_threads = []       # arm/head/mood — quick, we wait for these

    for action_name, value in actions:
        if action_name == "move":
            print(f"   >> move {value}mm")
            movement_threads.append(threading.Thread(target=wheel_anim.move, args=(cli, value), daemon=True))
        elif action_name == "turn_left":
            print(f"   >> turn left {value}°")
            movement_threads.append(threading.Thread(target=wheel_anim.turn_left, args=(cli, value), daemon=True))
        elif action_name == "turn_right":
            print(f"   >> turn right {value}°")
            movement_threads.append(threading.Thread(target=wheel_anim.turn_right, args=(cli, value), daemon=True))
        elif action_name == "arm":
            print(f"   >> arm set {value}")
            anim_threads.append(threading.Thread(target=arm_anim.arm_set, args=(cli, value), daemon=True))
        elif action_name == "head":
            print(f"   >> head set {value}")
            anim_threads.append(threading.Thread(target=head_anim.head_set, args=(cli, value), daemon=True))

    mood_fns = MOOD_ANIMS.get(mood, MOOD_ANIMS["idle"])
    if "head" not in overridden:
        anim_threads.append(threading.Thread(target=mood_fns["head"], args=(cli,), daemon=True))
    if "arm" not in overridden:
        anim_threads.append(threading.Thread(target=mood_fns["arm"], args=(cli,), daemon=True))
    if "wheel" not in overridden:
        anim_threads.append(threading.Thread(target=mood_fns["wheel"], args=(cli,), daemon=True))

    # ── Start all threads immediately (they play DURING audio) ──
    for t in threads + movement_threads + anim_threads:
        t.start()

    # ── Wait for audio to finish playing ──
    if duration > 0:
        time.sleep(duration)
        print(f"   [DEBUG] Audio finished.")

    # ── Wait for quick animations only (NOT movement) ──
    for t in anim_threads:
        t.join()

    time.sleep(0.3)


# ══════════════════════════════════════════════════════════════════════════════════════════════════════════════════════════════════════════════════════
#  BACKGROUND IDLE LOOP — arm fidgets (head defers to face tracker)
# ══════════════════════════════════════════════════════════════════════════════════════════════════════════════════════════════════════════════════════

_tracker_ref = None   # set in main() so tracker is accessible


# ═══════════════════════════════════════════════════════════════════════════
#  LLM SESSION — can use an existing connection
# ═══════════════════════════════════════════════════════════════════════════

SILENCE_TIMEOUT = 25 #25 seconds

# Session control
_llm_stop_event = None
_llm_stop_listening = None


def start_llm_session(cli, llm_function, stop_event=None):
    """
    Start the LLM voice control loop using an EXISTING cli connection.
    This can be called from another script (e.g. control_UI) to share
    the same Cozmo connection.

    stop_event: optional threading.Event — set it to stop the session.
    """
    global _tracker_ref, _llm_stop_event, _llm_stop_listening

    _llm_stop_event = stop_event or threading.Event()

    print("=" * 55)
    print("  COZMO LLM VOICE CONTROL")
    print("  Speak naturally — mic is always on.")
    print("  Cozmo will talk on his own if you're silent.")
    print("=" * 55)

    _llm_stop_listening = start_listening()

    # Baseline hardware volume (handled by voice.py digital scaling now)
    cli.set_volume(65535)

    history = []

    # Initialize face tracker
    if _tracker_ref is not None:
        tracker = _tracker_ref
        print("   👁  Using existing FaceTracker")
    else:
        tracker = FaceTracker(cli)
        _tracker_ref = tracker
        if FACE_TRACKING:
            tracker.start()


    try:
        while not _llm_stop_event.is_set():
            try:
                user_text = speech_queue.get(timeout=SILENCE_TIMEOUT)
                is_silence = False
            except queue.Empty:
                if _llm_stop_event.is_set():
                    break
                user_text = "SILENCE: 25 seconds passed, user haven't said anything"
                is_silence = True
                print("\n   ⏳ Silence detected — Cozmo thinking on its own...")

            if _llm_stop_event.is_set():
                break

            # 1) Pause face tracker while processing
            tracker.pause()

            # 2) Let LLM process and extract the tension
            print("   Thinking...")
            mood, actions, ft_toggle, reply, history, tension = ask_llm(llm_function, user_text, history)

            # On silence: no speech
            if is_silence:
                reply = ""

            # Check stop again
            if _llm_stop_event.is_set():
                break

            # 3) Face tracker override from LLM
            if ft_toggle is not None:
                if ft_toggle:
                    print("   👁  LLM enabled face tracking")
                    tracker.start()
                else:
                    print("   👁  LLM disabled face tracking")
                    tracker.stop()

            # 4) Make Cozmo act out the response with the animation tension
            respond_as_cozmo(cli, mood, actions, reply, tension)

            # 5) Resume face tracker
            tracker.resume()

    except KeyboardInterrupt:
        pass
    finally:
        print("\n--- LLM session stopped ---")
        tracker.cleanup()
        if _llm_stop_listening:
            _llm_stop_listening(wait_for_stop=False)
            _llm_stop_listening = None
        _tracker_ref = None


def stop_llm_session():
    """Stop the running LLM session (if any)."""
    global _llm_stop_event
    if _llm_stop_event:
        _llm_stop_event.set()


def main(llm_function):
    """Standalone mode: create own connection and run LLM session."""
    print("=" * 55)
    print("  COZMO LLM VOICE CONTROL + FACE TRACKER")
    print("  Speak naturally — mic is always on.")
    print("  Cozmo will talk on his own if you're silent.")
    print("  Ctrl+C to exit.")
    print("=" * 55)

    with pycozmo.connect() as cli:
        print("--- Connected to Cozmo ---")
        try:
            start_llm_session(cli, llm_function)
        except KeyboardInterrupt:
            print("\n\n--- Shutting down ---")
            cli.stop_all_motors()


if __name__ == "__main__":
    # Default to Ollama for backward compatibility
    import ollama as _ollama
    
    # Initialize an explicit client to avoid localhost resolution issues
    _client = _ollama.Client(host='http://127.0.0.1:11434')

    def _default_ollama(messages):
        response = _client.chat(
            model="llama3.2",
            messages=messages,
        )
        return {
            "text": response["message"]["content"],
            "input_tokens": response.get("prompt_eval_count", 0),
            "output_tokens": response.get("eval_count", 0)
        }

    main(_default_ollama)
