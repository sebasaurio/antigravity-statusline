# Antigravity Statusline

[English](README.md) | **Español**

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.8+](https://img.shields.io/badge/Python-3.8%2B-blue.svg)](https://www.python.org/)
[![Antigravity CLI](https://img.shields.io/badge/Antigravity-CLI-9cf.svg)](https://antigravity.google)

Una statusline limpia, responsive y sin dependencias para **Google Antigravity CLI** (`agy`), con un preset nativo para el footer de Codex.

Ofrece visibilidad en tiempo real del consumo de cuota, el estado de razonamiento del modelo, el uso de la ventana de contexto, el estado de Git, el directorio actual y el ahorro de RTK.

```text
⚙ WORKING │ 🤖 Gemini 3.8 Flash (High) │ 📊 [░░░░░░░░] 5% (81.5k/1.0M) │ ⚡ 5h: 74% ⏳2h42m │ Wk: 95% │ ⎇ main* │ 📁 SQXTools
```

---

## Funcionalidades

- **⚡ Cuota y temporizadores de reinicio en tiempo real**
  - **Ventana móvil de 5 horas (`5h`)**: porcentaje restante y tiempo hasta el reinicio (ej.: `⚡ 5h: 74% ⏳2h42m`).
  - **Saldo semanal (`Wk`)**: cuota semanal restante (ej.: `Wk: 95%`).
  - **Colores tipo semáforo**: verde por encima de 50%, amarillo entre 20–50%, rojo por debajo de 20%.
  - **Soporte multimodelo**: detecta automáticamente los buckets de cuota de Gemini y de terceros (Claude, GPT, etc.).
- **📊 Medidor visual de contexto**: barra de progreso (`[█░░░░░░░]`) y tokens usados/máximo (`81.5k/1.0M`).
- **🤖 Estado del ciclo del agente**: `⚡ THINKING`, `⚙ WORKING`, `✍ EDITING` o `● IDLE`, más el modelo activo y su nivel de razonamiento (`Gemini 3.8 Flash (High)`).
- **⎇ Integración con Git**: rama activa, marca de cambios sin commit (`*`) y commits adelante/atrás (`↑1`, `↓2`).
- **📁 Directorio actual**: nombre del workspace o carpeta.
- **🛡 Ahorro de tokens de RTK**: lee `history.db` de RTK si está disponible y muestra tokens ahorrados y porcentaje de reducción.
- **📐 Autoajuste responsive**: se adapta a `terminal_width` y oculta badges de menor prioridad en terminales estrechas para evitar saltos de línea.

---

## Instalación

### Opción 1 — Instalación rápida (clonar y ejecutar)

```bash
git clone https://github.com/sebasaurio/antigravity-statusline.git
cd antigravity-statusline
./install.sh
```

Para Codex CLI, configura su footer nativo para mostrar estado de ejecución, modelo y razonamiento, uso de contexto, límites de 5 horas y semanales, rama de Git, directorio actual y tokens de sesión:

```bash
./install.sh --codex
```

Para configurar ambos clientes:

```bash
./install.sh --both
```

Codex admite un conjunto fijo de segmentos nativos en lugar de un comando externo de statusline, por lo que su footer nativo no muestra la cuota de Antigravity ni el badge de ahorro de RTK. `--codex` también registra `codex_statusline.py` como proveedor MCP de statusline: activa *Custom status line* en `/experimental` y elige **SQX statusline** en `/statusline`. Usa `/statusline` cuando quieras para reordenar elementos. Consulta la [referencia de configuración de Codex](https://developers.openai.com/codex/config-reference/) para `tui.status_line`.

### Opción 2 — Instalación manual

1. Copia `statusline.py` al directorio de Antigravity CLI:

```bash
mkdir -p ~/.gemini/antigravity-cli
cp statusline.py ~/.gemini/antigravity-cli/statusline.py
chmod +x ~/.gemini/antigravity-cli/statusline.py
```

2. Agrega o actualiza `statusLine` en `~/.gemini/antigravity-cli/settings.json`:

```json
{
  "statusLine": {
    "type": "command",
    "command": "/home/<your-user>/.gemini/antigravity-cli/statusline.py"
  }
}
```

3. Reinicia la sesión de Antigravity CLI.

---

## Cómo funciona

Antigravity CLI envía el estado de la sesión y la telemetría a `statusLine.command` en cada cambio mediante `stdin`, como un JSON con `quota`, `context_window`, `model`, `agent_state` y `terminal_width`.

`statusline.py` analiza ese payload, lo formatea con códigos ANSI estándar e imprime una sola línea en `stdout`. Solo usa la biblioteca estándar de Python (`json`, `os`, `re`, `shutil`, `sqlite3`, `subprocess`, `sys`), sin paquetes externos.

El instalador de Codex actualiza `tui.status_line` en `~/.codex/config.toml` (o `$CODEX_HOME/config.toml`) conservando el resto de la configuración. Codex renderiza esos segmentos de forma nativa; no ejecuta `statusline.py`.

---

## Licencia

[MIT](LICENSE) © Sebastian Cardoza
