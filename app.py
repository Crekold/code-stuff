# app.py — versión corregida y ordenada

import streamlit as st
import pandas as pd
from datetime import date
from formulas import Params, compute_row

st.set_page_config(page_title="Costos de Personal", page_icon="💼", layout="wide")

# ---------------- Sidebar (parámetros) ----------------
st.sidebar.title("⚙️ Parámetros de cálculo")

calc_date = st.sidebar.date_input("Fecha de cálculo", value=date.today())

# Antigüedad (tabla + base + multiplicador)
st.sidebar.markdown("### Antigüedad")
base_antig = st.sidebar.selectbox("Base del bono", ["salario_minimo", "salario_base"], index=0)
salary_min = st.sidebar.number_input("Salario mínimo/base", min_value=0.0, value=2750.0, step=50.0)
ba_multiplier = st.sidebar.number_input("Multiplicador del bono", min_value=0.0, value=3.0, step=0.5)

tabla_ba = st.sidebar.data_editor(
    pd.DataFrame([
        {"min": 0,  "max": 2,  "pct": 0.00},  # 0 a 2  -> 0%
        {"min": 2,  "max": 5,  "pct": 0.05},  # 2 a 5  -> 5%
        {"min": 5,  "max": 8,  "pct": 0.11},  # 5 a 8  -> 11%
        {"min": 8,  "max": 11, "pct": 0.18},  # 8 a 11 -> 18%
        {"min": 11, "max": 15, "pct": 0.26},  # 11 a 15-> 26%
        {"min": 15, "max": 20, "pct": 0.34},  # 15 a 20-> 34%
        {"min": 20, "max": 25, "pct": 0.42},  # 20 a 25-> 42%
        {"min": 25, "max": None, "pct": 0.50},# >25    -> 50%
    ]),
    num_rows="dynamic",
    key="tabla_ba"
)

# Nocturno
st.sidebar.markdown("### Nocturno")
noct_pct = st.sidebar.number_input("Recargo nocturno (%)", min_value=0.0, value=25.0, step=0.5) / 100.0

# Descuentos laborales
st.sidebar.markdown("### Descuentos laborales")
afp_lab_pct = st.sidebar.number_input("AFP Laboral (%)", min_value=0.0, value=12.71, step=0.01) / 100.0
afp_lab_base = st.sidebar.selectbox("Base AFP Laboral", ["salario_base", "total_ganado"], index=0)
rc_iva_pct = st.sidebar.number_input("RC-IVA (%)", min_value=0.0, value=0.0, step=0.5) / 100.0
rc_iva_min = st.sidebar.number_input("Umbral RC-IVA", min_value=0.0, value=9451.0, step=50.0)
ap_sol_pct = st.sidebar.number_input("Aporte Solidario (%)", min_value=0.0, value=0.0, step=0.5) / 100.0
ap_sol_min = st.sidebar.number_input("Umbral Aporte Solidario", min_value=0.0, value=13000.0, step=50.0)

# Aportes patronales
st.sidebar.markdown("### Aportes patronales")
afp_pat_pct = st.sidebar.number_input("AFP Patronal (%)", min_value=0.0, value=10.51, step=0.01) / 100.0
caja_salud_pct = st.sidebar.number_input("Caja de Salud (%)", min_value=0.0, value=10.00, step=0.01) / 100.0
otros_emple_pct = st.sidebar.number_input("Otros Empleador (%)", min_value=0.0, value=1.71, step=0.01) / 100.0
ap_pat_base = st.sidebar.selectbox("Base Aportes Patronales", ["salario_base", "total_ganado"], index=0)

# Provisión anual
st.sidebar.markdown("### Provisión anual")
meses_aguinaldo = st.sidebar.number_input("Meses de aguinaldo por año", min_value=0.0, value=1.0, step=0.5)

# Construcción de Params (¡usa calc_date, no date.today()!)
params = Params(
    base_antiguedad=base_antig,
    salary_min=salary_min,
    seniority_table=tabla_ba.to_dict(orient="records"),
    ba_multiplier=ba_multiplier,
    nocturnal_pct=noct_pct,
    afp_laboral_pct=afp_lab_pct,
    afp_laboral_base=afp_lab_base,
    rc_iva_pct=rc_iva_pct,
    rc_iva_min=rc_iva_min,
    aporte_solidario_pct=ap_sol_pct,
    aporte_solidario_min=ap_sol_min,
    afp_patronal_pct=afp_pat_pct,
    caja_salud_pct=caja_salud_pct,
    otros_emple_pct=otros_emple_pct,
    aporte_patronal_base=ap_pat_base,
    meses_aguinaldo_por_anio=meses_aguinaldo,
    calc_date=calc_date,
)

# ---------------- Entrada de datos ----------------
st.title("💼 Administración de Costos — Entrada según tu plantilla")

expected_cols = ["nombre", "salario_base", "fecha_ingreso", "sexo", "trabaja_nocturno"]

col1, col2 = st.columns([2, 1])
with col1:
    uploaded = st.file_uploader("Cargar CSV (UTF-8) con columnas: " + ", ".join(expected_cols), type=["csv"])
with col2:
    st.markdown("#### Columnas esperadas")
    st.code(",".join(expected_cols), language="text")

if "df_in" not in st.session_state:
    st.session_state.df_in = pd.DataFrame(columns=expected_cols)

if uploaded is not None:
    try:
        dfu = pd.read_csv(uploaded)
        for c in expected_cols:
            if c not in dfu.columns:
                dfu[c] = ""
        st.session_state.df_in = dfu[expected_cols]
        st.success("CSV cargado correctamente.")
    except Exception as e:
        st.error(f"No se pudo leer el CSV: {e}")

st.subheader("1) Entrada (editable)")
df_edit = st.data_editor(
    st.session_state.df_in,
    num_rows="dynamic",
    use_container_width=True,
    key="editor_empleados"
)

# ---------------- Cálculo ----------------
st.subheader("2) Resultados")
if df_edit.empty:
    st.info("Agrega al menos una fila.")
    df_out = pd.DataFrame()
else:
    rows = [compute_row(r, params) for r in df_edit.to_dict(orient="records")]
    df_out = pd.DataFrame(rows)

st.dataframe(df_out, use_container_width=True)

# ---------------- Descarga ----------------
st.subheader("3) Descargar")
if not df_out.empty:
    st.download_button(
        "⬇️ Descargar CSV",
        data=df_out.to_csv(index=False).encode("utf-8"),
        file_name="resultados_costos.csv",
        mime="text/csv"
    )
