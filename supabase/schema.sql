-- SnapClass database schema
-- Run this once in the Supabase dashboard: SQL Editor -> New query -> paste -> Run.
-- Column names match what the app reads and writes in src/database/db.py.

-- Teachers log in with a username + bcrypt-hashed password.
create table if not exists teachers (
    teacher_id  bigint generated always as identity primary key,
    username    text not null unique,
    password    text not null,          -- bcrypt hash, never plain text
    name        text not null,
    created_at  timestamptz not null default now()
);

-- Students log in with their face. Embeddings are stored as JSON arrays:
--   face_embedding  = 128 numbers from dlib
--   voice_embedding = 256 numbers from Resemblyzer (optional)
create table if not exists students (
    student_id       bigint generated always as identity primary key,
    name             text not null,
    face_embedding   jsonb,
    voice_embedding  jsonb,
    created_at       timestamptz not null default now()
);

-- A subject belongs to one teacher. subject_code is also the join code
-- students type in (or open via the share link), so it must be unique.
create table if not exists subjects (
    subject_id    bigint generated always as identity primary key,
    subject_code  text not null unique,
    name          text not null,
    section       text not null,
    teacher_id    bigint not null references teachers (teacher_id) on delete cascade,
    created_at    timestamptz not null default now()
);

-- Which students are enrolled in which subjects.
create table if not exists subject_students (
    student_id  bigint not null references students (student_id) on delete cascade,
    subject_id  bigint not null references subjects (subject_id) on delete cascade,
    enrolled_at timestamptz not null default now(),
    primary key (student_id, subject_id)
);

-- One row per student per class session. All rows from the same session
-- share the same timestamp, which is how the app counts classes held.
create table if not exists attendance_logs (
    log_id      bigint generated always as identity primary key,
    student_id  bigint not null references students (student_id) on delete cascade,
    subject_id  bigint not null references subjects (subject_id) on delete cascade,
    "timestamp" timestamp not null,
    is_present  boolean not null default false
);

create index if not exists attendance_logs_subject_idx on attendance_logs (subject_id);
create index if not exists attendance_logs_student_idx on attendance_logs (student_id);
create index if not exists subjects_teacher_idx on subjects (teacher_id);
