import speech_recognition as sr
import threading
import time

class SpeechListener:
    def __init__(self):
        self.recognizer = sr.Recognizer()
        self.microphone = sr.Microphone()
        self.stop_listening = None
        self.detected_words = set()
        self.lock = threading.Lock()
        self.is_running = False

    def start(self):
        """Starts listening in the background."""
        if self.is_running: return
        
        self.clear()
        self.is_running = True
        
        try:
            # Adjust for ambient noise once before starting
            with self.microphone as source:
                self.recognizer.adjust_for_ambient_noise(source, duration=1.0)
            
            # Start background thread
            self.stop_listening = self.recognizer.listen_in_background(
                self.microphone, self._callback, phrase_time_limit=3
            )
            print("SpeechListener: Started listening...")
        except Exception as e:
            print(f"SpeechListener Error: {e}")
            self.is_running = False

    def stop(self):
        """Stops listening."""
        if self.stop_listening:
            self.stop_listening(wait_for_stop=False)
            self.stop_listening = None
        self.is_running = False
        print("SpeechListener: Stopped.")

    def _callback(self, recognizer, audio):
        """Background callback when audio is recorded."""
        try:
            # Use Google Web Speech API (default key)
            text = recognizer.recognize_google(audio).lower()
            print(f"SpeechListener Heard: '{text}'")
            
            with self.lock:
                # Add individual words to the set
                words = text.split()
                self.detected_words.update(words)
                # Also add the full phrase just in case
                self.detected_words.add(text)
                
        except sr.UnknownValueError:
            # Audio not understood
            pass
        except sr.RequestError as e:
            print(f"SpeechListener Request Error: {e}")

    def consume_word(self, word):
        """Checks if a word was detected and removes it. Returns True if found."""
        word = word.lower().strip()
        with self.lock:
            # 1. Check for exact match in individual words or phrases
            if word in self.detected_words:
                self.detected_words.remove(word)
                return True
            
            # 2. Substring matching: check if 'word' is inside any longer detected phrase
            found_phrase = None
            for phrase in self.detected_words:
                if word in phrase:
                    found_phrase = phrase
                    break
            
            if found_phrase:
                self.detected_words.remove(found_phrase)
                return True
                
            return False

    def clear(self):
        with self.lock:
            self.detected_words.clear()
