"""Tests standard tap features using the built-in SDK tests library."""

from singer_sdk.testing import get_tap_test_class

from tap_suger.tap import TapSuger

SAMPLE_CONFIG = {
    "client_id": "DUMMY_CLIENT_ID",
    "client_secret": "DUMMY_CLIENT_SECRET",
    "organization_id": "DUMMY_ORG",
}


# Run standard built-in tap tests from the SDK. Tests that require a live
# connection use real credentials passed via TAP_SUGER_* environment variables
# (see tox.ini); offline tests (config schema, discovery) run without them.
TestTapSuger = get_tap_test_class(
    tap_class=TapSuger,
    config=SAMPLE_CONFIG,
)
