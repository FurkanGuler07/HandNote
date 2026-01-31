import cv2

class Button:
    def __init__(self, pos, size, label, color=(200, 200, 200), hover_color=(0, 255, 0), click_color=(0, 0, 255)):
        self.pos = pos # (x, y)
        self.size = size # (w, h)
        self.label = label
        self.base_color = color
        self.hover_color = hover_color
        self.click_color = click_color
        
        self.current_color = self.base_color
        self.is_active = False # Tracks if currently clicked/active

    def draw(self, img):
        x, y = self.pos
        w, h = self.size
        
        # Draw Background
        cv2.rectangle(img, self.pos, (x + w, y + h), self.current_color, cv2.FILLED)
        
        # Draw Border
        cv2.rectangle(img, self.pos, (x + w, y + h), (50, 50, 50), 3)
        
        # Draw Text (Centered)
        font = cv2.FONT_HERSHEY_PLAIN
        scale = 2
        thickness = 2
        text_size = cv2.getTextSize(self.label, font, scale, thickness)[0]
        text_x = x + (w - text_size[0]) // 2
        text_y = y + (h + text_size[1]) // 2
        
        cv2.putText(img, self.label, (text_x, text_y), font, scale, (255, 255, 255), thickness)

    def check_hover(self, hand_pos):
        """
        hand_pos: (x, y) tuple of the hand cursor (e.g. index finger tip)
        """
        x, y = self.pos
        w, h = self.size
        hx, hy = hand_pos
        
        if x < hx < x + w and y < hy < y + h:
            return True
        return False

    def update_state(self, hand_pos, is_pinching):
        """
        Updates button visual state based on hover and interaction.
        Returns True if the button was 'clicked' (triggered) in this frame.
        """
        if self.check_hover(hand_pos):
            if is_pinching:
                self.current_color = self.click_color
                return True # Trigger!
            else:
                self.current_color = self.hover_color
                return False
        else:
            self.current_color = self.base_color
            return False
