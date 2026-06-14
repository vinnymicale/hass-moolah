# Moolah for Home Assistant

A custom integration that pulls headline figures from a self-hosted [Moolah](https://github.com/vinnymicale/moolah) instance into Home Assistant as sensors: net worth, assets, liabilities, a 12-month net-worth projection, safe-to-transfer, current-month budget, and upcoming bills.

It talks to Moolah's read-only `/api/v1` over your local network using a per-user API key, so nothing leaves your network and no financial data is written back.

## Requirements

- Home Assistant 2024.12 or newer.
- A Moolah instance reachable from Home Assistant (same LAN; they don't have to be on the same machine).
- An API key generated in Moolah under **Settings → Read-only API access**.

## Installation

### HACS (recommended)

1. In HACS, add this repository as a custom repository (category: Integration):
   `https://github.com/vinnymicale/hass-moolah`
2. Install **Moolah**, then restart Home Assistant.

### Manual

Copy `custom_components/moolah` into your Home Assistant `config/custom_components/` directory and restart.

## Setup

1. In Moolah, go to **Settings → Read-only API access** and generate an API key. Copy it — it's shown only once.
2. In Home Assistant, go to **Settings → Devices & services → Add integration** and search for **Moolah**.
3. Enter:
   - **Moolah URL** — e.g. `http://192.168.1.50:3000`
   - **API key** — the key you just generated
   - **Time zone** (optional) — an IANA name such as `America/New_York`. This anchors "today" for the budget month and upcoming bills; leave blank for UTC.

The integration validates the URL and key during setup, then creates the sensors.

## Sensors

| Sensor | Description |
| --- | --- |
| Net worth | Assets minus liabilities |
| Assets | Total of accounts counted as assets |
| Liabilities | Total of accounts counted as liabilities |
| Net worth (projected) | Net worth projected 12 months out from recurring income and expenses |
| Safe to transfer | Moolah's safe-to-transfer figure (0 when not applicable) |
| Budget limit | Current-month total budget |
| Budget spent | Current-month spend |
| Budget remaining | Limit minus spent |
| Upcoming bills | Sum of expenses due in the next 14 days |
| Upcoming net | Upcoming income minus upcoming bills |

The budget sensors expose the budget `month` as an attribute; the upcoming sensors expose the individual `items`; the projection sensor exposes the month-by-month `points`. All monetary sensors use USD by default — override the unit per entity in Home Assistant if your Moolah data is in another currency.

## How it works

A single coordinator polls Moolah's `/api/v1/summary` and `/api/v1/net-worth?forecast=12` every 5 minutes and shares the combined result across all sensors, staying well under Moolah's 60-requests-per-minute rate limit. Authentication is a bearer token sent on each request. If Moolah rejects the key (e.g. it was rotated), Home Assistant prompts you to re-enter it.

## License

MIT
