import speech_recognition as sr
import time
import threading

def callback(recognizer, audio):
    try:
        # Check if we can recognize speech
        text = recognizer.recognize_google(audio)
        print(f"Heard: {text}")
        if "stop" in text.lower():
            print("!!! STOP DETECTED !!!")
    except sr.UnknownValueError:
        print("Could not understand audio")
    except sr.RequestError as e:
        print(f"Could not request results; {e}")

def test_background_listening():
    r = sr.Recognizer()
    m = sr.Microphone()
    
    print("Adjusting for ambient noise...")
    with m as source:
        r.adjust_for_ambient_noise(source)
    
    print("Listening in background... Say 'stop' to trigger.")
    stop_listening = r.listen_in_background(m, callback)
    
    # Simulate main loop
    for i in range(10):
        print(f"Main loop {i}")
        time.sleep(1)
        
    print("Stopping listener.")
    stop_listening(wait_for_stop=False)

if __name__ == "__main__":
    test_background_listening()
