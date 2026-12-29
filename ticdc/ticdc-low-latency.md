---
title: TiCDC 低延迟模式
summary: 了解如何为 TiCDC Changefeed 启用低延迟模式，包括使用限制、预期延迟收益和配置示例。
---

# TiCDC 低延迟模式

从 v8.5.9 开始，[TiCDC 新架构](/ticdc/ticdc-architecture.md)支持低延迟模式，该模式为实验特性。低延迟模式能够降低复制延迟，不会影响数据复制的正确性。具体的延迟收益取决于实际环境和工作负载。

> **警告：**
>
> 该功能目前为实验特性，不建议在生产环境中使用。该功能可能会在未事先通知的情况下发生变化或删除。如果发现 bug，请在 GitHub 上提 [issue](https://github.com/pingcap/ticdc/issues) 反馈。

## 使用限制

使用低延迟模式时，需要满足以下限制：

- 单表的 Region 数量不超过 300,000。
- TiCDC 集群复制的表总数不超过 200,000。
- 单个 TiCDC 节点复制的表数量不超过 100,000。
- TiCDC 集群的总复制流量不超过 150 MiB/s。

## 预期收益

在合适的工作负载下，与默认的吞吐量模式相比，低延迟模式可将 Changefeed checkpoint lag 降低约 40%~60%。该范围仅供参考，实际收益取决于复制的表数量、Region 数量和复制流量。表数量、Region 数量或流量越大，延迟收益通常越低。

例如，在 3 个 TiCDC 节点、约 20 MiB/s 流量、持续 10 分钟的一组测试中，复制 100,000 张表时，checkpoint lag 降低约 62%；复制 200,000 张表时，降幅约为 45%。

低延迟模式会增加 CPU 开销。在上述测试中，与吞吐量模式相比，复制 100,000 张表时，集群 CPU 总使用量增加约 28%；复制 200,000 张表时，增加约 24%。在使用低延迟模式之前，请先用你的实际工作负载进行测试，评估 checkpoint lag（检查点延迟）和 CPU 使用率，确保集群有足够的 CPU 容量来应对额外开销，并根据实测结果评估其收益。

## 配置低延迟模式

在 Changefeed 配置文件中，将顶层配置项 [`performance-mode`](/ticdc/ticdc-changefeed-config.md#performance-mode) 设置为 `"low-latency"`。例如，将以下配置保存为 `changefeed.toml`：

```toml
performance-mode = "low-latency"

[filter]
rules = ["test.*"]
```

其中，`rules = ["test.*"]` 表示仅复制 `test` 库中的表。请按实际需要修改过滤规则；更多规则示例请参考 [Changefeed 日志过滤器](/ticdc/ticdc-filter.md#table-filter-表过滤器)。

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
