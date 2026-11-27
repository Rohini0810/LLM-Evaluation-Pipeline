# """Tests for the golden dataset loader."""

import copy
import json
from pathlib import Path

import pytest

from src.evaluation.dataset_loader import (
    DatasetValidationError,
    load_dataset,
)


DATASET_PATH = (
    Path(__file__).resolve().parents[1]
    / "datasets"
    / "golden_dataset.json"
)


def write_dataset(tmp_path, data):
    """Write a temporary JSON dataset for validation tests."""

    path = tmp_path / "test_dataset.json"
    path.write_text(
        json.dumps(data),
        encoding="utf-8",
    )
    return path


def load_raw_dataset():
    """Read the existing golden dataset as a dictionary."""

    return json.loads(DATASET_PATH.read_text(encoding="utf-8"))


def test_loads_golden_dataset():
    dataset = load_dataset(DATASET_PATH)

    assert dataset.dataset_version == "1.0.0"
    assert len(dataset.cases) == 31
    assert len(dataset.source_documents) == 5


def test_case_ids_are_unique():
    dataset = load_dataset(DATASET_PATH)

    case_ids = [case.case_id for case in dataset.cases]

    assert len(case_ids) == len(set(case_ids))


def test_answerability_distribution():
    dataset = load_dataset(DATASET_PATH)

    answerable = [
        case for case in dataset.cases
        if case.answerability == "answerable"
    ]

    insufficient = [
        case for case in dataset.cases
        if case.answerability == "insufficient_context"
    ]

    assert len(answerable) == 27
    assert len(insufficient) == 4


def test_case_contains_typed_reference_context():
    dataset = load_dataset(DATASET_PATH)

    case = next(
        case for case in dataset.cases
        if case.case_id == "LEAVE-001"
    )

    assert case.question == (
        "How many days of annual paid leave do employees receive?"
    )

    assert case.reference_context[0].source == "leave_policy.txt"
    assert "20 days" in case.reference_context[0].text


def test_rejects_duplicate_case_ids(tmp_path):
    data = load_raw_dataset()

    data["cases"][1]["case_id"] = data["cases"][0]["case_id"]

    path = write_dataset(tmp_path, data)

    with pytest.raises(
        DatasetValidationError,
        match="Duplicate case_id",
    ):
        load_dataset(path)


def test_rejects_unknown_source(tmp_path):
    data = load_raw_dataset()

    data["cases"][0]["relevant_sources"] = ["unknown_policy.txt"]

    path = write_dataset(tmp_path, data)

    with pytest.raises(
        DatasetValidationError,
        match="unknown relevant sources",
    ):
        load_dataset(path)


def test_rejects_answerable_case_without_facts(tmp_path):
    data = load_raw_dataset()

    data["cases"][0]["reference_facts"] = []

    path = write_dataset(tmp_path, data)

    with pytest.raises(
        DatasetValidationError,
        match="must contain reference_facts",
    ):
        load_dataset(path)


def test_rejects_insufficient_context_with_facts(tmp_path):
    data = load_raw_dataset()

    data["cases"][4]["reference_facts"] = [
        "An unsupported reference fact."
    ]

    path = write_dataset(tmp_path, data)

    with pytest.raises(
        DatasetValidationError,
        match="must have an empty reference_facts",
    ):
        load_dataset(path)


def test_rejects_malformed_json(tmp_path):
    path = tmp_path / "invalid.json"
    path.write_text("{ invalid json", encoding="utf-8")

    with pytest.raises(
        DatasetValidationError,
        match="Invalid JSON",
    ):
        load_dataset(path)