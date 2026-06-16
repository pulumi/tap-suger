"""REST client handling, including SugerStream base class."""

from __future__ import annotations

import decimal
import typing as t

from singer_sdk.authenticators import OAuthAuthenticator, SingletonMeta
from singer_sdk.exceptions import FatalAPIError
from singer_sdk.helpers.jsonpath import extract_jsonpath
from singer_sdk.pagination import BaseAPIPaginator, SinglePagePaginator
from singer_sdk.streams import RESTStream

if t.TYPE_CHECKING:
    import requests
    from singer_sdk.helpers.types import Context

# Suger requests are scoped to a single organization. Per the official OAuth App
# example (GET https://api.suger.cloud/org/{org_id}/user) the path prefix is
# /org/{org_id}. Confirm the resource names (offer/entitlement/billing) against
# the authenticated Swagger at https://apidoc.suger.io.
DEFAULT_API_URL = "https://api.suger.cloud"
DEFAULT_TOKEN_URL = "https://apiv2.suger.cloud/oauth2/token"  # noqa: S105


class SugerAuthenticator(OAuthAuthenticator, metaclass=SingletonMeta):
    """OAuth 2.0 client-credentials authenticator for Suger.

    Suger deprecated API keys in favour of OAuth Apps. We exchange the OAuth App
    client id/secret for a 1-hour bearer JWT at the token endpoint, and the SDK
    transparently refreshes it when it expires. ``SingletonMeta`` keeps a single
    cached token shared across all streams.
    """

    @property
    def oauth_request_body(self) -> dict:
        """Return the form body for the client-credentials token request.

        ``resource`` is mandatory: it sets the JWT audience to the Suger API.
        """
        return {
            "grant_type": "client_credentials",
            "client_id": self.config["client_id"],
            "client_secret": self.config["client_secret"],
            "resource": self.config.get("api_url", DEFAULT_API_URL),
        }


class SugerStream(RESTStream):
    """Suger stream base class."""

    # Most Suger list endpoints return a bare JSON array. Override per-stream
    # (e.g. "$.entitlements[*]") once the response shape is confirmed.
    records_jsonpath = "$[*]"

    # Per-stream endpoint template. ``{organization_id}`` is filled from config.
    # e.g. "/org/{organization_id}/offer"
    endpoint: str = ""

    # If True, a 404 on this stream's endpoint is treated as "not available for
    # this org" and yields zero records instead of failing the run. Use for
    # optional resources whose availability varies by org/marketplace.
    tolerate_missing: bool = False

    @property
    def url_base(self) -> str:
        """Return the API URL root, configurable via tap settings."""
        return self.config.get("api_url", DEFAULT_API_URL)

    @property
    def path(self) -> str:
        """Return the request path, with the organization id substituted in."""
        return self.endpoint.format(organization_id=self.organization_id)

    @property
    def organization_id(self) -> str:
        """Return the Suger organization id from config."""
        return self.config["organization_id"]

    @property
    def authenticator(self) -> SugerAuthenticator:
        """Return the OAuth client-credentials authenticator.

        Returns:
            A token-caching OAuth authenticator instance.
        """
        return SugerAuthenticator(
            stream=self,
            auth_endpoint=self.config.get("token_url", DEFAULT_TOKEN_URL),
        )

    @property
    def http_headers(self) -> dict:
        """Return the http headers needed.

        Returns:
            A dictionary of HTTP headers.
        """
        return {
            "User-Agent": f"{self.tap_name}/{self._tap.plugin_version}",
            "Accept": "application/json",
        }

    def get_new_paginator(self) -> BaseAPIPaginator:
        """Create a new pagination helper instance.

        Suger list endpoints return the full collection in a single response, so
        we page exactly once. If a collection ever gets large enough to be capped
        server-side, switch to ``BaseOffsetPaginator`` and send ``limit``/
        ``offset`` in :meth:`get_url_params`.

        Returns:
            A single-page pagination helper.
        """
        return SinglePagePaginator()

    def get_url_params(
        self,
        context: Context | None,  # noqa: ARG002
        next_page_token: t.Any | None,  # noqa: ARG002, ANN401
    ) -> dict[str, t.Any]:
        """Return a dictionary of values to be used in URL parameterization.

        Args:
            context: The stream context.
            next_page_token: The next page token (unused; single page).

        Returns:
            A dictionary of URL query parameters.
        """
        return {}

    def get_records(self, context: Context | None) -> t.Iterable[dict]:
        """Yield records, tolerating a missing (404) endpoint when configured.

        Args:
            context: Stream partition or context dictionary.

        Yields:
            Records for this stream (none if the endpoint 404s and
            ``tolerate_missing`` is set).
        """
        try:
            yield from super().get_records(context)
        except FatalAPIError as exc:
            if self.tolerate_missing and "404" in str(exc):
                self.logger.warning(
                    "%s: endpoint not available for this org (404); skipping.",
                    self.name,
                )
                return
            raise

    def parse_response(self, response: requests.Response) -> t.Iterable[dict]:
        """Parse the response and return an iterator of result records.

        Args:
            response: The HTTP ``requests.Response`` object.

        Yields:
            Each record from the source.
        """
        yield from extract_jsonpath(
            self.records_jsonpath,
            input=response.json(parse_float=decimal.Decimal),
        )

    def post_process(
        self,
        row: dict,
        context: Context | None = None,  # noqa: ARG002
    ) -> dict | None:
        """As needed, append or transform raw data to match expected structure.

        Args:
            row: An individual record from the stream.
            context: The stream context.

        Returns:
            The updated record dictionary, or ``None`` to skip the record.
        """
        return row
