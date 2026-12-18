---
title: TiCDC 低延时模式
summary: 了解如何为 TiCDC changefeed 启用低延时模式，包括使用限制、预期延时收益和配置示例。
---

# TiCDC 低延时模式

从 v8.5.9 开始，[TiCDC new architecture](/ticdc/ticdc-architecture.md) 支持低延时模式，作为一项实验特性。它可以在不改变复制正确性的前提下降低复制延时。延时改善效果取决于你的环境和工作负载。

## 使用限制

请在以下限制范围内使用低延时模式：

- 每张表的 Region 数量不超过 300,000。
- 整个 TiCDC 集群中复制的表总数不超过 200,000。
- 每个 TiCDC 节点上复制的表数量不超过 100,000。
- 整个 TiCDC 集群的总复制流量不超过 150 MB/s。

## 预期收益

对于合适的工作负载，与默认的吞吐模式相比，低延时模式可以将 changefeed 的 checkpoint lag 降低约 40% 到 60%。该范围仅供参考，实际改善效果取决于复制表的数量、Region 数量以及复制流量。随着这些指标增加，延时收益通常会下降。

例如，在一组持续 10 分钟的测试中，使用 3 个 TiCDC 节点、约 20 MB/s 流量时，复制 100,000 张表时的 checkpoint lag 降低了约 62%，复制 200,000 张表时降低了约 45%。

低延时模式会增加 CPU 使用率。在上述测试中，与吞吐模式相比，整个 TiCDC 集群的总 CPU 使用率在复制 100,000 张表时增加了约 28%，在复制 200,000 张表时增加了约 24%。在使用低延时模式之前，建议结合实际工作负载进行测试，同时评估 checkpoint lag 和 CPU 使用率，确保集群具备足够的 CPU 容量来承受额外开销，并根据实测结果评估其收益。

## 配置低延时模式

在 changefeed 配置文件中，将顶层 [`performance-mode`](/ticdc/ticdc-changefeed-config.md#performance-mode) 选项设置为 `"low-latency"`。例如，将以下配置保存为 `changefeed.toml`：

```toml
performance-mode = "low-latency"

[filter]
rules = ["test.*"]
```

`rules = ["test.*"]` 表示仅复制 `test` 数据库中的表。请根据你的复制需求调整过滤规则。更多示例请参见 [表过滤](/ticdc/ticdc-filter.md#table-filter)。

使用该配置文件创建一个 changefeed。请将服务器地址和 sink URI 替换为你自己的值：

```shell
cdc cli changefeed create \
    --server="http://127.0.0.1:8300" \
    --changefeed-id="low-latency-example" \
    --sink-uri="mysql://root@127.0.0.1:4000/" \
    --config="changefeed.toml"
```

## 与吞吐模式共存

低延时 changefeed 和吞吐 changefeed 可以在同一个 TiCDC 集群中运行。`performance-mode` 选项对每个 changefeed 独立生效。未显式指定该选项的 changefeed 会使用默认的 `"throughput"` 模式。