# セキュリティ設定

![security](/image/en/config/security.png){width=700}{class=ab-shadow-card}

セキュリティ設定ではログイン入口とMCPアクセスを制限できます。変更後は **保存して再起動** をクリックしてください。

- **ログインIPホワイトリスト**：ログインを許可するIPv4/IPv6 CIDR。空の場合はすべて許可します。
- **MCP IPホワイトリスト**：MCPアクセスを許可するCIDR。空の場合、IPベースのMCPアクセスを拒否します。

## 信頼できる送信元のログインを省略する

Cloudflare Access、Cloudflare Tunnel、Zero Trust ゲートウェイ、または他の信頼済み認証レイヤーがすでに AutoBangumi を保護している場合は、次の環境変数を使用できます。

```yaml
environment:
  - AB_BYPASS_AUTH_SUBNETS=192.168.50.0/24,2001:db8:50::/48
```

- `AB_BYPASS_AUTH_SUBNETS` はカンマ区切りの IPv4/IPv6 CIDR です。未設定または空の場合は無効です。空要素や無効なアドレス・プレフィックスがあると起動に失敗します。
- 一致したリクエストは、パスワードや Passkey でログインできない専用の内部アカウント `_subnet_bypass` を使用します。既存の一般ユーザーは再利用しません。
- WebUI は認証不要の `/api/v1/auth/status` だけを使って現在の送信元の真偽値を確認し、設定されたCIDRは返しません。
- 一致した送信元は管理者と同じ権限を持ちます。信頼済みゲートウェイを経由せず AB のポートを公開しないでください。

### リバースプロキシと Cloudflare

AB は Uvicorn が解決した最終クライアントアドレスのみを使用し、`CF-Connecting-IP` や `X-Forwarded-For` を直接信頼しません。実際のプロキシ送信元を設定してください。

```yaml
environment:
  - AB_BYPASS_AUTH_SUBNETS=203.0.113.0/24
  # 例: cloudflared コンテナの固定IP。Cloudflare 公開出口帯域ではない
  - FORWARDED_ALLOW_IPS=172.20.0.10/32
```

`FORWARDED_ALLOW_IPS` は転送ヘッダーを付与できるプロキシ、`AB_BYPASS_AUTH_SUBNETS` はログインを省略する最終クライアントです。`*` や制御できない広い信頼済みプロキシ範囲を指定しないでください。

Cloudflare Access だけが入口で認証済みユーザーの送信元が固定できない場合は `0.0.0.0/0,::/0` も可能ですが、AB のオリジンは Tunnel/Access 経由だけで到達できるようにしてください。

APIトークンとMCPトークンはこのセクションにはありません。**設定 → Users & Access → API Tokens** で作成と取り消しを行います。[REST API](/ja/api/) を参照してください。

## `config.json`

セクション：`security`

| キー | 説明 | 型 | WebUI項目 | 既定値 |
| --- | --- | --- | --- | --- |
| `login_whitelist` | ログインIPホワイトリスト | 文字列配列 | ログインIPホワイトリスト | `[]` |
| `login_tokens` | 旧版のログインAPIトークン（下の注を参照） | 文字列配列 | なし | `[]` |
| `mcp_whitelist` | MCP IPホワイトリスト | 文字列配列 | MCP IPホワイトリスト | `[]` |
| `mcp_tokens` | 旧版のMCP APIトークン（下の注を参照） | 文字列配列 | なし | `[]` |
| `webauthn_rp_id` | Passkey RP ID | 文字列 | 設定ファイルのみ | `""` |
| `webauthn_origin` | Passkey Origin | 文字列 | 設定ファイルのみ | `""` |

::: info
`login_tokens` と `mcp_tokens` は 3.x の旧設定項目です。AB は起動時にこれらのトークンを APIトークン（スコープ `api` と `mcp`）として取り込み、両方の項目を空にします。
:::
