"""Suger tap class."""

from __future__ import annotations

from singer_sdk import Tap
from singer_sdk import typing as th

from tap_suger import streams


class TapSuger(Tap):
    """Singer tap for Suger cloud-marketplace data."""

    name = "tap-suger"

    config_jsonschema = th.PropertiesList(
        th.Property(
            "client_id",
            th.StringType(nullable=False),
            required=True,
            secret=True,
            title="OAuth Client ID",
            description=(
                "Suger OAuth App client id. Create an OAuth App at "
                "https://console.suger.io/settings?tab=api_client (API keys are "
                "deprecated). Used with client-credentials grant."
            ),
        ),
        th.Property(
            "client_secret",
            th.StringType(nullable=False),
            required=True,
            secret=True,
            title="OAuth Client Secret",
            description="Suger OAuth App client secret (shown only once at creation).",
        ),
        th.Property(
            "organization_id",
            th.StringType(nullable=False),
            required=True,
            title="Organization ID",
            description="Suger organization id that requests are scoped to.",
        ),
        th.Property(
            "api_url",
            th.StringType(nullable=False),
            default="https://api.suger.cloud",
            title="API URL",
            description="Base URL for the Suger API (also the OAuth token audience).",
        ),
        th.Property(
            "token_url",
            th.StringType(nullable=False),
            default="https://apiv2.suger.cloud/oauth2/token",
            title="OAuth Token URL",
            description="OAuth 2.0 client-credentials token endpoint.",
        ),
        th.Property(
            "start_date",
            th.DateTimeType(nullable=True),
            title="Start Date",
            description="Earliest record datetime to sync (ISO 8601).",
        ),
        additional_properties=False,
    ).to_dict()

    def discover_streams(self) -> list[streams.SugerStream]:
        """Return a list of discovered streams.

        Returns:
            A list of Suger streams.
        """
        return [
            streams.OffersStream(self),
            streams.EntitlementsStream(self),
            streams.ProductsStream(self),
            streams.BuyersStream(self),
            streams.AgreementsStream(self),
            streams.InvoicesStream(self),
        ]


if __name__ == "__main__":
    TapSuger.cli()
