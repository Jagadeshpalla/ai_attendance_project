# test_face_encodings.py
from models.face_recognizer import FaceRecognizer

recognizer = FaceRecognizer()
print(f"Loaded {len(recognizer.known_face_names)} known faces:")
for name in recognizer.known_face_names:
    print(f"  - {name}")