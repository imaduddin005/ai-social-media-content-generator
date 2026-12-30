"""Streamlit dashboard for the AI Social Media Content Generator."""

import os

import streamlit as st
from dotenv import load_dotenv

from content_engine import (
    DAYS, LANGUAGES, PLATFORMS, TONES, GenerationError, format_content, generate,
)
from database import ContentStore

load_dotenv()
st.set_page_config(page_title="AI Social Media Content Generator", page_icon="✦", layout="wide")

st.markdown("""
<style>
  .block-container {max-width: 1180px; padding-top: 2rem; padding-bottom: 3rem;}
  [data-testid="stSidebar"] {border-right: 1px solid rgba(128,128,128,.2);}
  .studio-hero {padding: 1.7rem 2rem; border-radius: 20px; margin-bottom: 1.3rem;
    background: linear-gradient(120deg, #182647, #493480 70%, #7153a7); color: white;}
  .studio-hero h1 {font-size: clamp(1.8rem, 4vw, 3rem); margin: .25rem 0; line-height: 1.15;}
  .studio-hero p {color: #e6e1f6; margin: .5rem 0 0; font-size: 1rem;}
  .studio-kicker {font-size: .76rem; font-weight: 700; letter-spacing: .15em; color: #d5c6ff;}
  [data-testid="stMetric"] {border: 1px solid rgba(128,128,128,.25); border-radius: 14px; padding: 1rem;}
  .stButton button, .stDownloadButton button {border-radius: 10px;}
</style>
""", unsafe_allow_html=True)

PAGES = ["Dashboard", "Content Generator", "Post Ideas", "Hashtag Generator", "Content Calendar", "Saved Content"]
KINDS = {"Content Generator": "caption", "Post Ideas": "ideas",
         "Hashtag Generator": "hashtags", "Content Calendar": "calendar"}
LABELS = {"caption": "Caption", "ideas": "Post ideas", "hashtags": "Hashtags", "calendar": "Calendar"}


def setting(name):
    key = os.getenv(name, "").strip()
    if key:
        return key
    try:
        return str(st.secrets.get(name, "")).strip()
    except Exception:
        # A local installation may not have a Streamlit secrets file.
        return ""


def ai_configuration():
    groq_key = setting("GROQ_API_KEY")
    if groq_key:
        return groq_key, "Groq", setting("GROQ_MODEL") or "openai/gpt-oss-20b"
    return setting("OPENAI_API_KEY"), "OpenAI", setting("OPENAI_MODEL") or "gpt-4o-mini"


def go_to(page):
    st.session_state["page"] = page


def hero(kicker, title, description):
    st.markdown(f'<div class="studio-hero"><div class="studio-kicker">{kicker}</div>'
                f'<h1>{title}</h1><p>{description}</p></div>', unsafe_allow_html=True)


def show_result(item, store, allow_save=False):
    kind, result, item_id = item["kind"], item["payload"], item["id"]
    st.caption(f"{LABELS[kind]} · {item['mode']} · {item['created_at']}")
    if kind == "caption":
        st.subheader(result["title"])
        st.markdown("**Caption**")
        st.code(result["caption"], language=None)
        st.markdown("**Hashtags**")
        st.code(" ".join(result["hashtags"]), language=None)
        st.markdown("**Call to action**")
        st.code(result["cta"], language=None)
        st.markdown("**Alternative caption**")
        st.code(result["alternative"], language=None)
    elif kind == "hashtags":
        st.markdown("**Hashtags**")
        st.code(" ".join(result["hashtags"]), language=None)
        st.caption(result["notes"])
    elif kind == "ideas":
        for i, idea in enumerate(result["ideas"], 1):
            with st.container(border=True):
                st.markdown(f"**{i}. {idea['title'].strip()}**")
                st.caption(idea["content_type"])
                st.write(idea["description"])
    else:
        rows = sorted(result["schedule"], key=lambda row: DAYS.index(row["day"]))
        st.dataframe(rows, width="stretch", hide_index=True)
    if kind in ("caption", "hashtags"):
        st.caption("Use the copy icon on a text box to copy its contents.")
    left, right = st.columns(2)
    with left:
        if allow_save:
            if item["saved"]:
                st.success("Saved to Saved Content.")
            elif st.button("Save to Saved Content", key=f"save_{item_id}", type="primary"):
                if store.save(item_id):
                    st.rerun()
                else:
                    st.error("This item is no longer available.")
    with right:
        st.download_button("Download content", format_content(kind, result),
                           file_name=f"social-studio-{kind}-{item_id}.md", mime="text/markdown",
                           key=f"download_{item_id}")


def dashboard(store):
    hero("SOCIAL STUDIO", "AI Social Media Content Generator", "Plan, create and organize social posts for four platforms.")
    counts = store.counts()
    a, b, c = st.columns(3)
    a.metric("Generated items", counts["total"])
    b.metric("Saved items", counts["saved"])
    c.metric("Creation tools", 4)
    st.subheader("Create something")
    for row in [PAGES[1:4], PAGES[4:6]]:
        cols = st.columns(3)
        for col, page in zip(cols, row):
            with col:
                st.button(page, key=f"nav_{page}", on_click=go_to, args=(page,), width="stretch")
    st.subheader("Recent activity")
    recent = store.list(limit=5)
    if not recent:
        st.info("Your generated content will appear here.")
    for item in recent:
        with st.expander(f"{LABELS[item['kind']]} · {item['created_at']} · {item['mode']}"):
            show_result(item, store)


def generator(page, store, key, model, provider):
    kind = KINDS[page]
    descriptions = {
        "caption": "Create a platform specific caption, title, hashtags and call to action.",
        "ideas": "Generate ten ideas for your next social posts.",
        "hashtags": "Find relevant tags for a topic and platform.",
        "calendar": "Plan seven days of posts across your selected platforms.",
    }
    hero("CREATE CONTENT", page, descriptions[kind])
    with st.form(f"form_{kind}"):
        details = {}
        if kind in ("caption", "calendar"):
            a, b = st.columns(2)
            details["brand"] = a.text_input("Business or brand name", max_chars=500, placeholder="e.g. Northstar Coffee")
            details["industry"] = b.text_input("Industry or category", max_chars=500, placeholder="e.g. Coffee shop")
            details["topic"] = st.text_input("Topic or product", max_chars=500, placeholder="e.g. New seasonal blend")
            details["audience"] = st.text_input("Target audience", max_chars=500, placeholder="e.g. Local coffee lovers")
        elif kind == "ideas":
            details["industry"] = st.text_input("Business category", max_chars=500, placeholder="e.g. Fitness studio")
        else:
            details["topic"] = st.text_input("Topic", max_chars=500, placeholder="e.g. Summer skincare")
            details["industry"] = st.text_input("Industry", max_chars=500, placeholder="e.g. Beauty")
        a, b = st.columns(2)
        if kind == "calendar":
            details["platforms"] = a.multiselect("Platforms", PLATFORMS, default=["Instagram", "LinkedIn"])
        else:
            details["platform"] = a.selectbox("Platform", PLATFORMS)
        details["language"] = b.selectbox("Language", LANGUAGES)
        if kind in ("caption", "calendar"):
            details["tone"] = st.selectbox("Tone", TONES)
        submitted = st.form_submit_button("Generate", type="primary")
    if submitted:
        try:
            with st.spinner("Generating content…"):
                payload, mode = generate(kind, details, key, model, provider)
                item_id = store.add(kind, details, payload, mode)
                st.session_state[f"result_{kind}"] = item_id
        except GenerationError as exc:
            st.error(str(exc))
    item_id = st.session_state.get(f"result_{kind}")
    item = store.get(item_id) if item_id else None
    if item:
        st.subheader("Generated content")
        show_result(item, store, allow_save=True)


def saved_content(store):
    hero("CONTENT LIBRARY", "Saved Content", "Review, download or delete content saved in this workspace.")
    items = store.list(saved_only=True, limit=1000)
    if not items:
        st.info("No saved content yet. Generate an item and select Save to Saved Content.")
        return
    selected = st.selectbox("Filter by type", ["All"] + list(LABELS.values()))
    for item in items:
        if selected != "All" and LABELS[item["kind"]] != selected:
            continue
        with st.expander(f"{LABELS[item['kind']]} · {item['created_at']} · {item['mode']}"):
            show_result(item, store)
            if st.button("Delete", key=f"delete_{item['id']}"):
                store.delete(item["id"])
                st.rerun()


def main():
    key, provider, model = ai_configuration()
    with st.sidebar:
        st.title("✦ Social Studio")
        st.caption("Content workspace")
        page = st.radio("Navigation", PAGES, key="page", label_visibility="collapsed")
        st.divider()
        demo = st.checkbox("Use demo mode", value=False) if key else True
        if demo:
            st.info("Demo mode · sample content")
        else:
            st.success(f"{provider} mode · API key configured")
        key = None if demo else key
    store = ContentStore()
    if page == "Dashboard":
        dashboard(store)
    elif page == "Saved Content":
        saved_content(store)
    else:
        generator(page, store, key, model, provider)


main()
