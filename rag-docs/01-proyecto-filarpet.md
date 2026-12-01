# FilarPET - Sistema Inteligente de Extrusion de Filamento PET

## Problema y Objetivos

### Problema
En Colombia, las botellas PET desechadas representan un alto porcentaje de los residuos plasticos urbanos. Actualmente no existen soluciones accesibles para que pequenos talleres o emprendedores transformen PET reciclado en filamento de impresion 3D de forma controlada y monitoreada. El proceso de extrusion requiere un control preciso de temperatura en multiples zonas, velocidad del motor extrusor y monitoreo en tiempo real para garantizar un filamento de diametro uniforme (1.75 mm).

### Objetivo General
Disenar e implementar un sistema inteligente de extrusion de filamento PET reciclado con control termico PID en dos zonas, motor paso a paso DM542, monitoreo remoto via MQTT y visualizacion historica en Grafana, que permita producir filamento de calidad para impresion 3D.

### Objetivos Especificos
1. Implementar control termico PID independiente para dos zonas de calefaccion (canon y boquilla) usando termocuplas tipo K con MAX6675, con salida PWM proporcional en tiempo sobre reles.
2. Controlar el motor extrusor DM542 (Nema 23) con rampa de aceleracion y desaceleracion progresiva (30-300 Hz).
3. Integrar comunicacion WiFi y protocolo MQTT para telemetria y control remoto desde una aplicacion web.
4. Desplegar un stack de monitoreo con InfluxDB, Telegraf y Grafana para visualizacion historica de datos.
5. Implementar un agente conversacional (N8N) y un sistema RAG (Flowise) para consultas tecnicas del proyecto.
6. Realizar analisis de regresion lineal para predecir el comportamiento termico del sistema.

### Usuarios
- Operadores de la extrusora que necesitan monitorear y controlar el proceso desde un dispositivo movil o computador.
- Ingenieros que evaluan el rendimiento termico y mecanico del sistema.
- Emprendedores interesados en replicar la solucion para reciclaje de PET.

### Variables del Sistema
- Temperatura zona 1 (canon): 0-300 grados Celsius, medida con termocupla tipo K + MAX6675.
- Temperatura zona 2 (boquilla): 0-300 grados Celsius, medida con termocupla tipo K + MAX6675.
- RPM del motor: medido con sensor optico HC-020K (20 pulsos por revolucion).
- Frecuencia del motor: 30-300 Hz, controlada por PWM al driver DM542.
- Salida PID zona 1: 0-100%, controlado por PID con PWM proporcional en tiempo sobre reles.
- Salida PID zona 2: 0-100%, controlado por PID con PWM proporcional en tiempo sobre reles.
- Estado del motor: APAGADO, ARRANCANDO, FUNCIONANDO, DESACELERANDO.

## Arquitectura del Sistema

### Componentes Principales

#### ESP32-S3 (Microcontrolador principal)
- Plataforma: MicroPython
- Funcion: adquisicion de datos de sensores, control termico PID con salida PWM proporcional, generacion de pulsos PWM para el motor DM542, interfaz de usuario local (LCD + encoder), comunicacion MQTT.
- Conexion WiFi: SSID "Juancho", red local del laboratorio.
- Protocolo: MQTT hacia broker publico broker.hivemq.com:1883.

#### Sensores
1. **Termocupla tipo K + MAX6675 (x2)**: Miden temperatura en zona 1 (canon) y zona 2 (boquilla). Comunicacion SPI bit-banged. Rango: 0-1024 grados C, resolucion 0.25 grados C. Pines: SCK=GPIO12, SO=GPIO13, CS1=GPIO10, CS2=GPIO11.
2. **Sensor RPM HC-020K**: Sensor optico con disco ranurado para medir revoluciones del motor extrusor. 20 pulsos por revolucion. Pin: GPIO14. Lectura por interrupcion IRQ_FALLING.
3. **Encoder rotativo HW-040**: Interfaz de usuario local para navegacion de menus y ajuste de parametros. Pines: CLK=GPIO4, DT=GPIO5, SW=GPIO6. Decodificacion por tabla de transiciones (cuadratura).

#### Actuadores
1. **Motor paso a paso Nema 23 + Driver DM542**: Motor extrusor. Control por PWM en pin PUL (GPIO7). Direccion en GPIO15. Habilitacion en GPIO16 (logica invertida por optoacoplador PS2501-4 + transistor PN2222). Rango de frecuencia: 30-300 Hz. Rampa de aceleracion: pasos de 5 Hz cada 100 ms.
2. **Reles (x2)**: Controlan resistencias de calefaccion. Rele zona 1: GPIO17. Rele zona 2: GPIO18. Logica: HIGH=encendido, LOW=apagado.

#### Interfaz Local
- LCD 16x2 con interfaz I2C (PCF8574, direccion 0x27). SDA=GPIO8, SCL=GPIO9.
- Menu de 12 opciones: Temperaturas, Ajustar Z1, Ajustar Z2, Activar Z1, Activar Z2, PID Kp, PID Ki, PID Kd, Motor ON/OFF, Velocidad motor, Sentido motor, Estado sistema.

### Diagrama de Comunicaciones

```
ESP32-S3 --WiFi--> broker.hivemq.com:1883 (MQTT publico)
                        |
                        +--> Telegraf --> InfluxDB --> Grafana (historico)
                        |
                        +--> Flask App en Render (dashboard web tiempo real)
                        |
                        +--> N8N (agente conversacional)
```

### Topicos MQTT
- `extrusora/sensores`: datos de temperatura, RPM, frecuencia, salida PID (pid1, pid2), parametros PID (pid_kp, pid_ki, pid_kd). Publicado por ESP32 cada 3 segundos.
- `extrusora/estado`: estado del motor, calefaccion, alarmas, sentido, objetivos de temperatura. Publicado por ESP32 al cambiar estado.
- `extrusora/comandos`: comandos remotos desde la web (set_cal1, set_cal2, set_temp1, set_temp2, set_motor, set_velocidad, set_sentido, set_pid_kp, set_pid_ki, set_pid_kd, emergency_stop). Publicado por Flask app.

## Tecnica de Control

### Control Termico PID con Salida PWM Proporcional en Tiempo
El sistema utiliza control PID (Proporcional-Integral-Derivativo) para cada zona de calefaccion, con salida modulada por PWM proporcional en tiempo sobre reles.

**Parametros PID:**
- Kp (proporcional): 8.0 por defecto. Respuesta inmediata al error.
- Ki (integral): 0.3 por defecto. Elimina el error en estado estacionario.
- Kd (derivativo): 2.0 por defecto. Reduce el sobrepaso y las oscilaciones.
- Anti-windup: limite integral de 100.0 para evitar saturacion.
- Todos los parametros son configurables desde el menu local y por MQTT.

**Salida PWM proporcional en tiempo:**
- Periodo de 2 segundos (2000 ms).
- La salida PID (0-100%) determina el porcentaje de tiempo ON del rele dentro de cada periodo.
- Ejemplo: salida PID = 60% -> rele ON 1200 ms, rele OFF 800 ms.
- La conmutacion se ejecuta en el bucle principal cada 5 ms para maxima precision.

**Ecuacion PID:**
salida = Kp * error + Ki * integral(error) + Kd * derivada(error)
Donde error = temperatura_objetivo - temperatura_actual.

**Ventajas sobre ON-OFF:**
1. Control mas suave y preciso de la temperatura.
2. Menor oscilacion alrededor del setpoint (tipicamente menos de 1 grado C vs 2-5 grados con ON-OFF).
3. Menor estres mecanico en los reles (conmutaciones predecibles cada 2 segundos).
4. Mejor calidad del filamento extruido por estabilidad termica.

**Seguridad:**
- Limite maximo de seguridad: 300 grados C. Si la temperatura supera este valor, la zona se desactiva automaticamente y se genera una alarma.
- Si la termocupla se desconecta (lectura None), la zona se desactiva y se genera alarma.

### Control del Motor DM542
El motor paso a paso se controla mediante PWM:
- Frecuencia variable de 30 a 300 Hz (pasos por segundo).
- Rampa de aceleracion: incrementos de 5 Hz cada 100 ms desde 30 Hz hasta la frecuencia objetivo.
- Rampa de desaceleracion: decrementos de 5 Hz cada 100 ms hasta 30 Hz, luego parada completa.
- Cambio de sentido: desaceleracion completa, cambio de pin DIR, re-aceleracion.
- Driver habilitado solo durante operacion (ENA se deshabilita al parar para liberar el eje).

## Stack de Software

### Docker Compose (5 servicios)
1. **InfluxDB 2.7**: Base de datos de series temporales. Puerto 8086. Org: extrusora, Bucket: sensores.
2. **Telegraf 1.31**: Puente MQTT a InfluxDB. Se suscribe a extrusora/sensores y extrusora/estado en broker.hivemq.com.
3. **Grafana 11.1.0**: Dashboard de visualizacion. Puerto 3000. Paneles: temperatura Z1/Z2, RPM, calefaccion, motor, frecuencia.
4. **N8N 1.94.1**: Plataforma de automatizacion y agente conversacional. Puerto 5678.
5. **Flowise 2.2.7**: Plataforma RAG para consultas documentales del proyecto. Puerto 3001.

### Flask App (Render)
- Backend Python con Flask + Flask-SocketIO + paho-mqtt.
- Se conecta al broker MQTT para recibir datos y enviar comandos.
- Dashboard web en tiempo real con Socket.IO.
- Desplegado en Render (https://extrusora-pet.onrender.com).

### Firmware ESP32-S3
- MicroPython con umqtt.simple.
- Archivo principal: main.py (aproximadamente 700 lineas).
- Configuracion persistente en filarpet.cfg (JSON).
- Publicacion MQTT cada 3 segundos.
- Reconexion automatica MQTT cada 15 segundos si se pierde conexion.
