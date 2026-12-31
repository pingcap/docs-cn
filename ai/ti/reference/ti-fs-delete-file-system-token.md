---
title: ti fs delete-file-system-token
summary: 永久（权限）回收一个文件系统令牌，使其无法再进行身份验证。
---

# ti fs delete-file-system-token

永久回收一个文件系统 Token。回收操作生效后，该 Token 将无法再用于身份验证，也不再显示在 Token 列表中。你可以使用所有者 Token 回收同一文件系统中的任一类 Token，但无法使用范围受限 Token 执行此命令。

回收所有者 Token 时，系统也会回收它签发的所有范围受限 Token，包括已禁用的范围受限 Token。回收同一文件系统中的任意所有者 Token 时，系统还会回收较早签发且未记录签发者的范围受限 Token。

回收所有者 Token 不会影响在 TiDB Cloud 控制台中创建的范围受限 Token，也不会影响使用 TiDB Cloud API 凭据创建的范围受限 Token。要回收这些范围受限 Token，请单独删除它们。

> **Note:**
>
> TiDB Cloud CLI (`ti`) 目前处于公测预览阶段。其功能和命令行接口可能会在不另行通知的情况下发生变化。

## 语法 {#syntax}

```text
ti fs delete-file-system-token
  --token-id <string>
  [--file-system-id <string>]
  [--fs-token <string>]
  [--dry-run]
  [--help]
  [--version]
```

## 选项 {#options}

- `--file-system-id <string>`：指定拥有该令牌的文件系统。使用 TiDB Cloud API 凭证时为必填；当由所有者令牌提供该 ID 时为可选。
- `--token-id <string>`：指定由 list 命令返回的不可变令牌 ID。此选项为必填。
- `--fs-token <string>`：使用文件系统所有者令牌为该请求授予权限。如果省略，命令将使用 `TI_FS_TOKEN` 环境变量。如果两者都未提供，则该命令需要 TiDB Cloud API 凭证和 `--file-system-id`。它不会自动使用本地存储的所有者令牌。
- `--dry-run`：校验凭证、标识符以及已知的本地挂载冲突，而不（权限）回收该令牌。
- `--help`：显示帮助信息。
- `--version`：显示版本信息。

有关所有命令共享的选项，请参见[全局选项](/ai/ti/reference/ti-cli-reference.md#global-options)。

## 示例 {#examples}

- 在验证替代令牌后（权限）回收旧令牌：

    ```bash
    # Revocation is permanent; use disable first when you need a reversible rollout.
    ti fs delete-file-system-token \
      --file-system-id "<file-system-id>" \
      --token-id "<old-token-id>"
    ```

- 使用所有者令牌（权限）回收令牌：

    ```bash
    # The owner token identifies the file system; use the immutable ID of the token being revoked.
    TI_FS_TOKEN="<owner-fs-token>" ti fs delete-file-system-token \
      --token-id "<old-token-id>"
    ```

## 相关文档 {#related-documentation}

- [令牌管理授权](/ai/ti/reference/ti-filesystem.md#token-management-authorization)
- [`ti fs generate-file-system-token`](/ai/ti/reference/ti-fs-generate-file-system-token.md)
- [`ti fs disable-file-system-token`](/ai/ti/reference/ti-fs-disable-file-system-token.md)