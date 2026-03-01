
import inspect
import sys
import time
import pycozmo
import pycozmo.expressions as expressions

def list_and_play_exprs():
    # 1. CONNECT ONCE
    print("Connecting to Cozmo...")
    try:
        cli = pycozmo.Client()
        cli.start()
        cli.connect()
        cli.wait_for_robot()
    except Exception as e:
        print(f"Failed to connect: {e}")
        return

    try:
        print("Connected! Scanning for procedural expressions...")
        
        # 2. GET EXPRESSIONS
        exprs = []
        for name, obj in inspect.getmembers(expressions):
            if inspect.isclass(obj) and not name.startswith("_"):
                if hasattr(obj, "__init__"):
                     if "pycozmo" in str(obj.__module__):
                         exprs.append((name, obj))
        
        exprs.sort(key=lambda x: x[0])
        
        if not exprs:
            print("No expressions found.")
            return

        # 3. INTERACTIVE LOOP
        while True:
            print("\n" + "="*40)
            print("  AVAILABLE EXPRESSIONS")
            print("="*40)
            print("0. Awake (Reset Face)")
            for i, (name, _) in enumerate(exprs):
                print(f"{i+1}. {name}")
                
            print("\nEnter number to play (or 'q' to quit):")
            choice = input("> ").strip()
            
            if choice.lower() == 'q':
                break
                
            if choice == "0":
                print("--> Resetting to Awake Face...")
                cli.enable_procedural_face(True)
                continue

            # Parse input
            idx = -1
            try:
                idx = int(choice) - 1
            except ValueError:
                print("Invalid input (not a number).")
                continue

            if 0 <= idx < len(exprs):
                name, expr_class = exprs[idx]
                print(f"--> Persisting '{name}'...")
                
                try:
                    # Disable procedural face updates so our image stays
                    cli.enable_procedural_face(False)

                    # Instantiate and render the expression
                    factory = expr_class()
                    # Render to image
                    im = factory.render()
                    
                    # Resize to 128x32 because pycozmo only supports that for display_image
                    im = im.resize((128, 32))
                    
                    # Display on face indefinitely (no duration)
                    cli.display_image(im)
                    
                except Exception as e:
                    print(f"Error executing expression: {e}")
                    import traceback
                    traceback.print_exc()
            else:
                print("Invalid number (out of range).")

    finally:
        cli.disconnect()
        cli.stop()
        print("Disconnected.")

if __name__ == "__main__":
    list_and_play_exprs()
