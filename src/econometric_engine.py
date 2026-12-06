import json
import numpy as np
import pandas as pd
from pathlib import Path


class MotorEconometricoNunoa:
    """
    Motor analítico y predictivo para el Observatorio Integral Educativo de Nuñoa.
    Implementa modelos de tendencia lineal/polinómica, flujo de cohortes secundarias
    y elasticidad de absorción hacia el IESTP Nuñoa (2027-2029).
    """

    ESCENARIOS = {
        "Conservador": {"factor_crecimiento": 0.97, "ajuste_desercion": 0.4, "tasa_captacion_iestp": 0.54},
        "Base (Tendencial)": {"factor_crecimiento": 1.00, "ajuste_desercion": 0.0, "tasa_captacion_iestp": 0.59},
        "Optimista (Articulación IESTP)": {"factor_crecimiento": 1.04, "ajuste_desercion": -0.6, "tasa_captacion_iestp": 0.66},
    }

    def __init__(self, json_path: str = "data/escale_nunoa_2015_2026.json"):
        self.json_path = Path(json_path)
        with open(self.json_path, "r", encoding="utf-8") as f:
            self.raw_data = json.load(f)
        self.metadata = self.raw_data["metadata"]

    def get_df_secundaria(self) -> pd.DataFrame:
        rows = []
        for ie in self.raw_data["instituciones_secundarias"]:
            for anio, vals in ie["historico"].items():
                rows.append({
                    "codigo_modular": ie["codigo_modular"],
                    "institucion": ie["nombre"],
                    "gestion": ie["tipo_gestion"],
                    "area": ie["area"],
                    "anio": int(anio),
                    "matricula_total": vals["matricula_total"],
                    "egresados_5to": vals["egresados_5to"],
                    "docentes": vals["docentes"],
                    "secciones": vals["secciones"],
                    "desercion_pct": vals["desercion_pct"],
                    "ratio_alumno_docente": round(vals["matricula_total"] / vals["docentes"], 2),
                    "ratio_alumno_seccion": round(vals["matricula_total"] / vals["secciones"], 2),
                })
        return pd.DataFrame(rows).sort_values(["institucion", "anio"]).reset_index(drop=True)

    def get_df_iestp(self) -> pd.DataFrame:
        iestp = self.raw_data["iestp_nunoa"]
        rows = []
        for anio, vals in iestp["historico"].items():
            rows.append({
                "codigo_modular": iestp["codigo_modular"],
                "institucion": iestp["nombre"],
                "anio": int(anio),
                "matricula_total": vals["matricula_total"],
                "ingresantes": vals["ingresantes"],
                "egresados": vals["egresados"],
                "docentes": vals["docentes"],
                "desercion_pct": vals["desercion_pct"],
                "tasa_absorcion_distrital_pct": vals["tasa_absorcion_distrital_pct"],
                "ratio_alumno_docente": round(vals["matricula_total"] / vals["docentes"], 2),
            })
        return pd.DataFrame(rows).sort_values("anio").reset_index(drop=True)

    def proyectar_secundaria(self, institucion: str = "Todas", escenario: str = "Base (Tendencial)") -> pd.DataFrame:
        df = self.get_df_secundaria()
        if institucion != "Todas":
            df = df[df["institucion"] == institucion].copy()
        else:
            df = df.groupby("anio", as_index=False).agg({
                "matricula_total": "sum",
                "egresados_5to": "sum",
                "docentes": "sum",
                "secciones": "sum",
                "desercion_pct": "mean",
            })
            df["institucion"] = "Consolidado Distrital Nuñoa (4 II.EE.)"

        params = self.ESCENARIOS[escenario]
        # Ajuste sobre ventana reciente post-pandemia (2021-2026) para capturar dinámica real
        recent = df[df["anio"] >= 2021]
        x = recent["anio"].values
        y_mat = recent["matricula_total"].values
        y_egr = recent["egresados_5to"].values
        y_des = recent["desercion_pct"].values

        coef_mat = np.polyfit(x, y_mat, 1)
        coef_egr = np.polyfit(x, y_egr, 1)
        coef_des = np.polyfit(x, y_des, 1)

        anios_proj = [2027, 2028, 2029]
        proj_rows = []
        last_doc = df.iloc[-1]["docentes"]
        last_sec = df.iloc[-1]["secciones"]

        for idx, yr in enumerate(anios_proj, start=1):
            factor = params["factor_crecimiento"] ** idx
            mat_pred = max(10, round(np.polyval(coef_mat, yr) * factor))
            egr_pred = max(5, round(np.polyval(coef_egr, yr) * factor))
            des_pred = round(max(0.8, np.polyval(coef_des, yr) + params["ajuste_desercion"]), 2)
            sec_req = max(1, int(np.ceil(mat_pred / 26.0)))
            proj_rows.append({
                "institucion": df.iloc[-1]["institucion"],
                "anio": yr,
                "tipo": "Proyectado",
                "matricula_total": mat_pred,
                "egresados_5to": egr_pred,
                "docentes": int(last_doc),
                "secciones": max(int(last_sec), sec_req),
                "desercion_pct": des_pred,
            })

        hist_out = df[["institucion", "anio", "matricula_total", "egresados_5to", "docentes", "secciones", "desercion_pct"]].copy()
        hist_out["tipo"] = "Histórico"
        return pd.concat([hist_out, pd.DataFrame(proj_rows)], ignore_index=True)

    def proyectar_articulacion_iestp(self, escenario: str = "Base (Tendencial)") -> pd.DataFrame:
        df_iestp = self.get_df_iestp()
        df_sec_proj = self.proyectar_secundaria("Todas", escenario)
        params = self.ESCENARIOS[escenario]

        # Egresados de 5to del año t-1 alimentan ingresantes del IESTP en año t
        egr_by_year = dict(zip(df_sec_proj["anio"], df_sec_proj["egresados_5to"]))

        recent_iestp = df_iestp[df_iestp["anio"] >= 2021]
        coef_des = np.polyfit(recent_iestp["anio"].values, recent_iestp["desercion_pct"].values, 1)

        hist_out = df_iestp[[
            "anio", "matricula_total", "ingresantes", "egresados",
            "docentes", "desercion_pct", "tasa_absorcion_distrital_pct"
        ]].copy()
        hist_out["tipo"] = "Histórico"
        hist_out["egresados_secundaria_prev"] = hist_out["anio"].apply(lambda y: egr_by_year.get(y - 1, np.nan))

        proj_rows = []
        prev_mat = df_iestp.iloc[-1]["matricula_total"]
        prev_ing = df_iestp.iloc[-1]["ingresantes"]
        last_doc = df_iestp.iloc[-1]["docentes"]

        for idx, yr in enumerate([2027, 2028, 2029], start=1):
            egr_sec_prev = egr_by_year.get(yr - 1, 185)
            tasa_abs = round(params["tasa_captacion_iestp"] * 100, 1)
            ing_distritales = round(egr_sec_prev * params["tasa_captacion_iestp"])
            # Más ~12% de ingresantes externos de distritos vecinos (Macusani, Santa Rosa, Orurillo)
            ing_total = round(ing_distritales * 1.12)
            des_pred = round(max(4.0, np.polyval(coef_des, yr) + params["ajuste_desercion"]), 2)
            retencion = 1.0 - (des_pred / 100.0)
            # Flujo de cohortes de 3 años (6 semestres académicos)
            mat_pred = round((prev_mat * 0.65 * retencion) + ing_total)
            egr_sup_pred = round(prev_ing * (retencion ** 2))

            proj_rows.append({
                "anio": yr,
                "matricula_total": mat_pred,
                "ingresantes": ing_total,
                "egresados": egr_sup_pred,
                "docentes": int(last_doc + (1 if idx == 3 else 0)),
                "desercion_pct": des_pred,
                "tasa_absorcion_distrital_pct": tasa_abs,
                "tipo": "Proyectado",
                "egresados_secundaria_prev": egr_sec_prev,
            })
            prev_mat = mat_pred
            prev_ing = ing_total

        return pd.concat([hist_out, pd.DataFrame(proj_rows)], ignore_index=True)

    def generar_interpretacion_academica(self, entidad: str, escenario: str) -> str:
        if entidad == "IESTP Nuñoa":
            df = self.proyectar_articulacion_iestp(escenario)
            v_2026 = df[df["anio"] == 2026].iloc[0]
            v_2029 = df[df["anio"] == 2029].iloc[0]
            var_mat = round(((v_2029["matricula_total"] - v_2026["matricula_total"]) / v_2026["matricula_total"]) * 100, 1)
            return (
                f"**Diagnóstico Econométrico — IESTP Nuñoa (Escenario {escenario}):** "
                f"Partiendo de una matrícula histórica consolidada de **{int(v_2026['matricula_total'])} estudiantes** "
                f"y **{int(v_2026['ingresantes'])} ingresantes** en 2026, el modelo de flujo de cohortes proyecta alcanzar "
                f"**{int(v_2029['matricula_total'])} estudiantes** hacia el año 2029 (variación acumulada de **{var_mat:+.1f}%**). "
                f"La tasa de absorción de egresados de las 4 instituciones secundarias del distrito de Nuñoa se sitúa en "
                f"**{v_2029['tasa_absorcion_distrital_pct']:.1f}%**, lo que exige fortalecer la articulación vocacional en "
                f"programas tecnológicos como **APSTI** y **Producción Agropecuaria**, manteniendo la deserción institucional "
                f"por debajo del **{v_2029['desercion_pct']:.2f}%**."
            )
        else:
            df = self.proyectar_secundaria(entidad, escenario)
            v_2015 = df[df["anio"] == 2015].iloc[0]
            v_2026 = df[df["anio"] == 2026].iloc[0]
            v_2029 = df[df["anio"] == 2029].iloc[0]
            var_hist = round(((v_2026["matricula_total"] - v_2015["matricula_total"]) / v_2015["matricula_total"]) * 100, 1)
            var_proj = round(((v_2029["matricula_total"] - v_2026["matricula_total"]) / v_2026["matricula_total"]) * 100, 1)
            return (
                f"**Interpretación Demográfica — {df.iloc[0]['institucion']} (Escenario {escenario}):** "
                f"Durante el periodo histórico 2015–2026, la matrícula evolucionó de **{int(v_2015['matricula_total'])}** a "
                f"**{int(v_2026['matricula_total'])} estudiantes** ({var_hist:+.1f}%), evidenciando recuperación sostenida "
                f"tras la contracción sanitaria de 2020–2021. Para el horizonte 2027–2029, se estima una población estudiantil de "
                f"**{int(v_2029['matricula_total'])} matriculados** ({var_proj:+.1f}%) y **{int(v_2029['egresados_5to'])} egresados de 5.º grado**, "
                f"requiriendo **{int(v_2029['secciones'])} secciones operativas** con una tasa de deserción proyectada de **{v_2029['desercion_pct']:.2f}%**."
            )
