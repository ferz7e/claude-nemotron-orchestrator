# Privacidad

*[Read in English](../privacy.md)*

> [!WARNING]
> **El nivel gratuito de la API de NVIDIA puede registrar y conservar las indicaciones que recibe.** Consulta los términos actuales de NVIDIA en [build.nvidia.com](https://build.nvidia.com) antes de usarlo en algo sensible.

## Lo que sale de tu máquina

| Destino | Lo que se envía | Cuándo |
|---|---|---|
| **NVIDIA** (vía OpenCode) | El texto de la tarea que escribe Opus, además de **el contenido de cada archivo que lee el trabajador** | Cada llamada a `nemo` |
| **Anthropic** | Tu conversación normal de Claude Code, incluidas las entregas del trabajador | Siempre (como con cualquier uso de Claude Code) |

El trabajador **no puede** leer archivos `.env`, claves, certificados, credenciales, carpetas `secrets/`, claves SSH, la configuración de kube ni el estado de Terraform. Tampoco puede salir de su carpeta. Todo lo demás de esa carpeta que elija leer **se envía a NVIDIA**.

## Mantener el código alejado de Nemotron

Marca un proyecto como privado:

```
/nemotron-orchestrator:orchestrator private
```

Esto crea `.orchestrator-private` en la raíz del repositorio, o en la carpeta actual cuando no hay git. También agrega el marcador a `.git/info/exclude`, para que nunca se confirme. El marcador se aplica a esa carpeta **y todo lo que hay debajo**, en cada perfil de Claude Code. En una carpeta privada, nemo se niega a ejecutarse (salida 3), y Opus envía el volumen a Haiku, que se mantiene dentro de tu plan de Claude.

Solo **tú** puedes levantar la privacidad: `rm <carpeta>/.orchestrator-private`. Los agentes están bloqueados para eliminar el marcador.

## Política recomendada para equipos

- **Marca como privado, por defecto:** código de cliente, código bajo NDA, cualquier cosa con datos personales o de salud, código sensible en seguridad (autenticación, pagos, criptografía), y repositorios con secretos confirmados en el historial.
- **Probablemente esté bien:** trabajo de código abierto, proyectos personales, herramientas internas sin nada sensible, documentación.
- Si tu empresa tiene una política sobre envío de código a proveedores de IA externos, se aplica a NVIDIA aquí, por separado de Anthropic.

## Datos locales

`~/.nemotron-orchestrator/` (modo 700) contiene:

- `logs/`: resultado sin procesar del trabajador, incluidos extractos de los archivos que leyó. Se eliminan después de 7 días.
- `snapshots/`: copias antes/después de las carpetas que el trabajador editó. Se eliminan después de 7 días.
- `metrics.jsonl`: nombre de la carpeta, nivel, modelo, id de sesión, tokens, duración y veredictos. Sin código y sin texto de la tarea.

Elimínalo todo en cualquier momento con `rm -rf ~/.nemotron-orchestrator`.
