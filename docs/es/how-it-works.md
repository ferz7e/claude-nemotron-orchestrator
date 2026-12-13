# How it works

*[Read in English](../how-it-works.md)*

## Piezas

| Archivo | Función |
|---|---|
| `hooks/session-start.sh` | Al iniciar la sesión, si el modo está ON para este perfil, inyecta `config/rules.md` en el contexto de Claude |
| `hooks/guard` → `lib/guard.py` | Hook PreToolUse: revisa cada llamada de Bash/Edit/Write/MCP antes de que se ejecute (salida 2 = bloqueada) |
| `bin/nemo` | Envía una tarea a Nemotron a través de OpenCode con el agente restringido `worker` |
| `bin/orq` | on/off, status, test, privacy, report, setup |
| `config/rules.md` | Las reglas operativas del orquestador (qué delegar, cómo verificar, escalado) |
| `config/worker.json` | Configuración de OpenCode para el worker: acceso al modelo y **permisos** |
| `skills/orchestrator/SKILL.md` | El comando `/nemotron-orchestrator:orchestrator` |

Claude Code pone el `bin/` del plugin en el PATH, así que Claude llama a `nemo` y `orq` directamente. El estado local vive en `~/.nemotron-orchestrator/` (modo 700):

```
state/ON-<profile>     mode flags
logs/                  raw worker output (7 days)
snapshots/             hidden snapshot stores (7 days)
metrics.jsonl          one line per delegation, verdict and undo
```

## El ciclo de orquestación

1. **Plan.** Opus escribe un plan breve. Solo pide aprobación si algo es irreversible o ambiguo.
2. **Delegate.** Cada tarea pasa por un contrato que el worker no puede saltarse:
   ```
   nemo code <<'EOF'
   CONTEXT: paths, stack, decisions already made
   TASK: concrete steps
   LIMITS: what not to touch or decide
   DELIVERY: exact short format
   EOF
   ```
   Niveles: `fast` (mecánico), `code` (código acotado, tests), `hard` (el trabajo más difícil que aún vale la pena delegar).
3. **Verify.** El informe del worker se trata como *afirmaciones*. Opus las contrasta con la lista de archivos cambiados de nemo y con el diff, y luego ejecuta los tests por su cuenta.
4. **Rate.** `nemo rate <session> good|bad|haiku|sonnet` alimenta `report`.
5. **Escalate.** Una entrega mala recibe un reintento con `--continue`. Si vuelve a fallar, Opus ejecuta `nemo undo` y pasa la tarea a Sonnet.

Opus nunca lanza subagentes Opus. El razonamiento profundo se queda en la sesión principal, y los workers reciben decisiones ya tomadas.

## nemo en detalle

```
nemo <fast|code|hard> [--dir <folder>] [--read-only] [--continue <session>]
nemo rate <session> <good|bad|haiku|sonnet>
nemo undo <session>
```

- **Carpeta.** El worker trabaja en `--dir` (por defecto: la carpeta actual) y no puede salir de ella (`external_directory: deny`). nemo rechaza `/` y tu carpeta personal.
- **Snapshots.** Antes y después de la tarea, nemo registra el estado de la carpeta en un almacén git oculto dentro de `~/.nemotron-orchestrator/snapshots/`. Tu proyecto nunca se toca, y no se crea ningún `.git` en él. Los repos git anidados se capturan por separado. `node_modules`, las salidas de compilación, `.env*` y los archivos de claves quedan excluidos.
- **Undo.** `nemo undo` restaura solo los archivos cuyo contenido actual sigue siendo exactamente el que dejó el worker. Si editaste un archivo después, se deja como está y se informa.
- **Carpetas grandes.** Las carpetas con más de 20.000 archivos (`NEMO_MAX_FILES`) se ejecutan en modo solo lectura automáticamente. Para editar, apunta `--dir` a una subcarpeta.
- **Paralelismo.** Como máximo 2 workers se ejecutan a la vez entre todos los perfiles. Una tercera llamada recibe `NEMO_BUSY`.
- **Tiempo.** El presupuesto es de 540 s (`NEMO_TIMEOUT`), por debajo del límite de 600 s de Bash de Claude Code. Si OpenCode no imprime nada durante 45 s, nemo reintenta una vez.
- **Modelos.** Cámbialos con `NEMO_MODEL_FAST`, `NEMO_MODEL_CODE` y `NEMO_MODEL_HARD`. Usa ids de modelo de OpenCode, por ejemplo `nvidia/nvidia/nemotron-...`.

### Códigos de salida

| Código | Salida | El orquestador hace |
|---|---|---|
| 0 | `NEMO_OK` | verify |
| 1 | error de uso | corregir el comando |
| 2 | `NEMOTRON_UNAVAILABLE` | la misma tarea con Haiku |
| 3 | `NEMO_PRIVATE` | Haiku para la sesión |
| 4 | `NEMO_REPO_HAS_CONFIG` | Haiku (la carpeta tiene su propia configuración de OpenCode, que podría anular las restricciones del worker) |
| 5 | `NEMO_BUSY` | esperar, volver a lanzar |

## Permisos del worker (`config/worker.json`)

OpenCode aplica la **última regla que coincida**, por eso las reglas de denegación se listan después de las de permiso.

- **bash:** todo denegado excepto `ls`, `pwd`, `git status`, `git diff` y `git log`. Incluso esos se deniegan con redirecciones, tuberías, `;`, `&`, `$(…)`, rutas absolutas, `..`, `--output`, `--ext-diff`, `--textconv`, `--no-index` o `-c`.
- **read:** denegado para `.env*` (excepto `.example`/`.sample`/`.template`), claves, certificados, credenciales, `secrets/`, claves SSH, configuración de kube y el estado de Terraform.
- **edit:** denegado para `.git`, CI (`.github`, `.gitlab-ci.yml`), `.husky`, `.claude`, `.opencode`, la configuración de OpenCode, el marcador de privacidad, archivos de entorno y secretos.
- **Red y delegación:** `webfetch`, `websearch`, `task`, `skill`, `question` y `external_directory` están todos denegados.

El worker se ejecuta con `opencode run --pure`, y su configuración se pasa a través de `OPENCODE_CONFIG_CONTENT`. Tus plugins y configuración propios de OpenCode no le aplican.
