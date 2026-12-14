# Hike Planner 徒步规划器

**在 Codex 里规划户外徒步、登山和穿越。** 提供目的地、出行日期和强度偏好，或导入一份 GPX，生成分日行程、交互路线图和行前提醒。

**Plan hikes, mountain trips, and traverses in Codex.** Share a destination, date, and preferred difficulty, or import a GPX track to get a day-by-day itinerary, an interactive map, and pre-trip notes.

[Preview 效果预览](#preview-效果预览) · [Installation 安装](#installation-安装到-codex) · [Requirements 运行要求](#requirements-运行要求) · [Contributing 贡献](#contributing-贡献)

## Preview 效果预览

下方以 **青城山后山大环线**展示一次实际规划的三部分。天气、通行状态和时间安排均为当次示例。

The Qingcheng Back Mountain loop below shows the three sections of a real planning response. Weather, access status, and timing reflect that example.

### Route and Itinerary 一、青城山后山徒步路线与行程

**2026 年 12 月 24 日｜1 天｜五龙沟上、飞泉沟下**  
**December 24, 2026 · One day · Up Wulong Gorge, down Feiquan Gorge**

| 路线<br>Route | 徒步距离<br>Distance | 累计爬升<br>Ascent | 预计用时<br>Est. time |
| --- | ---: | ---: | ---: |
| 🔴 后山大环线<br>Back Mountain loop | **约 12.5 km** | **约 860 m** | **6–7 小时**<br>6–7 hours |

后山检票口 → 泰安古镇 → 五龙沟 → 又一村 → **白云寺** → 白云古寨 → **翠映湖短渡** → 飞泉沟 → 后山检票口。

Back Mountain entrance → Tai’an Old Town → Wulong Gorge → Youyi Village → **Baiyun Temple** → Baiyun Village → **Cuiying Lake ferry** → Feiquan Gorge → Back Mountain entrance.

| 日期<br>Date | 计划时段<br>Time | 距离<br>Distance | 累计爬升<br>Ascent |
| --- | --- | ---: | ---: |
| 12.24 | **08:30–16:00** | 约 12.5 km | 约 860 m |

**当天安排**　**08:30–09:00** 从后山检票口出发，约 **11:00** 在又一村短休，**12:30–13:00** 到白云寺。下午乘短渡，经飞泉沟下山，争取 **16:00 前后**回到检票口。

**Day plan**　Start at **08:30–09:00**, break in Youyi Village around **11:00**, and reach Baiyun Temple around **12:30–13:00**. Take the short ferry and descend through Feiquan Gorge, aiming to return around **16:00**.

### Route Map 二、徒步路线图

红线标出步行路段，翠映湖两岸之间乘渡船。下方是路线图截图，实际使用时可按段查看、缩放和旋转。

The red line marks the walking route. A ferry connects the two shores of Cuiying Lake. In the generated map, you can select segments, zoom, and rotate.

![青城后山大环线，含起终点、沿途地标、分段菜单和指南针。 Qingcheng Back Mountain loop with trailhead, landmarks, segment selector, and compass.](docs/images/qingcheng-houshan-map.png)

### Tips 三、注意事项

- **封路与停航**　示例中，出行日的步道和渡船状态待核实。若渡船停航，或 **11:30** 还没到又一村，就放弃大环线并按现场指引折返。  
  **Trail and ferry status**　Access was unconfirmed for the trip date. If the ferry is suspended or you have yet to reach Youyi Village by **11:30**, abandon the full loop and follow on-site directions.
- **低温与湿滑**　示例预报约 **0–6 °C**、雨转阴。准备防滑鞋、雨衣、保暖层和头灯。遇路面结冰、持续降雨或溪水上涨，取消大环线。  
  **Cold and slippery conditions**　The example forecast was **0–6 °C**, with rain followed by overcast skies. Bring grippy footwear, rain gear, warm layers, and a headlamp. Skip the loop if there is ice, sustained rain, or rising water.

[查看原始 Codex 回复截图 · View the original Codex response](docs/images/qingcheng-houshan-itinerary.png)

## Output 行程包含什么

| 输出<br>Output | 内容<br>Details |
| --- | --- |
| **路线与行程**<br>Route and itinerary | 起终点、距离、爬升、用时及每日安排。双线的日程共用一张表，同日先红后蓝。<br>Trailheads, distance, elevation gain, time, and a daily schedule. Two routes share one table, with red before blue on each date. |
| **徒步路线图**<br>Route map | 单线用红色，双线用红蓝同图。支持分段、拖动、缩放和旋转，点击指南针恢复北朝上。<br>One route in red or two routes in red and blue. Select segments, pan, zoom, and rotate. Click the compass to reset north-up. |
| **注意事项**<br>Tips | 汇总封路、天气和装备提醒，无法核实时明确标注。<br>Closure, weather, and gear notes, with unconfirmed access clearly marked. |

## Installation 安装到 Codex

### Terminal 终端安装

需要 **Node.js 22.20+**。在 PowerShell、命令提示符或其他终端运行下方命令，为当前用户安装 Skill。

Requires **Node.js 22.20+**. Run this command in PowerShell, Command Prompt, or another terminal to install the skill for your user account.

```shell
npx skills add https://github.com/Chun-7/hike-planner/tree/main/hike-planner --agent codex --global
```

[命令说明 · Vercel Skills CLI reference](https://github.com/vercel-labs/skills/blob/main/docs/commands.md)

### Codex Skill Installer 在 Codex 内安装

在 Codex 中调用 `$skill-installer`，附上本仓库中 [hike-planner/ 子目录](hike-planner/) 的 GitHub 链接。

Invoke `$skill-installer` in Codex and provide the GitHub URL for the [hike-planner/ subdirectory](hike-planner/).

### Manual Installation 手动安装

把完整的 `hike-planner/` 文件夹复制到 `~/.agents/skills/`。只在单个项目中使用时，复制到该项目的 `.agents/skills/`。安装后调用 `$hike-planner`，如未显示可重启 Codex。

Copy the full `hike-planner/` folder to `~/.agents/skills/` for user-wide access or to your project’s `.agents/skills/` for project-only use. Invoke `$hike-planner` after installing. Restart Codex if it does not appear.

[Codex 技能文档 · Codex skills documentation](https://learn.chatgpt.com/docs/build-skills)

## Requirements 运行要求

生成本地行程与交互地图需要 **Python 3.10+**，脚本使用 Python 标准库。已有 GPX 时可离线查看轨迹。查询通行公告、天气、公开地图或地形高程时需要联网。高德步行查询和卫星预览可按需配置。

Local itinerary and map generation requires **Python 3.10+** and uses the standard library. Existing GPX tracks can be viewed offline. Closures, weather, public map data, and terrain elevation require network access. Amap walking directions and satellite previews are optional.

[输入格式与高德配置 · Input format and Amap setup](hike-planner/references/plan-input.md)

<details>

<summary>Preview a GPX from the Terminal 从命令行预览 GPX</summary>

在仓库根目录运行下方命令，将 `route.gpx` 替换为自己的文件路径。输出为 `行程.md` 和可在浏览器打开的 `轨迹地图.html`。

Run this command from the repository root and replace `route.gpx` with the path to your file. It creates `行程.md` (itinerary) and `轨迹地图.html` (browser-based route map).

```shell
python -B hike-planner/scripts/plan_from_gpx.py route.gpx --output-dir hike-output
```

</details>

## What Is a Skill? 什么是技能？

Skill 是 Codex 可以按需加载的任务说明和资源。入口是 `SKILL.md`，其中的 `name` 和 `description` 用于标识技能及说明适用场景。参考资料、脚本和模板都随文件夹一起安装。

A Skill is a folder of instructions and resources that Codex loads on demand. In `SKILL.md`, the `name` and `description` identify the skill and explain when to use it. References, scripts, and templates travel with the folder.

```text
.
├── README.md           使用说明 / Documentation
├── LICENSE             MIT 许可证 / MIT license
├── docs/images/        展示截图 / Preview screenshots
└── hike-planner/
    ├── SKILL.md        技能入口 / Skill instructions
    ├── agents/         Codex 界面配置 / Codex UI metadata
    ├── references/     输入与输出规范 / Input and output guides
    ├── scripts/        行程统计与生成 / Planning and rendering scripts
    └── assets/         地图与网页模板 / Map and page templates
```

[Agent Skills 规范 · Agent Skills specification](https://agentskills.io/specification)

## Contributing 贡献

欢迎反馈路线来源、分日表、地图交互或安装问题。提交 Issue 时可附上复现步骤、预期结果和实际结果。有轨迹样例时，请使用可以公开分享的 GPX。

Reports about route sources, schedules, map controls, and installation are welcome. Include steps to reproduce the problem and the expected and actual results. If a GPX sample helps, use one you can share publicly.

[提交 Issue · Open an issue](https://github.com/Chun-7/hike-planner/issues) · [查看 Pull Requests · View pull requests](https://github.com/Chun-7/hike-planner/pulls)

## License and Data Sources 许可与数据来源

本仓库的 Skill 文件采用 MIT 许可证。地图、GPX 和第三方资料适用各自许可，使用 OpenStreetMap 数据时请保留署名。

The skill files are available under the MIT License. Maps, GPX tracks, and third-party material retain their own licenses. Keep OpenStreetMap attribution when using its data.

[MIT 许可证 · MIT License](LICENSE) · [OpenStreetMap 许可与署名 · OpenStreetMap attribution and license](https://www.openstreetmap.org/copyright)

步道和索道可能因天气或维护临时调整。出发前请复查管理方公告，并按现场指示通行。

Trail and cable car access can change due to weather or maintenance. Recheck official notices before leaving and follow on-site directions.
