import pytest


def bug(bug_id: str, summary: str):
    """Mark a test that exposes a logged defect. strict=True: if the defect is fixed the test
    XPASSes and the suite turns red, so the marker is removed and the test guards the fix."""
    return pytest.mark.xfail(reason=f"{bug_id}: {summary}", strict=True)
