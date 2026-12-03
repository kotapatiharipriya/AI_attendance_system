import numpy as np
import streamlit as st
from PIL import Image

from src.pipelines.face_pipeline import detect_faces, RESEMBLANCE_THRESHOLD

# Instructions for each extra photo, so the samples cover different angles
POSES = [
    "Turn your head slightly to the LEFT",
    "Turn your head slightly to the RIGHT",
    "Tilt your chin slightly UP",
    "Look straight at the camera",
]


def _face_thumbnail(img: Image.Image, box):
    left, top, right, bottom = box
    margin = int((right - left) * 0.35)
    crop = img.crop((max(0, left - margin), max(0, top - margin),
                     min(img.width, right + margin), min(img.height, bottom + margin)))
    crop.thumbnail((160, 160))
    return crop


def collect_face_samples(state_key, reference, needed=2, rerun_scope='app'):
    """Guide the user through taking `needed` extra face photos, one at a time.

    reference: face samples already known to belong to this person (2-D array);
               every new photo must match them, so nobody else's face gets mixed in.
    rerun_scope: 'fragment' when used inside a dialog (keeps the dialog open), else 'app'.

    Returns the list of new embeddings collected so far (each a list of 128 floats).
    """
    samples = st.session_state.setdefault(state_key, [])

    if samples:
        cols = st.columns(max(needed, 1))
        for i, s in enumerate(samples):
            with cols[i % len(cols)]:
                st.image(s['thumb'], caption=f'Extra photo {i+1} ✅')

    if len(samples) >= needed:
        st.success(f'All {needed} extra photos captured!')
        if st.button('Retake extra photos', key=f'{state_key}_reset', type='tertiary'):
            st.session_state[state_key] = []
            st.rerun(scope=rerun_scope)
        return [s['embedding'] for s in samples]

    n = len(samples)
    shot = st.camera_input(
        f'Extra photo {n+1} of {needed}: {POSES[n % len(POSES)]}',
        key=f'{state_key}_cam_{n}',
    )

    if shot:
        img = Image.open(shot).convert('RGB')
        faces = detect_faces(np.array(img))

        if len(faces) == 0:
            st.warning('No face found. Move closer, face the light, and retake the photo.')
        elif len(faces) > 1:
            st.warning('More than one face found. Make sure only you are in the photo.')
        else:
            box, embedding = faces[0]
            known = np.asarray(reference, dtype=float).reshape(-1, 128)
            if samples:
                known = np.vstack([known, [s['embedding'] for s in samples]])
            distance = float(np.min(np.linalg.norm(known - embedding, axis=1)))

            if distance > RESEMBLANCE_THRESHOLD:
                st.error("This doesn't look like the same person as the other photos. Please retake it.")
            else:
                samples.append({'embedding': embedding.tolist(), 'thumb': _face_thumbnail(img, box)})
                st.rerun(scope=rerun_scope)

    return [s['embedding'] for s in samples]
