# Motor Web en Rust Puro y Escudo de Contenidos Inspirado en Brave para Sistemas Operativos Minimalistas musl y glibc

**Autor:** William Steve Rodriguez Villamizar (wisrovi rodriguez)  
**Afiliación:** AI Leader & Solutions Architect, wisrovi-suit (https://github.com/wisrovi/w-cli)  
**Ubicación:** Badajoz, Extremadura, España  
**Correo:** wisrovi.rodriguez@gmail.com  

---

## Resumen

Las distribuciones Linux minimalistas —especialmente los dispositivos estáticos basados en `musl`— no pueden incluir motores Chromium ni WebKit sin inflar el tamaño de la imagen en cientos de megabytes. Presentamos **wos-browser**, un cliente HTTP/HTTPS y analizador HTML en Rust puro de $551{,}5$\,KiB ($564\,784$\,bytes) en **wOS** que aplica una validación estricta de URL `http`/`https`, actualización automática a HTTPS y eliminación de scripts inspirada en Brave (`apply_brave_shields`) para el renderizado aislado en iframe dentro de **wos-desktop** (`:8899`), así como el renderizado en terminal dentro de **wos-tui**. A lo largo de $N=30$ ejecuciones reales de descarga y análisis sobre el HTML del portal **wOS** de $121\,855$\,bytes, `wos-browser` alcanza una latencia mediana de $8{,}605$\,ms ($p_{95}=14{,}787$\,ms), superando a una línea base estándar en Python `urllib`+`HTMLParser` ($111{,}506$\,ms $p_{50}$) en $13{,}0\times$, mientras rechaza esquemas peligrosos `javascript:`, `file://` y `data:` con código de salida `1`.

**Palabras clave:** Rust, Motor HTTP, Saneamiento HTML, Validación de URL, musl, wOS

---

## I. Introducción

Los operadores que depuran nodos remotos en el borde o clústeres de MLOps a menudo necesitan inspeccionar documentación, paneles de control o páginas de portal directamente desde una sesión SSH minimalista o un escritorio web ligero. Integrar un motor de navegador C++ completo rompe los presupuestos de huella estática `musl` [3], mientras que delegar en descargadores basados en scripts sin verificar expone los hosts de iframe a ataques de *cross-site scripting* e inyección de esquemas [4].

**wOS** resuelve ambas restricciones con `crates/wos-browser`, un *crate* de Rust [2], [1] seguro en memoria compilado tanto para `musl` (**wOS Lite**) como para `glibc` (**Python 3.15** y **Desktop**). Alimenta a tres consumidores: la CLI `wos-browser`, la pestaña `Browser` de `wos-tui` y el proxy `/api/browse/raw` dentro de `wos-desktop`. Mantener el transporte HTTP, la verificación de certificados TLS y el filtrado HTML en una única biblioteca compartida en Rust garantiza políticas de seguridad idénticas independientemente de si el operador utiliza SSH o el escritorio web.

**Justificación de Pista (I+D — Investigación y Desarrollo):** Este artículo califica como Investigación y Desarrollo (**I+D**) porque diseña y evalúa empíricamente una tubería de saneamiento web en Rust de doble objetivo (TUI + iframe saneado), cuantificando la aceleración de descarga y análisis frente a una línea base estándar en Python y verificando invariantes deterministas de rechazo de esquemas.

Respondemos a tres preguntas de investigación:
- **RQ1 (Latencia de Descarga y Análisis):** ¿Qué tan rápido descarga y analiza `wos-browser` un portal web real de $121\,855$\,bytes en comparación con una línea base de Python `urllib`+`HTMLParser` durante $N=30$ ejecuciones?
- **RQ2 (Seguridad de Esquemas):** ¿Rechaza `validate_url` de forma determinista esquemas distintos de `http`/`https` (`javascript:`, `file://`, `data:`)?
- **RQ3 (Integración de Doble Objetivo):** ¿Cómo respalda `apply_brave_shields` el renderizado seguro en iframe dentro de **wos-desktop** manteniendo compacto el binario CLI?

---

## II. Trabajo Relacionado

Los navegadores en modo texto como `lynx` y `w3m` dependen de bases de código C heredadas y carecen de APIs estructuradas JSON/Rust para integrarse en TUI o proxies de escritorio web. Por el contrario, Chromium sin cabeza proporciona ejecución completa del DOM a costa de dependencias $>300$\,MB incompatibles con sistemas de archivos raíz estáticos `musl` de $75{,}40$\,MB. Stamm et al. [4] formalizaron políticas de restricción de contenido para mitigar la inyección de scripts, mientras que el RFC 7231 [5] define la semántica HTTP/1.1. **wos-browser** cierra esta brecha ofreciendo un único *crate* en Rust que compila limpiamente tanto en `musl` como en `glibc` (Tabla I, `tab:sota_browser`).

**Tabla I (`tab:sota_browser`): Comparación Frente a Líneas Base de Inspección Web**

| Motor | musl Estático | API Rust | Escudos | Huella |
| :--- | :---: | :---: | :---: | :---: |
| `lynx` / `w3m` (C) | Sí | No | No | $\approx 2$–$4$\,MB |
| Chromium sin cabeza | No | No | Parcial | $>300$\,MB |
| Python `HTMLParser` | No | No | Manual | $+30{,}69$\,MB |
| **wos-browser (Rust)** | **Sí** | **Sí** | **Sí** | **551,5\,KiB** |

---

## III. Arquitectura Propuesta

La Figura 1 (`fig:arch`) muestra las cinco primitivas públicas exportadas por `crates/wos-browser/src/lib.rs`, resumidas en la Tabla II (`tab:api`).

**Tabla II (`tab:api`): Primitivas Públicas de la API Rust en `crates/wos-browser`**

| Función | Consumidor | Rol Funcional / de Seguridad |
| :--- | :--- | :--- |
| `validate_url` | CLI, TUI, Desktop | Aplica solo `http`/`https` |
| `upgrade_https` | CLI, Desktop | Actualiza URLs en texto claro a HTTPS |
| `apply_brave_shields` | `wos-desktop` | Elimina scripts; devuelve `ShieldsReport` |
| `parse_html` | CLI, TUI | Extrae texto estructurado `WebPage` |
| `fetch_page` | CLI, TUI | Descarga TLS vía almacén CA del sistema |

![Figura 1: Tubería de doble objetivo de wos-browser que da servicio tanto a wos-tui como a wos-desktop.](figures/fig1_architecture.pdf)

*Figura 1 (`fig:arch`): Tubería de doble objetivo de `wos-browser` que da servicio tanto a `wos-tui` como a `wos-desktop`.*

### A. Guardia de Esquemas y Actualización a HTTPS

Cada URL pasa por `validate_url(raw)` antes de abrir cualquier socket:

$$\text{Valid}(u) \iff \text{scheme}(u) \in \{\texttt{http}, \texttt{https}\} \quad (1)$$

`upgrade_https(url)` promueve los destinos en texto claro `http://` cuando corresponde, devolviendo una bandera booleana de actualización.

**Listado 1: Guardia estricta de esquemas en `crates/wos-browser/src/lib.rs`.**

```rust
pub fn validate_url(raw: &str) -> Result<String, String> {
    let trimmed = raw.trim();
    if trimmed.starts_with("http://") || trimmed.starts_with("https://") {
        Ok(trimmed.to_string())
    } else {
        Err(format!("Disallowed URL scheme: {trimmed}"))
    }
}
```

**Listado 2: Actualización HTTPS Everywhere en `crates/wos-browser/src/lib.rs`.**

```rust
pub fn upgrade_https(url: &str) -> (String, bool) {
    if let Some(rest) = url.strip_prefix("http://") {
        let host = rest.split('/').next().unwrap_or("");
        if !host.starts_with("localhost") && !host.starts_with("127.0.0.1") {
            return (format!("https://{rest}"), true);
        }
    }
    (url.to_string(), false)
}
```

Nótese que `upgrade_https` preserva `localhost` y `127.0.0.1` en HTTP en texto claro para que los paneles locales de bucle local en contenedores sigan siendo accesibles sin certificados autofirmados, mientras actualiza automáticamente los orígenes remotos a TLS.

### B. Escudo de Contenidos Inspirado en Brave

Cuando `wos-desktop` actúa como proxy de páginas externas a través de `/api/browse/raw`, invoca `apply_brave_shields(html, base_url)`, que elimina los bloques `<script>` ejecutables, analiza los elementos DOM restantes (píxeles de seguimiento `<img>` y balizas `<iframe>`) frente a `TRACKER_PATTERNS`, inyecta una etiqueta `<base>` segura y devuelve un `ShieldsReport` junto con el HTML saneado para el renderizado en iframe (Figura 2, `fig:live`).

**Listado 3: Eliminación de scripts y rastreadores en `crates/wos-browser/src/lib.rs`.**

```rust
while let Some(s) = lower[pos..].find("<script") {
    let abs = pos + s;
    cleaned.push_str(&html[pos..abs]);
    blocked_scripts += 1;
    if let Some(e) = lower[abs..].find("</script>") {
        pos = abs + e + 9;
    } else { break; }
}
```

![Figura 2: wOS Browser en vivo renderizando https://wisrovi.dev dentro de wos-desktop (:8899).](figures/fig3_browser_live.pdf)

*Figura 2 (`fig:live`): **wOS Browser** en vivo renderizando `https://wisrovi.dev` dentro de **wos-desktop** (`:8899`).*

---

## IV. Configuración Experimental

Las mediciones se recopilaron en Linux `7.0.0-42-generic` (`x86_64`) con `rustc 1.88.0` en el commit `fb149d2` de **wOS**. Para eliminar la fluctuación de la red WAN, `evidencias/bench_paper_id2.py` sirvió el archivo real `docs/index.html` de $121\,855$\,bytes sobre HTTP de bucle local y ejecutó $N=30$ corridas del binario de lanzamiento `wos-browser` ($564\,784$\,bytes) frente a Python `3.13` `urllib.request` + `html.parser.HTMLParser`.

A diferencia de los micro-HTML sintéticos, `docs/index.html` es un portal estático de producción que contiene CSS en línea, diccionarios JSON bilingües, metadatos de galería anotados y 15 tarjetas de vídeo promocionales. Además de las corridas de latencia, probamos tres esquemas de URL no permitidos (`javascript:`, `file://`, `data:`) directamente contra el binario de lanzamiento y confirmamos la compilación limpia de `wos-browser` mediante `cargo test -p wos-browser`.

---

## V. Resultados y Discusión

### A. RQ1: Latencia de Descarga y Análisis

Como se muestra en la Tabla III (`tab:latency`) y la Figura 3 (`fig:latency`), `wos-browser` completa la descarga HTTP y el análisis HTML en $8{,}605$\,ms de mediana ($7{,}369$\,ms mín., $9{,}520$\,ms de media, $14{,}787$\,ms $p_{95}$, $20{,}113$\,ms $p_{99}$), frente a $111{,}506$\,ms de mediana ($102{,}670$\,ms mín., $115{,}955$\,ms de media, $142{,}673$\,ms $p_{95}$, $180{,}890$\,ms $p_{99}$) para la línea base en Python —una **aceleración mediana de $13{,}0\times$** con una desviación estándar $5{,}4\times$ menor ($2{,}725$\,ms frente a $14{,}667$\,ms). A lo largo de las $N=30$ ejecuciones, incluso el peor caso $p_{99}$ de `wos-browser` ($20{,}113$\,ms) sigue siendo $5{,}1\times$ más rápido que la invocación individual más rápida del analizador en Python ($102{,}670$\,ms).

**Tabla III (`tab:latency`): Latencia de Descarga y Análisis en el Portal wOS de $121\,855$\,Bytes ($N=30$, ms)**

| Motor | Mín | Media | Desv. | $p_{50}$ | $p_{95}$ | $p_{99}$ |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| **wos-browser (Rust)** | 7,369 | 9,520 | 2,725 | **8,605** | 14,787 | 20,113 |
| Python `urllib+HTMLParser` | 102,670 | 115,955 | 14,667 | 111,506 | 142,673 | 180,890 |

![Figura 3: Distribución de latencia comparando wos-browser frente a Python HTMLParser (N=30).](figures/fig2_latency.pdf)

*Figura 3 (`fig:latency`): Distribución de latencia comparando `wos-browser` frente a Python `HTMLParser` ($N=30$).*

### B. RQ2 y RQ3: Rechazo de Esquemas y Ablación Binaria

La Tabla IV (`tab:schemes`) confirma que los tres esquemas no permitidos (`javascript:alert(1)`, `file:///etc/passwd` y `data:text/html,hi`) terminan con código de salida `1` y `Disallowed URL scheme`. `cargo test -p wos-browser` compila limpiamente con $0$ fallos (nótese que el comportamiento a nivel de *crate* se ejercita funcionalmente mediante el entorno CLI en lugar de funciones internas `#[test]`).

**Ablación de Huella Binaria:** El ejecutable independiente `wos-browser` compila a $551{,}5$\,KiB ($564\,784$\,bytes) y se ejecuta dentro del sistema de archivos raíz **wOS Lite** de $75{,}40$\,MB sin `glibc` ni Python. Cuando se enlaza dentro de `wos-desktop` ($1\,933\,936$\,bytes), `wos-browser` proporciona `apply_brave_shields` en proceso sin añadir dependencias externas en tiempo de ejecución. Por el contrario, un descargador en Python `urllib`+`HTMLParser` requiere la pila completa de Python 3.15.3 y `glibc` ($+30{,}69$\,MB de sistema de archivos raíz comprimido) y se ejecuta $13{,}0\times$ más lento en el documento de $121\,855$\,bytes.

**Tabla IV (`tab:schemes`): Casos Límite de Rechazo Determinista de Esquemas**

| URL de Prueba | Salida | Error Determinista |
| :--- | :---: | :--- |
| `javascript:alert(1)` | 1 | `Disallowed URL scheme` |
| `file:///etc/passwd` | 1 | `Disallowed URL scheme` |
| `data:text/html,hi` | 1 | `Disallowed URL scheme` |

### C. Modos de Fallo y Amenazas a la Validez

**Modos de Fallo:** Las páginas que dependen de hidratación JavaScript en el lado del cliente pierden widgets dinámicos cuando `apply_brave_shields` elimina los scripts, intercambiando interactividad por seguridad frente a XSS dentro de `wos-desktop`. De manera similar, los hosts inalcanzables o las cadenas TLS malformadas devuelven errores deterministas en Rust sin provocar pánicos en `wos-tui` ni en `wos-desktop`. **Validez Interna:** Ambos motores se invocaron como procesos CLI nuevos sobre HTTP de bucle local, capturando el arranque real del proceso junto con el análisis. **Validez Externa:** Las pruebas de bucle local aíslan el coste de CPU y analizador frente a los saludos TLS de red WAN; la latencia HTTPS remota escala con el RTT de red. **Validez de Constructo:** El archivo `docs/index.html` de $121\,855$\,bytes es un portal estático de producción en lugar de un micro-HTML sintético.

---

## VI. Disponibilidad de Datos y Código

Todas las fuentes en Rust (`crates/wos-browser`), las pruebas unitarias y el entorno de reproducibilidad en un solo comando (`evidencias/run_all.sh`, `bench_paper_id2.py`, `bench_paper_id2.json`, `environment.json` y `generate_figures_id2.py`) están disponibles bajo la licencia MIT en https://github.com/wisrovi/wOS.

---

## VII. Impacto Social y Ética

Proporcionar inspección web segura en contenedores estáticos `musl` elimina la necesidad de instalar navegadores sin parches en nodos de producción en el borde. Al eliminar scripts de terceros y balizas de rastreo antes del renderizado en iframe, `wos-browser` reduce los riesgos de *cross-site scripting* y fuga de telemetría para los operadores que inspeccionan documentación externa desde escritorios de contenedor privilegiados.

---

## VIII. Conclusión y Trabajo Futuro

`wos-browser` ofrece un rendimiento de descarga y análisis de $8{,}605$\,ms ($13{,}0\times$ más rápido que Python `HTMLParser`, con una desviación estándar $5{,}4\times$ menor) en un binario Rust de $551{,}5$\,KiB con validación estricta de esquemas `http`/`https` y escudo de scripts. Compilar limpiamente tanto en `musl` estático (**wOS Lite**) como en `glibc` (**Python 3.15** y **Desktop**) permite que un único *crate* en Rust dé servicio a la inspección CLI, al renderizado en terminal `wos-tui` y a los iframes saneados de `wos-desktop` sin motores de navegador externos. El trabajo futuro evaluará la reanudación de sesiones TLS en puntos finales remotos y cuantificará la exhaustividad de detección de patrones de rastreo en corpus web en vivo.

---

## Agradecimientos

Este trabajo forma parte de la iniciativa de investigación del Sistema Operativo **wOS** Binary Universe dentro del ecosistema `wisrovi-suit`.

---

## Referencias

- [1] S. Klabnik and C. Nichols, *The Rust Programming Language*, 2nd ed. No Starch Press, 2023, ISBN 978-1718503106. (`klabnik2023rust`)
- [2] N. D. Matsakis and F. S. Klock II, "The Rust Language," *ACM SIGAda Ada Letters*, vol. 34, no. 3, pp. 103–104, 2014, doi: 10.1145/2692956.2663188. (`matsakis2014rust`)
- [3] R. Felker, "musl libc: A Lightweight, Fast, Simple, Free C Standard Library," *Linux Journal*, 2015. (`felker2015musl`)
- [4] S. Stamm, B. Sterne, and G. Markham, "Reining in the Web with Content Security Policy," in *Proceedings of the 19th International Conference on World Wide Web (WWW)*, 2010, pp. 921–930, doi: 10.1145/1772690.1772784. (`gross2012csp`)
- [5] R. T. Fielding and J. Reschke, "Hypertext Transfer Protocol (HTTP/1.1): Semantics and Content," IETF RFC 7231, 2014, doi: 10.17487/RFC7231. (`fielding2014http`)
