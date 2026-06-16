# tap-suger

Singer tap for [Suger](https://www.suger.io/), built with the [Meltano Singer SDK](https://sdk.meltano.com).

It extracts cloud-marketplace data (AWS / Azure / GCP) from the Suger REST API so
finance can track offers and payments:

- **Offers** — did the customer accept an offer, and when? (`status`, timeline; the
  SFDC opportunity is at `metaInfo.salesforceOpportunityId`).
- **Entitlements** — for accepted offers: start/end dates plus the money, nested under
  `info` (`invoicedAmount`, `collectableAmount`, `disbursedAmount`, `paymentInstallments`).
- **Products** & **Buyers** — product catalog and customer dimensions to join against.
- **Agreements** & **Invoices** — marketplace agreements and invoices (synced when the
  endpoints are enabled for your org; skipped otherwise).

Marketplace-specific detail is ingested as raw JSON in the `info` / `metaInfo` objects
and is meant to be unnested downstream (e.g. in dbt / a data warehouse), keeping the tap
faithful to the source.

## Capabilities

- `catalog`
- `state`
- `discover`
- `about`
- `stream-maps`

## Streams

| Stream | Endpoint | Replication |
| --- | --- | --- |
| `offers` | `/org/{organization_id}/offer` | incremental (`lastUpdateTime`) |
| `entitlements` | `/org/{organization_id}/entitlement` | incremental (`lastUpdateTime`) |
| `products` | `/org/{organization_id}/product` | full table |
| `buyers` | `/org/{organization_id}/buyer` | full table |
| `agreements` | `/org/{organization_id}/agreement` | full table |
| `invoices` | `/org/{organization_id}/invoice` | full table |

> `agreements` and `invoices` are optional: if the endpoint is not enabled for your org
> (HTTP 404) the stream is skipped instead of failing the run. The `products`, `buyers`,
> `agreements` and `invoices` streams declare a minimal schema on purpose — the SDK keeps
> undeclared fields, so every field still flows through for downstream modelling.

## Settings

| Setting | Required | Default | Description |
| --- | --- | --- | --- |
| `client_id` | yes | — | Suger OAuth App client id. |
| `client_secret` | yes | — | Suger OAuth App client secret (shown only once). |
| `organization_id` | yes | — | Suger organization id requests are scoped to. |
| `api_url` | no | `https://api.suger.cloud` | Base URL for the Suger API (also the OAuth token audience). |
| `token_url` | no | `https://apiv2.suger.cloud/oauth2/token` | OAuth 2.0 token endpoint. |
| `start_date` | no | — | Earliest record datetime to sync (ISO 8601). |

A full list of supported settings is available by running `tap-suger --about`.

### Authentication

Suger deprecated API keys in favour of **OAuth Apps**. Create one at
[console.suger.io/settings?tab=api_client](https://console.suger.io/settings?tab=api_client)
→ *OAuth Apps* → **+ New OAuth App**, with at least `VIEWER` access. Store the
**Client ID** and **Client Secret** — the secret is shown only once.

The tap uses the OAuth 2.0 **client-credentials** grant: it POSTs
`grant_type=client_credentials` + `client_id` + `client_secret` +
`resource=<api_url>` to `token_url`, receives a 1-hour bearer JWT, and sends it as
`Authorization: Bearer <token>` (refreshing automatically when it expires).

## Installation

Install from source with [uv](https://docs.astral.sh/uv/):

```bash
uv sync
```

## Usage

Set credentials in a local `.env` (copy `.env.example`), then:

```bash
# Inspect config schema and capabilities
uv run tap-suger --about

# Run discovery
uv run tap-suger --discover > catalog.json

# Sync to stdout (Singer messages)
uv run tap-suger --config .env.json

# End-to-end via Meltano
meltano install
meltano run tap-suger target-jsonl
```

## Exploring the API

To inspect a resource directly (e.g. when adding a new stream or checking field
names against the live API):

```bash
# 1. get a token
TOKEN=$(curl -s -X POST https://apiv2.suger.cloud/oauth2/token \
  -d grant_type=client_credentials \
  -d client_id="$TAP_SUGER_CLIENT_ID" \
  -d client_secret="$TAP_SUGER_CLIENT_SECRET" \
  -d resource=https://api.suger.cloud | python3 -c 'import sys,json;print(json.load(sys.stdin)["access_token"])')
# 2. call a resource (e.g. entitlements)
curl -H "Authorization: Bearer $TOKEN" \
  "https://api.suger.cloud/org/$TAP_SUGER_ORGANIZATION_ID/entitlement" | head -c 800
```

The interactive API reference is at <https://apidoc.suger.io>.

## Developing

```bash
uv sync
uv run pytest
uv run tap-suger --about
```

Built with the [Meltano Singer SDK](https://sdk.meltano.com).
