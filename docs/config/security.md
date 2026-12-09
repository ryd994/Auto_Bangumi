# 安全设置

![security](/image/config/security.png){width=700}{class=ab-shadow-card}

安全设置用于限制登录入口和 MCP 服务访问。修改后需要点击底部 **保存并重启**。

- **登录 IP 白名单**：允许访问登录接口的 IPv4/IPv6 CIDR。为空表示允许所有 IP。
- **MCP IP 白名单**：允许访问 MCP 服务的 IPv4/IPv6 CIDR。为空表示拒绝所有基于 IP 的 MCP 访问。

## 按可信来源绕过登录

仅当 AutoBangumi 已经被 Cloudflare Access、Cloudflare Tunnel、Zero Trust 网关或其它可信认证层保护时，可通过环境变量跳过 AB 自己的登录：

```yaml
environment:
  - AB_BYPASS_AUTH_SUBNETS=192.168.50.0/24,2001:db8:50::/48
```

- `AB_BYPASS_AUTH_SUBNETS` 使用逗号分隔的 IPv4/IPv6 CIDR；未设置或为空时不启用。空条目、非法地址或前缀会导致程序启动失败。
- 后端为匹配请求使用内部、不可通过密码或 Passkey 登录的 `_subnet_bypass` 账户。所有业务、用户管理与 MCP 请求都按此来源独立验证；不复用现有用户。
- WebUI 启动时查询只返回当前请求布尔状态的 `/api/v1/auth/status`，不会泄露 CIDR。匹配客户端不会显示登录页、账户编辑、Passkey 或退出按钮。
- 匹配来源拥有与已登录管理员相同的权限。因此不要让 AB 端口绕过外部认证层直接暴露到公网。

### 反向代理与 Cloudflare

AB 只读取 Uvicorn 最终解析出的客户端地址，不直接信任 `CF-Connecting-IP` 或 `X-Forwarded-For`。当请求经过反向代理时，必须为 Uvicorn 配置真正的代理来源地址：

```yaml
environment:
  - AB_BYPASS_AUTH_SUBNETS=203.0.113.0/24
  # 例如 cloudflared 容器的固定地址，不是公共 Cloudflare 出口网段
  - FORWARDED_ALLOW_IPS=172.20.0.10/32
```

`FORWARDED_ALLOW_IPS` 是可以提供转发地址的代理；`AB_BYPASS_AUTH_SUBNETS` 是被允许跳过登录的最终客户端地址，两者用途不同。不要把 `FORWARDED_ALLOW_IPS` 设为 `*`，也不要添加不是实际代理来源的宽泛网段，否则客户端可伪造转发地址获得管理权限。

如果 Cloudflare Access 是唯一入口且经过身份验证的访问者可能来自任意地址，可将最终客户端网段设为 `0.0.0.0/0,::/0`，但必须确保 AB 上游端口只能由 Tunnel/Access 访问。

API 令牌与 MCP 令牌不在本节。请在 **设置 → 用户与访问控制 → API 令牌** 中创建与撤销，见 [REST API](/api/)。

## `config.json` 配置选项

配置节：`security`

| 参数 | 说明 | 类型 | WebUI 选项 | 默认值 |
| --- | --- | --- | --- | --- |
| `login_whitelist` | 登录 IP 白名单 | 字符串数组 | 登录 IP 白名单 | `[]` |
| `login_tokens` | 旧版登录 API 令牌，见下方说明 | 字符串数组 | 无 | `[]` |
| `mcp_whitelist` | MCP IP 白名单 | 字符串数组 | MCP IP 白名单 | `[]` |
| `mcp_tokens` | 旧版 MCP API 令牌，见下方说明 | 字符串数组 | 无 | `[]` |
| `webauthn_rp_id` | Passkey RP ID | 字符串 | 暂无 WebUI 项 | `""` |
| `webauthn_origin` | Passkey Origin | 字符串 | 暂无 WebUI 项 | `""` |

::: info
`login_tokens` 与 `mcp_tokens` 是 3.x 的旧配置项。AB 启动时把其中的令牌导入为 API 令牌（作用域分别为 `api` 与 `mcp`），然后清空这两项。
:::
