from abc import ABC, abstractmethod

class BaseExercise(ABC):
    """
    Lớp cơ sở trừu tượng (Abstract Base Class) cho tất cả các bài tập thể dục.
    Mỗi bài tập mới chỉ cần kế thừa lớp này và cài đặt phương thức `update`.
    """
    def __init__(self, name):
        self.name = name
        self.counter = 0
        self.stage = "UP"
        self.feedback = "SAN SANG"
        self.feedback_status = "good"  # "good", "warning", "info"
        self.progress_pct = 0
        self.bar_y = 360
        self.current_angle = None
        self.focus_joint = None

    @abstractmethod
    def update(self, body_data, frame, dt):
        """
        Nhận body_data (chứa các khớp đã trích xuất), frame ảnh (có thể None trên Web), và dt.
        Cập nhật: self.counter, self.stage, self.feedback, self.feedback_status, self.progress_pct, self.bar_y.
        """
        pass

    def reset(self):
        """Đặt lại trạng thái và bộ đếm của bài tập"""
        self.counter = 0
        self.stage = "UP"
        self.feedback = "SAN SANG"
        self.feedback_status = "good"
        self.progress_pct = 0
        self.bar_y = 360
        self.current_angle = None
