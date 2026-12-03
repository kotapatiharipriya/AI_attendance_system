from PIL import Image, ImageDraw, ImageFont

# Box colours
GREEN = (34, 197, 94)     # enrolled student, recognised
ORANGE = (249, 115, 22)   # recognised, but not enrolled in this subject
RED = (239, 68, 68)       # face found, but not recognised

MAX_SIDE = 1600  # photos are shrunk to this size first, which keeps analysis fast


def shrink(img: Image.Image) -> Image.Image:
    """Return an RGB copy no larger than MAX_SIDE pixels on its longest side."""
    img = img.convert('RGB')
    scale = MAX_SIDE / max(img.size)
    if scale < 1:
        img = img.resize((round(img.width * scale), round(img.height * scale)), Image.LANCZOS)
    return img


def draw_face_boxes(img: Image.Image, faces, enrolled_names: dict) -> Image.Image:
    """Draw a labelled box around every detected face.

    faces: output of face_pipeline.analyze_faces
    enrolled_names: {student_id: name} for students enrolled in the selected subject
    """
    out = img.copy()
    draw = ImageDraw.Draw(out)

    # Scale line width and text to the photo size so labels stay readable
    line = max(2, round(max(out.size) / 300))
    font = ImageFont.load_default(size=max(14, round(max(out.size) / 45)))

    for face in faces:
        left, top, right, bottom = face['box']
        sid = face['student_id']

        if sid is None:
            colour, label = RED, 'Unknown'
        elif sid in enrolled_names:
            colour, label = GREEN, enrolled_names[sid].strip()
        else:
            colour, label = ORANGE, 'Not in this class'

        draw.rectangle([left, top, right, bottom], outline=colour, width=line)

        # Name tag above the box (or inside it if the face is at the very top)
        text_box = draw.textbbox((0, 0), label, font=font)
        tw, th = text_box[2] - text_box[0], text_box[3] - text_box[1]
        pad = line * 2
        tag_top = top - th - 2 * pad
        if tag_top < 0:
            tag_top = top
        draw.rectangle([left, tag_top, left + tw + 2 * pad, tag_top + th + 2 * pad], fill=colour)
        draw.text((left + pad, tag_top + pad - text_box[1]), label, fill='white', font=font)

    return out
