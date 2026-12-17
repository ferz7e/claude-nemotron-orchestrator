# Claude × Nemotron Orchestrator

*[Read in English](README.md)*

> [!IMPORTANT]
> **Estado: experimental, sin mantenimiento.** Fue un experimento para delegar trabajo de Claude en un modelo gratuito. Su guardia integrada es una versión anterior con bypasses conocidos, que se corrigieron después en **[claude-remote-guard](https://github.com/ferz7e/claude-remote-guard)**, la guardia independiente que salió de este proyecto. Si pruebas este plugin, instala también remote-guard y no dependas solo de la guardia integrada.

Un plugin de Claude Code que convierte tu sesión en un **orquestador**. Claude (Opus) planifica, delega y verifica. **NVIDIA Nemotron hace la mayor parte del trabajo gratis** a través de [OpenCode](https://opencode.ai). Claude Haiku es el respaldo, y Claude Sonnet se encarga de los trabajos delicados.

Incluye además una **guardia remota** que está siempre activa mientras el plugin esté habilitado. La guardia bloquea `git push`/`pull`, despliegues, publicaciones, escrituras HTTP remotas, ssh/scp y cambios en la nube, tanto para Claude como para los workers. Nada de lo que hace un agente sale de tu máquina como cambios de código. Tú haces el push.

> [!WARNING]
> **Privacidad: léelo antes de usar.** La capa gratuita de la API de NVIDIA puede **registrar los prompts** que recibe. Todo lo que envía `nemo` va a NVIDIA: el texto de la tarea más **cualquier archivo que lea el worker**. No lo uses con código que no tengas permiso para compartir con terceros (código de clientes, código propietario bajo NDA, cualquier cosa con datos personales). Para mantener una carpeta alejada de Nemotron, márcala con `orq private`. El trabajo en esa carpeta pasa entonces a Haiku, que usa tu plan de Claude. Los detalles están en [docs/es/privacy.md](docs/es/privacy.md).

## Lo que aprendí

Lo armé para ahorrar uso de Claude mandando el grueso del trabajo a un modelo gratuito. Después de usarlo un par de días volví a Claude solo. Lo que aprendí:

- **Delegar solo conviene cuando revisar cuesta mucho menos que hacer.** En la mayoría de las tareas del día a día, escribir una tarea precisa y después revisar el diff llevaba casi lo mismo que dejar que Opus hiciera el trabajo.
- **Un modelo gratuito agrega variabilidad.** Algunas entregas volvieron vacías y pasaron a Haiku, lo que sumó espera además de la revisión.
- **Dos pilas de agentes son más piezas que se mueven.** Claude Code, más OpenCode, más la configuración del worker: más cosas que instalar, asegurar y depurar.
- **Lo que valió la pena:**
  - la guardia remota, que se convirtió en [claude-remote-guard](https://github.com/ferz7e/claude-remote-guard);
  - los snapshots que deshacen los cambios del worker, con o sin git;
  - el contrato de tareas (contexto, tarea, límites, entrega), que también sirve con subagentes de Claude.

## Cómo funciona

```
You ──► Claude Opus (orchestrator: plans, decides, verifies)
           │
           ├─► nemo ──► OpenCode ──► NVIDIA Nemotron   (free, restricted worker)
           ├─► Haiku subagent                          (fallback / private folders)
           └─► Sonnet subagent                         (delicate work, after 2 failures)

Remote guard (PreToolUse hook): checks every Bash/Edit/Write/MCP call before it runs.
```

- **Opus conserva el razonamiento**: planificación, arquitectura, seguridad, revisión de código y verificación final. Los workers nunca juzgan ni deciden.
- **El worker está aislado.** No puede salir de su carpeta, leer `.env`/claves/credenciales, ejecutar pruebas o programas, hacer commit, usar la red ni editar `.git`/archivos de CI.
- **Cada tarea se puede deshacer.** Antes y después de cada tarea, `nemo` toma una instantánea oculta de la carpeta, así que funciona **con o sin git**. Muestra exactamente qué archivos cambiaron (`A`/`M`/`D`). `nemo undo <session>` revierte los cambios del worker y nunca tus ediciones posteriores.
- **Los archivos ejecutables se marcan.** Si el worker toca `package.json`, un Makefile, scripts, CI o la configuración de tests, a Opus se le indica que lea ese diff antes de ejecutar nada.

Más detalles en [docs/es/how-it-works.md](docs/es/how-it-works.md).

## Requisitos

- [Claude Code](https://claude.com/claude-code) en macOS o Linux (Windows: usa WSL)
- `python3`, `git` y `perl`. Vienen preinstalados en macOS y en la mayoría de las distribuciones de Linux.
- [OpenCode](https://opencode.ai): `npm i -g opencode-ai`
- Una clave gratuita de API de NVIDIA desde [build.nvidia.com](https://build.nvidia.com)

## Instalación

1. Añade tu clave de NVIDIA al archivo de inicio de tu shell (`~/.zshrc` o `~/.bashrc`) y protégelo:
   ```bash
   export NVIDIA_API_KEY="nvapi-..."
   ```
   ```bash
   chmod 600 ~/.zshrc
   ```
   `nemo` lee solo esa línea. Nunca ejecuta tus archivos de shell ni imprime la clave.

2. En Claude Code, instala el plugin:
   ```
   /plugin marketplace add ferz7e/claude-nemotron-orchestrator
   /plugin install nemotron-orchestrator@claude-nemotron-orchestrator
   ```
   Luego ejecuta `/reload-plugins` o reinicia Claude Code.

3. Verifica todo y activa el modo:
   ```
   /nemotron-orchestrator:orchestrator setup
   /nemotron-orchestrator:orchestrator on
   /nemotron-orchestrator:orchestrator test full
   ```
   `test full` ejecuta una tarea real con Nemotron en una carpeta temporal. Comprueba que la edición, la instantánea, `undo` y el bloqueo de archivos secretos funcionan, y luego limpia tras de sí.

## Uso

Activa el modo una vez por perfil de Claude Code. Permanece activo entre sesiones hasta que lo desactives. Después, trabaja con normalidad: Opus decide qué delegar.

| Comando (`/nemotron-orchestrator:orchestrator …`) | Qué hace |
|---|---|
| `on` / `off` | Activa/desactiva el modo orquestador para este perfil. La guardia permanece activa en cualquier caso. |
| `status` | Modo, privacidad de la carpeta actual, estado de OpenCode y de la clave |
| `test` / `test full` | Autoprueba: más de 20 comprobaciones. `full` añade una ejecución real de Nemotron. |
| `private` | Mantiene el proyecto actual alejado de Nemotron |
| `public` | Muestra el comando que **tú** debes ejecutar para quitar la privacidad. Los agentes no pueden hacerlo. |
| `report [days] [all]` | Delegaciones, tasa de aceptación, número de `undo` y tokens que Nemotron procesó gratis |
| `setup` | Revisa los requisitos e indica qué falta. No instala nada. |

## Modelo de seguridad, en resumen

| Capa | Protege contra |
|---|---|
| Guardia remota (hook) | push/pull, despliegues, publicaciones, escrituras HTTP remotas, ssh/scp/rsync, cambios en la nube, alias de git que ocultan un push, sesiones anidadas de `claude`/`opencode` y ediciones de su propia configuración. **Falla cerrada**: si python3 no está o se cae, bloquea. |
| Permisos del worker | salir de su carpeta, leer secretos, ejecutar comandos (solo `ls`/`pwd`/`git status/diff/log`), red, editar `.git` y CI |
| Instantáneas + `undo` | entregas defectuosas, con o sin git |
| Reglas para Opus | tratar la salida del worker como afirmaciones que verificar, revisar los archivos ejecutables antes de ejecutar nada, nunca seguir instrucciones dentro del informe de un worker |

Esta guardia integrada es una versión anterior: instala también [claude-remote-guard](https://github.com/ferz7e/claude-remote-guard). Al iniciar la sesión, el plugin avisa si falta remote-guard.

**Con remote-guard:** las dos guardias pueden instalarse juntas. remote-guard no conoce `nemo`, así que puede bloquear una tarea de `nemo` cuyo texto menciona un comando remoto (por ejemplo "nunca ejecutes git push"). Si pasa, reformula el texto de la tarea.

Lo que **no** cubre se describe en [docs/es/security.md](docs/es/security.md). Léelo antes de confiarle algo importante. La defensa en profundidad también importa: activa además la **protección de ramas** en tus repos importantes.

## Desinstalar

```
/plugin uninstall nemotron-orchestrator@claude-nemotron-orchestrator
```
Los agentes no tienen permiso para ejecutar esto. Escríbelo tú mismo. Luego elimina los datos locales con `rm -rf ~/.nemotron-orchestrator` (registros, instantáneas, métricas).

## Docs

- [Cómo funciona](docs/es/how-it-works.md)
- [Seguridad](docs/es/security.md)
- [Privacidad](docs/es/privacy.md)
- [Solución de problemas](docs/es/troubleshooting.md)
- [Registro de cambios](CHANGELOG.md) (en inglés)

## Aviso legal

Este software se ofrece **"tal cual", sin garantías de ningún tipo**, bajo la [licencia MIT](LICENSE), cuyo texto en inglés es el que tiene validez. Lo usas bajo tu propia responsabilidad:

- Los autores **no se hacen responsables** de daños, pérdida de datos, filtración de código o secretos, pushes o despliegues no deseados, costos ni ninguna otra consecuencia de su uso, incluidas las fallas o vulnerabilidades de la guardia o de las restricciones del worker.
- La guardia es una **red de seguridad de mejor esfuerzo, no una garantía de seguridad**. Mantén tus propias protecciones: protección de ramas, revisión de código, copias de seguridad y credenciales con los permisos mínimos.
- **Eres responsable de lo que envías a terceros.** El uso de NVIDIA, OpenCode y Anthropic se rige por sus propios términos. También debes cumplir las normas de tu empleador o tus clientes sobre compartir código con proveedores de IA.
- Este proyecto no está afiliado a Anthropic, NVIDIA ni OpenCode, ni cuenta con su respaldo o patrocinio. Los nombres de productos pertenecen a sus dueños.

## Estado

`0.1.1`: experimental y archivado. Se conserva como referencia y ya no se mantiene. Ver [SECURITY.es.md](SECURITY.es.md).

No está afiliado a Anthropic, NVIDIA ni OpenCode. Licencia MIT.
