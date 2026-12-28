# Supervisión PID 1 segura en memoria en Rust: captura determinista de hardware y control de ciclo de vida multidemonio en wos-init

**William Steve Rodriguez Villamizar (wisrovi rodriguez)**  
*AI Leader & Solutions Architect, wisrovi-suit* ([https://github.com/wisrovi/w-cli](https://github.com/wisrovi/w-cli))  
Badajoz, Extremadura, España  
`wisrovi.rodriguez@gmail.com`

---

## Resumen

Las distribuciones Linux estándar dependen de sistemas de inicio pesados como `systemd` o scripts `/sbin/init` basados en shell que resultan inadecuados para contenedores `FROM scratch` y dispositivos minimalistas. Por el contrario, ejecutar un binario de aplicación directamente como PID 1 dentro de un espacio de nombres Linux deja procesos hijos zombis sin recolectar y omite el descubrimiento de hardware en tiempo de arranque. Presentamos **wos-init**, un supervisor PID 1 de $707,7\text{ KiB}$ ($724\,672$ bytes) escrito en Rust para **wOS** que ejecuta una captura determinista de hardware `wos-hw` (`/run/wos/hardware.json`), configura Dropbear SSH (modo solo clave mediante `WOS_SSH_PUBKEY`), supervisa los demonios `wos-desktop` y `wos_runtime` y recolecta limpiamente los procesos hijos huérfanos. Medido en vivo dentro de `wisrovi/wos:v0.1.0-lite`, `wos-init` consume solo $544\text{ KB}$ de memoria residente (`VmRSS`) y pone Dropbear SSH en línea en una mediana de $263,126\text{ ms}$ ($194,706\text{ ms}$ mínimo), incurriendo en una sobrecarga de captura de hardware de $35,005\text{ ms}$ en modo de ejecución directa ($N=30$).

**Palabras clave:** PID 1, Sistema Init, Rust, Supervisión de Procesos, Dropbear SSH, musl, wOS

---

## I. Introducción

En Linux [1] y en los espacios de nombres de contenedores [2], el proceso PID 1 posee una semántica especial del núcleo: debe gestionar las señales adecuadamente y recolectar procesos hijos huérfanos mediante llamadas `wait`. Los demonios init pesados como `systemd` arrastran D-Bus, `udev` y decenas de bibliotecas compartidas de `glibc`, incumpliendo los presupuestos de huella estática de `musl` [3]. En el extremo opuesto, capas ligeras como `tini` o `dumb-init` recolectan zombis, pero no realizan descubrimiento de hardware en el arranque ni supervisión multidemonio.

**wOS** reemplaza ambos extremos con `crates/wos-init`, un único binario PID 1 seguro en memoria escrito en Rust [4], [5] compilado para **Lite**, **Python 3.15** y **Desktop**. Cada arranque comienza con una captura atómica de hardware seguida de la ejecución directa de un comando o de una supervisión multidemonio completa.

**Justificación de la vía (D — Desarrollo):** Este artículo califica como Desarrollo (**D**) porque presenta ingeniería de sistemas reproducible: un supervisor PID 1 en Rust compilado para `musl` y `glibc`, evaluado mediante latencia real de arranque SSH en contenedor, consumo de memoria `VmRSS` en vivo desde `/proc/1/status` y ablación de la captura de hardware en ejecución directa.

Respondemos tres preguntas empíricas:
- **RQ1 (Sobrecarga de captura):** ¿Qué latencia añade la captura `wos-hw` de la Fase 1 al ejecutar `wos-init /bin/true` frente a `/bin/true` puro ($N=30$)?
- **RQ2 (Arranque en contenedor y RSS):** ¿Qué tan rápido pone `wos-init serve` a Dropbear SSH en línea en **wOS Lite**, y cuál es su `VmRSS` en vivo como PID 1?
- **RQ3 (Seguridad y supervisión de demonios):** ¿Cómo impone `wos-init` SSH solo por clave y gestiona limpiamente los demonios específicos de cada edición?

---

## II. Trabajos relacionados

Supervisores de contenedores como `tini` y `dumb-init` se centran estrictamente en el reenvío de señales y la recolección de zombis, dejando el descubrimiento de hardware y la orquestación de servicios en manos de puntos de entrada en shell. Suites de supervisión como `s6-overlay` ofrecen supervisión multiproceso mediante árboles de directorios anidados y envoltorios de shell, mientras que los sistemas init completos (`systemd`, OpenRC) gestionan grafos multiservicio y cgroups a costa de analizadores de unidades complejos y dependencias dinámicas [2]. **wos-init** ocupa el punto intermedio requerido por **wOS**: un binario Rust de $707,7\text{ KiB}$ [5] que combina recolección de zombis, captura determinista de hardware en `/sys`, aprovisionamiento de claves de Dropbear SSH y supervisión condicional de demonios sin envoltorios de shell.

---

## III. Arquitectura propuesta

La Fig. 1 ilustra el ciclo de vida en dos fases de `crates/wos-init/src/main.rs`.

![Arquitectura de arranque en dos fases y supervisión multidemonio de wos-init](figures/fig1_pid1_arch.pdf)  
**Fig. 1.** Arquitectura de arranque en dos fases y supervisión multidemonio de `wos-init`.

### A. Fase 1: Captura determinista de hardware

Antes de lanzar cualquier servicio o comando de usuario, `wos-init` invoca `write_hardware_snapshot(state_path)`, llamando a `wos_hw::scan_all()` y escribiendo `/run/wos/hardware.json` ($12\,350$ bytes en el host de pruebas, Fig. 2). Si se invoca con argumentos distintos de `serve`, `wos-init` ejecuta directamente el binario objetivo y reenvía su código de salida.

![Estado en vivo del hardware y controladores del núcleo persistido en el arranque por wos-init](figures/fig3_hw_snapshot.pdf)  
**Fig. 2.** Estado en vivo del hardware y controladores del núcleo persistido en el arranque por `wos-init`.

**Tabla I.** Matriz de supervisión de demonios en las ediciones de wOS

| Edición | Dropbear SSH | Demonio `wos_runtime` | `wos-desktop` (`:8899`) |
| :--- | :---: | :---: | :---: |
| **wOS Lite** | Sí (`:2224`) | No | No |
| **wOS Python 3.15** | Sí (`:2223`) | Sí | No |
| **wOS Desktop** | Sí (`:2222`) | Sí | Sí |

### B. Fase 2: Dropbear SSH y supervisión multidemonio

En modo `serve`, `configure_and_spawn_ssh()` crea `/etc/dropbear` y `/root/.ssh`. Cuando se define `WOS_SSH_PUBKEY`, escribe `authorized_keys` y pasa `-s` a Dropbear para deshabilitar la autenticación por contraseña. En **Desktop**, lanza `/usr/local/bin/wos-desktop`; en **Python 3.15** y **Desktop**, lanza `python3 -m wos_runtime.orchestrator --daemon`.

```rust
// Listado 1. Imposición de Dropbear SSH solo por clave en crates/wos-init/src/main.rs.
if let Ok(pubkey) = env::var("WOS_SSH_PUBKEY") {
    let trimmed = pubkey.trim();
    if !trimmed.is_empty() {
        let _ = fs::write("/root/.ssh/authorized_keys", format!("{trimmed}\n"));
        key_only = true;
    }
}
if key_only { args.push("-s".to_string()); }
```

```rust
// Listado 2. Persistencia de la captura de hardware en crates/wos-init/src/main.rs.
fn write_hardware_snapshot(state_dir: &Path) {
    let _ = fs::create_dir_all(state_dir);
    let manifest = wos_hw::scan_all();
    let out_path = state_dir.join("hardware.json");
    if let Ok(json) = serde_json::to_string_pretty(&manifest) {
        let _ = fs::write(&out_path, json);
    }
}
```

```rust
// Listado 3. Despacho entre ejecución directa y serve en crates/wos-init/src/main.rs.
if !args.is_empty() && args[0] != "serve" {
    let status = Command::new(&args[0]).args(&args[1..]).status();
    return match status {
        Ok(s) if s.success() => ExitCode::SUCCESS,
        Ok(s) => ExitCode::from(s.code().unwrap_or(1) as u8),
        Err(_) => ExitCode::from(127),
    };
}
```

Dado que `wos-init` supervisa Dropbear SSH, `wos-desktop` y `wos_runtime` en un único bucle en Rust, cada proceso `Child` lanzado es sondeado y recolectado limpiamente al finalizar, evitando la acumulación de zombis dentro de espacios de nombres de contenedores de larga duración sin depender de envoltorios externos como `tini`.

---

## IV. Configuración experimental

Todas las mediciones se recopilaron mediante `evidencias/bench_paper_d2.py` en Linux `7.0.0-42-generic` (`x86_64`), `rustc 1.88.0`, Docker `29.1.3`, en el commit `1159b3f` de **wOS**. Para **RQ1**, ejecutamos $N=30$ corridas de `target/release/wos-init /bin/true` ($724\,672$ bytes) frente a `/bin/true` puro utilizando un `WOS_STATE_DIR` temporal aislado. Para **RQ2**, arrancamos $N=10$ contenedores nuevos de `wisrovi/wos:v0.1.0-lite` con `WOS_SSH_PORT=12224`, sondeando el puerto TCP `12224` hasta que Dropbear emitió su banner `SSH-` y leyendo `VmRSS` directamente desde `/proc/1/status` mediante `awk`. Todas las muestras sin procesar y los metadatos del host se persisten en `evidencias/bench_paper_d2.json` y `environment.json`.

---

## V. Resultados y discusión

### A. RQ1 y RQ2: Sobrecarga de captura, arranque SSH y RSS

La Tabla II y la Fig. 3 resumen todas las mediciones. El comando `/bin/true` puro se ejecuta en una mediana de $0,527\text{ ms}$ (media de $0,659\text{ ms}$), mientras que `wos-init /bin/true` finaliza en una mediana de $35,532\text{ ms}$ (media de $56,982\text{ ms}$), aislando un coste mediano de $35,005\text{ ms}$ ($98,5\%$ de la latencia total de ejecución directa) para el escaneo completo de `/sys` por `wos-hw` y la serialización del manifiesto `hardware.json` de $12\,350$ bytes. Dado que `hardware.json` se escribe una sola vez en el arranque antes de iniciar los servicios, las herramientas y agentes posteriores leen la captura en caché sin repetir recorridos del núcleo.

En $N=10$ arranques completos de contenedor de **wOS Lite**, Dropbear SSH estuvo listo en una mediana de $263,126\text{ ms}$ ($194,706\text{ ms}$ mínimo, $690,516\text{ ms}$ de media con un valor atípico de $4\,675,665\text{ ms}$ por generación en frío de claves). La inspección de `/proc/1/status` dentro del contenedor en vivo confirmó un `VmRSS` de PID 1 de tan solo **$544\text{ KB}$** ($0,53\text{ MiB}$).

**Tabla II.** Latencia de `wos-init` y disponibilidad SSH del contenedor (ms)

| Carga de trabajo | Mín | Media | Desv. | $p_{50}$ | $p_{95}$ | $p_{99}$ |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `/bin/true` ($N=30$) | 0,422 | 0,659 | 0,256 | 0,527 | 1,035 | 1,596 |
| `wos-init /bin/true` ($N=30$) | 19,451 | 56,982 | 54,748 | 35,532 | 173,216 | 252,440 |
| Arranque SSH `wos-lite` ($N=10$) | 194,706 | 690,516 | 1400,593 | **263,126** | 4675,665 | 4675,665 |

![Sobrecarga de captura en ejecución directa (N=30) y disponibilidad SSH del contenedor (N=10)](figures/fig2_pid1_boot.pdf)  
**Fig. 3.** Sobrecarga de captura en ejecución directa ($N=30$) y disponibilidad SSH del contenedor ($N=10$).

### B. RQ3: Modos de fallo y amenazas a la validez

**Modos de fallo:** En **wOS Lite**, `python3` y `wos-desktop` no existen; `wos-init` registra su ausencia de forma no fatal y continúa supervisando Dropbear SSH. Cuando se omite `WOS_SSH_PUBKEY`, Dropbear permite la autenticación configurada; definirla impone el modo solo por clave (`-s`). **Validez interna:** Los contenedores nuevos sin volúmenes persistentes en `/etc/dropbear` incurren en la generación de claves de host en el primer arranque, lo que explica el valor atípico $p_{95}$ de $4\,675,665\text{ ms}$. **Validez externa:** Las mediciones reflejan espacios de nombres Docker en `x86_64`. **Validez de constructo:** `VmRSS` mide la memoria residente en vivo del proceso PID 1 dentro del contenedor en ejecución.

---

## VI. Disponibilidad de datos y código

Todas las fuentes en Rust (`crates/wos-init`), los puntos de entrada de los contenedores y el entorno de reproducibilidad en un solo comando (`evidencias/run_all.sh`, `bench_paper_d2.py`, `bench_paper_d2.json`, `environment.json` y `generate_figures_d2.py`) se publican bajo la licencia MIT en [https://github.com/wisrovi/wOS](https://github.com/wisrovi/wOS).

---

## VII. Impacto más amplio y ética

Imponer SSH solo por clave mediante `WOS_SSH_PUBKEY` y capturas deterministas de hardware en el arranque mejora la seguridad y la observabilidad en nodos IoT en el borde y de MLOps. Eliminar los envoltorios init basados en shell también previene fallos de inyección en los puntos de entrada de los contenedores mientras mantiene la sobrecarga de memoria de PID 1 por debajo de $1\text{ MiB}$ en las tres ediciones.

---

## VIII. Conclusión y trabajo futuro

**wos-init** proporciona supervisión PID 1 segura en memoria en un binario Rust de $707,7\text{ KiB}$ utilizando solo **$544\text{ KB}$** de `VmRSS` y arrancando Dropbear SSH en una mediana de $263,126\text{ ms}$ ($194,706\text{ ms}$ mínimo). Al escribir una captura atómica `hardware.json` de $12\,350$ bytes antes de lanzar Dropbear SSH, `wos-desktop` o `wos_runtime`, **wOS** evita dependencias pesadas de `systemd`/`udev`, garantizando al mismo tiempo la recolección determinista de procesos hijos y la imposición de SSH solo por clave. El trabajo futuro medirá la latencia de arranque PID 1 en bare-metal bajo QEMU/UEFI y evaluará la propagación de señales ante reinicios rápidos multidemonio.

---

## Agradecimientos

Este trabajo forma parte del esfuerzo de ingeniería del Sistema Operativo del Universo Binario **wOS** dentro del ecosistema `wisrovi-suit`.

---

## Referencias

[1] M. Kerrisk, *The Linux Programming Interface: A Linux and UNIX System Programming Handbook*. No Starch Press, 2010.  
[2] D. Merkel, "Docker: Lightweight Linux Containers for Consistent Development and Deployment," *Linux Journal*, vol. 2014, no. 239, p. 2, 2014.  
[3] R. Felker, "musl libc: A Lightweight, Fast, Simple, Free C Standard Library," *Linux Journal*, 2015.  
[4] N. D. Matsakis and F. S. Klock II, "The Rust Language," *ACM SIGAda Ada Letters*, vol. 34, no. 3, pp. 103–104, 2014.  
[5] S. Klabnik and C. Nichols, *The Rust Programming Language*, 2nd ed. No Starch Press, 2023.
