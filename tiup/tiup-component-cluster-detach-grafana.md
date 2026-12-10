---
title: tiup cluster detach-grafana
summary: tiup cluster detach-grafana 命令用于将指定的 Grafana 实例移出 TiUP 管理，保留其进程和文件，交由运维人员独立维护。该命令只更新本地 metadata，不连接集群节点或 PD；执行前会校验实例登记信息和记录目录，且没有自动重新接管的命令。
---

# tiup cluster detach-grafana

当某个 Grafana 实例改由独立团队或外部流程维护，不再需要 TiUP 管理时，使用 `tiup cluster detach-grafana` 将其移出 TiUP 管理。该命令只更新本地 metadata（`meta.yaml`），不连接集群节点或 PD，也不会停止服务：现有进程、systemd service、二进制、配置文件、看板和数据都会保留，之后的 TiUP 集群操作不再管理这些实例。修改最初的部署拓扑文件不会影响已登记实例的管理状态。

> **注意：**
>
<<<<<<< HEAD
> 运行 `tiup cluster detach-grafana` 需要 TiUP Cluster v1.17.2 或更高版本。
=======
> 运行 `tiup cluster detach-grafana` 需要 TiUP v1.17.2 或更高版本。
>>>>>>> 76514e0e2c ([release-8.5] tiup: add the tiup cluster detach-grafana command reference (#22160))

> **警告：**
>
> - 本命令没有对应的重新接管（reattach）命令。执行后，TiUP 不再为这些实例保留端口、目录和 systemd 服务名。
> - 执行本命令前，请等待该集群正在进行中的其他 TiUP 操作完成。否则，这些操作可能继续启停或修改已移出 TiUP 管理的 Grafana，甚至使其重新出现在 TiUP 的管理列表中。本命令不会阻止其他 TiUP 操作并发执行；如果该集群存在未完成的两阶段扩容（two-phase scale-out），TiUP 会拒绝执行本命令。
> - 本命令仅适用于 TiDB 集群，不支持 DM 集群。

## 语法

```shell
tiup cluster detach-grafana <cluster-name> [flags]
```

`<cluster-name>` 为集群名字，如果忘记集群名字可通过[集群列表](/tiup/tiup-component-cluster-list.md)查看。

## 选项

### -N, --node（strings，无默认值，必须非空）

- 指定要移出 TiUP 管理的 Grafana 实例 ID，格式为 `host:port`。指定多个实例时，可以使用逗号分隔，也可以重复指定 `-N` 或 `--node` 选项。
- 仅接受集群中已登记的 Grafana 实例；所有目标实例都校验通过后，才会更新 metadata。

### -h, --help

- 输出帮助信息。
- 数据类型：`BOOLEAN`
- 该选项默认关闭，默认值为 `false`。在命令中添加该选项，并传入 `true` 值或不传值，均可开启此功能。

## 目录检查

执行移出操作前，TiUP 会基于本地 metadata 中记录的路径检查目录冲突，避免移出 TiUP 管理后的 Grafana 文件和目录在后续 TiUP 集群操作中被删除或覆盖。

- 目标 Grafana 的位置包括其 deploy、data、log 目录，以及 Grafana 配置中以路径形式出现的值，例如数据目录、数据库文件、证书和日志文件的位置。
- 这些位置不能与同一管理主机上仍受 TiUP 管理的目录重叠（相同、包含或被包含），否则命令会报错退出，metadata 保持不变。检查范围覆盖当前 cluster profile（`TIUP_HOME`）内所有 TiDB 集群登记的相关目录，例如其他受管实例和 Node Exporter、Blackbox Exporter 等监控组件使用的目录。
- TiUP 记录的目录无法判定时，例如是相对路径，或含空白、shell 元字符，命令同样会报错拒绝，并提示先用 `tiup cluster edit-config` 修正。正常部署和扩容写入的 metadata 已满足要求。
- Grafana 的配置项无法判定时，例如数据目录或数据库位置的值含 `%` 或使用了环境变量表达式，命令不会拒绝，而是在确认前逐项给出警告。这些配置项指向的位置没有被检查：如果落在 TiUP 管理的目录内，之后的缩容、销毁或清理会删除或覆盖它。告警无法覆盖所有配置，即使没有告警，也请核实 Grafana 实际使用的文件和目录后再确认。
- `tiup cluster edit-config` 只修改本地拓扑，不会修改远端配置。请先核对远端实际路径，使登记的配置与实际一致后再重试。本命令不提供 `--force` 绕过选项。
- 检查只基于本地 metadata：主机按记录的管理主机匹配，同一台机器在不同集群中记录为不同主机名时，两边的目录不会被互相比较；远端 symlink、挂载点、环境变量和修改过的启动脚本也无法被检查到。检查通过不代表实际目录布局一定安全，仍需人工确认。

## 移出 TiUP 管理后的维护

- 你需要负责被移出实例的启停、版本升级、安全修复、插件、配置、数据库、备份、恢复和看板维护。Prometheus 或 VictoriaMetrics 的地址、认证、TLS 变更后，你需要相应更新 Grafana 数据源。
- 下次 Prometheus 配置刷新时，会移除已移出实例的 `monitor_port_probe` 健康检查目标。该检查只探测 Grafana 的服务端口能否连接，不是 Grafana 展示指标的数据源，也与 TiDB Dashboard 的 Grafana 访问入口无关。你需要自行安排这些实例的健康检查。
- 如果某台主机在本集群中没有其他实例，本集群不再管理该主机的 exporter：后续刷新会移除相应采集目标，但 exporter 进程可能继续运行。接管或清理前，先确认该主机是否由其他集群维护。
- 被移出的实例不再出现在 `tiup cluster display` 的输出中。

### TiDB Dashboard 中的 Grafana 访问入口

将 Grafana 实例移出 TiUP 管理不会修改 PD 中的 Grafana 发现记录（discovery record）。TiDB Dashboard 用这条记录生成 Grafana 的访问入口链接，因此入口不会立即改变。

- 只移出部分实例：后续拓扑刷新会把入口指向剩余的受管实例；即使你手动改为已移出的实例，之后仍可能被改回。
- 移出全部实例：TiUP 不再改写或补建这条记录；如果被移出的 Grafana 更换了地址，你需要自行更新这条记录。

唯一的例外是通过 `tiup cluster scale-in` 移除最后一个受管 Grafana：只有发现记录与 TiUP 为该实例写入的记录一致时，TiUP 才会删除它；删除失败时，后续拓扑刷新会重试。之后新增受管 Grafana 时，入口会改为指向该实例。

> **注意：**
>
> TiUP v1.17.1 及之前的版本在拓扑刷新时，如果集群中没有受管 Grafana，会删除这条记录，而不是保留。

## 输出

tiup-cluster 的执行日志。命令会列出要移出的实例及其影响，确认后才会保存；校验失败或取消确认时，metadata 保持不变。metadata 的保存沿用 TiUP 已有的备份机制；如果保存失败或被中断，请先检查 `meta.yaml` 和备份目录，确认当前状态后再重试。
