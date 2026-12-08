"""
test_credito_funcional.py
Pruebas del núcleo de cálculos puros. Sin mocks ni parches.

Ejecutar: pytest -v test_credito_funcional.py
"""

import dataclasses

import pytest

from credito_funcional import (
    DictamenCredito,
    SolicitudEvaluacion,
    asignar_tasa,
    calcular_capacidad_pago,
    calcular_cuota_estimada,
    calcular_cuota_mensual,
    crear_mensaje_log,
    es_aprobado,
    evaluar_solicitud,
)

FECHA_FIJA = "2026-12-06"


def nueva_solicitud(**cambios) -> SolicitudEvaluacion:
    # solicitud base: Ana Torres (VIP), se pueden sobrescribir campos
    base = dict(
        cedula="0912345678",
        monto_solicitado=1000.0,
        plazo_meses=12,
        ingresos=1200.0,
        deudas=300.0,
        es_socio_vip=True,
        score_buro=720,
        fecha_evaluacion=FECHA_FIJA,
    )
    base.update(cambios)
    return SolicitudEvaluacion(**base)


# ---------------------------------------------------------------------------
#  Escenarios principales
# ---------------------------------------------------------------------------

def test_aprobada_con_tasa_vip():
    # capacidad = 360.00, cuota estimada = 93.33
    dictamen = evaluar_solicitud(nueva_solicitud())
    assert dictamen == DictamenCredito(
        cedula="0912345678", aprobado=True, cuota_mensual=90.83,
        tasa_aplicada=0.09, fecha=FECHA_FIJA,
    )


def test_aprobada_con_tasa_estandar():
    dictamen = evaluar_solicitud(nueva_solicitud(
        ingresos=1000.0, deudas=200.0, es_socio_vip=False,
        score_buro=810, monto_solicitado=1200.0,
    ))
    assert dictamen.aprobado is True
    assert dictamen.tasa_aplicada == 0.12
    assert dictamen.cuota_mensual == 112.0


def test_rechazada_por_score_insuficiente():
    dictamen = evaluar_solicitud(nueva_solicitud(score_buro=580))
    assert dictamen.aprobado is False
    assert dictamen.tasa_aplicada == 0.12
    assert dictamen.cuota_mensual == 93.33


def test_rechazada_por_capacidad_de_pago_excedida():
    # capacidad = 100.00, cuota estimada = 186.67
    dictamen = evaluar_solicitud(nueva_solicitud(
        cedula="0987654321", ingresos=650.0, deudas=400.0, es_socio_vip=False,
        score_buro=810, monto_solicitado=2000.0,
    ))
    assert dictamen.aprobado is False
    assert dictamen.tasa_aplicada == 0.12
    assert dictamen.cuota_mensual == 186.67


# ---------------------------------------------------------------------------
#  Casos límite
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("score, esperado", [
    (649, False),
    (650, True),
    (651, True),
])
def test_limite_del_score_minimo(score, esperado):
    assert evaluar_solicitud(nueva_solicitud(score_buro=score)).aprobado is esperado


def test_cuota_exactamente_igual_a_la_capacidad_se_aprueba():
    # capacidad = 112.00, cuota estimada = 112.00
    dictamen = evaluar_solicitud(nueva_solicitud(
        ingresos=480.0, deudas=200.0, monto_solicitado=1200.0,
    ))
    assert dictamen.aprobado is True


def test_cuota_un_centavo_sobre_la_capacidad_se_rechaza():
    # cuota estimada = 112.01
    dictamen = evaluar_solicitud(nueva_solicitud(
        ingresos=480.0, deudas=200.0, monto_solicitado=1200.12,
    ))
    assert dictamen.aprobado is False


def test_plazo_cero_es_rechazado_como_dato_invalido():
    with pytest.raises(ValueError):
        nueva_solicitud(plazo_meses=0)


# ---------------------------------------------------------------------------
#  Determinismo e inmutabilidad
# ---------------------------------------------------------------------------

def test_mismo_input_siempre_da_el_mismo_output():
    solicitud = nueva_solicitud()
    resultados = {evaluar_solicitud(solicitud) for _ in range(100)}
    assert len(resultados) == 1


def test_los_datos_son_inmutables():
    solicitud = nueva_solicitud()
    dictamen = evaluar_solicitud(solicitud)
    with pytest.raises(dataclasses.FrozenInstanceError):
        solicitud.monto_solicitado = 999999.0
    with pytest.raises(dataclasses.FrozenInstanceError):
        dictamen.aprobado = True


def test_evaluar_no_modifica_la_solicitud_recibida():
    solicitud = nueva_solicitud()
    copia_antes = dataclasses.replace(solicitud)
    evaluar_solicitud(solicitud)
    assert solicitud == copia_antes


# ---------------------------------------------------------------------------
#  Funciones individuales
# ---------------------------------------------------------------------------

def test_calcular_capacidad_pago():
    assert calcular_capacidad_pago(1200.0, 300.0) == 360.0
    assert calcular_capacidad_pago(650.0, 400.0) == 100.0


def test_calcular_cuota_estimada():
    assert calcular_cuota_estimada(1200.0, 12) == 112.0


def test_es_aprobado_necesita_las_dos_condiciones():
    assert es_aprobado(700, 50.0, 100.0) is True
    assert es_aprobado(600, 50.0, 100.0) is False
    assert es_aprobado(700, 150.0, 100.0) is False


@pytest.mark.parametrize("aprobado, vip, tasa", [
    (True, True, 0.09),
    (True, False, 0.12),
    (False, True, 0.12),
    (False, False, 0.12),
])
def test_asignar_tasa(aprobado, vip, tasa):
    assert asignar_tasa(aprobado, vip) == tasa


def test_calcular_cuota_mensual():
    assert calcular_cuota_mensual(1000.0, 12, 0.09) == 90.83


def test_mensaje_log_es_un_calculo_puro():
    dictamen = evaluar_solicitud(nueva_solicitud())
    assert crear_mensaje_log("Ana Torres", dictamen) == \
        "[LOG 2026-12-06] Solicitud procesada para Ana Torres: True"
