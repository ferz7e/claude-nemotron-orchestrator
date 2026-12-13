# Seguridad

*[Read in English](../security.md)*

## Objetivos

1. **Ningún agente toca código remoto ni infraestructura.** Sin push ni pull, sin desplegar, sin publicar, sin escritura remota. Eso lo hace la persona humana.
2. **El trabajador de bajo costo está contenido.** Permanece dentro de una carpeta, no puede leer secretos, no puede ejecutar nada ni usar la red.
3. **Los errores son reversibles.** Cada edición del trabajador puede enumerarse y deshacerse.
4. **La protección no puede desactivarse mediante un agente.** El guardia protege sus propios archivos, la ubicación de instalación del plugin, la configuración de Claude Code y los marcadores de privacidad.

## El guardia remoto

`hooks/guard` se ejecuta antes de cada llamada Bash, Edit, Write, MultiEdit, NotebookEdit y MCP, y bloquea la llamada con el código de salida 2. **Falla de forma segura**: una entrada no válida, una `python3` ausente o cualquier cierre inesperado significa *bloqueado*.

**Bloquea:**
- `git push`, `pull`, `send-pack`, `send-email` y `request-pull`, además de `subtree`/`lfs` push. También bloquea cambios en remotos, la creación de alias de git, `git -c alias.…`, y alias existentes que resuelvan a push o pull.
- `gh` excepto subcomandos de solo lectura, y `gh api` con métodos o campos de escritura.
- Comandos de publicación y despliegue: npm/pnpm/yarn/bun publish, docker push, cargo, twine, gem, vercel, netlify, firebase, fly, railway, wrangler, terraform/tofu apply, pulumi up, mutaciones de kubectl/helm, serverless, Elastic Beanstalk y Heroku.
- Escrituras con `curl`/`wget`/`httpie`/`xh` (POST, PUT, PATCH, DELETE, datos o subida) a cualquier cosa que no sea localhost.
- `ssh`, `scp`, `sftp`, `telnet`, `mosh` y `rsync` remoto.
- `aws`, `gcloud`, `az`, `doctl`, `gsutil` y `supabase` con verbos mutantes.
- Herramientas MCP que escriben en GitHub, GitLab, Bitbucket, Vercel, Netlify o npm (push, merge, crear PR/issue/release, desplegar…).
- `claude …` excepto `--version`, `--help`, `doctor`, `plugin list|details|validate` y `mcp list`. Una sesión anidada o la desactivación de un plugin evitarían el guardia.
- `opencode …` excepto `--version`, `--help`, `models`, `agent`, `auth` y `stats`. Los trabajadores deben pasar por `nemo`.

**Revisa el interior de:** `bash -c`, `sh -c`, `eval`, `$(…)` y comillas invertidas, scripts de shell locales que ejecutas, scripts de npm (`npm run x` verifica `prex`, `x` y `postx`), envolturas `sudo`/`env`/`timeout` y lanzadores al estilo `npx`.

**Autoprotección.** Estas rutas se pueden **leer y copiar hacia afuera**, pero no modificar (sin Edit/Write, redirección, `rm`, `mv`, `sed -i`, `cp` dentro de ellas, etc.):
- `~/.claude*/settings.json` y `settings.local.json`, incluido `.claude/settings.local.json` de un proyecto (allí vive `enabledPlugins`)
- `~/.claude*/plugins/`, la carpeta del plugin y `$CLAUDE_CODE_PLUGIN_CACHE_DIR`
- `~/.nemotron-orchestrator/`
- los marcadores `.orchestrator-private`
- `~/.config/opencode/opencode.json(c)`

Si un comando menciona una ruta protegida **y** contiene algo que pueda ejecutarse (`bash`, `sh`, `eval`, `xargs`, `find`, `python`, `perl`, `node`, `while read`…), se bloquea. Eso cierra los trucos de "leer una ruta y luego ejecutarla" (`echo "rm …" | bash`, `ls … | xargs rm`).

## Límites conocidos: de lo que esto NO protege

Sé honesto contigo mismo sobre estos:

- **El guardia es un analizador heurístico, no un entorno aislado.** Cubre las formas comunes y creativamente indirectas de enviar o desplegar, pero un modelo determinado y adversario podría encontrar una construcción que no analice. Usa **protección de ramas** y revisiones obligatorias en repositorios importantes como la verdadera última línea de defensa.
- **Scripts que el guardia no puede ver.** Si el código ya está en tu repositorio (una prueba, un paso de compilación, un hook de git) envía o despliega, al ejecutarlo lo hace. El guardia lee los scripts invocados directamente y los scripts de npm, pero no todo lo que invoca un ejecutor de pruebas o un Makefile. Por eso los trabajadores no pueden ejecutar nada, y por eso Opus debe revisar los "archivos ejecutados" antes de ejecutar pruebas.
- **Destrucción local.** El guardia se trata de la seguridad *remota*. Opus aún puede eliminar o romper archivos locales, como cualquier sesión de Claude Code. Usa los propios modos de permiso de Claude Code y confirma cambios con frecuencia.
- **El guardia solo está activo mientras el plugin lo esté.** Tú (no un agente) puedes desactivarlo o desinstalarlo. Los agentes están bloqueados para hacerlo mediante Bash y ediciones de archivo, pero no para *pedírtelo*.
- **La cobertura de MCP se basa en nombres.** Una herramienta MCP con capacidad de escritura y un nombre inusual podría pasar. Revisa los servidores MCP que instalas.
- **Red desde otras herramientas.** Los entornos de ejecución de lenguajes (un script de `python` o `node` que ejecutas) pueden realizar solicitudes HTTP que el guardia no ve.
- **Inyección de prompts.** Los archivos que lee el trabajador pueden contener instrucciones. Se le indica al trabajador que las ignore y está muy restringido, y se le indica a Opus que nunca siga instrucciones que aparezcan en el informe de un trabajador. Eso reduce el riesgo; no lo elimina.

## Datos en reposo

`~/.nemotron-orchestrator/` se crea con modo 700 y los archivos con umask 077. Los registros y las instantáneas se eliminan después de 7 días. La clave de NVIDIA nunca se escribe allí: nemo la lee del entorno o del archivo de inicio de tu shell, y solo se analiza esa línea.

## Notificación de una vulnerabilidad

Consulta [SECURITY.md](../../SECURITY.es.md).
