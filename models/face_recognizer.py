import cv2
import numpy as np
import face_recognition
import os
import pickle
from datetime import datetime

class FaceRecognizer:
    def __init__(self):
        self.known_face_encodings = []
        self.known_face_names = []
        self.encodings_file = "face_encodings.pkl"
        self.load_encodings()
    
    def load_known_faces(self, images_path="static/images/known_faces"):
        """Load and encode all registered faces"""
        self.known_face_encodings = []
        self.known_face_names = []
        
        for image_name in os.listdir(images_path):
            if image_name.endswith(('.jpg', '.jpeg', '.png')):
                name = os.path.splitext(image_name)[0]
                image_path = os.path.join(images_path, image_name)
                
                image = face_recognition.load_image_file(image_path)
                encodings = face_recognition.face_encodings(image)
                
                if encodings:
                    self.known_face_encodings.append(encodings[0])
                    self.known_face_names.append(name)
        
        self.save_encodings()
        return len(self.known_face_names)
    
    def save_encodings(self):
        """Save encodings to file for faster loading"""
        with open(self.encodings_file, 'wb') as f:
            pickle.dump({
                'encodings': self.known_face_encodings,
                'names': self.known_face_names
            }, f)
    
    def load_encodings(self):
        """Load saved encodings"""
        if os.path.exists(self.encodings_file):
            with open(self.encodings_file, 'rb') as f:
                data = pickle.load(f)
                self.known_face_encodings = data['encodings']
                self.known_face_names = data['names']
    
    def recognize_face(self, frame):
        """
        Recognize face in a frame
        Returns: (face_locations, recognized_names, confidences)
        """
        # Check original frame size
        height, width = frame.shape[:2]
        
        # Only resize if image is large enough
        if width > 640 or height > 480:
            # Resize for faster processing on large images
            scale_factor = 0.25
            small_frame = cv2.resize(frame, (0, 0), fx=scale_factor, fy=scale_factor)
        else:
            # Keep original size for small images (webcam captures)
            scale_factor = 1.0
            small_frame = frame.copy()
        
        rgb_small_frame = cv2.cvtColor(small_frame, cv2.COLOR_BGR2RGB)
        
        # Find faces
        face_locations = face_recognition.face_locations(rgb_small_frame)
        face_encodings = face_recognition.face_encodings(rgb_small_frame, face_locations)
        
        recognized_names = []
        confidences = []
        
        for face_encoding in face_encodings:
            # Compare with known faces
            matches = face_recognition.compare_faces(
                self.known_face_encodings, 
                face_encoding, 
                tolerance=0.6
            )
            
            name = "Unknown"
            confidence = 0.0
            
            # Calculate face distances
            face_distances = face_recognition.face_distance(
                self.known_face_encodings, 
                face_encoding
            )
            
            if len(face_distances) > 0:
                best_match_index = np.argmin(face_distances)
                confidence = 1.0 - face_distances[best_match_index]
                
                if matches[best_match_index] and confidence > 0.5:
                    name = self.known_face_names[best_match_index]
            
            recognized_names.append(name)
            confidences.append(confidence)
    
        # Scale back face locations to original frame size if needed
        if scale_factor != 1.0:
            scaled_locations = []
            for (top, right, bottom, left) in face_locations:
                scaled_locations.append((
                    int(top / scale_factor),
                    int(right / scale_factor),
                    int(bottom / scale_factor),
                    int(left / scale_factor)
                ))
            face_locations = scaled_locations
    
        return face_locations, recognized_names, confidences
    def register_new_face(self, image_path, name):
        """Register a new face"""
        image = face_recognition.load_image_file(image_path)
        encodings = face_recognition.face_encodings(image)
        
        if not encodings:
            return False, "No face detected in image"
        
        # Save image with name - COPY instead of rename to avoid Windows file lock issues
        ext = os.path.splitext(image_path)[1]
        new_path = f"static/images/known_faces/{name}{ext}"
        
        # Ensure directory exists
        os.makedirs(os.path.dirname(new_path), exist_ok=True)
        
        # Copy the file instead of renaming (fixes Windows file lock issue)
        import shutil
        shutil.copy2(image_path, new_path)
        
        # Clean up the original uploaded file
        if os.path.exists(image_path):
            os.remove(image_path)
        
        # Reload encodings
        self.load_known_faces()
        return True, "Face registered successfully"