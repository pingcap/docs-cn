---
title: ti fs refresh-file-system-token
summary: 轮转一个文件系统访问令牌，并一次性返回其替换后的明文值。
---

# ti fs refresh-file-system-token

轮转提供的文件系统所有者 Token 或范围受限 Token，并一次性返回其替换值。Token ID 和权限保持不变。默认情况下，认证变更传播后，旧值将停止生效，这个过程大约需要 10 秒。使用 `--grace` 可在你修改应用以使用新 Token 时，让旧 Token 值继续可用。

> **Warning:**
>
> 刷新操作不是幂等的。如果请求成功但你没有收到响应，请不要使用旧 Token 重试。请改为生成另一个 Token，并修改应用以使用它。

> **Note:**
>
> TiDB Cloud CLI (`ti`) 当前处于公开预览阶段。其功能和命令行接口可能会在不另行通知的情况下发生变化。

## 语法 {#syntax}

```text
ti fs refresh-file-system-token
  [--file-system-id <string>]
  [--fs-token <string>]
  [--ttl <duration>]
  [--grace <duration>]
  [--dry-run]
  [--help]
  [--version]
```

## 选项 {#options}

- `--file-system-id <string>`：校验从提供的令牌中解码出的文件系统 ID。加载本地已选中的令牌时，此选项为必需。
- `--fs-token <string>`：提供当前令牌。建议优先使用 `TI_FS_TOKEN`，以避免在 shell 历史记录和进程列表中暴露。默认按以下顺序获取：`TI_FS_TOKEN`，然后是本地已选中的凭证。
- `--ttl <duration>`：设置 Token 的新有效期，换算成秒后必须为正整数，其中所有者 Token 的有效期最长为 365 天，范围受限 Token 的有效期最长为 7 天（`168h`）。如果省略此选项，服务端会沿用原先设置的有效期，但范围受限 Token 的有效期最长为 7 天。
- `--dry-run`：在不轮转令牌的情况下，校验令牌选择、Region、TTL 以及已知的本地挂载冲突。
- `--help`：显示帮助信息。
- `--version`：显示版本信息。
- `--grace <duration>`：让旧值在非负持续时间内继续有效，单位为整秒，最长可达 24 小时。省略此选项或将其设为 `0s` 表示没有宽限期。服务会将该时间窗口缩短为旧 Token 和新 Token 过期时间中较早的那个。在本地会拒绝负值、亚秒值以及超过 24 小时的值。

有关所有命令共享的选项，请参见[全局选项](/ai/ti/reference/ti-cli-reference.md#global-options)。

`--dry-run` 会在不轮转 Token 的情况下验证请求的宽限期。仅当 `--grace` 大于 `0s` 时，它才会包含 `rotation_grace` 检查。

## 示例 {#examples}

对于已挂载的文件系统，在刷新其 Token 之前，请停止写入方、关闭打开的文件，并成功卸载。之后使用新值重新挂载。宽限期不会更新正在运行的挂载中的凭证。

- 请求 5 分钟时间来修改应用以使用新 Token：

    ```bash
    # Inject the current TI_FS_TOKEN from a secret manager before running this command.
    refresh_result=$(mktemp "${TMPDIR:-/tmp}/ti-refreshed-token.XXXXXX") &&
    TI_REGION_CODE="aws-us-east-1" \
    ti fs refresh-file-system-token --grace 5m > "$refresh_result"
    ```

    `mktemp` 会创建一个仅你的用户可访问的新文件。使用保存在 `$refresh_result` 中的 `fs_token`，在[宽限期内修改应用](#update-applications-during-the-grace-period)。将新 Token 保存到你的凭证存储后，删除该临时文件。

- 刷新本地已选中的凭证：

    ```bash
    # ti atomically replaces the local credential after receiving the new token.
    ti fs refresh-file-system-token --file-system-id "<file-system-id>"
    ```

- 刷新由 Secret 管理器提供的令牌：

    ```bash
    # Read the current token without echoing it or storing it in shell history.
    printf 'Current FS token: ' >&2
    read -r -s TI_FS_TOKEN
    printf '\n' >&2
    export TI_FS_TOKEN

    # Capture the one-time replacement in a fresh private file.
    refresh_result=$(mktemp "${TMPDIR:-/tmp}/ti-refreshed-token.XXXXXX") &&
    TI_REGION_CODE="aws-us-east-1" \
    ti fs refresh-file-system-token > "$refresh_result"
    unset TI_FS_TOKEN
    ```

    将 `$refresh_result` 中的 `fs_token` 保存到你的 Secret 管理器中，并修改应用使用的凭证。然后删除该临时文件。

- 在刷新时修改令牌生命周期：

    ```bash
    # Read the current token without echoing it or storing it in shell history.
    printf 'Current FS token: ' >&2
    read -r -s TI_FS_TOKEN
    printf '\n' >&2
    export TI_FS_TOKEN

    # Rotate the token and set its new lifetime to 30 days.
    TI_REGION_CODE="aws-us-east-1" \
    ti fs refresh-file-system-token --ttl 720h
    unset TI_FS_TOKEN
    ```

## 输出

`ti fs refresh-file-system-token` 的 JSON 输出会在 `fs_token` 中包含新的 Token 值。以下字段说明应用还能继续使用旧值多长时间：

| 字段 | 说明 |
| --- | --- |
| `grace_seconds` | 实际宽限期，单位为秒。如果任一 Token 更早过期，则该值可能短于请求值。`0` 表示旧值没有宽限期。 |
| `previous_expires_at` | 旧值停止生效的时间。当 `grace_seconds` 为 `0` 时省略。 |

刷新本地存储的 Token 时，`ti` 会自动更新本地凭证。如果你通过 `TI_FS_TOKEN` 或 `--fs-token` 提供 Token，则必须自行更新该来源。该命令不会更新外部 Secret 管理器或其他应用持有的凭证。

## 在宽限期内修改应用 {#update-applications-during-the-grace-period}

在宽限期内，应用可以使用旧 Token 值或新 Token 值，且权限相同。请在刷新命令返回的 `previous_expires_at` 截止时间之前完成以下步骤：

1. 将新的 `fs_token` 保存到你的 Secret 管理器或应用凭证存储中。
2. 修改每个使用旧 Token 的应用、脚本或 CI 作业。例如，替换其 `TI_FS_TOKEN` 值。对于仅在启动时读取凭证的进程，请重启。
3. 验证这些应用可以使用新值访问其所需路径。截止时间过后，旧值将不再生效。

后续刷新命令请使用新值。在宽限期内，使用旧值刷新会因 `token refresh conflict` 而失败。请等待应用切换到新值后再刷新：再次刷新会使第一次宽限期保留的较旧值失效。

旧值会在 `previous_expires_at` 自动停止生效。不要运行 `delete-file-system-token` 来停用它：两个值共享同一个 Token ID，因此这样也会回收新值。禁用该 Token 也会在截止时间之前同时阻止这两个值。认证变更传播大约需要 10 秒。

## 相关文档 {#related-documentation}

- [`ti fs generate-file-system-token`](/ai/ti/reference/ti-fs-generate-file-system-token.md)
- [TiDB Cloud CLI 故障排查](/ai/ti/reference/ti-troubleshooting.md)
