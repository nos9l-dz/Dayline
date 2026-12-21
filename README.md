# 昼序 Dayline · v1.0

昼序是一个 Windows 桌面助手。按北京日出日落切换外接屏亮度，查看近五分钟的内存占用，每天收取五个 GitHub 热门项目。收藏后可在本机检索项目说明。

**[下载 Windows x64 免安装包](https://github.com/nos9l-dz/Dayline/releases/download/v1.0/Dayline-v1.0-Windows-x64.zip)** · [版本说明与 SHA-256 校验文件](https://github.com/nos9l-dz/Dayline/releases/tag/v1.0)

1. 将下载的 ZIP **完整解压**，保留 `_internal` 文件夹，在解压目录内双击 `Dayline.exe`。无需另装 Python。此版本未做代码签名。
2. 窗口由 Chrome 或 Edge 承载，也可用默认浏览器打开。调光初始关闭，首次开启前请检查日夜预设。当前仅支持一台活动显示器。
3. 关掉窗口后，程序仍在托盘运行。单击图标重新打开，右键选择“退出昼序”结束后台服务。如果已运行源码版，请先从托盘退出旧实例。程序不会设置开机自启。

### 界面预览

| 日间 | 夜间 |
| --- | --- |
| ![日间概览](docs/day.png) | ![夜间概览](docs/night.png) |

以上为测试环境截图，亮度由模拟设备提供，榜单和内存读数随时间变化。

## 第一次使用

1. 在概览查看当前外接显示器的真实亮度。拖动大滑杆会在放开时写入并回读，点击下面两个时间段分别编辑白天、夜间预设。
2. 自动调光初始关闭。开启后即时按北京日出 / 日落套用 60% / 30% 默认预设（可改）。直接切换，无渐变。手动调节后暂停到北京时间次日 00:00，关掉程序重开也保留当日暂停。可以点“立即恢复”。如果程序在午夜未运行，下次启动按对应时段恢复。
3. 日夜主题独立于硬件开关。点右上角外观切换，或在设置选择“跟随日出日落”。每天从 [Open-Meteo](https://open-meteo.com/) 更新北京当天及之后六天的日出日落，断网仍使用已有日期。全部过期后停止自动写入，外观临时按 07:00 / 18:00 切换。
4. 内存面板显示系统占用率、已用和总量，每约 3 秒采样，最近 5 分钟仅存于内存。不会清理、关闭或限制程序。
5. 精选默认 09:00 向 Windows 发送一条包含五个项目名称的托盘通知。当天较晚启动会补发，不补历史日报。系统专注模式或通知设置可能隐藏横幅。关闭程序后不再调光或发通知。右上角刷新更新数据，不会重复推送。
6. 默认读取 [GitHub Trending 日榜](https://github.com/trending?since=daily) 的前 5 项。若页面结构变化或不可用，退回 [GitHub REST 搜索](https://docs.github.com/en/rest/search/search) 的近七天新建非复刻、非归档仓库，按总星标数排序。页面会标出不同口径。两者均不可用时，展示最近缓存与时间，不用旧数据冒充今日。
7. 点书签保存到昼序本机收藏，不会对 GitHub 账号加星。从 GitHub REST API 获取公开 README 的前 220 KB，清理后保留前 80 段正文供检索。请求失败时仍保留简介，可在项目收藏页重试。取消收藏会删除本地条目。
8. 项目收藏中留空整理近期收藏，或输入关键词查找。默认使用关键词、中文二元分词和小型中英词表检索，展示至多 12 个项目的分类、匹配段落和原仓库。默认没有生成式 AI。如果已在本机运行 Ollama，在设置填入已有的本地对话模型名，点保存，再检索时会将命中段落交给本机模型生成带编号的总结。引用仍需读者核对，未接通时退回原文摘录。不使用云端 API 密钥。

## 显示器与异常

当前适配单台活动 DDC/CI 显示器。多屏时停止写入，设备型号改变时需重新确认。若读写受限，检查显示器菜单的 DDC/CI、HDR、节能模式、转接器和信号线，再点“重新检测”。程序不会自动更改 HDR。通过显示器实体键修改可能在下一次读数时识别，程序关闭期间、切换时段临界点或失联时不能保证捕捉。建议用应用内滑杆获得确定的手动优先行为。

## 源码运行与打包

使用 Windows x64 和 Python 3.13，在项目目录打开 PowerShell。日常开发可以只安装 requirements.txt 中的依赖。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-build.txt
.\.venv\Scripts\python.exe -B test_dayline.py
.\.venv\Scripts\pythonw.exe -B main.pyw
```

执行 `.\.venv\Scripts\python.exe -B build.py` 可在 dist 目录生成 Windows x64 压缩包和校验文件。免安装包附带 Python 和依赖的许可文本。用 PowerShell 的 `Get-FileHash .\Dayline-v1.0-Windows-x64.zip -Algorithm SHA256` 可以与发布页的 SHA256SUMS.txt 比对。

### 本地数据与接口

- 程序会访问 Open-Meteo 与 GitHub 公开服务。收藏时会请求对应仓库的 README，无需登录 GitHub。可选的 Ollama 模型由用户自行准备。
- 本地设置、缓存和日志在 `%LOCALAPPDATA%\Dayline`。数据不打包进项目。仅监听 `127.0.0.1:47653`。浏览器页面和服务须同源，请勿把端口开放给外网。
- 服务提供 GET /api/state，以及 POST /api/settings、/api/brightness、/api/detect、/api/refresh、/api/bookmark、/api/summary、/api/open、/api/quit。请求需要 X-Dayline: 1，请使用页面进行操作。
- 在项目目录运行 `python -B test_dayline.py` 执行离线测试。虚拟显示器测试不更改真实亮度，生成式测试模拟模型返回。
- 结构：main.pyw 管理窗口、托盘和本地接口；core.py 负责计划与状态；monitor.py 负责显示器；sources.py 负责公开数据和检索；index.html、style.css、ui.js 负责页面。
