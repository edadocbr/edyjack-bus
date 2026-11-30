class ErrorDominio(Exception):
    pass


class DniInvalido(ErrorDominio):
    pass


class PasajeroNoEncontrado(ErrorDominio):
    pass


class PasajeroYaExistente(ErrorDominio):
    pass


class MontoInvalido(ErrorDominio):
    pass


class NombresInvalidos(ErrorDominio):
    pass


class HoraFinInvalida(ErrorDominio):
    pass


class SaldoInsuficiente(ErrorDominio):
    pass


class TurnoYaAbierto(ErrorDominio):
    pass


class TurnoNoAbierto(ErrorDominio):
    pass


class ViajeEnCursoExistente(ErrorDominio):
    pass


class ViajeNoEncontrado(ErrorDominio):
    pass


class PasoInvalido(ErrorDominio):
    pass
