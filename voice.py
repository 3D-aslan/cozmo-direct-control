import pyttsx3
import os
import numpy as np
import time  # Added to create unique names
from pydub import AudioSegment
import math
import queue
import speech_recognition as sr

# ═══════════════════════════════════════════════════════════════════════════
#  MIC & SPEECH RECOGNITION SETTINGS
# ═══════════════════════════════════════════════════════════════════════════

speech_queue = queue.Queue()
recognizer = sr.Recognizer()
# -- ACCENT & SENSITIVITY TWEAKS --
#recognizer.dynamic_energy_threshold = True
#recognizer.energy_threshold = 200     # Lower starting threshold = more sensitive (hears quieter voices)
#recognizer.pause_threshold = 2.0      # Increased from 0.8 -> 2.0. Lets you talk slower/pause more without being cut off.
#recognizer.phrase_threshold = 0.1     # Capture the first syllable faster
#recognizer.non_speaking_duration = 0.5 # Wait 0.5s before deciding it was a noise spike


def _mic_callback(recognizer_instance, audio):
    """Called automatically by the background listener for each detected phrase."""
    try:
        text = recognizer_instance.recognize_google(audio)
        print(f"\n   🎤 You said: \"{text}\"")
        speech_queue.put(text)
    except sr.UnknownValueError:
        pass
    except sr.RequestError as e:
        print(f"\n   ⚠ Speech recognition error: {e}")


def start_listening():
    """Start the background mic listener. Returns a stop function."""
    mic = sr.Microphone()
    with mic as source:
        print("   Calibrating mic for ambient noise...")
        recognizer.adjust_for_ambient_noise(source, duration=1)
    print("   🎤 Mic is live — always listening!\n")
    stop_fn = recognizer.listen_in_background(mic, _mic_callback, phrase_time_limit=15)
    return stop_fn

# Global Digital Volume (0.0 to 1.0)
_VOICE_VOLUME = 0.5

def set_voice_volume(level):
    """Sets the global voice output volume (0.0 to 1.0)"""
    global _VOICE_VOLUME
    _VOICE_VOLUME = max(0.0, min(1.0, float(level)))


# ═══════════════════════════════════════════════════════════════════════════
#  TENSION EFFECT SETTINGS
# ═══════════════════════════════════════════════════════════════════════════
# Speech speed:  tension 1 → RATE_MIN,  tension 10 → RATE_MAX
RATE_MIN, RATE_MAX         = 100, 115

# Pitch shift:   tension 1 → PITCH_MIN, tension 10 → PITCH_MAX
PITCH_MIN, PITCH_MAX       = 1.30, 1.50

# dB boost:      tension 1 → VOLUME_MIN, tension 10 → VOLUME_MAX
VOLUME_MIN, VOLUME_MAX     = -1.0, 2.0

def apply_robotic_vibrato(sound):
    # Process in 16-bit for better math precision
    sound_16 = sound.set_sample_width(2)
    samples = np.array(sound_16.get_array_of_samples()).astype(np.float32)
    t = np.arange(len(samples)) / sound_16.frame_rate
    
    # Aggressive modulation: 0-100% volume for "choppy" robotic effect
    modulation = (1.0 + np.sin(2 * np.pi * 50 * t)) / 2.0
    robotic_samples = (samples * modulation).astype(np.int16)
    return sound_16._spawn(robotic_samples.tobytes())

def generate_speech(text, tension=5):
    """Converts text to a unique robotic wav file.
    
    Args:
        text: The text to speak.
        tension: 1-10 scale. Affects speech rate, pitch, and volume.
                 1 = calm/quiet, 5 = normal, 10 = yelling/aggressive.
    """
    tension = max(1, min(10, tension))

    # ── Map tension to voice properties ──
    rate = int(RATE_MIN + (tension - 1) * (RATE_MAX - RATE_MIN) / 9)
    pitch_multiplier = PITCH_MIN + (tension - 1) * (PITCH_MAX - PITCH_MIN) / 9
    tension_gain_db = VOLUME_MIN + (tension - 1) * (VOLUME_MAX - VOLUME_MIN) / 9
    
    # Create a fresh engine each call to avoid pyttsx3 hang on repeated runAndWait()
    engine = pyttsx3.init()
    engine.setProperty('rate', rate)

    # Create a unique ID using the current time
    unique_id = int(time.time())
    raw_path = f"voices/temp_{unique_id}.wav"
    final_path = f"voices/robot_{unique_id}.wav"
    
    if not os.path.exists("voices"):
        os.makedirs("voices")

    # 1. Text to Speech
    engine.save_to_file(text, raw_path)
    engine.runAndWait()
    engine.stop()

    # 2. Robotic Processing
    time.sleep(0.1) 
    sound = AudioSegment.from_file(raw_path)
    
    # Pitch shift (tension-dependent)
    new_sample_rate = int(sound.frame_rate * pitch_multiplier)
    sound = sound._spawn(sound.raw_data, overrides={'frame_rate': new_sample_rate})
    
    # Normalization & Robotic Effect
    sound = sound.normalize(headroom=0.5)
    sound = apply_robotic_vibrato(sound)
    
    # ── Final Format for Cozmo (16-bit, 22050Hz, Mono) ──
    final_output = sound.set_frame_rate(22050).set_channels(1).set_sample_width(2)
    
    # ── Digital Volume Scaling ──
    if _VOICE_VOLUME <= 0:
        final_output = final_output - 120 # Effectively mute
    else:
        gain_db = 20 * math.log10(_VOICE_VOLUME)
        final_output = final_output + gain_db
    
    # ── Tension Volume Boost ──
    final_output = final_output + tension_gain_db

    # 3. Export to unique final location
    final_output.export(final_path, format="wav")
    
    # Cleanup the temp file to keep the folder small
    if os.path.exists(raw_path):
        os.remove(raw_path)
        
    duration_sec = len(final_output) / 1000.0
    return final_path, duration_sec