# HubSpot Data Connector

Pulls contact, company, and deal records from HubSpot's CRM API and saves them as local JSON files. Handles pagination automatically so you get complete datasets regardless of record count. Built as the data ingestion layer for the GTM automation engine — everything downstream (scoring, routing, analytics) starts with the data this connector pulls.

## Tech Stack

- **Language:** Python
- **Libraries:** requests, python-dotenv
- **API:** HubSpot CRM v3 (contacts, companies, deals)

## How It Fits Into the GTM System

This is the first stage of the pipeline. It pulls raw CRM data from HubSpot, which feeds into the lead scoring engine and deal analytics layer. Without this connector, nothing downstream has data to work with.

## Key Design Decisions

- **Cursor-based pagination over offset pagination** — HubSpot's v3 API uses `after` tokens. The connector follows these tokens until exhausted, so it works regardless of dataset size without needing to know total record count upfront.
- **Graceful degradation on failure** — Rate limits, timeouts, and network errors save whatever data was collected rather than losing everything. A partial pull is more useful than no pull.

**File-based JSON output as inspectable intermediate state.** The connector writes each pull to a local JSON file rather than streaming results directly to the next pipeline stage. Streaming is more efficient, but file output creates an intermediate artifact that anyone can open and inspect. When a downstream component misbehaves, the first question is always "what did HubSpot actually return?" Having the raw pull on disk answers that instantly. The tradeoff is disk usage and slightly more I/O, which is negligible for a pipeline processing hundreds to low thousands of companies.

**Splitting contacts, companies, and deals into separate files.** HubSpot treats these as distinct object types with different schemas, and the downstream pipelines consume them independently. Writing them to separate files mirrors the API's conceptual model and lets each pipeline component read only what it needs without parsing past unrelated data.

## How to Run

**1. Install dependencies:**

```bash
pip install -r requirements.txt
```

**2. Create a `.env` file with your HubSpot Private App token:**

```
HUBSPOT_API_KEY=pat-na1-your-token-here
```

Your Private App needs these scopes:
- `crm.objects.contacts.read`
- `crm.objects.companies.read`
- `crm.objects.deals.read`

**3. Run the connector:**

```bash
python main.py
```

This produces three files: `all_contacts.json`, `all_companies.json`, `all_deals.json`.

## Error Handling

- **401 (invalid credentials)** — Stops immediately. Check your API key.
- **429 (rate limit)** — Saves partial data collected so far, then stops. Run again later for the rest.
- **Timeouts / network errors** — Saves partial data, reports the issue, continues to next object type.
- **File write errors** — Reports disk space or permission issues.

## Planned Extensions

- Add configurable property selection per object type instead of pulling defaults
- Implement retry logic with exponential backoff for transient failures
- Support incremental pulls using HubSpot's `lastmodifieddate` filter to avoid re-fetching unchanged records
- Add output format options (CSV, direct database load)
- Support additional HubSpot objects (tickets, line items, custom objects)
