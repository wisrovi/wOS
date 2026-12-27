---
name: wos-pkg-manager
description: Gestor de paquetes propio en Rust (crates/wos-pkg), catálogo integrado, verificación SHA-256 y persistencia en /var/lib/wos-pkg.
---

# Skill: wOS Package Manager (`wos-pkg`)

`crates/wos-pkg` implementa el gestor de paquetes nativo de **wOS**, compilable tanto en `glibc` como en `musl` estático (`wos-lite`).

## 1. Catálogo Integrado (`builtin_catalog`)
- Incluye aplicaciones del ecosistema y paquetes bajo demanda:
  - `wpokemon-kids`
  - `wagents-toolkit`
  - `brave-full`
  - `libreoffice-full`
  - Paquetes base y perfiles de la suite Wisrovi.

## 2. Seguridad e Integridad
- El tipo `PackageSpec` soporta `sha256: Option<String>`.
- Para paquetes tipo `"binary"`, verifica el digest `SHA-256` tras la descarga antes de instalarlo en `/opt/wos/apps` o `/usr/local/bin`.
- Estado persistido en `/var/lib/wos-pkg`.
