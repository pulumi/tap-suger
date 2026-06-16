"""Stream type classes for tap-suger.

Field names mirror the live Suger API (camelCase). The marketplace/finance
detail finance cares about lives in nested ``info`` / ``metaInfo`` objects, which
we pass through untyped so nothing is lost and strict targets don't choke on
type/format edge cases. Notable nested fields:

  offer.metaInfo.salesforceOpportunityId  -> SFDC opportunity
  offer.info.paymentInstallments[]        -> {amount, chargeOn} installment schedule
  entitlement.info.invoicedAmount         -> amount invoiced
  entitlement.info.collectableAmount      -> amount due, net of partner fees
  entitlement.info.disbursedAmount        -> amount paid out to us
  entitlement.info.paymentInstallments[]  -> {amount, chargeOn} installment schedule

Incremental replication uses ``lastUpdateTime``.
"""

from __future__ import annotations

from singer_sdk import typing as th

from tap_suger.client import SugerStream

# Nested objects (info, metaInfo) carry marketplace-specific blobs that differ by
# partner. Pass them through untyped rather than enumerating every variant.
_PASSTHROUGH_OBJECT = th.ObjectType(additional_properties=True)


class OffersStream(SugerStream):
    """Marketplace offers.

    Answers "did the customer accept an offer, and when?" via ``status`` and the
    offer timeline. The SFDC opportunity is at ``metaInfo.salesforceOpportunityId``.
    """

    name = "offers"
    endpoint = "/org/{organization_id}/offer"
    records_jsonpath = "$[*]"
    primary_keys = ("id",)
    replication_key = "lastUpdateTime"

    schema = th.PropertiesList(
        th.Property("id", th.StringType, required=True, description="Offer id."),
        th.Property("name", th.StringType),
        th.Property("organizationID", th.StringType),
        th.Property("partner", th.StringType, description="AWS, AZURE, or GCP."),
        th.Property("partnerID", th.StringType),
        th.Property("service", th.StringType),
        th.Property("status", th.StringType, description="e.g. CREATED, ACCEPTED, EXPIRED."),
        th.Property("subStatus", th.StringType),
        th.Property("channelType", th.StringType),
        th.Property("offerType", th.StringType),
        th.Property("pricingType", th.StringType),
        th.Property("productType", th.StringType),
        th.Property("productID", th.StringType),
        th.Property("externalID", th.StringType),
        th.Property("contactIds", th.ArrayType(th.StringType)),
        th.Property("createdBy", th.StringType),
        th.Property("lastUpdatedBy", th.StringType),
        th.Property("creationTime", th.StringType, description="Offer creation timestamp."),
        th.Property("expireTime", th.StringType, description="Offer expiry timestamp."),
        th.Property(
            "lastUpdateTime",
            th.DateTimeType,
            description="Last modification timestamp (replication key).",
        ),
        th.Property(
            "info",
            _PASSTHROUGH_OBJECT,
            description="Offer detail incl. commitAmount, currency, paymentInstallments.",
        ),
        th.Property(
            "metaInfo",
            _PASSTHROUGH_OBJECT,
            description="Metadata incl. salesforceOpportunityId, createdByEmail.",
        ),
    ).to_dict()


class EntitlementsStream(SugerStream):
    """Entitlements for accepted offers.

    Carries the money and timeline. Amounts (invoiced / collectable / disbursed)
    and the installment schedule are nested under ``info``.
    """

    name = "entitlements"
    endpoint = "/org/{organization_id}/entitlement"
    records_jsonpath = "$[*]"
    primary_keys = ("id",)
    replication_key = "lastUpdateTime"

    schema = th.PropertiesList(
        th.Property("id", th.StringType, required=True, description="Entitlement id."),
        th.Property("name", th.StringType),
        th.Property("organizationID", th.StringType),
        th.Property("offerID", th.StringType, description="Source offer id."),
        th.Property("partner", th.StringType, description="AWS, AZURE, or GCP."),
        th.Property("partnerID", th.StringType),
        th.Property("service", th.StringType),
        th.Property("status", th.StringType),
        th.Property("externalStatus", th.StringType),
        th.Property("type", th.StringType),
        th.Property("buyerID", th.StringType),
        th.Property("externalBuyerID", th.StringType),
        th.Property("productID", th.StringType),
        th.Property("externalProductID", th.StringType),
        th.Property("externalID", th.StringType),
        th.Property("entitlementTermID", th.StringType),
        th.Property("startTime", th.StringType, description="Entitlement start."),
        th.Property("endTime", th.StringType, description="Entitlement end."),
        th.Property("creationTime", th.StringType),
        th.Property(
            "lastUpdateTime",
            th.DateTimeType,
            description="Last modification timestamp (replication key).",
        ),
        th.Property(
            "info",
            _PASSTHROUGH_OBJECT,
            description=(
                "Money + terms: invoicedAmount, collectableAmount, disbursedAmount, "
                "commitAmount, currency, paymentInstallments, commits, dimensions."
            ),
        ),
        th.Property("metaInfo", _PASSTHROUGH_OBJECT),
    ).to_dict()


# ---------------------------------------------------------------------------
# Supporting business entities.
#
# These use a minimal schema on purpose: the SDK keeps undeclared fields (they
# default to selected), so every real field still flows through to the target
# and can be modelled downstream in the data vault. They are marked
# ``tolerate_missing`` so a 404 (resource not enabled for this org) skips the
# stream instead of failing the run. Enrich the schemas / set a replication_key
# once the live shapes are confirmed.
# ---------------------------------------------------------------------------


class ProductsStream(SugerStream):
    """Product catalog / marketplace listings (dimension for offers & entitlements)."""

    name = "products"
    endpoint = "/org/{organization_id}/product"
    records_jsonpath = "$[*]"
    primary_keys = ("id",)
    replication_key = None
    tolerate_missing = True

    schema = th.PropertiesList(
        th.Property("id", th.StringType, description="Product id."),
        th.Property("name", th.StringType),
        th.Property("organizationID", th.StringType),
        th.Property("partner", th.StringType, description="AWS, AZURE, or GCP."),
        th.Property("info", _PASSTHROUGH_OBJECT),
        th.Property("metaInfo", _PASSTHROUGH_OBJECT),
    ).to_dict()


class BuyersStream(SugerStream):
    """Buyers / customers (the marketplace account the deal is with)."""

    name = "buyers"
    endpoint = "/org/{organization_id}/buyer"
    records_jsonpath = "$[*]"
    primary_keys = ("id",)
    replication_key = None
    tolerate_missing = True

    schema = th.PropertiesList(
        th.Property("id", th.StringType, description="Buyer id."),
        th.Property("name", th.StringType),
        th.Property("organizationID", th.StringType),
        th.Property("partner", th.StringType, description="AWS, AZURE, or GCP."),
        th.Property("info", _PASSTHROUGH_OBJECT),
        th.Property("metaInfo", _PASSTHROUGH_OBJECT),
    ).to_dict()


class AgreementsStream(SugerStream):
    """Marketplace agreements backing accepted offers."""

    name = "agreements"
    endpoint = "/org/{organization_id}/agreement"
    records_jsonpath = "$[*]"
    primary_keys = ("id",)
    replication_key = None
    tolerate_missing = True

    schema = th.PropertiesList(
        th.Property("id", th.StringType, description="Agreement id."),
        th.Property("organizationID", th.StringType),
        th.Property("partner", th.StringType, description="AWS, AZURE, or GCP."),
        th.Property("offerID", th.StringType),
        th.Property("info", _PASSTHROUGH_OBJECT),
        th.Property("metaInfo", _PASSTHROUGH_OBJECT),
    ).to_dict()


class InvoicesStream(SugerStream):
    """Invoices (where invoice/disbursement dates live when present)."""

    name = "invoices"
    endpoint = "/org/{organization_id}/invoice"
    records_jsonpath = "$[*]"
    primary_keys = ("id",)
    replication_key = None
    tolerate_missing = True

    schema = th.PropertiesList(
        th.Property("id", th.StringType, description="Invoice id."),
        th.Property("organizationID", th.StringType),
        th.Property("partner", th.StringType, description="AWS, AZURE, or GCP."),
        th.Property("entitlementID", th.StringType),
        th.Property("info", _PASSTHROUGH_OBJECT),
        th.Property("metaInfo", _PASSTHROUGH_OBJECT),
    ).to_dict()
