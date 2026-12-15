import streamlit as st
from pypdf import PdfReader
from docx import Document
from google import genai
from dotenv import load_dotenv
import os
import re

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")

st.set_page_config(
    page_title="AI Resume Analyzer & Career Coach",
    page_icon="🚀",
    layout="wide"
)

if os.path.exists("style.css"):
    with open("style.css") as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

st.title("🚀 AI Resume, ATS Matcher & Career Coach")
st.write("Analyze your resume, check ATS match score, download your report, and practice with AI.")

if not api_key:
    st.error("GEMINI_API_KEY not found in .env file!")
    st.stop()

client = genai.Client(api_key=api_key)

# Initialize session state
if "messages" not in st.session_state:
    st.session_state.messages = []
if "analysis_result" not in st.session_state:
    st.session_state.analysis_result = None
if "ats_score" not in st.session_state:
    st.session_state.ats_score = None
if "profile_context" not in st.session_state:
    st.session_state.profile_context = ""

col1, col2 = st.columns(2)

with col1:
    st.header("1. Upload Your Resume")
    resume_file = st.file_uploader("Upload PDF or DOCX", type=["pdf", "docx"])

    st.header("2. Your Professional Bio")
    bio = st.text_area("Enter your existing bio")

with col2:
    st.header("3. Your Skills")
    skills = st.text_area("Enter your skills")

    st.header("4. Target Job & Job Description")
    job = st.text_input("Enter your target job (e.g., AI Web Developer)")
    jd = st.text_area("Paste Job Description (Optional - for accurate ATS Score)")

if st.button("Analyse My Profile 🚀", use_container_width=True):
    if resume_file is None:
        st.error("Please upload your resume first!")
    else:
        try:
            if resume_file.name.endswith(".pdf"):
                reader = PdfReader(resume_file)
                resume_text = ""
                for page in reader.pages:
                    resume_text += page.extract_text() or ""
            else:
                document = Document(resume_file)
                resume_text = "\n".join(
                    paragraph.text for paragraph in document.paragraphs
                )

            st.success("Resume successfully read!")

            profile_context = f"""
            Target Job: {job}
            Job Description: {jd if jd else "Not provided"}
            Existing Bio: {bio}
            Skills: {skills}
            Resume Content:
            {resume_text}
            """

            prompt = f"""
            You are an expert ATS (Applicant Tracking System) evaluator and career coach.
            Analyze the following candidate profile:
            {profile_context}

            Start your response on the very first line with:
            ATS_SCORE: <number between 0 and 100>

            Then provide:
            1. **ATS Match & Missing Keywords** (compare resume/skills against the Target Job & Job Description)
            2. **Resume Feedback & Strengths** (clear bullet points)
            3. **Polished LinkedIn Bio** (ready to copy-paste)
            """

            with st.spinner("Analyzing your profile with Gemini AI..."):
                response = client.models.generate_content(
                    model="gemini-3.1-flash-lite",
                    contents=prompt
                )

            raw_text = response.text
            match = re.search(r"ATS_SCORE:\s*(\d+)", raw_text)
            if match:
                score = min(max(int(match.group(1)), 0), 100)
                st.session_state.ats_score = score
                cleaned_text = re.sub(r"ATS_SCORE:\s*\d+\s*", "", raw_text, count=1)
            else:
                st.session_state.ats_score = None
                cleaned_text = raw_text

            st.session_state.profile_context = profile_context
            st.session_state.analysis_result = cleaned_text
            st.session_state.messages = []

        except Exception as e:
            st.error(f"Error: {e}")

# Show saved analysis + ATS Score + Download button
if st.session_state.analysis_result:
    st.divider()
    st.subheader("✨ AI Analysis & LinkedIn Bio")

    if st.session_state.ats_score is not None:
        m_col1, m_col2 = st.columns([1, 3])
        with m_col1:
            st.metric("ATS Match Score", f"{st.session_state.ats_score}/100")
        with m_col2:
            st.write("Resume-to-Role Compatibility")
            st.progress(st.session_state.ats_score / 100)

    st.markdown(st.session_state.analysis_result)

    st.download_button(
        label="📥 Download Full Report (.md)",
        data=st.session_state.analysis_result,
        file_name="AI_Resume_Analysis.md",
        mime="text/markdown"
    )

# Helper function for chatbot
def handle_chat(user_question):
    st.session_state.messages.append({"role": "user", "content": user_question})

    history_text = "\n".join(
        f"{m['role'].capitalize()}: {m['content']}"
        for m in st.session_state.messages[-8:]
    )

    chat_prompt = f"""
    You are a helpful, practical AI Career Coach and Tech Mentor.
    Answer clearly with actionable advice.

    Candidate Context:
    {st.session_state.profile_context or f"Target Job: {job}, Skills: {skills}, Bio: {bio}"}

    Recent Conversation:
    {history_text}

    Respond directly to the user's latest message.
    """

    with st.spinner("Thinking..."):
        chat_response = client.models.generate_content(
            model="gemini-3.1-flash-lite",
            contents=chat_prompt
        )
    st.session_state.messages.append({"role": "assistant", "content": chat_response.text})

# Chatbot section
st.divider()
st.subheader("💬 AI Career & Skills Doubt-Solver")
st.caption("Ask doubts, or click a quick action button below:")

q_col1, q_col2 = st.columns(2)
with q_col1:
    if st.button("🎯 Start Mock Interview", use_container_width=True):
        handle_chat("Start a mock interview for my target job. Ask me 1 technical or behavioral question at a time and wait for my answer.")
        st.rerun()
with q_col2:
    if st.button("🗺️ Give 30-Day Skill Roadmap", use_container_width=True):
        handle_chat("Create a practical 30-day learning roadmap based on my current skills and target job.")
        st.rerun()

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

if user_question := st.chat_input("Ask your doubt about jobs, skills, or your resume..."):
    handle_chat(user_question)
    st.rerun()
