# Observatorio Integral Educativo y Predictivo de Nuñoa (v7.0 — Arquitectura Python)

Plataforma analítica y predictiva desarrollada íntegramente en **Python** para el análisis demográfico histórico (**2015–2026**) y proyección econométrica (**2027–2029**) de las instituciones educativas secundarias del distrito de **Nuñoa** (Melgar, Puno) y su articulación con el **Instituto de Educación Superior Tecnológico Público de Nuñoa (IESTP Nuñoa)**.

## Estructura del Repositorio

```text
observatorio_integral_nunoa_python/
├── app.py                              # Aplicación principal interactiva en Streamlit
├── requirements.txt                    # Dependencias Python (Streamlit, Pandas, NumPy, Plotly, OpenPyXL)
├── data/
│   └── escale_nunoa_2015_2026.json     # Base de datos auditada ESCALE-MINEDU (4 II.EE. Secundarias + IESTP Nuñoa)
├── src/
│   ├── econometric_engine.py           # Motor econométrico de flujo de cohortes y regresión por escenarios
│   ├── report_generator.py             # Exportador de informes técnico-científicos (.md) y libros Excel (.xlsx)
│   └── build_static_site.py            # Compilador Python que genera docs/index.html para GitHub Pages
├── docs/
│   └── index.html                      # Versión web estática compilada para GitHub Pages
├── .streamlit/
│   └── config.toml                     # Configuración visual institucional
└── .github/workflows/
    └── deploy_observatorio.yml         # Automatización CI/CD en GitHub Actions
```

## Ejecución Local

1. Clonar el repositorio e instalar dependencias:
   ```bash
   pip install -r requirements.txt
   ```
2. Ejecutar el dashboard interactivo en Streamlit:
   ```bash
   streamlit run app.py
   ```
3. (Opcional) Regenerar la versión estática para GitHub Pages:
   ```bash
   python src/build_static_site.py
   ```

## Despliegue en GitHub

* **Streamlit Community Cloud:** Conecta este repositorio en `share.streamlit.io` apuntando al archivo principal `app.py`.
* **GitHub Pages:** Activa **Settings → Pages → Source: Deploy from a branch (`main` / carpeta `/docs`)**. Cada vez que modifiques los datos o el motor en Python, GitHub Actions recompilará `docs/index.html` automáticamente.

---
**Autor:** Ing. Julio Cesar Carpio Ticona • Docente de Educación Superior Tecnológica e Investigador TIC (IESTP Nuñoa) • ORCID: `0000-0002-7149-412X`
