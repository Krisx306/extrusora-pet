# FilaRPET - Costos, escalabilidad, Canvas y sostenibilidad

Los precios del prototipo provienen de la Tabla 2 del informe (COP, referencia de mercado colombiano 2026). Varios son estimados del equipo y deben confirmarse con cotización.

## Resumen de costos (respuesta directa)
- Costo de implementar el prototipo (materiales, PCB y varios, con 20 % de contingencia): aproximadamente 974.000 COP. El subtotal sin contingencia es 812.000 COP.
- Si además se cuenta la mano de obra de ingeniería (72 horas a 80.000 COP), el total es 1.694.000 COP.
- Al preguntar cuánto cuesta implementar la solución, informar primero los 974.000 COP del prototipo y aclarar que con mano de obra son 1.694.000 COP.

## Presupuesto del prototipo (informe)
| Componente | Cantidad | Precio unitario (COP) | Subtotal (COP) |
|---|---|---|---|
| ESP32-S3 DevKit | 1 | 90.000 | 90.000 |
| MAX6675 con termopar tipo K | 2 | 30.000 | 60.000 |
| Relé G5CLE-14-DC5, bobina 5 V (estimado) | 2 | 9.000 | 18.000 |
| Fusible F1 y diodo D1 (estimado) | 1 | 5.000 | 5.000 |
| Banda calefactora del cañón (24 V) | 1 | 70.000 | 70.000 |
| Módulo regulador LM2596 (estimado) | 1 | 8.000 | 8.000 |
| Driver DM542 (estimado) | 1 | 90.000 | 90.000 |
| Motor Nema 23 bipolar | 1 | 150.000 | 150.000 |
| LCD 16x2 con módulo I2C (estimado) | 1 | 18.000 | 18.000 |
| Bornes TBLOCK de 2 vías (estimado) | 3 | 2.000 | 6.000 |
| Sensor óptico FC-03 con disco ranurado | 1 | 10.000 | 10.000 |
| Resistencia calefactora de boquilla (24 V) | 1 | 25.000 | 25.000 |
| Encoder rotativo con pulsador | 1 | 12.000 | 12.000 |
| Fuente conmutada 24 VDC (estimado) | 1 | 100.000 | 100.000 |
| Componentes pasivos | - | 30.000 | 30.000 |
| Fabricación de PCB (proveedor local) | 1 | 80.000 | 80.000 |
| Transporte, empaques y varios | - | 40.000 | 40.000 |
| **Subtotal** | | | **812.000** |
| Contingencia (20 % del subtotal) | | | ~162.000 |
| **Total estimado del prototipo** | | | **~974.000** |
| Mano de obra de ingeniería (72 h x 80.000) | | | 720.000 |

Total con mano de obra (suma de las dos cifras anteriores): 1.694.000 COP. Fuentes de precios por componente con fecha: pendiente de documentar con cotizaciones.

## Servicios de software
Costo mensual de 0 COP en el prototipo: broker público HiveMQ (broker.hivemq.com), InfluxDB, Telegraf, Grafana, N8N y Flowise en Docker local, y Flask en un plan gratuito. El broker público no ofrece autenticación ni garantías de disponibilidad.

## Escalabilidad con cálculos
Supuestos tomados del firmware actual:
- Telemetría: el ESP32-S3 publica cada 3 s dos mensajes JSON, `extrusora/sensores` (8 variables: temp1, temp2, temp_obj1, temp_obj2, rpm, frecuencia, pid1, pid2) y `extrusora/estado` (16 variables: motor, cal1, cal2, zona1, zona2, alarma1, alarma2, arranque_ok, velocidad, sentido, temp_obj1, temp_obj2, pid_kp, pid_ki, pid_kd, estado_motor).
- Total: 24 mediciones cada 3 s por dispositivo.
- Tamaño supuesto: 16 bytes por medición (valor usado como ejemplo en el enunciado; el tamaño real en InfluxDB debe medirse).

| Cálculo por dispositivo | Resultado |
|---|---|
| Ciclos de publicación por día | 86.400 / 3 = 28.800 |
| Mediciones por día | 28.800 x 24 = 691.200 |
| Volumen diario | 691.200 x 16 B = 11,06 MB |
| Volumen en 30 días (retención) | 331,8 MB |

| Dispositivos | Mediciones por día | MB por día | MB en 30 días |
|---|---|---|---|
| 1 | 691.200 | 11,06 | 331,8 |
| 10 | 6.912.000 | 110,6 | 3.318 (3,3 GB) |
| 50 | 34.560.000 | 553,0 | 16.589 (16,6 GB) |
| 100 | 69.120.000 | 1.106 | 33.178 (33,2 GB) |

Estas cifras no incluyen índices, metadatos ni respaldos de InfluxDB. Al aumentar los dispositivos crecen de forma lineal el almacenamiento, los mensajes por segundo en el broker (cada dispositivo envía 2 mensajes cada 3 s, es decir 0,67 mensajes por segundo) y las consultas de Grafana. Con 10 dispositivos son unos 6,7 mensajes por segundo.
Costos de infraestructura en la nube para 10, 50 y 100 dispositivos: no están cotizados todavía; hay que sustentarlos con precios de proveedores reales y su fecha de consulta. Para producción se recomienda un broker propio con autenticación en lugar del broker público.

## Modelo Canvas
1. Segmentos de clientes: talleres y laboratorios de impresión 3D, emprendedores de reciclaje, instituciones educativas.
2. Propuesta de valor: extrusora de RPET con control PID de dos zonas, bloqueo de arranque en frío, monitoreo remoto y registro histórico, con hardware de bajo costo.
3. Canales: repositorio abierto en GitHub, documentación técnica, demostraciones académicas.
4. Relación con clientes: soporte por GitHub y documentación consultable con el agente RAG.
5. Fuentes de ingreso: kits de ensamblaje, servicios de instalación y capacitación (hipótesis, sin validar con clientes).
6. Recursos clave: diseño de hardware y firmware, plataforma web y de datos, conocimiento del equipo.
7. Actividades clave: desarrollo del firmware y la plataforma, pruebas de calidad del filamento, documentación.
8. Alianzas clave: proveedores de componentes electrónicos, recicladores de PET, universidades.
9. Estructura de costos: hardware del prototipo (~974.000 COP con contingencia), mano de obra, infraestructura cloud en producción (pendiente de cotizar).

## Sostenibilidad y limitaciones
- Valoriza botellas PET posconsumo en un producto de valor agregado (filamento).
- Cantidad de PET procesado por hora y filamento producido: pendiente de medir en la prueba integrada.
- Limitaciones actuales: broker MQTT público sin seguridad; lectura de RPM aún sin verificar en el equipo (devuelve 0); falta la prueba de producción de filamento; falta montar el sistema en gabinete.
- Mejoras futuras: autotuning del PID, sensor de diámetro del filamento, broker con TLS, almacenamiento local si se pierde la red.
