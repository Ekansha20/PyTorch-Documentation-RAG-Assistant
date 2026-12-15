# PyTorch Knowledge Studio
### A Retrieval-Augmented Generation Assistant for Documentation Question Answering and Intelligent Debugging

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.x-blue?logo=python" />
  <img src="https://img.shields.io/badge/PyTorch-Framework-orange?logo=pytorch" />
  <img src="https://img.shields.io/badge/Streamlit-Frontend-FF4B4B?logo=streamlit" />
  <img src="https://img.shields.io/badge/ChromaDB-Vector%20Database-purple" />
  <img src="https://img.shields.io/badge/Ollama-Local%20LLM-black" />
  <img src="https://img.shields.io/badge/RAG-Implemented-success" />
</p>

<p align="center">
  <b>Understand PyTorch. Retrieve relevant documentation. Investigate errors with context.</b>
</p>

---

## Overview

**PyTorch Knowledge Studio** is an intelligent documentation assistant built using Retrieval-Augmented Generation (RAG), semantic search, and local Large Language Model (LLM) inference.

PyTorch provides extensive documentation covering tensors, automatic differentiation, neural-network modules, optimizers, and data-loading utilities. Finding the right explanation or diagnosing an error often requires navigating multiple documentation pages and understanding framework-specific behaviour.

This project addresses that problem by building a focused PyTorch knowledge base and combining semantic document retrieval with language-model-based response generation.

Beyond conventional documentation question answering, the system incorporates query rewriting, CrossEncoder reranking, retrieval evaluation, and a debugging workflow that combines code analysis with retrieved documentation.

The application is organized into three interactive workspaces:

- **Documentation Chat:** Ask natural-language questions and receive documentation-grounded explanations.
- **Debugging Studio:** Investigate PyTorch errors using code snippets, tracebacks, static checks, and retrieved documentation.
- **Research & Evaluation:** Inspect retrieval experiments and compare different retrieval configurations.

The application uses locally hosted language-model inference through Ollama, making it possible to run the core question-answering and debugging workflows without relying on a hosted LLM API.

## Application Preview

<!-- Replace these placeholders with actual screenshots from your Streamlit application -->

| Home Dashboard | Documentation Chat |
|:---:|:---:|
| ![Home Dashboard](screenshots/home.png) | ![Documentation Chat](screenshots/chat.png) |
| **Debugging Studio** | **Research & Evaluation** |
| ![Debugging Studio](screenshots/debug.png) | ![Research and Evaluation](screenshots/research.png) |

---

## Key Features

### 1. Documentation Question Answering

An interactive natural-language interface for exploring PyTorch documentation.

- Accepts questions about PyTorch concepts and APIs.
- Uses semantic retrieval to identify relevant documentation passages.
- Applies query rewriting where configured to improve retrieval matching.
- Uses CrossEncoder reranking to refine candidate relevance.
- Generates context-informed explanations using a local language model.
- Makes retrieved source information available for inspection.

### 2. Intelligent Retrieval Pipeline

The project implements a multi-stage retrieval pipeline instead of relying exclusively on basic vector similarity search.

**Retrieval stages:**

1. Query rewriting: Reformulates the original question using the configured language model.
2. Candidate retrieval: Retrieves relevant documentation chunks from the persistent ChromaDB collection.
3. CrossEncoder reranking: Evaluates query–document pairs and reorders retrieved candidates based on relevance.
4. Context selection: Selects the highest-ranked passages for answer generation.

This combination aims to improve the quality of the context supplied to the language model.

### 3. Failure Detection & Correction

The Debugging Studio assists users in investigating PyTorch programming errors.

**Inputs:**
- Relevant Python code.
- Error messages or traceback.
- Optional environment information.
- Supporting files where applicable.

**Analysis workflow:**

1. Input collection and validation.
2. Static checks for recognizable failure patterns.
3. Retrieval of relevant PyTorch documentation.
4. Language-model-assisted failure analysis.
5. Generation of a potential correction with supporting evidence.

**Structured debugging output:**

| Output | Description |
|---|---|
| Status | Indicates whether a potential failure was identified or further review is required. |
| Likely Cause | Describes the suspected reason behind the error. |
| Evidence | Identifies relevant parts of the code or error message. |
| Suggested Fix | Provides a possible correction or corrected code example. |
| Extracted Code | Displays the relevant code identified during analysis. |
| Documentation Sources | Lists retrieved material supporting the explanation. |
| Verification Status | Communicates whether the result has only undergone static checks or has been independently executed and verified. |

The module is designed to provide evidence-oriented debugging assistance rather than simply replacing the user's code with a generated snippet.

### 4. Research & Evaluation Workspace

A dedicated workspace for inspecting retrieval behaviour and comparing different retrieval configurations.

- Displays recorded retrieval experiments.
- Compares baseline retrieval with query rewriting and reranking.
- Provides query-wise retrieval results.
- Displays Top-3 expected-source retrieval accuracy.
- Helps identify questions for which relevant documentation was not retrieved.

This makes retrieval evaluation an explicit part of the application rather than treating retrieval quality as an assumption.

---

## System Architecture

The system consists of two primary workflows: knowledge-base preparation and query processing, supported by separate debugging and evaluation components.

### End-to-End RAG Workflow

```mermaid
flowchart TD
    A["PyTorch Documentation"] --> B["Text Preprocessing"]
    B --> C["Chunking"]
    C --> D["Sentence Transformer Embeddings"]
    D --> E[("ChromaDB Vector Store")]

    F["User Question"] --> G["Query Rewriting"]
    G --> H["Query Embedding"]
    H --> I["Candidate Retrieval"]
    E --> I

    I --> J["CrossEncoder Reranking"]
    J --> K["Top-Ranked Context"]
    K --> L["Ollama - Llama 3.2 3B"]
    L --> M["Generated Answer"]
    M --> N["Answer and Source Display"]
```

### Debugging Workflow

```mermaid
flowchart TD
    A["Code + Error Message + Environment"] --> B["Input Validation"]
    B --> C["Static Checks"]
    C --> D["PyTorch Documentation Retrieval"]
    D --> E["Failure Analysis"]
    E --> F["Likely Cause and Evidence"]
    F --> G["Suggested Correction"]
    G --> H["Verification Status"]
```

### Architecture Explanation

| Component | Responsibility |
|---|---|
| Documentation Corpus | Provides selected PyTorch technical documentation. |
| Preprocessing | Cleans and prepares the collected text. |
| Chunking | Divides documentation into smaller passages for retrieval. |
| Embedding Model | Converts queries and documentation chunks into dense vectors. |
| ChromaDB | Stores document embeddings, text, and source metadata persistently. |
| Retriever | Searches the vector database for candidate passages. |
| Query Rewriter | Reformulates queries where enabled. |
| CrossEncoder | Scores query–passage pairs and improves candidate ordering. |
| Ollama | Provides local LLM inference. |
| Streamlit | Provides the interactive application interface. |

---

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core application logic and backend processing. |
| PyTorch | Framework whose documentation forms the knowledge source. |
| Sentence Transformers | Dense embedding generation. |
| `all-MiniLM-L6-v2` | Embedding model for documentation chunks and user queries. |
| ChromaDB | Persistent vector storage and semantic retrieval. |
| CrossEncoder | Relevance scoring and candidate reranking. |
| `cross-encoder/ms-marco-MiniLM-L-6-v2` | Configured reranking model. |
| Ollama | Local language-model inference runtime. |
| `llama3.2:3b` | Configured model for query rewriting and answer generation. |
| Streamlit | Interactive frontend and application workspaces. |

### Why These Technologies?

- **Sentence Transformers:** Generates dense representations that support semantic matching between questions and documentation passages.
- **ChromaDB:** Provides persistent vector storage and efficient retrieval of candidate documentation chunks.
- **CrossEncoder:** Evaluates the relationship between a query and each candidate passage together, helping refine the initial ranking.
- **Ollama:** Allows the configured language model to run locally without requiring a hosted inference API.
- **Streamlit:** Makes it possible to expose the Chat, Debug, and Research workflows through an interactive interface.

---

## Knowledge Base

The system uses selected material from the official [PyTorch Documentation](https://docs.pytorch.org/).

The current documentation corpus is organized into four topic-specific text files:

| Source File | Documentation Area | Coverage |
|---|---|---|
| `autograd.txt` | Automatic Differentiation | Gradient tracking, computation graphs, and backward operations. |
| `data.txt` | Data Utilities | Dataset and DataLoader concepts. |
| `nn.txt` | Neural Network Modules | Neural-network modules and layer definitions. |
| `optim.txt` | Optimizers | Optimization methods and model parameter updates. |

### Knowledge-Base Preparation

The preparation workflow consists of:

1. Collecting selected PyTorch documentation.
2. Cleaning formatting artifacts while preserving technical identifiers and meaningful punctuation.
3. Splitting long documents into smaller, overlapping passages.
4. Generating dense embeddings using `all-MiniLM-L6-v2`.
5. Storing document text, embeddings, identifiers, and source metadata in ChromaDB.

The resulting vector index is reused during question answering rather than being rebuilt for every query.

---

## Retrieval Configuration

The recorded configuration used in the project is:

| Parameter | Configuration |
|---|---|
| Embedding Model | `all-MiniLM-L6-v2` |
| Vector Database | ChromaDB |
| Database Storage | `data/chroma_db` |
| Collection Name | `pytorch_docs` |
| Candidate Pool Size | 10 |
| Final Context Passages | 3 |
| Reranking Model | `cross-encoder/ms-marco-MiniLM-L-6-v2` |
| Query Rewriting Model | `llama3.2:3b` |
| Answer Generation Model | `llama3.2:3b` |
| Inference Runtime | Ollama |

### How Retrieval Works

**Stage 1 – Query Representation**

The user query is converted into a dense vector representation using the embedding model.

**Stage 2 – Candidate Retrieval**

ChromaDB compares the query representation against the stored documentation embeddings and returns candidate passages.

**Stage 3 – Query Rewriting**

Where enabled, the local language model reformulates the original query to improve its correspondence with the language used in the documentation.

**Stage 4 – Reranking**

The CrossEncoder evaluates each query–document pair and assigns relevance scores to the retrieved candidates.

**Stage 5 – Context Selection**

The highest-ranked three passages are selected and supplied to the answer-generation component.

**Stage 6 – Response Generation**

Ollama runs the configured Llama 3.2 3B model to generate a response using the question and retrieved context.

---

## Experimental Evaluation

An important objective of this project was to investigate whether query rewriting and reranking could improve retrieval quality.

### Experimental Setup

A predefined development test set containing eight representative PyTorch questions was used.

The questions covered:

- Autograd.
- Data utilities.
- Neural-network modules.
- Optimizers.

For each query, an expected source document was defined. A query was considered successful when its expected source appeared among the top three retrieved results.

### Retrieval Configurations Compared

Four configurations were evaluated:

1. **Baseline Retrieval:** Initial semantic retrieval without the additional refinement stages.
2. **Query Rewriting Only:** Uses query reformulation before retrieval.
3. **Reranking Only:** Applies CrossEncoder reranking to retrieved candidates.
4. **Combined Pipeline:** Integrates query rewriting and CrossEncoder reranking.

### Results

| Retrieval Configuration | Successful Queries | Top-3 Expected-Source Accuracy |
|---|---:|---:|
| Baseline Retrieval | 7/8 | 87.5% |
| Query Rewriting Only | 7/8 | 87.5% |
| Reranking Only | 7/8 | 87.5% |
| **Combined Retrieval Pipeline** | **8/8** | **100%** |

### Key Observation

The recorded evaluation identified a neural-network module question for which the expected `nn.txt` source was missed by the three individual configurations.

The combined pipeline successfully retrieved the expected source within the top three results.

This demonstrates the potential benefit of combining query rewriting and reranking for the selected test set.

<details>
<summary>Understanding the evaluation metric</summary>

Top-3 expected-source accuracy measures whether the expected documentation source appears within the first three retrieved results.

\[
\text{Accuracy} =
\frac{\text{Successful Queries}}{\text{Total Queries}}
\times 100
\]

For the combined pipeline:

\[
\frac{8}{8}\times 100 = 100\%
\]

This metric evaluates expected-source retrieval, not the correctness of every generated answer.

</details>

### Evaluation Limitations

The recorded results are preliminary and should be interpreted within the scope of the experiment.

- The test set contains only eight questions.
- Expected-source matching does not establish answer correctness or completeness.
- The corpus covers four selected documentation areas rather than the entire PyTorch ecosystem.
- No comprehensive latency study was conducted.
- Debugging corrections were not systematically benchmarked through execution.
- The results do not establish general retrieval performance on unseen questions.

Further evaluation using Recall@K, Mean Reciprocal Rank (MRR), answer correctness, groundedness, response latency, and debugging correction success would provide a more comprehensive assessment.

---

## Project Structure

The principal components are organized as follows:

```text
PyTorch-Knowledge-Studio/
│
├── frontend/
│   ├── app.py
│   └── pages/
│       ├── Chat
│       ├── Debug
│       └── Research
│
├── src/
│   ├── improved_retrieval.py
│   ├── generate_answer.py
│   └── failure_analyzer.py
│
├── data/
│   └── chroma_db/
│
├── evaluation/
│   ├── Evaluation Questions
│   ├── Retrieval Experiments
│   └── Recorded Results
│
├── requirements.txt
└── README.md
```

*The tree highlights the principal application components documented in the project report; additional preprocessing, indexing, and evaluation scripts may be present in the repository.*

---

## Installation and Setup

### Prerequisites

- Python 3.x
- Git
- Ollama
- Sufficient local memory to run the configured language model.

### 1. Clone the Repository

```bash
git clone <YOUR-REPOSITORY-URL>
cd PyTorch-Knowledge-Studio
```

### 2. Create a Virtual Environment

```bash
python -m venv venv
```

Activate the environment:

**Windows – PowerShell**

```powershell
venv\Scripts\Activate.ps1
```

**Linux / macOS**

```bash
source venv/bin/activate
```

### 3. Install Python Dependencies

```bash
pip install -r requirements.txt
```

### 4. Set Up Ollama

Install Ollama from:

https://ollama.com/

Download the configured generation model:

```bash
ollama pull llama3.2:3b
```

Ensure the Ollama service is running before using the Chat and Debug modules.

### 5. Verify the Vector Database

The application uses a persistent ChromaDB collection:

```text
data/chroma_db/
```

The configured collection is:

```text
pytorch_docs
```

Ensure that the collection has been created and populated using the project's indexing workflow before running the application.

### 6. Launch the Application

From the project root:

```bash
cd frontend
streamlit run app.py
```

The application will be available at:

```text
http://localhost:8501
```

---

## Future Scope

The current prototype establishes the core retrieval, generation, and debugging workflows. Potential improvements include:

| Area | Planned Improvement |
|---|---|
| User Authentication | Registration, login, and account-specific workspaces. |
| Conversation Persistence | Database-backed storage of chat and debugging history. |
| Retrieval Optimization | Improve retrieval relevance and reduce unnecessary processing. |
| Response Latency | Profile query rewriting, retrieval, reranking, and generation independently. |
| Knowledge Base | Expand coverage to additional PyTorch APIs and workflows. |
| Evaluation | Larger test sets and additional retrieval and answer-quality metrics. |
| Debugging Reliability | Validate suggested corrections through controlled code execution. |
| Interface | Improve source visualization, loading states, and conversation organization. |

---

## Key Learnings

This project provided practical experience in:

- Designing a Retrieval-Augmented Generation pipeline.
- Preparing and processing technical documentation for semantic retrieval.
- Generating dense text embeddings using Sentence Transformers.
- Managing persistent vector databases with ChromaDB.
- Implementing query rewriting and CrossEncoder reranking.
- Integrating locally hosted LLMs using Ollama.
- Combining static code checks, retrieval, and language-model analysis for debugging assistance.
- Building multi-workspace interactive applications using Streamlit.
- Designing retrieval experiments and interpreting evaluation results.
- Understanding the limitations of small-scale evaluation and generated debugging suggestions.

---



<p align="center">
  <b>PyTorch Knowledge Studio</b><br/>
  Making technical documentation more accessible through retrieval, reasoning, and evidence-oriented debugging.
</p>
