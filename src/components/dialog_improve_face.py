import streamlit as st

from src.components.face_capture import collect_face_samples
from src.database.config import supabase
from src.database.db import update_face_embedding
from src.pipelines.face_pipeline import face_samples, train_classifier

NEW_PHOTOS = 2
MAX_SAVED_PHOTOS = 10  # keep the newest ones, so the saved face stays up to date


@st.dialog('Improve Face ID', width='large')
def improve_face_dialog(student_id):
    res = supabase.table('students').select('face_embedding').eq('student_id', student_id).execute()
    saved = face_samples(res.data[0]['face_embedding']) if res.data and res.data[0]['face_embedding'] else None

    if saved is None:
        st.error('No face data found for your profile.')
        return

    st.write(f'You have **{len(saved)}** face photo(s) saved. '
             f'Add {NEW_PHOTOS} more from different angles so the app recognises you better in group photos.')

    state_key = f'improve_face_{student_id}'
    new_faces = collect_face_samples(state_key, reference=saved, needed=NEW_PHOTOS, rerun_scope='fragment')

    if st.button('Save photos', type='primary', width='stretch', disabled=len(new_faces) < NEW_PHOTOS):
        combined = saved.tolist() + new_faces
        update_face_embedding(student_id, combined[-MAX_SAVED_PHOTOS:])
        train_classifier()
        st.session_state.pop(state_key, None)
        st.toast(f'Saved! You now have {min(len(combined), MAX_SAVED_PHOTOS)} face photos.')
        st.rerun()
