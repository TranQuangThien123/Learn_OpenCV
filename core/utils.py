import numpy as np

def calculate_angle(a, b, c):
    """
    Tính góc 2D (tính theo độ, 0 - 180) giữa 3 điểm a, b, c với b là đỉnh góc.
    """
    a = np.array(a)
    b = np.array(b)
    c = np.array(c)
    
    radians = np.arctan2(c[1] - b[1], c[0] - b[0]) - np.arctan2(a[1] - b[1], a[0] - b[0])
    angle = np.abs(radians * 180.0 / np.pi)
    
    if angle > 180.0:
        angle = 360.0 - angle
        
    return int(angle)

class AngleSmoother:
    """
    Bộ lọc khử rung (Exponential Moving Average) giúp số đo góc mượt mà, không bị nhảy giật.
    """
    def __init__(self, alpha=0.3):
        self.alpha = alpha
        self.smoothed_value = None

    def update(self, new_value):
        if self.smoothed_value is None:
            self.smoothed_value = float(new_value)
        else:
            self.smoothed_value = self.alpha * float(new_value) + (1.0 - self.alpha) * self.smoothed_value
        return int(round(self.smoothed_value))

    def reset(self):
        self.smoothed_value = None
