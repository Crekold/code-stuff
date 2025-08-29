# formulas.py  (reemplaza el contenido por este)

from __future__ import annotations
from dataclasses import dataclass
from datetime import date, datetime
from typing import Any, Dict, List
import math


# ---------------- Parámetros ----------------
@dataclass
class Params:
    # Antigüedad
    base_antiguedad: str              # "salario_minimo" | "salario_base"
    salary_min: float                 # ej. 2750.0
    seniority_table: List[Dict[str, float]]  # [{min, max, pct}] en fracción 0..1
    ba_multiplier: float              # multiplicador final (ej. 3.0)

    # Nocturno
    nocturnal_pct: float              # fracción (0..1)

    # Descuentos laborales
    afp_laboral_pct: float            # ej. 0.1271
    afp_laboral_base: str             # "salario_base" | "total_ganado"
    rc_iva_pct: float                 # ej. 0.13
    rc_iva_min: float                 # umbral, ej. 9451
    aporte_solidario_pct: float       # ej. 0.00..0.03
    aporte_solidario_min: float       # umbral, ej. 13000

    # Aportes patronales
    afp_patronal_pct: float           # ej. 0.1051
    caja_salud_pct: float             # ej. 0.1025
    otros_emple_pct: float            # ej. 0.0
    aporte_patronal_base: str         # "salario_base" | "total_ganado"

    # Provisión anual (aguinaldo)
    meses_aguinaldo_por_anio: float   # ej. 1.0

    # Fecha de cálculo
    calc_date: date


# ---------------- Utilidades ----------------
def parse_date(s: Any) -> date | None:
    if s is None:
        return None
    s = str(s).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%Y/%m/%d"):
        try:
            return datetime.strptime(s, fmt).date()
        except Exception:
            pass
    try:
        return datetime.fromisoformat(s).date()
    except Exception:
        return None


def to_bool_any(x: Any) -> bool:
    s = str(x).strip().lower()
    return s in ("true", "verdadero", "sí", "si", "1", "y", "yes")


def years_of_service(start: date | None, today: date) -> float:
    if not start:
        return 0.0
    return (today - start).days / 365.25


# Tabla tipo [min, max) y último abierto como "más de"
def antiguedad_pct(anios: float, tabla: List[Dict[str, float]]) -> float:
    for fila in sorted(tabla, key=lambda t: float(t.get("min", 0))):
        minv = float(fila.get("min", 0))
        maxv_raw = fila.get("max", None)
        pct = float(fila.get("pct", 0.0))
        is_open = (maxv_raw is None) or (isinstance(maxv_raw, float) and math.isnan(maxv_raw))
        if is_open:
            if anios > minv:      # "más de ..."
                return pct
        else:
            maxv = float(maxv_raw)
            if anios >= minv and anios < maxv:
                return pct
    return 0.0


def money(x: float) -> float:
    return round(float(x), 2)


# ---------------- Fórmulas ----------------
def calc_bono_antiguedad(salario_base: float, anios: float, p: Params) -> float:
    base = p.salary_min if p.base_antiguedad == "salario_minimo" else salario_base
    pct = antiguedad_pct(anios, p.seniority_table)  # 0..1
    return base * pct * p.ba_multiplier             # ← multiplicador (ej. ×3)


def calc_bono_nocturno(salario_base: float, trabaja_nocturno: bool, p: Params) -> float:
    return salario_base * p.nocturnal_pct if trabaja_nocturno else 0.0


def compute_row(row: Dict[str, Any], p: Params) -> Dict[str, Any]:
    # Entrada (exacta a tu plantilla)
    nombre = row.get("nombre")
    salario_base = float(row.get("salario_base", 0) or 0)
    fecha_ingreso = parse_date(row.get("fecha_ingreso"))
    sexo = row.get("sexo")
    trabaja_noct = to_bool_any(row.get("trabaja_nocturno"))

    # Antigüedad & bonos
    antig_anios = years_of_service(fecha_ingreso, p.calc_date)
    bono_ant = calc_bono_antiguedad(salario_base, antig_anios, p)
    bono_noct = calc_bono_nocturno(salario_base, trabaja_noct, p)

    # Provisión anual (aguinaldo mensual)
    prima_anual = salario_base * (p.meses_aguinaldo_por_anio / 12.0)

    # Total ganado (como en tu ejemplo)
    total_ganado = salario_base + bono_ant + bono_noct + prima_anual

    # ---------- Descuentos laborales ----------
    base_lab = salario_base if p.afp_laboral_base == "salario_base" else total_ganado
    afp_laboral = base_lab * p.afp_laboral_pct

    rc_iva = total_ganado * p.rc_iva_pct if total_ganado > p.rc_iva_min else 0.0
    aporte_solidario = total_ganado * p.aporte_solidario_pct if total_ganado > p.aporte_solidario_min else 0.0

    total_descuento = afp_laboral + rc_iva + aporte_solidario
    liquido_pagable = total_ganado - total_descuento

    # ---------- Aportes patronales ----------
    base_pat = salario_base if p.aporte_patronal_base == "salario_base" else total_ganado
    afp_patronal = base_pat * p.afp_patronal_pct
    caja_salud = base_pat * p.caja_salud_pct
    aporte_emple = afp_patronal + caja_salud + (base_pat * p.otros_emple_pct)

    # Salida
    return {
        "nombre": nombre,
        "salario_base": money(salario_base),
        "fecha_ingreso": fecha_ingreso.isoformat() if fecha_ingreso else "",
        "sexo": sexo,
        "trabaja_nocturno": "VERDADERO" if trabaja_noct else "FALSO",

        "antiguedad_anios": round(antig_anios, 8),
        "bono_antiguedad": money(bono_ant),
        "bono_nocturno": money(bono_noct),
        "prima_anual": money(prima_anual),

        "total_ganado": money(total_ganado),

        "aporte_solidario": money(aporte_solidario),
        "rc_iva": money(rc_iva),
        "afp_laboral": money(afp_laboral),
        "total_descuento": money(total_descuento),
        "liquido_pagable": money(liquido_pagable),

        "afp_patronal": money(afp_patronal),
        "caja_salud": money(caja_salud),
        "aporte_emple": money(aporte_emple),
    }
