"""Cheap conservative hard-cut diagnostic. Not a replay or camera-motion model."""
import cv2
import numpy as np


class SceneDetector:
    """Compare global color distribution and thumbnail change together.

    A histogram alone confuses exposure changes with cuts; pixel difference
    alone confuses camera pans with cuts. Confirm a change on the next frame so
    a one-frame flash is withheld as evidence without splitting the scene.
    This can still miss same-court cuts or flag sustained flashes. Thresholds are explicit
    development heuristics, not calibrated confidence or complete segmentation.
    """
    def __init__(self):
        self.previous = None
        self.histogram = None
        self.scene_id = 0
        self.pending = None

    @staticmethod
    def compare(previous, histogram, thumbnail, current_histogram):
        distance = float(cv2.compareHist(histogram, current_histogram, cv2.HISTCMP_BHATTACHARYYA))
        change = float(np.abs(thumbnail.astype(np.float32)-previous).mean()/255)
        changed = (distance >= .60 and change >= .18) or (distance >= .25 and change >= .35)
        return changed, distance, change

    def update(self, frame):
        thumbnail = cv2.resize(frame, (64, 36), interpolation=cv2.INTER_AREA)
        hsv = cv2.cvtColor(thumbnail, cv2.COLOR_BGR2HSV)
        histogram = cv2.calcHist([hsv], [0, 1, 2], None, [8, 4, 4], [0, 180, 0, 256, 0, 256])
        cv2.normalize(histogram, histogram, norm_type=cv2.NORM_L1)
        distance = change = 0.
        boundary = False
        transition = False
        if self.pending is not None:
            # Compare against the picture BEFORE the suspected change.
            boundary, distance, change = self.compare(*self.pending, thumbnail, histogram)
            self.pending = None
        elif self.previous is not None:
            transition, distance, change = self.compare(self.previous, self.histogram, thumbnail, histogram)
            if transition:
                self.pending = (self.previous, self.histogram)
        if boundary:
            self.scene_id += 1
        self.previous, self.histogram = thumbnail, histogram
        return {"scene_id": self.scene_id, "boundary": boundary, "transition": transition,
                "histogram_distance": round(distance, 6), "pixel_change": round(change, 6)}
