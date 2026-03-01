from LAB_Cozmo.Lab_speech import SpeechListener

def test_consume_word():
    listener = SpeechListener()
    
    # Mock some detected phrases
    listener.detected_words.add("hello there")
    listener.detected_words.add("bro you need to wake up")
    listener.detected_words.add("stop it")
    
    print(f"Current detected words: {listener.detected_words}")
    
    # Test 1: Substring match
    print("\nTest 1: Substring match for 'wake up'...")
    if listener.consume_word("wake up"):
        print("✅ SUCCESS: 'wake up' matched and consumed from phrase.")
    else:
        print("❌ FAILURE: 'wake up' was not detected.")
        
    print(f"Detected words after Test 1: {listener.detected_words}")
    
    # Test 2: Exact match
    print("\nTest 2: Exact match for 'stop it'...")
    if listener.consume_word("stop it"):
        print("✅ SUCCESS: 'stop it' matched exactly.")
    else:
        print("❌ FAILURE: 'stop it' was not detected.")
        
    # Test 3: No match
    print("\nTest 3: Non-existent word 'apple'...")
    if not listener.consume_word("apple"):
        print("✅ SUCCESS: 'apple' correctly not detected.")
    else:
        print("❌ FAILURE: 'apple' was detected but shouldn't have been.")

if __name__ == "__main__":
    test_consume_word()
