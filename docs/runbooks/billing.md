# Manual billing workflows

The Control Plane records EUR amounts from operator-entered evidence. Provider costs, gateway token-spend estimates and customer service charges are distinct records. Nothing here collects money or marks an invoice paid.

1. Register the customer and its dedicated node. Record a service contract covering the entire billing month. Partial-month proration is not automatic.
2. Under Admin → Billing, record each actual provider invoice line with its node, month, unique supplier reference, description, category (`gpu`, `storage`, `network`, `other`) and amount. Use a separate reference for each line on a shared supplier invoice. A documented zero-cost line is accepted; an absent cost record is not treated as free capacity.
3. Create a draft for that customer/month. The management fee comes from its contract. Recorded provider costs pass through **once, without markup**. Additional storage/network customer charges, setup fees and described additional charges are entered separately. Do not re-enter already passed-through supplier lines as additional charges.
4. Review the category breakdown and total. Edit draft charges through the confirmed editor when required. Saving or issuing refreshes its provider-cost snapshot. New provider records do not silently change an existing draft until that refresh occurs.
5. Explicitly confirm Issue. The invoice becomes customer-visible and immutable. Further provider lines for that period are blocked while the invoice is issued. Issuing does not imply delivery of a legal tax invoice, payment collection or receipt of funds.
6. Void is a confirmed, audited withdrawal, never deletion. The historical snapshot remains unchanged and the invoice is removed from the customer's issued list. The initial one-record-per-customer/month rule also applies to void records: credit notes, replacement invoices and adjustments need a separate reviewed workflow before use.

Customer total = provider-cost snapshot + contracted management fee + additional storage + additional network + setup + other described customer charges. The API returns decimal strings; amounts are nonnegative, bounded and limited to two decimal places. No tax calculation or automatic payment integration is present. Existing historical supplier totals are labeled unclassified rather than assigning an invented GPU/storage/network category.

## APIs

- `GET/POST /api/v1/admin/contracts`
- `GET/POST /api/v1/admin/provider-charges`
- `GET/POST /api/v1/admin/billing`
- `PATCH /api/v1/admin/billing/{id}/draft`: full replacement of editable draft charge fields plus `confirm: true`; omitted optional amounts become zero.
- `PATCH /api/v1/admin/billing/{id}`: confirmed `issued` or `void` transition.
- `GET /api/v1/customer/billing`: only issued records belonging to the authenticated customer's organizations.

Mutations require an administrator and generate audit logs. Operators are read-only. Organization locks serialize cost recording and issuing; invoice rows are refreshed after acquiring the lock. Duplicate invoice periods and provider references are rejected. Provider acquisition remains manual.

## Software verification

`python3 scripts/check-backend.py` validates migrations and database-backed tests including categories, totals, immutable snapshots, zero-cost evidence, duplicate references, invalid currency values, confirmation, staff/customer permissions and tenant visibility. `npm test --prefix frontend` covers financial confirmation/cancellation, backend failure, draft editing and customer breakdown. After a frontend production build, `python3 scripts/check-stack.py` exercises quote conversion, node registration and billing through the running Next.js → FastAPI → PostgreSQL stack. All its prices are isolated test fixtures, never production invoices.

This verifies manual software workflows. Real supplier reconciliation, invoice delivery, encrypted backup recovery and production deployment remain operational checks.
