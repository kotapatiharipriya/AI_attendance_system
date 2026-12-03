import streamlit as st

from src.database.db import create_attendance


def show_attendance_result(df, logs, images=None, summary=None):
    """Show the AI's attendance result and let the teacher correct it before saving.

    df:   one row per enrolled student, with a boolean "Present" column (same order as logs)
    logs: rows to insert into attendance_logs
    images: optional photos with labelled face boxes
    summary: optional {'faces', 'unknown', 'not_enrolled'} counts from face analysis
    """
    if images:
        st.markdown(
            '🟩 **Recognised** &nbsp; 🟧 **Not in this class** &nbsp; 🟥 **Unknown face**'
        )
        for idx, img in enumerate(images):
            st.image(img, caption=f'Photo {idx+1}', width='stretch')

    if summary:
        parts = [f"**{summary['faces']}** face(s) found"]
        if summary['unknown']:
            parts.append(f"**{summary['unknown']}** not recognised")
        if summary['not_enrolled']:
            parts.append(f"**{summary['not_enrolled']}** not enrolled in this subject")
        st.write(' · '.join(parts))

    st.write('Review the list below. **Tick or untick "Present" to correct any mistakes** before saving.')

    edited = st.data_editor(
        df,
        hide_index=True,
        width='stretch',
        disabled=[c for c in df.columns if c != 'Present'],
        column_config={
            'Present': st.column_config.CheckboxColumn('Present', help='Tick if the student attended'),
        },
        # A fresh key per analysis, so corrections from an earlier run never carry over
        key=f"attendance_editor_{logs[0]['subject_id']}_{logs[0]['timestamp']}" if logs else 'attendance_editor',
    )

    present = int(edited['Present'].sum())
    total = len(edited)
    corrected = int((edited['Present'] != df['Present']).sum())
    note = f' ({corrected} corrected by you)' if corrected else ''
    st.markdown(f'**{present} / {total}** students will be marked present{note}.')

    col1, col2 = st.columns(2)

    with col1:
        if st.button('Discard', width='stretch'):
            st.session_state.voice_attendance_results = None
            st.session_state.attendance_images = []
            st.rerun()

    with col2:
        if st.button('Confirm & Save', width='stretch', type='primary'):
            final_logs = [
                {**log, 'is_present': bool(is_present)}
                for log, is_present in zip(logs, edited['Present'])
            ]
            try:
                create_attendance(final_logs)
                st.toast("Attendance taken")
                st.session_state.attendance_images = []
                st.session_state.voice_attendance_results = None
                st.rerun()
            except Exception as e:
                st.error('Sync failed!')



@st.dialog("Attendance Reports", width='large')
def attendance_result_dialog(df, logs, images=None, summary=None):
    show_attendance_result(df, logs, images, summary)
