"""Tests for SIP-SecurityHub-Mapping module."""

import pytest


@pytest.mark.xfail
def test_that_you_wrote_tests():
    """Test that you wrote tests."""
    from textwrap import dedent

    assertion_string = dedent(
        """\
    No, you have not written tests.

    However, unless a test is run, the pytest execution will fail
    due to no tests or missing coverage. So, write a real test and
    then remove this!
    """
    )
    assert False, assertion_string


def test_sip_security_hub_mapping_importable():
    """Test sip_security_hub_mapping is importable."""
    import sip_security_hub_mapping  # noqa: F401
