-- ============================================================
-- Herramienta Financiera - Corretaje de Seguros
-- Esquema PostgreSQL generado automaticamente desde los modelos
-- (src/models/*.py). NO editar a mano: regenerar con
--   .venv/bin/python scripts/generate_schema.py
-- ============================================================

-- Reinicio limpio (DESTRUCTIVO: elimina los datos existentes)
BEGIN;
DROP TABLE IF EXISTS factura_detalles CASCADE;
DROP TABLE IF EXISTS comisiones_diferenciales CASCADE;
DROP TABLE IF EXISTS ventas CASCADE;
DROP TABLE IF EXISTS facturas CASCADE;
DROP TABLE IF EXISTS seguros CASCADE;
DROP TABLE IF EXISTS historial_cambios_nivel CASCADE;
DROP TABLE IF EXISTS egresos CASCADE;
DROP TABLE IF EXISTS vendedores CASCADE;
DROP TABLE IF EXISTS productos_financieros CASCADE;
DROP TABLE IF EXISTS ingresos CASCADE;
DROP TABLE IF EXISTS empresas CASCADE;
DROP TABLE IF EXISTS categorias_egreso CASCADE;

-- Tablas
CREATE TABLE categorias_egreso (
	id SERIAL NOT NULL, 
	nombre VARCHAR(100) NOT NULL, 
	descripcion VARCHAR(200) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now(), 
	PRIMARY KEY (id), 
	UNIQUE (nombre)
);

CREATE TABLE empresas (
	id SERIAL NOT NULL, 
	nombre VARCHAR(200) NOT NULL, 
	rfc VARCHAR(20), 
	direccion VARCHAR(500), 
	telefono VARCHAR(20), 
	email VARCHAR(100), 
	es_propia BOOLEAN DEFAULT 'false' NOT NULL, 
	activo BOOLEAN DEFAULT 'true' NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now(), 
	updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now(), 
	PRIMARY KEY (id), 
	UNIQUE (nombre)
);

CREATE TABLE ingresos (
	id SERIAL NOT NULL, 
	tipo VARCHAR(50) NOT NULL, 
	origen_id INTEGER, 
	concepto VARCHAR(200) NOT NULL, 
	monto DECIMAL(15, 2) NOT NULL, 
	fecha DATE NOT NULL DEFAULT CURRENT_DATE, 
	metodo_pago VARCHAR(50), 
	referencia VARCHAR(100), 
	observaciones TEXT, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now(), 
	PRIMARY KEY (id), 
	CONSTRAINT check_ingreso_monto_positivo CHECK (monto > 0)
);

CREATE TABLE productos_financieros (
	id SERIAL NOT NULL, 
	compania_aseguradora VARCHAR(200) NOT NULL, 
	nombre_producto VARCHAR(200), 
	ramo VARCHAR(150) NOT NULL, 
	tipo VARCHAR(50) NOT NULL, 
	comision_compania DECIMAL(5, 2) NOT NULL, 
	activo BOOLEAN NOT NULL DEFAULT true, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now(), 
	updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now(), 
	PRIMARY KEY (id)
);

CREATE TABLE vendedores (
	id SERIAL NOT NULL, 
	nombre VARCHAR(100) NOT NULL, 
	apellido VARCHAR(100) NOT NULL, 
	email VARCHAR(100), 
	telefono VARCHAR(20), 
	activo BOOLEAN NOT NULL DEFAULT true, 
	nivel VARCHAR(20) NOT NULL, 
	porcentaje_nivel DECIMAL(5, 2) NOT NULL, 
	asesor_superior_id INTEGER, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now(), 
	PRIMARY KEY (id), 
	FOREIGN KEY(asesor_superior_id) REFERENCES vendedores (id) ON DELETE SET NULL
);

CREATE TABLE egresos (
	id SERIAL NOT NULL, 
	categoria_id INTEGER, 
	concepto VARCHAR(200) NOT NULL, 
	monto DECIMAL(15, 2) NOT NULL, 
	fecha DATE NOT NULL DEFAULT CURRENT_DATE, 
	metodo_pago VARCHAR(50), 
	proveedor VARCHAR(200), 
	numero_factura VARCHAR(100), 
	comprobante_path VARCHAR(500), 
	observaciones TEXT, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now(), 
	PRIMARY KEY (id), 
	CONSTRAINT check_egreso_monto_positivo CHECK (monto > 0), 
	FOREIGN KEY(categoria_id) REFERENCES categorias_egreso (id) ON DELETE SET NULL
);

CREATE TABLE historial_cambios_nivel (
	id SERIAL NOT NULL, 
	asesor_id INTEGER NOT NULL, 
	nivel_anterior VARCHAR(20) NOT NULL, 
	porcentaje_anterior DECIMAL(5, 2) NOT NULL, 
	nivel_nuevo VARCHAR(20) NOT NULL, 
	porcentaje_nuevo DECIMAL(5, 2) NOT NULL, 
	motivo TEXT, 
	fecha_hora TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(asesor_id) REFERENCES vendedores (id) ON DELETE CASCADE
);

CREATE TABLE seguros (
	id SERIAL NOT NULL, 
	codigo VARCHAR(50), 
	nombre VARCHAR(200) NOT NULL, 
	tipo VARCHAR(100), 
	empresa_id INTEGER, 
	prima_base DECIMAL(15, 2), 
	comision_porcentaje DECIMAL(5, 2), 
	activo BOOLEAN NOT NULL DEFAULT true, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now(), 
	updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now(), 
	PRIMARY KEY (id), 
	UNIQUE (codigo), 
	FOREIGN KEY(empresa_id) REFERENCES empresas (id) ON DELETE SET NULL
);

CREATE TABLE facturas (
	id SERIAL NOT NULL, 
	ruta_imagen VARCHAR(500), 
	monto_total DECIMAL(15, 2), 
	iva DECIMAL(15, 2), 
	exento DECIMAL(15, 2), 
	base_imponible DECIMAL(15, 2), 
	empresa_emisora VARCHAR(200), 
	fecha_factura DATE DEFAULT CURRENT_DATE, 
	numero_factura VARCHAR(100), 
	rfc_emisor VARCHAR(20), 
	conceptos_extraidos TEXT, 
	confianza_ocr DECIMAL(5, 2), 
	usuario_editado BOOLEAN NOT NULL DEFAULT false, 
	egreso_id INTEGER, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now(), 
	updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now(), 
	PRIMARY KEY (id), 
	FOREIGN KEY(egreso_id) REFERENCES egresos (id) ON DELETE SET NULL
);

CREATE TABLE ventas (
	id SERIAL NOT NULL, 
	vendedor_id INTEGER NOT NULL, 
	seguro_id INTEGER, 
	producto_financiero_id INTEGER, 
	prima_total DECIMAL(15, 2) NOT NULL, 
	prima_total_usd DECIMAL(15, 2), 
	moneda VARCHAR(3) DEFAULT 'BS' NOT NULL, 
	tasa_cambio DECIMAL(15, 4), 
	monto_venta DECIMAL(15, 2) NOT NULL, 
	porcentaje_comision_compania DECIMAL(5, 2), 
	nivel_asesor_nombre VARCHAR(20), 
	porcentaje_nivel_asesor DECIMAL(5, 2), 
	porcentaje_efectivo_asesor DECIMAL(7, 4), 
	porcentaje_comision DECIMAL(7, 4) NOT NULL, 
	monto_comision DECIMAL(15, 2) NOT NULL, 
	monto_comision_asesor DECIMAL(15, 2), 
	fecha_venta DATE NOT NULL DEFAULT CURRENT_DATE, 
	numero_poliza VARCHAR(100), 
	observaciones TEXT, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now(), 
	PRIMARY KEY (id), 
	FOREIGN KEY(vendedor_id) REFERENCES vendedores (id) ON DELETE RESTRICT, 
	FOREIGN KEY(seguro_id) REFERENCES seguros (id) ON DELETE RESTRICT, 
	FOREIGN KEY(producto_financiero_id) REFERENCES productos_financieros (id) ON DELETE RESTRICT
);

CREATE TABLE comisiones_diferenciales (
	id SERIAL NOT NULL, 
	venta_id INTEGER NOT NULL, 
	asesor_id INTEGER NOT NULL, 
	asesor_inferior_id INTEGER, 
	nivel_asesor VARCHAR(20) NOT NULL, 
	nivel_inferior VARCHAR(20) NOT NULL, 
	porcentaje_nivel DECIMAL(5, 2) NOT NULL, 
	porcentaje_inferior DECIMAL(5, 2) NOT NULL, 
	porcentaje_diferencial DECIMAL(7, 4) NOT NULL, 
	monto DECIMAL(15, 2) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now(), 
	PRIMARY KEY (id), 
	CONSTRAINT uq_comisiones_diferenciales_venta_asesor UNIQUE (venta_id, asesor_id), 
	CONSTRAINT check_diferencial_monto_positivo CHECK (monto > 0), 
	CONSTRAINT check_diferencial_porcentaje_positivo CHECK (porcentaje_diferencial > 0), 
	FOREIGN KEY(venta_id) REFERENCES ventas (id) ON DELETE CASCADE, 
	FOREIGN KEY(asesor_id) REFERENCES vendedores (id) ON DELETE RESTRICT, 
	FOREIGN KEY(asesor_inferior_id) REFERENCES vendedores (id) ON DELETE SET NULL
);

CREATE TABLE factura_detalles (
	id SERIAL NOT NULL, 
	factura_id INTEGER NOT NULL, 
	descripcion VARCHAR(300), 
	cantidad DECIMAL(10, 2), 
	precio_unitario DECIMAL(15, 2), 
	importe DECIMAL(15, 2), 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now(), 
	PRIMARY KEY (id), 
	FOREIGN KEY(factura_id) REFERENCES facturas (id) ON DELETE CASCADE
);

-- Indices adicionales de rendimiento
CREATE INDEX IF NOT EXISTS idx_empresas_activo ON empresas (activo);
CREATE INDEX IF NOT EXISTS idx_ventas_vendedor_id ON ventas (vendedor_id);
CREATE INDEX IF NOT EXISTS idx_ventas_seguro_id ON ventas (seguro_id);
CREATE INDEX IF NOT EXISTS idx_ventas_fecha_venta ON ventas (fecha_venta);
CREATE INDEX IF NOT EXISTS idx_ingresos_fecha ON ingresos (fecha);
CREATE INDEX IF NOT EXISTS idx_ingresos_tipo ON ingresos (tipo);
CREATE INDEX IF NOT EXISTS idx_egresos_fecha ON egresos (fecha);
CREATE INDEX IF NOT EXISTS idx_egresos_categoria_id ON egresos (categoria_id);
CREATE INDEX IF NOT EXISTS idx_facturas_fecha_factura ON facturas (fecha_factura);
CREATE INDEX IF NOT EXISTS idx_seguros_empresa_id ON seguros (empresa_id);
CREATE INDEX IF NOT EXISTS idx_seguros_codigo ON seguros (codigo);
CREATE INDEX IF NOT EXISTS idx_vendedores_activo ON vendedores (activo);
CREATE INDEX IF NOT EXISTS idx_vendedores_asesor_superior_id ON vendedores (asesor_superior_id);
CREATE INDEX IF NOT EXISTS idx_comisiones_diferenciales_venta_id ON comisiones_diferenciales (venta_id);
CREATE INDEX IF NOT EXISTS idx_comisiones_diferenciales_asesor_id ON comisiones_diferenciales (asesor_id);

-- Datos iniciales: categorias de egreso
INSERT INTO categorias_egreso (nombre, descripcion) VALUES
    ('Oficina', 'Gastos de papelería, útiles de oficina'),
    ('Transporte', 'Gasolina, viáticos, transporte'),
    ('Comunicaciones', 'Teléfono, internet'),
    ('Servicios', 'Agua, luz, renta'),
    ('Software', 'Licencias, herramientas'),
    ('Impuestos', 'IVA, ISR, otros impuestos'),
    ('Publicidad', 'Marketing y publicidad'),
    ('Otros', 'Gastos diversos')
ON CONFLICT (nombre) DO NOTHING;

COMMIT;
