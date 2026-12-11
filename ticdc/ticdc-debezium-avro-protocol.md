---
title: TiCDC Debezium Avro Protocol
summary: 了解如何配置 TiCDC 使用 Debezium Avro 协议将变更事件发送到 Kafka、消息如何编码，以及数据库结构如何演进。
---

# TiCDC Debezium Avro Protocol

从 v8.5.9 开始，[new architecture TiCDC](/ticdc/ticdc-architecture.md) 支持使用结合了 Debezium 风格变更事件语义与 Confluent Avro wire format 的 Debezium Avro 协议，将 TiDB 变更发送到 Kafka。

在该协议中，TiCDC 仍会生成 Debezium envelope 字段，例如 `before`、`after`、`source`、`op` 和 `ts_ms`，但消息字节会使用 Avro binary 编码，schema id 由 Schema Registry 管理。

与 `protocol=debezium` 相比，`protocol=debezium-avro` 更适合已经使用 Avro deserializer 和 Schema Registry 的下游系统。

## 使用 Debezium Avro

当你使用 Kafka 作为下游 sink 时，请在 `sink-uri` 中指定 `protocol=debezium-avro`，并提供 Schema Registry endpoint。

配置示例如下：

```shell
cdc cli changefeed create \
  --server=http://127.0.0.1:8300 \
  --changefeed-id="kafka-debezium-avro" \
  --sink-uri="kafka://127.0.0.1:9092/topic-name?protocol=debezium-avro&avro-decimal-handling-mode=precise&avro-bigint-unsigned-handling-mode=string" \
  --schema-registry=http://127.0.0.1:8081 \
  --config changefeed_config.toml
```

`--schema-registry` 的值支持 `https` 协议和 `username:password` 认证。用户名和密码必须进行 URL 编码。例如，`--schema-registry=https://username:password@schema-registry-uri.com`。

> **Note:**
>
> Debezium Avro 使用 Schema Registry 的 topic-name subject 行为。一个 Kafka topic 只能包含一张表的数据。你需要配置 topic dispatcher，将每张表路由到独立的 topic。

```toml
[sink]
dispatchers = [
  {matcher = ['*.*'], topic = "tidb_{schema}_{table}"},
]
```

## 数据格式定义

TiCDC 会将一个 DML 事件转换为一个 Kafka 事件。key 和 value 都会以基于 Avro wire format 的 Debezium 模型 payload 进行编码。

### Wire format

每条 Kafka 消息编码如下：

```text
[magic byte][schema id][avro binary payload]
```

### Key 数据格式

key 仅包含主键列或唯一索引列。

以下 JSON 是在进行 Avro binary 编码之前使用的 Debezium Connect schema model。

```json
{
  "schema": {
    "type": "struct",
    "optional": false,
    "name": "{{ClusterID}}.{{SchemaName}}.{{TableName}}Key",
    "fields": [
      {
        "field": "id",
        "type": "int64",
        "optional": false
      }
    ]
  },
  "payload": {
    "id": 1
  }
}
```

#### Avro record 命名（key）

当 TiCDC 将该 key schema 转换为 Avro 并注册到 Schema Registry 时：

- `connect.name` 保留完整的逻辑名称：`{{ClusterID}}.{{SchemaName}}.{{TableName}}Key`
- Avro `name` 变为：`{{TableName}}Key`
- Avro `namespace` 变为：`{{ClusterID}}.{{SchemaName}}`

所有部分都会被清洗为与 Avro 兼容的标识符。

### Value 数据格式

value 是一个 Debezium envelope，包含 `before`、`after`、`source`、`op` 和 `ts_ms`。

其中，`schema` 部分是在进行 Avro binary 编码之前使用的 Debezium Connect schema model。`payload` 部分展示了解码后的 Avro JSON 形式，其中像 `after` 这样的可选结构体会以其完整 record name 作为键。

```json
{
  "schema": {
    "type": "struct",
    "optional": false,
    "name": "{{ClusterID}}.{{SchemaName}}.{{TableName}}Envelope",
    "version": 1,
    "fields": [
      {
        "field": "before",
        "type": "struct",
        "optional": true,
        "name": "{{ClusterID}}.{{SchemaName}}.{{TableName}}Value",
        "fields": [
          {{RowFields}}
        ]
      },
      {
        "field": "after",
        "type": "struct",
        "optional": true,
        "name": "{{ClusterID}}.{{SchemaName}}.{{TableName}}Value",
        "fields": [
          {{RowFields}}
        ]
      },
      {
        "field": "source",
        "type": "struct",
        "optional": false,
        "name": "{{ClusterID}}.{{SchemaName}}.Source",
        "fields": [
          ...
        ]
      },
      {
        "field": "op",
        "type": "string",
        "optional": false
      },
      {
        "field": "ts_ms",
        "type": "int64",
        "optional": false
      }
    ]
  },
  "payload": {
    "source": {
      "version": "2.4.0.Final",
      "connector": "TiCDC",
      "name": "default",
      "ts_ms": 1707103832263,
      "snapshot": null,
      "db": "test",
      "table": "t2",
      "server_id": 0,
      "file": "",
      "pos": 0,
      "row": 0,
      "gtid": null,
      "query": null,
      "thread": null,
      "commit_ts": 447507027004751877,
      "cluster_id": "default"
    },
    "ts_ms": 1707103832957,
    "op": "c",
    "before": null,
    "after": {
      "{{ClusterID}}.{{SchemaName}}.{{TableName}}": {
        "id": 1,
        "name": "Alice"
      }
    }
  }
}
```

#### Avro record 命名（value）

对于 value 相关的 record，TiCDC 采用相同的转换规则：

- Envelope `connect.name`：`{{ClusterID}}.{{SchemaName}}.{{TableName}}Envelope`
- Envelope Avro `name`：`{{TableName}}Envelope`
- Envelope Avro `namespace`：`{{ClusterID}}.{{SchemaName}}`

嵌套的行 record 也遵循相同的模式（例如，同一 namespace 下的 `{{TableName}}`）。

Debezium Avro 对 DML 事件类型的编码方式如下：

- 对于插入事件，`op = "c"`，`before = null`，并且 `after` 包含新行数据。
- 对于修改事件，`op = "u"`，并且 `after` 包含修改后的行数据。如果启用了 old value 输出，则会包含 `before`。
- 对于删除事件，`op = "d"`，`after = null`，并且 `before` 包含被删除的行数据。

## 配置

以下参数会影响 Debezium Avro：

| 参数                                 | 描述                                                                                                                  | 默认值    |
| ------------------------------------ | --------------------------------------------------------------------------------------------------------------------- | --------- |
| `protocol=debezium-avro`             | 启用 Debezium Avro 协议                                                                                               | N/A       |
| `schema-registry`                    | Confluent Schema Registry URL                                                                                         | 必填      |
| `enable-tidb-extension`              | 添加 TiDB 特有的元信息，例如 `tidb_type`，并在与 `avro-enable-watermark` 一起使用时启用内部 watermark / DDL 编码路径 | `false`   |
| `avro-decimal-handling-mode`         | Decimal 处理模式，可选 `precise` 或 `string`                                                                         | `precise` |
| `avro-bigint-unsigned-handling-mode` | 无符号 BIGINT 处理模式，可选 `long` 或 `string`                                                                      | `long`    |
| `avro-enable-watermark`              | 启用用于内部测试的 watermark / DDL 消息                                                                               | `false`   |

在常规 Debezium Avro 场景中，`enable-tidb-extension` 是可选的。不启用它也可以使用基础的 Debezium envelope 字段。

### 约束

- Debezium Avro 需要一个 Schema Registry 端点。
- 一个 Kafka topic 应承载一种表结构。
- 使用 Avro 或 Debezium Avro 时，必须禁用 `force-replicate`。

## DDL 事件和表结构变更

Debezium Avro 不依赖下游消费 DDL 事件。当表结构发生变化时，TiCDC 会在处理 DML 期间通过 Schema Registry 生成并注册新的 schema。

如果 Schema Registry 中的 schema 兼容性检查失败，changefeed 会进入错误状态。

关于操作细节，请参见 [TiCDC Avro Protocol - DDL events and schema changes](/ticdc/ticdc-avro-protocol.md#ddl-events-and-schema-changes)。

## 数据类型映射

Debezium Avro 遵循 Debezium 风格的类型语义，TiCDC 特有的行为由 Avro 选项控制，例如 decimal 和 unsigned bigint 的处理方式。

有关精确的数据类型映射细节及差异，请参见 [TiCDC Debezium Protocol - Data type mapping](/ticdc/ticdc-debezium.md#data-type-mapping)。

## Consumer 实现

使用与 Confluent 兼容的 Avro 反序列化器和 Schema Registry API 来解码消息负载。

更多详情，请参见 [TiCDC Avro Protocol - Consumer implementation](/ticdc/ticdc-avro-protocol.md#consumer-implementation)。

## 兼容性

Schema Evolution 兼容性由 Schema Registry 策略决定。不兼容的 schema 变更可能导致 changefeed 停止。

更多详情，请参见 [TiCDC Avro Protocol - Compatibility](/ticdc/ticdc-avro-protocol.md#compatibility)。