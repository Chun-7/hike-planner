# Hike Planner

**在 Codex 里规划户外徒步、登山和穿越。**

说出目的地、日期和想走的强度，或提供一份 GPX，即可获得**分日行程、交互路线图和行前提醒**。

[效果预览](#效果预览) · [安装到 Codex](#安装到-codex) · [快速试用](#快速试用) · [MIT 许可证](LICENSE)

## 效果预览

**青城山后山 · 五龙沟上、飞泉沟下**  
一日大环线 · 徒步约 **12.5 km** · 累计爬升约 **860 m**

![青城后山大环线的红色路线图，显示起终点、沿途地标、分段菜单和指南针](docs/images/qingcheng-houshan-map.png)

上图来自一次实际规划。完整聊天示例包含追问、分日行程、路线图和出发前提醒。示例中的天气和通行状态以当次查询为准。

<details>
<summary>展开完整聊天效果</summary>

![Codex 中的青城后山一日游完整回复](docs/images/qingcheng-houshan-itinerary.png)

</details>

## 行程包含什么

| 输出 | 内容 |
| --- | --- |
| **路线与行程** | 起终点、徒步距离、累计爬升、预计用时和每一天怎么走。双线的每日安排放在同一张表里，同日先红后蓝。 |
| **徒步路线图** | 单线用红色，双线用红蓝同图。可按路线或路段查看，也可拖动、缩放和旋转。点击指南针恢复北朝上。 |
| **Tip 注意事项** | 封路、天气、保暖及返程提醒。查不到出行日的通行信息时会标明**开放待核实**。 |

## 安装到 Codex

1. 在 Codex 中调用 `$skill-installer`，附上仓库里的 [hike-planner/ 文件夹](hike-planner/) 的 GitHub 链接。
2. 安装后输入 `$hike-planner` 开始规划。如果 Skill 没出现在列表里，重启 Codex。

手动安装时，将整个 `hike-planner/` 复制到 `~/.agents/skills/`。Windows 可在 PowerShell 中用 `Join-Path $HOME '.agents/skills'` 查看该路径。只在单个项目内使用时，放入该项目的 `.agents/skills/`。 [Codex Skill 文档](https://learn.chatgpt.com/docs/build-skills)

## 快速试用

```text
请用 $hike-planner 规划 12 月 24 日青城后山一日游。
上午到后山检票口，想走大环线，尽量步行。请核对步道和渡船通行情况。
```

也可上传两步路、六只脚等工具导出的 GPX，再输入下面这条。

```text
请用 $hike-planner 查看这份 GPX，标出起终点，计算徒步距离和累计爬升。
```

## 运行要求

生成本地行程与交互地图需要 **Python 3.10+**，脚本使用 Python 标准库。已有 GPX 时可离线查看轨迹。查询通行公告、天气、公开地图或地形高程时需要联网。高德步行查询和卫星预览均为可选功能。 [输入格式与高德配置](hike-planner/references/plan-input.md)

<details>
<summary>从命令行预览 GPX</summary>

在仓库根目录运行下方命令，将 `route.gpx` 替换为自己的文件路径。

```shell
python -B hike-planner/scripts/plan_from_gpx.py route.gpx --output-dir hike-output
```

生成的 `行程.md` 可查看文字和统计，`轨迹地图.html` 可在浏览器打开。

</details>

## 许可与数据来源

本仓库的 Skill 文件按 [MIT 许可证](LICENSE) 发布。地图、GPX 和第三方资料适用其各自许可，使用 OpenStreetMap 数据时请保留署名。 [OpenStreetMap 许可与署名说明](https://www.openstreetmap.org/copyright)

步道和索道可能因天气或维护临时调整。出发前请复查管理方公告，并按现场指示通行。
