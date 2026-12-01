# FilarPET - Regresion Lineal

## Que predice la regresion lineal
El modelo de regresion lineal predice la temperatura de la zona 1 (canon) de la extrusora en funcion del tiempo transcurrido desde que se activa la calefaccion.

## Variables
- Variable independiente (X): tiempo en segundos desde la activacion de la calefaccion.
- Variable dependiente (Y): temperatura medida en grados Celsius por la termocupla tipo K + MAX6675.

## Ecuacion del modelo
T(t) = m * t + b

Donde:
- T es la temperatura predicha en grados Celsius.
- t es el tiempo en segundos.
- m es la pendiente (tasa de calentamiento en grados C por segundo). Valor tipico: 0.35 grados C/s = 21 grados C/min.
- b es el intercepto (temperatura inicial). Valor tipico: 25 grados C (temperatura ambiente).

## Metricas de evaluacion
- R cuadrado (R²): cercano a 1.0, lo que indica que la relacion es altamente lineal durante la fase de calentamiento.
- RMSE: aproximadamente 0.5 grados C, consistente con la resolucion del sensor MAX6675 (0.25 grados C).
- MAE: aproximadamente 0.4 grados C.

## Que tan bien funciona
El modelo explica mas del 99% de la variabilidad de la temperatura durante la fase de calentamiento. El error promedio es menor a 1 grado C, lo cual es adecuado para estimar tiempos de precalentamiento.

## Utilidad practica
1. Estimar cuanto tiempo tarda la extrusora en alcanzar la temperatura de extrusion (tipicamente 230 grados C para PET).
2. Detectar fallas: si la temperatura real se desvia mas de 2 grados C de la prediccion, puede indicar una resistencia danada.
3. Planificar el inicio de produccion conociendo el tiempo de precalentamiento.

## Datos utilizados
Se utilizaron datos simulados con parametros realistas para la demostracion. En produccion, los datos se obtienen de InfluxDB (almacenados por Telegraf desde MQTT) o de la API de Grafana.

Diferencia entre datos medidos y simulados:
- Datos medidos: provienen directamente del sensor MAX6675 conectado al ESP32-S3, publicados via MQTT cada 3 segundos.
- Datos simulados: generados con numpy usando una tasa de calentamiento de 0.35 grados C/s mas ruido gaussiano de 0.5 grados C.

## Limitaciones
- La regresion lineal solo es valida durante la fase de calentamiento (antes de que el control PID estabilice la temperatura).
- Una vez que la temperatura alcanza el objetivo, el PID modula la potencia para mantener el setpoint y la relacion ya no es lineal.
- No se incluyen variables ambientales (temperatura del aire, corrientes de aire) que afectan la tasa de calentamiento.
