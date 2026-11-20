# 剪辑标准

## 输入
`剧集/<EP>/` 下需要：
- `剪辑单.md`（必需）
- `剧本.md`（字幕逐字保真用）
- `分镜.md` / `视频提示词.md`（来源核对用，可选）
- `videos/` 或 `制作成果/` 下的素材文件

## 剪辑单字段
见 SKILL.md 第五节。硬要求：
- 每段必须绑定一个真实可读的媒体文件
- 入点/出点必须在素材实际时长内
- 未采用镜头必须写理由
- 字幕必须逐字取自 `剧本.md`

## 命令
```bash
python scripts/edit_tool.py --project-root <项目根> check <EP目录>
python scripts/edit_tool.py --project-root <项目根> --no-subtitles render <EP目录>
python scripts/edit_tool.py --project-root <项目根> verify <EP目录>
```

## 验收
| 项 | 标准 | 实测方式 |
|---|---|---|
| 时长差 | ≤ 0.1s | ffprobe |
| 画幅 | 等于交付规格 | ffprobe |
| 帧率 | 等于交付规格 | ffprobe |
| 响度 | -16 LUFS（可配） | loudnorm 测量 |
| 真峰 | ≤ -1 dBTP | loudnorm 测量 |
| 切点 | 无异常亮度跳变 | 分段色彩观测 |
| 坏帧 | 无 | 疑似坏帧扫描 |

## 已知限制
- 自动接镜需要 `视频提示词.md` 与 `分镜.md` 有场景归属信息
- 画内文字需 Remotion 路径（ffmpeg 无法做版式文字）
- 台词完整性需外部转写后比对