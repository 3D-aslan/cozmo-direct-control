import pycozmo
import pyttsx3
import os
import time
import numpy as np
from pydub import AudioSegment

engine = pyttsx3.init()
engine.setProperty('rate', 100)

def apply_robotic_vibrato(sound):
    # Convert audio to raw samples
    samples = np.array(sound.get_array_of_samples()).astype(np.float32)
    
    # Create a 'metallic' sine wave (50Hz to 100Hz works best)
    # This adds the "buzzing" robot texture
    t = np.arange(len(samples)) / sound.frame_rate
    modulation = 0.5 + 0.5 * np.sin(2 * np.pi * 100 * t) 
    
    # Apply modulation
    robotic_samples = (samples * modulation).astype(np.int16)
    return sound._spawn(robotic_samples.tobytes())

def speak_robotic(cli, text):
    temp_file = "raw.wav"
    final_file = "voice.wav"

    engine.save_to_file(text, temp_file)
    engine.runAndWait()

    # Load and process
    sound = AudioSegment.from_file(temp_file)
    
    # 1. Shift Pitch Up (1.5 = Robot, 1.2 = Deep Robot)
    new_sample_rate = int(sound.frame_rate * 1.3)
    sound = sound._spawn(sound.raw_data, overrides={'frame_rate': new_sample_rate})
    sound = sound.set_frame_rate(22050).set_channels(1)

    # 2. Apply Metallic Buzz
    sound = apply_robotic_vibrato(sound)
    
    # 3. Add Silence Buffer
    final_output = sound + AudioSegment.silent(duration=1000)
    final_output.export(final_file, format="wav")

    cli.play_audio(final_file)
    time.sleep(len(final_output) / 1000.0)

with pycozmo.connect() as cli:
    speak_robotic(cli, "Direct hardware control active. Metallic filters engaged.")