# 升级与安装收据

> 中文 | [English](../en/upgrade.md) · [索引](index.md) · [首页](../../README.md)

升级能力是 AIP v1 的向后兼容增补，协议号仍为 `1`。旧实现会忽略本页新增的可选配置、消息和收据文件；新实现必须在旧流程上保持可安装。

## 配置

```toml
protocol = 1
name = "Example App"
appId = "com.example.app"
version = "1.2.3"
versionCode = 10203

[upgrade]
allowDowngrade = false

[defaults]
installLocation = '%LocalAppData%\Programs\Example App'
createStartMenuFolder = true
createDesktopShortcut = true
```

- `appId` 是跨版本稳定的应用身份；省略时回退到 `name`。
- `version` 只用于展示。
- `versionCode` 是非负整数，是升级排序的唯一依据。
- `upgrade.allowDowngrade` 默认 `false`。

## 安装收据

backend 每次成功安装后必须在安装根目录写入：

```text
.aip-install.toml
```

示例：

```toml
schema = 1
protocol = 1
appId = "com.example.app"
name = "Example App"
version = "1.2.3"
versionCode = 10203
```

规则：

- `payload.zip` 不得包含 `.aip-install.toml`；该路径由 backend 保留。
- 收据必须是普通 UTF-8 TOML 文件，不得是重解析点，最大 64 KiB。
- `schema` 必须为 `1`，`protocol` 必须与当前 AIP 协议号一致。
- 收据缺省表示旧版安装，可作为 legacy upgrade 处理。
- 收据存在但格式错误、未知 schema 或应用身份不匹配时，必须拒绝安装，不能猜测覆盖。
- 收据用于识别应用和版本，不是签名替代品，也不能成为信任边界。

## 操作类型

| 条件 | `operation` | 默认 |
| --- | --- | --- |
| 目录不存在或为空 | `install` | 允许 |
| 收据缺失 | `upgrade` | 允许，按 legacy 安装处理 |
| 新 `versionCode` 更大 | `upgrade` | 允许 |
| 两边 `versionCode` 相同 | `reinstall` | 允许 |
| 新 `versionCode` 更小 | `downgrade` | 拒绝，除非 `allowDowngrade = true` |
| 缺失版本码且展示版本相同 | `reinstall` | 允许 |
| 缺失版本码且无法判断顺序 | `upgrade` | 允许 |
| `appId` 不匹配 | `upgrade` 形态的状态响应 | `allowed = false` |

backend 在 `startInstall` 时必须重新计算该表；不可信任此前 `installState` 查询结果。

## 升级文件语义

升级采用“新私有暂存树 + 保留非托管文件”的方式：

1. 把新 payload 解压到私有 stage。
2. 读取现有安装目录和旧收据。
3. 创建新的升级 stage，复制现有目录的普通文件和目录。
4. 把新 payload 覆盖到升级 stage；同路径文件以新版本为准。
5. 写入新 `.aip-install.toml`。
6. 把旧安装目录重命名为备份，提交升级 stage。
7. 重建快捷方式；任何提交后失败必须回滚到旧目录。
8. 成功后删除备份。

AIP v1 升级不自动删除“旧版本存在、新版本已删除”的托管文件；这样可以优先保证用户数据安全。应用必须容忍遗留文件，或在自身业务数据迁移中处理它们。

升级过程必须拒绝现有目录中的重解析点、符号链接或其他特殊对象，避免复制逃逸。

## 消息流程

```text
client ── queryInstallState ──> backend
client <── installState ─────── backend
client ── set* + startInstall ─> backend
backend ── installProgress ────> client
backend ── installFinished ────> client
```

- `queryInstallState` 和 `installState` 只用于界面预展示。
- 旧 backend 忽略查询时，client 仍必须允许继续安装。
- `installFinished.operation` 可报告实际完成的 `install`、`upgrade`、`reinstall` 或 `downgrade`。
- 只有 `installFinished` 能表示安装完成。

## 兼容性

- 不要求旧包补写收据；首次升级旧安装时按 legacy upgrade 合并并写入新收据。
- 旧 client 可安装带版本字段的新包；它不查询状态，但仍由新 backend 执行降级策略。
- 新 client 可连接旧 backend；未知查询被忽略，界面不得因此阻断安装。
- 新增字段、消息和收据均不提升 AIP 协议号。
