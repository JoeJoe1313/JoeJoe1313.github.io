"""Configuration shared by all tests."""

import pytest

TEST_TYPES = {"unit", "integration", "claim", "local_integration"}


@pytest.hookimpl(tryfirst=True)
def pytest_collection_modifyitems(items):
    """Stop if a test doesn't say which type it is (see .claude/rules/testing.md)."""
    for item in items:
        types = TEST_TYPES & {mark.name for mark in item.iter_markers()}
        if len(types) != 1:
            raise pytest.UsageError(
                f"{item.nodeid} needs exactly one of these markers: "
                f"{', '.join(sorted(TEST_TYPES))}. Found: {sorted(types) or 'none'}."
            )
