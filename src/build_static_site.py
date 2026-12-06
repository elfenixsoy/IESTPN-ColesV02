import json
from pathlib import Path
from econometric_engine import MotorEconometricoNunoa


def build_github_pages():
    """
    Compila los resultados del motor econométrico en Python hacia una aplicación
    web estática autocontenida (docs/index.html) lista para GitHub Pages.
    """
    motor = MotorEconometricoNunoa("data/escale_nunoa_2015_2026.json")
    df_sec_all = motor.get_df_secundaria()

    payload = {
        "metadata": motor.metadata,
        "instituciones": ["Todas"] + sorted(df_sec_all["institucion"].unique().tolist()),
        "escenarios": list(motor.ESCENARIOS.keys()),
        "proyecciones_secundaria": {},
        "proyecciones_iestp": {},
        "interpretaciones": {}
    }

    for esc in motor.ESCENARIOS.keys():
        payload["proyecciones_secundaria"][esc] = {}
        payload["interpretaciones"][esc] = {
            "IESTP Nuñoa": motor.generar_interpretacion_academica("IESTP Nuñoa", esc)
        }
        for inst in payload["instituciones"]:
            df_p = motor.proyectar_secundaria(inst, esc)
            payload["proyecciones_secundaria"][esc][inst] = df_p.to_dict(orient="records")
            payload["interpretaciones"][esc][inst] = motor.generar_interpretacion_academica(inst, esc)

        df_ip = motor.proyectar_articulacion_iestp(esc)
        payload["proyecciones_iestp"][esc] = df_ip.to_dict(orient="records")

    html_template = f"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Observatorio Integral Educativo Nuñoa | ESCALE & IESTP Nuñoa</title>
  <script src="https://cdn.tailwindcss.com"></script>
  <script defer src="https://cdn.jsdelivr.net/npm/alpinejs@3.x.x/dist/cdn.min.js"></script>
  <script src="https://cdn.jsdelivr.net/npm/apexcharts"></script>
</head>
<body class="bg-slate-50 text-slate-800 dark:bg-slate-950 dark:text-slate-100 transition-colors duration-200"
      x-data="observatorioApp()" x-init="init()">
  <header class="bg-gradient-to-r from-blue-900 via-indigo-900 to-slate-900 text-white shadow-lg">
    <div class="max-w-7xl mx-auto px-4 py-6 flex flex-col md:flex-row md:items-center md:justify-between gap-4">
      <div>
        <span class="text-xs uppercase tracking-widest bg-blue-700/60 px-2.5 py-1 rounded-full font-semibold">
          ESCALE - MINEDU | Distrito de Nuñoa - Melgar - Puno
        </span>
        <h1 class="text-2xl md:text-3xl font-bold mt-2">Observatorio Integral Educativo y Predictivo de Nuñoa</h1>
        <p class="text-sm text-blue-200 mt-1">Serie Histórica 2015–2026 y Proyección Econométrica 2027–2029 | Articulación IESTP Nuñoa</p>
      </div>
      <div class="flex items-center gap-3">
        <button @click="toggleDark()" class="px-3 py-2 rounded-lg bg-white/10 hover:bg-white/20 text-sm font-medium">
          <span x-text="darkMode ? '☀️ Modo Claro' : '🌙 Modo Oscuro'"></span>
        </button>
      </div>
    </div>
  </header>

  <main class="max-w-7xl mx-auto px-4 py-6 space-y-6">
    <!-- Controles -->
    <section class="bg-white dark:bg-slate-900 p-4 rounded-xl shadow border border-slate-200 dark:border-slate-800 grid grid-cols-1 md:grid-cols-2 gap-4">
      <div>
        <label class="block text-xs font-semibold uppercase text-slate-500 mb-1">Institución Educativa Secundaria</label>
        <select x-model="institucion" @change="renderCharts()"
                class="w-full rounded-lg border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2.5 text-sm">
          <template x-for="inst in data.instituciones" :key="inst">
            <option :value="inst" x-text="inst"></option>
          </template>
        </select>
      </div>
      <div>
        <label class="block text-xs font-semibold uppercase text-slate-500 mb-1">Escenario Econométrico (2027–2029)</label>
        <select x-model="escenario" @change="renderCharts()"
                class="w-full rounded-lg border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 p-2.5 text-sm">
          <template x-for="esc in data.escenarios" :key="esc">
            <option :value="esc" x-text="esc"></option>
          </template>
        </select>
      </div>
    </section>

    <!-- KPIs -->
    <section class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
      <div class="bg-white dark:bg-slate-900 p-5 rounded-xl shadow border border-slate-200 dark:border-slate-800">
        <p class="text-xs uppercase text-slate-500 font-semibold">Matrícula Secundaria 2026</p>
        <p class="text-3xl font-bold text-blue-600 mt-1" x-text="kpiSec2026"></p>
        <p class="text-xs text-slate-400 mt-1">Base auditada ESCALE</p>
      </div>
      <div class="bg-white dark:bg-slate-900 p-5 rounded-xl shadow border border-slate-200 dark:border-slate-800">
        <p class="text-xs uppercase text-slate-500 font-semibold">Proyección Secundaria 2029</p>
        <p class="text-3xl font-bold text-indigo-600 mt-1" x-text="kpiSec2029"></p>
        <p class="text-xs text-slate-400 mt-1" x-text="'Escenario: ' + escenario"></p>
      </div>
      <div class="bg-white dark:bg-slate-900 p-5 rounded-xl shadow border border-slate-200 dark:border-slate-800">
        <p class="text-xs uppercase text-slate-500 font-semibold">Matrícula IESTP Nuñoa 2029</p>
        <p class="text-3xl font-bold text-emerald-600 mt-1" x-text="kpiIestp2029"></p>
        <p class="text-xs text-slate-400 mt-1">Flujo de cohortes superior</p>
      </div>
      <div class="bg-white dark:bg-slate-900 p-5 rounded-xl shadow border border-slate-200 dark:border-slate-800">
        <p class="text-xs uppercase text-slate-500 font-semibold">Tasa Absorción IESTP 2029</p>
        <p class="text-3xl font-bold text-amber-600 mt-1" x-text="kpiAbsorcion2029 + '%'"></p>
        <p class="text-xs text-slate-400 mt-1">Egresados 5.º captados</p>
      </div>
    </section>

    <!-- Gráficos -->
    <section class="grid grid-cols-1 lg:grid-cols-2 gap-6">
      <div class="bg-white dark:bg-slate-900 p-5 rounded-xl shadow border border-slate-200 dark:border-slate-800">
        <h2 class="font-bold text-base mb-3">Evolución y Proyección de Matrícula Secundaria (2015–2029)</h2>
        <div id="chartSecundaria" class="w-full h-80"></div>
      </div>
      <div class="bg-white dark:bg-slate-900 p-5 rounded-xl shadow border border-slate-200 dark:border-slate-800">
        <h2 class="font-bold text-base mb-3">Articulación Territorial y Matrícula IESTP Nuñoa (2015–2029)</h2>
        <div id="chartIestp" class="w-full h-80"></div>
      </div>
    </section>

    <!-- Interpretación Académica -->
    <section class="bg-blue-50 dark:bg-slate-900/90 border-l-4 border-blue-600 p-5 rounded-r-xl shadow space-y-3">
      <h3 class="font-bold text-blue-900 dark:text-blue-300">Interpretación Académica Automatizada</h3>
      <p class="text-sm leading-relaxed" x-html="formatMd(data.interpretaciones[escenario][institucion])"></p>
      <p class="text-sm leading-relaxed" x-html="formatMd(data.interpretaciones[escenario]['IESTP Nuñoa'])"></p>
    </section>
  </main>

  <footer class="max-w-7xl mx-auto px-4 py-6 text-center text-xs text-slate-500 border-t border-slate-200 dark:border-slate-800">
    Compilado automáticamente desde Python (<code>src/build_static_site.py</code>) • Autor: Ing. Julio Cesar Carpio Ticona
  </footer>

  <script>
    const OBSERVATORIO_DATA = {json.dumps(payload, ensure_ascii=False)};

    function observatorioApp() {{
      return {{
        data: OBSERVATORIO_DATA,
        institucion: "Todas",
        escenario: "Base (Tendencial)",
        darkMode: false,
        chartSec: null,
        chartIes: null,
        kpiSec2026: 0,
        kpiSec2029: 0,
        kpiIestp2029: 0,
        kpiAbsorcion2029: 0,
        init() {{
          this.renderCharts();
        }},
        toggleDark() {{
          this.darkMode = !this.darkMode;
          document.documentElement.classList.toggle('dark', this.darkMode);
          this.renderCharts();
        }},
        formatMd(txt) {{
          return txt.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
        }},
        renderCharts() {{
          const secRows = this.data.proyecciones_secundaria[this.escenario][this.institucion];
          const iesRows = this.data.proyecciones_iestp[this.escenario];

          const r2026 = secRows.find(r => r.anio === 2026);
          const r2029 = secRows.find(r => r.anio === 2029);
          const i2029 = iesRows.find(r => r.anio === 2029);

          this.kpiSec2026 = r2026 ? r2026.matricula_total : 0;
          this.kpiSec2029 = r2029 ? r2029.matricula_total : 0;
          this.kpiIestp2029 = i2029 ? i2029.matricula_total : 0;
          this.kpiAbsorcion2029 = i2029 ? i2029.tasa_absorcion_distrital_pct : 0;

          const themeMode = this.darkMode ? 'dark' : 'light';

          if (this.chartSec) this.chartSec.destroy();
          this.chartSec = new ApexCharts(document.querySelector("#chartSecundaria"), {{
            chart: {{ type: 'area', height: 310, toolbar: {{ show: false }}, background: 'transparent' }},
            theme: {{ mode: themeMode }},
            series: [
              {{ name: 'Matrícula Total', data: secRows.map(r => r.matricula_total) }},
              {{ name: 'Egresados 5.º Grado', data: secRows.map(r => r.egresados_5to) }}
            ],
            xaxis: {{ categories: secRows.map(r => r.anio) }},
            stroke: {{ curve: 'smooth', width: 3 }},
            colors: ['#2563eb', '#10b981'],
            annotations: {{
              xaxis: [{{ x: 2026, borderColor: '#f59e0b', label: {{ text: 'Inicio Proyección', style: {{ color: '#fff', background: '#f59e0b' }} }} }}]
            }}
          }});
          this.chartSec.render();

          if (this.chartIes) this.chartIes.destroy();
          this.chartIes = new ApexCharts(document.querySelector("#chartIestp"), {{
            chart: {{ type: 'line', height: 310, toolbar: {{ show: false }}, background: 'transparent' }},
            theme: {{ mode: themeMode }},
            series: [
              {{ name: 'Matrícula IESTP', type: 'column', data: iesRows.map(r => r.matricula_total) }},
              {{ name: 'Ingresantes Anuales', type: 'line', data: iesRows.map(r => r.ingresantes) }}
            ],
            xaxis: {{ categories: iesRows.map(r => r.anio) }},
            stroke: {{ width: [0, 3], curve: 'smooth' }},
            colors: ['#4f46e5', '#f59e0b'],
            annotations: {{
              xaxis: [{{ x: 2026, borderColor: '#10b981', label: {{ text: 'Horizonte 2027-2029', style: {{ color: '#fff', background: '#10b981' }} }} }}]
            }}
          }});
          this.chartIes.render();
        }}
      }};
    }}
  </script>
</body>
</html>
"""
    docs_dir = Path("docs")
    docs_dir.mkdir(exist_ok=True)
    out_file = docs_dir / "index.html"
    out_file.write_text(html_template, encoding="utf-8")
    print(f"Sitio estático generado correctamente en: {out_file}")


if __name__ == "__main__":
    build_github_pages()
