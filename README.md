# AgentBuild_BGA

This repository contains code and data for the AgenticAI project, specifically the AgentBuild_BGA module. The project focuses on extracting, indexing, and retrieving information from game rulebooks and related documents.

## Project Structure

```
requirements.txt
src/
  agent/
    chat.py
    chunking.py
    cli.py
    index_store.py
    keyword_retriever.py
    pdf_extract.py
    rule_extractor.py
    vector_chroma.py
data/
  games/
output/
  games/
    TicketToRide/
      index.json
      ocr_report.csv
      rules_raw.txt
      rules_schema.jsonl
      chroma_db/
        chroma.sqlite3
        <uuid>/
```

## Setup

1. Ensure you have Python 3.11+ installed.
2. Create and activate a virtual environment:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```
3. Install dependencies:
   ```powershell
   pip install -r requirements.txt
   ```

## Usage

- `src/agent/cli.py` provides command-line tools for rulebook processing.
- `chat.py` handles chat interactions with the agent.
- `pdf_extract.py` and `rule_extractor.py` manage PDF parsing and rule extraction.
- `index_store.py`, `vector_chroma.py`, and `keyword_retriever.py` support indexing and retrieval using Chroma.

## Features

- **PDF Extraction:** Parses rulebook PDFs and extracts plain text for downstream processing.
- **Rule Extraction:** Identifies and structures individual rules using heuristics and natural language techniques.
- **Vector Indexing:** Creates embeddings of extracted text using Chroma for semantic search.
- **Keyword Retrieval:** Performs keyword-based searches against the vector store.
- **Chat Interface:** Enables conversational querying of the indexed game rules via an agent.
- **CLI Tools:** Automates common workflows such as indexing, searching, and updating game data.

## Data

- `data/games/` contains raw game rulebooks, PDFs, and any supplemental resources.
- After processing, each game has a corresponding subdirectory in `output/games/` with:
  - `raw` text and OCR reports
  - `rules_schema.jsonl` (structured rules)
  - `index.json` (Chroma index metadata)
  - `chroma_db/` (the actual vector database)

## Getting Started

1. **Clone the repository** and navigate into the project directory.
2. **Python environment:**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```
3. **Dependencies:**
   ```powershell
   pip install -r requirements.txt
   ```
4. **Configure environment variables** (if using API keys for embedding services):
   ```powershell
   setx OPENAI_API_KEY "your_key_here"
   ```

## Usage Examples

### Command Line Interface

The primary entry point for processing tasks is `src/agent/cli.py`.

- **Index a game directory:**
  ```powershell
  python -m src.agent.cli index --game "TicketToRide" --input data/games/TicketToRide.pdf --output output/games/TicketToRide
  ```

- **Run a chat session against an indexed game:**
  ```powershell
  python -m src.agent.cli chat --game "TicketToRide"
  ```
  This opens an interactive prompt where you can ask questions about the game's rules.

- **Search by keywords:**
  ```powershell
  python -m src.agent.cli search --game "TicketToRide" --query "how to score routes"
  ```

### Python API

You can import modules directly:

```python
from src.agent import vector_chroma, keyword_retriever

# create or load index
vc = vector_chroma.VectorChroma(db_path="output/games/TicketToRide/chroma_db")

# search
results = vc.search("longest route rules", top_k=5)
print(results)
```

## Architecture

```
src/agent/
├── chat.py          # conversational agent logic
├── chunking.py      # splits text into manageable segments
├── cli.py           # command-line interface
├── index_store.py   # serialization / persistence helpers
├── keyword_retriever.py  # simple keyword search utilities
├── pdf_extract.py   # PDF parsing and OCR helpers
├── rule_extractor.py  # logic to identify and normalize rules
└── vector_chroma.py # wrapper around Chroma vector store
```

- `chunking.py` ensures that large rulebooks are broken into chunks compatible with embedding models.
- `rule_extractor.py` applies pattern matching and NLP to produce `rules_schema.jsonl` files.
- `vector_chroma.py` abstracts the embedding and query operations using Chroma.

## Adding a New Game

1. Place the raw PDF or text files under `data/games/<NewGame>/`.
2. Run the indexing command:
   ```powershell
   python -m src.agent.cli index --game "<NewGame>" --input data/games/<NewGame> --output output/games/<NewGame>
   ```
3. Verify `output/games/<NewGame>` for generated files and test a chat/search session.

## Testing

Currently there are no automated tests. For manual validation:

- Inspect `rules_schema.jsonl` for correct rule segmentation.
- Query the vector store interactively using the chat CLI.



