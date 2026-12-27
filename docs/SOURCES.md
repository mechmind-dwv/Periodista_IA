# 📚 Fuentes — estado de verificación

> Regla del proyecto: ninguna fuente se integra sin documentar antes disponibilidad, acceso, condiciones de reutilización y datos personales que contiene. **Primero se verifica, después se implementa.**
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

## BDNS — Base de Datos Nacional de Subvenciones 🟡 (verificada en parte; sin recolector)

| Aspecto | Resultado | Fuente |
|---|---|---|
| Acceso | API-REST pública, "público e irrestricto", en JSON, documentada con Swagger. Desde nov. 2023 cubre todos los conjuntos del portal. Cada petición queda registrada (IP, fecha, URL). | Guía oficial del SNPSAP v2023 (Ministerio de Hacienda), pp. 39-40 |
| Endpoints | Base `https://www.infosubvenciones.es/bdnstrans/api`. Todos `GET`: `/convocatorias/ultimas`, `/convocatorias/busqueda`, `/convocatorias?numConv=`, `/concesiones/busqueda`, `/ayudasestado/busqueda`, `/minimis/busqueda`, `/planesestrategicos/busqueda`. Paginación con `page` (desde 0) y `pageSize`. Especificación OpenAPI en `/bdnstrans/estaticos/doc/snpsap-api.json`. | **No oficial:** issue de GitHub de un tercero (spain-os/spain-api-atlas #36, verificada por su autora el 2026-09-30) |
| Reutilización | Comercial y no comercial. Citar «Origen de los datos: Intervención General de la Administración del Estado». Prohibido desnaturalizar el sentido de la información. | Guía oficial, pp. 4-5 |
| **Datos personales** | Los datos personales solo pueden reutilizarse para **controlar a los gestores públicos** o con fines históricos, estadísticos o científicos **tras disociarlos** (p. 4). No se publican categorías especiales (arts. 9 y 10 RGPD) ni datos de personas en situación de especial protección (p. 3). | Guía oficial |
| Plazos de publicación | Personas **jurídicas**: 4 años naturales tras el año de concesión. Personas **físicas**: el año de concesión y el siguiente (pp. 4, 8, 26). Los datos se retiran del portal al caducar. | Guía oficial |
| Límites | La portada muestra las últimas 10.000 convocatorias (p. 7). Límites de frecuencia **no documentados**; se pide evitar sondeos intensivos. | Guía oficial / fuente comunitaria |

### Reglas de diseño que se derivan (obligatorias antes de escribir el recolector de concesiones)

1. **Solo personas jurídicas.** Periodista_IA no almacena ni procesa concesiones a personas físicas. Cumple el principio "cargo público, no vida privada" y evita conservar datos que el portal ya habría retirado.
2. **La bóveda es solo-añadir y no permite borrar.** Por eso ningún dato de persona física puede entrar en ella, y antes de producción hay que diseñar un procedimiento de retirada/rectificación para los datos de personas jurídicas y cargos públicos.
3. **El filtro de personas físicas debe existir y tener tests antes** de que ningún recolector guarde datos de beneficiarios.
4. Hasta entonces, la herramienta de sondeo (`tools/probe_bdns.py`) imprime solo la **estructura** (campos y tipos) y no guarda respuestas de datos.

### Cómo se verificó y qué falta

- La guía oficial se leyó con una herramienta que devuelve **copia almacenada** (obtenida el 2026-12-04). La lista de endpoints procede de una **fuente comunitaria no oficial**; no se usó el PDF de "Buenas prácticas" que apareció, porque estaba alojado en un proxy de terceros y no en el dominio oficial.
- **No se pudo leer** el aviso legal oficial de infosubvenciones.es ni su `robots.txt`.
- Pendiente de comprobar en ejecución real: `robots.txt`, campos reales de las respuestas (en especial cómo distinguir persona jurídica de física), si `totalElements: 10000` es un tope de la API, límites de frecuencia, y comportamiento ante el *User-Agent*.

## Resto de candidatas (sin empezar)

Plataforma de Contratación del Sector Público · Portal de Transparencia · Tribunal de Cuentas · bases públicas de resoluciones judiciales · declaraciones de bienes · OpenSanctions · Wikidata · Hemeroteca Digital (BNE) · Internet Archive.
