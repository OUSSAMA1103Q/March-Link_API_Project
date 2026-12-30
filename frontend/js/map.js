(function () {
  // Open EOxCloudless satellite tiles. No API key. Non-commercial student use.
  // Esri World Imagery is clearer, but its terms require an ArcGIS license.
  // Google satellite tiles need a private API key, so they are not used.
  const TILE_URL =
    "https://tiles.maps.eox.at/wmts/1.0.0/s2cloudless-2025_3857/default/GoogleMapsCompatible/{z}/{y}/{x}.jpg";
  const ATTRIBUTION =
    'EOxCloudless <a href="https://cloudless.eox.at">https://cloudless.eox.at</a> by <a href="https://eox.at">EOX IT Services GmbH</a> (Contains modified Copernicus Sentinel data 2025)';
  const DEFAULT_ZOOM = 17;
  const FALLBACK_CENTER = { latitude: 36.7266, longitude: 10.2259 };

  function escapeHtml(value) {
    return window.MarcheLinkHtml.escapeHtml(value);
  }

  function numberedIcon(label, highlighted) {
    return L.divIcon({
      className: "building-marker" + (highlighted ? " highlighted" : ""),
      html: "<span>" + escapeHtml(label) + "</span>",
      iconSize: [42, 42],
      iconAnchor: [21, 21],
    });
  }

  function renderMarketMap(elementId, options) {
    const el = document.getElementById(elementId);
    if (!el) return null;
    if (typeof L === "undefined") {
      el.innerHTML = '<div class="alert error">The map library did not load. Check the network, then refresh.</div>';
      return null;
    }

    const buildings = options.buildings || [];
    const center = options.center || FALLBACK_CENTER;
    const highlightId = options.highlightId || null;
    const selectable = Boolean(options.selectable);
    const onSelect = options.onSelect;

    el.innerHTML = "";
    const map = L.map(el).setView([center.latitude, center.longitude], DEFAULT_ZOOM);
    L.tileLayer(TILE_URL, {
      maxZoom: 18,
      maxNativeZoom: 16,
      attribution: ATTRIBUTION,
    }).addTo(map);

    buildings.forEach((building) => {
      const highlighted = highlightId && Number(highlightId) === Number(building.id);
      const marker = L.marker([building.latitude, building.longitude], {
        icon: numberedIcon(building.building, highlighted),
        title: building.building,
      }).addTo(map);
      const availability = building.available ? "Available" : "Unavailable";
      marker.bindPopup(
        "<strong>" +
          escapeHtml(building.building) +
          "</strong><br>" +
          escapeHtml(building.name) +
          "<br>" +
          escapeHtml(availability) +
          "<br><em>Placeholder position</em>"
      );
      if (selectable && onSelect) {
        marker.on("click", () => onSelect(building));
      }
    });

    setTimeout(() => map.invalidateSize(), 80);
    return map;
  }

  window.MarcheLinkMap = {
    TILE_URL,
    DEFAULT_ZOOM,
    renderMarketMap,
  };
})();
