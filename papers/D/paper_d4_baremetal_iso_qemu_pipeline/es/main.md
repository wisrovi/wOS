# De RootFS From Scratch a Initramfs Bare-Metal en wOS: Tubería Reproducible de Empaquetado Contenedor-a-CPIO y Arranque

**Autor:** William Steve Rodriguez Villamizar (`wisrovi-suit`, Badajoz, Extremadura, España — `wisrovi.rodriguez@gmail.com`)

## Resumen

Conectar sistemas operativos contenerizados `FROM scratch` con el arranque sobre hardware real (*bare-metal*) o hipervisores exige extraer de forma determinista el sistema de archivos raíz OCI hacia un `initramfs` `newc` comprimido, junto con la configuración del gestor de arranque y del núcleo. Este artículo documenta la tubería de empaquetado *bare-metal* de `wOS` (`wOS/baremetal/`), compuesta por siete artefactos modulares (`build_iso.sh`, `grub.cfg`, `initramfs_init.sh`, `kernel.config`, `test_qemu.sh`, `wayland_session.sh` y `README.md`). La exportación en vivo del contenedor `wisrovi/wos:v0.1.0-lite` produce un archivo tar del rootfs de $174{,}08\,\text{MB}$ ($182\,533\,120\,\text{bytes}$) en $754{,}503\,\text{ms}$. A lo largo de $N=30$ ejecuciones reales de empaquetado `cpio -o -H newc | gzip` sobre la etapa central de 22 archivos binarios ($160{,}422\,\text{MB}$ sin comprimir), `gzip -1` comprime hasta $76{,}775\,\text{MB}$ (relación $2{,}09\times$) en una mediana de $2\,837{,}634\,\text{ms}$, mientras que `gzip -9` alcanza $70{,}672\,\text{MB}$ ($2{,}27\times$) en una mediana de $17\,996{,}474\,\text{ms}$ ($6{,}34\times$ más lento que `gzip -1` y $2{,}43\times$ más lento que `gzip -6` con $7\,392{,}372\,\text{ms}$ para solo un $0{,}45\%$ de reducción adicional). La ausencia en el anfitrión de los binarios `xorriso` y `qemu-system-x86_64` se documenta de forma transparente como etapas no ejecutadas.

**Palabras clave:** Linux Bare-Metal, Initramfs, CPIO, GRUB2, Docker Export, Empaquetado Reproducible, wOS.

## 1. Introducción

Los contenedores construidos con `FROM scratch` [merkel2014docker] se ejecutan directamente sobre el núcleo del anfitrión, mientras que los despliegues en hardware real o virtualizados [bellard2005qemu] requieren una imagen autoarrancable que combine un núcleo, un `initramfs` `cpio` comprimido [linux_initramfs] y un gestor de arranque como GNU GRUB2 [grub2_manual]. Mantener guiones de construcción separados para contenedores e imágenes *bare-metal* suele provocar deriva del rootfs, haciendo que los binarios, bibliotecas o configuraciones diverjan entre los contenedores de desarrollo y las imágenes arrancables.

En `wOS` [wos_repo_2026], `baremetal/build_iso.sh` reutiliza exactamente el mismo rootfs del contenedor exportando una imagen Docker de `wOS` hacia un archivo `initramfs` y vinculándolo con `initramfs_init.sh`, `kernel.config` y `grub.cfg`. Al tratar la imagen OCI como única fuente de verdad para los binarios de espacio de usuario, la tubería elimina el mantenimiento duplicado y preserva el empaquetado determinista.

Este artículo aporta tres contribuciones concretas:
1. Una auditoría estructural completa de los siete artefactos en `wOS/baremetal/` en el commit git `03489b3`, detallando la exportación del contenedor, la entrega temprana de PID 1 en espacio de usuario, el fragmento de configuración del núcleo, la cadena de respaldo Wayland y el guion de verificación QEMU.
2. Una evaluación empírica de `docker export` en vivo sobre `wisrovi/wos:v0.1.0-lite` y de $N=30$ ejecuciones repetidas de `cpio -o -H newc | gzip` en los niveles de compresión `-1`, `-6` y `-9`.
3. Una auditoría transparente de herramientas del anfitrión que separa las etapas de empaquetado ejecutadas de la generación de ISO (`xorriso=false`) y del arranque en hipervisor (`qemu-system-x86_64=false`) no ejecutados.

### 1.1 Justificación de la Línea: Desarrollo (D)

Este artículo pertenece estrictamente a la línea de **Desarrollo (D)** porque documenta y mide una tubería reproducible de empaquetado de sistemas (`docker export` $\rightarrow$ `cpio` $\rightarrow$ `gzip` $\rightarrow$ disposición GRUB2) empleando herramientas estándar de Linux, en lugar de proponer nuevos algoritmos de compresión o arquitecturas de hipervisores.

## 2. Trabajos Relacionados

Landley [linux_initramfs] documentó el formato `cpio` `newc` de `initramfs` en Linux, que el núcleo desempaqueta en una raíz `tmpfs`/`ramfs` respaldada por RAM antes de ejecutar `/init` como PID 1. A diferencia de las imágenes heredadas `initrd` sobre dispositivo de bloques, `initramfs` no exige ningún controlador de sistema de archivos en el núcleo para montar la raíz inicial, lo que resulta idóneo para entornos de usuario mínimos `FROM scratch`.

GNU GRUB2 [grub2_manual] proporciona generación de ISO híbrida UEFI/BIOS y multiboot mediante `grub-mkrescue`, que delega la masterización ISO-9660 El Torito a `xorriso`. Bellard [bellard2005qemu] introdujo QEMU para la traducción binaria dinámica y virtualización de hardware x86_64 acelerada por KVM, permitiendo la verificación de arranque por consola serie sin cabecera antes de grabar medios físicos.

## 3. Arquitectura de la Tubería Bare-Metal

La Tabla 1 (`tab:bm_files`) inventaría los siete archivos de `wOS/baremetal/` en el commit git `03489b3`, sumando $5\,273\,\text{bytes}$ en $147\,\text{líneas}$.

**Tabla 1 (`tab:bm_files`): Artefactos Auditados de la Tubería Bare-Metal en `wOS/baremetal/`.**

| Artefacto | Bytes | Líneas |
| :--- | ---: | ---: |
| `build_iso.sh` | 1 481 | 35 |
| `wayland_session.sh` | 793 | 18 |
| `test_qemu.sh` | 780 | 25 |
| `README.md` | 690 | 13 |
| `initramfs_init.sh` | 644 | 18 |
| `kernel.config` | 593 | 26 |
| `grub.cfg` | 292 | 12 |

### 3.1 Extracción Contenedor-a-Initramfs (`build_iso.sh`)

El Listado 1 (`lst:build_iso`) reproduce la lógica central de empaquetado de `build_iso.sh` ($1\,481\,\text{bytes}$, 35 líneas). El guion acepta una etiqueta de imagen opcional cuyo valor por defecto es `wisrovi/wos:0.1.0`, crea un espacio de trabajo limpio bajo `dist-iso/rootfs` y `dist-iso/iso/boot/grub`, e instancia un contenedor temporal mediante `docker create`. Al canalizar `docker export` directamente hacia `tar -xf -`, se extrae el sistema de archivos OCI aplanado sin ejecutar el demonio del contenedor, tras lo cual se elimina el contenedor temporal.

A continuación, `build_iso.sh` instala `baremetal/initramfs_init.sh` como `/init` ejecutable dentro del rootfs extraído, copia `baremetal/grub.cfg` en `iso/boot/grub/` y empaqueta todo el árbol mediante `cpio --null -ov --format=newc` delimitado por nulos hacia `gzip -9` para generar `initrd.img`. Finalmente, si `/boot/vmlinuz-$(uname -r)` existe en el anfitrión de compilación, copia el núcleo e invoca `grub-mkrescue` para emitir `wos-0.1.0-x86_64.iso`.

**Listado 1 (`lst:build_iso`): Tubería verificada contenedor-a-ISO en `build_iso.sh`.**

```bash
IMAGE_TAG="${1:-wisrovi/wos:0.1.0}"
OUT_DIR="$(pwd)/dist-iso"
ROOTFS_DIR="${OUT_DIR}/rootfs"
ISO_DIR="${OUT_DIR}/iso"
rm -rf "${OUT_DIR}"
mkdir -p "${ROOTFS_DIR}" "${ISO_DIR}/boot/grub"
CONTAINER_ID=$(docker create "${IMAGE_TAG}")
docker export "${CONTAINER_ID}" | tar -C "${ROOTFS_DIR}" -xf -
docker rm "${CONTAINER_ID}" >/dev/null
cp baremetal/initramfs_init.sh "${ROOTFS_DIR}/init"
chmod +x "${ROOTFS_DIR}/init"
cp baremetal/grub.cfg "${ISO_DIR}/boot/grub/grub.cfg"
(cd "${ROOTFS_DIR}" && find . -print0 | cpio --null -ov --format=newc | gzip -9 > "${ISO_DIR}/boot/initrd.img")
if [ -f "/boot/vmlinuz-$(uname -r)" ]; then
    cp "/boot/vmlinuz-$(uname -r)" "${ISO_DIR}/boot/vmlinuz"
    grub-mkrescue -o "${OUT_DIR}/wos-0.1.0-x86_64.iso" "${ISO_DIR}"
fi
```

### 3.2 Entrega Temprana de Arranque (`initramfs_init.sh`)

Una vez que el núcleo Linux descomprime el `initramfs`, ejecuta `/init` como PID 1. El Listado 2 (`lst:init`) muestra `initramfs_init.sh` ($644\,\text{bytes}$, 18 líneas). El guion monta los cuatro seudosistemas de archivos esenciales (`proc`, `sysfs`, `devtmpfs` y `devpts` tras crear `/dev/pts` y `/run/wos`). Si `udevd` está presente en el rootfs, inicia el demonio, dispara eventos de adición de dispositivos (`udevadm trigger --action=add`) y espera hasta $10\,\text{s}$ (`udevadm settle --timeout=10`) para que se pueblen los nodos de dispositivo. Después se reemplaza mediante `exec /usr/local/bin/wos-init serve`, transfiriendo la propiedad de PID 1 al supervisor en Rust `wos-init`.

**Listado 2 (`lst:init`): Entrega temprana de arranque verificada en `initramfs_init.sh`.**

```sh
#!/bin/sh
mount -t proc proc /proc
mount -t sysfs sysfs /sys
mount -t devtmpfs devtmpfs /dev
mkdir -p /dev/pts /run/wos
mount -t devpts devpts /dev/pts
if command -v udevd >/dev/null 2>&1; then
    udevd --daemon
    udevadm trigger --action=add
    udevadm settle --timeout=10
fi
exec /usr/local/bin/wos-init serve
```

### 3.3 Gestor de Arranque, Fragmento del Núcleo, Wayland y QEMU

El Listado 3 (`lst:grub`) reproduce `grub.cfg` ($292\,\text{bytes}$, 12 líneas), que configura un tiempo de espera de $3\,\text{s}$ y dos entradas de arranque (`quiet loglevel=3` y `loglevel=7` para descubrimiento detallado de controladores), pasando ambas `init=/init` e `initrd /boot/initrd.img` (mientras que la consola serie `ttyS0` se configura en tiempo de ejecución mediante `test_qemu.sh`).

**Listado 3 (`lst:grub`): Configuración verificada de arranque núcleo/initrd en `grub.cfg`.**

```text
set timeout=3
set default=0

menuentry "wOS 0.1.0 (Rust PID 1 + Python 3.15.3)" {
    linux /boot/vmlinuz quiet loglevel=3 init=/init
    initrd /boot/initrd.img
}

menuentry "wOS 0.1.0 (Verbose Driver Discovery)" {
    linux /boot/vmlinuz loglevel=7 init=/init
    initrd /boot/initrd.img
}
```

Los tres guiones restantes de configuración y ejecución completan la pila *bare-metal*:
- **`kernel.config`** ($593\,\text{bytes}$, 26 líneas): Define las opciones del núcleo Linux 6.12+ LTS requeridas por `wOS`, habilitando `DEVTMPFS`, `CGROUPS`, `NAMESPACES`, `SQUASHFS` con compresión XZ, `OVERLAY_FS`, `DRM` con emulación fbdev, `INPUT_EVDEV`, módulos USB HID/serie (`CP210X`, `CH341`, `FTDI_SIO`), audio ALSA/USB y almacenamiento NVMe (`CONFIG_NVME_CORE`, `CONFIG_BLK_DEV_NVME`).
- **`wayland_session.sh`** ($793\,\text{bytes}$, 18 líneas): Configura `XDG_RUNTIME_DIR=/run/user/0` con permisos `0700` e implementa una cadena gráfica de respaldo en tres niveles: `labwc` (lanzando `wos-desktop`, `alacritty -e zsh` y `chromium --kiosk` en `http://127.0.0.1:8899`), modo quiosco `cage`, o `/usr/local/bin/wos-init serve` sin cabecera exponiendo SSH (`:2222`) y Desktop (`:8899`).
- **`test_qemu.sh`** ($780\,\text{bytes}$, 25 líneas): Verifica tanto el artefacto ISO como el binario `qemu-system-x86_64` antes de invocar la emulación acelerada por KVM con $4\,096\,\text{MB}$ de RAM, 4 vCPU, `virtio-gpu-pci`, `virtio-net-pci` en modo usuario reenviando los puertos `8899` y `2222`, y `-serial stdio`.

## 4. Configuración Experimental y Herramientas del Anfitrión

Todas las mediciones se ejecutaron en Linux `7.0.0-42-generic` (`x86_64`, `glibc 2.39`), Docker `29.1.3` (compilación `29.1.3-0ubuntu3~24.04.2`), en el commit git `03489b3`. Las comprobaciones de herramientas del anfitrión confirmaron `grub-mkrescue=true`, `cpio=true` y `gzip=true`, mientras que `xorriso=false` y `qemu-system-x86_64=false`.

En consecuencia, ejecutamos y medimos el `docker export` real de `wisrovi/wos:v0.1.0-lite` y $N=30$ ejecuciones secuenciales de empaquetado `cpio -o -H newc | gzip` en los niveles `-1`, `-6` y `-9` sobre la etapa central de 22 archivos binarios (`usr/local/bin` más `initramfs_init.sh`, con un total de $168\,214\,324\,\text{bytes}$ o $160{,}422\,\text{MB}$), sin fabricar tiempos de masterización ISO ni de arranque QEMU.

## 5. Resultados Empíricos

### 5.1 Reducción de Tamaño Contenedor-a-Initramfs

Exportar `wisrovi/wos:v0.1.0-lite` produce un archivo tar de $174{,}08\,\text{MB}$ ($182\,533\,120\,\text{bytes}$) en $754{,}503\,\text{ms}$. Aislar la etapa central de 22 archivos ($160{,}422\,\text{MB}$) y comprimir con `cpio`/`gzip` reduce la carga útil a $76{,}775\,\text{MB}$ ($80\,504\,040\,\text{bytes}$) con `gzip -1`, $70{,}991\,\text{MB}$ ($74\,439\,216\,\text{bytes}$) con `gzip -6` y $70{,}672\,\text{MB}$ ($74\,104\,858\,\text{bytes}$) con `gzip -9`, como se muestra en la Fig. 1 (`fig:funnel`).

![Reducción de tamaño de artefacto desde el tar de docker export hasta los archivos initramfs.cpio.gz comprimidos.](figures/fig1_size_funnel.pdf)

### 5.2 Latencia de Compresión frente a Relación ($N=30$)

La Tabla 2 (`tab:cpio`), la Tabla 3 (`tab:cpio_tails`), la Fig. 2 (`fig:cpio_lat`) y la Fig. 3 (`fig:pareto`) cuantifican el compromiso entre velocidad y tamaño en $N=30$ ejecuciones. Mientras que `gzip -6` ($7\,392{,}372\,\text{ms}$ p50) ahorra $5{,}784\,\text{MB}$ respecto a `gzip -1` ($2\,837{,}634\,\text{ms}$ p50), `gzip -9` ($17\,996{,}474\,\text{ms}$ p50) es $2{,}43\times$ más lento que `gzip -6` para solo $0{,}319\,\text{MB}$ ($0{,}45\%$) de reducción adicional.

**Tabla 2 (`tab:cpio`): Tamaño y Latencia Central de Empaquetado `cpio+gzip` ($N=30$, ms).**

| Nivel | Tam. (MB) | Relación | Mín. | Media | Desv. |
| :--- | ---: | ---: | ---: | ---: | ---: |
| `gzip -1` | 76,775 | 2,09× | 2 789,310 | 2 841,383 | 36,650 |
| `gzip -6` | 70,991 | 2,26× | 7 093,809 | 7 416,084 | 170,880 |
| `gzip -9` | 70,672 | 2,27× | 17 489,850 | 18 188,240 | 556,346 |

**Tabla 3 (`tab:cpio_tails`): Percentiles de Cola de Empaquetado `cpio+gzip` ($N=30$, ms).**

| Nivel | p50 | p95 | p99 | Máx. |
| :--- | ---: | ---: | ---: | ---: |
| `gzip -1` | 2 837,634 | 2 898,911 | 2 966,556 | 2 966,556 |
| `gzip -6` | 7 392,372 | 7 732,364 | 7 794,004 | 7 794,004 |
| `gzip -9` | 17 996,474 | 19 126,108 | 19 272,583 | 19 272,583 |

![Latencia de empaquetado cpio+gzip del initramfs (p50, p95, p99) según nivel de compresión (N=30).](figures/fig2_cpio_latency.pdf)

![Relación de compresión frente a tiempo mediano de empaquetado en gzip -1, -6 y -9.](figures/fig3_pareto_ratio.pdf)

## 6. Discusión y Amenazas a la Validez

Para compilaciones rápidas de CI *bare-metal*, `gzip -1` ($2{,}84\,\text{s}$, $2{,}09\times$) maximiza la velocidad de iteración con varianza mínima ($\text{desv.}=36{,}650\,\text{ms}$), mientras que `gzip -6` ($7{,}39\,\text{s}$, $2{,}26\times$) captura el $94{,}8\%$ del ahorro de bytes de `gzip -9` en menos de la mitad de tiempo. Cabe destacar que `build_iso.sh` fija actualmente `gzip -9`; parametrizar el nivel de compresión mediante una variable de entorno permitiría seleccionar `-1` en iteración local y `-6` para artefactos de publicación.

**Validez Interna:** Las 30 iteraciones se ejecutaron secuencialmente sobre la misma caché de páginas del anfitrión, manteniendo caliente la E/S entre ejecuciones. **Validez Externa:** Debido a la ausencia de `xorriso` y `qemu-system-x86_64` en el anfitrión, la creación final de la imagen ISO y la ejecución del arranque en QEMU permanecen sin verificar en esta máquina. **Validez de Constructo:** Las mediciones se centraron en la etapa central de 22 archivos binarios ($160{,}422\,\text{MB}$) en lugar de los activos completos de escritorio en `/usr/lib`.

## 7. Conclusión

Este artículo documentó y midió la tubería de empaquetado contenedor-a-initramfs de `wOS`. Las mediciones en vivo confirman $754{,}503\,\text{ms}$ de exportación del contenedor y un claro punto óptimo en `gzip -6` ($70{,}991\,\text{MB}$, compresión $2{,}26\times$ en $7\,392{,}372\,\text{ms}$ de mediana), informando con transparencia las etapas no ejecutadas de ISO y QEMU.

## Referencias

- `[wos_repo_2026]` William Steve Rodriguez Villamizar, *wOS: Zero-Base Polyglot Container and Bare-Metal Operating System*, https://github.com/wisrovi/wOS, 2026.
- `[merkel2014docker]` Dirk Merkel, "Docker: Lightweight Linux Containers for Consistent Development and Deployment," *Linux Journal*, vol. 2014, no. 239, 2014.
- `[grub2_manual]` GNU Project, *GNU GRUB Manual 2.12*, https://www.gnu.org/software/grub/manual/grub/, 2024.
- `[linux_initramfs]` Rob Landley, *ramfs, rootfs and initramfs*, Linux Kernel Documentation, 2024.
- `[bellard2005qemu]` Fabrice Bellard, "QEMU, a Fast and Portable Dynamic Translator," in *Proceedings of the USENIX Annual Technical Conference (ATC), FREENIX Track*, pp. 41–46, 2005.
