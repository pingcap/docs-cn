---
title: 使用 TiUP no-sudo 模式部署运维 TiDB 线上集群
summary: 了解如何使用 TiUP no-sudo 模式部署运维 TiDB 线上集群。
---

# 使用 TiUP no-sudo 模式部署运维 TiDB 线上集群

本文介绍如何使用 TiUP no-sudo 模式部署一个 TiDB 线上集群。

> **注意：**
>
> 对于 CentOS 操作系统，仅支持 CentOS 8 及更高版本。

## 准备用户并配置 SSH 互信

本文以 `tidb` 用户为例进行说明。

1. 以 `root` 用户身份登录所有目标机器，创建名为 `tidb` 的用户并为该用户配置系统资源限制，如下所示：

    > **注意：**
    >
    > 在 no-sudo 模式下，无需为 `tidb` 用户配置免密 sudo，即不需要将 `tidb` 用户添加到 `sudoers` 文件中。

    1. 添加 `tidb` 用户：

        ```shell
        adduser tidb
        ```

    2. 为 `tidb` 用户配置资源限制：

        ```shell
        cat << EOF >>/etc/security/limits.conf
        tidb           soft    nofile         1000000
        tidb           hard    nofile         1000000
        tidb           soft    stack          32768
        tidb           hard    stack          32768
        tidb           soft    core           unlimited
        tidb           hard    core           unlimited
        EOF
        ```

        这些限制可能会通过 PAM 应用到 `tidb` 用户，但 `systemd --user` 启动的服务最终可用的资源限制还取决于 `user@<UID>.service` 自身拿到的限制。

2. 在每台部署目标机器上，为 `tidb` 用户启动 `systemd user` 模式。该步骤是必须的，请勿跳过。

    1. 使用 `tidb` 用户设置 `XDG_RUNTIME_DIR` 环境变量。

        ```bash
        sudo -iu tidb  # Switch to the tidb user
        mkdir -p ~/.bashrc.d
        echo "export XDG_RUNTIME_DIR=/run/user/$(id -u)" > ~/.bashrc.d/systemd
        source ~/.bashrc.d/systemd
        ```

    2. 使用 `root` 用户启动 user service。

        ```shell
        $ uid=$(id -u tidb) # Get the ID of the tidb user
        $ systemctl start user@${uid}.service
        $ systemctl status user@${uid}.service
        user@1000.service - User Manager for UID 1000
        Loaded: loaded (/usr/lib/systemd/system/user@.service; static; vendor preset>
        Active: active (running) since Mon 2024-01-29 03:30:51 EST; 1min 7s ago
        Main PID: 3328 (systemd)
        Status: "Startup finished in 420ms."
        Tasks: 6
        Memory: 6.1M
        CGroup: /user.slice/user-1000.slice/user@1000.service
                ├─dbus.service
                │ └─3442 /usr/bin/dbus-daemon --session --address=systemd: --nofork >
                ├─init.scope
                │ ├─3328 /usr/lib/systemd/systemd --user
                │ └─3335 (sd-pam)
                └─pulseaudio.service
                  └─3358 /usr/bin/pulseaudio --daemonize=no --log-target=journal
        ```

    3. 执行 `systemctl --user`。如果没有报错，说明 `systemd user` 模式已正常启动。

    4. 检查 `user@<UID>.service` 实际拿到的资源限制。

        ```shell
        uid=$(id -u tidb)
        pid=$(systemctl show "user@${uid}.service" --property MainPID --value)
        grep -E "Max (open files|stack size|core file size)" "/proc/${pid}/limits"
        ```

        对于本文示例中的配置，`Max open files` 的 soft/hard 两列都应至少为 `1000000`，`Max stack size` 至少应为 `33554432` 字节，`Max core file size` 应为 `unlimited`。

        该步骤检查的是 user manager 自身的限制。TiUP 管理的服务仍然可能设置自己的 `Limit*` 指令，因此部署后某个服务的实际限制可能低于这里显示的值。如果你需要在部署后进一步确认某个服务的实际限制，请将 `<unit-name>.service` 替换为真实的 unit 名称，并直接检查该服务进程。执行以下命令前，请先切换到 `tidb` 用户，并确认 `XDG_RUNTIME_DIR` 已按步骤 2.1 设置：

        ```shell
        unit=<unit-name>.service
        pid=$(systemctl --user show "$unit" --property MainPID --value)
        grep -E "Max (open files|stack size|core file size)" "/proc/${pid}/limits"
        ```

        如果服务进程的实际限制仍低于预期，请检查生成的 service unit 是否设置了更低的 `Limit*` 指令。对于 TiUP 管理的服务，请在 TiUP 拓扑文件中更新对应的 `resource_control` 配置，然后使用 `tiup cluster reload` 重新生成并应用 service unit。仅修改 `user@<UID>.service` 不能覆盖 service unit 中已经显式设置的更低 `Limit*` 值。

        如果 user manager 的上述限制中任一项仍低于预期，请使用 `root` 用户为 `user@<UID>.service` 配置 system-level drop-in，然后重启 user manager：

        > **警告：** 
        >
        > 重启 user manager 会停止 `tidb` 用户的所有 `systemd --user` 服务。如果 TiUP 管理的服务已经在运行，请在维护窗口内执行，并在重启后重新启动这些服务。

        如果某一项限制已经高于本文示例值，请保留更高的现有值，不要在 drop-in 中将其降低。以下示例假设这三项限制都需要调整。

        ```shell
        uid=$(id -u tidb)
        mkdir -p "/etc/systemd/system/user@${uid}.service.d"
        cat > "/etc/systemd/system/user@${uid}.service.d/resource-limits.conf" <<'EOF'
        [Service]
        LimitNOFILE=1000000
        LimitSTACK=32M
        LimitCORE=infinity
        EOF
        systemctl daemon-reload
        systemctl restart "user@${uid}.service"
        ```

        重启后，请重新执行前面的整段校验命令（包括 `systemctl show ... MainPID`），确认实际值是否已经生效。

3. 使用 `root` 用户执行以下命令，为 systemd 用户 `tidb` 启用驻留。

    ```bash
    loginctl enable-linger tidb
    loginctl show-user -p Linger tidb # This should show: Linger=yes
    ```

    更多详情，参见 [systemd 用户实例的自动启动](https://wiki.archlinux.org/title/Systemd/User#Automatic_start-up_of_systemd_user_instances)。

4. 在中控机上使用 `ssh-keygen` 生成密钥：

    ```shell
    ssh-keygen
    ```

5. 将公钥复制到集群中的其它机器，完成 SSH 互信。

    - 如果你已为 `tidb` 用户设置了密码，可以使用 `ssh-copy-id` 命令将公钥复制到目标机器。

        ```shell
        ssh-copy-id tidb@host
        ```

        将 `host` 替换为目标机器的主机名，并在集群中的其它每台机器上运行 `ssh-copy-id` 命令。

    - 如果你使用其他方法复制公钥，复制完成后请检查 `/home/tidb/.ssh/authorized_keys` 文件的权限。

        ```shell
        chown -R tidb:tidb /home/tidb/.ssh/authorized_keys
        chmod 600 /home/tidb/.ssh/authorized_keys
        ```

## 准备部署拓扑文件

1. 执行以下 TiUP 命令生成拓扑文件。

    ```bash
    tiup cluster template > topology.yaml
    ```

2. 编辑拓扑文件。

    相比常规模式，使用 no-sudo 模式的 TiUP 时，需要在 `topology.yaml` 的 `global` 模块中新增一行 `systemd_mode: "user"`。`systemd_mode` 参数用于设置是否使用 `systemd user` 模式。如果不设置该参数，其默认值为 `system`，表示需要使用 sudo 权限。

    此外，由于 no-sudo 模式下，普通用户 `tidb` 没有权限使用 `/data` 目录作为 `deploy_dir` 和 `data_dir`，因此，你需要选择一个普通用户可以访问的路径。以下示例使用了相对路径，实际使用的路径为 `/home/tidb/data/tidb-deploy` 和 `/home/tidb/data/tidb-data`。拓扑文件的其余部分与常规模式一致。另一种方法是使用 `root` 用户创建目录，然后使用 `chown` 将所有权更改为 `tidb:tidb`。

    ```yaml
    global:
      user: "tidb"
      systemd_mode: "user"
      ssh_port: 22
      deploy_dir: "data/tidb-deploy"
      data_dir: "data/tidb-data"
      arch: "amd64"
      ...
    ```

## 手动修复检查项

> **注意：**
>
> 如果使用最小化安装，请确保已安装 `tar` 包。否则，`tiup cluster check` 命令将会执行失败。

执行 `tiup cluster check topology.yaml --user tidb` 会产生失败的检查项。示例如下：

```bash
Node            Check         Result  Message
----            -----         ------  -------
192.168.124.27  thp           Fail    THP is enabled, please disable it for best performance
192.168.124.27  command       Pass    numactl: policy: default
192.168.124.27  os-version    Pass    OS is CentOS Stream 8
192.168.124.27  network       Pass    network speed of ens160 is 10000MB
192.168.124.27  disk          Warn    mount point / does not have 'noatime' option set
192.168.124.27  disk          Fail    multiple components tikv:/home/blackcat/data/tidb-deploy/tikv-20160/data/tidb-data,tikv:/home/blackcat/data/tidb-deploy/tikv-20161/data/tidb-data are using the same partition 192.168.124.27:/ as data dir
192.168.124.27  selinux       Pass    SELinux is disabled
192.168.124.27  cpu-cores     Pass    number of CPU cores / threads: 16
192.168.124.27  cpu-governor  Warn    Unable to determine current CPU frequency governor policy
192.168.124.27  swap          Warn    swap is enabled, please disable it for best performance
192.168.124.27  memory        Pass    memory size is 9681MB
192.168.124.27  service       Fail    service firewalld is running but should be stopped
```

由于在 no-sudo 模式下，`tidb` 用户没有 sudo 权限，执行 `tiup cluster check topology.yaml --apply --user tidb` 会导致无法自动修复失败的检查项。你需要使用 `root` 用户在目标部署机器上手动修复。

更多信息，请参阅 [TiDB 环境与系统配置检查](/check-before-deployment.md)。请注意，你需要跳过文档中的[手动配置 SSH 互信及 sudo 免密码](/check-before-deployment.md#手动配置-ssh-互信及-sudo-免密码)步骤。

## 部署和管理集群

为了使用上述步骤准备好的 `tidb` 用户而避免重新创建新的用户，执行 `deploy` 命令时需要加上 `--user tidb`，示例如下：

```shell
tiup cluster deploy mycluster v8.5.0 topology.yaml --user tidb
```

> **注意：**
>
> 你需要将上述命令中的 `v8.5.0` 替换为要部署的 TiDB 版本，并将 `mycluster` 替换为你想要为集群指定的名称。

启动集群：

```shell
tiup cluster start mycluster
```

扩容集群：

```shell
tiup cluster scale-out mycluster scale.yaml --user tidb
```

缩容集群：

```shell
tiup cluster scale-in mycluster -N 192.168.124.27:20160
```

升级集群：

```shell
tiup cluster upgrade mycluster v8.2.0
```

## 常见问题

### 启动 `user@.service` 时出现报错 `Trying to run as user instance, but $XDG_RUNTIME_DIR is not set.`

该错误的原因可能是 `/etc/pam.d/system-auth.ued` 文件中缺少 `pam_systemd.so`。

要解决该问题，你可以使用以下命令检查 `/etc/pam.d/system-auth.ued` 文件是否已包含 `pam_systemd.so` 模块的配置。如果没有，则将 `session optional pam_systemd.so` 附加到文件末尾。

```shell
grep 'pam_systemd.so' /etc/pam.d/system-auth.ued || echo 'session     optional      pam_systemd.so' >> /etc/pam.d/system-auth.ued
```
