import cv2
import numpy as np
import random

class Visualizer:
    def __init__(self):
        self.pulse_radius = 0
        self.shake_frames = 0
        self.shake_intensity = 0
        self.flash_alpha = 0.0

    def trigger_beat(self, intensity=1.0):
        """Triggers visual effects."""
        # Pulse
        self.pulse_radius = 50 
        
        # Shake (Only for high intensity)
        if intensity > 0.8:
            self.shake_frames = 5
            self.shake_intensity = int(10 * intensity)
            
        # Flash
        self.flash_alpha = 0.3 * intensity

    def update(self, img):
        """Applies effects to the image and returns modified image."""
        h, w, c = img.shape
        
        # 1. Screen Shake
        if self.shake_frames > 0:
            dx = random.randint(-self.shake_intensity, self.shake_intensity)
            dy = random.randint(-self.shake_intensity, self.shake_intensity)
            
            # Create affine matrix for translation
            M = np.float32([[1, 0, dx], [0, 1, dy]])
            img = cv2.warpAffine(img, M, (w, h))
            self.shake_frames -= 1

        # 2. Pulse Effect (Circle in center)
        if self.pulse_radius > 0:
            # Draw circle
            center = (w // 2, h // 2)
            # Alpha blend circle
            overlay = img.copy()
            cv2.circle(overlay, center, int(self.pulse_radius), (255, 255, 255), 4)
            
            # Expand radius and fade
            self.pulse_radius += 10
            if self.pulse_radius > w // 2: # Too big
                self.pulse_radius = 0
            
            # Simple blending is expensive in python loop, let's just draw
            cv2.circle(img, center, int(self.pulse_radius), (100, 255, 255), 5)

        # 3. Flash (Brightness boost)
        if self.flash_alpha > 0.01:
            # Add white overlay
            white = np.ones_like(img, dtype=np.uint8) * 255
            img = cv2.addWeighted(img, 1.0, white, self.flash_alpha, 0)
            self.flash_alpha *= 0.8 # Decay

        return img
