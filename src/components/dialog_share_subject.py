import streamlit as st

import segno
import io
from urllib.parse import urlencode, urlsplit


def get_app_url():
    """The address students should open, e.g. https://my-snapclass.streamlit.app

    Uses APP_URL from .streamlit/secrets.toml if set; otherwise the address
    this page is currently being served from (so it works locally and once deployed).
    """
    override = st.secrets.get("APP_URL") if "APP_URL" in st.secrets else None
    if override:
        return override.rstrip('/')

    parts = urlsplit(st.context.url)
    return f"{parts.scheme}://{parts.netloc}"


def make_join_url(subject_code):
    # urlencode turns spaces and other special characters into a link-safe form (e.g. "AI 101" -> "AI+101")
    return f"{get_app_url()}/?{urlencode({'join-code': subject_code})}"


@st.dialog("Share Class Link")
def share_subject_dialog(subject_name, subject_code):
    join_url = make_join_url(subject_code)

    st.header("Scan to Join")

    qr = segno.make(join_url)

    out = io.BytesIO()

    qr.save(out, kind='png', scale=10, border=1)

    col1, col2 = st.columns(2)

    with col1:
        st.markdown('### Copy Link')
        st.code(join_url, language="text")
        st.code(subject_code, language="text")
        st.info('Copy this link to share on Whatsapp or Email')

    with col2:
        st.markdown('### Scan to Join')
        st.image(out.getvalue(), caption='QRCODE for class joining')

    host = urlsplit(join_url).hostname
    if host in ('localhost', '127.0.0.1'):
        st.warning(
            "This link only works on this computer, because the app is running locally. "
            "Once the app is deployed online, the link and QR code will use the public address automatically."
        )
