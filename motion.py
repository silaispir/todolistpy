"""Shared animation switch and a tiny tween helper for Pixel Pink widgets."""

from PyQt5.QtCore import QEasingCurve, QObject, QVariantAnimation, pyqtSignal


class Motion(QObject):
    changed = pyqtSignal(bool)

    def __init__(self):
        super().__init__()
        self.enabled = True

    def set_enabled(self, enabled):
        enabled = bool(enabled)
        if enabled != self.enabled:
            self.enabled = enabled
            self.changed.emit(enabled)


MOTION = Motion()


class Tweener:
    """One reusable animation per key; a new run on a key replaces the old one."""

    def __init__(self, owner):
        self.owner = owner
        self.runs = {}

    def run(self, key, start, end, duration, on_value, easing=QEasingCurve.OutCubic, on_done=None, delay=0):
        run = self.runs.get(key)
        if run is None:
            animation = QVariantAnimation(self.owner)
            animation.setStartValue(0.0)
            animation.setEndValue(1.0)
            run = self.runs[key] = {"animation": animation}
            animation.valueChanged.connect(lambda value, run=run: self._step(run, value))
            animation.finished.connect(lambda run=run: self._finish(run))
        animation = run["animation"]
        animation.stop()
        run.update(start=float(start), end=float(end), on_value=on_value, on_done=on_done,
                   curve=QEasingCurve(easing), delay=delay, duration=duration, done=False)
        if not MOTION.enabled or duration <= 0:
            on_value(float(end))
            self._finish(run)
            return
        on_value(float(start))
        animation.setDuration(delay + duration)
        animation.start()

    def _step(self, run, value):
        total = run["delay"] + run["duration"]
        progress = max(0.0, min(1.0, (value * total - run["delay"]) / run["duration"]))
        eased = run["curve"].valueForProgress(progress)
        run["on_value"](run["start"] + (run["end"] - run["start"]) * eased)

    def _finish(self, run):
        if run["done"]:
            return
        run["done"] = True
        run["on_value"](run["end"])
        if run["on_done"]:
            run["on_done"]()

    def running(self, key):
        run = self.runs.get(key)
        return bool(run) and not run["done"]
