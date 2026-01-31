import time
import json
import os

class LoopSequencer:
    def __init__(self):
        self.state = 'IDLE' # IDLE, RECORDING, PLAYING
        self.events = [] # List of {'offset': float, 'sound': str}
        self.start_time = 0
        self.loop_duration = 0
        self.last_loop_time = 0 
        
        # Playback cursor
        self.playback_start_time = 0
        
        # Speed Control
        self.playback_speed = 1.0 # 0.5 = Half speed, 2.0 = Double speed

    def start_recording(self):
        self.state = 'RECORDING'
        self.start_time = time.time()
        self.events = [] 
        self.playback_speed = 1.0 # Reset speed on new record
        print("Sequencer: Started Recording")

    def stop_recording(self):
        if self.state == 'RECORDING':
            self.loop_duration = time.time() - self.start_time
            self.state = 'PLAYING'
            self.playback_start_time = time.time()
            print(f"Sequencer: Loop Captured. Duration: {self.loop_duration:.2f}s")

    def clear(self):
        self.state = 'IDLE'
        self.events = []
        self.loop_duration = 0
        self.playback_speed = 1.0
        print("Sequencer: Cleared")

    def change_speed(self, delta):
        self.playback_speed += delta
        self.playback_speed = max(0.25, min(self.playback_speed, 4.0)) # Limit speed
        print(f"Speed: {self.playback_speed:.2f}x")

    def save(self, filename="loop_data.json"):
        if not self.events:
            print("Nothing to save.")
            return
        
        data = {
            "loop_duration": self.loop_duration,
            "playback_speed": self.playback_speed,
            "events": self.events
        }
        
        try:
            with open(filename, 'w') as f:
                json.dump(data, f)
            print("Saved to", filename)
        except Exception as e:
            print("Save failed:", e)

    def load(self, filename="loop_data.json"):
        if not os.path.exists(filename):
            print("No save file found.")
            return
            
        try:
            with open(filename, 'r') as f:
                data = json.load(f)
            
            self.loop_duration = data["loop_duration"]
            self.playback_speed = data.get("playback_speed", 1.0)
            self.events = data["events"]
            self.state = 'PLAYING' # Auto play on load
            self.playback_start_time = time.time()
            print("Loaded from", filename)
        except Exception as e:
            print("Load failed:", e)

    def add_event(self, sound_name):
        if self.state == 'RECORDING':
            offset = time.time() - self.start_time
            self.events.append({'offset': offset, 'sound': sound_name})
            print(f"Recorded: {sound_name} at {offset:.2f}s")
        elif self.state == 'PLAYING':
            # Overdub accounting for speed is tricky. 
            # Ideally overdub happens at 1.0x speed reference, OR we map current real time to loop time.
            # current_loop_time = (real_elapsed * speed) % duration
            # Stored offset corresponds to 1.0x time.
            
            current_time = time.time()
            elapsed_real = current_time - self.playback_start_time
            
            # Map to Loop Time
            effective_elapsed = elapsed_real * self.playback_speed
            loop_time = effective_elapsed % self.loop_duration
            
            self.events.append({'offset': loop_time, 'sound': sound_name})
            print(f"Overdub: {sound_name} at {loop_time:.2f}s")

    def update(self):
        if self.state != 'PLAYING' or self.loop_duration < 0.1:
            return []

        triggers = []
        current_time = time.time()
        elapsed_real = current_time - self.playback_start_time
        
        # Apply Speed
        effective_elapsed = elapsed_real * self.playback_speed
        
        # Determine loop progress
        loop_time = effective_elapsed % self.loop_duration
        
        # We need to detect if an event happened between last_loop_time and loop_time.
        # But wait, last_loop_time is also scaled? 
        # Yes, we should track loop_time directly.
        
        prev_loop_time = self.last_loop_time
        self.last_loop_time = loop_time
        
        # Check wrap around logic with potentially large speed skips
        # If speed is high, we might skip events if delta is fixed.
        # But here we compare time intervals, so we are good.
        
        for event in self.events:
            t = event['offset']
            should_play = False
            
            if prev_loop_time < loop_time:
                # Normal: prev ... t ... curr
                if prev_loop_time <= t < loop_time:
                    should_play = True
            else:
                # Wrapped
                if t >= prev_loop_time or t < loop_time:
                    should_play = True
            
            if should_play:
                triggers.append(event['sound'])

        return triggers

    def get_progress(self):
        if self.state == 'PLAYING':
            elapsed_real = time.time() - self.playback_start_time
            effective_elapsed = elapsed_real * self.playback_speed
            return (effective_elapsed % self.loop_duration) / self.loop_duration
        return 0
