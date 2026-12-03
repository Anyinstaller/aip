# Upgrade and install receipts

> [中文](../zh-CN/upgrade.md) | English · [Index](index.md) · [Home](../../README.md)

Upgrade support is a backward-compatible AIP v1 extension. The protocol number remains `1`. Older implementations ignore the optional fields, messages, and receipt file defined here; newer implementations must remain able to perform the legacy installation flow.

## Configuration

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

- `appId` is the stable application identity across releases; omission falls back to `name`.
- `version` is display-only.
- `versionCode` is a non-negative integer and the sole ordering key.
- `upgrade.allowDowngrade` defaults to `false`.

## Install receipt

After every successful installation, the backend must write this file at the install root:

```text
.aip-install.toml
```

Example:

```toml
schema = 1
protocol = 1
appId = "com.example.app"
name = "Example App"
version = "1.2.3"
versionCode = 10203
```

Rules:

- `payload.zip` must not contain `.aip-install.toml`; the backend reserves that path.
- The receipt must be a regular UTF-8 TOML file, must not be a reparse point, and is limited to 64 KiB.
- `schema` must be `1`, and `protocol` must match the current AIP protocol number.
- A missing receipt means a pre-receipt installation and may be handled as a legacy upgrade.
- A malformed receipt, unknown schema, or application identity mismatch must abort installation; never guess and overwrite.
- The receipt identifies the app and version. It is not a signature and is not a trust boundary.

## Operations

| Condition | `operation` | Default |
| --- | --- | --- |
| Directory is missing or empty | `install` | Allowed |
| Receipt is missing | `upgrade` | Allowed as a legacy installation |
| New `versionCode` is greater | `upgrade` | Allowed |
| Version codes are equal | `reinstall` | Allowed |
| New `versionCode` is lower | `downgrade` | Blocked unless `allowDowngrade = true` |
| No codes and display versions are equal | `reinstall` | Allowed |
| No codes and order is unknown | `upgrade` | Allowed |
| `appId` differs | `installState` with upgrade shape | `allowed = false` |

The backend must recompute this table at `startInstall`; it must not trust an earlier `installState` response.

## Upgrade filesystem semantics

Upgrade uses a new private staging tree while preserving unmanaged files:

1. Extract the new payload into a private stage.
2. Read the existing install directory and old receipt.
3. Create a new upgrade stage and copy regular existing files and directories into it.
4. Overlay the new payload; files with the same relative path come from the new release.
5. Write the new `.aip-install.toml`.
6. Rename the old install directory to a backup and commit the upgrade stage.
7. Recreate shortcuts; any post-commit failure must roll back to the old tree.
8. Delete the backup after success.

AIP v1 upgrades do not automatically delete managed files that existed in the previous release but disappeared from the new payload. This prioritizes user-data safety. Applications must tolerate stale files or migrate/clean their own data deliberately.

The upgrade must reject reparse points, symbolic links, and other special objects in the existing tree so a copy cannot escape the installation root.

## Message flow

```text
client ── queryInstallState ──> backend
client <── installState ─────── backend
client ── set* + startInstall ─> backend
backend ── installProgress ────> client
backend ── installFinished ────> client
```

- `queryInstallState` and `installState` are UI guidance only.
- If an older backend ignores the query, the client must still allow installation to continue.
- `installFinished.operation` may report the completed `install`, `upgrade`, `reinstall`, or `downgrade`.
- Only `installFinished` completes installation.

## Compatibility

- Pre-receipt packages do not need to be republished. Their first upgrade is a legacy merge that writes a new receipt.
- An older client can install a release with version metadata; it does not query state, but the new backend still enforces downgrade policy.
- A newer client can connect to an older backend; the unknown query is ignored and the UI must not block installation because of that.
- New optional fields, messages, and receipts do not require an AIP protocol-number bump.
