---
title: 外部存储服务的 URI 格式
summary: 介绍了外部存储服务 Amazon S3、GCS、和 Azure Blob Storage 的 URI 格式。
---

# 外部存储服务的 URI 格式

本文介绍 Amazon S3、GCS、和 Azure Blob Storage 存储服务的 URI 格式。基本格式如下：

```shell
[scheme]://[host]/[path]?[parameters]
```

## 数据导入的 endpoint 限制

从 TiDB v8.5.9 和 v9.0.0 开始，TiDB 会检查 [IMPORT INTO](/sql-statements/sql-statement-import-into.md) 和 [LOAD DATA](/sql-statements/sql-statement-load-data.md) 的远程源 URI 中的每个 `endpoint` 参数。相同的检查也适用于你在 Global Sort 的 `WITH CLOUD_STORAGE_URI` 中指定的 URI。无论是否启用 [Security Enhanced Mode (SEM)](/system-variables.md#tidb_enable_enhanced_security)，都会执行这些检查。

要使用存储提供商的默认 endpoint，请省略 `endpoint` 或将其留空。如果你指定了 endpoint，请使用不包含嵌入式凭证的 HTTP 或 HTTPS URL。其主机必须被 [`tidb_cloud_storage_allowed_endpoints`](/system-variables.md#tidb_cloud_storage_allowed_endpoints) 允许，或匹配以下内置例外之一。

当你使用 S3 客户端访问 Google Cloud Storage (GCS) 或阿里云对象存储服务 (OSS) 时，TiDB 始终允许 `storage.googleapis.com`、`oss-<region>.aliyuncs.com` 和 `<region>.oss.aliyuncs.com`，包括带有存储桶名称前缀的主机。

这些例外仅适用于 S3 客户端。对于原生 OSS SDK（`oss://` 或 `s3://...?provider=oss-sdk`），必须在 `tidb_cloud_storage_allowed_endpoints` 中包含显式的 OSS endpoint。要在默认策略下使用原生 OSS SDK，请省略 `endpoint`。

以下示例展示了当 `tidb_cloud_storage_allowed_endpoints` 为空时，TiDB 如何检查 endpoint。

| 存储 URI | 结果 |
| --- | --- |
| `s3://bucket/data.csv` | 允许。S3 客户端使用默认的 Amazon S3 endpoint。 |
| `s3://bucket/data.csv?endpoint=https://s3.amazonaws.com` | 拒绝。请省略 `endpoint` 以使用默认的 Amazon S3 endpoint。 |
| `s3://bucket/data.csv?endpoint=https://oss-cn-hangzhou.aliyuncs.com` | 允许。S3 客户端访问 OSS。 |

对于 Azure Blob Storage，如果你省略 `endpoint` 或将其留空，TiDB 会检查每个非空的 `account-name` 值是否由 3 到 24 个小写 ASCII 字母或数字组成。更多信息，请参见 [Azure storage account naming rules](https://learn.microsoft.com/en-us/azure/storage/common/storage-account-overview#storage-account-name)。

## Amazon S3 URI 格式

- `scheme`：`s3`
- `host`：`bucket name`
- `parameters`：

    - `access-key`：访问密钥
    - `secret-access-key`：秘密访问密钥
    - `session-token`：临时会话令牌（BR v7.6.0 及之后版本支持）
    - `use-accelerate-endpoint`：是否在 Amazon S3 上使用加速端点，默认为 `false`
    - `endpoint`：Amazon S3 兼容服务自定义端点的 URL，例如 `<https://s3.example.com/>`
    - `force-path-style`：使用路径类型 (path-style)，而不是虚拟托管类型 (virtual-hosted-style)，默认为 `true`
    - `storage-class`：上传对象的存储类别，例如 `STANDARD`、`STANDARD_IA`
    - `sse`：加密上传的服务端加密算法，可以设置为空、`AES256`、`aws:kms` 或 `aws:kms:dsse`
    - `sse-kms-key-id`：如果 `sse` 设置为 `aws:kms` 或 `aws:kms:dsse`，则使用该参数指定 KMS ID
    - `sse-kms-context`：自定义 AWS KMS 加密上下文，值为 UTF-8 编码的 JSON 对象（键名唯一且所有值均为字符串，BR 会自动进行 Base64 编码）。在 URI 中传递时需对 JSON 字符串进行 URL 编码，例如 `sse-kms-context=%7B%22tenant%22%3A%22team-a%22%7D`。使用 AWS S3 时需同时将 `sse` 设置为 `aws:kms` 或 `aws:kms:dsse`。详细信息请参考 [BR S3 服务端加密](/encryption-at-rest.md#br-s3-服务端加密)。（BR v8.5.9 及之后版本支持）
    - `acl`：上传对象的标准 ACL (Canned ACL)，例如 `private`、`authenticated-read`
    - `role-arn`：当需要使用特定的 [IAM 角色](https://docs.aws.amazon.com/zh_cn/IAM/latest/UserGuide/id_roles.html)来访问第三方 Amazon S3 的数据时，使用这个参数来指定 IAM 角色的对应 [Amazon Resource Name (ARN)](https://docs.aws.amazon.com/zh_cn/general/latest/gr/aws-arns-and-namespaces.html)（例如 `arn:aws:iam::888888888888:role/my-role`）。关于使用 IAM 角色访问第三方 Amazon S3 数据的场景，请参考 [AWS 相关文档介绍](https://docs.aws.amazon.com/zh_cn/IAM/latest/UserGuide/id_roles_common-scenarios_third-party.html)。（BR v7.6.0 及之后版本支持）
    - `external-id`：当需要使用特定的 [IAM 角色](https://docs.aws.amazon.com/zh_cn/IAM/latest/UserGuide/id_roles.html)来访问第三方 Amazon S3 的数据时，可能需要同时提供正确的[外部 ID](https://docs.aws.amazon.com/zh_cn/IAM/latest/UserGuide/id_roles_create_for-user_externalid.html) 来确保用户有权限代入该 IAM 角色。这个参数用来指定对应的外部 ID，确保成功代入 IAM 角色。外部 ID 可以是任意字符串，并且不是必须的，一般由控制 Amazon S3 数据访问的第三方来指定。如果第三方对于 IAM 角色没有要求指定外部 ID，则可以不需要提供该参数也能顺利代入对应的 IAM 角色，从而访问对应的 Amazon S3 数据。

以下是用于 TiDB Lightning 和 BR 的 Amazon S3 URI 示例，需要指定文件夹路径 `testfolder`：

```shell
s3://external/testfolder?access-key=${access-key}&secret-access-key=${secret-access-key}
```

以下是用于 TiCDC `sink-uri` 的 Amazon S3 URI 示例：

```shell
tiup cdc:v7.5.0 cli changefeed create \
    --server=http://172.16.201.18:8300 \
    --sink-uri="s3://cdc?endpoint=http://10.240.0.38:9000&access-key=${access-key}&secret-access-key=${secret-access-key}" \
    --changefeed-id="cdcTest" \
    --config=cdc_csv.toml
```

以下是用于 [`IMPORT INTO`](/sql-statements/sql-statement-import-into.md) 的 Amazon S3 URI 示例，需要指定具体的文件名 `test.csv`：

```shell
s3://external/test.csv?access-key=${access-key}&secret-access-key=${secret-access-key}
```

## GCS URI 格式

- `scheme`：`gcs` 或 `gs`
- `host`：`bucket name`
- `parameters`：

    - `credentials-file`：迁移工具节点上凭证 JSON 文件的路径
    - `storage-class`：上传对象的存储类别，例如 `STANDARD` 或 `COLDLINE`
    - `predefined-acl`：上传对象的预定义 ACL，例如 `private` 或 `project-private`

以下是用于 TiDB Lightning 和 BR 的 GCS URI 示例，需要指定文件夹路径 `testfolder`：

```shell
gcs://external/testfolder?credentials-file=${credentials-file-path}
```

以下是用于 [`IMPORT INTO`](/sql-statements/sql-statement-import-into.md) 的 GCS URI 示例，需要指定具体的文件名 `test.csv`：

```shell
gcs://external/test.csv?credentials-file=${credentials-file-path}
```

## Azure Blob Storage URI 格式

- `scheme`：`azure` 或 `azblob`
- `host`：`container name`
- `parameters`：

    - `account-name`：存储账户名
    - `account-key`：访问密钥
    - `sas-token`：共享访问签名令牌
    - `access-tier`：上传对象的存储类别，例如 `Hot`、`Cool`、`Archive`，默认值为该存储账户的默认访问层。
    - `encryption-scope`：服务端的[加密范围 (Encryption Scope)](https://learn.microsoft.com/zh-cn/azure/storage/blobs/encryption-scope-manage?tabs=powershell#upload-a-blob-with-an-encryption-scope)
    - `encryption-key`：服务端使用的[加密密钥 (Encryption Key)](https://learn.microsoft.com/zh-cn/azure/storage/blobs/encryption-customer-provided-keys)，采用的加密算法为 AES256

以下是用于 BR 的 Azure Blob Storage URI 示例，需要指定文件夹路径 `testfolder`：

```shell
azure://external/testfolder?account-name=${account-name}&account-key=${account-key}
```
