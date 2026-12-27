# 🗞️ Periodista_IA

> **Un periodista investigador de IA que trabaja 24/7: busca en fuentes públicas, archiva pruebas documentales con cadena de custodia verificable, las cruza y entrega a un editor humano pistas bien documentadas — nunca veredictos.**

[![Licencia: MIT](https://img.shields.io/badge/Licencia-MIT-blue.svg)](LICENSE)
[![Estado: Diseño / Pre-alpha](https://img.shields.io/badge/Estado-Dise%C3%B1o%20·%20Pre--alpha-yellow)](#-estado-real)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-green)](#)
[![English](https://img.shields.io/badge/lang-English-blue.svg)](README.md)

---

## ⚠️ Estado real

El proyecto está en **fase de diseño**. Nada por debajo de la primera fila existe todavía como código funcional.

| Área | Estado real |
|---|---|
| Visión, metodología, ética | ✅ Escritas ([`docs/METHODOLOGY.md`](docs/METHODOLOGY.md)) |
| Recolectores (fuentes oficiales) | 🟡 Prototipo del BOE (sumario diario + XML de documentos) sobre un descargador educado (allowlist, `robots.txt` con fallo cerrado, límite de frecuencia); resto de fuentes sin empezar — ver [`docs/SOURCES.md`](docs/SOURCES.md) |
| Bóveda de evidencias (SHA-256, registro solo-añadir, verificación de integridad y de citas) | 🟡 Prototipo con tests (`src/periodista_ia/vault.py`); aún sin snapshots de archivo |
| Modelo de hallazgos (etiquetas de certeza, citas obligatorias, sin lenguaje de culpa en G3–G6, requisito de revisor humano) | 🟡 Prototipo con tests (`src/periodista_ia/findings.py`) |
| Extracción de entidades | ❌ Sin empezar |
| Grafo de relaciones | ❌ Sin empezar |
| Puntuación / alertas explicables | ❌ Sin empezar (conceptos reutilizables de `Inspector_IA`) |
| Cola de revisión humana | ❌ Sin empezar |
| Planificador (ejecución 24/7) | ❌ Sin empezar |
| Suite de tests | 🟡 84 tests (bóveda, hallazgos, descargador y recolector del BOE; ningún test toca la red); la CI falla si no se recogen tests — **los tests van primero** (ver Hoja de ruta) |
| Revisión legal (RGPD, honor, presunción de inocencia) | ❌ Pendiente, requiere abogado cualificado |

El estado se actualiza en el mismo PR que cambie cualquier módulo.

---

## 🎯 Misión

El periodismo de investigación sobre dinero y cargos públicos es lento, manual y fácil de perder de vista. Periodista_IA automatiza el **trabajo de fondo** — encontrar, descargar, archivar, indexar, cruzar — para que una persona periodista dedique su tiempo al **criterio**.

Es un *generador de pistas con recibos*, no un juez.

## 🧭 Principios

1. **Primero la evidencia.** Cada afirmación que emite el sistema apunta a un documento archivado (SHA-256 + fecha + snapshot) y al pasaje exacto que la respalda. Sin documento, no hay afirmación.
2. **Grados de certeza.** Una sentencia firme no es una imputación, ni una noticia, ni una anomalía estadística. Todo hallazgo lleva una etiqueta explícita de certeza.
3. **Humano en el circuito.** Nada se marca como publicable sin un revisor humano identificado. La presunción de inocencia es la posición por defecto.
4. **Solo fuentes públicas.** Portales oficiales, datos abiertos, registros públicos, archivos. Sin datos privados ni elusión de controles de acceso.
5. **Cargo público, no vida privada.** Los sujetos son cargos públicos, partidos, organismos y personas jurídicas. Los particulares quedan fuera de alcance.
6. **Agnóstico de fuente y de partido.** Los objetivos de investigación son perfiles de configuración (un partido, una administración, una empresa, una familia de contratos), todos analizados con el mismo motor y los mismos criterios. Comparar con una línea base es lo que da sentido a una anomalía.
7. **Los LLM asisten, nunca deciden.** Los modelos de lenguaje pueden ayudar a resumir y extraer, pero todo hecho extraído se verifica contra el texto fuente antes de entrar en el grafo.

---

## 🏗️ Arquitectura (prevista)

```
 Planificador (cron / GitHub Actions)
        │
        ▼
 ┌─────────────┐   ┌───────────────┐   ┌──────────────┐
 │ Recolectores│──▶│ Bóveda de     │──▶│  Extracción  │
 │ (por fuente)│   │ evidencias    │   │ entidades,   │
 └─────────────┘   │ hash+snapshot │   │ importes,    │
                   │ +procedencia  │   │ fechas       │
                   └───────────────┘   └──────┬───────┘
                                              ▼
 ┌──────────────┐   ┌───────────────┐   ┌──────────────┐
 │ Cola de      │◀──│ Puntuación    │◀──│ Grafo de     │
 │ revisión     │   │ + XAI         │   │ conocimiento │
 │ (humana)     │   │ explicable    │   │              │
 └──────┬───────┘   └───────────────┘   └──────────────┘
        ▼
  Exportación de dossier (documentos + hashes + etiquetas de certeza)
```

| Módulo | Responsabilidad |
|---|---|
| `collectors/` | Un adaptador por fuente; respeta `robots.txt`, límites de frecuencia y condiciones de uso; prefiere APIs oficiales y datos abiertos |
| `vault/` | Guarda documentos originales con SHA-256, fecha de obtención, URL y snapshot de archivo; solo añade, nunca modifica |
| `extract/` | Entidades (cargos, personas jurídicas), importes, fechas y relaciones — cada una con puntero al pasaje fuente |
| `graph/` | Grafo de conocimiento (primero NetworkX; una base de datos de grafos solo si llega a hacer falta) |
| `scoring/` | Señales de anomalía explicables; reutiliza ideas de `Inspector_IA` (IRA) |
| `review/` | Cola humana: confirmar, rechazar, pedir más evidencia |
| `export/` | Dossier con documentos, hashes y etiquetas de certeza |

**Stack inicial:** Python 3.11+, SQLite → PostgreSQL, NetworkX, FastAPI, pytest. El desarrollo debe seguir siendo posible desde un único dispositivo Android (Termux).

## 📚 Fuentes candidatas

Todas deben **verificarse (disponibilidad actual, acceso por API y condiciones de reutilización)** antes de integrarse (ver metodología): BOE, Plataforma de Contratación del Sector Público, BDNS (subvenciones), Portal de Transparencia, Tribunal de Cuentas, bases públicas de resoluciones judiciales, declaraciones de bienes de cargos públicos, OpenSanctions, Wikidata, Hemeroteca Digital (BNE), Internet Archive.

Hemerotecas de prensa: solo metadatos, enlace y citas breves — nunca copias completas.

---

## 🧪 Hoja de ruta: tests primero

1. **Fase 0 — Cimientos:** esqueleto del repo, CI que **falla** si no hay tests, bóveda de evidencias con tests de propiedades (estabilidad del hash, solo-añadir).
2. **Fase 1 — Una fuente de extremo a extremo:** un recolector → bóveda → extracción, con fixtures.
3. **Fase 2 — Grafo + ground truth:** validar contra sentencias firmes ya públicas para medir la sensibilidad, y contra casos limpios para medir los falsos positivos.
4. **Fase 3 — Cola de revisión y exportación de dossier.**
5. **Fase 4 — Planificador y monitorización (24/7).**
6. **Fase 5 — Revisión legal y piloto con una redacción humana.**

## 🔐 Seguridad y ética

- Sin secretos en el repositorio; configuración mediante variables de entorno.
- Dependencias fijadas y auditadas; escaneo de secretos en CI.
- Ver [`docs/METHODOLOGY.md`](docs/METHODOLOGY.md) para etiquetas de certeza, cadena de custodia, notas legales y líneas rojas.

## 🤝 Relación con Inspector_IA

`Periodista_IA` es un proyecto nuevo con arquitectura nueva. Toma conceptos (puntuación de riesgo explicable, análisis de grafos, adenda ética) de [`Inspector_IA`](https://github.com/mechmind-dwv/Inspector_IA), pero no su enfoque de fraude sintético: aquí la entrada son **documentos públicos reales** y la salida son **pistas documentadas para revisión humana**.

## 📬 Mantenedor

Benjamín Cabeza Durán — [ia.mechmind@gmail.com](mailto:ia.mechmind@gmail.com)

Las herramientas de IA usadas en el desarrollo son ayudas, no miembros del equipo; el mantenedor revisa su producción.

## 📄 Licencia

MIT — ver `LICENSE`. Las expectativas éticas se documentan aparte en `docs/METHODOLOGY.md` como contrato social no vinculante, para mantener el código compatible con OSI.
