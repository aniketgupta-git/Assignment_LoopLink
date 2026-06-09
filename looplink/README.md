# LoopLink

A two-sided campaign management system: an internal portal for building and running campaigns, and a public enrollment page for shoppers.

## Setup

**Requirements:** Python 3.10+

```bash
# From the repo root
cd looplink

# Install Django (or use the bundled venv on Windows: .venv\Scripts\activate)
pip install django

# Apply migrations (SQLite, no config needed)
python manage.py migrate

# Run
python manage.py runserver
```

## Surfaces

| Surface | URL |
|---------|-----|
| Campaign builder (internal) | http://localhost:8000/campaigns/ |
| Offer library | http://localhost:8000/campaigns/offers/ |
| Shopper enrollment | http://localhost:8000/shop/<campaign-uuid>/ |

## Walkthrough

### Building and launching a campaign

1. Open **http://localhost:8000/campaigns/** — the campaign list.
2. Click **New campaign** — enter a name, description, start/end window, and save.
3. On the campaign detail page, use **Attach an offer** to pick from the offer library (create one first via **New offer** if the library is empty).
4. Once you have ≥1 offer and a valid window, two action buttons appear:
   - **Schedule** — locks the campaign (`draft → scheduled`). No further editing.
   - **Launch now** — opens enrollment immediately (`draft → live`, or `scheduled → live`).
5. After launching, a **Distribute** card appears on the detail page with a copyable enrollment link.
6. Click **End campaign** to close enrollment (`live → ended`).

### Blocked action: launching an invalid campaign

Try clicking **Launch now** on a draft campaign with no offers attached. The server rejects it with: *"Campaign must have at least one offer attached."* The campaign stays in draft. This is enforced server-side — hiding the button in the UI is not sufficient.

### Shopper enrollment

1. Open the enrollment link from a live campaign.
2. Enter an email address or phone number and click **Enroll now →**.
3. The page reloads showing your enrolled identity and the full offer details.
4. Re-opening the same link from the same browser session shows the "You're enrolled!" confirmation without re-enrolling.
5. If the same email/phone is submitted again (different browser/session), the server recognises the existing enrollment and returns it rather than creating a duplicate.

### Non-live scan

Open the enrollment link for a campaign that is in `draft`, `scheduled`, or `ended` state. The public page renders an appropriate state message — it does **not** show offer details and does not allow enrollment. An unknown/malformed campaign UUID renders a 404 page.