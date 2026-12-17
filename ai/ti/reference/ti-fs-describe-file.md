---
title: ti fs describe-file
summary: 描述文件系统中的一个文件。
---

# ti fs describe-file

描述单个远程路径的元信息。该命令的别名是 `ti fs stat`。

> **注意：**
>
> TiDB Cloud CLI (`ti`) 目前处于公测阶段。其功能和命令行接口可能会在不另行通知的情况下发生变化。

## 语法 {#syntax}

```text
ti fs describe-file
  --path <string>
  [--file-system-id <string>]
  [--fs-token <string>]
  [--help]
  [--version]
```

## 选项 {#options}

- `--path <string>`：文件系统中的文件或目录路径。\[必需]
- `--file-system-id <string>`：选择文件系统。你也可以设置 `TI_FS_FILE_SYSTEM_ID`。
- `--fs-token <string>`：设置文件系统访问令牌。如果省略，命令会使用 `TI_FS_TOKEN` 环境变量。如果两者都未提供，命令会使用为所选文件系统本地存储的令牌。
- `--help`：显示帮助信息。
- `--version`：显示版本信息。

有关所有命令共享的选项，请参见[全局选项](/ai/ti/reference/ti-cli-reference.md#global-options)。

## 示例 {#examples}

- 描述远程文件：

    ```bash
    # Inspect file size, metadata, tags, and revision information.
    ti fs describe-file --file-system-id <file-system-id> --path /reports/report.md
    ```

- 为脚本选择媒体时长和轨道编解码器：

    ```bash
    ti fs describe-file --file-system-id "<file-system-id>" \
      --path /media/clip.mp4 \
      --query '{duration_seconds: media.duration_seconds, codecs: media.streams[].codec}'
    ```

## 输出

默认情况下，此命令以 JSON 格式返回文件或目录的元信息。媒体文件还可以包含一个带有容器和轨道信息的 `media` 对象。

使用 `--output text` 可获得便于阅读的摘要输出。可用时，`File type:` 显示文件类型，`Created:` 以 RFC 3339 格式（UTC）显示创建时间（`btime`）。对于媒体文件，`Media:` 汇总文件信息，`Tracks:` 列出每个轨道的详细信息，例如编解码器、分辨率和帧率。

### 常见元信息

每个结果都包含 `path`、`size_bytes` 和 `is_dir`。其他元信息字段会在适用时包含在结果中。主要字段如下：

| 字段 | 描述 |
| --- | --- |
| `path` | 远程文件或目录路径。 |
| `size_bytes` | 以字节为单位的大小。 |
| `is_dir` | 目录为 `true`；文件为 `false`。 |
| `revision` | 修订版本号。 |
| `mtime` | 以 Unix 秒表示的修改时间。 |
| `btime` | 以 Unix 秒表示的创建时间。 |
| `content_type` | 存储的 MIME 内容类型，例如 `text/plain` 或 `video/mp4`。 |
| `file_type` | 尽可能根据文件内容识别的文件类型；否则根据存储的内容类型或文件扩展名确定。取值包括：`image`、`audio`、`video`、`document`、`archive` 或 `other`。 |
| `mode`, `has_mode` | 数值形式的 POSIX 模式位，以及一个指示是否提供模式元信息的标志。 |
| `resource_id` | 资源标识符。 |
| `nlink` | 硬链接数量。 |
| `tags` | 以键值对形式表示的文件标签。 |
| `semantic_text` | 提取的文本或生成的内容描述。 |
| `degraded` | 如果为 `true`，则返回的元信息可能不完整。 |

非媒体文件的 JSON 示例（省略部分字段）：

```json
{
  "path": "/reports/report.md",
  "size_bytes": 23,
  "is_dir": false,
  "content_type": "text/markdown",
  "file_type": "document"
}
```

### 媒体元信息

TiDB Cloud Filesystem 会检查图像、音频和视频文件的内容，以识别其格式和轨道。检查成功时，CLI 会在常见元信息之外，将返回的信息显示在 `media` 对象中：

| 字段 | 描述 |
| --- | --- |
| `media.file_type` | 根据媒体内容识别的文件类型。 |
| `media.container` | 容器格式的简称或别名，例如 `mov,mp4,m4a,3gp,3g2,mj2`。 |
| `media.format` | 完整格式名称，例如 `QuickTime / MOV`。 |
| `media.start_seconds`, `media.end_seconds` | 以秒为单位的开始和结束时间。 |
| `media.duration_seconds` | 以秒为单位的时长。 |
| `media.width`, `media.height` | 以像素为单位的图像或视频尺寸。 |
| `media.resolution` | 以像素为单位的图像或视频分辨率，例如 `320x240`。 |
| `media.aspect_ratio` | 宽高比，例如 `4:3`。 |
| `media.frame_rate` | 以每秒帧数表示的帧率。 |
| `media.bit_rate` | 以每秒位数表示的比特率。 |
| `media.has_video`, `media.has_audio` | 如果文件分别包含视频轨道或音频轨道，则为 `true`。 |

`media.streams` 中的每个对象描述一个轨道。

| 字段 | 描述 |
| --- | --- |
| `media.streams[].index` | 轨道在文件中的索引。 |
| `media.streams[].type` | 轨道类型，例如 `audio` 或 `video`。 |
| `media.streams[].codec`, `media.streams[].profile` | 轨道编解码器和编解码器配置（Profile）。 |
| `media.streams[].language` | 轨道语言标签。 |
| `media.streams[].start_seconds`, `media.streams[].end_seconds` | 轨道的开始和结束时间（以秒为单位）。 |
| `media.streams[].duration_seconds` | 轨道时长（以秒为单位）。 |
| `media.streams[].width`, `media.streams[].height` | 以像素为单位的帧尺寸。 |
| `media.streams[].resolution` | 以像素为单位的帧分辨率，例如 `320x240`。 |
| `media.streams[].aspect_ratio` | 帧宽高比，例如 `4:3`。 |
| `media.streams[].frame_rate` | 以每秒帧数表示的帧率。 |
| `media.streams[].bit_rate` | 以每秒位数表示的轨道比特率。 |
| `media.streams[].frames` | 轨道中的帧数。 |
| `media.streams[].sample_rate` | 音频采样率（单位为赫兹）。 |
| `media.streams[].channels` | 音频声道数。 |

根据文件内容识别出的类型会同时用于 `file_type` 和 `media.file_type`。例如，仅包含音频的 MP4 即使存储为 `video/mp4`，这两个字段也都会报告为 `audio`。

带有音频轨道的视频文件 JSON 示例（省略部分字段）：

```json
{
  "path": "/media/clip.mp4",
  "size_bytes": 4096,
  "is_dir": false,
  "content_type": "video/mp4",
  "file_type": "video",
  "media": {
    "file_type": "video",
    "duration_seconds": 2.5,
    "width": 320,
    "height": 240,
    "streams": [
      {"index": 0, "type": "video", "codec": "h264", "width": 320, "height": 240},
      {"index": 1, "type": "audio", "codec": "aac", "sample_rate": 44100, "channels": 2}
    ]
  }
}
```

不适用或无法确定的字段会被省略。例如，上述音频轨道没有 `width` 或 `height` 字段。字段被省略并不表示测得的值为零。非媒体文件没有 `media` 对象。当 TiDB Cloud Filesystem 无法确定媒体信息时，也会省略该对象。

## 相关文档 {#related-documentation}

- [TiDB Cloud Filesystem CLI 命令参考](/ai/ti/reference/ti-filesystem.md)