import io
import pandas as pd
from datetime import datetime


def exportar_excel_completo(df_sec: pd.DataFrame, df_iestp: pd.DataFrame, escenario: str) -> bytes:
    """Genera un libro Excel (.xlsx) multi-hoja listo para descargar."""
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df_sec.to_excel(writer, sheet_name="Secundaria_Nunoa", index=False)
        df_iestp.to_excel(writer, sheet_name="Articulacion_IESTP", index=False)
        resumen = pd.DataFrame({
            "Parámetro": ["Distrito", "Provincia / Región", "Escenario Econométrico", "Fecha de Generación", "Fuente Oficial"],
            "Valor": ["Nuñoa", "Melgar - Puno", escenario, datetime.now().strftime("%Y-%m-%d %H:%M"), "ESCALE - MINEDU (2015-2026)"]
        })
        resumen.to_excel(writer, sheet_name="Metadatos", index=False)
    return output.getvalue()


def generar_informe_tecnico_md(interpretacion_sec: str, interpretacion_iestp: str, escenario: str) -> str:
    """Genera un informe técnico-científico descargable en formato Markdown."""
    fecha = datetime.now().strftime("%d/%m/%Y")
    return f"""# Informe Técnico-Científico: Observatorio Integral Educativo de Nuñoa (v7.0 Python)

**Fecha de emisión:** {fecha}  
**Ámbito territorial:** Distrito de Nuñoa, Provincia de Melgar, Departamento de Puno  
**Escenario seleccionado:** {escenario}  
**Fuente de datos:** Padrón y Estadística de la Calidad Educativa (ESCALE - MINEDU, serie 2015–2026)  

---

## 1. Resumen Ejecutivo
El presente documento sintetiza el comportamiento histórico (2015–2026) y las proyecciones econométricas (2027–2029) del ecosistema educativo de nivel secundario y educación superior tecnológica en el distrito de Nuñoa, articulando las cuatro instituciones educativas secundarias con el **Instituto de Educación Superior Tecnológico Público de Nuñoa (IESTP Nuñoa)**.

## 2. Análisis Demográfico de Educación Secundaria
{interpretacion_sec.replace('**', '')}

## 3. Modelamiento de Flujo de Cohortes y Captación del IESTP Nuñoa
{interpretacion_iestp.replace('**', '')}

## 4. Recomendaciones de Gestión Institucional
1. **Planificación de Metas de Atención:** Ajustar la oferta de vacantes de los programas de estudio (APSTI, Producción Agropecuaria y Contabilidad) en función de los egresados proyectados de 5.º de secundaria.
2. **Prevención de la Deserción Rural:** Focalizar estrategias de tutoría y soporte socioeconómico en las instituciones de ámbito rural y periurbano.
3. **Articulación Vocacional Temprana:** Implementar talleres de pensamiento computacional, tecnologías digitales e innovación agropecuaria dirigidos a estudiantes de 4.º y 5.º grado de secundaria del distrito.
"""
