from contextlib import AbstractContextManager
from decimal import Decimal
from typing import Protocol, Sequence

from core.modelos import Pasajero, Recarga, Turno, Viaje


class RepositorioTurnos(Protocol):
    def crear(self, turno: Turno) -> Turno: ...

    def obtener_abierto(self) -> Turno | None: ...

    def guardar(self, turno: Turno) -> None: ...


class RepositorioPasajeros(Protocol):
    def crear(self, pasajero: Pasajero) -> Pasajero: ...

    def obtener(self, dni: str) -> Pasajero | None: ...

    def listar_todos(self) -> Sequence[Pasajero]: ...

    def guardar_saldo(self, dni: str, saldo: Decimal) -> None: ...


class RepositorioRecargas(Protocol):
    def registrar(self, recarga: Recarga) -> Recarga: ...


class RepositorioViajes(Protocol):
    def crear(self, viaje: Viaje) -> Viaje: ...

    def guardar(self, viaje: Viaje) -> None: ...

    def obtener_en_curso(self, dni: str) -> Viaje | None: ...

    def listar_en_curso(self, turno_id: int) -> Sequence[Viaje]: ...

    def listar_por_dni(self, dni: str) -> Sequence[Viaje]: ...

    def listar_todos(self) -> Sequence[Viaje]: ...


class Repositorios(Protocol):
    turnos: RepositorioTurnos
    pasajeros: RepositorioPasajeros
    recargas: RepositorioRecargas
    viajes: RepositorioViajes


class ProveedorRepositorios(Protocol):
    def transaccion(self) -> AbstractContextManager[Repositorios]: ...
