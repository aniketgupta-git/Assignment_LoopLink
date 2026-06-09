# TECH_NOTES

## 1. Validation — where it lives and how drift is prevented

Validation is **server-authoritative with a client assist**.

- **Server** is the single source of truth. The `_validate_for_launch()` helper in `campaigns/views.py` runs before any `schedule` or `launch` action. This check (≥1 offer, valid window with `end > start`) also lives in the `Campaign.clean()` model method and the `CampaignForm` for window validation.
- **Client** reflects server state: action buttons (`Schedule`, `Launch now`, `End`) are only rendered when the transition is legal given the current status. This is derived directly from the model's `status` field — not a separate flag — so there's no secondary state to drift.
- If a user manipulates the URL to POST to `/campaigns/<pk>/launch/`, the server still validates and rejects an invalid campaign. The UI hiding buttons is UX; the server check is correctness.

## 2. Lifecycle in code

Status is stored as a `CharField` with `TextChoices` on `Campaign`. Transitions are enforced by `Campaign.transition_to(new_status)`, which checks `VALID_TRANSITIONS` and raises `ValueError` for illegal moves.

The `launch` action is special: the spec allows `draft → live`. The view handles this by changing `draft → scheduled` and `scheduled → live` using transition_to

Client and server agree on available transitions because the template reads `campaign.status` from the same database record that the action views operate on. There's no cached or derived transition state.

## 3. Stale state

If user A opens a draft campaign, user B launches it, then user A submits an edit:

- The `campaign_edit` view re-fetches the campaign from the database and checks `is_editable` before touching it. Since the campaign is now `live`, it is no longer editable. User A receives: *"Only draft campaigns can be edited."* Their POST has no effect.
- There's no optimistic locking or ETag — this is last-write-wins with a status guard. A true concurrent edit scenario (two users editing the same draft simultaneously) could result in one overwriting the other, but the spec notes "single team, one workspace" so this is acceptable.

## 4. The distribution link 

The shareable link is `/shop/<campaign-uuid>/`. It encodes only the campaign's primary key (a UUID v4). The UUID is opaque and unguessable — it is deliberately **not** a slug, a sequential ID, or anything that leaks creation order.

The link does not encode the campaign status. Status is always resolved live from the database on each page load, so a link for a campaign that moves from live to ended automatically renders the ended state without any link expiry mechanism.

A `404` response is returned for UUIDs that don't match any campaign (bad link). A non-live campaign renders the appropriate state page (draft, scheduled, ended) with no offer details and no enrollment form.

## 5. Identity without auth

The enrollment form accepts **email** or **phone number** . 

- **Email** is validated by Django's `EmailField` and lowercased before storage.
- **Phone** is validated against a regex (`/^[+\d][\d\s\-(). ]{2,19}$/`) and normalised by stripping spaces, dashes, and parentheses before storage (e.g. `+91 98765-43210` → `+919876543210`).

Duplicate prevention: the `Enrollment` model has a `UniqueConstraint` on `(campaign, identity)`. Before creating a new enrollment, the view checks for an existing record with the same `campaign + identity`. If found, it reuses it. A `try/except IntegrityError` handles the race condition where two requests for the same identity arrive simultaneously. The session stores the enrollment PK so a returning shopper sees confirmation immediately without resubmitting.

## 6. One model, two audiences

The `Campaign` model is shared, but what each audience sees is filtered at the view layer:

- **Internal (campaigns app):** Shows everything — status, window, edit controls, lifecycle buttons, enrollment count, attach/detach offers, QR/link when live.
- **Public (shopper app):** Never exposes internal IDs beyond the campaign UUID (which is already in the URL). Offer details are only shown when `status == live` and the shopper is enrolled. Draft/scheduled/ended campaigns show a holding page with no offer data. The shopper template uses `shopper/base.html` — a minimal mobile-first layout with no internal nav — ensuring the two surfaces are visually and structurally distinct.

The boundary is enforced by using separate views, URL namespaces (`campaigns:` vs `shopper:`), and templates. The shopper view has no access to admin actions; the campaign detail view has no enrollment form.

## What was cut and why

- **QR code generation** Did not used it to avoid using a free third-party API ( eg:- `api.qrserver.com`) and to avoid adding a dependency in production
- **Offer parameter validation** is intentionally loose — fields like `discount_value` and `min_order_value` are optional floats with no cross-field rules enforced on save. A production system would validate that `product_percentage_discount` requires `discount_value` to be set and in 0–100 range.
- **No pagination** on campaign or offer lists, per spec.
- **No enrollment count or analytics** beyond a simple count shown on the detail page.
- **Session-based "returning shopper" recognition** only works within the same browser session. A shopper on a different device would see the enrollment form but receive the same enrollment record (no duplicate) after submitting the same identity.

## AI tool usage

Claude (claude.ai) was used to audit the existing code against the spec, identify bugs, and implement fixes. All code was reviewed and verified with `python manage.py check`.

## What next with more time

1. Server-side QR generation with `segno` to avoid the external API dependency.
2. Stricter per-offer-type parameter validation (e.g. percentage must be 0–100).
3. Enrollment list view on the campaign detail page (internal portal).
4. Rate-limiting on the enrollment POST to prevent abuse.
5. HTMX or a lightweight JS layer for the offer attach/detach flow to avoid full page reloads.
6. Export enrollments to CSV for a live campaign.