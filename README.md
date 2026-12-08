# MemoryMesh 🧠
### An Intelligent, Context-Aware Memory Management System

MemoryMesh is an AI-powered memory management system designed to store, organize, retrieve, and manage information over time.

AI systems can encounter problems when information becomes outdated, duplicated, contradictory, or disconnected from its original context. MemoryMesh addresses these challenges by maintaining structured memories, tracking relationships and changes over time, detecting conflicts, and supporting human review before disputed information is resolved.

It combines structured memory management with Large Language Model (LLM) integration to make information extraction and retrieval more flexible and understandable.

## 🚀 Key Features

- **Natural Language Memory Extraction:** Extracts structured information from natural-language statements using rule-based patterns and Groq-powered LLM extraction.
- **Duplicate Detection:** Identifies information that has already been stored.
- **Context-Aware Memory Management:** Allows different values to coexist when they belong to different contexts.
- **Conflict Detection:** Identifies contradictory information associated with the same entity, attribute, and context.
- **Temporal Memory Tracking:** Maintains current and historical information.
- **Human-in-the-Loop Resolution:** Allows users to review disputed memories and accept or reject them.
- **Confidence Scoring:** Assigns heuristic confidence scores based on source reliability and verification information.
- **Memory Relationships:** Tracks relationships such as `supersedes`, `contradicts`, and `related_to`.
- **Context-Aware Retrieval:** Retrieves relevant memories using entity, attribute, keyword, and context matching.
- **LLM-Based Answer Generation:** Uses Groq to generate natural-language answers grounded in retrieved MemoryMesh evidence.
- **Decision History:** Records decisions made during memory processing and conflict resolution.
- **Evidence-Based Responses:** Displays supporting memory records alongside retrieved answers.

## 🧠 AI Integration

MemoryMesh integrates Groq-hosted LLM inference using the `openai/gpt-oss-120b` model.

The LLM is used for two main tasks:

**1. LLM-Based Memory Extraction**

Natural-language statements are processed to identify structured information, including:
- Entity
- Attribute
- Value
- Context
- Memory intent, such as a new statement or an update

The system also retains a rule-based extraction mechanism as a fallback.

**2. Evidence-Grounded Answer Generation**

When a user asks a question:
1. MemoryMesh retrieves relevant records from SQLite.
2. Retrieved memories, their statuses, and relevant decision information are passed to the LLM.
3. The LLM generates an answer based on the available evidence.
4. If evidence is missing or answer generation fails, the system falls back to its deterministic retrieval response.

The LLM does not replace the underlying memory database or conflict-management logic.

## 🛠️ Technology Stack

| Component | Technology |
|---|---|
| Programming Language | Python |
| Frontend | Streamlit |
| Database | SQLite |
| LLM Integration | Groq API |
| LLM Model | openai/gpt-oss-120b |
| Data Visualization | Plotly, NetworkX |
| Data Handling | Pandas |
| Testing | Pytest |
| Environment Configuration | python-dotenv |

## 🏗️ System Workflow

1. **Input:** The user provides natural-language statements.
2. **Extraction:** Rule-based or LLM-based extraction identifies structured memory information.
3. **Matching:** Existing memories are checked for matching entities, attributes, and contexts.
4. **Conflict Analysis:** The system identifies duplicates, updates, contradictions, or information that can coexist.
5. **Memory Management:** The appropriate memory is stored with its status and metadata.
6. **Relationship Tracking:** Relationships between relevant memories are recorded.
7. **Retrieval:** Users ask questions and MemoryMesh retrieves relevant stored information.
8. **Answer Generation:** Groq generates an evidence-grounded natural-language response.
9. **Review:** Disputed memories can be reviewed and accepted or rejected by the user.

## 📂 Project Structure

```text
MemoryMesh/
│
├── app.py
├── requirements.txt
├── README.md
├── .gitignore
│
├── core/
│   ├── confidence_engine.py
│   ├── conflict_detector.py
│   ├── memory_extractor.py
│   ├── llm_memory_extractor.py
│   ├── memory_manager.py
│   ├── memory_matcher.py
│   └── temporal_reasoner.py
│
├── database/
│   ├── db.py
│   └── schema.sql
│
├── services/
│   ├── graph_builder.py
│   ├── provenance.py
│   ├── retrieval.py
│   ├── llm_service.py
│   └── llm_answer_service.py
│
└── test_*.py
```

Local database files and environment secrets are excluded from version control.

## ⚙️ Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/esha1104/MemoryMesh.git
cd MemoryMesh
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

### 3. Activate the virtual environment

**Windows:**

```bash
venv\Scripts\activate
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Configure the Groq API key

Create a `.env` file in the project root directory:

```env
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=openai/gpt-oss-120b
```

Replace `your_groq_api_key` with your own API key.

**Important:** Never upload your `.env` file or expose your API key on GitHub.

### 6. Run the application

```bash
streamlit run app.py
```

The application will open in your browser.

## 🧪 Example

Consider the following inputs:

```text
Aarav uses Python for his college project.
Aarav uses Java for his internship.
Aarav uses Python for his internship.
```

MemoryMesh processes these statements as follows:

| Input | Expected Decision |
|---|---|
| Python for college project | NEW |
| Java for internship | COEXIST |
| Python for internship | CONTRADICTION |

The system recognizes that Python and Java can coexist because they belong to different contexts.

However, the two different values associated with the internship context are flagged as a contradiction and can be reviewed by the user.

## 🧪 Testing

MemoryMesh includes automated tests using Pytest.

Run the complete test suite:

```bash
pytest -v
```

The current test suite covers:
- Memory extraction and matching
- Duplicate and conflict detection
- Context-aware memory processing
- Temporal memory management
- Database operations
- Confidence and provenance
- Human-in-the-loop conflict resolution
- Memory retrieval
- LLM extraction and answer generation

The latest verified test run completed with **65 passed and 2 skipped**.

The skipped tests are live Groq integration tests, which are disabled by default.

## ⚠️ Current Limitations

- Rule-based extraction supports predefined patterns and sentence structures. LLM extraction improves flexibility but may still misinterpret complex or ambiguous statements.
- Confidence scores are heuristic estimates, not calibrated probabilities.
- Retrieval uses entity, attribute, keyword, and context matching rather than vector embeddings or semantic similarity search.
- LLM-generated responses depend on the quality of retrieved evidence and may require verification.
- The system currently uses SQLite for local memory storage.

## 🔮 Future Scope

- Semantic search and embedding-based retrieval.
- Improved entity resolution and memory matching.
- More advanced temporal reasoning.
- Automated evaluation using larger and more diverse datasets.
- Support for additional memory types and complex relationships.
- Scalable database integration for larger memory collections.

## 👨‍💻 Project Status

MemoryMesh is a functional prototype demonstrating context-aware memory extraction, structured storage, conflict detection, temporal tracking, human-in-the-loop resolution, and evidence-grounded AI responses.

The project combines deterministic memory-management mechanisms with LLM-assisted extraction and answer generation to explore more reliable and context-aware AI memory systems.
