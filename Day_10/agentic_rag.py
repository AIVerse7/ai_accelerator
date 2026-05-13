import streamlit as st
import os
import tempfile
import time
from pathlib import Path

# Load .env if available (optional; requires python-dotenv)
try:
    from dotenv import load_dotenv
    load_dotenv()
except Exception:
    pass

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Agentic RAG",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;700&family=Syne:wght@400;700;800&display=swap');

:root {
    --bg: #0d0f14;
    --surface: #141720;
    --surface2: #1c2030;
    --border: #2a2f45;
    --accent: #5b6af0;
    --accent2: #3ecf8e;
    --accent3: #f0a05b;
    --text: #e8eaf6;
    --muted: #6b7280;
    --danger: #f05b5b;
}

html, body, .stApp {
    background: var(--bg) !important;
    color: var(--text) !important;
    font-family: 'Syne', sans-serif;
}

/* Sidebar */
[data-testid="stSidebar"] {
    background: var(--surface) !important;
    border-right: 1px solid var(--border);
}
[data-testid="stSidebar"] * { color: var(--text) !important; }

/* Headers */
h1, h2, h3, h4 { font-family: 'Syne', sans-serif !important; color: var(--text) !important; }

/* Inputs */
.stTextInput > div > div > input,
.stTextArea > div > div > textarea {
    background: var(--surface2) !important;
    border: 1px solid var(--border) !important;
    border-radius: 8px !important;
    color: var(--text) !important;
    font-family: 'JetBrains Mono', monospace !important;
    font-size: 13px !important;
}
.stTextInput > div > div > input:focus,
.stTextArea > div > div > textarea:focus {
    border-color: var(--accent) !important;
    box-shadow: 0 0 0 2px rgba(91,106,240,0.25) !important;
}

/* Buttons */
.stButton > button {
    background: var(--accent) !important;
    color: white !important;
    border: none !important;
    border-radius: 8px !important;
    font-family: 'Syne', sans-serif !important;
    font-weight: 700 !important;
    padding: 0.5rem 1.5rem !important;
    transition: all 0.2s !important;
}
.stButton > button:hover {
    background: #4a58d4 !important;
    transform: translateY(-1px);
    box-shadow: 0 4px 16px rgba(91,106,240,0.4) !important;
}

/* File uploader */
[data-testid="stFileUploader"] {
    background: var(--surface2) !important;
    border: 1px dashed var(--border) !important;
    border-radius: 12px !important;
}

/* Expander */
.streamlit-expanderHeader {
    background: var(--surface2) !important;
    border-radius: 8px !important;
    font-family: 'JetBrains Mono', monospace !important;
    font-size: 12px !important;
}

/* Chat message containers */
.msg-user {
    background: linear-gradient(135deg, #1c2030, #1e2440);
    border: 1px solid var(--border);
    border-left: 3px solid var(--accent);
    border-radius: 12px;
    padding: 1rem 1.25rem;
    margin: 0.75rem 0;
    font-family: 'Syne', sans-serif;
}
.msg-assistant {
    background: linear-gradient(135deg, #131a1f, #152018);
    border: 1px solid var(--border);
    border-left: 3px solid var(--accent2);
    border-radius: 12px;
    padding: 1rem 1.25rem;
    margin: 0.75rem 0;
    font-family: 'Syne', sans-serif;
}
.msg-label {
    font-family: 'JetBrains Mono', monospace;
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 2px;
    text-transform: uppercase;
    margin-bottom: 0.5rem;
}
.msg-label.user { color: var(--accent); }
.msg-label.assistant { color: var(--accent2); }

/* Tool badge */
.tool-badge {
    display: inline-block;
    background: var(--surface2);
    border: 1px solid var(--border);
    border-radius: 20px;
    padding: 2px 10px;
    font-family: 'JetBrains Mono', monospace;
    font-size: 11px;
    margin: 2px 3px;
}
.tool-badge.arxiv  { border-color: #f05b5b; color: #f05b5b; }
.tool-badge.tavily { border-color: var(--accent); color: var(--accent); }
.tool-badge.wiki   { border-color: var(--accent3); color: var(--accent3); }
.tool-badge.rag    { border-color: var(--accent2); color: var(--accent2); }

/* Step trace */
.trace-box {
    background: #0a0c10;
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 0.75rem 1rem;
    font-family: 'JetBrains Mono', monospace;
    font-size: 11px;
    color: var(--muted);
    max-height: 200px;
    overflow-y: auto;
    margin-top: 0.5rem;
}
.trace-box .step { color: var(--accent2); }
.trace-box .tool { color: var(--accent3); }
.trace-box .obs  { color: var(--muted); }

/* Stats row */
.stat-card {
    background: var(--surface2);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 0.75rem 1rem;
    text-align: center;
}
.stat-val { font-size: 1.4rem; font-weight: 800; color: var(--accent2); }
.stat-lbl { font-size: 10px; color: var(--muted); letter-spacing: 1px; text-transform: uppercase; font-family: 'JetBrains Mono', monospace; }

/* Source pill */
.source-pill {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    background: var(--surface2);
    border: 1px solid var(--border);
    border-radius: 6px;
    padding: 3px 8px;
    font-size: 11px;
    font-family: 'JetBrains Mono', monospace;
    margin: 2px;
    color: var(--muted);
}

/* Hide Streamlit chrome */
#MainMenu, footer, header { visibility: hidden; }
.block-container { padding-top: 1.5rem !important; }

/* Scrollbar */
::-webkit-scrollbar { width: 4px; height: 4px; }
::-webkit-scrollbar-track { background: var(--bg); }
::-webkit-scrollbar-thumb { background: var(--border); border-radius: 2px; }

/* Select boxes */
.stSelectbox > div > div {
    background: var(--surface2) !important;
    border: 1px solid var(--border) !important;
    color: var(--text) !important;
}

/* Checkbox */
.stCheckbox label { color: var(--text) !important; }

/* Divider */
hr { border-color: var(--border) !important; }

/* Warning / info / success */
.stAlert { border-radius: 8px !important; }
</style>
""", unsafe_allow_html=True)


# ── Lazy imports with error handling ─────────────────────────────────────────
def check_deps():
    missing = []
    for pkg in ["langchain", "langgraph", "langchain_community", "langchain_openai",
                "faiss", "pypdf", "tavily", "arxiv", "wikipedia"]:
        try:
            __import__(pkg.replace("-", "_"))
        except ImportError:
            missing.append(pkg)
    return missing


# ── Session state init ────────────────────────────────────────────────────────
for key, val in {
    "messages": [],
    "vectorstore": None,
    "uploaded_filenames": [],
    "agent": None,
    "agent_key": "",
    "trace": [],
    "stats": {"queries": 0, "tools_called": 0, "docs_indexed": 0},
}.items():
    if key not in st.session_state:
        st.session_state[key] = val


# ── Build agent ───────────────────────────────────────────────────────────────
def build_agent(api_key: str, tavily_key: str, vectorstore, selected_tools: list):
    from langchain_openai import ChatOpenAI
    from langchain_community.tools import WikipediaQueryRun, ArxivQueryRun
    from langchain_community.utilities import WikipediaAPIWrapper, ArxivAPIWrapper
    from langchain_community.tools.tavily_search import TavilySearchResults
    from langchain_core.tools import tool
    from langgraph.prebuilt import create_react_agent

    os.environ["OPENROUTER_API_KEY"] = api_key
    if tavily_key:
        os.environ["TAVILY_API_KEY"] = tavily_key

    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0, streaming=False, url='')

    tools = []

    if "Wikipedia" in selected_tools:
        wiki = WikipediaQueryRun(api_wrapper=WikipediaAPIWrapper(top_k_results=3, doc_content_chars_max=2000))
        tools.append(wiki)

    if "ArXiv" in selected_tools:
        arxiv = ArxivQueryRun(api_wrapper=ArxivAPIWrapper(top_k_results=3, doc_content_chars_max=2000))
        tools.append(arxiv)

    if "Tavily" in selected_tools and tavily_key:
        tavily = TavilySearchResults(max_results=3)
        tools.append(tavily)

    if "PDF RAG" in selected_tools and vectorstore is not None:
        @tool
        def pdf_rag_search(query: str) -> str:
            """Search the uploaded PDF documents for relevant information using semantic similarity."""
            docs = vectorstore.similarity_search(query, k=4)
            if not docs:
                return "No relevant content found in uploaded documents."
            results = []
            for i, d in enumerate(docs, 1):
                src = d.metadata.get("source", "doc")
                pg  = d.metadata.get("page", "?")
                results.append(f"[Doc {i} | {Path(src).name} p.{pg}]\n{d.page_content}")
            return "\n\n---\n\n".join(results)

        tools.append(pdf_rag_search)

    system_prompt = (
        "You are an intelligent research assistant with access to multiple knowledge sources. "
        "Always choose the most appropriate tool(s) for each query:\n"
        "- Use 'pdf_rag_search' FIRST when the user asks about uploaded documents.\n"
        "- Use 'arxiv_search' for scientific papers, research, and academic topics.\n"
        "- Use 'tavily_search' for current events, news, or real-time web information.\n"
        "- Use 'wikipedia' for encyclopedic background knowledge.\n"
        "Synthesize information from multiple tools when helpful. "
        "Always cite your sources and be concise but comprehensive."
    )

    agent = create_react_agent(llm, tools, prompt=system_prompt)
    return agent


# ── Index documents ───────────────────────────────────────────────────────────
def index_documents(files, api_key: str):
    from langchain_community.document_loaders import PyPDFLoader, TextLoader
    from langchain.text_splitter import RecursiveCharacterTextSplitter
    from langchain_openai import OpenAIEmbeddings
    from langchain_community.vectorstores import FAISS

    os.environ["OPENAI_API_KEY"] = api_key
    splitter = RecursiveCharacterTextSplitter(chunk_size=800, chunk_overlap=100)
    all_docs = []

    with tempfile.TemporaryDirectory() as tmpdir:
        for f in files:
            path = os.path.join(tmpdir, f.name)
            with open(path, "wb") as fp:
                fp.write(f.getvalue())
            try:
                if f.name.lower().endswith(".pdf"):
                    loader = PyPDFLoader(path)
                else:
                    loader = TextLoader(path, encoding="utf-8")
                docs = loader.load()
                for d in docs:
                    d.metadata["source"] = f.name
                all_docs.extend(splitter.split_documents(docs))
            except Exception as e:
                st.warning(f"Could not load {f.name}: {e}")

    if not all_docs:
        return None

    embeddings = OpenAIEmbeddings(model="text-embedding-3-small")
    vs = FAISS.from_documents(all_docs, embeddings)
    return vs


# ── Run agent with trace capture ──────────────────────────────────────────────
def run_agent(agent, query: str):
    from langchain_core.messages import HumanMessage

    trace_steps = []
    tools_used  = set()

    try:
        result = agent.invoke({"messages": [HumanMessage(content=query)]})
        messages = result.get("messages", [])

        for msg in messages:
            mtype = type(msg).__name__
            if mtype == "AIMessage":
                if hasattr(msg, "tool_calls") and msg.tool_calls:
                    for tc in msg.tool_calls:
                        name = tc.get("name", "tool")
                        args = tc.get("args", {})
                        tools_used.add(name)
                        trace_steps.append({"type": "tool_call", "name": name, "args": args})
            elif mtype == "ToolMessage":
                content = str(msg.content)[:300]
                trace_steps.append({"type": "observation", "content": content})

        # Extract final answer
        final = ""
        for msg in reversed(messages):
            if type(msg).__name__ == "AIMessage" and msg.content:
                if isinstance(msg.content, str):
                    final = msg.content
                    break
                elif isinstance(msg.content, list):
                    texts = [b["text"] for b in msg.content if isinstance(b, dict) and b.get("type") == "text"]
                    if texts:
                        final = " ".join(texts)
                        break

        return final or "No answer generated.", trace_steps, list(tools_used)

    except Exception as e:
        return f"Agent error: {str(e)}", [], []


# ══════════════════════════════════════════════════════════════════════════════
# SIDEBAR
# ══════════════════════════════════════════════════════════════════════════════
with st.sidebar:
    st.markdown("## 🧠 Agentic RAG")
    st.markdown("<p style='color:#6b7280;font-size:12px;font-family:JetBrains Mono'>LangGraph ReAct · FAISS · Multi-tool</p>", unsafe_allow_html=True)
    st.divider()

    # ── API Keys (from environment) ───────────────────────────────────────────
    st.markdown("### 🔑 API Keys (from environment)")
    openrouter_key = os.getenv("OPENROUTER_API_KEY")
    tavily_key = os.getenv("TAVILY_KEY")

    if openrouter_key:
        st.markdown("<small style='color:#6b7280'>Using OPENROUTER_API_KEY from environment</small>", unsafe_allow_html=True)
    else:
        st.warning("⚠️ OPENROUTER_API_KEY not found in environment. Set it to enable LLM + embeddings.")

    if tavily_key:
        st.markdown("<small style='color:#6b7280'>Using TAVILY_KEY from environment</small>", unsafe_allow_html=True)
    else:
        st.info("TAVILY_KEY not found; Tavily search will be disabled if requested.")
    st.divider()

    # ── Tool Selection ────────────────────────────────────────────────────────
    st.markdown("### 🛠️ Active Tools")
    use_wiki   = st.checkbox("📖 Wikipedia",    value=True)
    use_arxiv  = st.checkbox("📄 ArXiv",        value=True)
    use_tavily = st.checkbox("🌐 Tavily Search", value=True)
    use_rag    = st.checkbox("📁 PDF RAG",       value=True,
                              help="Enabled when documents are indexed")

    selected_tools = []
    if use_wiki:   selected_tools.append("Wikipedia")
    if use_arxiv:  selected_tools.append("ArXiv")
    if use_tavily: selected_tools.append("Tavily")
    if use_rag:    selected_tools.append("PDF RAG")

    st.divider()

    # ── Document Upload ───────────────────────────────────────────────────────
    st.markdown("### 📂 Document Upload")
    uploaded_files = st.file_uploader(
        "Upload PDFs or TXT files",
        type=["pdf", "txt"],
        accept_multiple_files=True,
        label_visibility="collapsed",
    )

    if uploaded_files and openrouter_key:
        new_names = [f.name for f in uploaded_files]
        if new_names != st.session_state.uploaded_filenames:
            with st.spinner("Indexing documents…"):
                vs = index_documents(uploaded_files, openrouter_key)
                if vs:
                    st.session_state.vectorstore = vs
                    st.session_state.uploaded_filenames = new_names
                    st.session_state.stats["docs_indexed"] = len(uploaded_files)
                    st.session_state.agent = None  # force rebuild
                    st.success(f"✅ {len(uploaded_files)} file(s) indexed")
                else:
                    st.error("Failed to index documents.")
    elif uploaded_files and not openrouter_key:
        st.warning("⚠️ Provide OPENROUTER_API_KEY in environment to index docs.")

    if st.session_state.uploaded_filenames:
        st.markdown("**Indexed files:**")
        for fn in st.session_state.uploaded_filenames:
            st.markdown(f"<span class='source-pill'>📄 {fn}</span>", unsafe_allow_html=True)

    st.divider()

    # ── Stats ─────────────────────────────────────────────────────────────────
    st.markdown("### 📊 Session Stats")
    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown(f"<div class='stat-card'><div class='stat-val'>{st.session_state.stats['queries']}</div><div class='stat-lbl'>Queries</div></div>", unsafe_allow_html=True)
    with c2:
        st.markdown(f"<div class='stat-card'><div class='stat-val'>{st.session_state.stats['tools_called']}</div><div class='stat-lbl'>Tool Calls</div></div>", unsafe_allow_html=True)
    with c3:
        st.markdown(f"<div class='stat-card'><div class='stat-val'>{st.session_state.stats['docs_indexed']}</div><div class='stat-lbl'>Docs</div></div>", unsafe_allow_html=True)

    st.divider()
    if st.button("🗑️ Clear Chat", use_container_width=True):
        st.session_state.messages = []
        st.session_state.stats = {"queries": 0, "tools_called": 0,
                                   "docs_indexed": st.session_state.stats["docs_indexed"]}
        st.rerun()


# ══════════════════════════════════════════════════════════════════════════════
# MAIN AREA
# ══════════════════════════════════════════════════════════════════════════════
st.markdown("## Agentic RAG Research Assistant")
st.markdown(
    "<p style='color:#6b7280;font-size:13px;font-family:JetBrains Mono;margin-top:-12px'>"
    "LangGraph ReAct agent · Wikipedia · ArXiv · Tavily · FAISS/PDF RAG"
    "</p>", unsafe_allow_html=True
)

# ── Workflow diagram toggle ───────────────────────────────────────────────────
with st.expander("📐 Agent Workflow", expanded=False):
    st.markdown("""
```
User Query
    │
    ▼
PDF uploaded? ──Yes──► RAG (FAISS + PDF)
    │                       │
    No                  Answer found? ──No──┐
    │                       │               │
    │                      Yes              │
    │                       │               │
    │                   PDF answer◄─────────┘
    │
    ▼
LangGraph ReAct Agent
    ├── Wikipedia  (encyclopedic info)
    ├── Tavily     (web / current info)
    └── ArXiv      (academic papers)
    │
    ▼
Response (with sources + URLs)
```
""")

# ── Dependency check ──────────────────────────────────────────────────────────
missing = check_deps()
if missing:
    pkg_map = {
        "faiss": "faiss-cpu",
        "pypdf": "pypdf",
        "tavily": "tavily-python",
        "arxiv": "arxiv",
        "wikipedia": "wikipedia",
        "langchain": "langchain",
        "langgraph": "langgraph",
        "langchain_community": "langchain-community",
        "langchain_openai": "langchain-openai",
    }
    install_cmds = " ".join(pkg_map.get(p, p) for p in missing)
    st.error(
        f"**Missing packages:** `{', '.join(missing)}`\n\n"
        f"Install with:\n```\npip install {install_cmds}\n```"
    )
    st.stop()

# ── Chat history ──────────────────────────────────────────────────────────────
chat_container = st.container()

with chat_container:
    if not st.session_state.messages:
        st.markdown("""
<div style='text-align:center;padding:3rem 0;color:#3a3f5c'>
<div style='font-size:3rem'>🔬</div>
<div style='font-family:Syne;font-size:1.1rem;margin-top:0.5rem;color:#4a4f6a'>Ask anything — I'll search Wikipedia, ArXiv, Tavily and your documents.</div>
</div>
""", unsafe_allow_html=True)
    else:
        for msg in st.session_state.messages:
            if msg["role"] == "user":
                st.markdown(
                    f"<div class='msg-user'><div class='msg-label user'>YOU</div>{msg['content']}</div>",
                    unsafe_allow_html=True
                )
            else:
                tool_badges = ""
                for t in msg.get("tools_used", []):
                    cls = "arxiv" if "arxiv" in t.lower() else \
                          "tavily" if "tavily" in t.lower() else \
                          "rag" if "pdf" in t.lower() or "rag" in t.lower() else "wiki"
                    label = t.replace("_", " ").title()
                    tool_badges += f"<span class='tool-badge {cls}'>{label}</span>"

                trace_html = ""
                if msg.get("trace"):
                    trace_html = "<div class='trace-box'>"
                    for step in msg["trace"]:
                        if step["type"] == "tool_call":
                            q = str(step.get("args", {}))[: 80]
                            trace_html += f"<div><span class='step'>► CALL</span> <span class='tool'>{step['name']}</span>({q})</div>"
                        elif step["type"] == "observation":
                            trace_html += f"<div><span class='obs'>◎ OBS: {step['content'][:120]}…</span></div>"
                    trace_html += "</div>"

                st.markdown(
                    f"<div class='msg-assistant'>"
                    f"<div class='msg-label assistant'>AGENT {tool_badges}</div>"
                    f"{msg['content']}"
                    f"{trace_html}"
                    f"</div>",
                    unsafe_allow_html=True
                )

# ── Input bar ─────────────────────────────────────────────────────────────────
st.divider()
col_input, col_btn = st.columns([5, 1])

with col_input:
    query = st.text_input(
        "Query",
        placeholder="e.g. What are the latest advances in diffusion models?",
        label_visibility="collapsed",
        key="query_input",
    )

with col_btn:
    send = st.button("Send →", use_container_width=True)

# ── On send ───────────────────────────────────────────────────────────────────
if send and query.strip():
   #if not openai_key:
    #    st.error("⚠️ Please enter your OpenAI API Key in the sidebar.")
     #   st.stop()

    # Build/rebuild agent if needed
    agent_sig = f"{(openrouter_key or '')[:8]}|{(tavily_key or '')[:8]}|{'|'.join(selected_tools)}|{bool(st.session_state.vectorstore)}"
    if st.session_state.agent is None or st.session_state.agent_key != agent_sig:
        with st.spinner("Building agent…"):
            try:
                st.session_state.agent = build_agent(
                    openrouter_key, tavily_key,
                    st.session_state.vectorstore,
                    selected_tools
                )
                st.session_state.agent_key = agent_sig
            except Exception as e:
                st.error(f"Failed to build agent: {e}")
                st.stop()

    st.session_state.messages.append({"role": "user", "content": query})
    st.session_state.stats["queries"] += 1

    with st.spinner("🔍 Agent is reasoning…"):
        t0 = time.time()
        answer, trace, tools_used = run_agent(st.session_state.agent, query)
        elapsed = time.time() - t0

    st.session_state.stats["tools_called"] += len(tools_used)
    st.session_state.messages.append({
        "role": "assistant",
        "content": answer,
        "tools_used": tools_used,
        "trace": trace,
        "elapsed": round(elapsed, 1),
    })
    st.rerun()