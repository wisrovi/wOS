---
name: wos-marketing-master
description: Plan maestro, calendario bilingüe, fechas de publicación, rotación semanal, gobernanza anti-spam y protocolo CSV para las 6 plataformas de marketing de wOS y la Suite Wisrovi.
---

# Skill: wOS & Wisrovi Suite — Master Marketing Engine

Orquestación profesional de campañas técnicas bilingües (**EN / ES**) para **wOS** y el ecosistema **Suite Wisrovi** en las **6 plataformas oficiales**: **LinkedIn, Medium, Dev.to, Reddit, X (Twitter) e Indie Hackers**.

---

## 1. Regla de Oro (Zero Alucinaciones) & Identidad Canónica
- **Cero invenciones:** Todo snippet, benchmark, flag de CLI, métrica o arquitectura debe estar 100% verificado contra el código fuente, `README.md`, `examples/` y `tests/` del repositorio correspondiente.
- **Autoría Canónica:**
  - **Autor:** William Steve Rodriguez Villamizar (Wisrovi)
  - **Email:** `wisrovi.rodriguez@gmail.com`
  - **Portal:** `https://wisrovi.dev`
  - **ORCID:** `0009-0005-0710-1861`
  - **GitHub:** `https://github.com/wisrovi`
  - **PyPI:** `https://pypi.org/user/wisrovi/`

---

## 2. Calendario Canónico, Fechas y Ventanas Horarias (CET)

### Ventanas Horarias Diarias (Separación de 7 horas)
| Slot | Hora Exacta | Idioma | Audiencia Objetivo |
| :--- | :---: | :---: | :--- |
| **Matutino** | `09:30 AM CET` | **Inglés (`EN`)** | Europa, UK, USA East Coast, Asia |
| **Vespertino** | `16:30 PM CET` | **Español (`ES`)** | España, Colombia, México, Chile, Argentina |

### Rotación Semanal por Día (Ciclos de Campaña de 20 Días)
1. **Lunes:** `wpipe` & `wpipe-steps` (Orquestación DAG & Catálogo de Pasos) / `wOS` Core
2. **Martes:** `wredis` (Caché Distribuido, Locks Atómicos & Rate Limiter)
3. **Miércoles:** `wkafka` (Streaming Reactivo & Decoradores)
4. **Jueves:** `wsqlite` (Persistencia ACID, WAL Multihilo & Pydantic v2 ORM)
5. **Viernes:** `wauth` & `wmessenger` (Bóveda Criptográfica & Mensajería)
6. **Sábado:** `wFabricSecurity` (Seguridad Zero Trust para Hyperledger Fabric)
7. **Domingo:** `wclickhouse` (Ingestión Analítica Masiva OLAP Columnar)

### Automatización Diaria (Cron `01:00 AM CET`)
- Expresión cron: `0 1 * * *`
- **01:00 AM CET:** Activación de borradores en **Dev.to** (`published: true`) correspondientes al `Dia_Campana` en curso, publicación controlada de **1 post/día en Reddit**, y reabastecimiento de la cola rodante de **LinkedIn**.

---

## 3. Gobernanza Anti-Spam y Cooldowns Estrictos
- **Cooldown obligatorio:** `600 segundos` (10 minutos) entre cada operación de publicación, programación o guardado de borrador en navegador/API, con jitter aleatorio de `±15s`.
- **LinkedIn:** Cola rodante máxima de **25 publicaciones programadas** (ventana de las próximas 2 semanas). Al liberarse un slot, se agenda el siguiente `PENDING`.
- **Reddit:** Estricto límite de **1 post principal cada 24 horas** (`u/wisrovirodriguez`). Nunca disparar ráfagas simultáneas.
- **Dev.to:** Cargar futuros artículos en estado `Draft` (`published: false`) y activar únicamente en su fecha programada.

---

## 4. Estructura Estándar de Carpetas en Disco
```text
marketing/ (o posters/)
├── build_<repo>_marketing.py
├── README.md
├── LinkedIn/<NN>_<Slug>/
│   ├── title.txt / title_es.txt
│   ├── <NN>_LI_<REPO>_<Slug>_en.md
│   ├── <NN>_LI_<REPO>_<Slug>_es.md
│   ├── companion_en.pdf   # A6, 7 páginas, Chrome Headless
│   └── companion_es.pdf   # A6, 7 páginas, Chrome Headless
├── Medium/<NN>_<Slug>/
├── Dev.to/<NN>_<Slug>/
├── Indie_Hackers/<NN>_<Slug>/
├── Reddit/<NN>_<Slug>/
└── X/<NN>_<Slug>/
```

---

## 5. Máquina de Estados en `marketing_master_tracking.csv`
Columnas obligatorias: `ID,Dia_Campana,Dia_Semana,Repo,Plataforma,Idioma,Horario_Sugerido,Estado,Fecha_Programada,URL_Publicacion,Ruta_Fuente,PDF_Adjunto,Notas`.

1. Filtrar registros con `Estado == 'PENDING'` ordenados por `Dia_Campana ASC`, `Horario_Sugerido ASC`.
2. Verificar existencia física de `Ruta_Fuente` y `PDF_Adjunto` (si aplica).
3. Ejecutar subida según la skill específica de la plataforma (`wos-marketing-linkedin`, `wos-marketing-medium-devto`, `wos-marketing-community-social`).
4. Transicionar `Estado`: `PENDING` → `DRAFT_SAVED` / `SCHEDULED` → `PUBLISHED`.
5. Registrar `Fecha_Programada` (`YYYY-MM-DD`), `URL_Publicacion` y timestamp en `Notas`.
