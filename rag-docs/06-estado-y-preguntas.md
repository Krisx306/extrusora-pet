# FilaRPET - Estado actual, comunicaciones y datos

## Comunicaciones y datos
- El ESP32-S3 se conecta por WiFi (red 2,4 GHz) y publica por MQTT en broker.hivemq.com, puerto 1883, cada 3 s. Tópicos: extrusora/sensores, extrusora/estado y extrusora/comandos.
- Comandos aceptados: set_cal1, set_cal2, set_temp1, set_temp2, set_motor, set_sentido, set_velocidad (en Hz), set_pid_kp, set_pid_ki, set_pid_kd y emergency_stop.
- Telegraf guarda los mensajes en InfluxDB 2.7 (organización extrusora, bucket sensores, medición filarpet). Grafana 11.1 muestra un tablero de 9 paneles: calefacción zona 1 y 2, estado del motor, velocidad del motor en RPM, temperatura de extrusión, RPM del motor, salida PID y PID de cada zona.
- La HMI web (Flask con Socket.IO) muestra las variables en tiempo real, permite enviar comandos y tiene botón de parada de emergencia. La velocidad del motor se muestra en RPM.
- El agente de N8N consulta este RAG y el estado actual de la extrusora.

## Qué hace cada elemento (PLC y ESP32)
El proyecto implementado usa únicamente el ESP32-S3 como controlador: lee sensores, ejecuta el PID, genera los pulsos del motor, maneja la interfaz local y publica por MQTT. No hay un PLC físico en la implementación actual; si la asignatura exige PLC, está pendiente definir con el profesor si el ESP32-S3 cumple ese rol o si se requiere un PLC o una simulación adicional.

## Qué está confirmado
- PCB fabricada y ensamblada; pruebas de lectura SPI de los termopares, LCD I2C y encoder realizadas.
- Control PID de dos zonas, comunicación MQTT bidireccional con el ESP32 real (verificada), HMI web, tablero de Grafana con datos reales.

## Cómo se ha verificado el sistema
Hasta ahora solo se han verificado las lecturas de sensores, la interfaz local y la comunicación y visualización de datos, con el equipo a temperatura ambiente. NO se ha demostrado todavía la regulación de temperatura a 225-235 °C, el bloqueo de arranque en frío en el equipo ni la mejora del diámetro del filamento.

## Qué está pendiente (no confirmado)
- Medición de error en estado estacionario, sobrepaso del PID y diámetro del filamento (pruebas 4 a 8 del informe).
- Prueba del bloqueo de arranque en frío en el equipo.
- Lectura de RPM del sensor (devuelve 0) y la discrepancia de pines entre esquemático (PUL GPIO14, RPM GPIO7) y firmware (PUL GPIO7, RPM GPIO14).
- Montaje final en gabinete.
- Datos reales para la regresión lineal y costos de infraestructura para escalar.
- Unificar el nombre del tutor: la carátula del informe dice Vladimir Paez Guerra y la sección de financiación menciona al asesor Antonio Rodríguez.

## Si un dato no aparece en estos documentos
El asistente debe responder que "Este dato todavía no está confirmado en la documentación técnica de FILARPET" y no inventarlo.
