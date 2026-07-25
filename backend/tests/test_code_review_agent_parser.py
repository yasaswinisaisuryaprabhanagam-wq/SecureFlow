"""Tests for Code Review Agent output parser."""

import json

import pytest

from app.agents.code_review_parser import CodeReviewParseError, parse_code_review_agent_output


def _valid_output_json() -> str:
    return json.dumps({
        "summary": "Review completed.",
        "review_scope": {
            "diff_files_reviewed": ["file.py"],
            "artifacts_reviewed": ["planning_draft"],
            "lines_changed_summary": "1 file, 5 added",
            "limitations": [],
        },
        "overall_assessment": {
            "risk_level": "low",
            "rationale": "No issues found.",
        },
        "findings": [],
        "acceptance_criteria_alignment": [],
        "development_plan_alignment": {
            "status": "aligned",
            "matched_items": [],
            "missing_items": [],
            "extra_scope_detected": [],
        },
        "security_review_alignment": {
            "status": "aligned",
            "addressed_security_items": [],
            "missing_security_items": [],
            "new_security_concerns": [],
        },
        "test_assessment": {
            "status": "adequate",
            "tests_observed_in_diff": [],
            "missing_tests": [],
            "recommended_tests": [],
        },
        "review_checklist": {
            "correctness": "pass",
            "security": "pass",
            "tests": "pass",
            "maintainability": "pass",
            "scope_control": "pass",
        },
        "required_before_merge": [],
        "recommended_followups": [],
        "human_review_notes": [],
    })


def test_parse_valid_json():
    result = parse_code_review_agent_output(_valid_output_json())
    assert result.summary == "Review completed."


def test_parse_fenced_json():
    raw = f"```json\n{_valid_output_json()}\n```"
    result = parse_code_review_agent_output(raw)
    assert result.summary == "Review completed."


def test_parse_json_with_surrounding_text():
    raw = f"Here is the review:\n{_valid_output_json()}\nEnd of review."
    result = parse_code_review_agent_output(raw)
    assert result.summary == "Review completed."


def test_empty_input_raises():
    with pytest.raises(CodeReviewParseError, match="Empty"):
        parse_code_review_agent_output("")


def test_whitespace_only_raises():
    with pytest.raises(CodeReviewParseError, match="Empty"):
        parse_code_review_agent_output("   \n  ")


def test_invalid_json_raises():
    with pytest.raises(CodeReviewParseError):
        parse_code_review_agent_output("not json at all")


def test_wrong_schema_raises():
    with pytest.raises(CodeReviewParseError, match="Schema validation"):
        parse_code_review_agent_output('{"wrong": "schema"}')


def test_missing_required_field_raises():
    data = json.loads(_valid_output_json())
    del data["summary"]
    with pytest.raises(CodeReviewParseError, match="Schema validation"):
        parse_code_review_agent_output(json.dumps(data))
