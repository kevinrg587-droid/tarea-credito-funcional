# Microcréditos – Separación de Acciones, Cálculos y Datos

Refactorización del módulo `simulacion.py` (código acoplado) a un diseño funcional.

| Archivo | Qué contiene |
|---|---|
| `simulacion.py` | Código original, sin cambios (punto de partida) |
| `credito_funcional.py` | Código refactorizado en 3 zonas: Datos, Cálculos puros y Acciones |
| `test_credito_funcional.py` | 22 pruebas con pytest sobre el núcleo puro, sin mocks |

## Cómo ejecutarlo

```bash
pip install pytest
pytest -v test_credito_funcional.py   # corre las pruebas
python credito_funcional.py           # demo del flujo completo
```

## Idea principal

```
LEER ESTADO  ->  CALCULAR DECISIÓN  ->  ESCRIBIR ESTADO
(BD, API, reloj)   (funciones puras)     (auditoría, consola)
```
