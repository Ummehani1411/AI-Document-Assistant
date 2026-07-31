import streamlit as st
import os
import io
from dotenv import load_dotenv
import google.generativeai as genai
import pypdf
import docx

# ---------------------------------------------------------
# Page Configuration & Modern Styling
# ---------------------------------------------------------
st.set_page_config(
    page_title="AI Document Assistant",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for modern styling
st.markdown("""
    <style>
    .main-header {
        font-size: 2.3rem;
        font-weight: 700;
        background: linear-gradient(90deg, #4F46E5, #9333EA);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0.2rem;
    }
    .sub-header {
        font-size: 1.05rem;
        color: #6B7280;
        margin-bottom: 1.5rem;
    }
    .doc-box {
        background-color: #F3F4F6;
        border-radius: 8px;
        padding: 12px 16px;
        border-left: 4px solid #4F46E5;
        margin-bottom: 1rem;
    }
    .status-badge {
        display: inline-block;
        padding: 4px 12px;
        border-radius: 12px;
        font-size: 0.85rem;
        font-weight: 600;
    }
    .status-ok {
        background-color: #DEF7EC;
        color: #03543F;
    }
    .status-err {
        background-color: #FDE8E8;
        color: #9B1C1C;
    }
    </style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------
# Environment & API Key Setup
# ---------------------------------------------------------
load_dotenv()
env_api_key = os.getenv("GOOGLE_API_KEY", "").strip()

# ---------------------------------------------------------
# Sidebar Settings
# ---------------------------------------------------------
with st.sidebar:
    st.header("⚙️ Configuration")
    
    api_key_input = st.text_input(
        "Google Gemini API Key",
        value=env_api_key,
        type="password",
        help="API Key is loaded from .env file by default. You can override it here."
    )
    
    api_key = api_key_input.strip() if api_key_input else ""
    
    if api_key:
        st.markdown('<span class="status-badge status-ok">✓ API Key Configured</span>', unsafe_allow_html=True)
    else:
        st.markdown('<span class="status-badge status-err">⚠️ Missing API Key</span>', unsafe_allow_html=True)
        st.warning("Please add GOOGLE_API_KEY to your .env file or enter it above.")
    
    st.divider()
    
    st.subheader("🤖 Model Selection")
    model_choice = st.selectbox(
        "Select Gemini Model",
        options=["gemini-flash-latest", "gemini-2.0-flash", "gemini-pro-latest", "gemini-1.5-flash"],
        index=0,
        help="gemini-flash-latest is recommended for fast, accurate responses."
    )
    
    st.divider()
    st.markdown("### 💡 How to use")
    st.markdown("""
    1. **Upload a document** (PDF, Word, or Text file).
    2. View document summary or preview extracted text.
    3. **Ask questions** about your document or request custom analysis.
    """)

# ---------------------------------------------------------
# Helper Functions
# ---------------------------------------------------------
def extract_text_from_pdf(file_bytes):
    """Extract text content from PDF file bytes."""
    text = ""
    try:
        reader = pypdf.PdfReader(io.BytesIO(file_bytes))
        for page in reader.pages:
            extracted = page.extract_text()
            if extracted:
                text += extracted + "\n"
    except Exception as e:
        st.error(f"Error reading PDF: {e}")
    return text.strip()

def extract_text_from_docx(file_bytes):
    """Extract text content from DOCX file bytes."""
    text = ""
    try:
        doc = docx.Document(io.BytesIO(file_bytes))
        for para in doc.paragraphs:
            if para.text:
                text += para.text + "\n"
    except Exception as e:
        st.error(f"Error reading DOCX: {e}")
    return text.strip()

def extract_text_from_txt(file_bytes):
    """Extract text content from plain text bytes."""
    try:
        return file_bytes.decode("utf-8", errors="ignore").strip()
    except Exception as e:
        st.error(f"Error reading Text file: {e}")
        return ""

def query_gemini_model(model_name, api_key_val, prompt):
    """Safely query Gemini model with error handling and fallback."""
    if not api_key_val:
        return "⚠️ Error: GOOGLE_API_KEY is not configured. Please check your sidebar or .env file."
    
    try:
        genai.configure(api_key=api_key_val)
        model = genai.GenerativeModel(model_name)
        response = model.generate_content(prompt)
        return response.text
    except Exception as primary_err:
        err_msg = str(primary_err)
        # Attempt fallback to gemini-flash-latest if preferred model hit quota/404
        if model_name != "gemini-flash-latest":
            try:
                fallback_model = genai.GenerativeModel("gemini-flash-latest")
                response = fallback_model.generate_content(prompt)
                return f"> *Note: Switched to fallback model (gemini-flash-latest) due to primary model error.*\n\n{response.text}"
            except Exception as fallback_err:
                err_msg = str(fallback_err)
        
        if "RESOURCE_EXHAUSTED" in err_msg or "429" in err_msg:
            return "⚠️ **Quota Exceeded (429)**: The API request limit was reached for this model. Please wait a few seconds and try again."
        elif "NOT_FOUND" in err_msg or "404" in err_msg:
            return "⚠️ **Model Not Found (404)**: The requested model is unavailable for your API key. Please select `gemini-flash-latest` in the sidebar."
        elif "API_KEY" in err_msg or "401" in err_msg or "403" in err_msg:
            return "⚠️ **Invalid API Key**: Please verify your Gemini API key in `.env` or the sidebar settings."
        else:
            return f"⚠️ **API Error**: {err_msg}"

# ---------------------------------------------------------
# Main UI Layout
# ---------------------------------------------------------
st.markdown('<div class="main-header">📄 AI Document Assistant</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-header">Upload documents (PDF, DOCX, TXT) and ask questions or generate summaries instantly using Gemini AI.</div>', unsafe_allow_html=True)

# Document Upload Section
uploaded_file = st.file_uploader("Upload a document", type=["pdf", "docx", "txt"])

document_text = ""
if uploaded_file is not None:
    file_bytes = uploaded_file.read()
    file_type = uploaded_file.name.split(".")[-1].lower()
    
    with st.spinner("Extracting content from document..."):
        if file_type == "pdf":
            document_text = extract_text_from_pdf(file_bytes)
        elif file_type == "docx":
            document_text = extract_text_from_docx(file_bytes)
        elif file_type == "txt":
            document_text = extract_text_from_txt(file_bytes)
    
    if document_text:
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Filename", uploaded_file.name)
        with col2:
            st.metric("File Size", f"{len(file_bytes) / 1024:.1f} KB")
        with col3:
            st.metric("Extracted Characters", f"{len(document_text):,}")
        
        with st.expander("🔍 View Extracted Document Text"):
            st.text_area("Content", document_text[:5000] + ("..." if len(document_text) > 5000 else ""), height=200, disabled=True)

st.divider()

# Tab Navigation
tab1, tab2 = st.tabs(["💬 Ask Questions", "⚡ Quick Document Tools"])

with tab1:
    st.subheader("Ask Anything")
    if document_text:
        st.info("💡 Questions will be answered based on your uploaded document.")
    else:
        st.info("ℹ️ No document uploaded. Gemini will answer general knowledge questions.")
        
    user_query = st.text_input("Enter your question:", placeholder="e.g. What are the key points in this document?")
    
    col_btn, col_space = st.columns([1, 4])
    with col_btn:
        generate_clicked = st.button("🚀 Generate Answer", use_container_width=True)
    
    if generate_clicked:
        if not user_query.strip():
            st.warning("Please enter a question first.")
        else:
            with st.spinner("Generating answer from Gemini AI..."):
                if document_text:
                    prompt = f"Context from uploaded document:\n---\n{document_text[:20000]}\n---\n\nQuestion: {user_query}\n\nPlease provide a clear, accurate response based on the document context above."
                else:
                    prompt = user_query
                
                answer = query_gemini_model(model_choice, api_key, prompt)
                st.markdown("### Answer")
                st.markdown(answer)

with tab2:
    st.subheader("Quick Document Analysis")
    if not document_text:
        st.warning("Please upload a PDF, Word, or TXT document above to use these quick tools.")
    else:
        c1, c2, c3 = st.columns(3)
        
        with c1:
            if st.button("📝 Executive Summary", use_container_width=True):
                with st.spinner("Generating Executive Summary..."):
                    prompt = f"Provide a concise executive summary of the following document:\n\n{document_text[:20000]}"
                    result = query_gemini_model(model_choice, api_key, prompt)
                    st.markdown("### Executive Summary")
                    st.markdown(result)
                    
        with c2:
            if st.button("📌 Key Bullet Points", use_container_width=True):
                with st.spinner("Extracting Key Points..."):
                    prompt = f"Extract the top key takeaways and bullet points from the following document:\n\n{document_text[:20000]}"
                    result = query_gemini_model(model_choice, api_key, prompt)
                    st.markdown("### Key Bullet Points")
                    st.markdown(result)
                    
        with c3:
            if st.button("✅ Action Items", use_container_width=True):
                with st.spinner("Extracting Action Items..."):
                    prompt = f"Identify all action items, tasks, or recommendations from the following document:\n\n{document_text[:20000]}"
                    result = query_gemini_model(model_choice, api_key, prompt)
                    st.markdown("### Action Items & Recommendations")
                    st.markdown(result)