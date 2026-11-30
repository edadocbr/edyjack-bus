(function () {
  "use strict";

  const TIPOS = [
    "estado_actual",
    "turno_iniciado",
    "paradero_actualizado",
    "turno_finalizado",
    "subida_registrada",
    "bajada_registrada",
    "subida_rechazada",
    "bajada_rechazada",
  ];
  const ESPERA_MAXIMA = 8000;

  let socket = null;
  let intentos = 0;
  let temporizador = null;
  let ultimoEstado = null;

  function url() {
    const esquema = window.location.protocol === "https:" ? "wss" : "ws";
    return `${esquema}://${window.location.host}/ws/bus`;
  }

  function despachar(tipo, datos) {
    document.dispatchEvent(new CustomEvent(`bus:${tipo}`, { detail: datos }));
  }

  function conectar() {
    if (socket && socket.readyState <= WebSocket.OPEN) {
      return;
    }
    if (temporizador !== null) {
      clearTimeout(temporizador);
      temporizador = null;
    }

    socket = new WebSocket(url());

    socket.addEventListener("open", function () {
      intentos = 0;
      despachar("conexion", { conectado: true });
    });

    socket.addEventListener("message", function (evento) {
      let mensaje;
      try {
        mensaje = JSON.parse(evento.data);
      } catch (error) {
        return;
      }
      if (!TIPOS.includes(mensaje.tipo)) {
        return;
      }
      const datos = mensaje.datos || {};
      if (mensaje.tipo === "estado_actual") {
        ultimoEstado = datos;
      }
      despachar(mensaje.tipo, datos);
    });

    socket.addEventListener("close", function () {
      despachar("conexion", { conectado: false });
      const espera = Math.min(1000 * Math.pow(2, intentos), ESPERA_MAXIMA);
      intentos += 1;
      temporizador = setTimeout(conectar, espera);
    });

    socket.addEventListener("error", function () {
      socket.close();
    });
  }

  window.BusWS = {
    url: url,
    conectar: conectar,
    estado: function () {
      return ultimoEstado;
    },
    tipos: TIPOS,
  };
})();
