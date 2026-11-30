(function () {
  const estado = { grafica: null, datos: null };

  function texto(id, valor) {
    document.getElementById(id).textContent = valor;
  }

  function numero(valor, decimales) {
    return Number(valor || 0).toLocaleString("es-PE", {
      minimumFractionDigits: decimales,
      maximumFractionDigits: decimales,
    });
  }

  function actualizarIndicadores(datos) {
    const metricas = datos.metricas || {};
    texto("kpi-mae", numero(metricas.mae, 2));
    texto("kpi-r2", numero(metricas.r2, 2));
    texto("kpi-registros", Number(metricas.total_registros_entrenamiento || 0).toLocaleString("es-PE"));
    texto(
      "kpi-alertas",
      String((datos.alertas_saturacion || []).length + (datos.alertas_evasion || []).length)
    );
  }

  function dibujarGrafica(datos) {
    const predicciones = datos.predicciones || [];
    const saturados = new Set((datos.alertas_saturacion || []).map((alerta) => alerta.paradero_orden));
    const etiquetas = predicciones.map((fila) => String(fila.paradero_orden));
    const valores = predicciones.map((fila) => fila.demanda_proyectada);
    const colores = predicciones.map((fila) =>
      saturados.has(fila.paradero_orden) ? "#dc2626" : "#4f46e5"
    );
    const contexto = document.getElementById("grafica-demanda").getContext("2d");

    if (!estado.grafica) {
      estado.grafica = new Chart(contexto, {
        type: "bar",
        data: {
          labels: etiquetas,
          datasets: [{ label: "Demanda proyectada", data: valores, backgroundColor: colores }],
        },
        options: {
          responsive: true,
          scales: { y: { beginAtZero: true } },
          plugins: { legend: { display: false } },
        },
      });
      return;
    }

    estado.grafica.data.labels = etiquetas;
    estado.grafica.data.datasets[0].data = valores;
    estado.grafica.data.datasets[0].backgroundColor = colores;
    estado.grafica.update();
  }

  function dibujarEvasores(alertas) {
    const cuerpo = document.getElementById("cuerpo-evasores");
    const mensaje = document.getElementById("sin-evasores");
    cuerpo.replaceChildren();

    if (!alertas.length) {
      mensaje.classList.remove("hidden");
      return;
    }

    mensaje.classList.add("hidden");
    alertas.forEach((alerta) => {
      const fila = document.createElement("tr");
      fila.className = "border-t border-slate-200";
      [alerta.dni, numero(alerta.tasa_evasion, 2), String(alerta.total_viajes)].forEach(
        (valor) => {
          const celda = document.createElement("td");
          celda.className = "py-2";
          celda.textContent = valor;
          fila.appendChild(celda);
        }
      );
      cuerpo.appendChild(fila);
    });
  }

  function mostrar(datos) {
    estado.datos = datos;
    actualizarIndicadores(datos);
    dibujarGrafica(datos);
    dibujarEvasores(datos.alertas_evasion || []);
    texto("estado-carga", "");
  }

  async function cargar() {
    const hora = document.getElementById("hora").value;
    const sentido = document.getElementById("sentido").value;
    const respuesta = await fetch(`/api/ml/predicciones?hora=${hora}&sentido=${sentido}`);
    if (!respuesta.ok) {
      throw new Error("No se pudo cargar la predicción de demanda.");
    }
    mostrar(await respuesta.json());
  }

  async function reentrenar() {
    const boton = document.getElementById("btn-reentrenar");
    boton.disabled = true;
    texto("estado-reentrenamiento", "Reentrenando modelos…");
    try {
      const respuesta = await fetch("/api/ml/reentrenar", { method: "POST" });
      if (!respuesta.ok) {
        throw new Error("El reentrenamiento no terminó correctamente.");
      }
      const metricas = await respuesta.json();
      if (estado.datos) {
        estado.datos.metricas = metricas;
        actualizarIndicadores(estado.datos);
      }
      await cargar();
      texto("estado-reentrenamiento", "Modelo actualizado correctamente.");
    } catch (error) {
      texto("estado-reentrenamiento", `Error: ${error.message}`);
    } finally {
      boton.disabled = false;
    }
  }

  document.addEventListener("DOMContentLoaded", function () {
    document.getElementById("hora").value = String(new Date().getHours());
    document.getElementById("sentido").value = "IDA";
    document.getElementById("btn-filtrar").addEventListener("click", function () {
      cargar().catch(function (error) {
        texto("estado-carga", `Error: ${error.message}`);
      });
    });
    document.getElementById("btn-reentrenar").addEventListener("click", reentrenar);
    cargar().catch(function (error) {
      texto("estado-carga", `Error: ${error.message}`);
    });
  });
})();
