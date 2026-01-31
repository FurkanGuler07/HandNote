import cv2
import time
import numpy as np
import math
from hand_tracking import HandDetector
from audio_engine import SoundGenerator
from ui_components import Button
from sequencer import LoopSequencer
from visualizer import Visualizer

def main():
    # 1. Initialize Modules
    wCam, hCam = 1280, 720
    cap = cv2.VideoCapture(0)
    cap.set(3, wCam)
    cap.set(4, hCam)

    detector = HandDetector(maxHands=2, detectionCon=0.7) 
    synth = SoundGenerator()
    synth.start() 
    
    sequencer = LoopSequencer()
    viz = Visualizer()

    pTime = 0
    
    # 2. Setup GUI Buttons
    
    # --- Visual Layout ---
    btn_w, btn_h = 100, 60
    start_x = wCam - btn_w - 40 
    start_y = 120 
    spacing = 20
    
    # Mode: DRUMS
    drum_buttons = []
    drum_labels = ["Kick", "Snare", "Bass", "808", "Clap"]
    for i, label in enumerate(drum_labels):
        pos = (start_x, start_y + i * (btn_h + spacing))
        drum_buttons.append(Button(pos, (btn_w, btn_h), label))
        
    # Mode: PIANO
    piano_buttons = []
    notes = {
        "C": 261.63, "D": 293.66, "E": 329.63, "F": 349.23,
        "G": 392.00, "A": 440.00, "B": 493.88
    }
    scale_order = ["C", "D", "E", "F", "G", "A", "B"]
    for i, label in enumerate(scale_order):
         pos = (start_x, start_y + i * (btn_h + spacing))
         piano_buttons.append(Button(pos, (btn_w, btn_h), label, color=(200, 200, 255)))

    # --- Mode Switch & Sequencer (Left Side) ---
    seq_buttons = []
    
    # MODE Button 
    btn_mode = Button((wCam//2 - 50, 20), (100, 50), "DRUMS", color=(100, 200, 100))
    
    # Controls Block (Top Left)
    ctrl_x = 40
    ctrl_y = 100
    
    # Row 1: REC | CLEAR
    btn_rec = Button((ctrl_x, ctrl_y), (100, 60), "REC", color=(50, 50, 200), click_color=(255, 0, 0))
    btn_clear = Button((ctrl_x, ctrl_y + 80), (100, 60), "CLEAR", color=(100, 100, 100))
    
    # Row 2: SPEED - | +
    btn_speed_down = Button((ctrl_x, ctrl_y + 160), (45, 60), "-", color=(50, 50, 50))
    btn_speed_up = Button((ctrl_x + 55, ctrl_y + 160), (45, 60), "+", color=(50, 50, 50))
    
    # Row 3: SAVE | LOAD
    btn_save = Button((ctrl_x, ctrl_y + 240), (100, 50), "SAVE", color=(0, 100, 100))
    btn_load = Button((ctrl_x, ctrl_y + 300), (100, 50), "LOAD", color=(0, 100, 100))
    
    seq_buttons = [btn_rec, btn_clear, btn_speed_down, btn_speed_up, btn_save, btn_load]
    
    current_mode = "DRUMS" 

    try:
        while True:
            success, img = cap.read()
            if not success:
                print("Failed to read from camera")
                break
                
            img = cv2.flip(img, 1) 
            
            # --- 0. VISUALIZER UPDATE ---
            img = viz.update(img)
            
            # --- Logic Updates ---
            triggers = sequencer.update()
            if triggers:
                for sound in triggers:
                    synth.trigger(sound) 
                    viz.trigger_beat(intensity=0.6)

            # Display Sequencer Progress & Speed
            if sequencer.state == 'PLAYING':
                progress = sequencer.get_progress()
                bar_h = 10
                bar_w = int(wCam * progress)
                cv2.rectangle(img, (0, hCam - bar_h), (bar_w, hCam), (0, 255, 0), cv2.FILLED)
            elif sequencer.state == 'RECORDING':
                if int(time.time() * 2) % 2 == 0:
                    cv2.circle(img, (wCam//2, 80), 10, (0, 0, 255), cv2.FILLED)
            
            # Draw BPM info
            cv2.putText(img, f"SPD: {sequencer.playback_speed:.2f}x", (ctrl_x, ctrl_y + 235), cv2.FONT_HERSHEY_PLAIN, 1.5, (255, 255, 255), 2)

            # --- Hand Tracking ---
            img = detector.findHands(img)
            
            hands_data = [] 
            
            if detector.latest_result and detector.latest_result.hand_landmarks:
                for i, hand_landmarks in enumerate(detector.latest_result.hand_landmarks):
                    h, w, c = img.shape
                    
                    x1 = int(hand_landmarks[8].x * w)
                    y1 = int(hand_landmarks[8].y * h)
                    x2 = int(hand_landmarks[4].x * w)
                    y2 = int(hand_landmarks[4].y * h)
                    
                    length = math.hypot(x2 - x1, y2 - y1)
                    is_pinching = length < 50
                    
                    side = "EFFECT" if x1 < wCam // 2 else "INSTRUMENT"
                    hands_data.append({'side': side, 'tip': (x1, y1), 'pinch': is_pinching})
                    
                    color = (0, 255, 255) if side == "EFFECT" else (255, 0, 255)
                    if is_pinching: color = (0, 255, 0)
                    cv2.circle(img, (x1, y1), 10, color, cv2.FILLED)

            # --- Interaction Logic ---
            distortion_active = False
            piano_note_active = False
            
            for hand in hands_data:
                # 1. Effect Hand logic
                if hand['side'] == "EFFECT":
                    # Draw Slider Area (Moved down to avoid buttons)
                    # Buttons used Y up to ~400
                    slide_top = 450
                    slide_bot = hCam - 50
                    
                    cv2.rectangle(img, (20, slide_top), (60, slide_bot), (100, 100, 100), 2)
                    cv2.putText(img, "DIST", (20, slide_top - 10), cv2.FONT_HERSHEY_PLAIN, 1, (255, 255, 255), 1)
                    
                    y_val = hand['tip'][1]
                    
                    if slide_top <= y_val <= slide_bot:
                        norm = 1.0 - ((y_val - slide_top) / (slide_bot - slide_top))
                        distortion_active = True
                        synth.set_drive(norm)
                        
                        level_h = int((slide_bot - slide_top) * norm)
                        cv2.rectangle(img, (20, slide_bot - level_h), (60, slide_bot), (0, 0, 255), cv2.FILLED)
                        
                    # Check Sequencer Buttons (Left Side)
                    for btn in seq_buttons:
                         clicked = btn.update_state(hand['tip'], hand['pinch'])
                         if clicked and not btn.is_active:
                             if btn.label == "REC" or btn.label == "STOP":
                                 if sequencer.state == 'RECORDING':
                                     sequencer.stop_recording()
                                     btn_rec.label = "REC"
                                     btn_rec.base_color = (50, 50, 200)
                                 else:
                                     sequencer.start_recording()
                                     btn_rec.label = "STOP"
                                     btn_rec.base_color = (0, 0, 255)
                             
                             elif btn.label == "CLEAR":
                                 sequencer.clear()
                                 btn_rec.label = "REC"
                                 btn_rec.base_color = (50, 50, 200)

                             elif btn.label == "+":
                                 sequencer.change_speed(0.1)
                             elif btn.label == "-":
                                 sequencer.change_speed(-0.1)
                                 
                             elif btn.label == "SAVE":
                                 sequencer.save()
                                 btn.label = "SAVED" # Feedback
                             elif btn.label == "LOAD":
                                 sequencer.load()
                                 btn.label = "LOADED"
                             
                             btn.is_active = True
                             
                             # Reset Label timer logic could be added, but simple enough
                         elif not clicked:
                             btn.is_active = False
                             if btn.label == "SAVED": btn.label = "SAVE"
                             if btn.label == "LOADED": btn.label = "LOAD"


                # 2. Instrument Hand logic
                elif hand['side'] == "INSTRUMENT":
                    if btn_mode.update_state(hand['tip'], hand['pinch']):
                         if not btn_mode.is_active: 
                             current_mode = "PIANO" if current_mode == "DRUMS" else "DRUMS"
                             btn_mode.label = current_mode
                             btn_mode.is_active = True
                    elif not btn_mode.check_hover(hand['tip']):
                         btn_mode.is_active = False
                    
                    active_list = drum_buttons if current_mode == "DRUMS" else piano_buttons
                    
                    for btn in active_list:
                        clicked = btn.update_state(hand['tip'], hand['pinch'])
                        
                        if current_mode == "DRUMS":
                            if clicked and not btn.is_active:
                                synth.trigger(btn.label)
                                sequencer.add_event(btn.label)
                                viz.trigger_beat(intensity=1.0)
                                btn.is_active = True
                            elif not clicked:
                                btn.is_active = False
                                
                        elif current_mode == "PIANO":
                             if clicked:
                                 freq = notes[btn.label]
                                 synth.trigger_note(freq)
                                 piano_note_active = True
                                 if not btn.is_active: 
                                     viz.trigger_beat(intensity=0.3)
                                 btn.is_active = True
                             else:
                                 btn.is_active = False

            if current_mode == "PIANO" and not piano_note_active:
                synth.release_note()
            
            if not distortion_active:
                synth.set_drive(0.0)

            # Drawing
            btn_mode.draw(img)
            for btn in seq_buttons:
                btn.draw(img)
            
            target_list = drum_buttons if current_mode == "DRUMS" else piano_buttons
            for btn in target_list:
                btn.draw(img)

            cTime = time.time()
            fps = 1 / (cTime - pTime) if (cTime - pTime) > 0 else 0
            pTime = cTime
            cv2.putText(img, f'FPS: {int(fps)}', (10, 20), cv2.FONT_HERSHEY_PLAIN, 1, (255, 0, 0), 1)

            cv2.imshow("HandNote - Pro", img)
            
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                break

    except Exception as e:
        print(f"Error: {e}")
    finally:
        print("Cleaning up...")
        synth.stop()
        synth.close()
        cap.release()
        cv2.destroyAllWindows()

if __name__ == "__main__":
    main()
