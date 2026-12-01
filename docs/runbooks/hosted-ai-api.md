# Hosted AI API

An OpenAI-compatible endpoint at `https://rheincompute.de/ai/v1` that forwards to an EU inference
provider. Customers create one project per end customer, issue keys per project and get usage, cost
and a data-processing overview per project. No GPU is rented: we pay the provider per token and bill
the customer's prepaid credit per token.

## What it does and does not do

- Endpoints: `GET /ai/v1/models`, `POST /ai/v1/chat/completions`, `POST /ai/v1/embeddings`.
- Auth: `Authorization: Bearer rc-…` (project key). Only a SHA-256 hash of the key is stored.
- Stored per request: time, key, project, model, provider, token counts, HTTP status, duration,
  provider cost, customer price. **Prompts, outputs and embedding inputs are never stored.**
  Records are deleted 400 days after settlement.
- Checks before forwarding, in order: key valid → organization active and reviewed
  (`compute_enabled`) → requests per minute per key → project monthly budget → prepaid credit.
- The worker books unsettled usage into the credit ledger every minute (one debit per organization).
- Streaming is refused unless the model is marked as "usage in streams verified".
- No CORS: keys belong on servers, not in browsers.

Known limits:

- The rate limit counts forwarded requests only; concurrent requests can exceed it briefly.
- Credit is checked before a request, so one request can take the balance slightly below zero.
- The control plane runs in Google Cloud **europe-west3 (Frankfurt)** since 2026-11-27. Every request
  passes through it. If the server moves, set `CONTROL_PLANE_LOCATION` / `CONTROL_PLANE_COUNTRY` in
  `/etc/rheincompute/control-plane.env`; the customer overview warns automatically outside the EU/EEA.
- Our operator details (Impressum) are not configured; the overview warns until `frontend/lib/legal.ts`
  is filled.

## Connect a provider (admin → Hosted AI API)

1. Open an account with the provider and create an API key in its console.
2. Add the provider: name, its OpenAI-compatible base URL **from the provider's own documentation**
   (the part before `/chat/completions`), country and region of processing, and the links to its
   data processing agreement and privacy policy.
3. Paste the API key into the provider row and click **Store**. It is encrypted with
   `PROVIDER_CREDENTIAL_KEY` and never shown again. Storing a new key disables the provider.
4. Click **Test**. It calls `GET /models` with the stored key. On success the provider is marked
   verified and the panel lists the provider's exact model names.
5. Click **Enable**.

Changing the base URL or the key disables the provider and its models until the test passes again.

## Add a model

1. Copy the provider's input/output price per million tokens from its **official price page** (in EUR,
   net). Enter that page as the price source and today's date as the check date.
2. Choose the customer price. It cannot be below the cost.
3. Pick a customer-facing name (lowercase, stable; customers put it in their code).
4. Save, then **Enable**.
5. Before ticking streaming, check that the provider sends token usage in streams:

   ```sh
   curl -N "$BASE_URL/chat/completions" -H "Authorization: Bearer $PROVIDER_KEY" \
     -H "Content-Type: application/json" \
     -d '{"model":"UPSTREAM_NAME","stream":true,"stream_options":{"include_usage":true},
          "messages":[{"role":"user","content":"Hi"}]}'
   ```

   The last `data:` line before `[DONE]` must contain `"usage"` with token counts. Without it,
   streamed answers would not be billed.

Re-check prices regularly; the admin table shows when each price was last checked.

## Enable a customer

Admin → Self-service compute → organizations: switch on self-service for the organization (the
same review gate as GPU compute). The customer needs prepaid credit (bank transfer or card).

## Watch

- Admin → Hosted AI API → **Usage and margin**: provider cost, charged amount and margin per
  organization and month. **Without usage data** counts successful answers where the provider sent no
  token counts; those were not billed — investigate the model if the number grows.
- Backend log `rheincompute.ai_api`: provider key rejected (HTTP 401/403 from the provider) and
  failed usage recording for streams.
