# FilarPET - Metodologia y Sprints

## Proceso de Innovacion

### Etapa 1: Lluvia de Ideas e Indagacion
- Se identifico el problema del reciclaje de PET en Colombia y la demanda de filamento de impresion 3D economico.
- Se investigaron soluciones existentes: Precious Plastic, Felfil, Filabot.
- Se determino que las soluciones comerciales tienen costos superiores a 2.000 USD, inaccesibles para pequenos talleres.
- Decision: desarrollar una solucion propia con componentes accesibles en Colombia, costo menor a 600.000 COP.

### Etapa 2: Planificacion e Investigacion
- Se definio la arquitectura del sistema: ESP32-S3 + sensores + actuadores + MQTT + dashboard web.
- Se selecciono MicroPython como plataforma de firmware por su facilidad de desarrollo y depuracion.
- Se eligio control PID con salida PWM proporcional en tiempo, compatible con actuadores de tipo rele (periodo 2 s).
- Se diseno el mapeo de pines GPIO para la ESP32-S3.
- Se selecciono el driver DM542 por su capacidad de manejar motores Nema 23 de alto torque.

### Etapa 3: Diseno e Implementacion
- Se desarrollo el firmware completo con control termico, motor PWM, LCD, encoder y MQTT.
- Se implemento el dashboard web con Flask + Socket.IO.
- Se desplego el backend en Render.
- Se configuro el stack Docker con InfluxDB + Telegraf + Grafana.

### Etapa 4: Prototipado y Puesta en Marcha
- Se ensamblo el prototipo fisico con gabinete, conexiones firmes y componentes fijados.
- Se probaron los sensores de temperatura con calibracion frente a termometro de referencia.
- Se verifico el funcionamiento del motor con rampa de aceleracion/desaceleracion.
- Se probo la comunicacion MQTT de extremo a extremo.

### Etapa 5: Escalabilidad y Evaluacion
- Se realizaron calculos de escalabilidad para 1, 10, 50 y 100 extrusoras.
- Se documento el modelo Canvas con propuesta de valor y estructura de costos.
- Se identificaron mejoras futuras: autotuning PID, sensor de diametro, app movil.

## Metodologia Scrum

### Product Backlog

| ID | Historia de Usuario | Prioridad | Estado |
|---|---|---|---|
| US-01 | Como operador, necesito ver las temperaturas en tiempo real para verificar que el proceso esta dentro de los parametros. | Alta | Completada |
| US-02 | Como operador, necesito controlar la calefaccion de cada zona de forma independiente desde la web. | Alta | Completada |
| US-03 | Como operador, necesito ajustar la temperatura objetivo desde el encoder del equipo. | Alta | Completada |
| US-04 | Como operador, necesito encender y apagar el motor extrusor con aceleracion progresiva. | Alta | Completada |
| US-05 | Como operador, necesito ver el historico de temperaturas en Grafana para analizar el proceso. | Media | Completada |
| US-06 | Como operador, necesito un boton de parada de emergencia que detenga todo el sistema. | Alta | Completada |
| US-07 | Como ingeniero, necesito consultar informacion tecnica del proyecto mediante un chat (N8N). | Media | En progreso |
| US-08 | Como ingeniero, necesito consultar documentacion del proyecto mediante RAG (Flowise). | Media | En progreso |
| US-09 | Como ingeniero, necesito analisis de regresion lineal de los datos de temperatura. | Media | En progreso |
| US-10 | Como gerente, necesito calculos de escalabilidad y costos para evaluar la viabilidad del negocio. | Media | Completada |

### Sprint 1: Firmware Base (Semanas 1-2)
**Objetivo:** Desarrollar el firmware del ESP32-S3 con control termico y motor.
**Responsables:** Camilo Andres Padilla Arevalo (firmware), Juan Carlos Isael Peralta Zambrano (circuito), Stiven Alexander Gonzalez Rodriguez (pruebas).
**Incremento terminado:**
- Firmware con lectura de 2 termocuplas MAX6675.
- Control PID con parametros Kp, Ki, Kd configurables.
- Motor DM542 con PWM y rampa de aceleracion.
- Menu local en LCD 16x2 con encoder HW-040.
- Sensor RPM HC-020K con lectura por interrupcion.
- Guardado de configuracion en archivo filarpet.cfg.

### Sprint 2: Comunicacion MQTT (Semanas 3-4)
**Objetivo:** Integrar WiFi y MQTT al firmware, desplegar backend web.
**Responsables:** Camilo (MQTT firmware), Juan Carlos (Flask app), Stiven (Grafana).
**Incremento terminado:**
- Conexion WiFi automatica al iniciar.
- Publicacion MQTT cada 3 segundos a broker.hivemq.com.
- Suscripcion a comandos remotos (extrusora/comandos).
- Flask app con paho-mqtt desplegada en Render.
- Stack Docker: InfluxDB + Telegraf + Grafana configurados.
- Dashboard Grafana con 6 paneles funcionales.

### Sprint 3: IA y Documentacion (Semanas 5-6)
**Objetivo:** Implementar N8N, Flowise RAG, regresion lineal y documentacion final.
**Responsables:** Juan Carlos (N8N + Flowise), Stiven (Colab regresion), Camilo (documento IEEE).
**Incremento esperado:**
- N8N con flujo de chat funcional.
- Flowise con base documental del proyecto indexada.
- Notebook de Google Colab con regresion lineal.
- Documento final IEEE completo.
- Presentacion y video de 10 minutos.

## Definicion de Terminado
Un incremento se considera terminado cuando:
1. El codigo esta subido al repositorio GitHub.
2. Las funcionalidades se pueden demostrar en el prototipo fisico.
3. Los datos se visualizan correctamente en Grafana y/o la web.
4. La documentacion esta actualizada.
5. Al menos dos miembros del equipo pueden explicar el funcionamiento.

## Equipo

| Nombre | Rol principal | Responsabilidades |
|---|---|---|
| Camilo Andres Padilla Arevalo | Desarrollador firmware y backend | Firmware ESP32-S3, Flask app, MQTT, documento IEEE |
| Juan Carlos Isael Peralta Zambrano | Integrador de IA y redes | N8N, Flowise, circuito electronico, certificaciones |
| Stiven Alexander Gonzalez Rodriguez | Pruebas y datos | Pruebas de hardware, Grafana, regresion lineal, Colab |
