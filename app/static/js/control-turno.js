(function () {
  "use strict";

  const PENALIDAD = 3;
  const nombres = new Map();
  let turnoActual = window.TURNO_INICIAL || null;

  function money(valor) {
    return `S/ ${Number(valor).toFixed(2)}`;
  }

  async function cargarNombres() {
    const respuesta = await fetch("/api/pasajeros");
    if (!respuesta.ok) {
      return;
    }
    const lista = await respuesta.json();
    for (const pasajero of lista) {
      nombres.set(pasajero.dni, pasajero.nombres);
    }
  }

  function agregarFila(dni, pasoSubida) {
    if (document.getElementById("fila-control-" + dni)) {
      return;
    }
    const tabla = document.getElementById("lista-abordo");
    const fila = document.createElement("tr");
    fila.id = "fila-control-" + dni;
    fila.className = "border-b";
    const datos = [
      dni,
      nombres.get(dni) || dni,
      Lectoras.paraderoDePaso(pasoSubida).nombre + " (paso " + pasoSubida + ")",
    ];
    for (const dato of datos) {
      const celda = document.createElement("td");
      celda.className = "p-2";
      celda.textContent = dato;
      fila.append(celda);
    }
    tabla.append(fila);
  }

  function quitarFila(dni) {
    const fila = document.getElementById("fila-control-" + dni);
    if (fila) {
      fila.remove();
    }
  }

  function mostrarResumen(cantidad) {
    document.getElementById("resumen-penalidades").textContent =
      cantidad + " evasor(es) × " + money(PENALIDAD) + " = " + money(cantidad * PENALIDAD);
  }

  function resaltarParadero(turno) {
    const anterior = document.querySelector(".paradero-activo");
    if (anterior) {
      anterior.classList.remove("paradero-activo", "ring-2", "ring-emerald-500");
    }
    if (!turno) {
      return;
    }
    const actual = document.getElementById("paradero-" + turno.paradero.numero);
    if (actual) {
      actual.classList.add("paradero-activo", "ring-2", "ring-emerald-500");
      actual.scrollIntoView({ block: "nearest" });
    }
  }

  function sincronizarMapa(turno) {
    if (!window.MapaRuta) {
      return;
    }
    if (!turno) {
      window.MapaRuta.ocultar();
      return;
    }
    window.MapaRuta.moverBus(turno.paradero.numero, turno.modalidad);
  }

  function refrescarMapa(turno) {
    if (!window.MapaRuta) {
      return;
    }
    window.MapaRuta.refrescar(turno);
  }

  async function render(turno) {
    turnoActual = turno;
    const panelRecorrido = document.getElementById("panel-recorrido");
    const estabaVisible = !panelRecorrido.classList.contains("hidden");
    document.getElementById("panel-inicio").classList.toggle("hidden", Boolean(turno));
    panelRecorrido.classList.toggle("hidden", !turno);
    document.getElementById("sin-turno-control").classList.toggle("hidden", Boolean(turno));
    const ahoraVisible = !panelRecorrido.classList.contains("hidden");
    resaltarParadero(turno);
    sincronizarMapa(turno);
    if (ahoraVisible && (!estabaVisible || Boolean(turno))) {
      refrescarMapa(turno);
    }
    const tabla = document.getElementById("lista-abordo");
    tabla.replaceChildren();
    if (!turno) {
      return;
    }
    document.getElementById("chofer-actual").textContent = turno.chofer;
    document.getElementById("placa-actual").textContent = turno.placa_bus;
    document.getElementById("modalidad-actual").textContent = turno.modalidad;
    document.getElementById("paso-actual-control").textContent = turno.paso_actual;
    document.getElementById("paradero-actual-control").textContent =
      turno.paradero.numero + " · " + turno.paradero.nombre + " · " + turno.paradero.distrito;
    await cargarNombres();
    for (const pasajero of turno.pasajeros_a_bordo) {
      agregarFila(pasajero.dni, pasajero.paso_subida);
    }
  }

  function errorInicio(texto) {
    const aviso = document.getElementById("error-inicio");
    aviso.textContent = texto;
    aviso.classList.remove("hidden");
  }

  async function inicializar() {
    window.MapaRuta && window.MapaRuta.inicializar(window.PARADEROS || []);
    const formulario = document.getElementById("form-iniciar");
    const hora = document.getElementById("hora");
    const error = document.getElementById("error-inicio");

    formulario.addEventListener("submit", async function (evento) {
      evento.preventDefault();
      error.classList.add("hidden");
      const valorHora = hora.value.trim();
      if (!/^([01]\d|2[0-3]):[0-5]\d$/.test(valorHora)) {
        errorInicio("La hora debe tener formato HH:MM (00:00 a 23:59)");
        return;
      }
      const respuesta = await fetch("/api/turnos/iniciar", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          chofer: document.getElementById("chofer").value.trim(),
          placa_bus: document.getElementById("placa").value.trim(),
          hora_fin_programada: valorHora,
        }),
      });
      const datos = await respuesta.json().catch(function () { return {}; });
      if (!respuesta.ok) {
        errorInicio("No se pudo iniciar el turno: " + (datos.detail || "datos inválidos"));
        return;
      }
      await render(datos.turno);
    });

    document.getElementById("btn-avanzar").addEventListener("click", async function () {
      if (!turnoActual) {
        return;
      }
      const respuesta = await fetch("/api/turnos/" + turnoActual.id + "/avanzar-paradero", {
        method: "POST",
      });
      if (respuesta.ok) {
        await render((await respuesta.json()).turno);
      }
    });

    document.getElementById("btn-finalizar").addEventListener("click", async function () {
      if (!turnoActual) {
        return;
      }
      const respuesta = await fetch("/api/turnos/" + turnoActual.id + "/finalizar", {
        method: "POST",
      });
      if (respuesta.ok) {
        const datos = await respuesta.json();
        await render(null);
        mostrarResumen(datos.viajes_penalizados);
      }
    });

    for (const tipo of ["subida_registrada", "bajada_registrada", "turno_finalizado"]) {
      document.addEventListener("bus:" + tipo, async function (evento) {
        const datos = evento.detail || {};
        if (tipo === "subida_registrada") {
          await cargarNombres();
          agregarFila(datos.dni, datos.paso_subida);
        } else if (tipo === "bajada_registrada") {
          quitarFila(datos.dni);
        } else {
          const evasores = document.querySelectorAll("#lista-abordo tr").length;
          await render(null);
          mostrarResumen(evasores);
        }
      });
    }
    document.addEventListener("bus:paradero_actualizado", function (evento) {
      const turno = (evento.detail || {}).turno;
      if (turno) {
        sincronizarMapa(turno);
        refrescarMapa(turno);
      }
    });
    Lectoras.observarEstado(render);
    await render(window.TURNO_INICIAL || null);
  }

  inicializar();
})();
