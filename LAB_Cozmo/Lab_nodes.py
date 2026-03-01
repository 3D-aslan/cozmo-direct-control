import sys
import os
import time
import threading

# Add parent directory to sys.path to allow importing modules from 'animations'
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
if parent_dir not in sys.path:
    sys.path.append(parent_dir)

try:
    from animations import head_anim, arm_anim, wheel_anim
    from voice import generate_speech
    import pythoncom
except ImportError:
    print("Warning: Could not import animations or voice. Make sure you are running from the correct directory.")
    head_anim = None
    arm_anim = None
    wheel_anim = None
    generate_speech = None

class Node:
    """Base class for all Lab Nodes."""
    def __init__(self, node_type, name="Node"):
        self.node_type = node_type
        self.name = name
        self.next_node = None
        self.params = {}

    def set_next(self, node):
        self.next_node = node

    def run(self, cli, context=None):
        """Execute action and return the next node (Iterative model)."""
        wait = self.params.get("wait", True)
        print(f"Executing Node: {self.name} ({self.node_type}) [Wait={wait}]")
        
        def action_runner():
            try:
                self.execute_action(cli)
            except Exception as e:
                print(f"Error in node {self.name}: {e}")

        if wait:
            # Blocking
            action_runner()
            time.sleep(0.5)
        else:
            # Non-blocking
            threading.Thread(target=action_runner, daemon=True).start()

        return self.get_next_node(context)

    def get_next_node(self, context):
        """Default behavior: return the visually connected next node."""
        return self.next_node

    def execute_action(self, cli):
        """Override this in subclasses."""
        pass

class LoopStartNode(Node):
    def __init__(self, loop_id="A", condition="None", trigger_word=""):
        super().__init__("loop_start", "Loop Start")
        self.params["loop_id"] = loop_id
        self.params["condition"] = condition # "None" or "Voice Command"
        self.params["trigger_word"] = trigger_word
        self.end_node = None  # Reference to matching LoopEndNode

    def set_loop_id(self, val):
        self.params["loop_id"] = str(val)

    def set_condition(self, val):
        self.params["condition"] = str(val)

    def set_trigger_word(self, val):
        self.params["trigger_word"] = str(val).lower()

    def execute_action(self, cli):
        # Marker node, no action
        pass

class LoopEndNode(Node):
    def __init__(self, loop_id="A", repeats=1):
        super().__init__("loop_end", "Loop End")
        self.params["loop_id"] = loop_id
        self.params["repeats"] = repeats
        self.jump_node = None # Will be set by UI runner

    def set_loop_id(self, val):
        self.params["loop_id"] = str(val)
    
    def set_repeats(self, val):
        try:
            self.params["repeats"] = int(val)
        except:
            pass

    def execute_action(self, cli):
        pass

    def get_next_node(self, context):
        """Decide whether to jump back or proceed."""
        if not context or "counts" not in context:
            return self.next_node
        
        lid = self.params.get("loop_id", "A")
        repeats = self.params.get("repeats", 1)
        
        # Check for Voice Break
        if self.jump_node and hasattr(self.jump_node, "params"):
            condition = self.jump_node.params.get("condition", "None")
            trigger = self.jump_node.params.get("trigger_word", "").lower()
            
            if condition == "Voice Command" and trigger:
                listener = context.get("speech_listener")
                if listener:
                    # Check if word was said
                    if listener.consume_word(trigger):
                        print(f"Loop {lid}: Voice Trigger '{trigger}' detected! Breaking loop.")
                        context["counts"][lid] = 0 # Reset count
                        return self.next_node # Break
                    else:
                        print(f"Loop {lid}: Waiting for voice trigger '{trigger}'...")

        current_count = context["counts"].get(lid, 0)
        
        # If we haven't reached repeat count
        # Note: repeats=1 means run BODY once? or run body, then loop back 1 time?
        # Standard: Run body, hit end. If count < repeats, jump back.
        # Let's say repeats=2 means: Execute body 3 times total (Initial + 2 loops)
        # Or repeats=2 means total executions? 
        # User said "Loop... from end to start again".
        # Let's assume 'repeats' is the number of loops.
        
        if current_count < repeats:
            context["counts"][lid] = current_count + 1
            print(f"Loop {lid}: Iteration {context['counts'][lid]}/{repeats} -> Jumping back")
            if self.jump_node:
                return self.jump_node
        
        # Reset and finish
        print(f"Loop {lid}: Finished. Resetting count.")
        context["counts"][lid] = 0
        return self.next_node

class StartNode(Node):
    def __init__(self):
        super().__init__("start", "Start")

    def execute_action(self, cli):
        print("Sequence Started.")

class HeadNode(Node):
    def __init__(self, level=5):
        super().__init__("head", "Head")
        self.params["level"] = level

    def set_level(self, level):
        try:
            val = float(level)
            self.params["level"] = max(0, min(10, val))
        except ValueError:
            print(f"Invalid level for HeadNode: {level}")

    def execute_action(self, cli):
        level = self.params.get("level", 5)
        print(f"HeadNode moving to level {level}")
        if head_anim and cli:
            head_anim.head_set(cli, level)
        else:
            print("  -> (Simulation) Head set called")

class DelayNode(Node):
    def __init__(self, duration=1.0):
        super().__init__("delay", "Delay")
        self.params["duration"] = duration

    def set_duration(self, duration):
        try:
            val = float(duration)
            self.params["duration"] = max(0.1, val)
        except ValueError:
            print(f"Invalid duration for DelayNode: {duration}")

    def execute_action(self, cli):
        duration = self.params.get("duration", 1.0)
        print(f"DelayNode waiting for {duration} seconds...")
        time.sleep(duration)

class ArmNode(Node):
    def __init__(self, height=5):
        super().__init__("arm", "Arm")
        self.params["height"] = height

    def set_height(self, height):
        try:
            val = float(height)
            self.params["height"] = max(0, min(10, val))
        except ValueError:
            print(f"Invalid height for ArmNode: {height}")

    def execute_action(self, cli):
        height = self.params.get("height", 5)
        print(f"ArmNode setting height to {height}")
        if arm_anim and cli:
            arm_anim.arm_set(cli, height)
        else:
            print("  -> (Simulation) Arm set called")

class DriveNode(Node):
    def __init__(self, distance=50):
        super().__init__("drive", "Drive")
        self.params["distance"] = distance

    def set_distance(self, distance):
        try:
            val = float(distance)
            self.params["distance"] = val # Can be negative
        except ValueError:
            print(f"Invalid distance for DriveNode: {distance}")

    def execute_action(self, cli):
        dist = self.params.get("distance", 50)
        print(f"DriveNode driving {dist} mm")
        if wheel_anim and cli:
            wheel_anim.move(cli, dist)
        else:
            print("  -> (Simulation) Drive called")

class TurnNode(Node):
    def __init__(self, angle=90, direction="left"):
        super().__init__(f"turn_{direction}", f"Turn {direction.capitalize()}")
        self.params["angle"] = angle
        self.params["direction"] = direction

    def set_angle(self, angle):
        try:
            val = float(angle)
            self.params["angle"] = abs(val) 
        except ValueError:
            print(f"Invalid angle for TurnNode: {angle}")

    def execute_action(self, cli):
        angle = self.params.get("angle", 90)
        direction = self.params.get("direction", "left")
        print(f"TurnNode turning {direction} {angle} degrees")
        if wheel_anim and cli:
            if direction == "left":
                wheel_anim.turn_left(cli, angle)
            else:
                wheel_anim.turn_right(cli, angle)
        else:
            print(f"  -> (Simulation) Turn {direction} called")

class MoodNode(Node):
    def __init__(self, mood="idle"):
        super().__init__("mood", "Mood")
        self.params["mood"] = mood

    def set_mood(self, mood):
        self.params["mood"] = str(mood).lower()

    def execute_action(self, cli):
        mood_name = self.params.get("mood", "idle")
        print(f"MoodNode executing mood: {mood_name}")
        
        # Helper to execute animation if module exists
        def run_anim(module, m_name):
            if module and hasattr(module, m_name):
                try:
                    # e.g. head_anim.happy(cli)
                    fn = getattr(module, m_name)
                    print(f"  -> Playing {m_name} on {module.__name__}...")
                    fn(cli)
                except Exception as e:
                    print(f"Error executing {m_name} in {module.__name__}: {e}")
            else:
                pass
                # print(f"  -> (Warning) Module or function {m_name} not found.")

        # Execute sequentially (Head -> Arm -> Wheel)
        run_anim(head_anim, mood_name)
        run_anim(arm_anim, mood_name)
        run_anim(wheel_anim, mood_name)

class SpeechNode(Node):
    def __init__(self, text="Hello"):
        super().__init__("speech", "Speech")
        self.params["text"] = text

    def set_text(self, text):
        self.params["text"] = str(text)

    def execute_action(self, cli):
        text = self.params.get("text", "Hello")
        print(f"SpeechNode speaking: '{text}'")
        
        if generate_speech and cli:
            try:
                # Initialize COM for potential thread usage
                if pythoncom: pythoncom.CoInitialize()
                
                filename, duration = generate_speech(text)
                cli.play_audio(filename)
                time.sleep(duration)
            except Exception as e:
                print(f"Speech error: {e}")
        else:
            print(f"  -> (Simulation) Speak: {text}")
