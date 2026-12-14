// Detalle de una operación: recorrido en el mapa (HU-14) y perfil de altura y batería (HU-13).
(function () {
  const ruta = JSON.parse(document.getElementById("trayectoria").textContent);
  const perfil = JSON.parse(document.getElementById("perfil-datos").textContent);

  const div = document.getElementById("mapa");
  if (ruta.length && window.L) {
    const mapa = L.map(div, { scrollWheelZoom: false });
    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", { maxZoom: 19, attribution: "© OpenStreetMap" }).addTo(mapa);
    const linea = L.polyline(ruta, { color: "#1B2433", weight: 3 }).addTo(mapa);
    L.circleMarker(ruta[0], { radius: 7, color: "#198754", fillOpacity: 1 }).bindTooltip("Despegue").addTo(mapa);
    L.circleMarker(ruta[ruta.length - 1], { radius: 7, color: "#921D2E", fillOpacity: 1 }).bindTooltip("Aterrizaje").addTo(mapa);
    mapa.fitBounds(linea.getBounds(), { padding: [25, 25], maxZoom: 18 });
  } else {
    div.innerHTML = '<p class="text-muted small p-3">El registro no trae posiciones GPS.</p>';
  }

  const svg = document.getElementById("perfil");
  if (!perfil.length) { svg.outerHTML = '<p class="text-muted small">Sin datos de telemetría.</p>'; return; }
  const W = 640, H = 180, m = { l: 40, r: 40, t: 10, b: 24 };
  const tMax = perfil[perfil.length - 1][0] || 1;
  const hMax = Math.max(10, ...perfil.map(p => p[1]));
  const x = t => m.l + (t / tMax) * (W - m.l - m.r);
  const yh = h => H - m.b - (Math.max(0, h) / hMax) * (H - m.t - m.b);
  const yb = b => H - m.b - (b / 100) * (H - m.t - m.b);
  const ns = "http://www.w3.org/2000/svg";
  const el = (tag, at, txt) => { const e = document.createElementNS(ns, tag); for (const k in at) e.setAttribute(k, at[k]); if (txt) e.textContent = txt; svg.appendChild(e); return e; };
  el("line", { x1: m.l, x2: W - m.r, y1: H - m.b, y2: H - m.b, stroke: "#bbb" });
  el("path", { d: "M" + perfil.map(p => x(p[0]) + "," + yh(p[1])).join("L"), fill: "none", stroke: "#1B2433", "stroke-width": 2 });
  const bat = perfil.filter(p => p[2] !== null);
  if (bat.length) el("path", { d: "M" + bat.map(p => x(p[0]) + "," + yb(p[2])).join("L"), fill: "none", stroke: "#921D2E", "stroke-width": 2, "stroke-dasharray": "5 3" });
  el("text", { x: 4, y: m.t + 8, "font-size": 11, fill: "#1B2433" }, Math.round(hMax) + " m");
  el("text", { x: 4, y: H - m.b, "font-size": 11, fill: "#1B2433" }, "0 m");
  el("text", { x: W - m.r + 4, y: m.t + 8, "font-size": 11, fill: "#921D2E" }, "100 %");
  el("text", { x: W - m.r + 4, y: H - m.b, "font-size": 11, fill: "#921D2E" }, "0 %");
  el("text", { x: m.l, y: H - 6, "font-size": 11, fill: "#666" }, "0 s");
  el("text", { x: W - m.r, y: H - 6, "font-size": 11, fill: "#666", "text-anchor": "end" }, Math.round(tMax) + " s");
  el("text", { x: W / 2, y: H - 6, "font-size": 11, fill: "#666", "text-anchor": "middle" }, "— altura   - - batería");
})();
