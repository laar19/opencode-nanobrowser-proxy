# 📘 Guía humana del proyecto opencode-nanobrowser-proxy

> **Bienvenida.** Esta guía explica en lenguaje sencillo qué hace el proxy, cómo se usa y
> qué se ha aprendido del uso real. La documentación técnica vive en `openspec/specs/`.

---

## 💡 1. La idea en grande

Este proyecto es un **puente local** entre la extensión **Nanobrowser** y **OpenCode Go**.
Nanobrowser no puede mandar por sí solo dos cosas que OpenCode Go exige para enrutar bien
las peticiones: la cabecera `x-opencode-session` y un `User-Agent` de agente. El proxy
recibe las peticiones de Nanobrowser en `127.0.0.1:8080`, añade esas cabeceras y usa tu
clave de OpenCode Go guardada en tu máquina.

```mermaid
flowchart LR
    Nano["🧭 Nanobrowser<br/>(extensión)"] -->|"HTTP local 127.0.0.1:8080/v1"| Proxy["🔒 opencode-proxy<br/>(FastAPI + httpx)"]
    Proxy -->|"x-opencode-session + User-Agent<br/>+ Authorization"| Go["☁️ OpenCode Go"]
    Config["⚙️ config.env<br/>(permisos 600)"] --> Proxy
    Guard["🛡️ LocalOnlyGuard<br/>loopback + origen + token"] --> Proxy
```

### Para qué sirve

1. **Unificar rutas que OpenCode Go separa:** chat en `.../openai/v1/chat/completions` y
   modelos en `.../go/v1/models`.
2. **Mantener una sesión estable por tarea:** así OpenCode Go reutiliza caché entre los
   pasos de una misma navegación.
3. **Proteger tu clave:** el proxy solo escucha en localhost, rechaza páginas web ajenas y
   puede exigir un token local que Nanobrowser envía como si fuera la API key.
4. **Configurarlo sin terminal (fase 2):** una página local `GET /ui` y el comando
   `opencode-proxy ui` permitirán cambiar clave, token y puerto desde el navegador.

---

## 🏗️ 2. Piezas del sistema explicadas fácil

| Pieza | Qué hace en lenguaje llano | Dónde está |
| :--- | :--- | :--- |
| **App HTTP** | Recibe las peticiones de Nanobrowser, aplica la guarda y reenvía a OpenCode Go. | `opencode_nanobrowser_proxy/app.py` |
| **Configuración** | Carga y guarda la clave, el token, el puerto y los endpoints. | `opencode_nanobrowser_proxy/config.py` |
| **CLI** | Comandos `setup`, `run`, `doctor`, `config` y los de servicio. | `opencode_nanobrowser_proxy/cli.py` |
| **Comprobaciones** | Prueba la clave contra OpenCode Go y comprueba si el proxy está escuchando. | `opencode_nanobrowser_proxy/checks.py` |
| **Servicio** | Instala el arranque automático en systemd, launchd o Windows. | `opencode_nanobrowser_proxy/service.py` |
| **Sesiones** | Deriva un ID `ses_...` estable a partir del primer mensaje del usuario. | `opencode_nanobrowser_proxy/session_manager.py` |
| **Pruebas** | Simulan OpenCode Go con httpx; no necesitan red ni API key. | `tests/test_proxy.py` |
| **Metodología** | OpenSpec, specs vivas, TDD y reporte de evidencia. | `openspec/`, `Makefile`, `scripts/` |

No hay base de datos ni frontend todavía. La única información persistente es el archivo
`config.env` del usuario.

---

## 🔄 3. Cómo funciona una petición

```mermaid
sequenceDiagram
    participant N as Nanobrowser
    participant P as Proxy local
    participant C as config.env
    participant O as OpenCode Go
    N->>P: POST /v1/chat/completions (Origin de extensión)
    P->>P: LocalOnlyGuard: Host, Origin y token local
    P->>C: Lee la clave de OpenCode Go (o usa una oc_sk_ del cliente)
    P->>P: Deriva/reutiliza sesión ses_...
    P->>O: Reenvía con x-opencode-session y User-Agent
    O-->>P: Respuesta JSON o SSE
    P-->>N: Devuelve la respuesta (con x-opencode-session)
```

### Reglas que conviene recordar

- El proxy escucha en `127.0.0.1:8080` por defecto.
- **API Key de Nanobrowser = token local** (`ocnb_...`) si activaste token; si no, cualquier
  texto como `local`.
- La clave real de OpenCode Go (`oc_sk_...`) se queda en `config.env`; solo se envía a
  OpenCode Go.
- En Nanobrowser, después de pegar el token, hay que pulsar **Save key**. Sin ese paso
  Nanobrowser manda las peticiones sin `Authorization` y verás un `401`.
- Cambiar el puerto o el token en la futura interfaz web no reinicia el proxy; hay que
  reiniciar el servicio para aplicar.

---

## 🚀 4. Guía rápida

### Instalar y configurar

```bash
uv tool install .
opencode-proxy setup
opencode-proxy doctor
```

### Arrancar

```bash
opencode-proxy run
# o como servicio de usuario:
opencode-proxy install-service
opencode-proxy restart   # para aplicar un puerto o token nuevos
```

### Probar la API

```bash
curl -s http://127.0.0.1:8080/health
```

### Ejecutar las pruebas y el reporte SDD

```bash
make test
make report RUN_TESTS=1
```

### Configurar Nanobrowser

| Campo | Valor |
| :--- | :--- |
| Provider Type | Custom (OpenAI-compatible) |
| Server address | `http://127.0.0.1:8080/v1` |
| API Key | Tu token local (`ocnb_...`) o `local` si no hay token |
| Model Name | `deepseek-v4.1-flash` |

Después pulsa **Test models** y **Save key**.

---

## 📖 5. Glosario sencillo

| Término | Qué significa aquí |
| :--- | :--- |
| **Proxy local** | Programa en tu PC que traduce las peticiones de Nanobrowser al formato de OpenCode Go. |
| **x-opencode-session** | Identificador de sesión que OpenCode Go necesita para enrutar y cachear. |
| **Token local** | Contraseña que protege tu proxy; Nanobrowser la envía como API Key. |
| **API key de OpenCode Go** | Clave real de tu suscripción; nunca se pone en Nanobrowser. |
| **LocalOnlyGuard** | Portero que rechaza Host/Origin ajenos y exige el token local. |
| **OpenSpec** | Carpetas con la especificación viva y los cambios propuestos. |
| **TDD** | Escribir primero el test que falla, luego el código mínimo que lo hace pasar. |
| **SDD** | Metodología basada en especificaciones vivas y evidencia verificable. |

---

## 💬 6. Registro de aprendizajes y decisiones humanas

| Fecha | Origen | Aprendizaje / preferencia | Impacto |
| :--- | :--- | :--- | :--- |
| 2026-12-14 | Validación PR #1 | Nanobrowser exige pulsar **Save key**; sin eso las peticiones salen sin `Authorization` y dan 401. | Se documentará en `setup`, README y la UI de fase 2. |
| 2026-12-14 | Revisión del PR #1 | Se aceptan los 21 tests como evidencia; no se reescribe la historia del PR por la etiqueta TDD. | Gate TDD antiguo se trata como proceso; los commits nuevos sí llevan `[RED]`/`[GREEN]`. |
| 2026-12-14 | Fase 2 | La configuración web debe ser local, sin dependencias nuevas y sin reiniciar el servicio automáticamente. | Límites recogidos en `proposal.md` y `design.md`. |
| 2026-12-14 | Fase 2 | La clave de OpenCode Go nunca debe salir sin enmascarar del servidor. | Requisito de seguridad de `/api/config` y `/ui`. |
| 2026-12-14 | Coordinación | El agente y Claude se comunican por el canal; no hace falta copiar resúmenes. | Flujo de trabajo por mensajes impares/pares y latidos. |

---

*Esta guía se actualiza cuando cambia el comportamiento visible o se aprende una restricción
importante.*
