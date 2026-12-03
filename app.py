
  """AI Podcast Creator Studio"""

import os
import re
from datetime import datetime

import streamlit as st
from langchain_google_genai import ChatGoogleGenerativeAI

MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

st.set_page_config(page_title="AI Podcast Creator Studio", page_icon="🎙️", layout="wide")

defaults = {"script": "", "history": [], "topic": "", "duration": "", "message": ""}
for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


def get_api_key():
    key = st.session_state.get("api_key", "").strip()
    if key:
        return key
    key = os.getenv("GOOGLE_API_KEY", "").strip()
    if key:
        return key
    try:
        return str(st.secrets.get("GOOGLE_API_KEY", "")).strip()
    except Exception:
        return ""


def ask_gemini(prompt, api_key):
    llm = ChatGoogleGenerativeAI(model=MODEL, google_api_key=api_key, temperature=0.7)
    content = llm.invoke(prompt).content
    if isinstance(content, list):
        content = "\n".join(
            part["text"] if isinstance(part, dict) and "text" in part else str(part)
            for part in content
        )
    return str(content).strip()


def save_to_history(topic, script):
    st.session_state["history"].insert(
        0,
        {
            "topic": topic or "Untitled podcast",
            "time": datetime.now().strftime("%d %b, %I:%M %p"),
            "script": script,
        },
    )
    del st.session_state["history"][10:]


def build_prompt(topic, audience, duration, tone, language, mode, host1, host2, points):
    if mode == "Two-host conversation":
        hosts = f"Two hosts: {host1} and {host2}. Label every line with the speaker's name."
    else:
        hosts = f"One host: {host1}."

    return f""" You are an experienced podcast producer. Write a complete podcast kit in Markdown. Topic: {topic} Audience: {audience} Duration: about {duration} (roughly 130 spoken words per minute) Tone: {tone} Language: {language} (for Hinglish use Roman-script Hindi mixed with English) Format: {mode} Hosts: {hosts} Points to cover: {points or "Choose the best points yourself."} Rules: - Write for speaking, not like an essay. - Do not invent quotes, statistics or sources. Add [VERIFY FACT] next to any claim that needs checking. Use exactly these sections: # 1. Title Options Give 3 titles and mark one as recommended. # 2. Hook A 15-25 second opening. # 3. Full Script Complete script with timestamps, intro, 3-5 segments, and an outro. # 4. Episode Description About 100-150 words, followed by 4-5 key takeaways. # 5. Keywords and Hashtags 5 keywords and 5-8 hashtags. # 6. Short Clip Ideas 3 ideas for short videos, each with a title, a first line and a caption. # 7. Review Checklist A short checklist to verify facts, names and tone before publishing. Return only the kit. """.strip()


def refine_script():
    script = st.session_state["script"].strip()
    request = st.session_state.get("refine_text", "").strip()
    api_key = get_api_key()

    if not script:
        st.session_state["message"] = "Generate a script first."
    elif not request:
        st.session_state["message"] = "Tell me what you want to improve."
    elif not api_key:
        st.session_state["message"] = "Enter your Gemini API key in the sidebar."
    else:
        prompt = (
            "Edit this podcast kit as per the request. Keep all sections and the same language. "
            "Do not invent facts. Return the full updated kit only.\n\n"
            f"Request: {request}\n\nKit:\n{script}"
        )
        try:
            new_script = ask_gemini(prompt, api_key)
            if new_script:
                st.session_state["script"] = new_script
                st.session_state["message"] = "Script refined successfully."
            else:
                st.session_state["message"] = "The model returned an empty response. Please try again."
        except Exception as error:
            st.session_state["message"] = f"Refine failed: {error}"


with st.sidebar:
    st.title("🎛️ Settings")
    st.text_input("Gemini API key", key="api_key", type="password")
    st.caption(f"Model: {MODEL}")
    st.divider()

    st.subheader("Recent drafts")
    history = st.session_state["history"]
    if history:
        choice = st.selectbox(
            "Pick a draft",
            range(len(history)),
            format_func=lambda i: f"{history[i]['topic'][:30]} - {history[i]['time']}",
        )
        if st.button("Load draft"):
            st.session_state["script"] = history[choice]["script"]
            st.session_state["topic"] = history[choice]["topic"]
        if st.button("Clear history"):
            st.session_state["history"] = []
            st.rerun()
    else:
        st.caption("No drafts yet.")

st.title("🎙️ AI Podcast Creator Studio")
st.write("Enter a topic and get a script, titles, description and short clip ideas in one place.")

st.subheader("1. Episode details")
with st.form("episode_form"):
    topic = st.text_input("Podcast topic *", placeholder="e.g. How students can use AI responsibly")

    col1, col2, col3 = st.columns(3)
    with col1:
        audience = st.selectbox(
            "Audience",
            ["General audience", "Students", "Beginners", "Working professionals", "Content creators"],
        )
        language = st.selectbox("Language", ["English", "Hindi", "Hinglish"])
    with col2:
        duration = st.selectbox(
            "Duration",
            ["3 minutes", "5 minutes", "8 minutes", "12 minutes", "15 minutes"],
            index=1,
        )
        tone = st.selectbox(
            "Tone",
            ["Informative", "Casual", "Funny", "Storytelling", "Motivational", "Professional"],
        )
    with col3:
        mode = st.selectbox("Format", ["Solo host", "Two-host conversation"])
        host1 = st.text_input("Host name", value="Host 1")
        host2 = st.text_input("Second host name", value="Host 2")

    points = st.text_area("Key points (optional)", height=90)
    generate = st.form_submit_button("✨ Generate Podcast Kit", type="primary")

if generate:
    api_key = get_api_key()
    if not api_key:
        st.warning("Enter your Gemini API key in the sidebar.")
    elif not topic.strip():
        st.warning("Please enter a podcast topic first.")
    elif mode == "Two-host conversation" and not (host1.strip() and host2.strip()):
        st.warning("Please enter both host names.")
    else:
        prompt = build_prompt(
            topic.strip(), audience, duration, tone, language,
            mode, host1.strip() or "Host 1", host2.strip() or "Host 2", points.strip(),
        )
        try:
            with st.spinner("Generating your script..."):
                result = ask_gemini(prompt, api_key)
            if result:
                st.session_state["script"] = result
                st.session_state["topic"] = topic.strip()
                st.session_state["duration"] = duration
                save_to_history(topic.strip(), result)
                st.session_state["message"] = "Your podcast kit is ready. You can edit it before downloading."
            else:
                st.warning("The model returned an empty response. Please try again.")
        except Exception as error:
            st.error(f"Gemini request failed: {error}")

if st.session_state["message"]:
    st.info(st.session_state["message"])

if st.session_state["script"].strip():
    st.divider()
    st.subheader("2. Edit and download")

    st.text_area("Podcast kit (editable)", key="script", height=600)

    col_a, col_b = st.columns([4, 1])
    with col_a:
        st.text_input(
            "What should be improved?",
            key="refine_text",
            placeholder="e.g. Make the hook stronger and the intro shorter",
        )
    with col_b:
        st.write("")
        st.write("")
        st.button("🪄 Refine", on_click=refine_script)

    file_name = re.sub(r"[^A-Za-z0-9_-]+", "_", st.session_state["topic"]).strip("_")[:40] or "podcast"

    col1, col2, col3 = st.columns(3)
    with col1:
        if st.button("💾 Save to history"):
            save_to_history(st.session_state["topic"], st.session_state["script"])
            st.rerun()
    with col2:
        st.download_button(
            "⬇️ Download Markdown",
            data=st.session_state["script"],
            file_name=f"{file_name}.md",
            mime="text/markdown",
        )
    with col3:
        st.download_button(
            "⬇️ Download TXT",
            data=st.session_state["script"],
            file_name=f"{file_name}.txt",
            mime="text/plain",
        )

    with st.expander("Preview"):
        st.markdown(st.session_state["script"])

st.divider()
st.caption("Built with Python, Streamlit, LangChain and Google Gemini. Always verify facts before publishing.")