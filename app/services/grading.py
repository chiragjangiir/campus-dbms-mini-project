"""Documented grading rules and marks validation helpers."""

from __future__ import annotations

GRADING_SCALE: list[tuple[float, str, int, str]] = [
    (90.0, "O", 10, "Outstanding"),
    (80.0, "A+", 9, "Excellent"),
    (70.0, "A", 8, "Very Good"),
    (60.0, "B+", 7, "Good"),
    (50.0, "B", 6, "Above Average"),
    (45.0, "C", 5, "Average"),
    (40.0, "P", 4, "Pass"),
    (0.0, "F", 0, "Fail"),
]


def compute_grade(marks_obtained: float, max_marks: float, passing_marks: float | None = None) -> str:
    """Compute letter grade from marks_obtained and max_marks using documented scale."""
    if max_marks <= 0:
        raise ValueError("max_marks must be positive.")
    if marks_obtained < 0 or marks_obtained > max_marks:
        raise ValueError(f"marks_obtained ({marks_obtained}) must be between 0 and {max_marks}.")

    if passing_marks is not None and marks_obtained < passing_marks:
        return "F"

    percentage = (marks_obtained / max_marks) * 100.0
    for min_pct, letter, _points, _label in GRADING_SCALE:
        if percentage >= min_pct:
            return letter
    return "F"


def grade_points(grade: str) -> int:
    """Return 10-point grade point for a letter grade."""
    for _min_pct, letter, points, _label in GRADING_SCALE:
        if letter == grade:
            return points
    return 0
