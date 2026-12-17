/* ==========================================================================
   Garissa County Final NBSOS Interactive GIS Atlas (Leaflet + MarkerCluster)
   Directorate of ICT and GIS, County Government of Garissa
   ========================================================================== */

(async function () {
  const map = L.map("map", {
    center: [-0.445, 39.658],
    zoom: 13,
    zoomControl: false,
  });
  L.control.zoom({ position: "topright" }).addTo(map);
  L.control.scale({ imperial: false, position: "bottomright" }).addTo(map);

  // Basemaps (Hybrid = Esri Imagery + Esri Reference/Place Labels, plus OpenStreetMap & more)
  const basemaps = {
    hybrid: L.layerGroup([
      L.tileLayer("https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}", {
        attribution: "Esri World Imagery & Labels | County Government of Garissa",
        maxZoom: 19,
      }),
      L.tileLayer("https://server.arcgisonline.com/ArcGIS/rest/services/Reference/World_Boundaries_and_Places/MapServer/tile/{z}/{y}/{x}", {
        maxZoom: 19,
      }),
      L.tileLayer("https://server.arcgisonline.com/ArcGIS/rest/services/Reference/World_Transportation/MapServer/tile/{z}/{y}/{x}", {
        maxZoom: 19,
        opacity: 0.75,
      }),
    ]),
    osm: L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution: "© OpenStreetMap contributors | County Government of Garissa",
      maxZoom: 19,
    }),
    esri: L.tileLayer("https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}", {
      attribution: "Esri World Imagery | County Government of Garissa",
      maxZoom: 19,
    }),
    carto_light: L.tileLayer("https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png", {
      attribution: "© OpenStreetMap © CARTO",
      maxZoom: 19,
    }),
    carto_dark: L.tileLayer("https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png", {
      attribution: "© OpenStreetMap © CARTO",
      maxZoom: 19,
    }),
    topo: L.tileLayer("https://{s}.tile.opentopomap.org/{z}/{x}/{y}.png", {
      attribution: "© OpenTopoMap",
      maxZoom: 17,
    }),
  };
  let activeBasemap = basemaps.hybrid.addTo(map);
  const bmSelect = document.getElementById("basemap-select");
  function setBasemap(key) {
    if (!basemaps[key]) return;
    map.removeLayer(activeBasemap);
    activeBasemap = basemaps[key].addTo(map);
    if (activeBasemap.bringToBack) activeBasemap.bringToBack();
    bmSelect.value = key;
    document.querySelectorAll(".bm-quick").forEach((b) => b.classList.toggle("active", b.dataset.bm === key));
  }
  bmSelect.addEventListener("change", (e) => setBasemap(e.target.value));
  document.querySelectorAll(".bm-quick").forEach((b) => b.addEventListener("click", () => setBasemap(b.dataset.bm)));

  // Mobile sidebar drawer
  const sidebar = document.getElementById("gis-sidebar");
  document.getElementById("open-sidebar-btn").addEventListener("click", () => sidebar.classList.add("open"));
  document.getElementById("close-sidebar-btn").addEventListener("click", () => sidebar.classList.remove("open"));

  // Coordinates readout
  const coordBar = document.getElementById("coord-bar");
  map.on("mousemove", (e) => {
    coordBar.textContent = `Lat: ${e.latlng.lat.toFixed(5)}, Lon: ${e.latlng.lng.toFixed(5)}`;
  });

  // Load raster overlay manifest
  let manifest = {};
  try {
    manifest = await fetch("assets/overlays/final/manifest.json").then((r) => r.json());
  } catch (e) {
    console.warn("Overlay manifest unavailable", e);
  }

  const activeRasters = {};
  let rasterOpacity = 0.78;
  const legendBody = document.getElementById("legend-body");

  function refreshLegend() {
    const keys = Object.keys(activeRasters);
    if (!keys.length) {
      legendBody.innerHTML = `<div style="color:var(--muted);">Toggle any raster or infrastructure checkbox to view legend items.</div>`;
      return;
    }
    let html = "";
    for (const k of keys) {
      const m = manifest[k];
      if (!m || !m.legend) continue;
      html += `<div style="margin-block-start:0.45rem;font-weight:800;color:var(--brand);">${k.replace(/_/g, " ").toUpperCase()}</div>`;
      for (const item of m.legend) {
        html += `<div style="display:flex;align-items:center;gap:0.4rem;margin-block:0.15rem;">
          <span class="swatch" style="background:${item.color};"></span><span>${item.label}</span>
        </div>`;
      }
    }
    legendBody.innerHTML = html || "Active overlay loaded.";
  }

  function toggleRaster(key, show) {
    if (show) {
      const meta = manifest[key];
      if (!meta) return;
      if (!activeRasters[key]) {
        activeRasters[key] = L.imageOverlay(meta.file, meta.bounds, { opacity: rasterOpacity, interactive: false }).addTo(map);
      }
    } else if (activeRasters[key]) {
      map.removeLayer(activeRasters[key]);
      delete activeRasters[key];
    }
    refreshLegend();
  }

  // Opacity slider
  const opSlider = document.getElementById("opacity-slider");
  const opVal = document.getElementById("opacity-val");
  opSlider.addEventListener("input", () => {
    rasterOpacity = Number(opSlider.value) / 100;
    opVal.textContent = `${opSlider.value}%`;
    Object.values(activeRasters).forEach((ov) => ov.setOpacity(rasterOpacity));
  });

  // Vector layer loader with lazy caching
  const vectorCache = {};
  const VECTOR_CONFIG = {
    tree_zones: {
      url: "data/tree_planting_zones.geojson",
      build: (gj) => L.geoJSON(gj, {
        style: { color: "#C99738", weight: 2.2, fillColor: "#1E5631", fillOpacity: 0.42 },
        onEachFeature: (f, layer) => {
          const p = f.properties;
          layer.bindPopup(
            `<strong style="color:#1E5631;">🌳 ${p.name}</strong><br>
             <b>Zone ID:</b> ${p.zone_id} | <b>Score:</b> ${p.priority_score}/100<br>
             <b>Plantable Area:</b> ${p.plantable_ha} ha | <b>Target Seedlings:</b> ${Number(p.target_seedlings).toLocaleString()}<br>
             <b>Coords:</b> ${p.lat}, ${p.lon}<br>
             <b>Nearest School:</b> ${p.nearest_school}<br>
             <b>Nearest Borehole:</b> ${p.nearest_borehole}<br>
             <b>Prosopis Check:</b> ${p.prosopis_action}<br>
             <b>Species:</b> <i>${p.recommended_species}</i>`
          );
        },
      }),
    },
    schools: {
      url: "data/schools.geojson",
      build: (gj) => {
        const cl = L.markerClusterGroup({ maxClusterRadius: 42 });
        L.geoJSON(gj, {
          pointToLayer: (f, ll) => L.circleMarker(ll, { radius: 6, fillColor: "#D97706", color: "#fff", weight: 1.5, fillOpacity: 0.95 }),
          onEachFeature: (f, l) => {
            const p = f.properties;
            l.bindPopup(`<strong>🏫 ${p.name || "School"}</strong><br>Ward: ${p.ward || "—"}<br>Type: ${p.type || "—"} | Pupils: ${p.pupils ?? "—"}`);
          },
        }).addTo(cl);
        return cl;
      },
    },
    health: {
      url: "data/health_facilities.geojson",
      build: (gj) => {
        const cl = L.markerClusterGroup({ maxClusterRadius: 42 });
        L.geoJSON(gj, {
          pointToLayer: (f, ll) => L.circleMarker(ll, { radius: 6.5, fillColor: "#DC2626", color: "#fff", weight: 1.5, fillOpacity: 0.95 }),
          onEachFeature: (f, l) => {
            const p = f.properties;
            l.bindPopup(`<strong>🏥 ${p.name || "Health Facility"}</strong><br>Ward: ${p.ward || "—"}<br>KEPH Level: ${p.kephl_level || "—"} | Water: ${p.water_on_site || "—"}`);
          },
        }).addTo(cl);
        return cl;
      },
    },
    boreholes: {
      url: "data/boreholes.geojson",
      build: (gj) => {
        const cl = L.markerClusterGroup({ maxClusterRadius: 42 });
        L.geoJSON(gj, {
          pointToLayer: (f, ll) => L.circleMarker(ll, { radius: 6, fillColor: "#0284C7", color: "#fff", weight: 1.5, fillOpacity: 0.95 }),
          onEachFeature: (f, l) => {
            const p = f.properties;
            l.bindPopup(`<strong>💧 Borehole: ${p.village || "Garissa Borehole"}</strong><br>Ward: ${p.ward || "—"}<br>Functional: ${p.functional || "—"} | Depth: ${p.depth_m || "—"}m | Yield: ${p.yield_m3h || "—"} m³/h`);
          },
        }).addTo(cl);
        return cl;
      },
    },
    water_pans: {
      url: "data/water_pans.geojson",
      build: (gj) => {
        const cl = L.markerClusterGroup({ maxClusterRadius: 45 });
        L.geoJSON(gj, {
          pointToLayer: (f, ll) => L.circleMarker(ll, { radius: 5, fillColor: "#0891B2", color: "#fff", weight: 1, fillOpacity: 0.9 }),
          onEachFeature: (f, l) => {
            const p = f.properties;
            l.bindPopup(`<strong>🪣 Water Pan: ${p.name || "Water Pan"}</strong><br>Ward: ${p.ward || "—"} | Elev: ${p.elev_m || "—"}m`);
          },
        }).addTo(cl);
        return cl;
      },
    },
    towns: {
      url: "data/towns.geojson",
      build: (gj) => L.geoJSON(gj, {
        pointToLayer: (f, ll) => L.circleMarker(ll, { radius: 7, fillColor: "#7C3AED", color: "#fff", weight: 2, fillOpacity: 0.95 }),
        onEachFeature: (f, l) => l.bindPopup(`<strong>🏘️ ${f.properties.name}</strong><br>Elev: ${f.properties.elev_m || "—"}m | Lagha Hazard: ${f.properties.nearest_lagha_hazard || "—"}`),
      }),
    },
    refugee_camps: {
      url: "data/refugee_camps.geojson",
      build: (gj) => L.geoJSON(gj, {
        style: { color: "#EA580C", weight: 2, fillOpacity: 0.25 },
        onEachFeature: (f, l) => l.bindPopup(`<strong>⛺ ${f.properties.name}</strong><br>Area: ${f.properties.area_km2 || "—"} km²`),
      }),
    },
    buildings: {
      url: "data/urban_buildings.geojson",
      build: (gj) => L.geoJSON(gj, { style: { color: "#334155", weight: 0.6, fillColor: "#64748b", fillOpacity: 0.45 } }),
    },
    urban_boundary: {
      url: "data/urban_boundary.geojson",
      build: (gj) => L.geoJSON(gj, { style: { color: "#8C2D0D", weight: 2.5, fill: false, dashArray: "6 4" } }),
    },
    flood_1500yr: {
      url: "data/urban_flood_extent_1500yr.geojson",
      build: (gj) => L.geoJSON(gj, { style: { color: "#1D6FB8", weight: 1.5, fillColor: "#62A6FB", fillOpacity: 0.22 } }),
    },
    waterways: {
      url: "data/urban_waterways.geojson",
      build: (gj) => L.geoJSON(gj, { style: { color: "#0E9AA7", weight: 2.2 } }),
    },
    laghas: {
      url: "data/laghas_classified.geojson",
      build: (gj) => L.geoJSON(gj, {
        style: (f) => ({
          color: f.properties.ff_hazard === "Very High" ? "#DC2626" : f.properties.ff_hazard === "High" ? "#EA580C" : "#0284C7",
          weight: f.properties.ff_hazard === "Very High" ? 2.4 : 1.4,
        }),
        onEachFeature: (f, l) => l.bindPopup(`<strong>⛈️ Lagha Segment</strong><br>Hazard: ${f.properties.ff_hazard || "—"} | Upstream: ${f.properties.upstream_km2 || "—"} km²`),
      }),
    },
    subcounties: {
      url: "data/subcounties.geojson",
      build: (gj) => L.geoJSON(gj, {
        style: { color: "#C99738", weight: 2, fill: false },
        onEachFeature: (f, l) => l.bindPopup(`<strong>${f.properties.name} Sub-County</strong><br>Area: ${f.properties.area_km2 || "—"} km² | Schools: ${f.properties.schools || "—"} | Boreholes: ${f.properties.boreholes || "—"}`),
      }),
    },
    catchment_boundary: {
      url: "data/catchment_boundary.geojson",
      build: (gj) => L.geoJSON(gj, { style: { color: "#1E5631", weight: 2.2, fill: false } }),
    },
    seven_forks: {
      url: "data/seven_forks_dams.geojson",
      build: (gj) => L.geoJSON(gj, {
        pointToLayer: (f, ll) => L.circleMarker(ll, { radius: 8, fillColor: "#7b2cbf", color: "#fff", weight: 2, fillOpacity: 0.95 }),
        onEachFeature: (f, l) => {
          const p = f.properties;
          l.bindPopup(`<strong>⚡ ${p.name} Dam</strong><br>Capacity: ${p.capacity_MW} MW | Storage: ${p.storage_MCM} MCM<br>Travel time to Garissa: ${p.travel_time_h_fast}–${p.travel_time_h_slow} hrs`);
        },
      }),
    },
    flood_2024_town: {
      url: "data/flood_2024_town.geojson",
      build: (gj) => L.geoJSON(gj, { style: { color: "#e63946", weight: 1.2, fillColor: "#e63946", fillOpacity: 0.3 } }),
    },
    flood_2023_town: {
      url: "data/flood_2023_town.geojson",
      build: (gj) => L.geoJSON(gj, { style: { color: "#991b1b", weight: 1.2, fillColor: "#991b1b", fillOpacity: 0.28 } }),
    },
  };

  async function toggleVector(key, show) {
    if (show) {
      if (!vectorCache[key]) {
        const cfg = VECTOR_CONFIG[key];
        if (!cfg) return;
        try {
          const gj = await fetch(cfg.url).then((r) => r.json());
          vectorCache[key] = cfg.build(gj);
        } catch (e) {
          console.warn("Failed loading vector", key, e);
          return;
        }
      }
      vectorCache[key].addTo(map);
    } else if (vectorCache[key]) {
      map.removeLayer(vectorCache[key]);
    }
  }

  // Wire all raster & vector checkboxes
  document.querySelectorAll("input[data-raster]").forEach((cb) => {
    cb.addEventListener("change", () => toggleRaster(cb.dataset.raster, cb.checked));
    if (cb.checked) toggleRaster(cb.dataset.raster, true);
  });
  document.querySelectorAll("input[data-vec]").forEach((cb) => {
    cb.addEventListener("change", () => toggleVector(cb.dataset.vec, cb.checked));
    if (cb.checked) toggleVector(cb.dataset.vec, true);
  });

  // Quick Zoom Presets
  document.querySelectorAll(".zoom-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const z = btn.dataset.zoom;
      if (z === "urban") map.setView([-0.445, 39.658], 13);
      else if (z === "catchment") map.fitBounds([[-0.905, 38.254], [0.367, 39.929]]);
      else if (z === "county") map.setView([-0.45, 39.95], 8);
    });
  });

  // Locate Me (GPS)
  document.getElementById("locate-btn").addEventListener("click", () => {
    map.locate({ setView: true, maxZoom: 15 });
  });
  map.on("locationfound", (e) => {
    L.circleMarker(e.latlng, { radius: 8, fillColor: "#16a34a", color: "#fff", weight: 2, fillOpacity: 0.9 })
      .addTo(map)
      .bindPopup("📍 Your current location")
      .openPopup();
  });

  // Simple Distance Measurement Tool
  let measuring = false;
  let pts = [];
  let lineLayer = null;
  const mBtn = document.getElementById("measure-btn");
  mBtn.addEventListener("click", () => {
    measuring = !measuring;
    mBtn.classList.toggle("active", measuring);
    if (!measuring) {
      pts = [];
      if (lineLayer) { map.removeLayer(lineLayer); lineLayer = null; }
      mBtn.textContent = "📏 Measure Distance";
    } else {
      mBtn.textContent = "📏 Click Map (Stop)";
    }
  });
  map.on("click", (e) => {
    if (!measuring) return;
    pts.push(e.latlng);
    if (lineLayer) map.removeLayer(lineLayer);
    lineLayer = L.polyline(pts, { color: "#C99738", weight: 3, dashArray: "6 6" }).addTo(map);
    let dist = 0;
    for (let i = 1; i < pts.length; i++) dist += pts[i - 1].distanceTo(pts[i]);
    const label = dist >= 1000 ? `${(dist / 1000).toFixed(2)} km` : `${Math.round(dist)} m`;
    lineLayer.bindTooltip(`Distance: ${label}`, { permanent: true }).openTooltip();
  });
})();
