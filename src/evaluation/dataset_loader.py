#"""Load and validate golden evaluation datasets."""
#Why are we using dataclasses?
#The JSON file contains raw data. The loader converts it into typed Python objects.

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


class DatasetValidationError(ValueError):
    """Raised when an evaluation dataset is invalid."""


@dataclass(frozen=True, slots=True)
class ReferenceContext:
    """A supporting excerpt from a source document."""

    source: str
    text: str


@dataclass(frozen=True, slots=True)
class EvaluationCase:
    """A single question and its expected evaluation behavior."""

    case_id: str
    category: str
    question: str
    answerability: str
    reference_answer: str
    relevant_sources: tuple[str, ...]
    reference_facts: tuple[str, ...]
    reference_context: tuple[ReferenceContext, ...]
    difficulty: str
    evaluation_dimensions: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class EvaluationDataset:
    """A complete, versioned evaluation dataset."""

    dataset_name: str
    dataset_version: str
    description: str
    source_project: str
    source_repository: str
    source_documents: tuple[str, ...]
    cases: tuple[EvaluationCase, ...]


def _require_string(value: Any, field: str) -> str:
    """Ensure a value is a non-empty string."""

    if not isinstance(value, str) or not value.strip():
        raise DatasetValidationError(
            f"'{field}' must be a non-empty string."
        )

    return value.strip()


def _require_string_list(
    value: Any,
    field: str,
    *,
    allow_empty: bool = False,
) -> tuple[str, ...]:
    """Ensure a value is a list of non-empty strings."""

    if not isinstance(value, list):
        raise DatasetValidationError(
            f"'{field}' must be a list."
        )

    if not allow_empty and not value:
        raise DatasetValidationError(
            f"'{field}' cannot be empty."
        )

    result = tuple(
        _require_string(item, f"{field}[{index}]")
        for index, item in enumerate(value)
    )

    if len(result) != len(set(result)):
        raise DatasetValidationError(
            f"'{field}' contains duplicate values."
        )

    return result


def _require_object(value: Any, field: str) -> dict:
    """Ensure a value is a JSON object."""

    if not isinstance(value, dict):
        raise DatasetValidationError(
            f"'{field}' must be a JSON object."
        )

    return value


def _parse_reference_context(
    raw_context: Any,
    case_id: str,
    source_documents: set[str],
    relevant_sources: set[str],
) -> tuple[ReferenceContext, ...]:
    """Validate and parse supporting source excerpts."""

    if not isinstance(raw_context, list) or not raw_context:
        raise DatasetValidationError(
            f"{case_id}: reference_context must be a non-empty list."
        )

    parsed_context = []

    for index, item in enumerate(raw_context):
        item = _require_object(
            item,
            f"{case_id}.reference_context[{index}]",
        )

        source = _require_string(
            item.get("source"),
            f"{case_id}.reference_context[{index}].source",
        )

        text = _require_string(
            item.get("text"),
            f"{case_id}.reference_context[{index}].text",
        )

        if source not in source_documents:
            raise DatasetValidationError(
                f"{case_id}: unknown context source '{source}'."
            )

        if source not in relevant_sources:
            raise DatasetValidationError(
                f"{case_id}: context source '{source}' is not listed "
                "in relevant_sources."
            )

        parsed_context.append(
            ReferenceContext(source=source, text=text)
        )

    return tuple(parsed_context)


def _parse_case(
    raw_case: Any,
    index: int,
    known_sources: set[str],
) -> EvaluationCase:
    """Validate and parse one evaluation case."""

    raw_case = _require_object(raw_case, f"cases[{index}]")

    required_fields = {
        "case_id",
        "category",
        "question",
        "answerability",
        "reference_answer",
        "relevant_sources",
        "reference_facts",
        "reference_context",
        "difficulty",
        "evaluation_dimensions",
    }

    missing = required_fields - raw_case.keys()

    if missing:
        raise DatasetValidationError(
            f"cases[{index}] is missing fields: {sorted(missing)}"
        )

    case_id = _require_string(
        raw_case["case_id"],
        f"cases[{index}].case_id",
    )

    category = _require_string(
        raw_case["category"],
        f"{case_id}.category",
    )

    question = _require_string(
        raw_case["question"],
        f"{case_id}.question",
    )

    answerability = _require_string(
        raw_case["answerability"],
        f"{case_id}.answerability",
    )

    reference_answer = _require_string(
        raw_case["reference_answer"],
        f"{case_id}.reference_answer",
    )

    difficulty = _require_string(
        raw_case["difficulty"],
        f"{case_id}.difficulty",
    )

    if answerability not in {"answerable", "insufficient_context"}:
        raise DatasetValidationError(
            f"{case_id}: unsupported answerability '{answerability}'."
        )

    if difficulty not in {"easy", "medium", "hard"}:
        raise DatasetValidationError(
            f"{case_id}: unsupported difficulty '{difficulty}'."
        )

    relevant_sources = _require_string_list(
        raw_case["relevant_sources"],
        f"{case_id}.relevant_sources",
    )

    unknown_sources = set(relevant_sources) - known_sources

    if unknown_sources:
        raise DatasetValidationError(
            f"{case_id}: unknown relevant sources: "
            f"{sorted(unknown_sources)}"
        )

    reference_facts = _require_string_list(
        raw_case["reference_facts"],
        f"{case_id}.reference_facts",
        allow_empty=True,
    )

    if answerability == "answerable" and not reference_facts:
        raise DatasetValidationError(
            f"{case_id}: answerable cases must contain reference_facts."
        )

    if answerability == "insufficient_context" and reference_facts:
        raise DatasetValidationError(
            f"{case_id}: insufficient_context cases must have "
            "an empty reference_facts list."
        )

    reference_context = _parse_reference_context(
        raw_case["reference_context"],
        case_id,
        known_sources,
        set(relevant_sources),
    )

    evaluation_dimensions = _require_string_list(
        raw_case["evaluation_dimensions"],
        f"{case_id}.evaluation_dimensions",
    )

    return EvaluationCase(
        case_id=case_id,
        category=category,
        question=question,
        answerability=answerability,
        reference_answer=reference_answer,
        relevant_sources=relevant_sources,
        reference_facts=reference_facts,
        reference_context=reference_context,
        difficulty=difficulty,
        evaluation_dimensions=evaluation_dimensions,
    )


def load_dataset(path: str | Path) -> EvaluationDataset:
    """
    Load a JSON evaluation dataset and validate its contents.

    Args:
        path: Path to the golden dataset JSON file.

    Returns:
        A validated EvaluationDataset object.

    Raises:
        FileNotFoundError: If the dataset file does not exist.
        DatasetValidationError: If JSON or dataset validation fails.
    """

    dataset_path = Path(path)

    try:
        raw_data = json.loads(
            dataset_path.read_text(encoding="utf-8")
        )
    except json.JSONDecodeError as exc:
        raise DatasetValidationError(
            f"Invalid JSON in '{dataset_path}': {exc}"
        ) from exc

    raw_data = _require_object(raw_data, "dataset")

    required_fields = {
        "dataset_name",
        "dataset_version",
        "description",
        "source_project",
        "source_repository",
        "source_documents",
        "cases",
    }

    missing = required_fields - raw_data.keys()

    if missing:
        raise DatasetValidationError(
            f"Dataset is missing fields: {sorted(missing)}"
        )

    dataset_name = _require_string(
        raw_data["dataset_name"],
        "dataset_name",
    )

    dataset_version = _require_string(
        raw_data["dataset_version"],
        "dataset_version",
    )

    description = _require_string(
        raw_data["description"],
        "description",
    )

    source_project = _require_string(
        raw_data["source_project"],
        "source_project",
    )

    source_repository = _require_string(
        raw_data["source_repository"],
        "source_repository",
    )

    source_documents = _require_string_list(
        raw_data["source_documents"],
        "source_documents",
    )

    known_sources = set(source_documents)

    raw_cases = raw_data["cases"]

    if not isinstance(raw_cases, list) or not raw_cases:
        raise DatasetValidationError(
            "'cases' must be a non-empty list."
        )

    cases = tuple(
        _parse_case(case, index, known_sources)
        for index, case in enumerate(raw_cases)
    )

    case_ids = [case.case_id for case in cases]

    if len(case_ids) != len(set(case_ids)):
        raise DatasetValidationError(
            "Duplicate case_id values found in the dataset."
        )

    return EvaluationDataset(
        dataset_name=dataset_name,
        dataset_version=dataset_version,
        description=description,
        source_project=source_project,
        source_repository=source_repository,
        source_documents=source_documents,
        cases=cases,
    )