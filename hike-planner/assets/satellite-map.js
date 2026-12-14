(() => {
  function load(settings) {
    if (window.AMap) return Promise.resolve(window.AMap);
    window._AMapSecurityConfig = { serviceHost: settings.serviceHost };
    return new Promise((resolve, reject) => {
      const script = document.createElement("script");
      const timeout = setTimeout(() => reject(Error("高德地图加载超时")), 12000);
      script.src = "https://webapi.amap.com/maps?v=2.0&key=" + encodeURIComponent(settings.key);
      script.onload = () => {
        clearTimeout(timeout);
        if (window.AMap) resolve(window.AMap);
        else reject(Error("高德地图 SDK 未初始化"));
      };
      script.onerror = () => { clearTimeout(timeout); reject(Error("高德地图未加载")); };
      document.head.append(script);
    });
  }

  function convert(AMap, coordinates) {
    return new Promise((resolve, reject) => {
      const timeout = setTimeout(() => reject(Error("坐标转换超时")), 8000);
      AMap.convertFrom(coordinates, "gps", (status, result) => {
        clearTimeout(timeout);
        if (status === "complete" && result.locations?.length === coordinates.length) resolve(result.locations);
        else reject(Error("坐标转换失败"));
      });
    });
  }

  function heading(map, AMap) {
    const center = map.getCenter();
    const north = new AMap.LngLat(center.getLng(), center.getLat() + 0.001);
    const anchorPixel = map.lngLatToContainer(center);
    const northPixel = map.lngLatToContainer(north);
    const angle = Math.atan2(northPixel.getX() - anchorPixel.getX(),
                            anchorPixel.getY() - northPixel.getY()) * 180 / Math.PI;
    return (angle + 360) % 360;
  }

  window.hikeSatellite = async function (container, routes, pins, settings, onHeading) {
    const AMap = await load(settings);
    const registry = new Map();
    function remember([lat, lon]) {
      const key = lat + "," + lon;
      registry.set(key, [lon, lat]);
      return key;
    }
    const paths = routes.map(route => route.segments.map(segment => segment.path.map(remember)));
    const points = pins.map(pin => remember(pin.point));
    const keys = [...registry.keys()];
    const adjusted = new Map();
    for (let i = 0; i < keys.length; i += 40) {
      const batch = keys.slice(i, i + 40);
      const positions = await convert(AMap, batch.map(key => registry.get(key)));
      batch.forEach((key, index) => adjusted.set(key, positions[index]));
    }
    const map = new AMap.Map(container, {
      viewMode: "2D", rotateEnable: true, pitchEnable: false,
      center: adjusted.get(paths[0][0][0]),
      layers: [new AMap.TileLayer.Satellite(), new AMap.TileLayer.RoadNet()],
    });
    const overlays = [], markerOverlays = [];
    try {
      const ready = new Promise((resolve, reject) => {
        const timeout = setTimeout(() => reject(Error("卫星图加载超时")), 12000);
        map.on("complete", () => { clearTimeout(timeout); resolve(); });
      });
      const colors = ["#ff4141", "#0969ee"];
      paths.forEach((segments, routeIndex) => {
        segments.forEach((path, segmentIndex) => {
          const style = { path: path.map(key => adjusted.get(key)), strokeColor: colors[routeIndex],
                          strokeWeight: routeIndex ? 5 : 8, strokeOpacity: 1,
                          strokeStyle: routeIndex ? "dashed" : "solid",
                          strokeDasharray: [11, 7], isOutline: !routeIndex, outlineColor: "#182322",
                          outlineWidth: 1, lineJoin: "round", lineCap: "round", zIndex: 40 + routeIndex };
          overlays.push({ routeIndex, segmentIndex, line: new AMap.Polyline(style) });
        });
      });
      pins.forEach((pin, index) => {
        const label = document.createElement("span");
        label.className = "hike-satellite-pin";
        label.textContent = ({ endpoint: "◎ ", ticket: "● ", temple: "寺 ", viewpoint: "◆ ", lodging: "■ " })[pin.kind] + pin.name;
        markerOverlays.push({
          routes: pin.routes,
          marker: new AMap.Marker({ position: adjusted.get(points[index]), content: label, title: pin.name }),
        });
      });
      map.add([...overlays.map(item => item.line), ...markerOverlays.map(item => item.marker)]);
      map.setFitView(overlays.map(item => item.line), true, [55, 55, 55, 55]);
      await ready;
    } catch (error) {
      map.destroy();
      throw error;
    }
    const refreshNorth = () => onHeading(heading(map, AMap));
    for (const event of ["rotatechange", "rotateend", "moveend", "zoomend"]) map.on(event, refreshNorth);
    const initialRotation = map.getRotation();
    const originalHeading = heading(map, AMap);
    map.setRotation(initialRotation + 2, true);
    const delta = (heading(map, AMap) - originalHeading + 540) % 360 - 180;
    const sign = delta < 0 ? -1 : 1;
    map.setRotation(initialRotation, true);
    refreshNorth();
    return {
      focus(routeIndex, segmentIndex) {
        const active = routeIndex < 0 && routes.length === 1 ? 0 : routeIndex;
        const visible = overlays.filter(item => (active < 0 || item.routeIndex === active)
                                        && (segmentIndex < 0 || item.segmentIndex === segmentIndex));
        overlays.forEach(item => item.line.setOptions({ strokeOpacity: visible.includes(item) ? 1 : 0.26 }));
        for (const pin of markerOverlays) {
          if (routeIndex < 0 || pin.routes.has(-1) || pin.routes.has(routeIndex)) pin.marker.show();
          else pin.marker.hide();
        }
        if (visible.length) map.setFitView(visible.map(item => item.line), true, [55, 55, 55, 55]);
        refreshNorth();
      },
      rotate(degrees) {
        map.setRotation(((map.getRotation() + sign * degrees) % 360 + 360) % 360, true);
        refreshNorth();
      },
      reset() {
        map.setRotation(0, true);
        refreshNorth();
      },
    };
  };
})();
