# 🚀 Sing-box VLESS+Reality 一键部署方案

> 适用于 Pterodactyl（翼龙）面板，Node.js egg
> 
> **推荐协议：VLESS + Reality**  
> 相比 Hysteria2，不受 OVH VAC 反 DDoS 拦截，TCP 协议更稳定

---

## 📁 文件说明

| 文件 | 说明 |
|---|---|
| `index.js` | 入口文件（面板启动命令执行此文件） |
| `start.sh` | 核心脚本（下载 sing-box、生成配置、启动） |
| `package.json` | Node.js 包声明 |

---

## ⚙️ 部署步骤

### 1. 面板要求
- **Egg 类型**：NodeJS（任意版本，推荐 Node 18+）
- **启动命令**：`node /home/container/index.js`
- **JS FILE 变量**：`index.js`

### 2. 上传文件
通过 SFTP 把 `index.js`、`start.sh`、`package.json` 上传到服务器根目录 `/`

SFTP 信息在面板 → 设置(Settings) 页面查看：
```
地址：sftp://<节点地址>:<sftp端口>
用户名：<面板显示的用户名>
密码：与面板登录密码相同
```

### 3. ⚠️ 必填：修改 start.sh 里的端口

打开 `start.sh`，第 5~7 行：

```bash
export TUIC_PORT=${TUIC_PORT:-""}        # TUIC 端口（不用可留空）
export HY2_PORT=${HY2_PORT:-""}          # Hysteria2 端口（OVH 机器建议留空！）
export REALITY_PORT=${REALITY_PORT:-""}  # ← 必填！改成面板网络页分配给你的端口（默认留空，未填会提示报错）
```

> 面板 → 网络(Network) 页面，查看分配的端口号，填入 `REALITY_PORT`

### 4. 重启服务器
在面板控制台点停止 → 启动，等待约 30 秒。

### 5. 获取节点链接
控制台日志会输出：
```
vless://<UUID>@<IP>:<端口>?encryption=none&flow=xtls-rprx-vision&security=reality&sni=www.nazhumi.com&fp=firefox&pbk=<公钥>&type=tcp#Reality-...
```

复制到 v2rayN / Clash / sing-box 客户端导入即可。

---

## 🔧 协议选择建议

| 场景 | 推荐协议 |
|---|---|
| OVH / 法国 / 欧洲机房 | ✅ **VLESS+Reality**（VAC 会拦 UDP） |
| 普通 VPS（非 OVH） | ✅ **VLESS+Reality** 或 Hysteria2 均可 |
| 追求极限下载速度 | Hysteria2（但需机房支持 UDP 大流量） |
| 追求稳定性 | ✅ **VLESS+Reality** |

---

## ❓ 常见问题

**Q：节点延迟 -1 / 无法连接**
- 检查面板网络页的端口号是否和 `start.sh` 里一致
- OVH 机器换成 Reality 协议（HY2 被 VAC 拦截）

**Q：同时开多个协议**
- 每个协议需要单独的端口，面板网络页分配几个端口就能开几个协议
- 例如分配了 20181 和 20182，可以一个跑 Reality，一个跑 HY2

**Q：节点 IP 和之前不一样**
- 续期后 IP 不会变，UUID 和密钥也都持久化保存在 `.npm/` 目录
