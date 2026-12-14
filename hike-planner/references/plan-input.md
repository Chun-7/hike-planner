# 行程输入

使用 UTF-8 JSON。文件路径相对于方案 JSON 所在目录，使用当前任务内的真实文件。时间用当地时间，GPX 与点位使用 WGS84。下例仅示范字段，示意地名、网址和数值不能直接当成真实线路。

```json
{
  "destination": "示例山",
  "title": "示例山 · 山谷与垭口",
  "date": "2027-04-30",
  "style": "经典长线",
  "context": "从正式步道入口计时，接驳车程另计。",
  "osm_file": "basemap.osm",
  "routes": [
    {
      "name": "北口进出 · 山谷线",
      "subtitle": "全程徒步",
      "reason": "沿途有可休整的落脚点，适合分两天行走。",
      "coverage": "complete",
      "gpx": "north.gpx",
      "track_index": 1,
      "source_label": "北口步道",
      "route_source": "https://example.org/trail",
      "sources": [{"label": "景区导览", "url": "https://example.org/guide"}],
      "approach": "游客中心乘车",
      "start": "北口",
      "finish": "北口",
      "start_point": [29.58, 103.38],
      "finish_point": [29.58, 103.38],
      "start_kind": "ticket",
      "via": ["山谷", "垭口", "山谷"],
      "segments": ["北口至山谷", "山谷至垭口", "垭口回山谷", "山谷回北口"],
      "estimated": "8–10 小时",
      "days": [
        {"text": "09:00 进山，抵达山谷后休整，约 3–4 小时。", "segments": [1]},
        {"text": "08:00 上垭口，原路返回北口，约 5–6 小时。", "segments": [2,3,4]}
      ],
      "cutoff": "按末班接驳时间留足下撤时间。",
      "points": [{"name": "垭口 · 折返", "point": [29.60, 103.34], "kind": "viewpoint"}],
      "status": "pending",
      "checked_at": "2027-04-21",
      "notice": "待核实出行日通行条件。",
      "lodging": [{"stop": "山谷", "name": "山谷客栈", "arrival": "近步道口，次晨原路接回", "condition": "订不到则提前返回北口，房价待核实。"}]
    }
  ],
  "preparation": [{"text": "提前确定首班车和下山接驳。"}],
  "tips": [
    {"label": "封路与禁入", "text": "积雪可能导致垭口临时管控。", "recheck": "前一晚和出发当天复查。", "source_label": "公告", "source": "https://example.org/notice"},
    {"label": "温度与保暖", "text": "按垭口最低温准备保暖衣物。"}
  ]
}
```

## 输入约定

- `destination` 用目的地简称，`title` 用地图标题，`date` 用首日 YYYY-MM-DD，`style` 描述偏好，`context` 写共同假设。天数由每日安排推算。老方案可使用“YYYY-MM-DD 至 YYYY-MM-DD”。日期不明时先问，纯轨迹预览可省略。
- `routes` 为一至两条完整候选，按保留顺序着红、蓝色。`reason` 只为推荐项填写，`subtitle` 概括特点，`overview` 可补充差异。`approach` 填步行前的接驳，`via` 只填依次经过的中间地名，往返包括折返点。`estimated` 填全线预计步行时间。`cutoff` 写实际限制或清晰标示的建议。
- `coverage: complete` 需真实、连续的 `gpx`、可核验的 `route_source` 与起终点名称和位置。若为用户主动提供的私有轨迹，可用 `source_type: user_gpx` 代替公开链接，不能据此判定开放。`sources` 放辅助资料。避免在链接中保存密钥、令牌、账号及预订参数。GPX 的 `track_index` 从 1 开始。只有用户明确指定局部时才在顶层设 `scope: section`。
- 每个 GPX 的有效 `trkseg` 至少含两个点。顶层路线中的 `segments` 是段名，必须与轨迹段逐一对应。每条路线的 `days` 从行程首日依次填写，每天填 `days[].text` 和 `days[].segments`。段号从 1 开始，按顺序完整覆盖每一段且只用一次。不同天的边界在原步道节点处拆段并共用边界点，不编造连接。纯休整日填空数组。单日可直接把全部段归入一天。旧版多日纯文字数组保留内容，不推测分日里程。双线输出按日排入同一张分日表。
- `status` 为 `open`、`restricted`、`pending` 或 `closed`。前两项需要出行日期、适用的 HTTP(S) `status_source` 及 `checked_at`，缺失时降为待核实。`notice` 写日期、影响、方向和通行条件。封闭候选只需名称、状态和公告信息，不参与绘图。仅当路段满足限制时才可选用受限路线。
- `points` 只用 `ticket`、`temple`、`viewpoint`、`lodging`，`point` 为 [纬度, 经度]。可加 `detail` 与 `source`。起终点由轨迹生成，用同名同坐标表示往返。地标不加入图例。`osm_file` 建议提供覆盖步道周边的 OSM XML。不联网且缺底图时说明只展示轨迹。保留来源署名。
- `lodging` 写落脚点、衔接和退路。有可核验的同日同房型报价时才加 `price`、`checked_at`、`source`，注明人数、税费和退改。仅凭实时价格不判断何时最便宜。`preparation` 和 `tips` 支持 `label`、`text`、`source`、`source_label`、`recheck`，相同条目合并。
- 默认用轨迹高程。公开轨迹缺高程时可用 `--terrain` 查询 [Open Topo Data SRTM 30 米](https://www.opentopodata.org/datasets/srtm/)。查询失败或覆盖不足保留待核实，未获允许不传私人坐标。

## 从公开步道提取 GPX

对已定位的 OpenStreetMap 徒步关系，使用依法取得的本地 OSM XML，包含该关系、成员道路和全部节点。如使用 OpenStreetMap API，可按已核实的数字 ID 取得 `https://api.openstreetmap.org/api/0.6/relation/{ID}/full`。先确认名称、走向和日期条件，再执行：

```text
python -B "<Skill 目录>/scripts/osm_trail.py" "<步道.osm>" <关系数字ID> "<新轨迹.gpx>"
```

只拼接共享节点的有序步道路段。缺段、分支、嵌套、步行限制或方向歧义时停止，查证后再处理。`--reverse` 仅在反向通行已核实后使用。对照实际步道口和住宿点补核衔接。提取出来的轨迹不证明开放，也不自动包含返程或进出村接驳。地图数据使用时保留 [OpenStreetMap 署名及许可](https://www.openstreetmap.org/copyright)。

## 高德步行候选

已有高德工具时可直接查询。使用脚本时需本机环境变量 `AMAP_WEB_SERVICE_KEY`（Web 服务 Key，和下方卫星 JS Key 不同）。从高德核对两个公开地点，用高德 GCJ-02 坐标，输入顺序为经度、纬度。

```powershell
python "<Skill 目录>/scripts/amap_walking.py" "<起点经度>,<起点纬度>" "<终点经度>,<终点纬度>"
```

调用[步行路线规划 v5](https://lbs.amap.com/api/webservice/guide/api/newroute)最多取两条候选。返回 `candidates` 时检查途经点、道路类型与连续性，剔除 `mixed_transport` 和不适合徒步的路段。结果只用于比对，不能作为 WGS84 GPX 导入。遇到 `unavailable`、`no_geometry` 或轨迹缺口时继续核实户外记录、官方步道与公开路网。仅在报告中注明实际采用的来源，不公开密钥和带密钥的请求链接。

## 卫星地图页

独立网页可用高德卫星图及路网。需要自行管理的高德 Web 端 JS API Key 和安全密钥，若 Key 配置了网站白名单，允许本机预览地址。分别将凭据设置到本机进程环境变量 `AMAP_WEB_JS_KEY` 和 `AMAP_JS_SECURITY_CODE`，然后启动单页预览。

```powershell
python "<Skill 目录>/scripts/serve_map.py" "<生成目录>/轨迹地图.html"
```

浏览器打开命令显示的本机地址。安全密钥留在本机代理里；卫星页使用高德官方坐标转换服务处理轨迹和标注，适用于已授权通过该服务处理的位置数据。卫星图不可用时可继续查看早先生成的地形参考图。 [高德卫星图](https://lbs.amap.com/demo/javascript-api-v2/example/layers/satellite) · [高德安全密钥配置](https://lbs.amap.com/api/javascript-api-v2/guide/abc/jscode)


