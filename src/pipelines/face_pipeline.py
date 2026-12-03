

import dlib
import numpy as np
import face_recognition_models
import streamlit as st

from src.database.db import get_all_students


@st.cache_resource
def load_dlib_models():
    detector = dlib.get_frontal_face_detector() 


    sp = dlib.shape_predictor(
        face_recognition_models.pose_predictor_model_location()
    )

    facerec = dlib.face_recognition_model_v1(
        face_recognition_models.face_recognition_model_location()
    )

    return detector, sp, facerec

def detect_faces(image_np):
    """Find every face in the image.

    Returns a list of (box, embedding) pairs, where box is (left, top, right, bottom)
    in pixels and embedding is the 128-number face "fingerprint".
    """
    detector, sp, facerec = load_dlib_models()
    faces = detector(image_np, 1)

    results = []
    for face in faces:
        shape = sp(image_np, face)
        face_descriptor = facerec.compute_face_descriptor(image_np, shape, 1) #128 embedding
        box = (face.left(), face.top(), face.right(), face.bottom())
        results.append((box, np.array(face_descriptor)))
    return results


def get_face_embeddings(image_np):
    return [embedding for _, embedding in detect_faces(image_np)]

def face_samples(face_embedding):
    """A student's saved face data as a 2-D array: one row of 128 numbers per photo.

    Older students have a single embedding (one photo); newer ones have a list of them.
    Both shapes are accepted.
    """
    arr = np.asarray(face_embedding, dtype=float)
    if arr.ndim == 1:
        arr = arr[None, :]
    return arr


@st.cache_resource
def get_trained_model():
    """Load every saved face sample of every student.

    Returns {'X': array of samples, 'y': array of matching student ids}, or None.
    """
    X, y = [], []

    for student in get_all_students() or []:
        embedding = student.get('face_embedding')
        if embedding:
            samples = face_samples(embedding)
            X.extend(samples)
            y.extend([int(student['student_id'])] * len(samples))

    if not X:
        return None
    return {'X': np.array(X), 'y': np.array(y)}


def train_classifier():
    """Reload the saved faces (call after a student's face photos change)."""
    st.cache_resource.clear()
    return bool(get_trained_model())


# Max distance between two face fingerprints to count as the same person.
# dlib's usual value is 0.6, but that is too loose for people who look alike
# (e.g. family members), so we are stricter:
RESEMBLANCE_THRESHOLD = 0.6   # registration: is a new photo the same person as the earlier ones?
ATTENDANCE_THRESHOLD = 0.5    # classroom photos
LOGIN_THRESHOLD = 0.45        # face login: strictest, since it opens someone's account


def best_match(encoding, model_data, threshold=ATTENDANCE_THRESHOLD):
    """Find the registered student whose closest saved photo is nearest to this face.

    Returns (student_id or None, distance or None).
    """
    if not model_data:
        return None, None

    distances = np.linalg.norm(model_data['X'] - encoding, axis=1)
    i = int(np.argmin(distances))
    distance = float(distances[i])
    if distance <= threshold:
        return int(model_data['y'][i]), distance
    return None, distance


def analyze_faces(class_image_np, threshold=ATTENDANCE_THRESHOLD):
    """Detect and identify every face in a photo.

    Returns a list of dicts, one per face:
        {'box': (left, top, right, bottom), 'student_id': int or None, 'distance': float or None}
    student_id is None when the face doesn't match any registered student closely enough.
    """
    model_data = get_trained_model()

    results = []
    for box, encoding in detect_faces(class_image_np):
        student_id, distance = best_match(encoding, model_data, threshold)
        results.append({'box': box, 'student_id': student_id, 'distance': distance})

    # One person can only appear once per photo: if two faces matched the same
    # student, keep the closer match and mark the other as unknown.
    best_for = {}
    for face in results:
        sid = face['student_id']
        if sid is None:
            continue
        if sid in best_for and best_for[sid]['distance'] <= face['distance']:
            face['student_id'] = None
        else:
            if sid in best_for:
                best_for[sid]['student_id'] = None
            best_for[sid] = face

    return results


def predict_attendance(class_image_np, threshold=LOGIN_THRESHOLD):
    """Used for face login: which registered student (if any) is in this photo."""
    faces = analyze_faces(class_image_np, threshold)

    model_data = get_trained_model()
    all_students = sorted(set(model_data['y'].tolist())) if model_data else []

    detected_student = {f['student_id']: True for f in faces if f['student_id'] is not None}
    return detected_student, all_students, len(faces)
