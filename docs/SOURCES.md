# 📚 Fuentes — estado de verificación

> Regla del proyecto: ninguna fuente se integra sin documentar antes disponibilidad, acceso, condiciones de reutilización y datos personales que contiene.
> **Las condiciones pueden cambiar sin aviso. Revisar antes de cada despliegue y cuando falle un recolector.**

Última verificación: **2026-12-27**.

## BOE — Boletín Oficial del Estado ✅ (recolector prototipo)

| Aspecto | Resultado |
|---|---|
| Acceso | API pública de datos abiertos, sin clave. Solo método `GET` (otros devuelven 403). |
| Sumario diario | `https://boe.es/datosabiertos/api/boe/sumario/AAAAMMDD` |
| Formatos | JSON o XML mediante la cabecera `Accept`. `Accept: application/json` **confirmado con una ejecución real el 2026-12-27** (sumario del 2026-12-23: 289 ítems con la estructura documentada). |
| Estructura JSON | `status` + `data.sumario.diario[].seccion[].departamento[]` → `epigrafe[]` → `item` (o `item` directo bajo el departamento). Cada ítem: `identificador`, `titulo`, `url_pdf`, `url_html`, `url_xml`. |
| Días sin sumario | La API responde 404; el recolector lo trata como "no hay publicación". |
| Límites de frecuencia | **No documentados** en las páginas consultadas. Se aplica un mínimo de 1 s entre peticiones y se respeta `robots.txt`. |
| Reutilización | Permitida sin autorización previa, uso comercial y no comercial, **con atribución** (aviso legal vigente desde 2024-06-28). |
| Datos personales | La reutilización debe cumplir RGPD y LOPDGDD (Ley Orgánica 3/2018). Las disposiciones publican nombres de personas: aplicar los límites de `METHODOLOGY.md`. |

### Atribución obligatoria

- Copia o distribución: «Fuente de los datos: Agencia Estatal Boletín Oficial del Estado» con enlace a https://www.boe.es
- Obra modificada o derivada: «Basado en datos de la Agencia Estatal Boletín Oficial del Estado» con el mismo enlace.

El texto está en `periodista_ia.collectors.boe.ATTRIBUTION` y **todo dossier que use datos del BOE debe incluirlo**.

### Restricciones a respetar

- No distorsionar el significado de la información.
- No sugerir carácter oficial ni que el BOE patrocina o avala el uso.
- La legislación consolidada debe etiquetarse como texto informativo sin valor oficial.
- Indicar la fecha de última actualización si el documento original la trae, y conservar los metadatos de actualización y condiciones.
- Identificar las modificaciones como tales.
- Solo el texto de las ediciones oficiales publicadas tiene carácter auténtico.
- El organismo puede denegar o suspender el acceso sin aviso a quien incumpla; el reutilizador asume el riesgo y responsabilidades de su uso.

### Cómo se verificó y qué falta

- Las páginas se leyeron con una herramienta que a veces devuelve **copia almacenada** (fecha de obtención desconocida) y **no pudo leer `robots.txt`** de `boe.es`. Por eso el recolector **comprueba `robots.txt` en cada ejecución y no descarga si no puede leerlo**.
- Confirmado el 2026-12-27 desde la máquina del mantenedor: `robots.txt` de `boe.es` legible y sin bloquear la API, y el sumario real se descarga, se archiva y se parsea.
- Pendiente: los límites de frecuencia reales siguen sin documentarse (se mantiene 1 s entre peticiones), y el aviso legal debe revisarlo un abogado antes de publicar.

## BDNS — Base de Datos Nacional de Subvenciones ⏳ (sin verificar)

Se han localizado la ficha en el catálogo de datos.gob.es y especificaciones de servicios web en la Oficina Virtual del Ministerio de Hacienda, pero **no se ha confirmado** que exista una API REST pública abierta, su formato ni sus condiciones de reutilización. No se escribe código hasta verificarlo.

## Resto de candidatas (sin empezar)

Plataforma de Contratación del Sector Público · Portal de Transparencia · Tribunal de Cuentas · bases públicas de resoluciones judiciales · declaraciones de bienes · OpenSanctions · Wikidata · Hemeroteca Digital (BNE) · Internet Archive.
