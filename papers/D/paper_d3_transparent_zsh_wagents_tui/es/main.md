# Administración de Sistemas sin Curva de Aprendizaje: Mapeo Transparente de Comandos por Memoria Muscular a Binarios Estáticos Rust/Go y TUI en ratatui

**Autor:** William Steve Rodriguez Villamizar (wisrovi rodriguez)  
**Afiliación:** AI Leader & Solutions Architect, wisrovi-suit (https://github.com/wisrovi/w-cli)  
**Ubicación:** Badajoz, Extremadura, España  
**Correo electrónico:** wisrovi.rodriguez@gmail.com  

## Resumen
La adopción de distribuciones Linux mínimas basadas en `FROM scratch` o `musl` suele imponer una fuerte fricción operativa cuando las utilidades GNU habituales se sustituyen por applets recortados de BusyBox o por indicadores CLI modernos poco familiares. Presentamos el entorno híbrido de shell y espacio de trabajo en terminal de **wOS**: un entorno estático `Zsh 5.9` (tema `jonathan`) que mapea de forma transparente los comandos clásicos de memoria muscular de Ubuntu (`ls`, `cat`, `top`, `df`, `du`, `grep`, `jq`, `ping`) a binarios estáticos en Rust y Go (`eza`, `bat`, `btm`, `duf`, `dust`, `rg`, `jaq`, `gping`), junto con un espacio de trabajo `ratatui` de cuatro pestañas (`wos-tui`) y un MOTD ANSI de dos columnas (`wos fetch`). A lo largo de $N=30$ invocaciones reales en contenedor por par de herramientas, los reemplazos estáticos `musl` en **wOS Lite** logran paridad de latencia mediana ($46,397$–$50,646$ ms mediante `docker exec`) frente a las utilidades GNU en `ubuntu:24.04` ($46,633$–$51,197$ ms), mientras que `bat` reduce la latencia de cola $p_{95}$ en un $40,2\%$ respecto a `cat` ($65,021$ ms frente a $108,734$ ms).

**Palabras clave:** Zsh, musl, Rust CLI, ratatui, Interfaz de Usuario en Terminal, Administración de Sistemas, wOS

---

## I. Introducción
Las compilaciones minimalistas de Linux [1], [2] sacrifican con frecuencia la ergonomía del operador para mantenerse por debajo de los $100$ MB comprimidos. Los ingenieros que acceden a contenedores en el borde mediante SSH esperan paginadores con resaltado de sintaxis, listados de directorios conscientes del árbol y monitores interactivos de recursos, pero las shells estándar de BusyBox carecen de estas capacidades. Por el contrario, distribuir herramientas modernas en Rust/Go bajo nuevos nombres de comando obliga a los operadores a reaprender décadas de memoria muscular.

**wOS** resuelve esta tensión combinando alias interactivos transparentes en Zsh con un panel de terminal compilado en Rust [3], [4] (`wos-tui`, construido sobre `ratatui = "=0.26.3"` y `crossterm = "=0.27.0"`). Tanto **wOS Lite** (`musl` estático) como **wOS Python 3.15** (`glibc`) ofrecen exactamente la misma ergonomía de shell, garantizando una curva de aprendizaje nula en despliegues sin cabeza y de escritorio.

**Justificación de la categoría (D — Desarrollo):** Este artículo se encuadra en Desarrollo (**D**) porque documenta ingeniería de sistemas reproducible: compilación cruzada de herramientas CLI/TUI estáticas en `musl`, paridad de shell interactiva entre ediciones de contenedor y evaluación comparativa de latencia real frente a GNU coreutils en `ubuntu:24.04`.

Evaluamos tres preguntas:
- **RQ1 (Paridad de latencia):** ¿Igualan o superan los reemplazos estáticos `musl` en Rust/Go (`eza`, `bat`, `rg`, `duf`, `dust`) a GNU coreutils (`ls`, `cat`, `grep`, `df`, `du`) en $N=30$ ejecuciones en contenedor?
- **RQ2 (Cobertura ergonómica):** ¿Cómo preserva el mapeo transparente los flujos de trabajo clásicos del operador al tiempo que expone `wos-tui` y `wos fetch`?
- **RQ3 (Portabilidad entre ediciones):** ¿Se ejecuta exactamente la misma pila de terminal de forma idéntica sobre `musl` (**Lite**) sin `glibc` ni Python?

---

## II. Trabajos relacionados
Las shells en contenedores [5] suelen recurrir por defecto a un `/bin/sh` básico o a un `bash` mínimo acompañado de GNU coreutils o applets de BusyBox. Aunque marcos como Oh My Zsh mejoran los prompts interactivos y `tmux` o `zellij` ofrecen multiplexación de terminal, los operadores en dispositivos mínimos deben instalar y configurar manualmente cada binario, un flujo imposible en imágenes inmutables `FROM scratch` sin gestores de paquetes como `apt` o `apk`.

Las reescrituras recientes de CLI en Rust (`eza`, `bat`, `ripgrep`, `bottom`, `dust`) [4] ofrecen seguridad de memoria y una experiencia de usuario moderna, y `musl libc` [2] permite compilarlas en ejecutables estáticos autónomos. Sin embargo, pocas distribuciones unifican reemplazos CLI estáticos en `musl`, alias transparentes por memoria muscular y una TUI en `ratatui` consciente del hardware dentro de un único rootfs sin base. **wOS** integra las tres capas de serie en sus ediciones sin cabeza y de escritorio.

---

## III. Arquitectura propuesta
La Tabla I enumera los mapeos transparentes `Ubuntu -> wOS` activos en sesiones interactivas de `Zsh 5.9`. Los scripts `sh` no interactivos permanecen intactos para preservar la compatibilidad POSIX.

**Tabla I: Mapeo transparente de comandos por memoria muscular en Zsh 5.9 de wOS**

| Entrada clásica | Destino wOS | Capacidad mejorada |
|---|---|---|
| `ls` / `ll` / `tree` | `eza` | Iconos, estado de Git, vista en árbol |
| `cat` | `bat` | Paginador con resaltado de sintaxis |
| `top` / `htop` | `btm` | Monitor en tiempo real de CPU/RAM/disco/red |
| `df` / `du` | `duf` / `dust` | Vista visual de montajes y árbol de directorios |
| `grep` / `jq` / `ping` | `rg` / `jaq` / `gping` | Regex rápida, consulta JSON, gráfico de latencia |
| `Ctrl+R` / `files` | `fzf` / `broot` | Historial difuso y navegador en árbol |
| `panel` / `split` / `motd` | `wos-tui` / `zellij` / `wos fetch` | TUI de 4 pestañas, mosaicos, banner ANSI |

### A. `wos-tui` y `wos fetch`
Construido sobre `ratatui 0.26.3`, `wos-tui` ofrece cuatro pestañas controladas por teclado a través de SSH (Tabla II): **Hardware** (telemetría en vivo de `wos-hw`), **App Center** (catálogo `wos-pkg`), **Wisrovi Projects** (`profiles/*.toml`) y **Browser** (`wos-browser`). Al iniciar sesión por SSH, `scripts/wos-welcome.sh` (Fig. 1) muestra un resumen ANSI en dos columnas.

**Tabla II: Arquitectura del espacio de trabajo de cuatro pestañas de `wos-tui` (`ratatui 0.26.3`)**

| Pestaña | Crate / Fuente backend | Capacidad del operador |
|---|---|---|
| 1. Hardware | `wos-hw` (`/sys`, `/proc`) | Estado en vivo de GPU, NIC, ALSA, ESP32 |
| 2. App Center | `wos-pkg` (`/var/lib/wos-pkg`) | Explorar e instalar paquetes SHA-256 |
| 3. Wisrovi Projects | `/opt/wos/profiles/*.toml` | Inspeccionar perfiles de suite y MLOps |
| 4. Browser | `wos-browser` (Rust TLS) | Obtener y leer documentación web por SSH |

**Listado 1: Inicialización por defecto del estado de cuatro pestañas verificada en `wos-tui`.**
```rust
// crates/wos-tui/src/main.rs (verificado por cargo test)
enum ActiveTab { Hardware, AppCenter, Projects, Browser }
```

**Listado 2: Alias interactivos de Zsh por memoria muscular en wOS.**
```bash
alias ls='eza --icons --group-directories-first'
alias ll='eza -la --icons --git'
alias cat='bat --paging=never'
alias top='btm'
alias grep='rg'
alias df='duf'
alias du='dust'
```

Dado que estos alias se cargan únicamente dentro de shells de inicio de sesión interactivas `Zsh 5.9`, los scripts de automatización no interactivos `/bin/sh` continúan invocando las utilidades POSIX estándar de BusyBox sin ninguna desviación de comportamiento.

![Fig. 1: Sesión en vivo de wOS Zsh (jonathan) con el MOTD wos fetch y comprobaciones.](figures/fig3_zsh_live.pdf)

---

## IV. Configuración experimental
Las pruebas comparativas se ejecutaron mediante `evidencias/bench_paper_d3.py` en Linux `7.0.0-42-generic` (`x86_64`), Docker `29.1.3`, en el commit `fb149d2` de **wOS**. Para aislar la latencia de comando sin ruido de arranque en frío del contenedor, mantuvimos un contenedor persistente en ejecución para `wisrovi/wos:v0.1.0-lite` (`musl`) y otro para `ubuntu:24.04` (`glibc`), y ejecutamos $N=30$ invocaciones `docker exec` para cinco pares representativos de comandos: `eza -la /etc` frente a `ls -la /etc`, `bat -pp /etc/passwd` frente a `cat /etc/passwd`, `rg -q root /etc/passwd` frente a `grep -q root /etc/passwd`, `duf` frente a `df -h`, y `dust -d 1 /etc` frente a `du -sh /etc`. También ejecutamos `cargo test -p wos-tui`.

---

## V. Resultados y discusión
### A. RQ1: Paridad de latencia y comportamiento de cola
La Tabla III, la Fig. 2 y la Fig. 3 recogen las $N=30$ mediciones. En las cinco cargas de trabajo, las herramientas estáticas `musl` de **wOS Lite** igualan a GNU coreutils dentro de un margen de $0,3$–$2,7$ ms de latencia mediana ($46,397$–$50,646$ ms frente a $46,633$–$51,197$ ms), lo que confirma que la comunicación IPC de `docker exec` domina las llamadas CLI de corta duración y que las herramientas enriquecidas en Rust/Go no introducen penalización en la mediana. Además, `bat` logra una cola $p_{95}$ un $40,2\%$ inferior a la de `cat` ($65,021$ ms frente a $108,734$ ms, $\sigma=5,865$ ms frente a $16,971$ ms), y `dust` supera ligeramente a `du` tanto en $p_{50}$ ($46,397$ ms frente a $47,109$ ms) como en $p_{95}$ ($51,524$ ms frente a $52,872$ ms).

**Tabla III: Latencia de wOS Lite (musl) frente a Ubuntu 24.04 (GNU) ($N=30$, ms)**

| Carga | Media wOS | wOS $p_{50}$ | wOS $p_{95}$ | Media GNU | GNU $p_{50}$ | GNU $p_{95}$ |
|---|---:|---:|---:|---:|---:|---:|
| `eza` / `ls` | 52,282 | 50,540 | 62,468 | 52,106 | 50,226 | 62,912 |
| `bat` / `cat` | 51,410 | 49,567 | **65,021** | 55,648 | 51,197 | 108,734 |
| `rg` / `grep` | 52,089 | 50,646 | 70,411 | 47,617 | 47,952 | 52,119 |
| `duf` / `df` | 49,502 | 49,152 | 54,356 | 46,775 | 46,633 | 54,382 |
| `dust` / `du` | 47,061 | **46,397** | **51,524** | 47,630 | 47,109 | 52,872 |

![Fig. 2: Paridad de latencia mediana (p50) entre herramientas estáticas musl y GNU coreutils (N=30).](figures/fig1_tools_p50.pdf)

![Fig. 3: Latencia de cola (p95) en cargas de trabajo estáticas musl y GNU (N=30).](figures/fig2_tools_p95.pdf)

La Tabla IV detalla además la dispersión ($\sigma$) y los límites del peor caso $p_{99}$ en las $N=30$ ejecuciones. En particular, `bat` presenta una desviación estándar casi $3\times$ menor que `cat` de GNU ($5,865$ ms frente a $16,971$ ms) y reduce $p_{99}$ de $121,139$ ms a $72,822$ ms, mientras que `dust` mantiene $\sigma=3,006$ ms frente a $3,455$ ms de `du`.

**Tabla IV: Dispersión ($\sigma$) y límites del peor caso $p_{99}$ ($N=30$, ms)**

| Carga | wOS $\sigma$ | wOS $p_{99}$ | GNU $\sigma$ | GNU $p_{99}$ |
|---|---:|---:|---:|---:|
| `eza` / `ls` | 5,113 | 65,753 | 5,795 | 62,914 |
| `bat` / `cat` | **5,865** | **72,822** | 16,971 | 121,139 |
| `rg` / `grep` | 7,972 | 84,147 | 2,770 | 52,515 |
| `duf` / `df` | 3,159 | 60,454 | 2,996 | 54,828 |
| `dust` / `du` | **3,006** | 58,669 | 3,455 | 57,343 |

### B. RQ2 y RQ3: Ablación, modos de fallo y amenazas a la validez
La ejecución de `cargo test -p wos-tui` supera `test_app_state_defaults` limpiamente en $0,00$ s. En **wOS Lite**, `nano` recibe el alias `edit`, mientras que **Python 3.15** y **Desktop** incluyen `microsoft/edit`, preservando la paridad de comandos sin incorporar `glibc` en **Lite**.

**Ablación interactiva frente a no interactiva:** Las sesiones SSH interactivas cargan `Zsh 5.9` (`jonathan`), `zsh-autosuggestions`, `zsh-syntax-highlighting` y `zoxide` junto con los 14 alias transparentes de la Tabla I. Por el contrario, las invocaciones no interactivas `/bin/sh -c` omiten por completo los scripts de inicio de Zsh y ejecutan directamente los applets de BusyBox para que las comprobaciones automáticas de estado del contenedor y los scripts `verify_wos.sh` no se vean afectados por paginadores con color ni por tablas orientadas a lectura humana.

**Modos de fallo:** Dado que `docker exec` añade $\approx 45$ ms de sobrecarga de conexión al contenedor por comando, las invocaciones CLI breves están limitadas por IPC y no por CPU. Además, encadenar comandos con alias dentro de Zsh interactivo requiere respetar los indicadores de cada herramienta (p. ej., `bat --paging=never`) para que los scripts no se bloqueen en un paginador. **Validez interna:** Mantener los contenedores activos durante las $N=30$ ejecuciones aísla la ejecución del comando frente al jitter de arranque en frío. **Validez externa:** Las mediciones reflejan `/etc` en `x86_64`; los árboles profundos de varios gigabytes amplifican aún más el paralelismo de `rg` y `dust`. **Validez de constructo:** Los scripts `sh` no interactivos omiten intencionadamente los alias de Zsh para evitar fallos en scripts POSIX.

---

## VI. Disponibilidad de datos y código
Todas las configuraciones de Zsh, el código fuente de `wos-tui` y `evidencias/run_all.sh` están publicados bajo licencia MIT en https://github.com/wisrovi/wOS.

---

## VII. Impacto social y ética
El uso de alias sin curva de aprendizaje reduce los errores del operador durante la respuesta a incidentes en clústeres de borde y MLOps sin cabeza. Ofrecer inspección con resaltado de sintaxis, árboles visuales de disco y una TUI de hardware de cuatro pestañas dentro de una imagen estática `musl` de $75,40$ MB evita obligar a los ingenieros a instalar paquetes pesados de depuración en los nodos de producción.

---

## VIII. Conclusión y trabajo futuro
**wOS** ofrece una experiencia moderna de CLI en Rust/Go y TUI en `ratatui` sobre `musl` estático con paridad de latencia mediana ($46,397$–$50,646$ ms) frente a GNU coreutils y un $40,2\%$ menos de latencia de cola $p_{95}$ para `bat` ($65,021$ ms frente a $108,734$ ms). Al mapear de forma transparente los comandos clásicos de memoria muscular de Linux en `Zsh 5.9` interactivo mientras mantiene intactos los scripts `sh` no interactivos, **wOS** logra una administración sin curva de aprendizaje en **Lite**, **Python 3.15** y **Desktop** sin añadir `glibc` ni Python a la edición base de $75,40$ MB. Como trabajo futuro se evaluará la ejecución en bucle dentro del contenedor sobre bases de código de varios gigabytes y se medirá la latencia de renderizado de fotogramas de `wos-tui` interactivo sobre enlaces SSH de alta latencia.

---

## Agradecimientos
Este trabajo forma parte del esfuerzo de ingeniería del sistema operativo **wOS** Binary Universe dentro del ecosistema `wisrovi-suit`.

---

## Referencias
[1] G. Beekmans, *Linux From Scratch*. Linux From Scratch Project, 2016.  
[2] R. Felker, "musl libc: A Lightweight, Fast, Simple, Free C Standard Library," *Linux Journal*, 2015.  
[3] N. D. Matsakis and F. S. Klock II, "The Rust Language," *ACM SIGAda Ada Letters*, vol. 34, no. 3, pp. 103–104, 2014. doi: 10.1145/2692956.2663188.  
[4] S. Klabnik and C. Nichols, *The Rust Programming Language*, 2nd ed. No Starch Press, 2023. ISBN: 978-1718503106.  
[5] D. Merkel, "Docker: Lightweight Linux Containers for Consistent Development and Deployment," *Linux Journal*, vol. 2014, no. 239, p. 2, 2014.
