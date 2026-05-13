Local .env instructions

- Copy `.env.example` to `.env` in the `Day_10/` directory (or your repo root) and fill the keys.

  ```bash
  cp Day_10/.env.example Day_10/.env
  # then edit Day_10/.env and paste your keys
  ```

- Install `python-dotenv` so the Streamlit app will automatically load `.env` on startup:

  ```bash
  pip install python-dotenv
  ```

- Alternatively, export keys in your shell:

  ```bash
  export OPENROUTER_API_KEY="or-..."
  export TAVILY_KEY="tvly-..."
  ```

- Run the Streamlit app as usual:

  ```bash
  streamlit run Day_10/agentic_rag.py
  ```

Notes:
- The app will use `OPENROUTER_API_KEY` for LLM and embeddings. `TAVILY_KEY` is optional (enables Tavily search).
- If `python-dotenv` isn't installed the app will still read from the environment variables provided by your shell.
