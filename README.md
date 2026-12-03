# SnapClass: AI Attendance

SnapClass takes classroom attendance from **a photo of the class** or **a voice recording**. A teacher uploads a picture or records students saying "I am present." The app works out who is there and saves the result.

Built with Streamlit, dlib face recognition, Resemblyzer voice recognition, and Supabase.

## Features

**For teachers**
- Register and log in with a username and password (passwords are bcrypt-hashed)
- Create subjects, each with its own join code
- Share a subject as a link or QR code so students can join in one tap
- **Face attendance:** upload one or more classroom photos, and every enrolled student whose face is found is marked present
- **Voice attendance:** record students saying a short phrase, and each voice is matched to a registered student
- Review the result before saving, and browse past attendance by session

**For students**
- Log in by looking at the camera, with no password
- First-time students register with their name, a face photo and an optional voice sample
- Enroll in subjects by code or link, and see how many classes they attended

## How it works

| Step | Face | Voice |
|---|---|---|
| Turn input into numbers | dlib finds each face and produces a 128-number "embedding" | Resemblyzer turns each spoken segment into a 256-number embedding |
| Match | A linear SVM picks the most likely student, then a distance check (≤ 0.6) rejects strangers | Cosine similarity against enrolled students, with a threshold of 0.65 |
| Result | Present if matched in any photo | Present if their voice is matched in the recording |

Embeddings are stored in Supabase, so no raw photos or audio are kept.

## Project structure

```
app.py                     # entry point: picks home / teacher / student screen
src/
  screens/                 # full pages (home, teacher, student)
  components/              # dialogs, header, footer, subject cards
  pipelines/
    face_pipeline.py       # face detection, embeddings, classifier
    voice_pipeline.py      # voice embeddings, speaker matching
  database/
    config.py              # Supabase client
    db.py                  # all database queries
  ui/                      # shared styling
supabase/schema.sql        # creates the database tables
```

## Setup

### 1. Create the database
1. Create a free project at [supabase.com](https://supabase.com).
2. Open **SQL Editor**, paste the contents of [`supabase/schema.sql`](supabase/schema.sql) and click **Run**.

### 2. Add your keys
```bash
cp .streamlit/secrets.toml.example .streamlit/secrets.toml
```
Fill in `SUPABASE_URL` and `SUPABASE_KEY` from **Project Settings → API** in Supabase.

### 3. Install and run
Use **Python 3.12** (the code needs 3.12+, and `dlib-bin` has ready-made installers for it).

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

The app opens at http://localhost:8501.

> **Share links & QR codes** automatically use the address the app is opened from. To force a specific address, set `APP_URL` in `.streamlit/secrets.toml`.

## Tests

```bash
./.venv/bin/python -m pip install pytest
./.venv/bin/python -m pytest tests
```

## Limitations

- **Face login can be fooled by a photo.** There is no check that a live person is in front of the camera, so this is a learning project and not suitable for high-stakes use.
- Accuracy drops with poor lighting, side-on faces, or very small faces in wide classroom shots.
- Voice attendance works best when students speak one at a time in a quiet room.
