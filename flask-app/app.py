import os
import time
import json
import threading
from flask import Flask, render_template, request, jsonify
from flask_socketio import SocketIO, emit
import paho.mqtt.client as mqtt

app = Flask(__name__)
app.config['SECRET_KEY'] = 'extrusora-pet-2026'
socketio = SocketIO(app, cors_allowed_origins="*")

# ===== MQTT CONFIG =====
MQTT_BROKER = os.environ.get('MQTT_BROKER', 'broker.hivemq.com')
MQTT_PORT = int(os.environ.get('MQTT_PORT', 1883))
TOPIC_SENSORES = 'extrusora/sensores'
TOPIC_ESTADO = 'extrusora/estado'
TOPIC_COMANDOS = 'extrusora/comandos'

machine_state = {
    'temp_zona1': 30,
    'temp_zona2': 30,
    'velocidad_motor': 30,
    'temp_actual1': 0,
    'temp_actual2': 0,
    'rpm_actual': 0,
    'calentamiento1': False,
    'calentamiento2': False,
    'zona1_activa': False,
    'zona2_activa': False,
    'motor': False,
    'estado_motor': 'APAGADO',
    'sentido': 0,
    'frecuencia': 0,
    'pid1': 0.0,
    'pid2': 0.0,
    'pid_kp': 8.0,
    'pid_ki': 0.3,
    'pid_kd': 2.0,
    'alarma1': False,
    'alarma2': False,
    'wifi': False,
}

sensor_history = {
    'temp': [],
    'rpm': [],
    'timestamps': [],
}
MAX_HISTORY = 7200


# ===== MQTT CALLBACKS =====
def on_connect(client, userdata, flags, rc):
    print('MQTT conectado, rc=' + str(rc))
    client.subscribe(TOPIC_SENSORES)
    client.subscribe(TOPIC_ESTADO)


def on_message(client, userdata, msg):
    try:
        data = json.loads(msg.payload.decode())

        if msg.topic == TOPIC_SENSORES:
            if 'temp1' in data:
                machine_state['temp_actual1'] = round(float(data['temp1']), 1)
            if 'temp2' in data:
                machine_state['temp_actual2'] = round(float(data['temp2']), 1)
            if 'rpm' in data:
                machine_state['rpm_actual'] = int(data['rpm'])
            if 'temp_obj1' in data:
                machine_state['temp_zona1'] = int(data['temp_obj1'])
            if 'temp_obj2' in data:
                machine_state['temp_zona2'] = int(data['temp_obj2'])
            if 'frecuencia' in data:
                machine_state['frecuencia'] = int(data['frecuencia'])
            if 'pid1' in data:
                machine_state['pid1'] = round(float(data['pid1']), 1)
            if 'pid2' in data:
                machine_state['pid2'] = round(float(data['pid2']), 1)
            if 'pid_kp' in data:
                machine_state['pid_kp'] = round(float(data['pid_kp']), 1)
            if 'pid_ki' in data:
                machine_state['pid_ki'] = round(float(data['pid_ki']), 1)
            if 'pid_kd' in data:
                machine_state['pid_kd'] = round(float(data['pid_kd']), 1)

            now = time.time()
            sensor_history['temp'].append(machine_state['temp_actual1'])
            sensor_history['rpm'].append(machine_state['rpm_actual'])
            sensor_history['timestamps'].append(now)
            if len(sensor_history['temp']) > MAX_HISTORY:
                for key in sensor_history:
                    sensor_history[key] = sensor_history[key][-MAX_HISTORY:]

        elif msg.topic == TOPIC_ESTADO:
            if 'motor' in data:
                machine_state['motor'] = bool(data['motor'])
            # El boton de zona representa "zona activada", no el pulso instantaneo
            # del rele (cal1/cal2), que esta en 0 cuando el PID no entrega potencia.
            if 'zona1' in data:
                machine_state['zona1_activa'] = bool(data['zona1'])
                machine_state['calentamiento1'] = bool(data['zona1'])
            if 'zona2' in data:
                machine_state['zona2_activa'] = bool(data['zona2'])
                machine_state['calentamiento2'] = bool(data['zona2'])
            if 'velocidad' in data:
                machine_state['velocidad_motor'] = int(data['velocidad'])
            if 'estado_motor' in data:
                machine_state['estado_motor'] = str(data['estado_motor'])
            if 'sentido' in data:
                machine_state['sentido'] = int(data['sentido'])
            if 'pid_kp' in data:
                machine_state['pid_kp'] = round(float(data['pid_kp']), 2)
            if 'pid_ki' in data:
                machine_state['pid_ki'] = round(float(data['pid_ki']), 2)
            if 'pid_kd' in data:
                machine_state['pid_kd'] = round(float(data['pid_kd']), 2)
            if 'alarma1' in data:
                machine_state['alarma1'] = bool(data['alarma1'])
            if 'alarma2' in data:
                machine_state['alarma2'] = bool(data['alarma2'])
            if 'temp_obj1' in data:
                machine_state['temp_zona1'] = int(data['temp_obj1'])
            if 'temp_obj2' in data:
                machine_state['temp_zona2'] = int(data['temp_obj2'])

        machine_state['wifi'] = True
        socketio.emit('state_update', machine_state)
    except Exception as e:
        print('Error MQTT msg:', e)


mqtt_client = mqtt.Client()
mqtt_client.on_connect = on_connect
mqtt_client.on_message = on_message


def mqtt_publish_command(action, value=None):
    payload = {'action': action}
    if value is not None:
        payload['value'] = value
    mqtt_client.publish(TOPIC_COMANDOS, json.dumps(payload))


# ===== RUTAS =====
@app.route('/')
def index():
    return render_template('index.html')


@app.route('/api/state', methods=['GET'])
def get_state():
    return jsonify(machine_state)


@app.route('/api/history')
def get_history():
    window = int(request.args.get('window', 60))
    now = time.time()
    cutoff = now - window
    result = {'temp': [], 'rpm': [], 'timestamps': []}
    for i, ts in enumerate(sensor_history['timestamps']):
        if ts >= cutoff:
            result['temp'].append(sensor_history['temp'][i])
            result['rpm'].append(sensor_history['rpm'][i])
            result['timestamps'].append(sensor_history['timestamps'][i])
    return jsonify(result)


# ===== SOCKET.IO =====
@socketio.on('connect')
def handle_connect():
    emit('state_update', machine_state)


@socketio.on('web_command')
def handle_web_command(data):
    if 'action' not in data:
        return
    action = data['action']

    if action == 'toggle_calentamiento1':
        machine_state['calentamiento1'] = not machine_state['calentamiento1']
        mqtt_publish_command('set_cal1', machine_state['calentamiento1'])

    elif action == 'toggle_calentamiento2':
        machine_state['calentamiento2'] = not machine_state['calentamiento2']
        mqtt_publish_command('set_cal2', machine_state['calentamiento2'])

    elif action == 'toggle_motor':
        machine_state['motor'] = not machine_state['motor']
        mqtt_publish_command('set_motor', machine_state['motor'])

    elif action == 'set_temp_zona1':
        val = max(25, min(250, int(data.get('value', 180))))
        machine_state['temp_zona1'] = val
        mqtt_publish_command('set_temp1', val)

    elif action == 'set_temp_zona2':
        val = max(25, min(250, int(data.get('value', 190))))
        machine_state['temp_zona2'] = val
        mqtt_publish_command('set_temp2', val)

    elif action == 'set_velocidad':
        val = max(30, min(300, int(data.get('value', 30))))
        machine_state['velocidad_motor'] = val
        mqtt_publish_command('set_velocidad', val)

    elif action == 'set_pid_kp':
        val = max(0.0, min(50.0, float(data.get('value', 8.0))))
        machine_state['pid_kp'] = val
        mqtt_publish_command('set_pid_kp', val)

    elif action == 'set_pid_ki':
        val = max(0.0, min(10.0, float(data.get('value', 0.3))))
        machine_state['pid_ki'] = val
        mqtt_publish_command('set_pid_ki', val)

    elif action == 'set_pid_kd':
        val = max(0.0, min(50.0, float(data.get('value', 2.0))))
        machine_state['pid_kd'] = val
        mqtt_publish_command('set_pid_kd', val)

    elif action == 'emergency_stop':
        machine_state['calentamiento1'] = False
        machine_state['calentamiento2'] = False
        machine_state['motor'] = False
        mqtt_publish_command('emergency_stop')

    emit('state_update', machine_state, broadcast=True)


# ===== CONEXION MQTT =====
try:
    mqtt_client.connect(MQTT_BROKER, MQTT_PORT, 60)
    mqtt_client.loop_start()
    print('MQTT conectado a {}:{}'.format(MQTT_BROKER, MQTT_PORT))
except Exception as e:
    print('MQTT no disponible:', e)


# ===== INICIO =====
if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5050))
    print('\n  Extrusora PET - Control Panel (MQTT)')
    print('  http://localhost:{}'.format(port))
    print('  Broker: {}:{}\n'.format(MQTT_BROKER, MQTT_PORT))
    socketio.run(app, host='0.0.0.0', port=port, debug=True, allow_unsafe_werkzeug=True)
