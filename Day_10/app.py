import os
import tempfile
import streamlit as st
from dotenv import load_dotenv

# LangChain & LangGraph Imports
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS
from langchain.tools.retriever import create_retriever_tool
from langchain_community.tools.tavily_search import TavilySearchResults
from langchain_community.tools import WikipediaQueryRun
from langchain_community.utilities import WikipediaAPIWrapper
from langchain_community.tools.arxiv.tool import ArxivQueryRun
from langchain_community.utilities.arxiv import ArxivAPIWrapper
from langgraph.prebuilt import create_react_agent
from langchain_core.messages import HumanMessage, AIMessage
from langchain_openai import ChatOpenAI
from langchain_community.embeddings import HuggingFaceEmbeddings
# Before (triggers transitive import of langchain.tools.retriever)
from langchain_community.tools import WikipediaQueryRun, ArxivQueryRun

# After (direct submodule imports — no side effects)
from langchain_community.tools.wikipedia.tool import WikipediaQueryRun
from langchain_community.tools.arxiv.tool import ArxivQueryRun
from langchain_community.tools.tavily_search.tool import TavilySearchResults
from langchain_community.utilities.wikipedia import WikipediaAPIWrapper
from langchain_community.utilities.arxiv import ArxivAPIWrapper

# ───────────────────────────────────────────────────────────
# Page Config
# ───────────────────────────────────────────────────────────
st.set_page_config(page_title="Research Agent", page_icon="⚡", layout="centered")

# Load secrets from .env
load_dotenv()
openrouter_key = os.getenv("OPENROUTER_API_KEY", os.getenv("OPENAI_API_KEY", "")).strip().strip('"').strip("'")
tavily_key = os.getenv("TAVILY_API_KEY", "").strip().strip('"').strip("'")

if openrouter_key:
    os.environ["OPENROUTER_API_KEY"] = openrouter_key

if tavily_key:
    os.environ["TAVILY_API_KEY"] = tavily_key

# ───────────────────────────────────────────────────────────
# Sidebar – PDF Upload & Model Settings
# ───────────────────────────────────────────────────────────
with st.sidebar:
    st.header("🔐 Keys from .env")
    st.success("OpenRouter key loaded" if openrouter_key else "OpenRouter key missing")
    st.info("Tavily key loaded" if tavily_key else "Tavily key not found")

    st.divider()
    st.header("📄 Upload PDF")
    uploaded_file = st.file_uploader(
        "Upload a PDF for RAG",
        type=["pdf"],
        help="The agent will search this document first before using other tools.",
    )

    st.divider()
    st.header("⚙️ Model Settings")
    model_name = st.selectbox(
        "OpenRouter Model",
        [
            "meta-llama/llama-3.3-70b-instruct",
            "google/gemini-2.0-flash-001",
            "deepseek/deepseek-chat-v3-0324",
            "openai/gpt-4o-mini",
            "anthropic/claude-3.5-sonnet",
        ],
        index=0,
    )
    temperature = st.slider("Temperature", 0.0, 1.0, 0.0, 0.05)

# ───────────────────────────────────────────────────────────
# Validation
# ───────────────────────────────────────────────────────────
if not openrouter_key:
    st.error("Missing `OPENROUTER_API_KEY` in `.env`. Add it and restart Streamlit.")
    st.stop()

# ───────────────────────────────────────────────────────────
# Helper functions
# ───────────────────────────────────────────────────────────
@st.cache_resource(show_spinner="Loading embedding model …")
def load_embeddings():
    """Load the sentence-transformer embedding model once."""
    return HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")


def build_pdf_tool(pdf_bytes, embeddings):
    """Create a FAISS-backed retriever tool from uploaded PDF bytes."""
    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
        tmp.write(pdf_bytes)
        tmp_path = tmp.name

    loader = PyPDFLoader(tmp_path)
    docs = loader.load()
    os.unlink(tmp_path)

    splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
    splits = splitter.split_documents(docs)
    vectorstore = FAISS.from_documents(splits, embeddings)
    retriever = vectorstore.as_retriever(search_kwargs={"k": 4})

    return create_retriever_tool(
        retriever,
        name="uploaded_pdf_search",
        description=(
            "Search the user-uploaded PDF document. "
            "ALWAYS try this tool FIRST for any question. "
            "Only use other tools if the answer is NOT found here."
        ),
    )


def build_agent(openrouter_key, tavily_key, model_name, temperature, pdf_bytes):
    """Build the ReAct agent with all available tools."""
    tools = []

    # ── Tool 1: PDF RAG ──────────────────────────────────
    if pdf_bytes:
        embeddings = load_embeddings()
        tools.append(build_pdf_tool(pdf_bytes, embeddings))

    # ── Tool 2: Wikipedia ────────────────────────────────
    tools.append(
        WikipediaQueryRun(
            api_wrapper=WikipediaAPIWrapper(
                top_k_results=3, doc_content_chars_max=4000
            ),
            description=(
                "Search Wikipedia for encyclopaedic knowledge. "
                "Good for factual questions about people, places, "
                "history, science, etc."
            ),
        )
    )

    # ── Tool 3: Tavily web search ────────────────────────
    if tavily_key:
        tools.append(
            TavilySearchResults(
                max_results=3,
                description=(
                    "Search the live web via Tavily for recent news, "
                    "current events, or anything not found in the PDF "
                    "or Wikipedia."
                ),
            )
        )

    # ── Tool 4: ArXiv ────────────────────────────────────
    tools.append(
        ArxivQueryRun(
            api_wrapper=ArxivAPIWrapper(
                top_k_results=3, doc_content_chars_max=4000
            ),
            description=(
                "Search arXiv for academic / research papers. "
                "Use this for scientific or technical research questions."
            ),
        )
    )

    # ── LLM via OpenRouter (OpenAI-compatible) ───────────
    llm = ChatOpenAI(
        openai_api_key=openrouter_key,
        openai_api_base="https://openrouter.ai/api/v1",
        model_name=model_name,
        temperature=temperature,
    )

    agent = create_react_agent(llm, tools)
    return agent, llm, tools


# ───────────────────────────────────────────────────────────
# Build / rebuild agent when config changes
# ───────────────────────────────────────────────────────────
pdf_bytes = uploaded_file.getvalue() if uploaded_file else None

_cache_key = (
    openrouter_key,
    tavily_key,
    model_name,
    temperature,
    hash(pdf_bytes) if pdf_bytes else None,
)

if (
    "agent_cache_key" not in st.session_state
    or st.session_state.agent_cache_key != _cache_key
):
    with st.spinner("Building agent …"):
        agent_executor, fallback_llm, active_tools = build_agent(
            openrouter_key, tavily_key, model_name, temperature, pdf_bytes
        )
        st.session_state.agent_executor = agent_executor
        st.session_state.fallback_llm = fallback_llm
        st.session_state.active_tools = active_tools
        st.session_state.agent_cache_key = _cache_key

agent_executor = st.session_state.agent_executor
fallback_llm = st.session_state.fallback_llm
active_tools = st.session_state.active_tools

# ───────────────────────────────────────────────────────────
# UI – Header & Active Tools
# ───────────────────────────────────────────────────────────
st.title("⚡ Multi-Tool Research Agent")
st.caption(f"Powered by LangGraph · OpenRouter ({model_name}) · Streamlit")

# Show active tool badges
tool_names = [t.name for t in active_tools]
cols = st.columns(len(tool_names))
for col, name in zip(cols, tool_names):
    col.success(f"🛠️ {name}")

# ───────────────────────────────────────────────────────────
# Chat history
# ───────────────────────────────────────────────────────────
if "messages" not in st.session_state:
    st.session_state.messages = []

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# ───────────────────────────────────────────────────────────
# Chat input & agent execution
# ───────────────────────────────────────────────────────────
if prompt := st.chat_input(
    "Ask anything – the agent will search your PDF, the web, Wikipedia & arXiv …"
):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.status("🤔 Agent is reasoning …", expanded=True) as status:

            # Build LangChain message history
            langchain_messages = []
            for m in st.session_state.messages:
                if m["role"] == "user":
                    langchain_messages.append(HumanMessage(content=m["content"]))
                else:
                    langchain_messages.append(AIMessage(content=m["content"]))

            inputs = {"messages": langchain_messages}
            final_response = ""

            try:
                for event in agent_executor.stream(
                    inputs, stream_mode="values"
                ):
                    message = event["messages"][-1]

                    # Show tool usage in the status box
                    if hasattr(message, "tool_calls") and message.tool_calls:
                        for tc in message.tool_calls:
                            st.write(f"🛠️ **Using Tool:** `{tc['name']}`")
                            st.write(f"🔍 **Query:** `{tc['args']}`")

                    # Capture the final AI text
                    elif message.type == "ai" and not message.tool_calls:
                        final_response = message.content

            except Exception as e:
                err = str(e)
                if (
                    "tool_use_failed" in err
                    or "Failed to call a function" in err
                ):
                    st.write(
                        "⚠️ Tool call failed – falling back to direct response …"
                    )
                    final_response = fallback_llm.invoke(
                        langchain_messages
                    ).content
                else:
                    st.error(f"❌ Error: {err}")
                    final_response = (
                        "Sorry, something went wrong. Please try again."
                    )

            status.update(
                label="✅ Reasoning complete",
                state="complete",
                expanded=False,
            )

        st.markdown(final_response)
        st.session_state.messages.append(
            {"role": "assistant", "content": final_response}
        )
