# PyTorch Docs RAG Assistant
## Project Development Log

### Project Objective

This project aims to develop a RAG-based AI assistant for PyTorch
documentation and investigate when and why the system fails.

The project will evaluate two correction mechanisms:

1. Query Rewriting
2. Fine-tuned Cross-Encoder Reranking

The performance of the corrected systems will be compared with
the baseline RAG system.

---

# Development Log

## Day 1 — Project Initialization

### Work Completed

- Created the project directory.
- Created the initial project folder structure.
- Created separate directories for raw and processed data.
- Created the project development log.

### Current Project Structure

- `data/raw/` — Raw documentation
- `data/processed/` — Cleaned and processed documentation
- `src/` — Main project code
- `notebooks/` — Experiments and exploration
- `evaluation/` — Evaluation scripts and results
- `docs/` — Project and research documentation

### Next Steps

- Set up the Python environment.
- Collect official PyTorch documentation.
- Clean and process the collected documents.
- Implement document chunking.

### Data Collection — Initial Implementation

Implemented an initial Python-based documentation collector using
Requests and BeautifulSoup.

The collector:
- Downloads PyTorch documentation pages.
- Detects and follows HTML redirect pages.
- Removes script, style, and navigation elements.
- Extracts readable documentation text.
- Saves each document as a `.txt` file.

### Initial Issue Encountered

The initial PyTorch documentation URLs returned HTML redirect
pages instead of the target documentation content. As a result,
the first collected files contained only redirect text.

### Correction

The collector was modified to detect HTML meta-refresh redirects
and automatically follow the redirected URL before extracting the
documentation.

### Current Status

The documentation collection pipeline is working successfully.
The collected documents are stored in `data/raw/`.

### Current Dataset

- autograd.txt
- data.txt
- optim.txt
- nn.txt

### Document Chunking

Implemented document chunking using a fixed word-based strategy.

Initial configuration:
- Chunk size: 500 words
- Chunk overlap: 50 words

Each chunk retains its source document name and receives a unique
chunk ID.

The chunks will form the input units for the embedding and
semantic retrieval stages.

### Dataset Statistics

The initial processed knowledge base contains:

- Source documents: 4
- Total chunks: 62
- Chunk size: 500 words
- Chunk overlap: 50 words
- Average chunk length: 479.44 words
- Minimum chunk length: 28 words
- Maximum chunk length: 500 words

### Chunks by Source

| Source | Chunks |
|---|---:|
| autograd.txt | 21 |
| data.txt | 19 |
| optim.txt | 14 |
| nn.txt | 8 |
| Total | 62 |

### Retrieval Quality Check

A test query, "What is autograd and how does it work?", was used
to verify the baseline retrieval system.

The system successfully retrieved relevant content from
autograd.txt, with the top result containing the introductory
Autograd mechanics section.

A small amount of webpage interface text ("Rate this Page") still
remains in the extracted content. This was noted as a preprocessing
limitation rather than further modifying the source data at this
stage.

## Baseline Retrieval Evaluation

A baseline retrieval evaluation was performed using 8 questions covering
Autograd, Data, Optimizers, and Neural Networks.

Evaluation metric:
- Top-3 Retrieval Accuracy
- A retrieval is considered successful if the expected source document
  appears within the top 3 retrieved results.

Results:
- Total questions: 8
- Correct retrievals: 7
- Incorrect retrievals: 1
- Top-3 Retrieval Accuracy: 87.50%

The baseline successfully retrieved the expected source for 7 of the
8 evaluation questions.

The failed case was:

Question:
"How are neural network layers defined in PyTorch?"

Expected source:
nn.txt

Retrieved sources:
autograd.txt, autograd.txt, autograd.txt

This indicates that the baseline semantic retrieval system can retrieve
relevant documentation for most test queries, but has difficulty with
some queries related to neural network layers.

This result will be used as the baseline for subsequent retrieval
improvements.


## Failure Detection and Correction — Initial Implementation

### Objective
Extend the existing PyTorch documentation RAG assistant to identify
likely coding failures and suggest corrections grounded in retrieved
documentation.

### Implementation
- Reused the existing ChromaDB retrieval pipeline.
- Reused the local Llama 3.2 3B model through Ollama.
- Added preliminary static checks for missing gradient tracking and
  tensor concatenation shape compatibility.
- Updated the LLM prompt to separate the likely failure, cause,
  suggested correction, and limitations.
- Added a repeatable test script with three representative cases.

### Initial Observation
The first test used a tensor without `requires_grad=True` and called
`backward()`. The LLM did not identify the specific issue and instead
reported that the available context was insufficient.

### Improvement Hypothesis
Combining simple code-pattern checks with documentation retrieval and
LLM analysis may help the assistant identify known failures more
consistently.

### Evaluation Plan
Run the three test cases and record the static-check results and LLM
indicator results. Review the actual diagnoses and proposed corrections
manually before claiming that the system detects or fixes errors
accurately.

### Limitations
The current analyzer does not execute user code, verify corrections,
or guarantee that every detected pattern is an actual failure.
The preliminary evaluation is a smoke test, not a comprehensive
debugging benchmark.


## Retrieval Improvement Experiment

### Objective
Compare baseline semantic retrieval, query rewriting, pretrained
CrossEncoder reranking, and a combined query rewriting plus reranking
approach on the existing eight-question evaluation set.

### Methods
1. Baseline: retrieve documentation chunks using the original query
   and the existing embedding model.
2. Query rewriting: rewrite the question with the local LLM before
   retrieving documentation chunks.
3. Reranking: retrieve candidate chunks and reorder them using a
   pretrained CrossEncoder.
4. Combined: rewrite the query, retrieve candidates, and rerank them
   against the original question.

### Evaluation Metric
Top-3 source accuracy. A question is counted as correct when its
expected source document appears among the top three retrieved chunks.

### Results
- Baseline: 7/8 = 87.50%
- Query rewriting: 7/8 = 87.50%
- Pretrained CrossEncoder reranking: 7/8 = 87.50%
- Combined approach: 8/8 = 100.00%

### Main Observation
The combined method retrieved the expected source for the question
"How are neural network layers defined in PyTorch?" within its top
three results. The baseline, query rewriting alone, and reranking
alone did not retrieve nn.txt within their top three results for
this question.

### Interpretation
On this small evaluation set, the combined approach improved
Top-3 source accuracy by 12.5 percentage points compared with the
baseline. The individual methods did not improve the overall score.

### Limitations
- Only eight questions were evaluated.
- The metric measures expected-source retrieval, not answer correctness.
- The CrossEncoder was pretrained and was not fine-tuned for this project.
- More test questions and repeated evaluation are needed before drawing
  general conclusions.

### Output Artifact
evaluation/comparison_results.json
