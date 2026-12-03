# 消息

> 中文 | [English](../../en/communication/messages.md) · [索引](../index.md) · [首页](../../../README.md)

## 消息封装

每条消息的正文是一个 TOML 表，根表必须包含字符串键 `type`：

```toml
type = "setInstallLocation"
value = 'D:\Apps\Example'
```

通用规则：

- `type` 必填、字符串、camelCase、大小写敏感。
- 消息字段直接放在根表，不使用额外的 `payload` 包装。
- 未知键必须被忽略，以支持向前兼容。
- 未知 `type` 必须被接收方忽略；stub 只特殊处理 `readyToExit`，其余照常转发。
- 消息中不能出现 `null`；TOML 1.0 没有 null。空值用省略或空字符串表示。
- 不定义序号、时间戳或会话 ID；管道顺序就是消息顺序。
- 消息字段类型错误、必填字段缺失属于消息级错误，见 [错误处理](errors.md)。

## 消息一览

| 类型 | 方向 | 作用 |
| --- | --- | --- |
| `setInstallLocation` | client → backend | 设置安装位置 |
| `setCreateStartMenuFolder` | client → backend | 是否创建开始菜单文件夹 |
| `setCreateDesktopShortcut` | client → backend | 是否创建桌面快捷方式 |
| `queryInstallState` | client → backend | 查询目标目录的安装/升级状态 |
| `installState` | backend → client | 返回已安装版本、操作类型和是否允许 |
| `startInstall` | client → backend | 开始安装或升级 |
| `installProgress` | backend → client | 安装进度（建议性，可省略） |
| `installFinished` | backend → client | 安装完成（成功或失败） |
| `readyToExit` | client → stub | client 已处理完毕，可以结束会话 |

除 `readyToExit` 外，所有消息都经过 stub 原样转发。

## setInstallLocation

设置待安装位置。

```toml
type = "setInstallLocation"
value = 'D:\Apps\Example'
```

| 字段 | 类型 | 必需 | 说明 |
| --- | --- | --- | --- |
| `value` | string | 是 | 安装目录 |

规则：

- 必须是绝对路径，且只允许本地盘符路径（例如 `D:\Apps\Example`）。
- 不接受 UNC、网络路径、设备路径、相对路径、包含 `..` 的路径或 NTFS ADS。
- 可以包含 `%VAR%` 环境变量引用；backend 展开后重新校验。无法展开的变量视为无效。
- 长度不能超过 32,767 个 UTF-16 代码单元。
- 如果路径已存在但不是目录，安装失败。
- backend 在 `startInstall` 前收到时覆盖当前值；重复发送时后发的有效。
- 如果 client 从未发送，backend 使用 `defaults.installLocation`。
- 收到 `startInstall` 后，该消息不再改变本次安装状态。
- 安装位置的额外安全校验见 [强制安全要求](../security/requirements.md)。

## queryInstallState

查询某个安装目录当前是否已有应用，以及本次操作应为全新安装、升级、重装还是降级。

```toml
type = "queryInstallState"
location = 'D:\Apps\Example'
```

| 字段 | 类型 | 必需 | 说明 |
| --- | --- | --- | --- |
| `location` | string | 是 | 待检查的安装目录；校验规则与 `setInstallLocation` 相同 |

- 不改变 `setInstallLocation` 的当前值，也不启动安装。
- 可在 `startInstall` 前重复发送；最后一次查询结果对应当次 `location`。
- backend 必须只读检查目标目录和 `.aip-install.toml` 安装收据，不得修改安装目录。
- 旧 backend 会按未知消息忽略该请求，因此 client 不得把它当作安装前置条件。

## installState

backend 对 `queryInstallState` 的响应。

```toml
type = "installState"
valid = true
installed = true
operation = "upgrade"
allowed = true
currentVersion = "1.0.0"
currentVersionCode = 10000
version = "1.1.0"
versionCode = 11000
```

| 字段 | 类型 | 必需 | 说明 |
| --- | --- | --- | --- |
| `valid` | boolean | 是 | 查询是否成功；`false` 时必须提供 `reason` |
| `installed` | boolean | 是 | 目标目录是否已有非空安装 |
| `operation` | string | 是 | `install`、`upgrade`、`reinstall` 或 `downgrade` |
| `allowed` | boolean | 是 | 按版本策略是否允许本次操作 |
| `currentVersion` | string | 否 | 已安装版本的展示值 |
| `currentVersionCode` | integer | 否 | 已安装版本的排序值 |
| `version` | string | 否 | 本次安装器的展示版本 |
| `versionCode` | integer | 否 | 本次安装器的排序值 |
| `reason` | string | 条件必需 | `valid = false` 或 `allowed = false` 时的可读原因 |

- 该消息只用于 UI 预展示，不是安装结果。
- `startInstall` 时 backend 必须重新检查并执行相同策略，不能信任 client 显示的旧状态。
- `installFinished` 仍是唯一完成信号。
- `versionCode` 的排序、降级策略和安装收据规则见 [升级与安装收据](../upgrade.md)。

## setCreateStartMenuFolder

```toml
type = "setCreateStartMenuFolder"
value = true
```

| 字段 | 类型 | 必需 | 说明 |
| --- | --- | --- | --- |
| `value` | boolean | 是 | `true` 创建，`false` 不创建 |

- 未收到时使用 `defaults.createStartMenuFolder`。
- 重复发送时后发的有效。
- `false` 只表示本次不创建，不删除已有文件夹或快捷方式。
- 创建位置：当前用户的 `FOLDERID_Programs\<name>`。
- 具体快捷方式内容由 backend 根据 payload 决定；只有 payload 成功写入后才创建。

## setCreateDesktopShortcut

```toml
type = "setCreateDesktopShortcut"
value = false
```

| 字段 | 类型 | 必需 | 说明 |
| --- | --- | --- | --- |
| `value` | boolean | 是 | `true` 创建，`false` 不创建 |

- 未收到时使用 `defaults.createDesktopShortcut`。
- 重复发送时后发的有效。
- `false` 只表示本次不创建，不删除已有快捷方式。
- 创建位置：当前用户的 `FOLDERID_Desktop\<name>.lnk`。
- 快捷方式目标、参数和工作目录由 backend 根据 payload 决定；目标必须位于安装目录内。
- 只有 payload 成功写入后才创建。

## startInstall

```toml
type = "startInstall"
```

- 没有额外字段。
- client 必须在发送前把当前三个设置值发给 backend（推荐全部发送）。
- backend 使用当前状态安装；未收到过的设置使用 `config.toml` 默认值。
- backend 必须在开始前校验所有设置和安全条件；任何失败都通过 `installFinished` 报告。
- 第一个 `startInstall` 生效；之后的 `startInstall` 必须被忽略。
- 安装可以同步或异步，但 backend 必须最终发送且只发送一次 `installFinished`。
- 安装期间收到的设置消息必须被忽略。

## installProgress

backend 在安装过程中向 client 报告建议性进度，主要用于进度条和阶段提示。

```toml
type = "installProgress"
stage = "extracting"
percent = 42
current = 5242880
total = 12582912
```

| 字段 | 类型 | 必需 | 说明 |
| --- | --- | --- | --- |
| `stage` | string | 是 | 稳定阶段标识，用于本地化显示 |
| `percent` | integer | 是 | 总进度，范围 `0..=100` |
| `current` | integer | 否 | 当前阶段已完成量，非负 |
| `total` | integer | 否 | 当前阶段总量，非负；与 `current` 同时出现时应满足 `current <= total` |

推荐阶段：

| `stage` | 建议百分比 | 含义 |
| --- | --- | --- |
| `validating` | 0 | 校验配置和安装参数 |
| `preparing` | 5 | 创建暂存目录、准备安装 |
| `extracting` | 10–78 | 解压 payload；可携带 `current` / `total` 字节数 |
| `verifying` | 80 | 复查解压结果 |
| `committing` | 85 | 提交安装目录 |
| `creatingShortcuts` | 92–96 | 创建快捷方式 |
| `finishing` | 99–100 | 清理和收尾 |

规则：

- `installProgress` 是建议性消息，不是完成信号；只有 `installFinished` 能结束安装。
- backend 可以完全不发送进度，旧 client 必须继续使用不确定进度。
- 同一会话中 `percent` 应单调不减。
- backend 可以在提取阶段频繁发送，但应避免发送无变化的消息。
- client 必须忽略 `percent` 越界、字段类型错误或无法解析的进度消息，不得因此中止安装。
- client 应忽略未知 `stage` 的细节，但仍可使用合法 `percent`。
- 未知字段必须忽略，以支持向前兼容。
- backend 不得在 `installFinished` 之后发送 `installProgress`。
- 增加 `stage` 值或发送本消息不提升协议号。

## installFinished

backend 在安装尝试结束后发送。

成功：

```toml
type = "installFinished"
success = true
```

失败：

```toml
type = "installFinished"
success = false
error = "无法写入安装目录：拒绝访问"
```

| 字段 | 类型 | 必需 | 说明 |
| --- | --- | --- | --- |
| `success` | boolean | 是 | 安装是否成功 |
| `error` | string | 失败时必需，成功时可选 | 面向用户或日志的错误说明 |

- 每个会话最多发送一次；处理了 `startInstall` 就必须发送一次。
- `success = false` 时 `error` 必须提供，且不得包含 NUL。
- `success = true` 时 client 忽略 `error`。
- client 收到后显示结果；失败时展示 `error`，缺失时显示通用错误。
- backend 可以在发送后继续连接，也可以自行退出；stub 不得因此提前结束 client。

## readyToExit

```toml
type = "readyToExit"
```

- 方向固定为 client → stub；stub 必须消费，不转发给 backend。
- stub 只从 client 管道识别该消息；backend 管道上的同名消息必须忽略。
- client 必须在收到 `installFinished` 并完成结果展示后再发送。
- 只应发送一次；stub 收到第一个后进入关闭流程。
- 发送后 client 可以自行退出；stub 也会结束它。
- client 未发送 `readyToExit` 就断开时，stub 视为取消并清理。

## 状态与“后发有效”

backend 在内存中维护：

| 状态字段 | 初始值 | 更新消息 | 冻结时机 |
| --- | --- | --- | --- |
| 安装位置 | `defaults.installLocation` | `setInstallLocation` | 处理 `startInstall` |
| 创建开始菜单文件夹 | `defaults.createStartMenuFolder` | `setCreateStartMenuFolder` | 处理 `startInstall` |
| 创建桌面快捷方式 | `defaults.createDesktopShortcut` | `setCreateDesktopShortcut` | 处理 `startInstall` |
| 已开始 | `false` | `startInstall` | 第一次生效后 |
| 已完成 | `false` | 发送 `installFinished` 后 | 本会话内 |

“后发有效”的准确含义：

1. 对三个 `set*` 消息，backend 每收到一个合法消息就覆盖对应字段；不按消息去重，不比较新旧值。
2. 最终生效的是 `startInstall` 处理前最后收到的合法值。
3. 管道保证顺序；同一设置连续收到两次，第二次覆盖第一次。
4. 在 `startInstall` 之前，无效的 `set*` 消息也参与顺序：它把对应字段标记为无效；之后同一字段的合法消息可以覆盖并清除标记。
5. `startInstall` 不是“后发有效”：第一个生效，之后的忽略。
6. `readyToExit` 也是第一个生效。
7. 状态只存在于本次会话内；进程退出后不保留，下次安装重新从 `config.toml` 初始化。

## 示例

```toml
type = "setInstallLocation"
value = 'D:\Apps\Example App'
```

```toml
type = "setCreateStartMenuFolder"
value = true
```

```toml
type = "setCreateDesktopShortcut"
value = false
```

```toml
type = "startInstall"
```

```toml
type = "installProgress"
stage = "finishing"
percent = 100
```

```toml
type = "installFinished"
success = true
```

```toml
type = "readyToExit"
```

转发关系：

```text
set* / startInstall  client → stub → backend
installProgress      backend → stub → client
installFinished      backend → stub → client
readyToExit          client → stub（消费，不转发）
```
