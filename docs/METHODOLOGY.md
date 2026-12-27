# 📐 Metodología — Periodista_IA

> README metodológico: cómo se establece, etiqueta y protege cada hallazgo.
> Contrato social **no vinculante** (separado de la licencia MIT para mantener el código compatible con OSI).
> *Methodology README — Spanish first; English summary at the end.*

**Estado:** documento de diseño. Las fuentes y notas legales deben verificarse antes de implementar (ver §6 y §7).

---

## 1. Grados de certeza

Todo hallazgo lleva **una** etiqueta, asignada por una persona revisora (el sistema solo la propone):

| Nivel | Etiqueta | Significado | Ejemplo de lenguaje permitido |
|---|---|---|---|
| G1 | **Sentencia firme** | Resolución judicial firme, documentada | "La sentencia firme de [fecha] declara que…" |
| G2 | **Resolución no firme / condena recurrida** | Hay resolución, pero cabe recurso | "La sentencia, recurrida, concluye que…" |
| G3 | **Investigación judicial / imputación** | Procedimiento abierto, sin condena | "Está investigado en el procedimiento…" (nunca "culpable") |
| G4 | **Informe oficial / auditoría** | Tribunal de Cuentas, intervención, inspección | "El informe de [organismo] señala…" |
| G5 | **Noticia / reportaje** | Publicado por un medio identificado | "Según [medio, fecha]…" |
| G6 | **Anomalía estadística** | Señal del sistema sin hecho probado | "Los datos muestran un patrón atípico que requiere verificación" |

Reglas:
- **Nunca se promueve** un hallazgo a un nivel superior sin un documento nuevo que lo justifique.
- G3, G5 y G6 **jamás** se redactan con lenguaje de culpabilidad.
- Si hay sentencia absolutoria o archivo posterior, el hallazgo se **actualiza o retira**; el sistema vigila ese cambio.

## 2. Cadena de custodia de la evidencia

Cada documento entra en la bóveda (`vault/`) con:

1. URL de origen y fecha/hora UTC de obtención.
2. **SHA-256** del contenido original (sin transformar).
3. Snapshot en un archivo público (p. ej. Internet Archive) cuando la fuente lo permita.
4. Identificador del recolector y su versión.
5. Registro **solo-añadir**: no se edita ni se borra; las correcciones son entradas nuevas.

Toda afirmación del sistema cita `(hash, página/párrafo, fragmento)`. **Sin cita verificable no hay afirmación.**

## 3. Flujo de trabajo

```
recolectar → archivar → extraer → verificar cita → grafo → señales → revisión humana → dossier
```

- **Verificar cita:** un hecho extraído (por regla o por LLM) solo entra al grafo si el fragmento citado existe literalmente en el documento archivado y respalda el hecho.
- **Revisión humana:** un revisor identificado confirma, rechaza o pide más evidencia. Se registra quién, cuándo y por qué.
- **Dossier:** exporta documentos, hashes, etiquetas de certeza y el razonamiento de cada señal.

## 4. Uso de modelos de lenguaje

- Pueden **resumir, clasificar y proponer** extracciones.
- **No pueden** asignar certeza, aprobar publicación ni introducir hechos sin cita verificada.
- Se prueban contra casos con respuesta conocida para medir alucinaciones antes de confiar en ellos.

## 5. Validación y tests (test-first)

| Prueba | Qué garantiza |
|---|---|
| Hash estable y bóveda solo-añadir | La evidencia no cambia en silencio |
| Verificación de citas | Ningún hecho sin fragmento real |
| **Ground truth:** sentencias firmes ya públicas | Mide sensibilidad (¿detecta lo ya probado?) |
| **Casos limpios** (contratación normal) | Mide falsos positivos |
| Comparación con línea base entre perfiles | Una anomalía lo es respecto a algo |
| Tests de líneas rojas (§8) | El sistema no puede saltarse la revisión humana ni apuntar a particulares |
| Escaneo de secretos y dependencias en CI | Seguridad básica del repositorio |

La CI **falla** si no hay tests.

## 6. Fuentes (a verificar antes de integrar)

Para cada fuente se documenta antes de escribir su recolector: **disponibilidad actual, API/datos abiertos, condiciones de reutilización, límites de frecuencia y qué datos personales contiene.**

Candidatas: BOE · Plataforma de Contratación del Sector Público · BDNS · Portal de Transparencia · Tribunal de Cuentas · bases públicas de resoluciones judiciales · declaraciones de bienes de cargos públicos · OpenSanctions · Wikidata · Hemeroteca Digital (BNE) · Internet Archive.

Hemerotecas de prensa: **solo metadatos, enlace y cita breve**; sin copias completas (derechos de autor).

Reglas de recolección: respetar `robots.txt` y condiciones de uso, limitar frecuencia, identificarse con un *User-Agent* claro, y no eludir autenticación ni controles técnicos.

## 7. Notas legales (orientativas, no son asesoramiento jurídico)

Estos puntos requieren **revisión de un abogado** antes de cualquier publicación o uso con datos reales:

- **Protección de datos:** el RGPD prevé regímenes específicos para el tratamiento con fines periodísticos, pero su alcance depende de cada caso y de la normativa nacional.
- **Derecho al honor y a la intimidad**, y **presunción de inocencia** (también en la normativa europea): condicionan cómo se redactan los hallazgos G3–G6.
- **Reutilización de información del sector público** y **derechos de autor** de la prensa y de las bases de datos judiciales.
- **Derecho de rectificación:** debe poder atenderse con rapidez.

## 8. Líneas rojas

El proyecto se desvincula públicamente de cualquier uso para:

- Vigilancia o perfilado de **particulares**.
- Publicación o denuncia **automática** sin revisión humana.
- Discriminación por características protegidas.
- Campañas de acoso, manipulación o **desinformación**, incluida la selección sesgada de datos para "probar" una conclusión previa.
- Cualquier práctica que ponga en riesgo a **fuentes periodísticas**.
- Venta de datos o inteligencia derivada a terceros.

## 9. Imparcialidad

- Mismos criterios y mismo motor para todos los perfiles de investigación.
- **Resultados negativos documentados:** si una pista no se confirma, se archiva con su motivo, igual que las positivas.
- Se publica la metodología y las limitaciones junto a cada dossier.

## 10. Seguridad operativa

- Sin secretos en el repositorio; variables de entorno; escaneo de secretos en CI.
- Dependencias fijadas y revisadas.
- Acceso a la cola de revisión y a los dossiers con autenticación.
- Protección de fuentes: el sistema no almacena identidades de informantes.

---

### English summary

Every finding carries one human-assigned certainty label (G1 final judgment → G6 statistical anomaly); evidence is archived with SHA-256, timestamp and snapshot in an append-only vault; every claim must cite a verifiable passage; LLMs may assist but never decide; human review is mandatory; sources and legal notes must be verified before implementation; red lines forbid targeting private individuals, automated publication and biased cherry-picking. Tests are written first, validated against public final judgments (recall) and clean cases (false positives).
