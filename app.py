import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from src.econometric_engine import MotorEconometricoNunoa
from src.report_generator import exportar_excel_completo, generar_informe_tecnico_md

st.set_page_config(
    page_title="Observatorio Integral Nuñoa | ESCALE & IESTP Nuñoa",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Estilos personalizados ligeros
st.markdown("""
<style>
    .main-header {
        background: linear-gradient(90deg, #1e3a8a 0%, #312e81 100%);
        padding: 1.5rem;
        border-radius: 0.75rem;
        color: white;
        margin-bottom: 1.5rem;
    }
    .interpretacion-box {
        background-color: rgba(37, 99, 235, 0.08);
        border-left: 4px solid #2563eb;
        padding: 1rem 1.25rem;
        border-radius: 0.5rem;
        margin-top: 1rem;
    }
</style>
""", unsafe_allow_html=True)

@st.cache_resource
def cargar_motor():
    return MotorEconometricoNunoa("data/escale_nunoa_2015_2026.json")

motor = cargar_motor()
df_sec_raw = motor.get_df_secundaria()
df_iestp_raw = motor.get_df_iestp()

# Sidebar
with st.sidebar:
    st.title("🏛️ Panel de Control")
    st.caption("Distrito de Nuñoa • Melgar • Puno")
    st.divider()

    lista_ie = ["Todas"] + sorted(df_sec_raw["institucion"].unique().tolist())
    inst_seleccionada = st.selectbox("🏫 Institución Educativa Secundaria", lista_ie)
    escenario_sel = st.selectbox("📈 Escenario Econométrico (2027–2029)", list(motor.ESCENARIOS.keys()), index=1)
    rango_anios = st.slider("📅 Rango de Visualización", 2015, 2029, (2015, 2029))

    st.divider()
    st.markdown("**Autoría Técnica:**  \nIng. Julio Cesar Carpio Ticona  \nIESTP Nuñoa • ORCID: `0000-0002-7149-412X`")

# Cabecera
st.markdown("""
<div class="main-header">
    <h2 style="margin:0;">📊 Observatorio Integral Educativo y Predictivo de Nuñoa (v7.0)</h2>
    <p style="margin:0.35rem 0 0 0; opacity:0.9;">
        Diagnóstico Demográfico ESCALE-MINEDU (2015–2026) y Modelamiento de Cohortes hacia el IESTP Nuñoa (2027–2029)
    </p>
</div>
""", unsafe_allow_html=True)

# Cálculos dinámicos
df_sec_proj = motor.proyectar_secundaria(inst_seleccionada, escenario_sel)
df_iestp_proj = motor.proyectar_articulacion_iestp(escenario_sel)

df_sec_view = df_sec_proj[(df_sec_proj["anio"] >= rango_anios[0]) & (df_sec_proj["anio"] <= rango_anios[1])]
df_iestp_view = df_iestp_proj[(df_iestp_proj["anio"] >= rango_anios[0]) & (df_iestp_proj["anio"] <= rango_anios[1])]

# KPIs principales
sec_2026 = df_sec_proj[df_sec_proj["anio"] == 2026].iloc[0]
sec_2029 = df_sec_proj[df_sec_proj["anio"] == 2029].iloc[0]
ies_2026 = df_iestp_proj[df_iestp_proj["anio"] == 2026].iloc[0]
ies_2029 = df_iestp_proj[df_iestp_proj["anio"] == 2029].iloc[0]

col1, col2, col3, col4 = st.columns(4)
col1.metric(
    "Matrícula Secundaria 2026",
    f"{int(sec_2026['matricula_total'])} est.",
    f"{int(sec_2026['egresados_5to'])} egresados 5.º"
)
col2.metric(
    "Proyección Secundaria 2029",
    f"{int(sec_2029['matricula_total'])} est.",
    f"{int(sec_2029['matricula_total'] - sec_2026['matricula_total']):+d} vs 2026"
)
col3.metric(
    "Matrícula IESTP Nuñoa 2029",
    f"{int(ies_2029['matricula_total'])} est.",
    f"{int(ies_2029['matricula_total'] - ies_2026['matricula_total']):+d} vs 2026"
)
col4.metric(
    "Tasa Absorción IESTP 2029",
    f"{ies_2029['tasa_absorcion_distrital_pct']:.1f}%",
    f"Deserción: {ies_2029['desercion_pct']:.2f}%"
)

tab1, tab2, tab3, tab4 = st.tabs([
    "📈 Demografía Secundaria (2015–2029)",
    "🎓 Articulación IESTP Nuñoa",
    "🏫 Comparativa por Institución",
    "📑 Informe Científico y Descargas"
])

with tab1:
    c1, c2 = st.columns([2, 1])
    with c1:
        fig_mat = px.line(
            df_sec_view,
            x="anio",
            y=["matricula_total", "egresados_5to"],
            markers=True,
            title=f"Evolución Histórica y Proyectada — {df_sec_proj.iloc[0]['institucion']}",
            labels={"value": "Estudiantes", "anio": "Año Académico", "variable": "Indicador"}
        )
        fig_mat.add_vline(x=2026.5, line_dash="dash", line_color="orange", annotation_text="Proyección 2027–2029")
        st.plotly_chart(fig_mat, use_container_width=True)

    with c2:
        fig_des = px.bar(
            df_sec_view,
            x="anio",
            y="desercion_pct",
            color="tipo",
            title="Tasa de Deserción Interanual (%)",
            labels={"desercion_pct": "Deserción (%)", "anio": "Año", "tipo": "Serie"}
        )
        st.plotly_chart(fig_des, use_container_width=True)

    interp_sec = motor.generar_interpretacion_academica(inst_seleccionada, escenario_sel)
    st.markdown(f'<div class="interpretacion-box">{interp_sec}</div>', unsafe_allow_html=True)
    st.dataframe(df_sec_view, use_container_width=True, hide_index=True)

with tab2:
    fig_iestp = go.Figure()
    fig_iestp.add_trace(go.Bar(
        x=df_iestp_view["anio"],
        y=df_iestp_view["matricula_total"],
        name="Matrícula Total IESTP Nuñoa",
        marker_color="#3b82f6"
    ))
    fig_iestp.add_trace(go.Scatter(
        x=df_iestp_view["anio"],
        y=df_iestp_view["ingresantes"],
        name="Ingresantes Anuales",
        mode="lines+markers",
        line=dict(color="#f59e0b", width=3)
    ))
    fig_iestp.add_trace(go.Scatter(
        x=df_iestp_view["anio"],
        y=df_iestp_view["egresados_secundaria_prev"],
        name="Egresados 5.º Sec. Nuñoa (t-1)",
        mode="lines+markers",
        line=dict(color="#10b981", width=2, dash="dot")
    ))
    fig_iestp.update_layout(
        title="Flujo de Cohortes: Egresados Secundaria Distrito → Ingresantes y Matrícula IESTP Nuñoa",
        xaxis_title="Año",
        yaxis_title="Estudiantes"
    )
    st.plotly_chart(fig_iestp, use_container_width=True)

    interp_iestp = motor.generar_interpretacion_academica("IESTP Nuñoa", escenario_sel)
    st.markdown(f'<div class="interpretacion-box">{interp_iestp}</div>', unsafe_allow_html=True)
    st.dataframe(df_iestp_view, use_container_width=True, hide_index=True)

with tab3:
    anio_comp = st.selectbox("Seleccionar Año Histórico para Comparativa Interinstitucional", sorted(df_sec_raw["anio"].unique(), reverse=True))
    df_comp = df_sec_raw[df_sec_raw["anio"] == anio_comp]
    c_a, c_b = st.columns(2)
    with c_a:
        fig_pie = px.pie(df_comp, values="matricula_total", names="institucion", title=f"Distribución de Matrícula Secundaria ({anio_comp})", hole=0.4)
        st.plotly_chart(fig_pie, use_container_width=True)
    with c_b:
        fig_ratio = px.bar(df_comp, x="institucion", y=["ratio_alumno_docente", "ratio_alumno_seccion"], barmode="group", title=f"Indicadores de Carga Docente y Sección ({anio_comp})")
        st.plotly_chart(fig_ratio, use_container_width=True)
    st.dataframe(df_comp, use_container_width=True, hide_index=True)

with tab4:
    st.subheader("Exportación de Datos e Informe Técnico-Científico")
    interp_sec_md = motor.generar_interpretacion_academica(inst_seleccionada, escenario_sel)
    interp_iestp_md = motor.generar_interpretacion_academica("IESTP Nuñoa", escenario_sel)
    informe_md = generar_informe_tecnico_md(interp_sec_md, interp_iestp_md, escenario_sel)

    col_d1, col_d2 = st.columns(2)
    with col_d1:
        excel_bytes = exportar_excel_completo(df_sec_proj, df_iestp_proj, escenario_sel)
        st.download_button(
            label="📥 Descargar Base y Proyecciones en Excel (.xlsx)",
            data=excel_bytes,
            file_name=f"observatorio_nunoa_{escenario_sel.split()[0].lower()}_2015_2029.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
    with col_d2:
        st.download_button(
            label="📄 Descargar Informe Técnico en Markdown (.md)",
            data=informe_md,
            file_name=f"informe_tecnico_nunoa_{escenario_sel.split()[0].lower()}.md",
            mime="text/markdown"
        )

    st.markdown("---")
    st.markdown(informe_md)
