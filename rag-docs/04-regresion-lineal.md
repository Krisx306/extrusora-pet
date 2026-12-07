# FilaRPET - Regresión lineal

## Qué predice
El modelo predice la temperatura de la zona 1 (cañón) en °C en función del tiempo transcurrido, en segundos, desde que se activa la calefacción. Ecuación: T(t) = m·t + b, con m la tasa de calentamiento (°C/s) y b la temperatura inicial (°C).

## Datos utilizados (medidos y simulados)
- Datos simulados: el notebook `colab/regresion_lineal_filarpet.ipynb` genera con numpy una curva de calentamiento con una tasa supuesta y ruido gaussiano. Son supuestos del modelo, no mediciones de la máquina.
- Datos medidos: el ESP32-S3 publica la temperatura cada 3 s por MQTT y Telegraf la guarda en InfluxDB (campo temp1, medición `filarpet`). Hasta ahora los datos reales disponibles son temperaturas ambiente (alrededor de 22 a 23 °C) con la calefacción apagada; todavía no existe una curva de calentamiento medida.

## Evaluación
El notebook divide los datos en entrenamiento (80 %) y prueba (20 %) y calcula R², RMSE y MAE sobre el conjunto de prueba. Como hoy esos valores se calculan sobre datos simulados, no se reportan como resultados del proyecto: el R² alto de una simulación lineal sería esperable y no valida el modelo. La métrica válida es la que salga de reentrenar con datos reales de InfluxDB.

## Limitaciones
- Solo es válida en la fase de calentamiento; cuando el PID estabiliza la temperatura la relación deja de ser lineal.
- No considera variables ambientales ni la masa térmica real del cañón.
- Pendiente: capturar una curva de calentamiento real (calefacción de la zona 1 activada desde temperatura ambiente) y repetir el entrenamiento y la prueba.

## Diferencia con el RAG
La regresión se entrena con datos numéricos para predecir una variable. El RAG en Flowise no entrena ningún modelo: recupera fragmentos de los documentos del proyecto y el modelo de lenguaje responde con esa información.

## Utilidad
Estimar el tiempo de precalentamiento hasta el rango de extrusión del RPET (225 a 235 °C, según el informe) y detectar desviaciones respecto a lo esperado.
