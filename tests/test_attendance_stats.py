"""Tests for attendance percentages, the register and CSV export.

Run with:  ./.venv/bin/python -m pytest tests
"""
from src import attendance_stats as stats

T1, T2, T3, T4 = ('2026-12-01T09:00:00', '2026-12-02T09:00:00',
                  '2026-12-03T09:00:00', '2026-12-04T09:00:00')


def log(sid, name, ts, present):
    return {'student_id': sid, 'students': {'name': name}, 'timestamp': ts, 'is_present': present}


LOGS = (
    # Priya: 4/4
    [log(1, 'Priya ', t, True) for t in (T1, T2, T3, T4)]
    # Ravi: 2/4
    + [log(2, 'Ravi', T1, True), log(2, 'Ravi', T2, False), log(2, 'Ravi', T3, True), log(2, 'Ravi', T4, False)]
    # Anu joined late: only the last 2 sessions, attended both
    + [log(3, 'Anu', T3, True), log(3, 'Anu', T4, True)]
    # Kiran left after 1 session (absent)
    + [log(4, 'Kiran', T1, False)]
)
ENROLLED = {1: 'Priya ', 2: 'Ravi', 3: 'Anu', 5: 'Meera'}   # Meera: enrolled, no classes yet


def summary_by_name():
    df = stats.student_summary(stats.logs_to_df(LOGS), ENROLLED)
    return {r['Name']: r for r in df.to_dict('records')}


def test_percentages():
    s = summary_by_name()
    assert (s['Priya']['Attended'], s['Priya']['Classes'], s['Priya']['Attendance %']) == (4, 4, 100.0)
    assert s['Ravi']['Attendance %'] == 50.0
    assert s['Ravi']['Status'] == '⚠️ Below 75%'


def test_late_joiner_not_penalised():
    s = summary_by_name()
    assert (s['Anu']['Attended'], s['Anu']['Classes'], s['Anu']['Attendance %']) == (2, 2, 100.0)


def test_enrolled_with_no_classes_and_students_who_left():
    s = summary_by_name()
    assert s['Meera']['Classes'] == 0 and s['Meera']['Status'] == 'No classes yet'
    assert s['Kiran']['Status'].endswith('(no longer enrolled)')


def test_lowest_attendance_first():
    df = stats.student_summary(stats.logs_to_df(LOGS), ENROLLED)
    assert list(df['Name']) == ['Kiran', 'Ravi', 'Anu', 'Priya', 'Meera']


def test_sessions_summary():
    sessions = stats.sessions_summary(stats.logs_to_df(LOGS))
    assert len(sessions) == 4
    newest = sessions.iloc[0]   # T4: Priya, Anu present; Ravi absent
    assert (newest['Present'], newest['Total']) == (2, 3)


def test_register():
    reg = stats.register(stats.logs_to_df(LOGS)).set_index('Name')
    assert list(reg.loc['Priya']) == ['P', 'P', 'P', 'P']
    assert list(reg.loc['Ravi']) == ['P', 'A', 'P', 'A']
    assert list(reg.loc['Anu']) == ['-', '-', 'P', 'P']
    assert reg.columns[0].startswith('01 Dec 2026')   # oldest session first


def test_same_minute_sessions_get_unique_labels():
    logs = [log(1, 'Priya', '2026-12-01T09:00:05', True), log(1, 'Priya', '2026-12-01T09:00:40', False)]
    reg = stats.register(stats.logs_to_df(logs))
    assert len(set(reg.columns)) == 3   # Name + 2 distinct sessions


def test_csv_opens_in_excel():
    csv = stats.to_csv_bytes(stats.student_summary(stats.logs_to_df(LOGS), ENROLLED))
    assert csv.startswith(b'\xef\xbb\xbf')          # Excel-friendly UTF-8 marker
    assert b'Name,Attended,Classes,Attendance %,Status' in csv


def test_empty_subject():
    empty = stats.logs_to_df([])
    assert stats.register(empty).empty
    assert stats.sessions_summary(empty).empty
    assert len(stats.student_summary(empty, {1: 'Priya'})) == 1
