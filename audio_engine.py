import pyaudio
import numpy as np
import threading
import time

class SoundGenerator:
    def __init__(self, sample_rate=44100):
        self.sample_rate = sample_rate
        self.p = pyaudio.PyAudio()
        self.stream = None
        self.playing = False
        
        # Continuous Oscillator Params
        self.frequency = 440.0
        self.waveform = 'sine' 
        self.phase = 0
        
        # --- ADSR Envelope State ---
        # State: 0=IDLE, 1=ATTACK, 2=DECAY, 3=SUSTAIN, 4=RELEASE
        self.env_state = 0 
        self.env_level = 0.0
        
        # ADSR Config (Seconds)
        self.attack_time = 0.05
        self.decay_time = 0.1
        self.sustain_level = 0.7
        self.release_time = 0.3
        
        # Volume (Master)
        self.volume = 1.0 
        
        # Effects
        self.drive = 0.0

        # Drum / One-Shot System
        self.active_sounds = [] 
        self._lock = threading.Lock()
        
        self.drum_samples = self._generate_drum_samples()

    def _generate_drum_samples(self):
        samples = {}
        sr = self.sample_rate
        
        # 1. Kick
        duration = 0.3
        t = np.linspace(0, duration, int(sr * duration), False)
        freq_sweep = np.linspace(150, 50, len(t))
        envelope = np.exp(-10 * t) 
        phases = np.cumsum(2 * np.pi * freq_sweep / sr)
        kick = np.sin(phases) * envelope
        samples['kick'] = kick.astype(np.float32) * 0.8
        
        # 2. Snare
        duration = 0.2
        t = np.linspace(0, duration, int(sr * duration), False)
        noise = np.random.uniform(-1, 1, len(t))
        envelope = np.exp(-20 * t)
        snare = noise * envelope
        tone = np.sin(2 * np.pi * 180 * t) * envelope * 0.5
        samples['snare'] = (snare + tone).astype(np.float32) * 0.6
        
        # 3. 808 / HiHat
        duration = 0.1
        t = np.linspace(0, duration, int(sr * duration), False)
        noise = np.random.uniform(-1, 1, len(t))
        envelope = np.exp(-50 * t)
        hihat = noise * envelope
        hihat[1:] = hihat[1:] - 0.95 * hihat[:-1]
        samples['808'] = hihat.astype(np.float32) * 0.7 
        
        # 4. Clap
        duration = 0.3
        t = np.linspace(0, duration, int(sr * duration), False)
        noise = np.random.uniform(-1, 1, len(t))
        envelope = np.exp(-10 * t)
        trill = (np.sin(2 * np.pi * 30 * t) + 1) / 2 
        clap = noise * envelope * trill
        samples['clap'] = clap.astype(np.float32) * 0.7
        
        # 5. Bass
        duration = 0.8
        t = np.linspace(0, duration, int(sr * duration), False)
        bass = np.sin(2 * np.pi * 50 * t)
        envelope = np.exp(-3 * t)
        samples['bass'] = (bass * envelope).astype(np.float32) * 0.8

        return samples

    def start(self):
        if self.stream is not None:
            return
            
        self.playing = True
        self.stream = self.p.open(format=pyaudio.paFloat32,
                                  channels=1,
                                  rate=self.sample_rate,
                                  output=True,
                                  stream_callback=self._callback)
        self.stream.start_stream()

    def stop(self):
        if self.stream is not None:
            self.playing = False
            self.stream.stop_stream()
            self.stream.close()
            self.stream = None

    def trigger(self, sound_name):
        s_name = sound_name.lower()
        if s_name in self.drum_samples:
            sample = self.drum_samples[s_name]
            with self._lock:
                self.active_sounds.append([sample, 0])

    def set_frequency(self, freq):
        with self._lock:
            self.frequency = max(20.0, min(freq, 20000.0))

    def set_volume(self, vol):
        with self._lock:
            # We don't affect ADSR level directly, but master gain
            # For simplicity, let's keep ADSR as the volume controller
            # But if user wants to silence, we can check.
            pass

    def set_waveform(self, wave_type):
        with self._lock:
            self.waveform = wave_type

    def trigger_note(self, freq):
        """Piano Mode: Trigger Note (Start Attack)"""
        with self._lock:
            self.frequency = freq
            self.waveform = 'sine'
            # Start Attack
            self.env_state = 1 
            # If re-triggering, we start from current env_level
    
    def release_note(self):
        """Piano Mode: Release Note (Start Release)"""
        with self._lock:
            if self.env_state != 0 and self.env_state != 4:
                self.env_state = 4 # Release
    
    def set_drive(self, drive_amount):
        with self._lock:
            self.drive = drive_amount

    def _callback(self, in_data, frame_count, time_info, status):
        
        with self._lock:
            # --- 1. Compute Envelope for this chunk ---
            # Ideally we compute per-sample for smoothness.
            # But python callback is slow. Vectorize!
            
            # Params
            atk_samples = int(self.attack_time * self.sample_rate)
            dec_samples = int(self.decay_time * self.sample_rate)
            rel_samples = int(self.release_time * self.sample_rate)
            sus_level = self.sustain_level
            
            # We need an array of Envelope Levels for this frame.
            env_buffer = np.zeros(frame_count, dtype=np.float32)
            
            current_level = self.env_level
            
            # This is complex to vectorize perfectly with state changes mid-frame.
            # Simplified approach: Step through samples or small blocks?
            # Or just Linear interpolation from Current -> Target
            # For 128 samples (typical buffer), linear interp is fine for state transition.
            
            # Let's iterate? No, slow.
            # Let's handle state per-frame.
            # Calculate target change per sample
            
            if self.env_state == 1: # ATTACK -> 1.0
                step = 1.0 / atk_samples
                # Create ramp
                start = current_level
                end = start + step * frame_count
                
                # If we cross 1.0
                if end >= 1.0:
                    # Partial ramp, then switch to Decay
                    # For simplicity, just clip at 1.0 and switch state for NEXT frame
                    # To be precise, we should split the buffer. 
                    # Let's just Clamp for this frame and switch state.
                    env_buffer = np.linspace(start, end, frame_count)
                    np.clip(env_buffer, 0.0, 1.0, out=env_buffer)
                    self.env_state = 2 # Decay next time
                    current_level = 1.0
                else:
                    env_buffer = np.linspace(start, end, frame_count)
                    current_level = end
                    
            elif self.env_state == 2: # DECAY -> Sustain
                step = (1.0 - sus_level) / dec_samples
                # We are going DOWN
                start = current_level
                end = start - step * frame_count
                
                if end <= sus_level:
                    env_buffer = np.linspace(start, end, frame_count)
                    np.clip(env_buffer, sus_level, 1.0, out=env_buffer)
                    self.env_state = 3 # Sustain next time
                    current_level = sus_level
                else:
                    env_buffer = np.linspace(start, end, frame_count)
                    current_level = end
                    
            elif self.env_state == 3: # SUSTAIN
                env_buffer.fill(sus_level)
                current_level = sus_level
                
            elif self.env_state == 4: # RELEASE -> 0.0
                step = sus_level / rel_samples # Rate depends on start? Usually fixed time.
                # Actually Release rate should be constant to 0. 
                # step = 1.0 / rel_samples (full scale release rate)
                step = 1.0 / rel_samples
                
                start = current_level
                end = start - step * frame_count
                
                if end <= 0.0:
                    env_buffer = np.linspace(start, end, frame_count)
                    np.clip(env_buffer, 0.0, 1.0, out=env_buffer)
                    self.env_state = 0 # Idle
                    current_level = 0.0
                else:
                    env_buffer = np.linspace(start, end, frame_count)
                    current_level = end
            
            else: # IDLE
                current_level = 0.0
                env_buffer.fill(0.0)
            
            self.env_level = current_level
            
            # --- 2. Generate Oscillator ---
            if np.max(env_buffer) > 0.0001:
                freq = self.frequency
                drive = getattr(self, 'drive', 0.0)
                
                phase_inc = 2 * np.pi * freq / self.sample_rate
                phases = self.phase + np.arange(frame_count) * phase_inc
                self.phase = (self.phase + frame_count * phase_inc) % (2 * np.pi)
                
                if self.waveform == 'sine':
                    raw = np.sin(phases)
                elif self.waveform == 'square':
                    raw = np.sign(np.sin(phases))
                elif self.waveform == 'sawtooth':
                    p = (phases / (2 * np.pi)) % 1
                    raw = 2 * p - 1
                else:
                    raw = np.zeros(frame_count)
                
                # Apply Envelope!
                mixed_buffer = raw * env_buffer
            else:
                 mixed_buffer = np.zeros(frame_count, dtype=np.float32)

            # --- 3. Mix Drums ---
            for i in range(len(self.active_sounds) - 1, -1, -1):
                sample, idx = self.active_sounds[i]
                remaining = len(sample) - idx
                if remaining > frame_count:
                    mixed_buffer += sample[idx : idx + frame_count]
                    self.active_sounds[i][1] += frame_count
                else:
                    mixed_buffer[:remaining] += sample[idx:]
                    self.active_sounds.pop(i)
            
            # --- 4. Effects ---
            drive = getattr(self, 'drive', 0.0)
            if drive > 0.05:
                boost = 1.0 + (drive * 10.0)
                mixed_buffer = mixed_buffer * boost
                np.clip(mixed_buffer, -1.0, 1.0, out=mixed_buffer)

            np.clip(mixed_buffer, -1.0, 1.0, out=mixed_buffer)
            
            return (mixed_buffer.astype(np.float32).tobytes(), pyaudio.paContinue)

    def close(self):
        self.stop()
        self.p.terminate()
