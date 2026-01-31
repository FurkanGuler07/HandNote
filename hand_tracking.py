import cv2
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision
import time
import math

class HandDetector:
    def __init__(self, model_path='hand_landmarker.task', maxHands=2, detectionCon=0.5):
        self.maxHands = maxHands
        self.detectionCon = detectionCon
        self.model_path = model_path
        
        # Initialize MediaPipe Tasks HandLandmarker
        base_options = python.BaseOptions(model_asset_path=self.model_path)
        options = vision.HandLandmarkerOptions(
            base_options=base_options,
            running_mode=vision.RunningMode.LIVE_STREAM,
            num_hands=self.maxHands,
            min_hand_detection_confidence=self.detectionCon,
            min_hand_presence_confidence=self.detectionCon,
            min_tracking_confidence=0.5,
            result_callback=self.process_result)
        
        try:
            self.detector = vision.HandLandmarker.create_from_options(options)
            print("HandLandmarker created successfully")
        except Exception as e:
            print(f"Failed to create HandLandmarker: {e}")
            self.detector = None

        self.latest_result = None
        self.start_time = time.time() * 1000

    def process_result(self, result: vision.HandLandmarkerResult, output_image: mp.Image, timestamp_ms: int):
        self.latest_result = result

    def findHands(self, img, draw=True):
        if self.detector is None:
            return img

        # Convert to MediaPipe Image
        imgRGB = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=imgRGB)
        
        # Calculate monotonically increasing timestamp
        current_time = int(time.time() * 1000)
        
        # Async detect
        self.detector.detect_async(mp_image, current_time)
        
        # Draw from latest result
        if self.latest_result and self.latest_result.hand_landmarks:
            for hand_landmarks in self.latest_result.hand_landmarks:
                if draw:
                    h, w, c = img.shape
                    # Helper to get coords
                    def get_coords(idx):
                        return int(hand_landmarks[idx].x * w), int(hand_landmarks[idx].y * h)

                    # Connections
                    connections = [
                        (0,1), (1,2), (2,3), (3,4),
                        (0,5), (5,6), (6,7), (7,8),
                        (5,9), (9,10), (10,11), (11,12),
                        (9,13), (13,14), (14,15), (15,16),
                        (13,17), (17,18), (18,19), (19,20),
                        (0,17)
                    ]
                    
                    for p1, p2 in connections:
                        cv2.line(img, get_coords(p1), get_coords(p2), (255, 255, 255), 2)
                        
                    for lm in hand_landmarks:
                        cx, cy = int(lm.x * w), int(lm.y * h)
                        cv2.circle(img, (cx, cy), 5, (255, 0, 255), cv2.FILLED)
        
        return img

    def findPosition(self, img, handNo=0, draw=True):
        lmList = []
        if self.latest_result and self.latest_result.hand_landmarks:
            if handNo < len(self.latest_result.hand_landmarks):
                myHand = self.latest_result.hand_landmarks[handNo]
                h, w, c = img.shape
                for id, lm in enumerate(myHand):
                    cx, cy = int(lm.x * w), int(lm.y * h)
                    lmList.append([id, cx, cy])
                    if draw:
                        cv2.circle(img, (cx, cy), 5, (255, 0, 0), cv2.FILLED)
        return lmList
    
    def findDistance(self, p1, p2, img, draw=True):
        # We need to call findPosition first to get lmList or use internal result
        # Typically findPosition is called in main, so lmList is available there.
        # But if we need this helper:
        pass # Not critical if main does it

    def getHandType(self, handNo=0):
        if self.latest_result and self.latest_result.handedness:
            if handNo < len(self.latest_result.handedness):
                # MediaPipe returns 'Left' or 'Right'.
                # Note: Because we usually mirror the image for selfie view, 
                # 'Left' detected = User's Right hand visually if not mirrored back.
                # But since we display mirrored, 'Left' label actually points to the hand on the left side of the screen?
                # Actually MP documentation says: "Left" means left hand of the person.
                # If we mirror the image *before* passing to MP, it might be confused or inconsistent.
                # In main.py we mirror *after* reading, but findHands calls cv2.cvtColor on the *original* img (passed as arg).
                # Wait, in main.py: `img = cv2.flip(img, 1); img = detector.findHands(img)`
                # So we pass the *mirrored* image to MP.
                # If I raise my Right hand, it appears on the Right side of the mirrored screen.
                # To MP (looking at mirrored image), it looks like a "Left" hand (thumb on right).
                # So MP 'Left' = User Right Hand (in mirrored view).
                return self.latest_result.handedness[handNo][0].category_name
        return None

    def close(self):
        if self.detector:
            self.detector.close()
