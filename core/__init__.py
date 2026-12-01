from .utils import calculate_angle, AngleSmoother

__all__ = ["PoseDetector", "calculate_angle", "AngleSmoother"]


def __getattr__(name):
    if name == "PoseDetector":
        from .pose_detector import PoseDetector
        return PoseDetector
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

