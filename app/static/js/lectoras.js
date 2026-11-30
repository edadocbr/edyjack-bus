(function () {
  "use strict";

  const TEXTOS_MOTIVO = {
    pasajero_no_registrado: "DNI no registrado",
    saldo_insuficiente: "Saldo insuficiente",
    viaje_en_curso: "Viaje EN_CURSO activo",
    turno_no_activo: "No hay turno activo",
    viaje_no_en_curso: "El DNI no tiene viaje EN_CURSO en el turno activo",
    dni_invalido: "El DNI debe tener 8 dígitos",
    validacion: "Datos inválidos",
    error_dominio: "Operación rechazada",
  };
  const CONTENEDORES = ["viaje", "datos", "data", "resultado"];
  const TIEMPO_FEEDBACK = 2500;
  const ESTILOS = {
    verde: "border-emerald-300 bg-emerald-100 text-emerald-800",
    rojo: "border-red-300 bg-red-100 text-red-800",
    blanco: "border-slate-300 bg-white text-slate-700",
  };

  function valor(datos, claves) {
    const fuentes = [datos];
    for (const nombre of CONTENEDORES) {
      if (datos && datos[nombre] && typeof datos[nombre] === "object") {
        fuentes.push(datos[nombre]);
      }
    }
    for (const fuente of fuentes) {
      if (!fuente || typeof fuente !== "object") {
        continue;
      }
      for (const clave of claves) {
        if (
          Object.prototype.hasOwnProperty.call(fuente, clave) &&
          fuente[clave] !== null &&
          fuente[clave] !== undefined
        ) {
          return fuente[clave];
        }
      }
    }
    return undefined;
  }

  function detalleTexto(detalle) {
    if (typeof detalle === "string") {
      return detalle;
    }
    if (Array.isArray(detalle)) {
      return detalle
        .map(function (item) {
          if (typeof item === "string") {
            return item;
          }
          if (item && typeof item === "object" && typeof item.msg === "string") {
            return item.msg;
          }
          return item === undefined || item === null ? "" : JSON.stringify(item);
        })
        .filter(Boolean)
        .join("; ");
    }
    if (detalle && typeof detalle === "object") {
      return JSON.stringify(detalle);
    }
    return "";
  }

  function mensajeError(datos) {
    const detalle = detalleTexto(valor(datos, ["detail"]));
    if (detalle) {
      return detalle;
    }
    const motivo = valor(datos, ["motivo", "error"]);
    if (motivo && TEXTOS_MOTIVO[motivo]) {
      return TEXTOS_MOTIVO[motivo];
    }
    return "Operación rechazada";
  }

  function motivoTexto(datos) {
    return mensajeError(datos);
  }

  function paraderoDePaso(paso) {
    const total = window.PARADEROS.length;
    const ciclo = 2 * (total - 1);
    const indice = (((paso - 1) % ciclo) + ciclo) % ciclo;
    const numero = indice < total ? indice + 1 : total * 2 - 1 - indice;
    return window.PARADEROS[numero - 1];
  }

  function formatearMonto(valor) {
    return `S/ ${Number(valor).toFixed(2)}`;
  }

  function observarEstado(actualizar) {
    const manejar = function (evento) {
      actualizar((evento.detail || {}).turno || null);
    };
    for (const tipo of [
      "estado_actual",
      "turno_iniciado",
      "paradero_actualizado",
      "turno_finalizado",
    ]) {
      document.addEventListener(`bus:${tipo}`, manejar);
    }
    if (window.BusWS && BusWS.estado()) {
      actualizar(BusWS.estado().turno || null);
    }
  }

  async function enviar(url, dni) {
    const respuesta = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ dni: dni }),
    });
    const datos = await respuesta.json().catch(function () {
      return {};
    });
    return { respuesta: respuesta, datos: datos };
  }

  function configurarFeedback(configuracion) {
    const entrada = document.getElementById(configuracion.entradaId);
    const formulario = document.getElementById(configuracion.formularioId);
    const feedback = document.getElementById(configuracion.feedbackId);
    let secuencia = 0;
    let temporizador = null;

    function enfocar() {
      entrada.focus();
      entrada.select();
    }

    function mostrar(texto, estilo) {
      clearTimeout(temporizador);
      feedback.textContent = texto;
      feedback.className = "mt-4 rounded-xl border p-4 text-lg font-semibold " + ESTILOS[estilo];
      temporizador = setTimeout(function () {
        feedback.textContent = "";
        feedback.classList.add("hidden");
        enfocar();
      }, TIEMPO_FEEDBACK);
    }

    formulario.addEventListener("submit", async function (evento) {
      evento.preventDefault();
      const dni = entrada.value.trim();
      const valido = configuracion.validar
        ? configuracion.validar(dni)
        : /^\d{8}$/.test(dni);
      if (!valido) {
        mostrar(
          configuracion.mensajeInvalido || "El DNI debe tener exactamente 8 dígitos",
          true
        );
        enfocar();
        return;
      }
      const actual = ++secuencia;
      entrada.value = "";
      try {
        const resultado = await configuracion.ejecutar(dni);
        if (actual === secuencia) {
          mostrar(resultado.texto, resultado.estilo || (resultado.error ? "rojo" : "verde"));
        }
      } catch (error) {
        if (actual === secuencia) {
          mostrar("No se pudo completar la operación", true);
        }
      }
      enfocar();
    });

    enfocar();
  }

  window.Lectoras = {
    textosMotivo: TEXTOS_MOTIVO,
    valor: valor,
    detalleTexto: detalleTexto,
    mensajeError: mensajeError,
    motivoTexto: motivoTexto,
    paraderoDePaso: paraderoDePaso,
    formatearMonto: formatearMonto,
    observarEstado: observarEstado,
    enviar: enviar,
    configurarFeedback: configurarFeedback,
  };
})();
