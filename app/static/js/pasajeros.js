(function () {
  "use strict";

  function aviso(id, texto, esError) {
    const elemento = document.getElementById(id);
    elemento.textContent = texto;
    elemento.className =
      "mt-3 rounded-xl border p-3 font-semibold " +
      (esError
        ? "border-red-300 bg-red-100 text-red-800"
        : "border-emerald-300 bg-emerald-100 text-emerald-800");
  }

  async function cargarPasajeros() {
    const respuesta = await fetch("/api/pasajeros");
    const lista = await respuesta.json();
    const tabla = document.getElementById("lista-pasajeros");
    tabla.replaceChildren();
    for (const pasajero of lista) {
      const fila = document.createElement("tr");
      fila.id = "pasajero-" + pasajero.dni;
      const valores = [
        pasajero.dni,
        pasajero.nombres,
        Lectoras.formatearMonto(pasajero.saldo),
      ];
      valores.forEach(function (valor, indice) {
        const celda = document.createElement("td");
        celda.className = "p-2";
        if (indice === 2) {
          celda.id = "saldo-" + pasajero.dni;
        }
        celda.textContent = valor;
        fila.append(celda);
      });
      const celdaEstado = document.createElement("td");
      celdaEstado.className = "p-2";
      if (pasajero.en_curso) {
        const badge = document.createElement("span");
        badge.className = "rounded-full bg-amber-100 px-2 py-1 text-xs font-bold text-amber-800";
        badge.textContent = "EN_CURSO";
        celdaEstado.append(badge);
      } else {
        celdaEstado.textContent = "—";
      }
      fila.append(celdaEstado);
      const celdaBoton = document.createElement("td");
      celdaBoton.className = "p-2";
      const boton = document.createElement("button");
      boton.type = "button";
      boton.className = "rounded-lg bg-sky-600 px-3 py-1 text-xs font-bold text-white";
      boton.textContent = "Recargar";
      boton.addEventListener("click", function () { abrirRecarga(pasajero.dni); });
      celdaBoton.append(boton);
      fila.append(celdaBoton);
      tabla.append(fila);
    }
  }

  function abrirRecarga(dni) {
    document.getElementById("dni-recarga").textContent = dni;
    document.getElementById("monto-recarga").value = "";
    document.getElementById("modal-recarga").classList.remove("hidden");
    document.getElementById("monto-recarga").focus();
  }

  function cerrarRecarga() {
    document.getElementById("modal-recarga").classList.add("hidden");
  }

  async function cargarHistorial(filtro) {
    const url = filtro === "TODOS" ? "/api/viajes" : "/api/viajes?estado=" + filtro;
    const respuesta = await fetch(url);
    const lista = await respuesta.json();
    const tabla = document.getElementById("lista-historial");
    tabla.replaceChildren();
    for (const viaje of lista) {
      const fila = document.createElement("tr");
      const valores = [
        String(viaje.id),
        viaje.dni,
        viaje.estado,
        String(viaje.paso_subida),
        viaje.paso_bajada === null ? "—" : String(viaje.paso_bajada),
        Lectoras.formatearMonto(viaje.monto),
      ];
      for (const valor of valores) {
        const celda = document.createElement("td");
        celda.className = "p-2";
        celda.textContent = valor;
        fila.append(celda);
      }
      tabla.append(fila);
    }
    document.getElementById("historial-vacio").classList.toggle("hidden", lista.length > 0);
  }

  async function inicializar() {
    document.getElementById("form-pasajero").addEventListener("submit", async function (evento) {
      evento.preventDefault();
      const dni = document.getElementById("dni-pasajero").value.trim();
      const nombres = document.getElementById("nombres-pasajero").value.trim();
      const saldo = document.getElementById("saldo-pasajero").value.trim() || "0.00";
      const respuesta = await fetch("/api/pasajeros", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ dni: dni, nombres: nombres, saldo_inicial: saldo }),
      });
      const datos = await respuesta.json().catch(function () { return {}; });
      if (!respuesta.ok) {
        const motivo = datos.motivo || "error_dominio";
        const textos = {
          pasajero_ya_registrado: "DNI ya registrado",
          monto_invalido: "El saldo inicial debe ser positivo",
          validacion: "Datos inválidos",
        };
        aviso("aviso-alta", textos[motivo] || "No se pudo registrar el pasajero", true);
        return;
      }
      aviso("aviso-alta", "Pasajero registrado: " + datos.nombres + " · " + Lectoras.formatearMonto(datos.saldo), false);
      document.getElementById("form-pasajero").reset();
      await cargarPasajeros();
    });

    document.getElementById("btn-recarga-confirmar").addEventListener("click", async function () {
      const dni = document.getElementById("dni-recarga").textContent;
      const monto = Number(document.getElementById("monto-recarga").value);
      if (!Number.isFinite(monto) || monto <= 0) {
        aviso("aviso-recarga", "El monto debe ser mayor a cero", true);
        return;
      }
      const respuesta = await fetch("/api/pasajeros/" + dni + "/recargar", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ monto: monto }),
      });
      if (!respuesta.ok) {
        aviso("aviso-recarga", "No se pudo registrar la recarga", true);
        return;
      }
      const detalle = await (await fetch("/api/pasajeros/" + dni)).json();
      document.getElementById("saldo-" + dni).textContent = Lectoras.formatearMonto(detalle.saldo);
      aviso("aviso-recarga", "Recarga: " + Lectoras.formatearMonto(monto) + " · Saldo actual: " + Lectoras.formatearMonto(detalle.saldo), false);
      cerrarRecarga();
    });
    document.getElementById("btn-recarga-cancelar").addEventListener("click", cerrarRecarga);

    const filtro = document.getElementById("filtro-historial");
    filtro.value = "TODOS";
    filtro.addEventListener("change", function () { cargarHistorial(filtro.value); });

    let actualizacionPendiente = null;
    function programarActualizacion() {
      clearTimeout(actualizacionPendiente);
      actualizacionPendiente = setTimeout(function () {
        Promise.all([cargarPasajeros(), cargarHistorial(filtro.value)]);
      }, 50);
    }

    for (const tipo of ["subida_registrada", "bajada_registrada", "turno_finalizado"]) {
      document.addEventListener("bus:" + tipo, programarActualizacion);
    }

    await cargarPasajeros();
    await cargarHistorial("TODOS");
  }

  inicializar();
})();
