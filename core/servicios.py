from collections.abc import Callable, Sequence
from datetime import datetime, time, timezone
from decimal import Decimal

from core.errores import (
    PasajeroNoEncontrado,
    PasajeroYaExistente,
    SaldoInsuficiente,
    TurnoNoAbierto,
    TurnoYaAbierto,
    ViajeEnCursoExistente,
    ViajeNoEncontrado,
)
from core.modelos import (
    EstadoTurno,
    EstadoViaje,
    Pasajero,
    Recarga,
    Turno,
    TurnoVista,
    Viaje,
    redondear,
    validar_dni,
    validar_hora_fin,
    validar_monto,
    validar_nombres,
    validar_saldo_inicial,
)
from core.puertos import ProveedorRepositorios, Repositorios
from core.ruta import modalidad_de_paso, paradero_de_paso
from core.tarifas import PENALIDAD, SALDO_MINIMO_SUBIDA, calcular_tramos, tarifa_por_tramos

Reloj = Callable[[], datetime]


def _ahora() -> datetime:
    return datetime.now(timezone.utc)


def _turno_abierto(repos: Repositorios) -> Turno:
    turno = repos.turnos.obtener_abierto()
    if turno is None:
        raise TurnoNoAbierto("No existe un turno ABIERTO")
    return turno


def _pasajero_registrado(repos: Repositorios, dni: str) -> Pasajero:
    pasajero = repos.pasajeros.obtener(dni)
    if pasajero is None:
        raise PasajeroNoEncontrado(f"El DNI {dni} no está registrado")
    return pasajero


class ServicioTurno:
    def __init__(self, proveedor: ProveedorRepositorios, reloj: Reloj = _ahora):
        self._proveedor = proveedor
        self._reloj = reloj

    def abrir_turno(
        self,
        chofer: str = "",
        placa_bus: str = "",
        hora_fin_programada: str | time | None = None,
    ) -> Turno:
        hora = validar_hora_fin(hora_fin_programada)
        with self._proveedor.transaccion() as repos:
            if repos.turnos.obtener_abierto() is not None:
                raise TurnoYaAbierto("Ya existe un turno ABIERTO")
            return repos.turnos.crear(
                Turno(
                    0,
                    EstadoTurno.ABIERTO,
                    1,
                    self._reloj(),
                    chofer=chofer,
                    placa_bus=placa_bus,
                    hora_fin_programada=hora,
                )
            )

    def avanzar_paso(self) -> Turno:
        with self._proveedor.transaccion() as repos:
            turno = _turno_abierto(repos)
            turno.paso_actual += 1
            repos.turnos.guardar(turno)
            return turno

    def consultar_turno(self) -> TurnoVista:
        with self._proveedor.transaccion() as repos:
            turno = _turno_abierto(repos)
            return TurnoVista(
                turno=turno,
                modalidad=modalidad_de_paso(turno.paso_actual),
                paradero=paradero_de_paso(turno.paso_actual),
            )

    def cerrar_turno(self) -> Turno:
        with self._proveedor.transaccion() as repos:
            turno = _turno_abierto(repos)
            ahora = self._reloj()
            for viaje in repos.viajes.listar_en_curso(turno.id):
                pasajero = _pasajero_registrado(repos, viaje.dni)
                penalidad = min(PENALIDAD, pasajero.saldo)
                saldo = redondear(pasajero.saldo - penalidad)
                repos.pasajeros.guardar_saldo(viaje.dni, saldo)
                viaje.estado = EstadoViaje.CERRADO_PENALIDAD
                viaje.monto = penalidad
                viaje.fecha_bajada = ahora
                repos.viajes.guardar(viaje)
            turno.estado = EstadoTurno.CERRADO
            turno.fecha_fin = ahora
            repos.turnos.guardar(turno)
            return turno


class ServicioPasajeros:
    def __init__(self, proveedor: ProveedorRepositorios, reloj: Reloj = _ahora):
        self._proveedor = proveedor
        self._reloj = reloj

    def registrar_pasajero(
        self,
        dni: str,
        nombres: str | None = None,
        saldo_inicial: Decimal | int | str = Decimal("0.00"),
    ) -> Pasajero:
        dni = validar_dni(dni)
        nombres_validados = validar_nombres(nombres) if nombres is not None else ""
        saldo = validar_saldo_inicial(saldo_inicial)
        with self._proveedor.transaccion() as repos:
            if repos.pasajeros.obtener(dni) is not None:
                raise PasajeroYaExistente(f"El DNI {dni} ya está registrado")
            pasajero = repos.pasajeros.crear(
                Pasajero(dni, saldo, nombres_validados)
            )
            if saldo > Decimal("0.00"):
                repos.recargas.registrar(Recarga(0, dni, saldo, self._reloj()))
            return pasajero

    def consultar_saldo(self, dni: str) -> Decimal:
        dni = validar_dni(dni)
        with self._proveedor.transaccion() as repos:
            return _pasajero_registrado(repos, dni).saldo

    def recargar_saldo(self, dni: str, monto: Decimal | int | str) -> Recarga:
        dni = validar_dni(dni)
        monto = validar_monto(monto)
        with self._proveedor.transaccion() as repos:
            pasajero = _pasajero_registrado(repos, dni)
            pasajero.saldo = redondear(pasajero.saldo + monto)
            repos.pasajeros.guardar_saldo(dni, pasajero.saldo)
            return repos.recargas.registrar(
                Recarga(0, dni, monto, self._reloj())
            )


class ServicioViajes:
    def __init__(self, proveedor: ProveedorRepositorios, reloj: Reloj = _ahora):
        self._proveedor = proveedor
        self._reloj = reloj

    def subir_pasajero(self, dni: str) -> Viaje:
        dni = validar_dni(dni)
        with self._proveedor.transaccion() as repos:
            turno = _turno_abierto(repos)
            pasajero = _pasajero_registrado(repos, dni)
            if repos.viajes.obtener_en_curso(dni) is not None:
                raise ViajeEnCursoExistente(f"El DNI {dni} ya tiene un viaje EN_CURSO")
            if pasajero.saldo < SALDO_MINIMO_SUBIDA:
                raise SaldoInsuficiente(f"El DNI {dni} no tiene saldo suficiente")
            return repos.viajes.crear(
                Viaje(
                    0,
                    dni,
                    turno.id,
                    turno.paso_actual,
                    EstadoViaje.EN_CURSO,
                    self._reloj(),
                )
            )

    def bajar_pasajero(self, dni: str) -> Viaje:
        dni = validar_dni(dni)
        with self._proveedor.transaccion() as repos:
            turno = _turno_abierto(repos)
            viaje = repos.viajes.obtener_en_curso(dni)
            if viaje is None:
                raise ViajeNoEncontrado(f"El DNI {dni} no tiene un viaje EN_CURSO")
            pasajero = _pasajero_registrado(repos, dni)
            tramos = calcular_tramos(viaje.paso_subida, turno.paso_actual)
            tarifa = tarifa_por_tramos(tramos)
            saldo = pasajero.saldo - tarifa
            if saldo < Decimal("0"):
                raise SaldoInsuficiente(f"Saldo insuficiente para la tarifa de {dni}")
            repos.pasajeros.guardar_saldo(dni, saldo)
            viaje.paso_bajada = turno.paso_actual
            viaje.tramos = tramos
            viaje.monto = tarifa
            viaje.estado = EstadoViaje.CERRADO
            viaje.fecha_bajada = self._reloj()
            repos.viajes.guardar(viaje)
            return viaje

    def historial(self, dni: str) -> Sequence[Viaje]:
        dni = validar_dni(dni)
        with self._proveedor.transaccion() as repos:
            return repos.viajes.listar_por_dni(dni)
