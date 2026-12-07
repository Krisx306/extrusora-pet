# FilaRPET - Proyecto, problema y objetivos

Fuente principal: informe del Taller de Prototipado Electrónico (actualizado el 4 de diciembre de 2026) y el firmware `main.py` del repositorio. Los datos que aún no se han medido se marcan como "pendiente".

## Equipo y contexto
- Proyecto: FilaRPET, controlador electrónico para una extrusora de filamento 3D a partir de PET reciclado (RPET).
- Integrantes: Camilo Andrés Padilla Arévalo, Juan Carlos Isael Peralta Zambrano y Stiven Alexander González Rodríguez.
- Institución: Corporación Universitaria Minuto de Dios (UNIMINUTO), Facultad de Ingeniería, Ingeniería Electrónica y Sistemas Inteligentes, Bogotá, Colombia. Asignatura: Proyectos de Ingeniería II (NRC 50-76178) y Control Inteligente.
- Financiación: autofinanciado por el equipo, sin financiación externa.
- Repositorio: github.com/Krisx306/extrusora-pet

## Problema
La producción de filamento de impresión 3D a partir de PET reciclado con extrusoras artesanales carece de instrumentación y control. La temperatura se regula con un termostato de encendido y apagado sin lazo cerrado, la velocidad del tornillo con un potenciómetro, y no hay protección contra el arranque del motor con el material frío. Esto produce filamento de diámetro irregular, defectos térmicos y riesgo de daño mecánico (bloqueo del tornillo).

Condiciones del proceso según el informe: el RPET debe procesarse típicamente entre 225 °C y 235 °C, y el filamento nominal es de 1,75 mm con tolerancia de ±0,05 mm.

## Objetivo general
Diseñar e implementar un sistema de control basado en ESP32-S3, con supervisión HMI/SCADA en la nube, para una extrusora de RPET, que regule en lazo cerrado la temperatura, prevenga el arranque en frío del motor y mejore la estabilidad térmica, la trazabilidad y la operación remota.

## Objetivos específicos
1. Implementar el control PID de temperatura y el bloqueo de arranque en frío con el ESP32-S3, sensando con MAX6675 y dimensionando las etapas de potencia.
2. Establecer la comunicación del ESP32-S3 con la nube mediante MQTT (broker HiveMQ).
3. Desarrollar una plataforma web HMI/SCADA para visualizar y registrar las variables del proceso.

## Usuarios
- Operadores de la extrusora (supervisión y control desde web o equipo local).
- Ingenieros que evalúan el rendimiento térmico y mecánico.
- Talleres o laboratorios de impresión 3D interesados en reciclar PET.

## Criterios de aceptación (metas del informe, TODAVÍA NO VERIFICADAS)
Lo siguiente son objetivos por comprobar, no resultados. Ninguno se ha medido aún en el equipo.
- Error de temperatura en estado estacionario menor a ±3 °C respecto al setpoint.
- Sobrepaso del PID menor al 10 % del setpoint.
- Cero arranques del motor por debajo del umbral de seguridad o ante falla del termopar.
- LCD sin parpadeos y encoder con respuesta inmediata.
- Diámetro de 1,75 ± 0,05 mm en al menos el 80 % de la longitud medida.
Estado: pendiente de medición en la prueba integrada (ver documento 06).

## Variables del sistema
| Variable | Rango / valor | Unidad | Origen |
|---|---|---|---|
| Temperatura zona 1 (cañón) | 0 a 300 (límite de seguridad 300) | °C | Termopar tipo K + MAX6675 |
| Temperatura zona 2 (boquilla) | 0 a 300 | °C | Termopar tipo K + MAX6675 |
| Setpoint de temperatura | desde 25 hasta 250 en la web; hasta 300 en firmware | °C | Encoder o web |
| Salida PID por zona | 0 a 100 | % | Calculada por el ESP32-S3 |
| Frecuencia de pulsos del motor | 30 a 300 | Hz | PWM hacia el driver DM542 |
| Velocidad del motor | 9 a 90 (con 200 pasos por vuelta) | RPM | Conversión RPM = Hz × 60 / 200; medida con el sensor óptico |
| Estado del motor | APAGADO, ARRANCANDO, FUNCIONANDO, DESACELERANDO | - | Firmware |
