(function () {
  "use strict";

  let mapa = null;
  let marcadorBus = null;
  let paraderos = [];
  let limites = null;
  let temporizadorRefresco = null;
  let ultimoTamano = "";

  function escapar(texto) {
    return String(texto).replace(/[&<>"']/g, function (caracter) {
      return {
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;",
      }[caracter];
    });
  }

  function inicializar(lista) {
    paraderos = Array.isArray(lista) ? lista : [];
    const contenedor = document.getElementById("mapa-ruta");
    if (!window.L || !contenedor || paraderos.length === 0 || mapa) {
      return;
    }
    const puntos = paraderos.map(function (paradero) {
      return [paradero.lat, paradero.lng];
    });
    if (puntos.some(function (punto) {
      return !Number.isFinite(punto[0]) || !Number.isFinite(punto[1]);
    })) {
      return;
    }
    mapa = L.map(contenedor).setView(puntos[0], 12);
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
      maxZoom: 19,
    }).addTo(mapa);
    L.polyline(puntos, { color: "#0284c7", weight: 4, opacity: 0.8 }).addTo(mapa);
    paraderos.forEach(function (paradero) {
      const marcador = L.marker([paradero.lat, paradero.lng]).addTo(mapa);
      marcador.bindTooltip(String(paradero.numero), { direction: "top" });
      marcador.bindPopup(
        "<strong>" + escapar(paradero.numero) + " · " + escapar(paradero.nombre) + "</strong><br>" +
        escapar(paradero.distrito)
      );
    });
    limites = L.latLngBounds(puntos);
    mapa.fitBounds(limites, { padding: [24, 24] });
    observarTamano(contenedor);
  }

  function observarTamano(contenedor) {
    if (typeof ResizeObserver === "undefined") {
      return;
    }
    const observador = new ResizeObserver(function () {
      if (!mapa) {
        return;
      }
      const rect = contenedor.getBoundingClientRect();
      const tamano = Math.round(rect.width) + "x" + Math.round(rect.height);
      if (tamano === ultimoTamano) {
        return;
      }
      ultimoTamano = tamano;
      mapa.invalidateSize();
    });
    observador.observe(contenedor);
  }

  function etiqueta(modalidad) {
    return modalidad === "VUELTA" ? "VUELTA" : "IDA";
  }

  function iconoBus(modalidad) {
    return L.divIcon({
      className: "bus-marker",
      html: "<span>" + escapar(etiqueta(modalidad)) + "</span>",
      iconSize: [52, 24],
      iconAnchor: [26, 12],
    });
  }

  function moverBus(numero, modalidad) {
    if (!window.L || !mapa) {
      return;
    }
    const paradero = paraderos.find(function (item) {
      return item.numero === Number(numero);
    });
    if (!paradero) {
      return;
    }
    const posicion = [paradero.lat, paradero.lng];
    if (!marcadorBus) {
      marcadorBus = L.marker(posicion, {
        icon: iconoBus(modalidad),
        zIndexOffset: 1000,
      }).addTo(mapa);
    } else {
      marcadorBus.setLatLng(posicion);
      marcadorBus.setIcon(iconoBus(modalidad));
    }
    marcadorBus.bindPopup(
      "Bus · " + escapar(etiqueta(modalidad)) + " · paradero " + escapar(paradero.numero)
    );
    mapa.panTo(posicion);
  }

  function ocultar() {
    if (mapa && marcadorBus) {
      mapa.removeLayer(marcadorBus);
      marcadorBus = null;
    }
  }

  function refrescar(turno) {
    if (!window.L || !mapa) {
      return;
    }
    clearTimeout(temporizadorRefresco);
    temporizadorRefresco = setTimeout(() => {
      const map = mapa;
      map.invalidateSize();
      const numero = turno && turno.paradero ? turno.paradero.numero : null;
      if (numero !== null && numero !== undefined) {
        moverBus(numero, turno.modalidad);
      } else if (limites) {
        map.fitBounds(limites, { padding: [24, 24] });
      }
    }, 50);
  }

  window.MapaRuta = {
    inicializar: inicializar,
    moverBus: moverBus,
    ocultar: ocultar,
    refrescar: refrescar,
  };
})();
