from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]


def leer(relativa):
    return (RAIZ / relativa).read_text(encoding="utf-8")


def test_lectoras_extraen_campos_planos_y_anidados():
    contenido = leer("app/static/js/lectoras.js")

    assert 'CONTENEDORES = ["viaje", "datos", "data", "resultado"]' in contenido
    assert "function valor(datos, claves)" in contenido
    assert "function detalleTexto(detalle)" in contenido
    assert "function mensajeError(datos)" in contenido
    assert 'valor(datos, ["detail"])' in contenido
    assert "Array.isArray(detalle)" in contenido


def test_no_hay_comparaciones_de_codigo_200():
    fuentes = (
        "app/templates/puerta_delantera.html",
        "app/templates/puerta_trasera.html",
        "app/templates/control_turno.html",
        "app/templates/pasajeros.html",
        "app/static/js/lectoras.js",
        "app/static/js/control-turno.js",
        "app/static/js/pasajeros.js",
        "app/static/js/mapa-ruta.js",
    )
    for relativa in fuentes:
        contenido = leer(relativa)
        assert "status === 200" not in contenido
        assert "status == 200" not in contenido


def test_detalle_exacto_y_generico_solo_en_red():
    lectoras = leer("app/static/js/lectoras.js")
    delantera = leer("app/templates/puerta_delantera.html")
    trasera = leer("app/templates/puerta_trasera.html")

    for contenido in (delantera, trasera):
        assert "envio.respuesta.ok" in contenido
        assert "Lectoras.mensajeError(envio.datos)" in contenido
        assert "No se pudo completar la operación" not in contenido
    assert "No se pudo completar la operación" in lectoras


def test_mensajes_de_exito_con_nombres_paraderos_y_saldos():
    delantera = leer("app/templates/puerta_delantera.html")
    trasera = leer("app/templates/puerta_trasera.html")

    assert '"paso_subida", "paso"' in delantera
    assert "Subida registrada:" in delantera
    assert "Saldo actual:" in delantera
    assert '"tramos"' in trasera
    assert '"monto", "tarifa"' in trasera
    assert "Bajada registrada:" in trasera
    assert "Tarifa:" in trasera
    assert "Saldo actual:" in trasera
    assert "Lectoras.formatearMonto" in delantera
    assert "Lectoras.formatearMonto" in trasera


def test_catalogo_es_global_en_las_cuatro_vistas():
    plantillas = (
        "app/templates/puerta_delantera.html",
        "app/templates/puerta_trasera.html",
        "app/templates/control_turno.html",
        "app/templates/pasajeros.html",
    )
    for relativa in plantillas:
        contenido = leer(relativa)
        assert "window.PARADEROS = {{ paraderos | tojson }};" in contenido
        assert "const PARADEROS" not in contenido


def test_receptores_websocket_en_lectoras():
    delantera = leer("app/templates/puerta_delantera.html")
    trasera = leer("app/templates/puerta_trasera.html")

    assert 'bus:subida_registrada' in delantera
    assert 'bus:bajada_registrada' in delantera
    assert "ajustarABordo(1)" in delantera
    assert "ajustarABordo(-1)" in delantera

    for tipo in ("subida_registrada", "bajada_registrada", "turno_finalizado"):
        assert f'bus:{tipo}' in trasera
    assert "agregarFila(datos.dni, datos.paso_subida)" in trasera


def test_control_y_pasajeros_reaccionan_sin_recarga():
    control = leer("app/static/js/control-turno.js")
    pasajeros = leer("app/static/js/pasajeros.js")

    for tipo in (
        "subida_registrada",
        "bajada_registrada",
        "turno_finalizado",
        "paradero_actualizado",
    ):
        assert f'"{tipo}"' in control or f'bus:{tipo}' in control
    assert "agregarFila(datos.dni, datos.paso_subida)" in control
    assert "quitarFila(datos.dni)" in control

    for tipo in ("subida_registrada", "bajada_registrada", "turno_finalizado"):
        assert f'"{tipo}"' in pasajeros
    assert "clearTimeout(actualizacionPendiente)" in pasajeros
    assert "Promise.all([cargarPasajeros(), cargarHistorial(filtro.value)])" in pasajeros


def test_mapa_leaflet_con_32_marcadores_y_movimiento_del_bus():
    base = leer("app/templates/base.html")
    control = leer("app/templates/control_turno.html")
    mapa = leer("app/static/js/mapa-ruta.js")

    assert "{% block head %}{% endblock %}" in base
    assert "leaflet@1.9.4/dist/leaflet.css" in control
    assert "leaflet@1.9.4/dist/leaflet.js" in control
    assert 'id="mapa-ruta"' in control
    assert "/static/js/mapa-ruta.js" in control
    assert "window.MapaRuta.inicializar" in leer("app/static/js/control-turno.js")

    assert "function inicializar(lista)" in mapa
    assert "function moverBus(numero, modalidad)" in mapa
    assert "if (!window.L" in mapa
    assert "L.polyline" in mapa
    assert "paraderos.forEach" in mapa
    assert "L.marker" in mapa
    assert "bindTooltip" in mapa
    assert "bindPopup" in mapa
    assert '"IDA"' in mapa
    assert '"VUELTA"' in mapa


def test_mapa_se_redimensiona_al_mostrar_el_panel_y_al_cambiar_tamano():
    control = leer("app/static/js/control-turno.js")
    mapa = leer("app/static/js/mapa-ruta.js")

    assert "refrescarMapa(turno)" in control
    assert "panelRecorrido.classList.toggle" in control
    assert "ahoraVisible" in control
    assert "Lectoras.observarEstado(render)" in control
    assert 'bus:paradero_actualizado' in control
    assert "refrescarMapa(turno)" in control.split("bus:paradero_actualizado", 1)[1]

    assert "setTimeout(() => {" in mapa
    assert "map.invalidateSize()" in mapa
    assert "map.fitBounds(limites" in mapa
    assert "refrescar: refrescar" in mapa
    assert "ResizeObserver" in mapa
    assert "observador.observe(contenedor)" in mapa
    assert "getBoundingClientRect()" in mapa
