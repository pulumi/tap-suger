# tap-suger

Singer tap for [Suger](https://www.suger.io/), built with the [Meltano Singer SDK](https://sdk.meltano.com).

It extracts cloud-marketplace **offers, entitlements, and payments** (AWS / Azure / GCP)
from the Suger REST API so finance can track:

- **Offers** — did the customer accept an offer, and when? (status, accept/signature
  date, SFDC opportunity).
- **Entitlements** — for accepted offers: start/end dates, installment schedule,
  invoiced amount, invoice date, collectable amount (net of partner fees), disbursed
  amount, and disbursement date.
- **Disbursements** — invoice & payment events (only if Suger exposes them separately
  from entitlements).

## Capabilities

- `catalog`
- `state`
- `discover`
- `about`
- `stream-maps`

## Streams

| Stream | Endpoint (confirm vs. spec) | Replication key |
| --- | --- | --- |
| `offers` | `/v1/organization/{organization_id}/offer` | `updated_at` |
| `entitlements` | `/v1/organization/{organization_id}/entitlement` | `updated_at` |
| `disbursements` | `/v1/organization/{organization_id}/billing` | `updated_at` |

> ⚠️ The endpoint paths, response field names, and pagination scheme are **placeholders
> derived from the public Suger docs** and must be confirmed against the authenticated
> OpenAPI spec (see *Confirming the API surface* below) before a production sync.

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

## Confirming the API surface

The endpoint paths and field names in `tap_suger/streams.py` are placeholders. To pin
them to the real API, capture the authenticated OpenAPI spec:

```bash
# 1. get a token
TOKEN=$(curl -s -X POST https://apiv2.suger.cloud/oauth2/token \
  -d grant_type=client_credentials \
  -d client_id="$TAP_SUGER_CLIENT_ID" \
  -d client_secret="$TAP_SUGER_CLIENT_SECRET" \
  -d resource=https://api.suger.cloud | python3 -c 'import sys,json;print(json.load(sys.stdin)["access_token"])')
# 2. call the API
curl -H "Authorization: Bearer $TOKEN" https://api.suger.cloud/openapi.json
```

or export it from the live Swagger at <https://apidoc.suger.io>, then reconcile each
stream's `endpoint`, `records_jsonpath`, `replication_key`, and schema fields.

## Developing

```bash
uv sync
uv run pytest
uv run tap-suger --about
```

Built with the [Meltano Singer SDK](https://sdk.meltano.com).
