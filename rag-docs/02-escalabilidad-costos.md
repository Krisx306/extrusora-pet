# FilarPET - Escalabilidad y Costos

## Presupuesto de Componentes

### Hardware del Prototipo

| Componente | Cantidad | Precio unitario (COP) | Total (COP) | Fuente |
|---|---|---|---|---|
| ESP32-S3 DevKit | 1 | 45.000 | 45.000 | MercadoLibre Colombia |
| Termocupla tipo K + MAX6675 | 2 | 18.000 | 36.000 | MercadoLibre Colombia |
| Sensor optico HC-020K | 1 | 12.000 | 12.000 | MercadoLibre Colombia |
| Encoder rotativo HW-040 | 1 | 8.000 | 8.000 | MercadoLibre Colombia |
| LCD 16x2 I2C (PCF8574) | 1 | 15.000 | 15.000 | MercadoLibre Colombia |
| Driver DM542 | 1 | 85.000 | 85.000 | MercadoLibre Colombia |
| Motor Nema 23 (2.5 A) | 1 | 120.000 | 120.000 | MercadoLibre Colombia |
| Modulo rele 2 canales | 1 | 10.000 | 10.000 | MercadoLibre Colombia |
| Resistencia de calefaccion 200W (x2) | 2 | 35.000 | 70.000 | MercadoLibre Colombia |
| Optoacoplador PS2501-4 | 1 | 5.000 | 5.000 | MercadoLibre Colombia |
| Transistor PN2222 | 2 | 1.000 | 2.000 | MercadoLibre Colombia |
| Fuente 24V 10A | 1 | 55.000 | 55.000 | MercadoLibre Colombia |
| Fuente 5V 2A (ESP32) | 1 | 15.000 | 15.000 | MercadoLibre Colombia |
| Cables, conectores, protoboard | 1 | 25.000 | 25.000 | MercadoLibre Colombia |
| Gabinete / caja metalica | 1 | 40.000 | 40.000 | Ferreteria local |
| **Subtotal hardware** | | | **543.000** | |

### Software y Servicios

| Servicio | Costo mensual (COP) | Costo anual (COP) | Notas |
|---|---|---|---|
| Render (Flask app, plan gratuito) | 0 | 0 | Tier gratuito con cold start |
| broker.hivemq.com (MQTT publico) | 0 | 0 | Sin autenticacion, gratuito |
| Docker local (InfluxDB+Telegraf+Grafana+N8N+Flowise) | 0 | 0 | Ejecutado en PC local |
| Internet (red WiFi del laboratorio) | 0 | 0 | Infraestructura existente |
| **Subtotal software mensual** | **0** | **0** | |

### Costo Total del Prototipo
- **Hardware**: 543.000 COP (aproximadamente 130 USD a tasa de 4.200 COP/USD)
- **Software**: 0 COP (todo gratuito/open source)
- **Total**: 543.000 COP

## Calculo de Escalabilidad

### Escenario Actual (1 extrusora)

| Parametro | Valor |
|---|---|
| Dispositivos ESP32 | 1 |
| Variables por dispositivo | 7 (temp1, temp2, rpm, frecuencia, histeresis, temp_obj1, temp_obj2) |
| Variables de estado | 12 (motor, cal1, cal2, zona1, zona2, velocidad, estado_motor, sentido, alarma1, alarma2, temp_obj1, temp_obj2) |
| Frecuencia de muestreo | 1 publicacion cada 3 segundos |
| Publicaciones por minuto | 20 (sensores) + 20 (estado) = 40 |
| Publicaciones por dia | 57.600 |
| Tamano promedio por mensaje JSON | 120 bytes |
| Volumen diario | 57.600 x 120 = 6.912.000 bytes = 6,6 MB |
| Volumen mensual (30 dias) | 198 MB |
| Retencion de datos | 30 dias en InfluxDB |

### Escenario Escalado (10 extrusoras)

| Parametro | Valor |
|---|---|
| Dispositivos ESP32 | 10 |
| Variables totales | 19 x 10 = 190 |
| Publicaciones por dia | 57.600 x 10 = 576.000 |
| Tamano por mensaje | 120 bytes |
| Volumen diario | 576.000 x 120 = 69.120.000 bytes = 65,9 MB |
| Volumen mensual | 1,98 GB |
| Volumen anual (sin compresion) | 23,7 GB |

### Escenario Escalado (50 extrusoras)

| Parametro | Valor |
|---|---|
| Dispositivos ESP32 | 50 |
| Publicaciones por dia | 57.600 x 50 = 2.880.000 |
| Volumen diario | 2.880.000 x 120 = 345.600.000 bytes = 329,6 MB |
| Volumen mensual | 9,89 GB |
| Volumen anual | 118,6 GB |

### Recursos de Infraestructura para Escalar

| Escala | MQTT Broker | Base de datos | Servidor web | Costo mensual estimado (COP) |
|---|---|---|---|---|
| 1 extrusora | HiveMQ publico (gratis) | Docker local | Render gratis | 0 |
| 10 extrusoras | EMQX Cloud Basic (gratis hasta 1M msgs/mes) | InfluxDB Cloud Free (hasta 2 buckets) | Render Starter | 85.000 |
| 50 extrusoras | EMQX Cloud Standard | InfluxDB Cloud (uso pago) | AWS EC2 t3.medium | 420.000 |
| 100 extrusoras | Mosquitto dedicado en VPS | InfluxDB Enterprise | AWS EC2 t3.large + RDS | 840.000 |

### Consideraciones de Escalabilidad
1. **MQTT Broker**: El broker publico HiveMQ soporta el prototipo, pero no es adecuado para produccion (sin autenticacion, sin QoS garantizado). Para 10+ dispositivos se recomienda EMQX Cloud o Mosquitto dedicado.
2. **InfluxDB**: Con retencion de 30 dias y compresion TSM (Time Structured Merge Tree), InfluxDB comprime los datos hasta 10x, reduciendo el almacenamiento real.
3. **Grafana**: Soporta multiples dashboards y usuarios sin incremento significativo de recursos.
4. **Red**: Cada ESP32 requiere aproximadamente 1,5 KB/s de ancho de banda para MQTT. 50 dispositivos necesitan 75 KB/s, manejable en cualquier red.

## Modelo Canvas

### 1. Segmento de Clientes
- Talleres de impresion 3D en Colombia que buscan reducir costos de filamento.
- Emprendedores de reciclaje de plastico PET.
- Instituciones educativas con programas de ingenieria y sostenibilidad.
- Fabricantes de filamento artesanal.

### 2. Propuesta de Valor
- Sistema de extrusion inteligente y monitoreado que convierte botellas PET recicladas en filamento de impresion 3D de 1.75 mm.
- Control de temperatura preciso en dos zonas con monitoreo remoto.
- Dashboard web accesible desde cualquier dispositivo.
- Historico de datos para control de calidad.
- Costo de hardware inferior a 600.000 COP con software 100% gratuito.

### 3. Canales
- Repositorio GitHub open source (github.com/Krisx306/extrusora-pet).
- Documentacion tecnica y guia de montaje.
- Demostraciones en ferias de tecnologia y reciclaje.
- Redes sociales y comunidades de impresion 3D.

### 4. Relacion con el Cliente
- Soporte tecnico por GitHub Issues.
- Documentacion RAG consultable (Flowise).
- Comunidad de usuarios y contribuidores.

### 5. Fuentes de Ingreso
- Venta de kits de ensamblaje (hardware preconfigurado).
- Servicios de instalacion y capacitacion.
- Soporte tecnico premium.
- Venta de filamento PET reciclado producido.

### 6. Recursos Clave
- Diseno de hardware y firmware open source.
- Infraestructura cloud (Render, MQTT publico).
- Conocimiento tecnico del equipo (control, IoT, IA).
- Red de proveedores de componentes electronicos en Colombia.

### 7. Actividades Clave
- Desarrollo y mantenimiento del firmware y la plataforma web.
- Pruebas de calidad del filamento producido.
- Documentacion tecnica y manuales de usuario.
- Investigacion de mejoras (control PID, medicion de diametro).

### 8. Alianzas Clave
- Proveedores de componentes electronicos (MercadoLibre, importadores).
- Cooperativas de reciclaje de PET.
- Universidades y centros de investigacion.
- Comunidad open source de impresion 3D (RepRap, Precious Plastic).

### 9. Estructura de Costos
- Hardware por unidad: 543.000 COP.
- Infraestructura cloud: 0 COP (prototipo), 85.000-840.000 COP (produccion).
- Mano de obra de ensamblaje: 150.000 COP por unidad.
- Logistica y distribucion: variable segun ubicacion.

## Sostenibilidad

### Impacto Ambiental
- Cada extrusora puede procesar aproximadamente 2 kg de PET reciclado por hora.
- En una jornada de 8 horas, una extrusora procesa 16 kg de botellas PET.
- Esto equivale a aproximadamente 500 botellas PET de 600 ml por dia.
- En un mes (22 dias laborales): 11.000 botellas PET recicladas.

### Mejoras Futuras
1. Control PID para mayor precision termica.
2. Sensor de diametro del filamento (encoder optico) para retroalimentacion en lazo cerrado.
3. Interfaz tactil (pantalla TFT) en lugar de LCD 16x2.
4. Almacenamiento local en tarjeta SD como respaldo si se pierde WiFi.
5. Autenticacion MQTT con TLS para entornos de produccion.
6. App movil nativa para Android/iOS.

### Limitaciones Actuales
1. El broker MQTT publico no ofrece garantias de disponibilidad ni seguridad.
2. El control ON-OFF tiene oscilaciones de temperatura inherentes (depende de la histeresis).
3. El motor DM542 esta en modo de frecuencia fija (no hay retroalimentacion de torque).
4. La medicion de RPM depende de la calibracion del disco ranurado (20 pulsos/rev).
5. El dashboard web en Render tiene cold start (demora inicial al acceder).
