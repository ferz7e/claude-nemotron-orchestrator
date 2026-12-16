# Política de seguridad

*[Read in English](SECURITY.md)*

**Este proyecto ya no se mantiene.** Los bypasses de su guardia integrada no se van a corregir aquí. La guardia mantenida es [claude-remote-guard](https://github.com/ferz7e/claude-remote-guard): por favor, reporta allí los bypasses de la guardia.

Este plugin es una capa de seguridad, así que los bypasses importan.

**Para reportar una vulnerabilidad**, usa la **notificación privada de vulnerabilidades** de GitHub en este repositorio: *Security → Report a vulnerability*. Ejemplos de vulnerabilidades:
- un comando que hace push, despliega o desactiva el guard sin ser bloqueado
- una forma de que el worker salga de su carpeta
- una forma de que el worker lea secretos

No abras un issue público para reportar bypasses.

Por favor, incluye:
- el comando exacto o la llamada a la herramienta
- tus versiones de Claude Code y OpenCode
- tu sistema operativo

Los falsos positivos comunes, en los que algo inofensivo se bloquea, pueden ir en un issue normal.

Antes de reportar, lee [docs/es/security.md](docs/es/security.md) para el modelo de amenazas y los límites conocidos.
