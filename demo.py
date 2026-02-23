import streamlit as st
import speech_recognition as sr
import wikipedia
import requests
from bs4 import BeautifulSoup
from fpdf import FPDF
from googlesearch import search
import pyttsx3
import datetime
import io
from PIL import ImageGrab
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.application import MIMEApplication
import time
from collections import Counter
import re

# --------- Functions ---------

# 🎤 Voice recognition
def recognize_speech():
    recognizer = sr.Recognizer()
    with sr.Microphone() as source:
        st.info("Listening...")
        recognizer.adjust_for_ambient_noise(source)
        audio = recognizer.listen(source)
    try:
        text = recognizer.recognize_google(audio)
        st.success(f"✅ You said: **{text}**")
        return text
    except sr.UnknownValueError:
        st.error("❌ Could not understand the audio. Try again.")
    except sr.RequestError as e:
        st.error(f"❌ Speech recognition service error: {e}")
    return None

# 🔍 Wikipedia search
def get_wikipedia_info(query):
    try:
        return wikipedia.summary(query, sentences=3, auto_suggest=True, redirect=True)
    except Exception as e:
        return f"⚠ Wikipedia search failed: {e}"

# 🌐 Google fallback
def get_google_info(query):
    try:
        result_url = next(search(query, num_results=1))
        page = requests.get(result_url, timeout=10)
        soup = BeautifulSoup(page.text, "lxml")
        paragraphs = soup.find_all("p")
        content = "\n".join([p.get_text() for p in paragraphs[:5]])
        return f"🔗 Source: {result_url}\n\n{content.strip()}"
    except Exception as e:
        return f"⚠ Google search failed: {e}"

# 📄 Save to PDF
def save_to_pdf(text, query):
    filename = f"{query.replace(' ', '_')}_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", size=12)
    safe_text = text.encode("latin-1", "ignore").decode("latin-1")
    pdf.multi_cell(0, 10, safe_text)
    pdf.output(filename)
    return filename

# 🔊 Text-to-speech
def speak_text(text):
    engine = pyttsx3.init()
    engine.setProperty("rate", 160)
    engine.say(text)
    engine.runAndWait()

# 📸 Screenshot
def capture_screenshot():
    screenshot = ImageGrab.grab()
    buffer = io.BytesIO()
    screenshot.save(buffer, format="PNG")
    buffer.seek(0)
    return buffer

# 📧 Send email
def send_email(recipient, pdf_filename):
    sender_email = "your_email@gmail.com"  # Replace
    sender_password = "your_app_password"   # Replace

    msg = MIMEMultipart()
    msg["From"] = sender_email
    msg["To"] = recipient
    msg["Subject"] = "Voice Search PDF Report"
    body = MIMEText("Here’s the PDF generated from your voice search.", "plain")
    msg.attach(body)

    with open(pdf_filename, "rb") as f:
        attach = MIMEApplication(f.read(), _subtype="pdf")
        attach.add_header("Content-Disposition", "attachment", filename=pdf_filename)
        msg.attach(attach)

    try:
        server = smtplib.SMTP("smtp.gmail.com", 587)
        server.starttls()
        server.login(sender_email, sender_password)
        server.send_message(msg)
        server.quit()
        return True
    except Exception as e:
        st.error(f"Email sending failed: {e}")
        return False

# 🗝 Extract keywords
def extract_keywords(text, num=5):
    words = re.findall(r'\b\w+\b', text.lower())
    common_words = Counter(words)
    return [word for word, _ in common_words.most_common(num)]

# Save full session as PDF
def save_session_pdf():
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", size=12)
    for idx, q in enumerate(st.session_state.history, 1):
        pdf.multi_cell(0, 10, f"{idx}. {q}\n")
    filename = f"Full_Session_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
    pdf.output(filename)
    return filename

# --------- Streamlit UI ---------

st.set_page_config(page_title="🎤 Voice Search & PDF Generator", page_icon="🎧", layout="centered")
st.title("🎤 Advanced Voice Search & PDF Generator")
st.caption("Search the web or Wikipedia using your **voice** or **typed input**, then **listen, save, screenshot, or share** your results!")

# Theme toggle
theme = st.radio("🌓 Choose Theme:", ["Light", "Dark"], horizontal=True)
if theme == "Dark":
    st.markdown("""
        <style>
        body {background-color:#0E1117;color:white;}
        .stButton>button {background-color:#1f1f1f;color:white;}
        .stTextInput>div>input {background-color:#1f1f1f;color:white;}
        .stTextArea>div>textarea {background-color:#1f1f1f;color:white;}
        </style>
        """, unsafe_allow_html=True)

st.divider()

# Input
col1, col2 = st.columns(2)
query = None
with col1:
    if st.button("🎙 Use Voice"):
        query = recognize_speech()
with col2:
    typed_query = st.text_input("💬 Or type your query here:")
    if typed_query:
        query = typed_query.strip()

st.divider()

# Initialize history
if "history" not in st.session_state:
    st.session_state.history = []
if "durations" not in st.session_state:
    st.session_state.durations = []

# Perform search
if query:
    start_time = time.time()
    st.subheader(f"🔍 Searching for: `{query}`")

    with st.spinner("Fetching information..."):
        info = get_wikipedia_info(query)
        if "failed" in info or "⚠" in info:
            info = get_google_info(query)

    duration = round(time.time() - start_time, 2)
    st.session_state.durations.append(duration)
    word_count = len(info.split())
    st.session_state.history.append(query)

    # Display info
    st.text_area("📖 Extracted Information", info, height=300)
    st.write(f"🕒 Time: {duration}s | 🧾 Words: {word_count}")

    # Keywords
    keywords = extract_keywords(info)
    st.sidebar.subheader("Top Keywords")
    st.sidebar.write(", ".join(keywords))

    # Actions
    col3, col4, col5 = st.columns(3)
    with col3:
        if st.button("🔊 Read Aloud"):
            speak_text(info)
    with col4:
        if st.button("📄 Save as PDF"):
            filename = save_to_pdf(info, query)
            with open(filename, "rb") as f:
                st.download_button("⬇ Download PDF", f, file_name=filename, mime="application/pdf")
    with col5:
        if st.button("📸 Capture Screenshot"):
            image_buffer = capture_screenshot()
            st.download_button("⬇ Download Screenshot", data=image_buffer, file_name="screenshot.png", mime="image/png")

st.divider()

# Share via Email
st.subheader("📤 Share Results")
email = st.text_input("Enter email to send PDF:")
if email and st.button("✉ Send PDF via Email"):
    filename = save_to_pdf(info, query)
    if send_email(email, filename):
        st.success("📧 Email sent successfully!")

st.divider()

# Session PDF & History
if st.session_state.history:
    st.subheader("📚 Recent Searches")
    for i, q in enumerate(reversed(st.session_state.history[-5:]), start=1):
        st.markdown(f"{i}. {q}")

    if st.button("📄 Save All History as PDF"):
        filename = save_session_pdf()
        with open(filename, "rb") as f:
            st.download_button("⬇ Download Full Session PDF", f, file_name=filename, mime="application/pdf")

    if st.button("🗑 Clear History"):
        st.session_state.history = []
        st.session_state.durations = []
        st.success("✅ Search history cleared!")

# Search duration chart
if st.session_state.durations:
    st.subheader("⏱ Search Duration History (seconds)")
    st.line_chart(st.session_state.durations)

