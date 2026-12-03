"""Attendance calculations: per-student percentages and the class register.

Pure pandas functions with no Streamlit or database calls, so they are easy to test.
"""
import pandas as pd

# Students below this attendance percentage get a warning
LOW_ATTENDANCE_THRESHOLD = 75


def logs_to_df(logs):
    """attendance_logs rows (with students(name) joined) -> DataFrame.

    Columns: student_id, name, timestamp (datetime), is_present (bool)
    """
    rows = [{
        'student_id': int(r['student_id']),
        'name': ((r.get('students') or {}).get('name') or f"Student {r['student_id']}").strip(),
        'timestamp': pd.to_datetime(r['timestamp']),
        'is_present': bool(r.get('is_present')),
    } for r in logs]
    return pd.DataFrame(rows, columns=['student_id', 'name', 'timestamp', 'is_present'])


def percent(attended, classes):
    return round(100 * attended / classes, 1) if classes else None


def status_for(pct):
    if pct is None:
        return 'No classes yet'
    if pct < LOW_ATTENDANCE_THRESHOLD:
        return f'⚠️ Below {LOW_ATTENDANCE_THRESHOLD}%'
    return '✅ OK'


def student_summary(logs_df, enrolled):
    """One row per student: classes attended, classes held, percentage and status.

    enrolled: {student_id: name} for students currently enrolled. They are listed even
    with no classes yet. Students who have attendance but have since left are listed too.
    A student's "classes" only counts sessions recorded for them, so someone who joined
    late is not penalised for classes before they enrolled.
    """
    names = {int(k): v.strip() for k, v in enrolled.items()}
    enrolled_ids = set(names)
    if not logs_df.empty:
        for sid, name in logs_df[['student_id', 'name']].drop_duplicates('student_id').itertuples(index=False):
            names.setdefault(int(sid), name)

    rows = []
    for sid, name in names.items():
        mine = logs_df[logs_df['student_id'] == sid] if not logs_df.empty else logs_df
        classes = len(mine)
        attended = int(mine['is_present'].sum()) if classes else 0
        pct = percent(attended, classes)
        rows.append({
            'Name': name,
            'Attended': attended,
            'Classes': classes,
            'Attendance %': pct,
            'Status': status_for(pct) + ('' if sid in enrolled_ids else ' (no longer enrolled)'),
        })

    df = pd.DataFrame(rows, columns=['Name', 'Attended', 'Classes', 'Attendance %', 'Status'])
    # Lowest attendance first, so students who need attention are at the top
    return df.sort_values(['Attendance %', 'Name'], na_position='last').reset_index(drop=True)


def session_labels(timestamps):
    """Readable, unique column labels for class sessions, oldest first."""
    labels, seen = {}, {}
    for ts in sorted(set(timestamps)):
        label = ts.strftime('%d %b %Y, %I:%M %p')
        seen[label] = seen.get(label, 0) + 1
        labels[ts] = label if seen[label] == 1 else f'{label} ({seen[label]})'
    return labels


def register(logs_df):
    """Class register: one row per student, one column per session, P / A in each cell.

    '-' means the student had no record for that session (e.g. not yet enrolled).
    """
    if logs_df.empty:
        return pd.DataFrame()
    labels = session_labels(logs_df['timestamp'])
    df = logs_df.assign(
        Session=logs_df['timestamp'].map(labels),
        Mark=logs_df['is_present'].map({True: 'P', False: 'A'}),
    )
    table = df.pivot_table(index='name', columns='Session', values='Mark', aggfunc='first')
    table = table[[labels[ts] for ts in sorted(labels)]].fillna('-')
    table.index.name = 'Name'
    table.columns.name = None
    return table.reset_index()


def sessions_summary(logs_df):
    """One row per class session: when it was, and how many were present."""
    if logs_df.empty:
        return pd.DataFrame(columns=['Session', 'Present', 'Total', 'Attendance %'])
    labels = session_labels(logs_df['timestamp'])
    grouped = logs_df.groupby('timestamp')['is_present'].agg(Present='sum', Total='count').reset_index()
    grouped = grouped.sort_values('timestamp', ascending=False)
    grouped['Session'] = grouped['timestamp'].map(labels)
    grouped['Present'] = grouped['Present'].astype(int)
    grouped['Attendance %'] = [percent(p, t) for p, t in zip(grouped['Present'], grouped['Total'])]
    return grouped[['Session', 'Present', 'Total', 'Attendance %']].reset_index(drop=True)


def to_csv_bytes(df):
    # utf-8-sig so Excel shows names with accents / emoji correctly
    return df.to_csv(index=False).encode('utf-8-sig')
