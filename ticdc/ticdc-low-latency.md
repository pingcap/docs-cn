---
title: TiCDC 低延迟模式
summary: 了解如何为 TiCDC Changefeed 启用低延迟模式，包括使用限制、预期延迟收益和配置示例。
---

# TiCDC 低延迟模式

从 v8.5.9 开始，[TiCDC 新架构](/ticdc/ticdc-architecture.md)支持低延迟模式，该模式为实验特性。低延迟模式能够降低复制延迟，不会影响数据复制的正确性。具体的延迟收益取决于实际环境和工作负载。

## 使用限制

使用低延迟模式时，需要满足以下限制：

- 单表的 Region 数量不超过 300,000。
- TiCDC 集群复制的表总数不超过 200,000。
- 单个 TiCDC 节点复制的表数量不超过 100,000。
- TiCDC 集群的总复制流量不超过 150 MB/s。

## 预期收益

正常情况下，与默认的吞吐量模式相比，低延迟模式能够将 Changefeed checkpoint lag 降低 50%~60%。具体收益取决于复制的表数量、Region 数量和复制流量。表数量、Region 数量或流量越大，延迟收益越低。

使用前，请使用实际工作负载进行测试，并以实测结果评估低延迟模式的收益。

## 配置低延迟模式

在 Changefeed 配置文件中，将顶层配置项 [`performance-mode`](/ticdc/ticdc-changefeed-config.md#performance-mode) 设置为 `"low-latency"`。例如，将以下配置保存为 `changefeed.toml`：

```toml
performance-mode = "low-latency"

[filter]
rules = ["test.*"]
```

使用该配置文件创建 Changefeed。请将服务地址和 Sink URI 替换为实际值：

```shell
cdc cli changefeed create \
    --server="http://127.0.0.1:8300" \
    --changefeed-id="low-latency-example" \
    --sink-uri="mysql://root@127.0.0.1:4000/" \
    --config="changefeed.toml"
```

## 与吞吐量模式共存

低延迟模式和吞吐量模式的 Changefeed 可以在同一个 TiCDC 集群中共存。`performance-mode` 配置项对每个 Changefeed 独立生效。未设置该配置项的 Changefeed 默认使用 `"throughput"` 模式。
