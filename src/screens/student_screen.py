import streamlit as st

from src.ui.base_layout import style_background_dashboard, style_base_layout

from src.components.header import header_dashboard
from src.components.footer import footer_dashboard
from PIL import Image
import numpy as np
from src.pipelines.face_pipeline import predict_attendance, get_face_embeddings, train_classifier
from src.pipelines.voice_pipeline import get_voice_embedding
from src.database.db import get_all_students, create_student, get_student_subjects, get_student_attendance, unenroll_student_to_subject
import time

from src.components.dialog_enroll import enroll_dialog
from src.components.subject_card import subject_card
from src.components.face_capture import collect_face_samples
from src import attendance_stats
from src.components.dialog_improve_face import improve_face_dialog

EXTRA_FACE_PHOTOS = 2  # on top of the login photo, so 3 photos in total

def student_dashboard():
    student_data = st.session_state.student_data
    student_id = student_data['student_id']
    c1, c2 = st.columns(2, vertical_alignment='center', gap='xxlarge')
    with c1:
        header_dashboard()
    with c2:
        st.subheader(f"""Welcome, {student_data['name']} """)
        if st.button("Logout", type='secondary', key='loginbackbtn', shortcut="control+backspace"):
            st.session_state['is_logged_in'] = False
            del st.session_state.student_data 
            st.rerun()


    st.space()

    c1, c2 =st.columns(2)
    with c1:
        st.header('Your Enrolled Subjects')
    with c2:
        if st.button('Enroll in Subject', type='primary', width='stretch'):
            enroll_dialog()
        if st.button('Improve Face ID', type='tertiary', width='stretch', icon=':material/face:'):
            improve_face_dialog(student_id)


    st.divider()


    with st.spinner('Loading your enrolled subjects..'):
        subjects = get_student_subjects(student_id)
        logs = get_student_attendance(student_id)

    stats_map = {}

    for log in logs:
        sid = log['subject_id']

        if sid not in stats_map:
            stats_map[sid] = {"total":0, "attended": 0}

        stats_map[sid]['total'] +=1

        if log.get('is_present'):
            stats_map[sid]['attended'] += 1


    cols = st.columns(2)
    for i, sub_node in enumerate(subjects):
        sub = sub_node['subjects']
        sid = sub['subject_id']


        stats = stats_map.get(sid,{"total":0, "attended": 0} )
        def unenroll_button(sid=sid, sub=sub):
                if st.button("Unenroll from this course", key=f"unenroll_{sid}", type='tertiary', width='stretch', icon=':material/delete_forever:'):
                    unenroll_student_to_subject(student_id, sid)
                    st.toast(f'Unenrolled from {sub['name']} successfully!')
                    st.rerun()

        pct = attendance_stats.percent(stats['attended'], stats['total'])
        card_stats = [
            ('📅', 'Total', stats['total']),
            ('✅', 'Attended', stats['attended']),
            ('📈', 'Attendance', f'{pct:.0f}%' if pct is not None else '-'),
        ]
        if pct is not None and pct < attendance_stats.LOW_ATTENDANCE_THRESHOLD:
            card_stats.append(('⚠️', f'Below {attendance_stats.LOW_ATTENDANCE_THRESHOLD}%', ''))

        with cols[i % 2]:

            subject_card(
                name = sub['name'],
                code =sub['subject_code'],
                section = sub['section'],
                stats = card_stats,
                footer_callback=unenroll_button
            )
    footer_dashboard()


def student_screen():


    style_background_dashboard()
    style_base_layout()


    if "student_data" in st.session_state:
        student_dashboard()
        return
    
    c1, c2 = st.columns(2, vertical_alignment='center', gap='xxlarge')
    with c1:
        header_dashboard()
    with c2:
        if st.button("Go back to Home", type='secondary', key='loginbackbtn', shortcut="control+backspace"):
            st.session_state['login_type'] = None
            st.rerun()

    st.header('Login using FaceID', text_alignment='center')
    st.space()
    st.space()
    
    show_registration = False
    photo_source = st.camera_input("Position your face in the center")

    if photo_source:
        img = np.array(Image.open(photo_source).convert('RGB'))

        with st.spinner('AI is scanning..'):
            detected, all_ids, num_faces = predict_attendance(img)

            if num_faces == 0:
                st.warning('Face not found!')
            elif num_faces >1:
                st.warning('Multiple faces found')
            else:
                if detected:
                    student_id = list(detected.keys())[0]
                    all_students = get_all_students()
                    student = next((s for s in all_students if s['student_id']==student_id), None)

                    if student and st.session_state.get('not_me_photo') == photo_source.file_id:
                        # They said the match was wrong: let them register instead
                        st.info("OK, let's register you as a new student.")
                        show_registration = True
                    elif student:
                        # Ask before logging in, in case the face was matched to the wrong person
                        with st.container(border=True):
                            st.subheader(f"Are you {student['name'].strip()}?")
                            yes_col, no_col = st.columns(2)
                            with yes_col:
                                if st.button("Yes, that's me", type='primary', width='stretch', key='login_yes'):
                                    st.session_state.is_logged_in = True
                                    st.session_state.user_role = 'student'
                                    st.session_state.student_data = student
                                    st.toast(f'Welcome Back {student['name']}')
                                    time.sleep(1)
                                    st.rerun()
                            with no_col:
                                if st.button("No, I'm a new student", type='tertiary', width='stretch', key='login_no'):
                                    st.session_state.not_me_photo = photo_source.file_id
                                    st.rerun()
                else:
                    st.info('Face not recognized! You might be a new student!')
                    show_registration = True

    if show_registration:
        # The login photo is the first face sample. Remember its fingerprint so it isn't
        # recomputed on every rerun, and start over if a different login photo is taken.
        if st.session_state.get('reg_photo_id') != photo_source.file_id:
            st.session_state.reg_photo_id = photo_source.file_id
            st.session_state.reg_first_face = get_face_embeddings(img)[0].tolist()
            st.session_state.reg_extra_faces = []
        first_face = st.session_state.reg_first_face

        with st.container(border=True):
            st.header('Register new Profile')
            new_name = st.text_input("Enter your name", placeholder='E.g. Hamza Rizvi')

            st.subheader('Face photos')
            st.info(f'Take {EXTRA_FACE_PHOTOS} more photos from slightly different angles. '
                    'This helps the app recognise you in group photos.')
            extra_faces = collect_face_samples('reg_extra_faces', reference=[first_face], needed=EXTRA_FACE_PHOTOS)
            photos_done = len(extra_faces) >= EXTRA_FACE_PHOTOS

            st.subheader('Optional : Voice Enrollment')
            st.info("Enroll your voice for voice-only attendance")


            audio_data = None

            try:
                audio_data = st.audio_input('Record a short phrase like I am present, My name is Akash.')
            except Exception:
                st.error('Audio Data failed!')

            if not photos_done:
                st.caption(f'Take the {EXTRA_FACE_PHOTOS} extra face photos above to finish registering.')

            if st.button('Create Account', type='primary', disabled=not photos_done):
                if new_name.strip():
                    with st.spinner('Creating profile..'):
                        face_samples = [first_face] + extra_faces

                        voice_emb = None
                        if audio_data:
                            voice_emb = get_voice_embedding(audio_data.read())

                        response_data = create_student(new_name.strip(), face_embedding=face_samples, voice_embedding=voice_emb)

                        if response_data:
                            train_classifier()
                            for key in ('reg_photo_id', 'reg_first_face', 'reg_extra_faces'):
                                st.session_state.pop(key, None)
                            st.session_state.is_logged_in = True
                            st.session_state.user_role = 'student'
                            st.session_state.student_data = response_data[0]
                            st.toast(f'Profile Created! Hi {new_name.strip()}!')
                            time.sleep(1)
                            st.rerun()

                else:
                    st.warning('Please enter your name!')


        
    footer_dashboard()