## 🚀 katabump 自动续期（GitHub Actions）

这是一个基于 GitHub Actions 的自动化脚本，用于定时登录并自动续期 [KataBump](https://dashboard.katabump.com) 服务器。

> ⚠️ 有 CF 盾，太垃圾的机房节点可能过不了，建议使用稍微干净点的节点，[B2proxy 住宅代理](https://www.b2proxy.com/signup?code=0F5133)

---

## ✨ 功能特性

- 🔁 **多账号批量续期** — 一次运行同时处理多个账号，支持汇总通知
- 🔄 **失败自动重试** — 可配置重试次数，降低因网络/验证码抖动导致的失败
- 📢 **多渠道通知** — 同时支持 Telegram、Server酱、Bark（iOS）、钉钉机器人
- 📸 **失败截图上传** — 续期失败时自动上传截图到 Artifacts，方便排查
- 🗂️ **pip 缓存加速** — 缓存依赖安装，加快 CI 执行速度
- 🧹 **自动清理旧记录** — 只保留最新一条运行记录，节省 Actions 空间

---

## 🔐 Secrets & Variables 配置

### 账号配置（二选一）

**方式一：单账号（兼容旧配置）**

| Secret 名称 | 是否必填 | 说明 |
|---|---|---|
| `KATABUMP_EMAIL` | ✅ | katabump 登录邮箱 |
| `KATABUMP_PASSWORD` | ✅ | katabump 登录密码 |

**方式二：多账号（推荐）**

在 Secrets 中添加 `ACCOUNTS`，值为 JSON 数组格式：

```json
[
  {"email": "account1@example.com", "password": "password1"},
  {"email": "account2@example.com", "password": "password2"}
]
```

> `ACCOUNTS` 配置后，`KATABUMP_EMAIL` / `KATABUMP_PASSWORD` 自动忽略。

---

### 通知渠道（可选，按需配置）

| Secret 名称 | 说明 |
|---|---|
| `TG_BOT_TOKEN` | Telegram Bot Token（通知续期结果） |
| `TG_CHAT_ID` | Telegram Chat ID（接收通知的用户或群组 ID） |
| `WXPUSH_SPT` | [Server酱](https://sct.ftqq.com/) SendKey（微信通知） |
| `BARK_URL` | [Bark](https://bark.day.app/) 推送 URL，格式：`https://api.day.app/<key>` |
| `DINGTALK_TOKEN` | 钉钉机器人 access_token |

### 其他可选配置

| 名称 | 类型 | 默认值 | 说明 |
|---|---|---|---|
| `NODE_LINK` | Secret | — | 代理节点链接（见下方格式说明） |
| `MAX_RETRY` | Variable | `2` | 失败重试次数 |

> `MAX_RETRY` 建议在仓库 **Settings → Secrets and variables → Actions → Variables** 中配置。

---

## 🌐 代理格式

`NODE_LINK` 支持以下任意一种代理协议的完整分享链接（不配置则直连）：

- **VLESS**：`vless://uuid@server:port?security=reality&sni=...&type=ws&...`
- **VMess**：`vmess://base64encoded...`
- **Trojan**：`trojan://password@server:port?sni=...&type=ws&...`
- **TUIC**：`tuic://uuid:password@server:port...`
- **AnyTLS**：`anytls://uuid@server:port...`
- **Hysteria2**：`hysteria2://base64@server:port...`
- **SOCKS5**：`socks5://user:pass@server:port` 或 `socks://user:pass@server:port`

---

## ⏰ 注意事项

- 建议添加干净的节点以顺利过 CF 盾
- `cron` 时间请根据自己服务器到期时间的**前一天**来修改
- 多账号时，账号间会自动间隔 15s，避免触发风控
- 续期失败的截图会上传到 Actions Artifacts，保留 7 天
