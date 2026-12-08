"""
credito_funcional.py
Módulo de evaluación de microcréditos (versión refactorizada de simulacion.py).

Estructura:
    1. Datos     -> estructuras inmutables y constantes del negocio
    2. Cálculos  -> funciones puras (sin BD, API, reloj, print ni globales)
    3. Acciones  -> lectura/escritura de estado, ubicadas en los extremos

Flujo: leer estado -> calcular decisión -> escribir estado
"""

from __future__ import annotations

import datetime
import random
from dataclasses import asdict, dataclass
from typing import Final


# ============================================================================
#  DATOS
# ============================================================================

# Reglas del negocio
PORCENTAJE_CAPACIDAD: Final[float] = 0.40  # parte del sobrante que puede ir a la cuota
RECARGO_ESTIMACION: Final[float] = 0.12    # interés plano para estimar la cuota
SCORE_MINIMO: Final[int] = 650
TASA_VIP: Final[float] = 0.09
TASA_ESTANDAR: Final[float] = 0.12


@dataclass(frozen=True)
class Cliente:
    cedula: str
    nombre: str
    ingresos: float
    deudas: float
    es_socio_vip: bool


@dataclass(frozen=True)
class SolicitudEvaluacion:
    """Datos de entrada de la evaluación. El score y la fecha llegan ya obtenidos."""
    cedula: str
    monto_solicitado: float
    plazo_meses: int
    ingresos: float
    deudas: float
    es_socio_vip: bool
    score_buro: int
    fecha_evaluacion: str  # formato AAAA-MM-DD

    def __post_init__(self) -> None:
        # plazo 0 provocaba división para cero en la versión original
        if self.plazo_meses <= 0:
            raise ValueError("El plazo debe ser mayor a 0 meses")
        if self.monto_solicitado <= 0:
            raise ValueError("El monto solicitado debe ser mayor a 0")


@dataclass(frozen=True)
class DictamenCredito:
    """Resultado de la evaluación."""
    cedula: str
    aprobado: bool
    cuota_mensual: float
    tasa_aplicada: float
    fecha: str


# ============================================================================
#  CÁLCULOS PUROS
#  No usan datetime, random, print ni variables globales mutables.
#  Mismo input -> mismo output.
# ============================================================================

def calcular_capacidad_pago(ingresos: float, deudas: float) -> float:
    # redondeo a centavos para evitar errores de decimales al comparar
    return round((ingresos - deudas) * PORCENTAJE_CAPACIDAD, 2)


def calcular_cuota_estimada(monto: float, plazo_meses: int) -> float:
    return round((monto / plazo_meses) * (1 + RECARGO_ESTIMACION), 2)


def cumple_score_minimo(score_buro: int) -> bool:
    return score_buro >= SCORE_MINIMO


def es_aprobado(score_buro: int, cuota_estimada: float, capacidad_pago: float) -> bool:
    return cumple_score_minimo(score_buro) and cuota_estimada <= capacidad_pago


def asignar_tasa(aprobado: bool, es_socio_vip: bool) -> float:
    return TASA_VIP if (aprobado and es_socio_vip) else TASA_ESTANDAR


def calcular_cuota_mensual(monto: float, plazo_meses: int, tasa: float) -> float:
    return round((monto / plazo_meses) * (1 + tasa), 2)


def evaluar_solicitud(solicitud: SolicitudEvaluacion) -> DictamenCredito:
    """Aplica todas las reglas y devuelve el dictamen."""
    capacidad = calcular_capacidad_pago(solicitud.ingresos, solicitud.deudas)
    cuota_estimada = calcular_cuota_estimada(solicitud.monto_solicitado, solicitud.plazo_meses)
    aprobado = es_aprobado(solicitud.score_buro, cuota_estimada, capacidad)
    tasa = asignar_tasa(aprobado, solicitud.es_socio_vip)

    return DictamenCredito(
        cedula=solicitud.cedula,
        aprobado=aprobado,
        cuota_mensual=calcular_cuota_mensual(solicitud.monto_solicitado, solicitud.plazo_meses, tasa),
        tasa_aplicada=tasa,
        fecha=solicitud.fecha_evaluacion,
    )


def armar_solicitud(cliente: Cliente, monto: float, plazo_meses: int,
                    score_buro: int, fecha: str) -> SolicitudEvaluacion:
    return SolicitudEvaluacion(
        cedula=cliente.cedula,
        monto_solicitado=monto,
        plazo_meses=plazo_meses,
        ingresos=cliente.ingresos,
        deudas=cliente.deudas,
        es_socio_vip=cliente.es_socio_vip,
        score_buro=score_buro,
        fecha_evaluacion=fecha,
    )


def crear_mensaje_log(nombre: str, dictamen: DictamenCredito) -> str:
    # solo arma el texto; el print se hace en la capa de acciones
    return f"[LOG {dictamen.fecha}] Solicitud procesada para {nombre}: {dictamen.aprobado}"


# ============================================================================
#  ACCIONES
#  Todo lo que depende del exterior o lo modifica.
# ============================================================================

# Infraestructura simulada
DB_CLIENTES = {
    "0912345678": {"nombre": "Ana Torres", "ingresos": 1200.0, "deudas": 300.0, "es_socio_vip": True},
    "0987654321": {"nombre": "Carlos Ruiz", "ingresos": 650.0, "deudas": 400.0, "es_socio_vip": False},
}
HISTORIAL_AUDITORIA: list[dict] = []
ULTIMAS_EVALUACIONES: dict[str, str] = {}  # reemplaza a cliente["ultima_evaluacion"]


def leer_cliente(cedula: str) -> Cliente:
    registro = DB_CLIENTES.get(cedula)
    if registro is None:
        raise ValueError("Cliente no encontrado")
    return Cliente(cedula=cedula, **registro)


def consultar_api_buro(cedula: str) -> int:
    return random.choice([580, 720, 810])


def obtener_fecha_actual() -> str:
    return datetime.date.today().isoformat()


def guardar_auditoria(dictamen: DictamenCredito) -> None:
    HISTORIAL_AUDITORIA.append(asdict(dictamen))


def registrar_ultima_evaluacion(cedula: str, fecha: str) -> None:
    ULTIMAS_EVALUACIONES[cedula] = fecha


def imprimir_log(mensaje: str) -> None:
    print(mensaje)


def ejecutar_flujo_credito(cedula: str, monto_solicitado: float, plazo_meses: int) -> DictamenCredito:
    """Orquestador: leer estado -> calcular decisión -> escribir estado."""

    # 1. Leer estado
    cliente = leer_cliente(cedula)
    score = consultar_api_buro(cedula)
    fecha = obtener_fecha_actual()

    # 2. Calcular decisión
    solicitud = armar_solicitud(cliente, monto_solicitado, plazo_meses, score, fecha)
    dictamen = evaluar_solicitud(solicitud)
    mensaje = crear_mensaje_log(cliente.nombre, dictamen)

    # 3. Escribir estado
    registrar_ultima_evaluacion(cedula, fecha)
    guardar_auditoria(dictamen)
    imprimir_log(mensaje)

    return dictamen


if __name__ == "__main__":
    print(ejecutar_flujo_credito("0912345678", 1000.0, 12))
    print(ejecutar_flujo_credito("0987654321", 2000.0, 12))
