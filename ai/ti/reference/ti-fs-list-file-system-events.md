---
title: ti fs list-file-system-events
summary: 使用 TiDB Cloud CLI 按时间范围、类型、状态和作者检查文件系统变更事件，并分页浏览变更日志。
---

# ti fs list-file-system-events

列出某个文件系统已记录的变更事件，按时间从新到旧排序。使用 `--file-system-id` 指定其 ID，并使用 TiDB Cloud API 凭证进行身份验证。文件系统 Token 不能用于为此命令授予权限。

> **Note:**
>
> TiDB Cloud CLI (`ti`) 当前处于公测阶段。其功能和命令行接口可能会在不另行通知的情况下发生变化。

## 语法 {#syntax}

```text
ti fs list-file-system-events
  --file-system-id <string>
  [--type <string>]
  [--status <string>]
  [--author <string>]
  [--author-contains <string>]
  [--start-time <string>]
  [--end-time <string>]
  [--limit <int32>]
  [--before-id <int64>]
  [--all]
  [--help]
  [--version]
```

## 选项 {#options}

| 选项 | 必需 | 说明 |
| --- | --- | --- |
| `--file-system-id <string>` | 是 | 要读取其变更日志的文件系统。必须显式指定此选项；`TI_FS_FILE_SYSTEM_ID` 不能替代它。 |
| `--type <string>` | 否 | 按[事件类型](#event-types)过滤。可重复使用该参数，或使用逗号分隔多个值。如果省略，则包含所有类型。 |
| `--status <string>` | 否 | 按 `started`、`succeeded`、`failed`、`cancelled` 或 `skipped` 过滤。 |
| `--author <string>` | 否 | 精确匹配记录的作者。示例包括：用于 API key 身份验证的 `apikey-<public-key>`、用于控制台用户的电子邮件地址（如 `user@example.com`），以及用于工作区 Token 的 `workspace_token`。 |
| `--author-contains <string>` | 否 | 匹配记录作者中不区分大小写的子字符串。 |
| `--start-time <string>` | 否 | 包含在此时间或之后记录的事件（含该时间）。请指定日期、时间和时区，例如 `2026-12-01T00:00:00Z`。如果省略，则不应用开始时间过滤。 |
| `--end-time <string>` | 否 | 包含在此时间或之前记录的事件（含该时间）。请指定日期、时间和时区，例如 `2026-12-02T00:00:00Z`。如果省略，则不应用结束时间过滤。 |
| `--limit <int32>` | 否 | 页面大小，范围为 0 到 200。默认值为 `0`，表示使用服务默认值 50 个事件。 |
| `--before-id <int64>` | 否 | 返回比此事件 ID 更早的事件。默认值为 `0`，表示从最新一页开始。负值会被拒绝。 |
| `--all` | 否 | 跨页检索所有匹配的事件。`--limit` 控制每页大小。 |
| `--help` | 否 | 显示帮助信息。 |
| `--version` | 否 | 显示版本信息。 |

有关所有命令共享的选项，请参见[全局选项](/ai/ti/reference/ti-cli-reference.md#global-options)。

在时间值中，`T` 用于分隔日期和时间，`Z` 表示 UTC。你可以用时区偏移替换 `Z`：例如，`2026-12-01T08:00:00+08:00` 与 `2026-12-01T00:00:00Z` 表示同一时间。

单独使用 `--start-time` 可查看某个特定时间及之后的事件，单独使用 `--end-time` 可查看某个特定时间及之前的事件。当同时指定两者时，开始时间不能晚于结束时间。CLI 会在发送请求之前拒绝无效的时间戳和颠倒的时间范围。

## 事件类型 {#event-types}

该服务当前记录以下事件类型。请使用 `--type` 并传入精确值。

| 事件类型 | 操作 |
| --- | --- |
| `EventCreateFilesystem` | 创建文件系统。 |
| `EventDeleteFilesystem` | 删除文件系统。 |
| `EventUpdateFilesystem` | 修改文件系统元信息。 |
| `EventUpdateFilesystemQuota` | 修改使用限制。 |
| `EventUpdateFilesystemProject` | 更改关联项目。 |
| `EventUpdateFilesystemExtractConfig` | 修改内容提取配置。 |
| `EventUpdateFilesystemEmbeddingConfig` | 修改嵌入配置。 |
| `EventUpdateFilesystemObjectNamespace` | 修改对象存储命名空间绑定。 |
| `EventDeleteFilesystemObjectNamespace` | 清除对象存储命名空间绑定。 |
| `EventGenerateFilesystemToken` | 生成文件系统 Token。 |
| `EventRevokeFilesystemToken` | 回收文件系统 Token。 |
| `EventActivateFilesystemToken` | 启用文件系统 Token（`ti fs enable-file-system-token`）。 |
| `EventDeactivateFilesystemToken` | 禁用文件系统 Token（`ti fs disable-file-system-token`）。 |
| `EventUpdateMigrationFilesystemState` | 修改文件系统迁移状态。 |

后续可能会新增新的事件类型。要查看你的文件系统已记录了哪些类型，请省略 `--type`，并检查所有页面中的 `events[].type`。使用旧类型名称记录的事件会显示摘要 `Filesystem changed.`，并且无法按类型过滤。

## 示例 {#examples}

- 检查最近失败的操作：

    ```bash
    ti fs list-file-system-events \
      --file-system-id "<file-system-id>" \
      --status failed --limit 20 --output text
    ```

- 检查 Token 生成和回收事件：

    ```bash
    ti fs list-file-system-events \
      --file-system-id "<file-system-id>" \
      --type EventGenerateFilesystemToken,EventRevokeFilesystemToken \
      --output text
    ```

- 检索某个时间范围内的所有事件：

    ```bash
    ti fs list-file-system-events \
      --file-system-id "<file-system-id>" \
      --start-time "2026-12-01T00:00:00Z" \
      --end-time "2026-12-02T00:00:00Z" \
      --all --output text
    ```

- 检索使用特定 TiDB Cloud API key 对执行的所有操作事件。将 `<public-key>` 替换为公钥，并保留 `apikey-` 前缀。

    ```bash
    ti fs list-file-system-events \
      --file-system-id "<file-system-id>" \
      --author "apikey-<public-key>" --all \
      --query 'events[].{type: type, status: status, summary: summary}'
    ```

- 使用第一个示例中的游标读取下一页失败操作：

    ```bash
    ti fs list-file-system-events \
      --file-system-id "<file-system-id>" \
      --status failed --before-id <next-before-id> --limit 20 --output text
    ```

## 输出 {#output}

JSON 输出包含 `file_system_id`、`events`、`total` 以及可选的 `next_before_id` 游标。每个事件都包含 `id`、`created_at`、`type`、`status` 和 `summary`，并在可用时包含 `author`、`resource` 和 `detail`。

存在时，`resource` 对象会通过其 `kind` 以及在可用时的 `id` 和 `name` 来标识受影响的资源。

`total` 统计所有页面中匹配的事件数。一次操作可能会产生多个事件，例如先出现 `started`，随后出现 `succeeded` 或 `failed`，因此该计数可能大于操作数。可使用 `detail.operation_id` 对同一操作的事件进行分组。

使用 `--all` 可自动检索所有匹配事件。若要手动分页，请将 `next_before_id` 传给 `--before-id`，并重复使用原始过滤条件。即使没有更早的事件，服务在返回完整页面时仍可能返回游标，因此下一页可能为空。当 `next_before_id` 被省略时停止。

文本输出会显示 `TIME`、`TYPE`、`STATUS`、`AUTHOR` 和 `SUMMARY` 列、事件计数，以及在存在时显示下一页游标。

该日志记录上述管理操作。读操作、Token 刷新以及在事件开始前就被拒绝的请求不会被记录。[应用日志（Journal）](https://docs.pingcap.com/zh/tidbcloud-filesystem/use-filesystem-journals/)包含由你的应用程序或代理写入的条目，与此日志分开。

## 相关文档 {#related-documentation}

- [在 TiDB Cloud Filesystem 中管理文件系统](https://docs.pingcap.com/zh/tidbcloud-filesystem/manage-filesystem-resources/)
- [TiDB Cloud Filesystem CLI 命令参考](/ai/ti/reference/ti-filesystem.md)