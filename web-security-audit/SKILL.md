---
name: web-security-audit
description: "Full-stack web, mobile APK, and Supabase security audit skill: brute-force bot blocking with geo-region lock & Supabase boolean kill-switch, server-to-provider payment webhook anti-bypass, receiver-only public .env enforcement, row-level authenticated writes with rate limits (global vs. row-scoped), and Graphify CLI superuser/write-path auditing."
version: 1.0.0
---

# Web, APK & Supabase Security Audit Skill

Use this skill whenever auditing, hardening, or architecting authentication, admin panels, payment flows, client `.env` configs, or Supabase / SQL schemas.

---

## 1. Brute-Force Bot Defense + Geo-Region Lock + Supabase Boolean Kill-Switch

Internet bots continuously scan `/login`, `/admin`, `/api/*`, and `/wp-login.php` with credential-stuffing lists.

### Senior Architecture (Defense in Depth — Block at Edge First, Verify in DB Second)
1. **Edge Layer (Cloudflare WAF + Turnstile — Zero Server CPU Burn)**:
   - Block or Managed-Challenge all traffic to `/admin/*` and `/api/admin/*` outside your allowed country/region (`ip.geoip.country ne "PH"` or your home country).
   - Enforce strict rate limiting on `/login`, `/auth`, and `/api/*` (e.g., 5 attempts / 10 min per IP) + Cloudflare Turnstile anti-bot token verification server-side.
2. **Database Kill-Switch (Supabase Region + Boolean Gate)**:
   - Keep admin mutations **locked OFF by default** (`allow_updates = FALSE`). You only flip it to `TRUE` when you intentionally want to update, and lock it back to `FALSE` immediately after.

```sql
-- Admin geo-region & boolean update kill-switch (RLS enabled, ZERO public write access)
CREATE TABLE IF NOT EXISTS public.admin_access_policy (
  id integer PRIMARY KEY DEFAULT 1 CHECK (id = 1),
  allowed_country text NOT NULL DEFAULT 'PH',
  allowed_region text NOT NULL DEFAULT '',
  allowed_ip_hash text,                     -- SHA-256 of your current IP (never store plaintext)
  allow_updates boolean NOT NULL DEFAULT false,
  updated_at timestamptz NOT NULL DEFAULT now()
);

ALTER TABLE public.admin_access_policy ENABLE ROW LEVEL SECURITY;

-- No INSERT / UPDATE / DELETE policies for anon or authenticated roles.
-- Only editable from Supabase Dashboard (postgres role) or server-side service_role.
CREATE POLICY "read_policy_server_only"
  ON public.admin_access_policy
  FOR SELECT
  TO authenticated
  USING (false);

-- Quick toggle queries (run ONLY in Supabase SQL Editor):
-- Unlock updates: UPDATE public.admin_access_policy SET allow_updates = TRUE, updated_at = now() WHERE id = 1;
-- Lock updates:   UPDATE public.admin_access_policy SET allow_updates = FALSE, updated_at = now() WHERE id = 1;
```

> **Note**: Never trust client-sent country/region headers (`X-Country`). Always read the edge-injected header (`CF-IPCountry`, `X-Vercel-IP-Country`, or server-resolved IP) on your backend.

---

## 2. Payment Anti-Bypass (Provider ↔ Your Server ONLY)

Hackers try to bypass paywalls by intercepting responses or POSTing fake payloads (`{ "status": "paid", "plan": "pro" }`) that mimic the payment shape.

### Non-Negotiable Rules
1. **Two-Party Trust Only (Provider ↔ Backend)**:
   - The browser / Android APK **never** tells your server "I paid."
   - Your backend **only** unlocks paid features when the payment provider (Stripe, PayMongo, Paddle, GCash gateway) sends a **server-to-server webhook** directly to your backend.
2. **Cryptographic Signature Verification (Raw Body)**:
   - Verify the provider's HMAC-SHA256 webhook signature (e.g., `stripe.webhooks.constructEvent(rawBody, sig, process.env.STRIPE_WEBHOOK_SECRET)`) using the **raw unparsed request body**. Reject unsigned or tampered requests with `400`.
3. **Idempotency + Amount/Currency Check**:
   - Store every processed `provider_event_id` with a `UNIQUE` constraint so replay attacks cannot double-credit.
   - Verify `amount_paid >= expected_price` and `currency === expected_currency` server-side before updating `subscriptions`.
4. **Client Read-Only Entitlements**:
   - Client can only `SELECT` its own subscription row (`auth.uid() = user_id`). Client can **never** `INSERT` or `UPDATE` `is_paid`, `plan`, `credits`, or `role`.

---

## 3. Receiver-Only Public `.env` + Row-Scoped Writes vs. Global Access

### Rule A: Client & APK `.env` Must Be Receiver-Only (Public Keys Only)
- **Allowed in client/APK**: `SUPABASE_URL`, `SUPABASE_ANON_KEY`, public Turnstile site key.
- **FORBIDDEN in client/APK**: `SUPABASE_SERVICE_ROLE_KEY`, `DATABASE_URL`, `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET`, admin passwords, `.jks` signing keys.
- Treat everything shipped to a browser or Android APK as **100% public** (anyone can inspect DevTools or run `jadx`/`apktool`).

### Rule B: Global vs. Row-Scoped Writes (How Global Leaks Happen)
| Pattern | Scope | Safe? | Why |
| :--- | :--- | :-: | :--- |
| RLS enabled + `WITH CHECK (auth.uid() = user_id)` + rate limit | **Row-Scoped** (e.g. send own chat message) | **YES** | User must be authenticated and can only insert/edit their own row, capped by rate limit. |
| RLS disabled (`ENABLE ROW LEVEL SECURITY` missing) | **Global** | **NO** | Anyone with the public `anon` key can read/write/delete every row in the table. |
| `USING (true)` / `WITH CHECK (true)` on `INSERT`/`UPDATE`/`DELETE` | **Global** | **NO** | Any user can overwrite or delete other users' rows or global config tables. |
| `SUPABASE_SERVICE_ROLE_KEY` used in client/APK or unauthenticated API | **Superuser (Global)** | **NO** | `service_role` bypasses ALL RLS policies across the entire database. |
| Mass-assignment (`update(req.body)`) on `profiles` | **Privilege Escalation** | **NO** | Attacker sends `{ "is_admin": true, "plan": "pro" }` and promotes themselves. |

### Safe Row-Scoped Chat/Write + Rate Limit Template (Supabase)
```sql
CREATE TABLE IF NOT EXISTS public.chat_messages (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id uuid NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  body text NOT NULL CHECK (char_length(body) BETWEEN 1 AND 1000),
  created_at timestamptz NOT NULL DEFAULT now()
);

ALTER TABLE public.chat_messages ENABLE ROW LEVEL SECURITY;

-- Authenticated users can read messages (receiver)
CREATE POLICY "read_messages" ON public.chat_messages
  FOR SELECT TO authenticated USING (true);

-- Authenticated users can ONLY insert their OWN row (never spoof another user_id)
CREATE POLICY "insert_own_message" ON public.chat_messages
  FOR INSERT TO authenticated
  WITH CHECK (auth.uid() = user_id);

-- Per-user rate limit trigger (e.g., max 10 messages per minute per user)
CREATE OR REPLACE FUNCTION public.enforce_chat_rate_limit()
RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE recent_count int;
BEGIN
  SELECT count(*) INTO recent_count
  FROM public.chat_messages
  WHERE user_id = NEW.user_id AND created_at > now() - interval '1 minute';
  IF recent_count >= 10 THEN
    RAISE EXCEPTION 'Rate limit exceeded: max 10 messages per minute';
  END IF;
  RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_chat_rate_limit ON public.chat_messages;
CREATE TRIGGER trg_chat_rate_limit
  BEFORE INSERT ON public.chat_messages
  FOR EACH ROW EXECUTE FUNCTION public.enforce_chat_rate_limit();
```

---

## 4. How an AI Audits Global vs. Row-Scoped & Superuser Leaks with Graphify CLI

Never guess security boundaries from memory. Run `graphify query` on the repo's knowledge graph to trace every call path:

1. **Detect Superuser / Secret Leaks**:
   ```powershell
   graphify query "service_role SUPABASE_SERVICE_ROLE_KEY createClient secret"
   ```
   Verify `service_role` ONLY appears in server-only files (`server/`, `api/`, `functions/`) and NEVER in frontend/APK bundles.

2. **Trace Every Write Path (Row-Scoped vs. Global)**:
   ```powershell
   graphify query "insert update upsert delete rpc POST PUT PATCH DELETE"
   ```
   For each write endpoint/function, verify:
   - Does it require authentication (`auth.uid()` / verified JWT)?
   - Does it scope the mutation to `user_id = auth.uid()` (not a global table)?
   - Does it allowlist fields (preventing `{ is_admin: true }` mass assignment)?
   - Does it enforce a rate limit?

3. **Verify Payment Webhook Isolation**:
   ```powershell
   graphify query "webhook stripe paymongo payment checkout is_paid subscription"
   ```
   Confirm that `is_paid` / `plan` / `credits` are ONLY updated inside a signature-verified webhook handler (Provider ↔ Server), never a client-callable route.

4. **Check Admin Kill-Switch & Geo-Lock**:
   ```powershell
   graphify query "admin is_admin allow_updates admin_access_policy"
   ```
   Confirm admin routes check both the edge country/region and `allow_updates = true` before mutating state.

---

## 5. Cloudflare Turnstile + Post-Turnstile Behavioral Bot Blocking & Bandwidth Analytics

Even bots that pass Cloudflare Turnstile (via headless browsers or human solvers) waste bandwidth if they scrape aggressively.

### Defense-in-Depth Bandwidth & Abuse Control
1. **Edge Turnstile + Rate Limits (Zero Origin Bandwidth)**:
   - Require Cloudflare Turnstile on login, signup, search, and heavy endpoints (always verify `cf-turnstile-response` server-side via Siteverify).
   - Apply Cloudflare WAF Rate Limiting rules at the edge so abusive bursts are dropped before touching your origin server.
2. **Post-Turnstile Behavioral Blocking**:
   - Track per-IP requests/min, 4xx error spikes, honeypot hits, and total `bytes_sent`.
   - If an IP acts suspicious *after* passing Turnstile (e.g., scraping 100 pages/min or draining >50 MB/hour), automatically write it to `ip_rules` (`action = 'block'` or `'rate_limit'`) and push it to a **Cloudflare WAF Custom List / Workers KV** so Cloudflare blocks it at the edge.
3. **Bandwidth Analytics & Manual IP Block / Rate-Limit Schema (Supabase)**:
```sql
-- Per-request bandwidth & abuse telemetry (written ONLY by backend/Worker via service_role)
CREATE TABLE IF NOT EXISTS public.traffic_logs (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  ip_address text NOT NULL,
  country text,
  path text NOT NULL,
  method text NOT NULL,
  status int NOT NULL,
  bytes_sent bigint NOT NULL DEFAULT 0,
  turnstile_passed boolean DEFAULT false,
  created_at timestamptz NOT NULL DEFAULT now()
);

-- Manual & automatic IP block / rate-limit rules synced to Cloudflare WAF / Edge KV
CREATE TABLE IF NOT EXISTS public.ip_rules (
  ip_address text PRIMARY KEY,
  action text NOT NULL CHECK (action IN ('block', 'rate_limit', 'allow')),
  max_req_per_min int DEFAULT 20,
  reason text,
  expires_at timestamptz,
  created_by uuid REFERENCES auth.users(id),
  created_at timestamptz NOT NULL DEFAULT now()
);

ALTER TABLE public.traffic_logs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.ip_rules ENABLE ROW LEVEL SECURITY;
-- Zero public/anon/authenticated policies -> strictly server-only (service_role)

-- Top bandwidth consumers in last 24h (queried ONLY by backend /api/admin/analytics)
CREATE OR REPLACE VIEW public.top_bandwidth_ips AS
SELECT
  ip_address,
  max(country) AS country,
  count(*) AS total_requests,
  sum(bytes_sent) AS total_bytes,
  max(created_at) AS last_seen
FROM public.traffic_logs
WHERE created_at > now() - interval '24 hours'
GROUP BY ip_address
ORDER BY total_bytes DESC
LIMIT 100;
```

---

## 6. Bank-Grade Origin Isolation & Zero-Trust Google OAuth `/admin` (Zero Frontend Bypass)

**Golden Rule**: Never trust frontend route guards (`if (!isAdmin) navigate('/')`), and never expose your origin server IP directly to the internet.

### A. Zero Public Origin (Bots Never Touch Your Server)
1. **Cloudflare Tunnel (`cloudflared`) or Authenticated Origin Pulls (mTLS)**:
   - Origin server accepts traffic **only** from Cloudflare's signed mTLS certificate or an outbound `cloudflared` tunnel. Direct hits to your VPS/Render IP are dropped at the TLS handshake (**0% origin bandwidth burned**).
2. **Edge Bot Shapes & WAF Rules (Drop Before Turnstile)**:
   - **Recon/Secret Probes** (`/.env`, `/.git`, `/wp-login.php`, `/phpmyadmin`, `/actuator`, `/swagger`): Instant **Block** + auto-ban IP for 24h:
     ```text
     (http.request.uri.path contains "/.env" or http.request.uri.path contains "/.git" or http.request.uri.path contains "wp-login" or http.request.uri.path contains "phpmyadmin")
     ```
   - **Datacenter ASN + Non-Browser TLS (JA4)**: Managed Challenge or Block traffic from known scraping cloud ASNs (AWS/GCP/DigitalOcean/Hetzner/OVH) hitting auth/API routes without valid browser TLS fingerprints.
   - **Cache-Busting & Bandwidth-Drain Protection**: Normalize/strip unknown query params (`?cb=...`, `?rand=...`) at Cloudflare Transform Rules; serve large media from R2/CDN with short-TTL signed URLs; use **UUIDs** (never sequential integer IDs `/api/item/1, 2, 3`) to stop IDOR enumeration.
   - **Honeypot Route**: Add a hidden `/api/internal-debug` link in `robots.txt` disallow (invisible to humans); any IP that hits it gets auto-inserted into `ip_rules (action = 'block')` and synced to Cloudflare WAF Custom List.

### B. Separate Zero-Trust `/admin` — Authorized Google OAuth Accounts ONLY
Never host `/admin` on the public customer website. Host it on a separate subdomain (`ops.yourdomain.com`) with **4 independent backend/edge locks**:
1. **Layer 1 — Cloudflare Access (Google OAuth IdP + Email Allowlist + Passkey/FIDO2)**:
   - Only your exact authorized Google account(s) can pass Cloudflare's edge login. Unauthenticated browsers never receive a single byte from your server.
2. **Layer 2 — Dual Cryptographic JWT Verification on Backend**:
   - Every `/api/admin/*` request MUST pass BOTH:
     - `Cf-Access-Jwt-Assertion` header verified against Cloudflare Access JWKS public keys, AND
     - `Authorization: Bearer <supabase_access_token>` verified via `supabaseAdmin.auth.getUser(token)` with `user.app_metadata.provider === 'google'` and `user.email_confirmed_at != null`.
3. **Layer 3 — Server-Only `admin_users` Allowlist + `allow_updates` Kill-Switch**:
   - Verify `user.id` and `user.email` exist in `public.admin_users` (RLS enabled, **zero** client policies, readable only by server `service_role`).
   - For any mutation (`POST`/`PUT`/`DELETE`), also verify `admin_access_policy.allow_updates = true` and `CF-IPCountry === allowed_country`.
   - Any failure immediately returns **`403 Forbidden`** (or **`404 Not Found`** so scanners cannot enumerate admin endpoints).
4. **Layer 4 — Zero Admin Code in Public Bundles**:
   - Even if an attacker copies the `/admin` frontend HTML or fires `curl POST /api/admin/block-ip`, without both a Cloudflare Access Google OAuth JWT and a verified Supabase Google Admin JWT, every request fails on the server before touching the DB.

```sql
-- Server-only authorized Google OAuth admin allowlist (ZERO client RLS policies)
CREATE TABLE IF NOT EXISTS public.admin_users (
  user_id uuid PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
  email text NOT NULL UNIQUE,
  provider text NOT NULL DEFAULT 'google' CHECK (provider = 'google'),
  created_at timestamptz NOT NULL DEFAULT now()
);
ALTER TABLE public.admin_users ENABLE ROW LEVEL SECURITY;
-- No anon/authenticated policies -> strictly queried by backend service_role only
```

