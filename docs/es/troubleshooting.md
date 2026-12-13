# Troubleshooting

*[Read in English](../troubleshooting.md)*

Empieza con la autoprueba. Explica cada fallo y qué hacer al respecto:

```
/nemotron-orchestrator:orchestrator test
```

| Síntoma | Causa / solución |
|---|---|
| `orq: command not found` | El plugin no está habilitado en este perfil, o no se recargó Claude Code. Ejecuta `/plugin` para revisar y luego `/reload-plugins`. |
| Todo va a Haiku | Ejecuta `status`. Causas habituales: falta OpenCode (`npm i -g opencode-ai`), falta `NVIDIA_API_KEY`, o la carpeta es privada. |
| `NEMOTRON_UNAVAILABLE: NVIDIA_API_KEY is missing` | Añade `export NVIDIA_API_KEY="nvapi-..."` a `~/.zshrc` o `~/.bashrc`. La línea debe empezar con `export`. |
| `NEMOTRON_UNAVAILABLE (hung at startup)` | La API de NVIDIA está lenta o limitando las solicitudes. Opus recurre a Haiku automáticamente. Si sigue pasando, vuelve a intentarlo más tarde. |
| `NEMO_REPO_HAS_CONFIG` | La carpeta, o un directorio superior hasta la raíz del repo, tiene `opencode.json` o `.opencode/`. Una configuración del proyecto podría relajar las restricciones del worker, así que nemo se niega. Esto es intencional. |
| `NEMO_BUSY` | Ya hay dos workers en ejecución (entre todos los perfiles). Espera a que termine uno. |
| `folder too broad` | Estás en tu carpeta personal. Haz `cd` a un proyecto, o usa `--dir`. |
| La tarea se ejecutó en "solo lectura" sin preguntar | La carpeta tiene más de 20.000 archivos. Apunta `--dir` a una subcarpeta, o sube `NEMO_MAX_FILES`. |
| `🛑 BLOCKED by remote guard` en algo inofensivo | Es una heurística. Ejecuta el comando tú mismo con `!` en Claude Code. Si es un falso positivo claro, abre un issue con el comando. |
| El guard bloquea todo | Falta `python3` o el guard falló. Se cierra por diseño ante fallos. Revisa `python3 --version` y luego ejecuta `test`. |
| Los ids de modelo ya no existen | NVIDIA renombra modelos. Ejecuta `opencode models nvidia` y define `NEMO_MODEL_FAST`, `NEMO_MODEL_CODE` y `NEMO_MODEL_HARD` en tu shell. |

## Ejecutar las suites de pruebas (contribuidores)

```bash
bash tests/nemo.sh     # nemo with a fake OpenCode: no network, no tokens
bash tests/guard.sh    # guard: hundreds of blocked/allowed cases
```

Si este plugin ya está habilitado en tu Claude Code, su guard bloqueará que un agente ejecute `tests/guard.sh`, porque el archivo contiene cadenas de push y deploy. Ejecútalo tú mismo con `!` o en una terminal normal.
