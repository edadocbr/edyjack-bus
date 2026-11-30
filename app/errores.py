from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from core.errores import (
    DniInvalido,
    ErrorDominio,
    HoraFinInvalida,
    MontoInvalido,
    NombresInvalidos,
    PasajeroNoEncontrado,
    PasajeroYaExistente,
    PasoInvalido,
    SaldoInsuficiente,
    TurnoNoAbierto,
    TurnoYaAbierto,
    ViajeEnCursoExistente,
    ViajeNoEncontrado,
)

MOTIVOS = {
    DniInvalido: "dni_invalido",
    MontoInvalido: "monto_invalido",
    PasoInvalido: "paso_invalido",
    NombresInvalidos: "nombres_invalidos",
    HoraFinInvalida: "hora_fin_invalida",
    PasajeroNoEncontrado: "pasajero_no_registrado",
    PasajeroYaExistente: "pasajero_ya_registrado",
    SaldoInsuficiente: "saldo_insuficiente",
    TurnoNoAbierto: "turno_no_activo",
    TurnoYaAbierto: "turno_ya_activo",
    ViajeEnCursoExistente: "viaje_en_curso",
    ViajeNoEncontrado: "viaje_no_en_curso",
}

VALIDACION = (
    DniInvalido,
    MontoInvalido,
    PasoInvalido,
    NombresInvalidos,
    HoraFinInvalida,
)
CONFLICTO = (PasajeroYaExistente, TurnoYaAbierto, ViajeEnCursoExistente)
NO_ENCONTRADO = (PasajeroNoEncontrado, ViajeNoEncontrado, TurnoNoAbierto)


def motivo_de(error: ErrorDominio) -> str:
    return MOTIVOS.get(type(error), "error_dominio")


def registrar_manejadores(app: FastAPI) -> None:
    async def manejar_validacion(_: Request, exc: ErrorDominio) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content={"detail": str(exc), "motivo": motivo_de(exc)},
        )

    async def manejar_conflicto(_: Request, exc: ErrorDominio) -> JSONResponse:
        return JSONResponse(
            status_code=409,
            content={"detail": str(exc), "motivo": motivo_de(exc)},
        )

    async def manejar_no_encontrado(_: Request, exc: ErrorDominio) -> JSONResponse:
        return JSONResponse(
            status_code=404,
            content={"detail": str(exc), "motivo": motivo_de(exc)},
        )

    async def manejar_saldo(_: Request, exc: ErrorDominio) -> JSONResponse:
        return JSONResponse(
            status_code=400,
            content={"detail": str(exc), "motivo": motivo_de(exc)},
        )

    async def manejar_pydantic(
        _: Request, exc: RequestValidationError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content={
                "detail": jsonable_encoder(exc.errors()),
                "motivo": "validacion",
            },
        )

    for clase in VALIDACION:
        app.add_exception_handler(clase, manejar_validacion)
    for clase in CONFLICTO:
        app.add_exception_handler(clase, manejar_conflicto)
    for clase in NO_ENCONTRADO:
        app.add_exception_handler(clase, manejar_no_encontrado)
    app.add_exception_handler(SaldoInsuficiente, manejar_saldo)
    app.add_exception_handler(RequestValidationError, manejar_pydantic)
