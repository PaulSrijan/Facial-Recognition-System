import cv2
import dlib
import numpy as np
from scipy.spatial import distance as dist
import os

class LivenessDetector:
    """Detects liveness through blink detection"""
    
    # Eye Aspect Ratio threshold for blink detection
    EAR_THRESHOLD = 0.25
    CONSECUTIVE_FRAMES = 2  # Frames below threshold to count as blink
    
    def __init__(self):
        """Initialize face and landmark detectors"""
        self.detector = dlib.get_frontal_face_detector()
        
        # Download shape predictor if not exists
        predictor_path = "shape_predictor_68_face_landmarks.dat"
        if not os.path.exists(predictor_path):
            print("⚠️ Landmark predictor not found. Liveness detection disabled.")
            print("Download from: http://dlib.net/files/shape_predictor_68_face_landmarks.dat.bz2")
            self.predictor = None
        else:
            self.predictor = dlib.shape_predictor(predictor_path)
        
        # Eye landmark indices
        self.LEFT_EYE_START = 42
        self.LEFT_EYE_END = 48
        self.RIGHT_EYE_START = 36
        self.RIGHT_EYE_END = 42
        
        # Tracking variables
        self.blink_counter = 0
        self.frame_counter = 0
        self.total_blinks = 0
        self.is_live = False
        self.blinks_required = 2  # Number of blinks needed for verification
        
    def calculate_ear(self, eye):
        """Calculate Eye Aspect Ratio"""
        # Vertical distances
        A = dist.euclidean(eye[1], eye[5])
        B = dist.euclidean(eye[2], eye[4])
        
        # Horizontal distance
        C = dist.euclidean(eye[0], eye[3])
        
        # EAR formula
        ear = (A + B) / (2.0 * C)
        return ear
    
    def get_eye_landmarks(self, shape, eye_start, eye_end):
        """Extract eye landmarks from shape"""
        eye_points = []
        for i in range(eye_start, eye_end):
            eye_points.append((shape.part(i).x, shape.part(i).y))
        return np.array(eye_points)
    
    def detect_blink(self, frame):
        """
        Detect blinks in frame
        Returns: (is_blinking, ear_value, status_message)
        """
        if self.predictor is None:
            return False, 0.0, "Liveness detection unavailable"
        
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = self.detector(gray, 0)
        
        if len(faces) == 0:
            return False, 0.0, "No face detected"
        
        # Process first face
        face = faces[0]
        shape = self.predictor(gray, face)
        
        # Get eye landmarks
        left_eye = self.get_eye_landmarks(shape, self.LEFT_EYE_START, self.LEFT_EYE_END)
        right_eye = self.get_eye_landmarks(shape, self.RIGHT_EYE_START, self.RIGHT_EYE_END)
        
        # Calculate EAR for both eyes
        left_ear = self.calculate_ear(left_eye)
        right_ear = self.calculate_ear(right_eye)
        ear = (left_ear + right_ear) / 2.0
        
        # Check if eyes are closed
        if ear < self.EAR_THRESHOLD:
            self.frame_counter += 1
        else:
            # Eyes opened after being closed
            if self.frame_counter >= self.CONSECUTIVE_FRAMES:
                self.total_blinks += 1
                self.blink_counter += 1
            self.frame_counter = 0
        
        # Check if liveness verified
        if self.total_blinks >= self.blinks_required:
            self.is_live = True
            status = f"✓ Live Person Verified ({self.total_blinks} blinks)"
        else:
            status = f"👁️ Please blink {self.blinks_required - self.total_blinks} more time(s)"
        
        is_blinking = self.frame_counter >= self.CONSECUTIVE_FRAMES
        
        return is_blinking, ear, status
    
    def reset(self):
        """Reset detection counters"""
        self.blink_counter = 0
        self.frame_counter = 0
        self.total_blinks = 0
        self.is_live = False
    
    def is_person_live(self):
        """Check if person has been verified as live"""
        return self.is_live
    
    def draw_eye_landmarks(self, frame, shape):
        """Draw eye landmarks on frame for visualization"""
        if self.predictor is None:
            return frame
        
        # Draw left eye
        for i in range(self.LEFT_EYE_START, self.LEFT_EYE_END):
            x = shape.part(i).x
            y = shape.part(i).y
            cv2.circle(frame, (x, y), 2, (0, 255, 0), -1)
        
        # Draw right eye
        for i in range(self.RIGHT_EYE_START, self.RIGHT_EYE_END):
            x = shape.part(i).x
            y = shape.part(i).y
            cv2.circle(frame, (x, y), 2, (0, 255, 0), -1)
        
        return frame
