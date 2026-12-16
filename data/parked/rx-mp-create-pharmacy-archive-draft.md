# Archive draft: create an RX pharmacy from a Marketplace buyer

> **Read this first.** These are the isupply-thoth records to add once both branches are merged: RX `feature/create-pharmacy-from-mp-buyer` and MP `feature/create-rx-pharmacy-for-buyer`.
> **State:** drafted 2026-12-03 from the local commits RX `daeb011d2` and MP `546e31d55d`. Line numbers are from those commits, so confirm them against the merged code.
> **Next:** after the merge, add these edges to `docs/integration-map.md`, update the rx-backend and marketplace-backend records, and open a PR on thoth.

## New edges for `docs/integration-map.md`

| ID (proposed) | Kind | Path | Auth | Effect on the receiver | Sender | Receiver |
| --- | --- | --- | --- | --- | --- | --- |
| MP-RX-B1 | Browser redirect, signed link | `{RX_LANDLORD_URL}/landlord/pharmacies/create?payload=&signature=` | HMAC-SHA256 with the shared secret (MP `RX_LINK_SECRET`, RX `MARKETPLACE_LINK_SECRET`); expiry 30 min, checked only when the page opens | The RX landlord page opens prefilled with the buyer code (locked), name and phone | `mp:app/Services/Tenant/Integrations/Rx/RxPharmacyLinkService.php:40`, `mp:routes/web.php:854` | `rx:routes/landlord.php:72`, `rx:app/Services/Integration/MarketPlace/MarketPlaceBuyerLinkVerifier.php:22`, `:38` |
| RX-MP-R? (check) | REST | `GET api/v1/sync/rx/buyers/{code}` | `Api-Key` = MP `SYNC_API_KEY` (`check_custom_api_key`, now `hash_equals`) | Read only: the buyer's name, phone, and whether it is linked | `rx:app/Services/Integration/MarketPlace/Resources/RxBuyerResource.php:30` | `mp:routes/api/v1.php:122` |
| RX-MP-R? (link) | REST | `POST api/v1/sync/rx/buyers/{code}/link` with `{rx_base_url, rx_token}` | same | `buyer_data.rx_base_url` and `rx_token` stored, the buyer's ApiKey kept or created and returned; a repeat from the same URL is accepted, any other URL gets 409 | `rx:app/Services/Integration/MarketPlace/Resources/RxBuyerResource.php:64` | `mp:app/Services/Tenant/Integrations/Rx/RxPharmacyLinkService.php:117`, `mp:routes/api/v1.php:123` |

## Change to an existing edge
- **MP-RX-R1** (the REST fallback for order sync when Kafka is off). The auth cell changes:
  - Old: "RX requires Sanctum token plus `cashier`".
  - New: RX accepts a user token as before (Sanctum plus the cash-register check), or a token owned by the tenant `Pharmacy` with ability `marketplace-sync`.
  - A pharmacy token works only on `sync-mp-order`, `marketplace-order-to-purchases` and `sync/purchase/{mp_shipment_id}/status/{status}`, and orders synced with it go to that pharmacy.
  - Cite `rx:routes/api.php:88` and `rx:app/Http/Middleware/AuthenticateMarketplaceSync.php`.

## Business flow to add
**Onboarding a Marketplace buyer onto RX:**
1. MP staff with `manage_rx_sync-customers` click "Create RX pharmacy" on the buyer page.
2. RX staff with `manage_marketplace_sync` pick an existing tenant or fill in the new-tenant form, then the pharmacy fields.
3. RX checks everything first, then creates the pharmacy. For a new tenant, it's created through the template clone.
4. A queued listener links the pharmacy to MP and stores MP's API key.
5. The MP button becomes "Open in RX", which goes to the tenant's login page.

## Change impact index
- **MP `api/v1/sync/rx/buyers/*` or `check_custom_api_key`:** check RX `MarketPlaceSyncService`.
- **RX tenant API base URL shape (`{APP_URL}/{domain}/api/`) or the order-sync routes' auth:** check MP `buyer_data.rx_base_url` and `rx_token` users, MP-RX-R1, and the "Open in RX" link.
