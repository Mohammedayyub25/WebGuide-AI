"""
Streamlit Application for WebGuide AI
Modern UI for indexing websites and chatting with content
"""

import streamlit as st
import os
import time

from src.web_crawler import WebCrawler
from src.text_processor import TextProcessor
from src.vector_store import VectorStore
from src.chatbot import WebsiteChatbot


# =========================
# PAGE CONFIGURATION
# =========================
st.set_page_config(
    page_title="WebGuide AI",
    page_icon="🌐",
    layout="wide",
    initial_sidebar_state="collapsed"
)


# =========================
# CUSTOM CSS (MODERN UI)
# =========================
st.markdown("""
<style>
body {
    background-color: #0e1117;
}
.hero {
    text-align: center;
    padding: 3rem 1rem;
}
.hero h1 {
    font-size: 3rem;
    font-weight: 800;
    background: linear-gradient(90deg, #4facfe, #00f2fe);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}
.hero p {
    font-size: 1.2rem;
    color: #cfcfcf;
}
.card {
    background: #161b22;
    padding: 1.5rem;
    border-radius: 16px;
    box-shadow: 0 4px 20px rgba(0,0,0,0.4);
    margin: 1rem 0;
}
.card h3 {
    color: #4facfe;
}
.footer {
    text-align: center;
    margin-top: 3rem;
    color: #8b949e;
    font-size: 0.9rem;
}
</style>
""", unsafe_allow_html=True)


# =========================
# SESSION STATE INIT
# =========================
if "indexed" not in st.session_state:
    st.session_state.indexed = False
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
if "vector_store" not in st.session_state:
    st.session_state.vector_store = None
if "chatbot" not in st.session_state:
    st.session_state.chatbot = None
if "current_website" not in st.session_state:
    st.session_state.current_website = ""


# =========================
# INITIALIZE COMPONENTS
# =========================
def initialize_components():
    chunk_size = int(os.getenv("CHUNK_SIZE", 1000))
    chunk_overlap = int(os.getenv("CHUNK_OVERLAP", 200))
    embedding_model = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
    persist_dir = os.getenv("CHROMA_PERSIST_DIRECTORY", "./chroma_db")

    crawler = WebCrawler()
    processor = TextProcessor(chunk_size=chunk_size, chunk_overlap=chunk_overlap)
    vector_store = VectorStore(
        persist_directory=persist_dir,
        embedding_model=embedding_model
    )

    return crawler, processor, vector_store


# =========================
# WEBSITE INDEXING
# =========================
def index_website(url: str):
    with st.spinner("🔍 Crawling website..."):
        crawler, processor, vector_store = initialize_components()
        result = crawler.crawl(url)

        if not result:
            st.error("❌ Failed to crawl website.")
            return False

        st.success(f"✅ Crawled: {result['metadata']['title']}")
        st.info(f"📄 Extracted {len(result['content'])} characters")

    with st.spinner("✂️ Processing text..."):
        chunks = processor.process(result["content"], result["metadata"])
        st.success(f"✅ Created {len(chunks)} chunks")

    with st.spinner("🧠 Storing embeddings..."):
        vector_store.clear_collection()
        if not vector_store.add_documents(chunks):
            st.error("❌ Failed to store embeddings.")
            return False
        st.success("✅ Website indexed successfully!")

    chatbot = WebsiteChatbot(
        vector_store=vector_store,
        model_name="llama3",
        temperature=0.1
    )

    st.session_state.vector_store = vector_store
    st.session_state.chatbot = chatbot
    st.session_state.indexed = True
    st.session_state.current_website = url
    st.session_state.chat_history = []

    return True


# =========================
# CHAT INTERFACE
# =========================
def display_chat_interface():
    st.subheader("💬 Ask Questions About the Website")

    for message in st.session_state.chat_history:
        with st.chat_message(message["role"]):
            st.write(message["content"])

    question = st.chat_input("Ask something...")

    if question:
        st.session_state.chat_history.append(
            {"role": "user", "content": question}
        )

        with st.chat_message("assistant"):
            with st.spinner("🤔 Thinking..."):
                response = st.session_state.chatbot.answer_question(question)
                st.write(response["answer"])

        st.session_state.chat_history.append(
            {"role": "assistant", "content": response["answer"]}
        )

        st.rerun()


# =========================
# MAIN APP
# =========================
def main():

    # HERO SECTION
    st.markdown("""
    <div class="hero">
        <h1>WebGuide AI</h1>
        <p>Chat with any website using AI-powered search</p>
    </div>
    """, unsafe_allow_html=True)

    # SIDEBAR
    with st.sidebar:
        st.markdown("### ⚙️ System Status")
        st.success("FREE Ollama (No API Key)")
        if st.session_state.indexed:
            st.info("Website Indexed")
            st.caption(st.session_state.current_website)

    # LANDING PAGE
    if not st.session_state.indexed:
        st.markdown("### 🚀 Features")

        col1, col2, col3 = st.columns(3)

        with col1:
            st.markdown("""
            <div class="card">
                <h3>🌐 Web Crawling</h3>
                <p>Automatically fetch and understand website content.</p>
            </div>
            """, unsafe_allow_html=True)

        with col2:
            st.markdown("""
            <div class="card">
                <h3>🧠 Semantic Search</h3>
                <p>Vector embeddings for accurate AI answers.</p>
            </div>
            """, unsafe_allow_html=True)

        with col3:
            st.markdown("""
            <div class="card">
                <h3>💬 AI Chat</h3>
                <p>Ask questions in natural language.</p>
            </div>
            """, unsafe_allow_html=True)

        st.markdown("### 🔗 Enter Website URL")
        url = st.text_input("", placeholder="https://example.com")

        if st.button("✨ Index Website"):
            if url:
                if index_website(url):
                    st.balloons()
                    time.sleep(1)
                    st.rerun()
            else:
                st.warning("Please enter a valid URL")

    else:
        display_chat_interface()

    st.markdown("""
    <div class="footer">
        Built with ❤️ using Streamlit • Ollama • Vector Search
    </div>
    """, unsafe_allow_html=True)


# =========================
# ENTRY POINT
# =========================
if __name__ == "__main__":
    main()
