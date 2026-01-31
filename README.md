# HandNote 🎵🖐️

**Gesture-Controlled Virtual Instrument & Loop Station**

HandNote converts your hand movements into music in real-time using Computer Vision. It features a drum machine, a synthesizer piano, and a full loop station for creating beats on the fly.

![HandNote Demo](https://via.placeholder.com/800x450.png?text=HandNote+Demo)
_(Replace with actual screenshot)_

## Features 🚀

### 1. Multi-Mode Instrument

- **Drum Mode**: Kick, Snare, Bass, 808, Clap sounds. Synthesized in real-time.
- **Piano Mode**: Full C-Major scale. Supports **ADSR Envelopes** for realistic sound (Attack/Release).
- **Double Hand Control**:
  - **Right Hand**: Plays notes/beats.
  - **Left Hand**: Controls effects (Distortion) via a virtual slider.

### 2. Loop Station 🔄

- Record and layer beats in real-time.
- **Overdub**: Add new layers to your loop infinitely.
- **Speed Control**: Adjust BPM (Playback Speed) dynamically.
- **Save/Load**: Save your creations to JSON and load them later.

### 3. Visual Effects 🎨

- **Audio Visualizer**: Screen reacts to the beat with Pulse, Shake, and Flash effects.
- **HD Resolution**: Crisp 720p interface.

## Installation 🛠️

1. **Clone the Repo**

   ```bash
   git clone https://github.com/yourusername/HandNote.git
   cd HandNote
   ```

2. **Install Dependencies**

   ```bash
   pip install -r requirements.txt
   ```

   _Requires: `opencv-python`, `mediapipe`, `pyaudio`, `numpy`._

3. **Run the Application**
   ```bash
   python main.py
   ```

## Controls 🎮

| Action | Gesture / Control |
|sq|sq|
| **Trigger Sound** | Hover cursor over button + **PINCH** (Thumb+Index) |
| **Change Mode** | Press **MODE** button (Top Center) |
| **Distortion** | Move **Left Hand** Up/Down on the left side |
| **Record Loop** | Press **REC** (Left Menu) |
| **Clear Loop** | Press **CLEAR** (Left Menu) |
| **Change Speed** | Press **[+]** or **[-]** |

## Technology Stack 💻

- **Python**: Core logic.
- **OpenCV**: Computer Vision & GUI.
- **MediaPipe**: Hand Tracking.
- **PyAudio & NumPy**: Real-time Audio Synthesis (No samples used!).

## License 📄

MIT License. Feel free to use and modify!
