# MIDI 可视化编辑器

一个用 Python、Tkinter、mido 和 python-rtmidi 制作的 MIDI 钢琴卷帘编辑器。它可以打开、查看、播放和编辑 MIDI 文件，重点是提供接近编曲软件的音符编辑体验。

## 功能亮点

- 可视化钢琴卷帘：显示音符、音高、力度、BPM、拍号、音色变化和循环范围。
- MIDI 播放：支持播放全部轨道或当前轨道，可从指定小节位置开始播放。
- 播放跟随：播放时红色时间线会跟随移动，必要时自动滚动视图。
- 小地图/总览条：在音符窗下方显示整首歌缩略图、当前视口、循环范围和播放头，可点击或拖动快速跳转。
- 音符编辑：支持新增、删除、拖动、批量移动、批量拉长/缩短、左右边缘调整长度。
- 吸附模式：支持关闭、1/4、1/8、1/16、三连音等常用网格吸附。
- 多选编辑：框选、Ctrl 增减选择、Shift 追加选择、复制、剪切、粘贴、全选。
- 撤回/重做：支持最近 50 步编辑操作。
- 轨道管理：支持轨道静音、独奏、音量、声像和轨道颜色。
- 音色编辑：可在当前位置插入音色变化，也可以把整轨设置为指定 General MIDI 音色。
- BPM 和拍号编辑：支持查看和修改当前位置 BPM、统一全曲 BPM、插入拍号变化。
- 参考轨道：可显示其他轨道作为半透明参考音符。
- 力度/控制器编辑区：底部可编辑力度，也可切换到音量 CC7、表情 CC11、声像 CC10、延音 CC64。
- 节拍器和循环播放：节拍器会跟随 BPM/拍号变化，循环区可直接输入或从播放头设置。
- 预听：点击音符或左侧钢琴键可快速预览声音。
- CLI 工具：可在命令行列出轨道、移调和量化。

## 环境要求

- Python 3.11+
- mido
- python-rtmidi

> 播放声音依赖系统里的 MIDI 输出端口或虚拟 MIDI/软音源。如果听不到声音，请先确认系统有可用 MIDI 输出，并在软件顶部选择正确的输出端口。

## 安装

```powershell
python -m pip install -r requirements.txt
```

也可以使用可编辑安装：

```powershell
python -m pip install -e .
```

## 启动图形界面

打开空编辑器：

```powershell
python main.py --gui
```

直接打开 MIDI 文件：

```powershell
python main.py --gui --file path\to\song.mid
```

## 常用操作

- 空格：播放/暂停全部轨道
- Ctrl+空格：播放/暂停当前轨道
- Esc：停止播放
- Ctrl+Z：撤回
- Ctrl+Y 或 Ctrl+Shift+Z：重做
- Ctrl+C / Ctrl+X / Ctrl+V：复制、剪切、粘贴音符
- Ctrl+A：全选当前轨道音符
- Delete：删除选中音符
- Ctrl+鼠标滚轮：缩放钢琴卷帘
- 鼠标拖动音符：移动音符
- 拖动音符左右边缘：调整音符长度
- 拖动空白区域：框选多个音符
- 双击空白区域：新增音符
- 点击小地图/总览条：跳转到对应位置

## 位置格式

界面中的播放起点、循环起点和循环终点使用类似编曲软件的小节格式：

```text
小节.拍.tick
```

例如：

```text
1.1.000
3.2.000
8.4.060
```

软件会根据 MIDI 文件中的拍号变化重新计算小节和拍位置。

## 命令行用法

列出轨道信息：

```powershell
python main.py --file example.mid --list
```

移调当前轨道：

```powershell
python main.py --file example.mid --track 1 --transpose 2 --output edited.mid
```

按 tick 步长量化当前轨道：

```powershell
python main.py --file example.mid --track 1 --quantize 120 --output edited.mid
```

## 项目结构

```text
midieditor/
  core.py       MIDI 读取、轨道信息、音符提取和写回
  playback.py   MIDI 播放、预听、节拍器和输出端口
  gui.py        Tkinter 可视化编辑器
  cli.py        命令行入口
main.py         项目启动入口
```

## 开发检查

不写入 `__pycache__` 的语法检查：

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
python -c "from pathlib import Path; [compile(Path(p).read_text(encoding='utf-8'), p, 'exec') for p in ['midieditor/gui.py','midieditor/core.py','midieditor/playback.py']]"
```

## 说明

这个项目目前主要面向本地 MIDI 编辑和播放测试。不同系统的 MIDI 输出环境差异较大，如果播放音量、音色或延迟表现不同，优先检查系统 MIDI 输出设备、软音源和音色库配置。
