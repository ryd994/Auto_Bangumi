# Security Settings

![security](/image/en/config/security.png){width=700}{class=ab-shadow-card}

Security settings restrict login and MCP access. Click **Save & restart** after changing them.

- **Login IP Whitelist**: IPv4/IPv6 CIDR ranges allowed to access login. Empty means all IPs are allowed.
- **MCP IP Whitelist**: CIDR ranges allowed to access MCP. Empty means deny IP-based MCP access.

## Bypass login for trusted sources

When AutoBangumi is already protected by Cloudflare Access, Cloudflare Tunnel, a Zero Trust gateway, or another trusted authentication layer, set:

```yaml
environment:
  - AB_BYPASS_AUTH_SUBNETS=192.168.50.0/24,2001:db8:50::/48
```

- `AB_BYPASS_AUTH_SUBNETS` is a comma-separated list of IPv4/IPv6 CIDRs. Unset or empty disables it. Empty entries or invalid addresses/prefixes stop startup.
- Matching requests use a dedicated `_subnet_bypass` internal account that cannot sign in with a password or Passkey. An existing human account is never reused.
- The WebUI calls the unauthenticated `/api/v1/auth/status` endpoint, which exposes only a boolean for the current request and never returns the configured networks.
- A matching source receives full administrator-level access to AutoBangumi. Do not expose the AB port publicly without the trusted gateway.

### Reverse proxies and Cloudflare

AB reads only the client address resolved by Uvicorn; it does not directly trust `CF-Connecting-IP` or `X-Forwarded-For`. Configure the real proxy source addresses:

```yaml
environment:
  - AB_BYPASS_AUTH_SUBNETS=203.0.113.0/24
  # For example, the fixed cloudflared container address, not Cloudflare's public egress ranges
  - FORWARDED_ALLOW_IPS=172.20.0.10/32
```

`FORWARDED_ALLOW_IPS` identifies proxies allowed to supply forwarding headers, while `AB_BYPASS_AUTH_SUBNETS` identifies final clients allowed to bypass login. Do not use `*` or broad trusted-proxy ranges unless every matching source is controlled.

If Cloudflare Access is the only route and authenticated users may have arbitrary addresses, `0.0.0.0/0,::/0` is possible, but the AutoBangumi origin must be reachable only through the Tunnel/Access policy.

API tokens and MCP tokens are not in this section. Create and revoke them in **Settings → Users & Access → API Tokens**. See [REST API](/en/api/).

## `config.json`

Section: `security`

| Key | Description | Type | WebUI field | Default |
| --- | --- | --- | --- | --- |
| `login_whitelist` | Login IP whitelist | string array | Login IP Whitelist | `[]` |
| `login_tokens` | Legacy login API tokens, see the note below | string array | none | `[]` |
| `mcp_whitelist` | MCP IP whitelist | string array | MCP IP Whitelist | `[]` |
| `mcp_tokens` | Legacy MCP API tokens, see the note below | string array | none | `[]` |
| `webauthn_rp_id` | Passkey RP ID | string | config only | `""` |
| `webauthn_origin` | Passkey origin | string | config only | `""` |

::: info
`login_tokens` and `mcp_tokens` are legacy 3.x keys. At startup, AB imports their tokens as API tokens (scope `api` and `mcp`) and then clears both keys.
:::
