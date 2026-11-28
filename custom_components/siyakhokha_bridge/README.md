# Siyakhokha Bridge (Home Assistant custom integration)

<p align="center">
  <img src="./logo_banner.png" alt="Siyakhokha Bridge" width="220" />
</p>

<p align="center">
  <img src="./favicon.ico" alt="Siyakhokha favicon" width="32" />
</p>

## Dashboard Preview

Visual preview from the included dashboard examples:

<table>
  <tr>
    <td><img src="../../examples/screenshots/siyakhokha_dashboard1.png" alt="Siyakhokha dashboard preview 1" /></td>
    <td><img src="../../examples/screenshots/siyakhokha_dashboard2.png" alt="Siyakhokha dashboard preview 2" /></td>
  </tr>
  <tr>
    <td><img src="../../examples/screenshots/siyakhokha_dashboard3.png" alt="Siyakhokha dashboard preview 3" /></td>
    <td><img src="../../examples/screenshots/siyakhokha_dashboard4.png" alt="Siyakhokha dashboard preview 4" /></td>
  </tr>
  <tr>
    <td><img src="../../examples/screenshots/siyakhokha_dashboard5.png" alt="Siyakhokha dashboard preview 5" /></td>
    <td><img src="../../examples/screenshots/prepaid_meter_dashboard1.png" alt="Prepaid meter dashboard preview" /></td>
  </tr>
</table>

For the complete screenshot walkthrough and replication docs, see `../../examples/README.md`.

This integration reads Siyakhokha sensor data through the current **mobile JSON API**. It exposes
bill, balance, profile, payment, debit-order, and batch-order data as Home Assistant entities while
keeping the ASP.NET portal session lazy and outside normal polling.

It also supports once-off batch payment and single debit-order submission through explicit Home
Assistant service calls.

## How it talks to Siyakhokha

The current API is authenticated with HTTP **Basic auth** and can be inspected at:

- Swagger UI: `https://siyakhokha.ekurhuleni.gov.za/swagger`
- Swagger 2.0 JSON: `https://siyakhokha.ekurhuleni.gov.za/swagger/docs/v1`

| Call | Purpose |
|---|---|
| `GET /api/mobile/customer` | validate credentials and load the customer profile |
| `GET /api/mobile/latestaccounts` | linked account display data, current balance, and due date |
| `GET /api/mobile/accounts` | richer linked-account data and stable internal account IDs |
| `GET /api/mobile/billlist?AccountNo=` | bill history and `downloadLink` tokens |
| `GET /api/mobile/getpaymenthistory` | combined payment, debit-order, batch, EFT, and Masterpass history |

The integration fetches the combined payment-history response once per refresh and splits it into
the existing `payment_history`, `debit_orders`, and `batch_orders` dashboard models. It does not
bootstrap an HTML `q` token and does not call the obsolete `LoadPaymentHistoryMobile`, `LoadOrders`,
or `LoadBatchOrders` routes. Debit-order choices used by routine polling are also built from JSON;
normal polling never logs into the portal or parses a portal form.

A single ASP.NET portal session is created lazily only for features whose current JSON alternatives
do not work reliably:

- **PDF download** — `GET /Report/GenerateBill?q=<downloadLink>`. Since a token can already contain
  percent encoding, the client decodes and URL-encodes it exactly once.
- **Payment/debit-order submission** — the `submit_batch_payment` and
  `submit_single_debit_order` services load current anti-CSRF/form context only when explicitly
  requested.

Normalized Home Assistant history attributes never expose the upstream full bank-account number;
only masked and summary bank details are retained.

## Files to copy into Home Assistant

Copy this folder into your HA config directory:

- `custom_components/siyakhokha_bridge`

Example destination:

- `/config/custom_components/siyakhokha_bridge`

## Add integration

1. Restart Home Assistant.
2. Go to **Settings -> Devices & Services -> Add Integration**.
3. Search for **Siyakhokha Bridge**.
4. Enter:
   - Username
   - Password
   - Base URL (default already set)
   - Refresh interval (minutes)

The integration then logs in and **auto-discovers all municipal accounts linked to your Siyakhokha login**:

- One account → selected automatically.
- Multiple accounts → a dropdown lets you pick which one this entry should bind to.

Refresh interval supports short testing windows and long production windows:

- Minimum: `30` minutes
- Maximum: `44640` minutes (31 days)

Examples:

- Hourly: `60`
- Every 6 hours: `360`
- Daily: `1440`
- Weekly: `10080`
- Monthly: `43200` (30 days) or `44640` (31 days)

You can change the interval, credentials, base URL, account binding, and tariff settings later without
deleting the integration:

- `Settings -> Devices & Services -> Siyakhokha Bridge -> Configure`

## Entities created

### Billing
- `sensor.latest_bill_amount`
- `sensor.latest_bill_date`
- `sensor.latest_bill_pdf_url`
- `sensor.last_batch_submit_status`

### Live Balance (new in 0.2.0)
Sourced from `/api/mobile/latestaccounts` — this is the **current outstanding balance** as the portal sees it,
distinct from `sensor.latest_bill_amount` which reflects the most-recent statement.

- `sensor.current_balance` — live portal balance (negative = credit, zero = settled, positive = due)
- `sensor.balance_due_date`
- `sensor.next_debit_run_date` — not exposed by the mobile API; remains `None` (would require the portal session)

### Customer Profile (diagnostic, new in 0.2.0)
Sourced from `/api/mobile/customer` (attached to each linked account). Marked as `EntityCategory.DIAGNOSTIC`.

- `sensor.account_description`
- `sensor.account_holder`
- `sensor.customer_name`
- `sensor.customer_email`
- `sensor.customer_phone`
- `sensor.customer_address`

### Tariff (manual refresh)
- `sensor.tariff_status`
- `sensor.tariff_last_refresh`
- `sensor.tariff_source_document`
- `sensor.tariff_a2_block_0_50_excl`
- `sensor.tariff_a2_block_0_50_incl`

### Buttons
- `button.refresh_bills`
- `button.open_latest_downloadable_bill`

`sensor.latest_bill_amount` attributes include:

- `bills`
- `payment_history`
- `debit_orders`
- `batch_orders`
- `last_batch_submit_response`
- `accounts` (all linked accounts discovered)
- `account_info` (full profile of the bound account)
- `current_balance`, `balance_due_date`, `balance_next_run_date` (mirrors of the live-balance sensors)

> **Sign convention:** all balance/amount sensors preserve the upstream sign verbatim. Negative is in credit,
> positive is owing, zero is settled. Dashboard colours follow the same convention (green / cyan / red).
> Account numbers are never masked.

## PDF viewing and download URL

Bill PDFs are cached privately under the Home Assistant config folder in
`siyakhokha_bridge/<entry_id>/` and are only served to signed-in users.

For each bill row attribute:

- `DownloadAvailable`: `true/false`
- `HaPdfUrl`: signed Home Assistant link to the cached PDF (use this in dashboards)
- `LocalPdfUrl`: same as `HaPdfUrl`, kept for existing dashboards
- `PortalPdfUrl`: direct Siyakhokha portal URL (requires a portal login)

The underlying route is `/api/siyakhokha_bridge/<entry_id>/<IdentificationNumber>.pdf`,
and `/api/siyakhokha_bridge/<entry_id>/latest.pdf` returns the newest bill. Signed links
work in a plain `<a href>` and expire two days after the next scheduled refresh.

The `Latest Bill PDF URL` sensor state holds the unsigned route.
`latest_downloadable_pdf_url` holds the signed link for quick access.

`latest_downloadable_portal_pdf_url` is exposed for direct portal links.

`last_batch_submit_response` is exposed in sensor attributes for payment submit diagnostics.

`batch_orders` is exposed in sensor attributes and is derived from the batch rows in the combined
`/api/mobile/getpaymenthistory` response.

Use this to verify submitted once-off batch payments and their latest statuses.

Releases before 0.3.2 stored PDFs in `www/siyakhokha_bridge/`, which Home Assistant serves
without authentication at `/local/`. On startup the integration deletes those PDFs and removes
the folder if it is empty. Removing the integration entry also deletes its private PDF cache.

`button.open_latest_downloadable_bill` creates a persistent notification with a clickable PDF link.

### When a statement has no PDF

The Siyakhokha portal now serves printable PDFs for credit accounts too, and the integration downloads them automatically. On rare occasions the API may still return `DownloadLink: "UNPAYABLE"` for a row — typically a transient portal issue — in which case no PDF is fetched.

In the dashboards these rare rows show `—` in the Local PDF and Portal PDF columns. The row data (date, amount, identifier) is still available in `sensor.latest_bill_amount` attributes.

## Dashboard example

A complete example dashboard is available in the repository root:

- `examples/siyakhokha-dashboard.yaml`
- Full dashboard + prepaid replication guide: `examples/README.md`

This is an optional reference you can adapt to your own Lovelace setup.

### Dashboard dependencies

The example dashboard requires these custom cards/resources:

- [Mushroom Cards](https://github.com/piitaya/lovelace-mushroom)
  - `custom:mushroom-chips-card`
  - `custom:mushroom-template-card`
  - `custom:mushroom-title-card`
- [card-mod](https://github.com/thomasloven/lovelace-card-mod)
  - used for custom style blocks (`card_mod`)

Install them via HACS Frontend before importing the example dashboard.

## Service

Manual refresh service:

- `siyakhokha_bridge.refresh`

Optional service data:

- `entry_id`: refresh only one config entry

Once-off batch payment service:

- `siyakhokha_bridge.submit_batch_payment`

Required fields:

- `entry_id`
- `account_numbers` (list)
- `amounts` (list, same order as account_numbers)
- `confirm` (must be `true`)

Single debit-order service:

- `siyakhokha_bridge.submit_single_debit_order`

Required fields:

- `entry_id`
- `bank_account_id`
- `account_id`
- `amount`
- `strike_day`
- `start_date` (`YYYY/MM/DD`)
- `confirm` (must be `true`)

Optional fields:

- `is_recurring` (default `false`)
- `dry_run` (default `true`)

Safety note:

- Keep `dry_run: true` while testing. Set `dry_run: false` only when you intend to submit.

Important:

- Always use UI/service-call confirmation before executing payments.
- Once submitted to Siyakhokha, payments may not be reversible.

## Options (post-setup)

You can edit any setting after installation without deleting/re-adding the integration:

- `Settings -> Devices & Services -> Siyakhokha Bridge -> Configure`

Editable fields:

- Username and password (re-validated against the portal on save)
- Bound account number (re-checked against your linked accounts)
- Base URL
- Polling interval (`30` to `44640` minutes)
- Tariff auto-refresh on/off
- Tariff refresh interval (hours)

## Simple bills grid in Lovelace

Use a markdown card and render bill list from sensor attributes:

```yaml
type: markdown
title: Siyakhokha Bills
content: >
  {% set bills = state_attr('sensor.latest_bill_amount', 'bills') or [] %}
  | Bill Date | Amount (R) | Ref |
  |---|---:|---|
  {% for b in bills[:10] %}
  | {{ b.BillDate }} | {{ '%.2f'|format(b.BillAmount|float) }} | {{ b.IdentificationNumber }} |
  {% endfor %}
```

Including a PDF link column:

```yaml
type: markdown
title: Siyakhokha Bills (with PDF)
content: >
  {% set bills = state_attr('sensor.latest_bill_amount', 'bills') or [] %}
  | Bill Date | Amount (R) | PDF |
  |---|---:|---|
  {% for b in bills[:10] %}
  | {{ b.BillDate }} | {{ '%.2f'|format(b.BillAmount|float) }} |
{% if b.HaPdfUrl %}[Open PDF]({{ b.HaPdfUrl }}){% else %}Not available{% endif %} |
  {% endfor %}
```

## Credits

Special thanks to **Heinz Meulke** ([tomatensaus](https://github.com/tomatensaus)):

- [DeyeSolarDesktop](https://github.com/tomatensaus/DeyeSolarDesktop)
- [Prepaid_electricity_meter.md](https://github.com/tomatensaus/DeyeSolarDesktop/blob/main/Prepaid_electricity_meter.md)

The prepaid meter/tracker flow documented in this repository was inspired by that work.

## Disclaimer

This integration is a hobby project and is provided as-is.

Use the official City of Ekurhuleni portal for official account management and authoritative data:

- https://siyakhokha.ekurhuleni.gov.za/

Use this integration and the included examples at your own discretion and risk,
especially for payment/debit submission flows.
