import os
import time
from flask import Flask, render_template, request, jsonify
from flask_socketio import SocketIO, emit

app = Flask(__name__)
app.config['SECRET_KEY'] = 'extrusora-pet-2026'
socketio = SocketIO(app, cors_allowed_origins="*")

machine_state = {
    'temp_zona1': 180,
    'temp_zona2': 190,
    'velocidad_motor': 40,
    'temp_actual1': 25,
    'temp_actual2': 25,
    'rpm_actual': 0.0,
    'calentamiento1': False,
    'calentamiento2': False,
    'motor': False,
    'wifi': False,
}

pending_commands = []

sensor_history = {
    'temp': [],
    'rpm': [],
    'timestamps': [],
}

MAX_HISTORY = 7200


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/api/state', methods=['GET'])
def get_state():
    return jsonify(machine_state)


@app.route('/api/sensor', methods=['POST'])
def receive_sensor_data():
    data = request.get_json()
    if not data:
        return jsonify({'error': 'JSON requerido'}), 400

    if 'temp' in data:
        machine_state['temp_actual1'] = round(float(data['temp']), 1)
    if 'temp2' in data:
        machine_state['temp_actual2'] = round(float(data['temp2']), 1)
    if 'rpm' in data:
        machine_state['rpm_actual'] = round(float(data['rpm']), 1)
    if 'calentamiento1' in data:
        machine_state['calentamiento1'] = bool(data['calentamiento1'])
    if 'calentamiento2' in data:
        machine_state['calentamiento2'] = bool(data['calentamiento2'])
    if 'motor' in data:
        machine_state['motor'] = bool(data['motor'])
    if 'temp_zona1' in data:
        machine_state['temp_zona1'] = int(data['temp_zona1'])
    if 'temp_zona2' in data:
        machine_state['temp_zona2'] = int(data['temp_zona2'])
    if 'velocidad_motor' in data:
        machine_state['velocidad_motor'] = int(data['velocidad_motor'])
    if 'wifi' in data:
        machine_state['wifi'] = bool(data['wifi'])

    now = time.time()
    sensor_history['temp'].append(machine_state['temp_actual1'])
    sensor_history['rpm'].append(machine_state['rpm_actual'])
    sensor_history['timestamps'].append(now)

    if len(sensor_history['temp']) > MAX_HISTORY:
        for key in sensor_history:
            sensor_history[key] = sensor_history[key][-MAX_HISTORY:]

    socketio.emit('state_update', machine_state)
    return jsonify({'status': 'ok', 'commands': pending_commands})


@app.route('/api/commands', methods=['GET'])
def get_commands():
    cmds = list(pending_commands)
    pending_commands.clear()
    return jsonify({'commands': cmds})


@app.route('/api/command', methods=['POST'])
def send_command():
    data = request.get_json()
    if not data or 'action' not in data:
        return jsonify({'error': 'Se requiere campo action'}), 400

    action = data['action']

    if action == 'toggle_calentamiento1':
        machine_state['calentamiento1'] = not machine_state['calentamiento1']
        pending_commands.append({'action': 'set_calentamiento1', 'value': machine_state['calentamiento1']})

    elif action == 'toggle_calentamiento2':
        machine_state['calentamiento2'] = not machine_state['calentamiento2']
        pending_commands.append({'action': 'set_calentamiento2', 'value': machine_state['calentamiento2']})

    elif action == 'toggle_motor':
        machine_state['motor'] = not machine_state['motor']
        pending_commands.append({'action': 'set_motor', 'value': machine_state['motor']})

    elif action == 'set_temp_zona1':
        val = int(data.get('value', 180))
        machine_state['temp_zona1'] = max(50, min(280, val))
        pending_commands.append({'action': 'set_temp_zona1', 'value': machine_state['temp_zona1']})

    elif action == 'set_temp_zona2':
        val = int(data.get('value', 190))
        machine_state['temp_zona2'] = max(50, min(280, val))
        pending_commands.append({'action': 'set_temp_zona2', 'value': machine_state['temp_zona2']})

    elif action == 'set_velocidad':
        val = int(data.get('value', 40))
        machine_state['velocidad_motor'] = max(0, min(100, val))
        pending_commands.append({'action': 'set_velocidad', 'value': machine_state['velocidad_motor']})

    elif action == 'emergency_stop':
        machine_state['calentamiento1'] = False
        machine_state['calentamiento2'] = False
        machine_state['motor'] = False
        pending_commands.append({'action': 'emergency_stop'})

    socketio.emit('state_update', machine_state)
    return jsonify({'status': 'ok', 'state': machine_state})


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


@socketio.on('connect')
def handle_connect():
    emit('state_update', machine_state)


@socketio.on('web_command')
def handle_web_command(data):
    if 'action' in data:
        action = data['action']

        if action == 'toggle_calentamiento1':
            machine_state['calentamiento1'] = not machine_state['calentamiento1']
            pending_commands.append({'action': 'set_calentamiento1', 'value': machine_state['calentamiento1']})

        elif action == 'toggle_calentamiento2':
            machine_state['calentamiento2'] = not machine_state['calentamiento2']
            pending_commands.append({'action': 'set_calentamiento2', 'value': machine_state['calentamiento2']})

        elif action == 'toggle_motor':
            machine_state['motor'] = not machine_state['motor']
            pending_commands.append({'action': 'set_motor', 'value': machine_state['motor']})

        elif action == 'set_temp_zona1':
            machine_state['temp_zona1'] = max(50, min(280, int(data.get('value', 180))))
            pending_commands.append({'action': 'set_temp_zona1', 'value': machine_state['temp_zona1']})

        elif action == 'set_temp_zona2':
            machine_state['temp_zona2'] = max(50, min(280, int(data.get('value', 190))))
            pending_commands.append({'action': 'set_temp_zona2', 'value': machine_state['temp_zona2']})

        elif action == 'set_velocidad':
            machine_state['velocidad_motor'] = max(0, min(100, int(data.get('value', 40))))
            pending_commands.append({'action': 'set_velocidad', 'value': machine_state['velocidad_motor']})

        elif action == 'emergency_stop':
            machine_state['calentamiento1'] = False
            machine_state['calentamiento2'] = False
            machine_state['motor'] = False
            pending_commands.append({'action': 'emergency_stop'})

        emit('state_update', machine_state, broadcast=True)


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5050))
    print('\n  Extrusora PET - Control Panel')
    print('  http://localhost:{}'.format(port))
    print('  ESP32 POST -> /api/sensor')
    print('  ESP32 GET  -> /api/commands\n')
    socketio.run(app, host='0.0.0.0', port=port, debug=True, allow_unsafe_werkzeug=True)
