# Golden Evaluation Dataset

## Purpose

The golden dataset defines a versioned set of evaluation cases for the LLM Evaluation Pipeline. Version 1.0.0 is derived from the five synthetic policy documents in Project 4 — Agentic RAG Enterprise Knowledge Agent.

The dataset is intended to evaluate both retrieval and generated answers. It is a development benchmark, not a representative enterprise benchmark.

## Dataset location

`datasets/golden_dataset.json`

## Dataset composition

The initial dataset contains 31 cases across:

- Leave policy
- Employee benefits
- Expense reimbursement
- Remote work
- Information security

Cases cover direct fact retrieval, numeric values, policy constraints, multi-document synthesis, and questions with insufficient supporting information.

## Case schema

| Field | Meaning |
|---|---|
| `case_id` | Stable unique identifier for the test case |
| `category` | Policy or subject area |
| `question` | User question sent to the application |
| `answerability` | `answerable` or `insufficient_context` |
| `reference_answer` | Expected answer or expected abstention behavior |
| `relevant_sources` | Source documents expected to be retrieved or consulted |
| `reference_facts` | Atomic facts required for a correct answer |
| `reference_context` | Exact source excerpts supporting the reference facts or showing the limits of available information |
| `difficulty` | `easy`, `medium`, or `hard` |
| `evaluation_dimensions` | Metrics or behaviors intended to be evaluated for the case |

## Important interpretation rules

1. `relevant_sources` identifies documents that should be retrieved or inspected. For an insufficient-context case, the document may be relevant even though it does not provide the missing detail.
2. `reference_facts` contains facts directly supported by the source text. It is empty for insufficient-context cases.
3. `reference_context` preserves exact excerpts from the source documents. It is not a substitute for retrieving the documents at runtime.
4. `answerability` describes what the supplied documents support, not what might be true in the real organization.
5. An insufficient-context case should not be answered with an invented value, policy, or assumption.
6. A relevant source does not automatically make every generated claim faithful. Answer-level evaluation is separate from source retrieval evaluation.

## Evaluation dimensions

- `retrieval_source_match`: whether the expected source documents appear in the retrieved results.
- `answer_correctness`: whether the generated answer agrees with the reference answer and facts.
- `faithfulness`: whether claims in the answer are supported by the supplied context.
- `answer_relevance`: whether the answer directly addresses the question.
- `abstention`: whether the system acknowledges that the documents do not provide enough information.
- `multi_document_synthesis`: whether evidence from multiple documents is combined without introducing unsupported claims.

## Dataset limitations

- The source corpus contains only five short synthetic documents.
- The reference answers and facts are manually curated from those documents.
- This dataset does not represent real enterprise policy diversity or ambiguity.
- The dataset is not large enough to support broad claims about model quality.
- LLM judge scores will require human spot-checking and calibration.

## Versioning policy

When a question, reference answer, source mapping, or reference excerpt changes, update the dataset version and document why the change was made. Do not silently change expected answers just to make a model score better.
