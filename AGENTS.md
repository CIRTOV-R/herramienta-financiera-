# AGENTS.md - Contexto completo del proyecto

**Proyecto**: Herramienta Financiera - Corretaje de Seguros  
**Ubicación**: `/home/vixt0/Projects/Herramienta financiera`  
**Documento canónico**: `AGENTS.md`  
**Espejo de compatibilidad**: `AGENTS_CONTEXT.md` (mismo contenido)  
**Última actualización**: 2026-11-26  
**Estado**: funcional, PostgreSQL en desarrollo y SQLite en el paquete, 9 vistas, 69/69 tests, empaquetado de escritorio disponible

---

## 1. Resumen ejecutivo

Aplicación de escritorio local para una empresa de corretaje de seguros. Gestiona asesores, productos financieros, comisiones, ingresos, egresos, catálogo de seguros y facturas leídas por OCR. Funciona sin servicios web ni nube. En desarrollo los datos viven en PostgreSQL local; en el paquete de escritorio viven en SQLite embebida.

La aplicación está construida con Python, CustomTkinter, SQLAlchemy 2.0, PostgreSQL, SQLite, Alembic, PyInstaller y Tesseract OCR. La arquitectura es por capas: UI, servicios, repositorios, modelos y núcleo.

Objetivos principales:

- Calcular comisiones con reglas claras y trazables.
- Registrar ingresos y egresos con historial y filtros.
- Leer facturas localmente con OCR y permitir revisión manual.
- Mantener catálogos de asesores, productos financieros y seguros.
- Guardar todo en una base de datos local, sin conexión externa.

---

## 2. Principios no negociables

1. **Local-first**: no hay llamadas HTTP, sincronización ni carga de datos a la nube.
2. **Multiplataforma**: Windows, macOS y Linux. Usar `pathlib.Path`, no separadores hardcodeados.
3. **Separación por capas**: la UI no accede a la base de datos directamente.
4. **SQLAlchemy 2.0**: modelos declarativos con `Mapped` y `mapped_column`.
5. **Patrón Repository**: el acceso a datos vive en `src/repositories/`.
6. **Errores de negocio explícitos**: usar excepciones de `src/core/exceptions.py`.
7. **Importes monetarios**: mostrar en Bs.S; el OCR y los parsers aceptan Bs.S y USD.
8. **Trazabilidad**: cada comisión guarda nivel, porcentajes, moneda, tasa y monto.
9. **Sin secretos en el repositorio**: `.env` no se versiona; solo `.env.example`.
10. **Documentación viva**: actualizar este archivo tras cambios significativos.

---

## 3. Estado actual

- **Tests**: 69/69 pasando.
- **Base de datos local**: PostgreSQL 18.6 activo en `localhost:5432`.
- **Migración actual**: `4d8e1f2a6c9b` (head).
- **Esquema**: `sql/schema.sql` regenerado desde los modelos.
- **Tesseract**: instalado, versión 5.5.0.
- **Docker**: no instalado en el entorno de desarrollo actual.
- **Python del venv**: 3.14.7.
- **UI**: 9 vistas conectadas a base de datos.
- **Modo responsive**: wide y compact.
- **PDF local**: recibos individuales y reportes de comisiones con ReportLab.
- **Empaquetado**: PyInstaller onedir con SQLite embebida y Tesseract incluido.
- **Artefacto Linux**: `dist/HerramientaFinanciera-1.0.0-linux.zip` verificado.

Verificado recientemente:

- `pytest` 69/69.
- `compileall` sobre `src/` sin errores.
- Smoke test de UI con `xvfb-run` correcto.
- Migración `4d8e1f2a6c9b` aplicada en la base local.
- Columnas nuevas confirmadas en `ventas`, `facturas`, `vendedores` y `empresas`.
- Tabla `comisiones_diferenciales` confirmada en PostgreSQL.
- Generación de PDF local verificada con ReportLab.
- `--selftest` del paquete Linux: SQLite y OCR real correctos.
- Smoke test de UI del paquete con `xvfb-run` correcto.

---

## 4. Requerimientos funcionales por módulo

### 4.1 Comisiones

Vista: `src/ui/views/comisiones_view.py`  
Servicio: `src/services/venta_service.py`  
Modelo: `src/models/venta.py`

Flujo:

1. Seleccionar asesor activo.
2. Seleccionar producto financiero activo.
3. Elegir moneda de la prima: Bs.S o USD.
4. Ingresar prima.
5. Ingresar fecha, número de póliza y observaciones (opcionales).
6. Ver liquidación en vivo.
7. Registrar comisión.

Campos de entrada:

- Asesor.
- Producto financiero.
- Prima total en Bs.S.
- Prima total en USD.
- Checkboxes exclusivos `Bs.S` y `USD`, ubicados al lado de la prima.
- Tasa del día (Bs.S por USD).
- Fecha.
- Número de póliza.
- Observaciones.

Comportamiento de moneda:

- Por defecto, `Bs.S` está marcado.
- Si se marca `Bs.S`, se habilita la prima en Bs.S y se deshabilita la prima en USD.
- Si se marca `USD`, se habilita la prima en USD y se deshabilita la prima en Bs.S.
- Los checkboxes son mutuamente excluyentes. No se permite dejar ambos apagados.
- La tasa del día permanece editable en ambos modos.
- En modo USD, la prima en Bs.S se calcula automáticamente y se muestra en el campo deshabilitado.
- En modo Bs.S, si hay tasa, se muestra el equivalente en USD como referencia.

Cálculo:

```text
Si moneda = USD:
    prima_total_bs = round(prima_total_usd * tasa_cambio, 2)
Si moneda = Bs.S:
    prima_total_bs = prima_total

porcentaje_efectivo_asesor = round(
    comision_compania * porcentaje_nivel_asesor / 100,
    4
)

monto_comision_asesor = round(
    prima_total_bs * porcentaje_efectivo_asesor / 100,
    2
)
```

Persistencia en `ventas`:

- `prima_total`: prima en Bs.S usada para el cálculo.
- `prima_total_usd`: prima original en USD, si aplica.
- `moneda`: `BS` o `USD`.
- `tasa_cambio`: tasa usada, si aplica.
- `monto_venta`: igual a la prima en Bs.S.
- `porcentaje_comision_compania`.
- `nivel_asesor_nombre`.
- `porcentaje_nivel_asesor`.
- `porcentaje_efectivo_asesor`.
- `porcentaje_comision`: igual al porcentaje efectivo.
- `monto_comision` y `monto_comision_asesor`.
- `fecha_venta`, `numero_poliza`, `observaciones`.

Efecto secundario:

- Se crea automáticamente un `Ingreso` con:
  - `tipo = "comision"`
  - `origen_id = venta.id`
  - `monto = monto_comision_asesor`
  - `fecha = fecha_venta`
  - `referencia = numero_poliza`
  - Concepto descriptivo con asesor, producto, compañía y nivel.

Recibo de liquidación:

- Prima total en Bs.S.
- Prima total en USD, si existe.
- Tasa del día.
- Comisión de la compañía.
- Nivel del asesor.
- Porcentaje efectivo.
- Comisión al asesor.
- Fórmula del cálculo.
- Exportación a PDF con `src/services/pdf_service.py`:
  - Recibo individual con datos de operación, liquidación y diferenciales.
  - Reporte de historial filtrado por período y asesor.
  - Membrete con los datos de la firma propia configurada en Empresas.

Validaciones:

- Debe existir al menos un asesor activo.
- Debe existir al menos un producto financiero activo.
- La prima debe ser mayor a 0.
- En USD, la prima USD debe ser mayor a 0 y la tasa debe ser mayor a 0.
- El asesor debe tener nivel y porcentaje válidos.

### 4.2 Productos financieros

Vista: `src/ui/views/productos_financieros_view.py`  
Servicio: `src/services/producto_financiero_service.py`  
Modelo: `src/models/producto_financiero.py`

Campos:

- Compañía aseguradora.
- Nombre del producto (opcional).
- Ramo.
- Tipo: `Individual` o `Flota`.
- Comisión de la compañía en porcentaje.
- Activo.

Compañías predefinidas:

- Seguros Mercantil
- Estar Seguros
- Oceánica de Seguros
- Seguros Caracas
- MAPFRE

Reglas:

- La compañía es obligatoria.
- El ramo es obligatorio.
- El tipo es obligatorio y debe ser `Individual` o `Flota`.
- La comisión de la compañía debe estar entre 0 y 100.
- Se permiten dos decimales.
- No se permite duplicar un producto activo con la misma compañía, ramo, tipo y nombre.
- Se puede activar o desactivar desde la tabla.
- Los productos inactivos no aparecen en Comisiones.

### 4.3 Asesores y niveles

Vista: `src/ui/views/vendedores_view.py`  
Servicio: `src/services/vendedor_service.py`  
Modelos: `src/models/vendedor.py`, `src/models/historial_cambio_nivel.py`

Campos:

- Nombre.
- Apellido.
- Email (opcional).
- Teléfono (opcional).
- Nivel inicial.
- Asesor superior (opcional; raíz si no se indica).
- Activo.

Niveles y porcentajes:

| Nivel | Porcentaje |
|---|---:|
| Bronce | 70.00% |
| Plata | 75.00% |
| Oro | 78.00% |
| Diamante | 80.00% |

Reglas:

- Nombre y apellido son obligatorios.
- El nivel debe ser uno de los cuatro permitidos.
- Al registrar, se asigna el porcentaje del nivel.
- Se puede cambiar el nivel después.
- Cada cambio de nivel crea un registro en `historial_cambios_nivel` con:
  - Nivel anterior.
  - Porcentaje anterior.
  - Nivel nuevo.
  - Porcentaje nuevo.
  - Motivo.
  - Fecha y hora.
- No se permite cambiar al mismo nivel.
- Se puede cambiar el asesor superior, siempre que no se cree un ciclo.
- La red se muestra como árbol jerárquico en la vista de Asesores.
- Se puede activar o desactivar un asesor.
- Solo asesores activos aparecen en Comisiones.

### 4.4 Ingresos

Vista: `src/ui/views/ingresos_view.py`  
Servicio: `src/services/ingreso_service.py`  
Modelo: `src/models/ingreso.py`

Campos:

- Concepto.
- Monto en Bs.S.
- Fecha.
- Método de pago: Efectivo, Transferencia, Tarjeta, Cheque, Otro.
- Tipo: `otro`, `venta`, `comision`.

Funcionalidad:

- Alta manual de ingresos.
- Listado con ID, concepto, tipo, monto, fecha y método.
- Filtro por rango de fechas.
- Total del período.
- Conteo de movimientos.
- Las comisiones se crean automáticamente desde Comisiones.

Reglas:

- Concepto obligatorio.
- Monto mayor a 0.
- Si se filtra, se deben indicar ambas fechas.

### 4.5 Egresos

Vista: `src/ui/views/egresos_view.py`  
Servicio: `src/services/egreso_service.py`  
Modelos: `src/models/egreso.py`, `src/models/categoria_egreso.py`

Campos:

- Concepto.
- Categoría.
- Monto en Bs.S.
- Fecha.
- Proveedor.
- Método de pago.
- Número de factura (servicio).
- Comprobante (servicio).
- Observaciones (servicio).

Categorías iniciales:

- Oficina
- Transporte
- Comunicaciones
- Servicios
- Software
- Impuestos
- Publicidad
- Otros

Funcionalidad:

- Alta manual de egresos.
- Listado con ID, concepto, categoría, monto, fecha y proveedor.
- Filtro por rango de fechas.
- Total del período.
- Conteo de movimientos.
- Una factura OCR puede crear un egreso vinculado.

Reglas:

- Concepto obligatorio.
- Monto mayor a 0.
- La categoría debe existir si se indica.
- Las categorías se siembran automáticamente si la tabla está vacía.

### 4.6 Facturas OCR

Vista: `src/ui/views/ocr_view.py`  
Servicio: `src/services/factura_service.py`  
OCR: `src/services/ocr/ocr_service.py`  
Modelos: `src/models/factura.py`, `src/models/factura_detalle.py`

Funcionalidad:

- Seleccionar imagen local de factura.
- Formatos: JPG, JPEG, PNG, BMP, TIFF, GIF.
- Preprocesar imagen con OpenCV.
- Extraer texto con Tesseract.
- Parsear datos automáticamente.
- Revisar y editar manualmente.
- Guardar factura.
- Opcionalmente registrar un egreso vinculado.

Campos editables:

- Monto total en Bs.S.
- IVA en Bs.S.
- Exento en Bs.S.
- Base imponible en Bs.S.
- Empresa emisora.
- Fecha.
- Número de factura.
- RFC emisor.
- Registrar también como egreso.
- Categoría del egreso.

Datos que intenta extraer el OCR:

- Monto total.
- IVA.
- Exento.
- Base imponible.
- Empresa emisora.
- Fecha.
- Número de factura o folio.
- RFC emisor.
- Texto completo extraído.
- Confianza OCR.

Regla del exento:

```text
Total = Base imponible + IVA + Exento
```

Cuando el OCR detecta total e IVA, calcula:

```text
Base imponible = Total - IVA - Exento
```

El monto exento se guarda en `facturas.exento`. Si se vincula como egreso, el egreso usa `monto_total`.

Validaciones:

- La empresa emisora es obligatoria.
- Si se vincula como egreso, debe existir un monto total.
- El OCR puede fallar; en ese caso se ingresan los datos manualmente.

Idioma OCR:

- `OCR_LANG` por defecto: `spa+eng`.
- `TESSERACT_CMD` por defecto: `tesseract`.

### 4.7 Catálogo de seguros

Vista: `src/ui/views/seguros_view.py`  
Servicio: `src/services/seguro_service.py`  
Modelo: `src/models/seguro.py`

Campos:

- Código (opcional, único).
- Nombre.
- Tipo.
- Prima base.
- Comisión de referencia.
- Activo.
- Empresa (combo cargado dinámicamente con las empresas activas).

Tipos disponibles en la UI:

- Auto
- Hogar
- Vida
- Gastos Médicos
- Responsabilidad Civil
- Otro

Reglas:

- El nombre es obligatorio.
- El código no puede repetirse.
- La comisión debe estar entre 0 y 100.
- Se puede activar o desactivar.
- La comisión del catálogo es informativa; el cálculo real de comisiones usa Productos Financieros.

### 4.8 Empresas

Vista: `src/ui/views/empresas_view.py`  
Servicio: `src/services/empresa_service.py`  
Modelo: `src/models/empresa.py`  
Repositorio: `src/repositories/empresa_repository.py`

Funcionalidad:

- Alta, edición, búsqueda por nombre, activación/desactivación y eliminación.
- Indicador de empresa propia / firma de corretaje.
- Solo una empresa puede estar marcada como firma propia.
- El combo de empresa en Seguros y Productos Financieros usa las empresas activas.
- La firma propia alimenta el membrete de los PDF.

Campos:

- Nombre (único, obligatorio).
- RIF / RFC / identificación fiscal (obligatorio, validado).
- Dirección.
- Teléfono.
- Email.
- `es_propia`.
- `activo`.

Reglas:

- No se permite eliminar una empresa con seguros asociados; se debe desactivar.
- Si se marca una empresa como propia, las demás dejan de serlo.

### 4.9 Reportes y consolidación

Estado: implementado el tablero de reportes (ver 4.12).

Implementado:

- Recibo individual de comisión en PDF.
- Reporte de historial de comisiones filtrado por período y asesor.
- Tablero con ingresos, egresos, utilidad neta, productos y métricas por asesor.
- Gráficas por día o mes sin dependencias externas.

Pendiente:

- Exportación a Excel.

### 4.10 Red de reclutamiento y diferenciales

Vistas: `src/ui/views/vendedores_view.py`, `src/ui/views/comisiones_view.py`  
Servicios: `src/services/vendedor_service.py`, `src/services/venta_service.py`  
Modelos: `src/models/vendedor.py`, `src/models/comision_diferencial.py`

Jerarquía:

- Cada asesor puede tener un `asesor_superior_id`.
- Un asesor sin superior es la raíz de su red.
- La relación es auto-referencial sobre `vendedores`.
- No se permiten ciclos ni que un asesor sea su propio superior.
- La vista de Asesores muestra la red en un árbol jerárquico.
- El selector de superior permite crear asesores con sponsor y cambiarlo después.

Diferencial de comisiones:

- La comisión directa se paga al asesor que registra la venta.
- Luego se recorre la cadena de superiores desde el más cercano hasta la raíz.
- En cada paso se compara el porcentaje del superior con el del asesor de referencia.
- Solo se paga diferencial si el superior tiene mayor porcentaje.
- Si el superior tiene el mismo nivel o menor, no se le paga diferencial, pero la referencia avanza a ese superior.
- Cada pago diferencial se guarda en `comisiones_diferenciales` con nivel, porcentajes, monto y asesor inferior.
- Cada pago diferencial también crea un `Ingreso` con `tipo = "comision_diferencial"`, `origen_id = venta.id` y concepto descriptivo.
- La vista de Comisiones muestra el desglose de diferenciales en el recibo antes de registrar.
- El asesor que vende recibe su comisión directa con `tipo = "comision"`.

Ejemplo:

```text
Venta de 10,000 Bs.S con comisión de compañía 20%.
Plata vende (75%): comisión directa 1,500.00.
Oro superior (78%): diferencial 3% -> 60.00.
Diamante raíz (80%): diferencial 2% -> 40.00.
Total pagado en la red: 1,600.00.
```

Reglas:

- La cadena se calcula siempre hacia arriba hasta la raíz.
- Los superiores inactivos se incluyen si están en la cadena.
- Un diferencial con monto redondeado a 0.00 no se registra.
- La tabla tiene unicidad por `(venta_id, asesor_id)`.
- Si se elimina una venta, sus diferenciales se eliminan en cascada.
- Si se elimina un asesor beneficiario, la operación se restringe; si se elimina el asesor inferior, se conserva el registro con `NULL`.

### 4.11 Comprobantes y reportes PDF

Vista: `src/ui/views/comisiones_view.py`  
Servicio: `src/services/pdf_service.py`  
Datos: `src/services/venta_service.py`

Funcionalidad:

- Botón `Generar PDF` en el recibo de liquidación.
- Botón `Reporte del período` para exportar el historial filtrado.
- Selector de guardado con `filedialog.asksaveasfilename`.
- Generación 100% local con ReportLab, sin servicios externos.
- Nombre sugerido: `Recibo_Comision_<póliza>_<AAAAMMDD>.pdf`.

Recibo individual:

- Datos de la operación: póliza, fecha, asesor, nivel, producto, compañía, ramo y moneda.
- Liquidación: prima Bs.S, prima USD, tasa, % compañía, % nivel, % efectivo y comisión.
- Desglose de diferenciales de la red.
- Observaciones y espacio de firma/sello.
- Membrete con la firma de corretaje propia.

Reporte de historial:

- Filtro por período y asesor.
- Resumen de prima acumulada, comisión directa, diferenciales y total de la red.
- Tabla de detalle por comisión.
- Pie de página con numeración `Página X de Y`.

Errores:

- Datos incompletos: `InvalidDataError`.
- Fallos de escritura: `PDFGenerationError` (hereda de `FinancialAppException`).

### 4.12 Reportes y gráficas

Vista: `src/ui/views/reportes_view.py`  
Servicio: `src/services/reporte_service.py`  
Componentes: `src/ui/components/charts.py`

Funcionalidad:

- Nuevo apartado `Reportes` en el grupo `Análisis`.
- Filtro por período: semanal (lunes a hoy, por día), mensual (día 1 a hoy, por día) y anual (enero a mes actual, por mes).
- Selector de tasa Bs.S / USD para convertir montos cuando la venta no guarda tasa.
- Pestañas: General, Ingresos, Egresos y Asesores de Ventas.
- Gráficas sin dependencias externas, dibujadas sobre `tk.Canvas`.

General:

- Ingresos, egresos y utilidad neta del período.
- Utilidad en verde si es positiva y en rojo si es negativa.
- Producto más y menos vendido.
- Gráfica de ingresos vs. egresos.
- Mezcla de ventas por producto.
- Detalle por producto con unidades, prima Bs.S, prima USD y comisión.

Ingresos:

- KPIs de total Bs.S, total USD, movimientos y comisiones del período.
- Gráfica de ingresos por día o mes.
- Gráfica por tipo de ingreso.
- Detalle con fecha, hora de registro, concepto, tipo, producto, asesor, referencia y montos en Bs.S y USD.

Egresos:

- KPIs de total Bs.S, total USD, movimientos y categoría principal.
- Gráfica de egresos por día o mes.
- Gráfica por categoría.
- Detalle con fecha, hora de registro, concepto, categoría, proveedor, método y montos en Bs.S y USD.

Asesores de Ventas:

- Búsqueda por nombre y selector de asesor.
- Totales históricos en Bs.S y USD, comisiones y número de ventas.
- Producto más vendido y mejor mes.
- Ventas por período y mezcla por producto.
- Tabla con todas las ventas del asesor.

Reglas:

- La utilidad neta es `ingresos del período - egresos del período`.
- La conversión a USD usa `ventas.tasa_cambio`; si no existe, usa la tasa ingresada en la vista; si tampoco hay, muestra `—`.
- Las métricas históricas del asesor no dependen del período seleccionado.
- Las gráficas se redibujan al cambiar período, sección, tasa o tamaño de ventana.
- En modo compacto las tarjetas y gráficas se apilan en una columna.

---

## 5. Reglas de negocio y cálculos

### 5.1 Comisión

```text
porcentaje_efectivo = comision_compania * porcentaje_nivel / 100
monto_comision = prima_bs * porcentaje_efectivo / 100
```

Redondeos:

- Porcentaje efectivo: 4 decimales.
- Monto de comisión: 2 decimales.
- Prima convertida desde USD: 2 decimales.

### 5.2 Moneda y tasa

- La comisión siempre se calcula sobre la prima en Bs.S.
- Si la prima se ingresa en USD, se convierte primero:

```text
prima_bs = prima_usd * tasa_cambio
```

- La tasa se guarda por comisión en `ventas.tasa_cambio`.
- La prima original en USD se guarda en `ventas.prima_total_usd`.
- La moneda se guarda en `ventas.moneda` con `BS` o `USD`.

### 5.3 Diferencial de comisiones

```text
diferencia = porcentaje_superior - porcentaje_inferior
porcentaje_efectivo_diferencial = comision_compania * diferencia / 100
monto_diferencial = prima_bs * porcentaje_efectivo_diferencial / 100
```

Reglas:

- Solo se paga si `diferencia > 0`.
- El porcentaje efectivo se redondea a 4 decimales.
- El monto se redondea a 2 decimales.
- Si el monto redondeado es 0.00, no se crea registro ni ingreso.
- Después de cada paso, la referencia pasa a ser el superior actual, aunque no haya pago.
- La cadena se recorre hasta la raíz.

### 5.4 Exento en facturas

- `Exento` es un monto separado.
- No forma parte de la base imponible.
- El total de la factura incluye la parte exenta.
- El egreso vinculado usa el total, no solo la base.

### 5.5 Validaciones generales

- Montos de ingresos y egresos mayores a 0.
- Comisiones de compañía entre 0 y 100.
- Niveles de asesor restringidos a Bronce, Plata, Oro y Diamante.
- Códigos de seguro únicos.
- Productos financieros activos sin duplicados por compañía, ramo, tipo y nombre.
- Concepto obligatorio en ingresos y egresos.
- Empresa emisora obligatoria en facturas.

### 5.6 Parseo de datos

`src/utils/parsers.py`:

- `parse_monto`: acepta `1,000.50`, `1.000,50`, `$1000`, `Bs.S 1000`, `USD 1000`.
- `parse_fecha`: acepta `DD/MM/AAAA`, `AAAA-MM-DD`, `DD-MM-AAAA`.
- `parse_porcentaje`: acepta 5, 10, 15 y 20 (usado por lógica heredada).
- `calcular_comision`: cálculo heredado para montos y porcentajes fijos.
- `format_monto`: formato `Bs.S 1,500.50`.

Nota: el cálculo actual de comisiones usa porcentajes libres de producto y nivel, no la restricción antigua 5/10/15/20.

---

## 6. Arquitectura

Flujo de dependencias:

```text
UI (CustomTkinter)
    -> Servicios (reglas de negocio)
        -> Repositorios (DAO)
            -> Modelos (SQLAlchemy)
                -> PostgreSQL
```

Capas:

1. **UI / Presentación** (`src/ui/`)
   - Vistas independientes por módulo.
   - Componentes reutilizables.
   - Tokens y tema visual.
   - No contiene SQL.

2. **Servicios** (`src/services/`)
   - Validaciones de negocio.
   - Cálculos.
   - Orquestación de transacciones.
   - OCR.
   - Conexión a base de datos.

3. **Repositorios** (`src/repositories/`)
   - Patrón DAO.
   - Consultas SQLAlchemy.
   - CRUD base.

4. **Modelos** (`src/models/`)
   - Entidades SQLAlchemy 2.0.
   - Relaciones y restricciones.

5. **Core** (`src/core/`)
   - Configuración centralizada.
   - Excepciones personalizadas.

### 6.1 Manejo de base de datos

`src/services/database.py`:

- `DatabaseService` crea el engine y la fábrica de sesiones.
- `session_scope()` abre, confirma y cierra la sesión.
- En error SQL, hace rollback y lanza `DatabaseOperationError`.
- En excepción de negocio, hace rollback y propaga la excepción original.
- `initialize_schema()` usa `Base.metadata.create_all()` y siembra categorías si faltan.
- `test_connection()` ejecuta `SELECT 1` con `text()`.

Importante: `create_all()` no altera tablas existentes. Para columnas nuevas en una base ya creada, usar Alembic.

### 6.2 Manejo de errores

Excepciones:

- `FinancialAppException`: base.
- `DatabaseConnectionError`.
- `DatabaseOperationError`.
- `OCRProcessingError`.
- `InvalidDataError`.
- `FileNotFoundError`.
- `ConfigurationError`.

La UI captura excepciones esperadas y muestra `messagebox` con el mensaje.

### 6.3 OCR local

- OpenCV convierte a gris, aplica umbral Otsu, mediana y denoising.
- Tesseract extrae texto con `--oem 3 --psm 6`.
- El parser busca patrones de total, IVA, exento, RFC, folio y fecha.
- No hay envío de imágenes ni texto a internet.

---

## 7. Estructura del proyecto

```text
Herramienta financiera/
├── .github/workflows/build.yml # Build matrix Windows/macOS/Linux
├── AGENTS.md                  # Contexto canónico para agentes
├── AGENTS_CONTEXT.md          # Espejo de compatibilidad
├── README.md                  # Documentación principal
├── main.py                    # Punto de entrada
├── requirements.txt           # Dependencias Python
├── requirements-packaging.txt # Dependencias para empaquetar
├── docker-compose.yml         # PostgreSQL local con Docker
├── Dockerfile                 # Imagen de la aplicación
├── alembic.ini                # Configuración de Alembic
├── .env                       # Configuración local (no versionar)
├── .env.example               # Ejemplo de configuración
├── run.sh                     # Lanzador Linux/macOS
├── run.bat                    # Lanzador Windows
├── alembic/
│   ├── env.py
│   └── versions/
│       ├── 3b5e55ad3f06_asesores_niveles_productos_financieros.py
│       ├── 7c1f9a2d4b6e_prima_usd_tasa_cambio_exento.py
│       ├── 9f3c2b7d1a4e_red_reclutamiento_diferenciales.py
│       └── 4d8e1f2a6c9b_empresas_activo_es_propia.py
├── assets/                    # Recursos estáticos
├── data/                      # Datos persistentes de PostgreSQL
├── docs/                      # Documentación adicional
├── scripts/
│   ├── build_desktop.py       # Empaqueta con PyInstaller para Windows/macOS/Linux
│   ├── setup_db.sh            # Crea rol, base y aplica esquema
│   └── generate_schema.py     # Regenera sql/schema.sql
├── sql/
│   └── schema.sql             # Esquema PostgreSQL generado
├── src/
│   ├── core/
│   │   ├── config.py
│   │   └── exceptions.py
│   ├── models/
│   │   ├── __init__.py
│   │   ├── empresa.py
│   │   ├── seguro.py
│   │   ├── vendedor.py
│   │   ├── historial_cambio_nivel.py
│   │   ├── producto_financiero.py
│   │   ├── venta.py
│   │   ├── comision_diferencial.py
│   │   ├── ingreso.py
│   │   ├── categoria_egreso.py
│   │   ├── egreso.py
│   │   ├── factura.py
│   │   └── factura_detalle.py
│   ├── repositories/
│   │   ├── base_repository.py
│   │   ├── empresa_repository.py
│   │   ├── seguro_repository.py
│   │   ├── vendedor_repository.py
│   │   ├── historial_cambio_nivel_repository.py
│   │   ├── producto_financiero_repository.py
│   │   ├── venta_repository.py
│   │   ├── ingreso_repository.py
│   │   ├── categoria_egreso_repository.py
│   │   ├── egreso_repository.py
│   │   └── factura_repository.py
│   ├── services/
│   │   ├── database.py
│   │   ├── venta_service.py
│   │   ├── ingreso_service.py
│   │   ├── egreso_service.py
│   │   ├── seguro_service.py
│   │   ├── vendedor_service.py
│   │   ├── empresa_service.py
│   │   ├── producto_financiero_service.py
│   │   ├── factura_service.py
│   │   ├── pdf_service.py
│   │   ├── reporte_service.py
│   │   └── ocr/
│   │       └── ocr_service.py
│   ├── ui/
│   │   ├── app.py
│   │   ├── components/
│   │   │   ├── charts.py
│   │   │   ├── sidebar.py
│   │   │   └── ui.py
│   │   ├── styles/
│   │   │   ├── tokens.py
│   │   │   └── theme.py
│   │   └── views/
│   │       ├── responsive.py
│   │       ├── comisiones_view.py
│   │       ├── empresas_view.py
│   │       ├── productos_financieros_view.py
│   │       ├── ocr_view.py
│   │       ├── ingresos_view.py
│   │       ├── egresos_view.py
│   │       ├── seguros_view.py
│   │       ├── reportes_view.py
│   │       └── vendedores_view.py
│   └── utils/
│       └── parsers.py
└── tests/
    ├── conftest.py
    ├── test_parsers.py
    ├── test_ocr_parsing.py
    ├── test_db_integration.py
    ├── test_empresa_service.py
    ├── test_pdf_generation.py
    ├── test_reporte_service.py
    └── test_portable_config.py
```

---

## 8. Modelo de datos

Base de datos: PostgreSQL.  
Esquema generado desde los modelos con `scripts/generate_schema.py`.

### 8.1 Tablas

| Tabla | Descripción |
|---|---|
| `empresas` | Compañías aseguradoras |
| `seguros` | Catálogo de seguros |
| `vendedores` | Asesores y vendedores |
| `historial_cambios_nivel` | Historial de cambios de nivel |
| `productos_financieros` | Productos y comisión de la compañía |
| `ventas` | Comisiones registradas |
| `comisiones_diferenciales` | Desglose de diferenciales por venta y asesor |
| `ingresos` | Historial de ingresos |
| `categorias_egreso` | Categorías de gastos |
| `egresos` | Registro de egresos |
| `facturas` | Datos de facturas y OCR |
| `factura_detalles` | Detalle de líneas de factura |

### 8.2 Campos principales

`empresas`:

- `id`
- `nombre` (único)
- `rfc`
- `direccion`
- `telefono`
- `email`
- `es_propia`
- `activo`
- `created_at`
- `updated_at`

`seguros`:

- `id`
- `codigo` (único)
- `nombre`
- `tipo`
- `empresa_id` (FK a `empresas`)
- `prima_base`
- `comision_porcentaje`
- `activo`
- `created_at`
- `updated_at`

`vendedores`:

- `id`
- `nombre`
- `apellido`
- `email`
- `telefono`
- `activo`
- `nivel`
- `porcentaje_nivel`
- `asesor_superior_id` (FK a `vendedores`, opcional)
- `created_at`

`historial_cambios_nivel`:

- `id`
- `asesor_id` (FK a `vendedores`)
- `nivel_anterior`
- `porcentaje_anterior`
- `nivel_nuevo`
- `porcentaje_nuevo`
- `motivo`
- `fecha_hora`

`productos_financieros`:

- `id`
- `compania_aseguradora`
- `nombre_producto`
- `ramo`
- `tipo`
- `comision_compania`
- `activo`
- `created_at`
- `updated_at`

`ventas`:

- `id`
- `vendedor_id` (FK a `vendedores`)
- `seguro_id` (FK a `seguros`, opcional)
- `producto_financiero_id` (FK a `productos_financieros`)
- `prima_total` (Bs.S)
- `prima_total_usd` (USD original, opcional)
- `moneda` (`BS` o `USD`)
- `tasa_cambio` (Bs.S por USD)
- `monto_venta` (Bs.S)
- `porcentaje_comision_compania`
- `nivel_asesor_nombre`
- `porcentaje_nivel_asesor`
- `porcentaje_efectivo_asesor`
- `porcentaje_comision`
- `monto_comision`
- `monto_comision_asesor`
- `fecha_venta`
- `numero_poliza`
- `observaciones`
- `created_at`

`comisiones_diferenciales`:

- `id`
- `venta_id` (FK a `ventas`)
- `asesor_id` (FK a `vendedores`, beneficiario)
- `asesor_inferior_id` (FK a `vendedores`, opcional)
- `nivel_asesor`
- `nivel_inferior`
- `porcentaje_nivel`
- `porcentaje_inferior`
- `porcentaje_diferencial`
- `monto`
- `created_at`

`ingresos`:

- `id`
- `tipo` (`venta`, `comision`, `comision_diferencial`, `otro`)
- `origen_id`
- `concepto`
- `monto`
- `fecha`
- `metodo_pago`
- `referencia`
- `observaciones`
- `created_at`

`categorias_egreso`:

- `id`
- `nombre` (único)
- `descripcion`
- `created_at`

`egresos`:

- `id`
- `categoria_id` (FK a `categorias_egreso`)
- `concepto`
- `monto`
- `fecha`
- `metodo_pago`
- `proveedor`
- `numero_factura`
- `comprobante_path`
- `observaciones`
- `created_at`

`facturas`:

- `id`
- `ruta_imagen`
- `monto_total`
- `iva`
- `exento`
- `base_imponible`
- `empresa_emisora`
- `fecha_factura`
- `numero_factura`
- `rfc_emisor`
- `conceptos_extraidos`
- `confianza_ocr`
- `usuario_editado`
- `egreso_id` (FK a `egresos`)
- `created_at`
- `updated_at`

`factura_detalles`:

- `id`
- `factura_id` (FK a `facturas`)
- `descripcion`
- `cantidad`
- `precio_unitario`
- `importe`
- `created_at`

### 8.3 Restricciones

- `ingresos.monto > 0`.
- `egresos.monto > 0`.
- `empresas.nombre` único.
- `seguros.codigo` único.
- `categorias_egreso.nombre` único.
- FK de `ventas.vendedor_id` con `ON DELETE RESTRICT`.
- FK de `ventas.seguro_id` con `ON DELETE RESTRICT`.
- FK de `ventas.producto_financiero_id` con `ON DELETE RESTRICT`.
- FK de `vendedores.asesor_superior_id` con `ON DELETE SET NULL`.
- FK de `comisiones_diferenciales.venta_id` con `ON DELETE CASCADE`.
- FK de `comisiones_diferenciales.asesor_id` con `ON DELETE RESTRICT`.
- FK de `comisiones_diferenciales.asesor_inferior_id` con `ON DELETE SET NULL`.
- Unicidad de `comisiones_diferenciales` por `(venta_id, asesor_id)`.
- `comisiones_diferenciales.monto > 0`.
- `comisiones_diferenciales.porcentaje_diferencial > 0`.
- FK de `historial_cambios_nivel.asesor_id` con `ON DELETE CASCADE`.
- FK de `factura_detalles.factura_id` con `ON DELETE CASCADE`.
- FK de `egresos.categoria_id` con `ON DELETE SET NULL`.
- FK de `seguros.empresa_id` con `ON DELETE SET NULL`.
- FK de `facturas.egreso_id` con `ON DELETE SET NULL`.

### 8.4 Índices

- `idx_empresas_activo`
- `idx_ventas_vendedor_id`
- `idx_ventas_seguro_id`
- `idx_ventas_fecha_venta`
- `idx_ingresos_fecha`
- `idx_ingresos_tipo`
- `idx_egresos_fecha`
- `idx_egresos_categoria_id`
- `idx_facturas_fecha_factura`
- `idx_seguros_empresa_id`
- `idx_seguros_codigo`
- `idx_vendedores_activo`
- `idx_vendedores_asesor_superior_id`
- `idx_comisiones_diferenciales_venta_id`
- `idx_comisiones_diferenciales_asesor_id`

### 8.5 Datos iniciales

Categorías de egreso:

- Oficina
- Transporte
- Comunicaciones
- Servicios
- Software
- Impuestos
- Publicidad
- Otros

Se insertan con `ON CONFLICT (nombre) DO NOTHING`.

---

## 9. Migraciones y esquema

Herramientas:

- Alembic para migraciones incrementales.
- `scripts/generate_schema.py` para regenerar `sql/schema.sql` desde los modelos.
- `scripts/setup_db.sh` para crear rol, base y aplicar el esquema.

Revisiones:

| Revisión | Descripción |
|---|---|
| `3b5e55ad3f06` | Esquema inicial: asesores, niveles y productos financieros |
| `7c1f9a2d4b6e` | Prima USD, moneda, tasa de cambio y monto exento |
| `9f3c2b7d1a4e` | Red de reclutamiento y comisiones diferenciales |
| `4d8e1f2a6c9b` | Empresas: `activo`, `es_propia` e índice de activo |

Revisión actual: `4d8e1f2a6c9b` (head).

La migración `7c1f9a2d4b6e` agrega:

- `ventas.prima_total_usd`
- `ventas.moneda` (`VARCHAR(3)`, default `'BS'`, no nulo)
- `ventas.tasa_cambio`
- `facturas.exento`

La migración `9f3c2b7d1a4e` agrega:

- `vendedores.asesor_superior_id` con FK auto-referencial `ON DELETE SET NULL`.
- Índice `idx_vendedores_asesor_superior_id`.
- Tabla `comisiones_diferenciales`.
- Índices `idx_comisiones_diferenciales_venta_id` e `idx_comisiones_diferenciales_asesor_id`.

La migración `4d8e1f2a6c9b` agrega:

- `empresas.es_propia` (booleano, default `false`).
- `empresas.activo` (booleano, default `true`).
- Índice `idx_empresas_activo`.

Comandos:

```bash
.venv/bin/alembic current
.venv/bin/alembic upgrade head
.venv/bin/alembic downgrade -1
```

Nota sobre bases creadas con `schema.sql`:

- `schema.sql` no crea `alembic_version`.
- Si el esquema ya existe y coincide con la revisión inicial, se puede marcar la base y luego aplicar migraciones:

```bash
.venv/bin/alembic stamp 3b5e55ad3f06
.venv/bin/alembic upgrade head
```

Esto ya se aplicó en la base local actual.

Advertencia: `sql/schema.sql` y `scripts/setup_db.sh` son destructivos porque hacen `DROP TABLE` y recrean el esquema. Hacer respaldo antes de usarlos sobre datos reales.

Regenerar esquema:

```bash
.venv/bin/python scripts/generate_schema.py
```

---

## 10. Configuración y entorno

Archivo `.env`:

```env
DB_HOST=localhost
DB_PORT=5432
DB_NAME=financiera_db
DB_USER=financiera_user
DB_PASSWORD=financiera_password

TESSERACT_CMD=tesseract
OCR_LANG=spa+eng

APP_NAME=Herramienta Financiera - Corretaje de Seguros
APP_VERSION=1.0.0
DEBUG=False

FINANCIERA_DB_MODE=postgresql
APP_DATA_DIR=/ruta/opcional/datos
DB_PATH=/ruta/opcional/financiera.db
```

En el paquete de escritorio `FINANCIERA_DB_MODE` default es `sqlite`, la base se crea sola y los archivos se guardan en un directorio de usuario. `APP_DATA_DIR` y `DB_PATH` permiten cambiar esa ubicación sin tocar el código.

Configuración adicional en `src/core/config.py`:

- `OCR_CONFIDENCE_THRESHOLD` (default 60.0).
- `WINDOW_WIDTH` (default 1320).
- `WINDOW_HEIGHT` (default 720).
- `MIN_WIDTH` (default 1040).
- `MIN_HEIGHT` (default 620).

URL de base de datos:

```text
postgresql+psycopg2://financiera_user:financiera_password@localhost:5432/financiera_db
sqlite:////ruta/opcional/financiera.db
```

---

## 11. Instalación y ejecución

Requisitos:

- Python 3.10+.
- PostgreSQL local o Docker.
- Tesseract OCR y paquete de español para OCR real.

Inicio rápido:

```bash
cd "/home/vixt0/Projects/Herramienta financiera"
./scripts/setup_db.sh
./run.sh
```

Con Docker:

```bash
./scripts/setup_db.sh --docker
```

Docker Compose directo:

```bash
docker compose up -d postgres
```

Instalación manual:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

Windows:

```bat
run.bat
```

Tests:

```bash
.venv/bin/python -m pytest tests/ -q
```

Compilación:

```bash
.venv/bin/python -m compileall -q src
```

Formato y lint:

```bash
black src/
flake8 src/
mypy src/
```

Empaquetado de escritorio:

```bash
.venv/bin/pip install -r requirements-packaging.txt
.venv/bin/python scripts/build_desktop.py
```

El script detecta Tesseract y `tessdata` en el sistema, los copia dentro del paquete y genera `dist/HerramientaFinanciera-1.0.0-<so>.zip`. En Linux el artefacto es un ejecutable directo con `Iniciar.sh`; en macOS un `.app`; en Windows un `.exe` con `Iniciar.bat`. En macOS la firma ad-hoc es best-effort y no falla el build; si Gatekeeper bloquea la app descargada, se abre con clic derecho → Abrir o se quita `com.apple.quarantine`. El build de macOS también copia el paquete `cv2` completo a `Contents/Resources/cv2` y `Contents/Frameworks/cv2` para evitar `recursion is detected during loading of "cv2" binary extensions`. Los binarios de Windows y macOS deben generarse en runners de esos sistemas; el workflow `.github/workflows/build.yml` hace la matriz completa.

Verificar base de datos:

```bash
PGPASSWORD=financiera_password psql -h localhost -U financiera_user -d financiera_db -c "\dt"
PGPASSWORD=financiera_password psql -h localhost -U financiera_user -d financiera_db -c "\d ventas"
PGPASSWORD=financiera_password psql -h localhost -U financiera_user -d financiera_db -c "SELECT version_num FROM alembic_version;"
```

---

## 12. Interfaz y diseño

Diseño: "Libro de corretaje".

- Fondo papel: `#F3EEE4`.
- Panel: `#FBF8F2`.
- Panel alterno: `#F6F1E6`.
- Tinta: `#241F1A`.
- Acento oxblood: `#8A3324`.
- Profundidad solo con filetes, sin sombras.
- Importes siempre en fuente monoespaciada.
- Metales solo en niveles: Bronce, Plata, Oro, Diamante.

Navegación:

- Rail lateral de 240 px.
- Grupos: Operación, Análisis, Catálogo, Registro.
- Estado de base de datos en el pie.

Vistas:

- Comisiones.
- Facturas OCR.
- Ingresos.
- Egresos.
- Reportes.
- Empresas.
- Productos Financieros.
- Catálogo de Seguros.
- Asesores.

Responsive:

- `ResponsiveView.COMPACT_THRESHOLD = 880`.
- Wide: paneles lado a lado.
- Compact: paneles apilados.
- Tablas con scroll vertical y horizontal.
- Formularios con scroll interno en compacto.

Ventana:

- Tamaño inicial 1320x720, acotado a la pantalla.
- Mínimo 1040x620.

---

## 13. Pruebas

Archivos:

- `tests/test_parsers.py`
- `tests/test_ocr_parsing.py`
- `tests/test_db_integration.py`
- `tests/test_empresa_service.py`
- `tests/test_pdf_generation.py`
- `tests/test_reporte_service.py`
- `tests/test_portable_config.py`

Cobertura actual:

- Parseo de montos, fechas, porcentajes y formato.
- Parseo OCR de total, IVA, exento, RFC, folio y fecha.
- Integración con SQLite para ventas, ingresos, egresos, facturas y seguros.
- Conversión USD a Bs.S y persistencia de tasa.
- Factura con monto exento.
- Validaciones de montos, códigos duplicados y niveles.
- Cadena Diamante→Oro→Plata con diferenciales e ingresos automáticos.
- Niveles iguales en la cadena no generan diferencial.
- Rechazo de ciclos al cambiar asesor superior.
- CRUD de empresas, RIF obligatorio, firma propia única y bloqueo de borrado con seguros.
- Generación local de recibo y reporte de comisiones en PDF con ReportLab.
- Reportes: rangos y buckets semanal/mensual/anual, resumen general, ingresos y egresos con conversión USD, métricas históricas por asesor y tasa de referencia.
- Modo portable: URL SQLite derivada de `APP_DATA_DIR` y creación automática del esquema.

Resultado actual: 69/69.

Comando:

```bash
.venv/bin/python -m pytest tests/ -q
```

Smoke test de UI:

- Se puede ejecutar con `xvfb-run` en entornos sin pantalla.
- Verifica que la ventana principal y las vistas se construyan.
- No está incluido como archivo permanente en el repositorio.

---

## 14. Limitaciones conocidas y tareas pendientes

Limitaciones actuales:

- Docker no está instalado en el entorno de desarrollo actual.
- En la mayoría de módulos no hay edición ni borrado en la UI; Empresas sí lo permite.
- No hay exportación a Excel de los reportes.
- No hay pruebas automatizadas de UI dentro del repositorio.
- El OCR depende de la calidad de la imagen y de Tesseract incluido en el paquete.
- Los binarios de Windows y macOS se generan en runners de esos sistemas; no se pueden compilar desde Linux.
- `setup_db.sh` y `schema.sql` son destructivos.

Tareas pendientes priorizadas:

1. Edición y borrado de ingresos, egresos, asesores, productos y seguros.
2. Exportación a Excel de los reportes.
3. Estadísticas por asesor acotadas al período (hoy son totales históricos).
4. Pruebas de UI automatizadas.
5. Validaciones de formulario más finas, máscaras de fecha y monto.
6. Accesibilidad: foco visible y navegación por teclado.

---

## 15. Convenciones para agentes

Al modificar el proyecto:

1. Leer este documento y el módulo afectado antes de editar.
2. Respetar la arquitectura por capas.
3. No acceder a la base de datos desde la UI.
4. Usar SQLAlchemy 2.0 con `Mapped` y `mapped_column`.
5. Implementar lógica de negocio en servicios, no en vistas.
6. Reutilizar repositorios existentes antes de crear consultas nuevas.
7. Usar `InvalidDataError` para validaciones de negocio.
8. Mantener los importes en Bs.S en la UI; aceptar USD solo donde se solicite.
9. Mantener el OCR 100% local.
10. No introducir dependencias sin revisar `requirements.txt`.
11. No hardcodear rutas; usar `pathlib.Path`.
12. No commitear `.env` ni secretos.
13. No commitear cambios sin pedido explícito del usuario.
14. Actualizar `AGENTS.md` y `AGENTS_CONTEXT.md` tras cambios significativos.
15. Ejecutar tests y `compileall` antes de dar una tarea por terminada.
16. Si se agrega una columna, actualizar modelo, migración y `sql/schema.sql`.
17. Si se cambia la UI, verificar modo wide y compact.
18. Si se cambia una regla de cálculo, agregar o actualizar tests.

---

## 16. Comandos rápidos

```bash
# Activar entorno
source .venv/bin/activate

# Ejecutar aplicación
./run.sh

# Tests
.venv/bin/python -m pytest tests/ -q

# Compilar
.venv/bin/python -m compileall -q src

# Estado de migraciones
.venv/bin/alembic current

# Aplicar migraciones
.venv/bin/alembic upgrade head

# Empaquetar escritorio
.venv/bin/pip install -r requirements-packaging.txt
.venv/bin/python scripts/build_desktop.py

# Regenerar esquema
.venv/bin/python scripts/generate_schema.py

# Crear base local
./scripts/setup_db.sh

# Crear base con Docker
./scripts/setup_db.sh --docker

# Ver tablas
PGPASSWORD=financiera_password psql -h localhost -U financiera_user -d financiera_db -c "\dt"
```

---

## 17. Historial de cambios relevantes

- 2026-10-18: estructura base, configuración, modelos, repositorios y UI inicial.
- 2026-10-23: asesores con niveles, productos financieros, migración inicial.
- 2026-10-24: esquema PostgreSQL, scripts de setup y generación de esquema.
- 2026-11-04: sincronización de base local, montos en Bs.S, parsers.
- 2026-11-05: prima USD, checkboxes de moneda, tasa del día persistida, tasa en recibo, monto exento en facturas OCR, migración `7c1f9a2d4b6e`, 43 tests.
- 2026-11-07: red de reclutamiento con `asesor_superior_id`, árbol de asesores, comisiones diferenciales, ingresos automáticos, migración `9f3c2b7d1a4e`, 46 tests.
- 2026-11-08: vista de Empresas con firma propia, `es_propia`/`activo`, combos dinámicos en Seguros y Productos, PDF de recibos y reportes de comisiones con ReportLab, migración `4d8e1f2a6c9b`.
- 2026-11-08: apartado Reportes con período semanal/mensual/anual, tasa de referencia, tablero general, detalle de ingresos/egresos en Bs.S y USD, métricas por asesor y gráficas en `tk.Canvas` sin dependencias externas, 67 tests.
- 2026-11-26: modo portable con SQLite embebida, empaquetado PyInstaller onedir para Windows/macOS/Linux con Tesseract incluido, `--selftest`, workflow de build matrix y 69 tests.

---

## 18. Nota final

Este documento describe el estado real del código al 2026-11-26. Si el código y este documento difieren, el código es la fuente de verdad para el comportamiento, pero la discrepancia debe corregirse en la siguiente sesión.
