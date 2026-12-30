(function () {
  const TILE_URL = "https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png";
  const ATTRIBUTION = '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors';

  function escapeHtml(value) {
    return window.MarcheLinkHtml.escapeHtml(value);
  }

  function numberedIcon(label, highlighted) {
    return L.divIcon({
      className: "building-marker" + (highlighted ? " highlighted" : ""),
      html: "<span>" + escapeHtml(label) + "</span>",
      iconSize: [36, 36],
      iconAnchor: [18, 18],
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
    const center = options.center || { latitude: 36.7542, longitude: 10.2165 };
    const highlightId = options.highlightId || null;
    const selectable = Boolean(options.selectable);
    const onSelect = options.onSelect;

    el.innerHTML = "";
    const map = L.map(el).setView([center.latitude, center.longitude], 16);
    L.tileLayer(TILE_URL, {
      maxZoom: 19,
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
    renderMarketMap,
  };
})();
