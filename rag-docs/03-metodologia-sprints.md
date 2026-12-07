# FilaRPET - Metodología, Scrum y avances

Las fechas de incrementos provienen del historial de commits del repositorio (github.com/Krisx306/extrusora-pet). Los responsables por sprint y la retrospectiva formal están pendientes de confirmar por el equipo; no se han inventado.

## Proceso de innovación en cinco etapas
1. Lluvia de ideas e indagación: se identificó la falta de control en extrusoras artesanales de RPET (termostato on/off, potenciómetro, sin protección de arranque en frío).
2. Planificación e investigación: arquitectura con ESP32-S3, termopares tipo K con MAX6675, relés para calefacción de 24 V, motor Nema 23 con driver DM542, LCD con encoder y plataforma web. Rango de proceso del RPET de 225 a 235 °C y filamento de 1,75 ± 0,05 mm (referencias del informe).
3. Diseño e implementación: esquemático y PCB en Proteus 8, fabricación y ensamble de la tarjeta, firmware en MicroPython.
4. Prototipado y puesta en marcha: pruebas en protoboard de lectura SPI de los termopares, LCD I2C y encoder; pruebas de actuadores; comunicación MQTT con el ESP32 real.
5. Escalabilidad y evaluación: cálculos de datos, costos y Canvas (documento 02).

## Cronograma del informe (16 semanas)
Fase 1 análisis y diseño (1-8 sep); Fase 2 protoboard y firmware base (15 sep a 5 oct); Fase 3 diseño y fabricación de PCB (29 sep a 19 oct); Fase 4.1 integración de hardware (26 oct a 16 nov); Fase 4.2 nube y HMI/SCADA web (26 oct a 30 nov); Fase 4.3 validación y prueba integrada (23 nov a 14 dic); documentación transversal desde el 15 sep.

## Product Backlog
| ID | Historia de usuario | Estado |
|---|---|---|
| US-01 | Como operador, necesito ver las temperaturas en tiempo real | Completada (HMI web y Grafana) |
| US-02 | Como operador, necesito controlar la calefacción de cada zona de forma independiente | Completada |
| US-03 | Como operador, necesito ajustar la temperatura desde el encoder | Completada |
| US-04 | Como operador, necesito encender el motor con aceleración progresiva | Completada (rampa de 5 Hz cada 100 ms) |
| US-05 | Como operador, necesito el histórico en Grafana | Completada (tablero de 9 paneles) |
| US-06 | Como operador, necesito una parada de emergencia | Completada (web y MQTT) |
| US-07 | Como operador, necesito que el motor no arranque con el material frío | Implementada en firmware (umbral de 200 °C); falta probarla en el equipo |
| US-08 | Como ingeniero, necesito consultar el proyecto con un chat (N8N) | En progreso |
| US-09 | Como ingeniero, necesito consultar la documentación con RAG (Flowise) | En progreso |
| US-10 | Como ingeniero, necesito una regresión lineal de los datos de temperatura | En progreso (solo con datos simulados) |
| US-11 | Como ingeniero, necesito medir las RPM reales del husillo | Pendiente: la lectura devuelve 0 |

## Incrementos registrados
- 9 de noviembre de 2026: migración del sistema a MQTT con el broker público HiveMQ.
- 30 de noviembre: firmware del equipo con WiFi y MQTT, motor con PWM completo; control PID de las dos zonas; stack Docker con N8N y Flowise; notebook de regresión y primera base documental.
- 1 de diciembre: controles PID en la web, mínimo de temperatura de 25 °C, rediseño de la web como HMI industrial de tema claro.
- 4 de diciembre: informe y presentación actualizados.
- 6 de diciembre: bloqueo de arranque en frío, LCD opcional, revisión continua de comandos MQTT, reconexión WiFi, velocidad en RPM, tablero de Grafana provisionado y corrección de Telegraf.

## Innovación: hipótesis, experimento, resultado y mejora
- Hipótesis: el ESP32 pierde comandos MQTT enviados en ráfaga porque solo revisa mensajes cada 3 s.
- Cambio realizado: el firmware ahora revisa mensajes en cada vuelta del bucle principal.
- Resultado: pendiente de verificar con el equipo conectado.

## Definición de terminado
Código en GitHub, funcionalidad demostrable en el prototipo, datos visibles en Grafana o la web, documentación actualizada y al menos dos integrantes capaces de explicarla.

## Responsabilidades
Los tres integrantes comparten las áreas de montaje y control (PLC/ESP32), datos con Grafana y Colab, y N8N/Flowise. La asignación de quién implementó, probó y corrigió cada parte está pendiente de registrar por el equipo.
