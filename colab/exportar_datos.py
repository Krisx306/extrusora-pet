"""Exporta las mediciones reales de InfluxDB a un CSV para la regresion en Colab.

Uso:  python3 colab/exportar_datos.py [minutos]   (por defecto 60)
"""
import csv
import io
import os
import sys
import urllib.request

minutos = int(sys.argv[1]) if len(sys.argv) > 1 else 60
campos = ["temp1", "temp2", "temp_obj1", "temp_obj2", "pid1", "pid2",
          "zona1", "zona2", "cal1", "cal2", "alarma1", "alarma2"]
lista = ", ".join('"%s"' % c for c in campos)

# Agrupa en ventanas de 3 s para unir los topicos "sensores" y "estado"
consulta = '''
from(bucket: "sensores")
  |> range(start: -%dm)
  |> filter(fn: (r) => r._measurement == "filarpet")
  |> filter(fn: (r) => contains(value: r._field, set: [%s]))
  |> group(columns: ["_field"])
  |> aggregateWindow(every: 3s, fn: last, createEmpty: false)
  |> pivot(rowKey: ["_time"], columnKey: ["_field"], valueColumn: "_value")
  |> group()
  |> sort(columns: ["_time"])
''' % (minutos, lista)

peticion = urllib.request.Request(
    "http://localhost:8086/api/v2/query?org=extrusora",
    data=consulta.encode(),
    headers={
        # token local definido en mqtt-broker/docker-compose.yml
        "Authorization": "Token token-extrusora-pet-2026",
        "Content-Type": "application/vnd.flux",
        "Accept": "application/csv",
    },
)
with urllib.request.urlopen(peticion, timeout=60) as respuesta:
    texto = respuesta.read().decode()

filas = list(csv.DictReader(io.StringIO(texto.strip())))
salida = os.path.join(os.path.dirname(os.path.abspath(__file__)), "datos_reales.csv")
with open(salida, "w", newline="") as f:
    escritor = csv.writer(f)
    escritor.writerow(["tiempo_utc"] + campos)
    for fila in filas:
        escritor.writerow([fila.get("_time")] + [fila.get(c, "") for c in campos])
print(len(filas), "filas guardadas en", salida)
