var socket = io();
var chartWindow = 60;
var sensorHistory = { temp: [], rpm: [], timestamps: [] };
var state = {};

function getTime() {
  var d = new Date();
  return d.getHours().toString().padStart(2, '0') + ':' +
         d.getMinutes().toString().padStart(2, '0') + ':' +
         d.getSeconds().toString().padStart(2, '0');
}

function addLog(message, level) {
  var list = document.getElementById('logList');
  var item = document.createElement('div');
  item.className = 'log-item log-' + (level || 'info');
  item.innerHTML = '<span class="log-time">' + getTime() + '</span> ' + message;
  list.insertBefore(item, list.firstChild);
  if (list.children.length > 50) list.removeChild(list.lastChild);
}

// ========================================
// NAVEGACION DE MENUS
// ========================================

function showView(viewId) {
  document.querySelectorAll('.menu-view').forEach(function(v) {
    v.classList.remove('active');
  });
  document.getElementById(viewId).classList.add('active');
  updateOLED(viewId);
}

document.querySelectorAll('.menu-item[data-view]').forEach(function(btn) {
  btn.addEventListener('click', function() {
    showView(this.dataset.view);
  });
});

document.querySelectorAll('.btn-back').forEach(function(btn) {
  btn.addEventListener('click', function() {
    showView('viewMenu');
  });
});

// ========================================
// SIMULACION OLED
// ========================================

function updateOLED(viewId) {
  var screen = document.getElementById('oledScreen');
  var lines = [];

  if (viewId === 'viewMenu') {
    lines = [
      { text: 'EXTRUSORA PET', cls: 'oled-title' },
      { text: '----------------', cls: 'oled-separator' },
      { text: '>CONFIGURACION', cls: '' },
      { text: ' CALENTAMIENTO', cls: '' },
      { text: ' MOTOR', cls: '' },
      { text: ' ESTADO', cls: '' },
    ];
  } else if (viewId === 'viewConfig') {
    lines = [
      { text: 'CONFIGURACION', cls: 'oled-title' },
      { text: '----------------', cls: 'oled-separator' },
      { text: 'T1: ' + (state.temp_zona1 || 180) + ' C', cls: '' },
      { text: 'T2: ' + (state.temp_zona2 || 190) + ' C', cls: '' },
      { text: 'VEL: ' + (state.velocidad_motor || 40) + ' %', cls: '' },
    ];
  } else if (viewId === 'viewCalentamiento') {
    lines = [
      { text: 'CALENTAMIENTO', cls: 'oled-title' },
      { text: '----------------', cls: 'oled-separator' },
      { text: 'Z1:' + (state.temp_actual1 || 25) + '/' + (state.temp_zona1 || 180) + ' ' + (state.calentamiento1 ? 'ON' : 'OFF'), cls: '' },
      { text: 'Z2:' + (state.temp_actual2 || 25) + '/' + (state.temp_zona2 || 190) + ' ' + (state.calentamiento2 ? 'ON' : 'OFF'), cls: '' },
    ];
  } else if (viewId === 'viewMotor') {
    lines = [
      { text: 'MOTOR', cls: 'oled-title' },
      { text: '----------------', cls: 'oled-separator' },
      { text: 'VEL: ' + (state.velocidad_motor || 40) + ' %', cls: '' },
      { text: 'RPM: ' + Math.round(state.rpm_actual || 0), cls: '' },
      { text: 'MOTOR: ' + (state.motor ? 'ON' : 'OFF'), cls: '' },
    ];
  } else if (viewId === 'viewPID') {
    lines = [
      { text: 'CONTROL PID', cls: 'oled-title' },
      { text: '----------------', cls: 'oled-separator' },
      { text: 'PID1:' + Math.round(state.pid1 || 0) + '% PID2:' + Math.round(state.pid2 || 0) + '%', cls: '' },
      { text: 'Kp:' + (state.pid_kp || 5.0).toFixed(1), cls: '' },
      { text: 'Ki:' + (state.pid_ki || 0.15).toFixed(2), cls: '' },
      { text: 'Kd:' + (state.pid_kd || 4.0).toFixed(1), cls: '' },
    ];
  } else if (viewId === 'viewEstado') {
    lines = [
      { text: 'ESTADO SISTEMA', cls: 'oled-title' },
      { text: '----------------', cls: 'oled-separator' },
      { text: 'Z1:' + (state.calentamiento1 ? 'ON ' : 'OFF') + ' Z2:' + (state.calentamiento2 ? 'ON ' : 'OFF'), cls: '' },
      { text: 'MOTOR: ' + (state.motor ? 'ON' : 'OFF'), cls: '' },
      { text: 'T1: ' + (state.temp_actual1 || 25) + ' C', cls: '' },
      { text: 'T2: ' + (state.temp_actual2 || 25) + ' C', cls: '' },
      { text: 'RPM: ' + Math.round(state.rpm_actual || 0), cls: '' },
    ];
  }

  var html = '';
  lines.forEach(function(line) {
    html += '<div class="oled-line ' + line.cls + '">' + line.text + '</div>';
  });
  screen.innerHTML = html;
}

// ========================================
// ACTUALIZAR UI CON ESTADO
// ========================================

function updateUI(s) {
  state = s;

  // Configuracion
  document.getElementById('cfgTempZona1').textContent = s.temp_zona1;
  document.getElementById('cfgTempZona2').textContent = s.temp_zona2;
  document.getElementById('cfgVelocidad').textContent = s.velocidad_motor;

  // Calentamiento (zona 1 y zona 2 independientes)
  document.getElementById('calT1Actual').textContent = s.temp_actual1;
  document.getElementById('calT1Target').textContent = s.temp_zona1;
  document.getElementById('calT2Actual').textContent = s.temp_actual2;
  document.getElementById('calT2Target').textContent = s.temp_zona2;

  var btnCal1 = document.getElementById('btnCalentamiento1');
  document.getElementById('cal1Status').textContent = s.calentamiento1 ? 'ON' : 'OFF';
  btnCal1.classList.toggle('on', s.calentamiento1);
  document.getElementById('cal1Label').textContent = s.calentamiento1 ? 'ZONA 1 - PULSAR PARA PARAR' : 'ZONA 1 - PULSAR PARA INICIAR';

  var btnCal2 = document.getElementById('btnCalentamiento2');
  document.getElementById('cal2Status').textContent = s.calentamiento2 ? 'ON' : 'OFF';
  btnCal2.classList.toggle('on', s.calentamiento2);
  document.getElementById('cal2Label').textContent = s.calentamiento2 ? 'ZONA 2 - PULSAR PARA PARAR' : 'ZONA 2 - PULSAR PARA INICIAR';

  // Motor
  document.getElementById('motVelocidad').textContent = s.velocidad_motor;
  document.getElementById('motRPM').textContent = Math.round(s.rpm_actual);

  var btnMot = document.getElementById('btnMotor');
  var motSt = document.getElementById('motStatus');
  motSt.textContent = s.motor ? 'ON' : 'OFF';
  btnMot.classList.toggle('on', s.motor);
  btnMot.querySelector('.toggle-label').textContent = s.motor ? 'PULSAR PARA PARAR' : 'PULSAR PARA ARRANCAR';

  // Estado
  var estCal1 = document.getElementById('estCal1');
  estCal1.textContent = s.calentamiento1 ? 'ON' : 'OFF';
  estCal1.className = 'status-badge ' + (s.calentamiento1 ? 'badge-on' : 'badge-off');

  var estCal2 = document.getElementById('estCal2');
  estCal2.textContent = s.calentamiento2 ? 'ON' : 'OFF';
  estCal2.className = 'status-badge ' + (s.calentamiento2 ? 'badge-on' : 'badge-off');

  var estMot = document.getElementById('estMot');
  estMot.textContent = s.motor ? 'ON' : 'OFF';
  estMot.className = 'status-badge ' + (s.motor ? 'badge-on' : 'badge-off');

  document.getElementById('estT1').textContent = s.temp_actual1 + ' C';
  document.getElementById('estT2').textContent = s.temp_actual2 + ' C';
  document.getElementById('estRPM').textContent = Math.round(s.rpm_actual);

  document.getElementById('estPid1').textContent = Math.round(s.pid1 || 0) + '%';
  document.getElementById('estPid2').textContent = Math.round(s.pid2 || 0) + '%';

  var estWifi = document.getElementById('estWifi');
  estWifi.textContent = s.wifi ? 'OK' : '--';
  estWifi.className = 'status-badge ' + (s.wifi ? 'badge-on' : 'badge-off');

  // PID
  var pid1 = Math.round(s.pid1 || 0);
  var pid2 = Math.round(s.pid2 || 0);
  document.getElementById('pidBar1').style.width = Math.min(pid1, 100) + '%';
  document.getElementById('pidBar2').style.width = Math.min(pid2, 100) + '%';
  document.getElementById('pidVal1').textContent = pid1 + '%';
  document.getElementById('pidVal2').textContent = pid2 + '%';
  document.getElementById('cfgPidKp').textContent = (s.pid_kp || 5.0).toFixed(1);
  document.getElementById('cfgPidKi').textContent = (s.pid_ki || 0.15).toFixed(2);
  document.getElementById('cfgPidKd').textContent = (s.pid_kd || 4.0).toFixed(1);

  // Header
  document.getElementById('statusDot').className = 'status-dot' + (s.wifi ? ' connected' : '');
  document.getElementById('statusText').textContent = s.wifi ? 'ESP32 conectado' : 'Esperando ESP32';

  // Actualizar OLED con vista activa
  var activeView = document.querySelector('.menu-view.active');
  if (activeView) updateOLED(activeView.id);
}

// ========================================
// ENVIAR COMANDOS
// ========================================

function sendCommand(action, value) {
  var data = { action: action };
  if (value !== undefined) data.value = value;
  socket.emit('web_command', data);
  addLog('Comando: ' + action + (value !== undefined ? ' = ' + value : ''), 'info');
}

// Botones toggle
document.getElementById('btnCalentamiento1').addEventListener('click', function() {
  sendCommand('toggle_calentamiento1');
});

document.getElementById('btnCalentamiento2').addEventListener('click', function() {
  sendCommand('toggle_calentamiento2');
});

document.getElementById('btnMotor').addEventListener('click', function() {
  sendCommand('toggle_motor');
});

document.getElementById('btnEmergency').addEventListener('click', function() {
  sendCommand('emergency_stop');
  addLog('PARO DE EMERGENCIA', 'danger');
});

// Botones ajuste +/- (enteros)
document.querySelectorAll('.adj-btn:not(.adj-pid)').forEach(function(btn) {
  btn.addEventListener('click', function() {
    var action = this.dataset.action;
    var step = parseInt(this.dataset.step);
    var currentEl = this.parentElement.querySelector('.adj-value');
    var current = parseInt(currentEl.textContent);
    var newVal = current + step;

    if (action === 'set_temp_zona1' || action === 'set_temp_zona2') {
      if (newVal < 25) newVal = 25;
      if (newVal > 280) newVal = 280;
    } else if (action === 'set_velocidad') {
      if (newVal < 30) newVal = 30;
      if (newVal > 300) newVal = 300;
    }

    sendCommand(action, newVal);
  });
});

// Botones ajuste PID (decimales)
document.querySelectorAll('.adj-pid').forEach(function(btn) {
  btn.addEventListener('click', function() {
    var action = this.dataset.action;
    var step = parseFloat(this.dataset.step);
    var currentEl = this.parentElement.querySelector('.adj-value');
    var current = parseFloat(currentEl.textContent);
    var newVal = Math.round((current + step) * 100) / 100;

    if (action === 'set_pid_kp') {
      if (newVal < 0) newVal = 0;
      if (newVal > 50) newVal = 50;
    } else if (action === 'set_pid_ki') {
      if (newVal < 0) newVal = 0;
      if (newVal > 10) newVal = 10;
    } else if (action === 'set_pid_kd') {
      if (newVal < 0) newVal = 0;
      if (newVal > 50) newVal = 50;
    }

    sendCommand(action, newVal);
  });
});

// ========================================
// GRAFICO
// ========================================

function drawChart() {
  var canvas = document.getElementById('chartCanvas');
  var ctx = canvas.getContext('2d');
  var dpr = window.devicePixelRatio || 1;
  var rect = canvas.getBoundingClientRect();
  canvas.width = rect.width * dpr;
  canvas.height = rect.height * dpr;
  ctx.scale(dpr, dpr);
  var w = rect.width;
  var h = rect.height;

  ctx.clearRect(0, 0, w, h);

  var pad = { top: 10, right: 10, bottom: 24, left: 46 };
  var cw = w - pad.left - pad.right;
  var ch = h - pad.top - pad.bottom;

  ctx.strokeStyle = '#2a2d3a';
  ctx.lineWidth = 0.5;
  for (var i = 0; i <= 4; i++) {
    var gy = pad.top + (ch / 4) * i;
    ctx.beginPath();
    ctx.moveTo(pad.left, gy);
    ctx.lineTo(w - pad.right, gy);
    ctx.stroke();
  }

  var now = Date.now() / 1000;

  var tMin = 0, tMax = 300, rMin = 0, rMax = 200;
  if (sensorHistory.temp.length > 0) {
    tMin = Math.min.apply(null, sensorHistory.temp) - 10;
    tMax = Math.max.apply(null, sensorHistory.temp) + 10;
    rMin = Math.min.apply(null, sensorHistory.rpm) - 10;
    rMax = Math.max.apply(null, sensorHistory.rpm) + 10;
  }

  var series = [
    { data: sensorHistory.temp, color: '#ef4444', min: tMin, max: tMax },
    { data: sensorHistory.rpm, color: '#6366f1', min: rMin, max: rMax },
  ];

  series.forEach(function(s) {
    if (s.data.length < 2) return;
    ctx.strokeStyle = s.color;
    ctx.lineWidth = 2;
    ctx.lineJoin = 'round';
    ctx.beginPath();

    for (var j = 0; j < s.data.length; j++) {
      var t = sensorHistory.timestamps[j];
      var x = pad.left + ((t - (now - chartWindow)) / chartWindow) * cw;
      var range = s.max - s.min || 1;
      var norm = (s.data[j] - s.min) / range;
      var y = pad.top + ch - norm * ch;
      if (j === 0) ctx.moveTo(x, y);
      else ctx.lineTo(x, y);
    }
    ctx.stroke();
  });

  ctx.fillStyle = '#6b7280';
  ctx.font = '10px monospace';
  ctx.textAlign = 'center';
  ctx.textBaseline = 'top';
  var labels = ['-' + chartWindow + 's', '-' + Math.round(chartWindow / 2) + 's', 'ahora'];
  var positions = [pad.left, pad.left + cw / 2, pad.left + cw];
  labels.forEach(function(label, i) {
    ctx.fillText(label, positions[i], h - pad.bottom + 8);
  });
}

// ========================================
// SOCKET.IO EVENTS
// ========================================

socket.on('connect', function() {
  addLog('Conectado al servidor', 'info');
});

socket.on('disconnect', function() {
  document.getElementById('statusDot').classList.remove('connected');
  document.getElementById('statusText').textContent = 'Desconectado';
  addLog('Conexion perdida', 'danger');
});

socket.on('state_update', function(s) {
  updateUI(s);

  sensorHistory.temp.push(s.temp_actual1);
  sensorHistory.rpm.push(s.rpm_actual);
  sensorHistory.timestamps.push(Date.now() / 1000);

  var maxPoints = chartWindow * 2;
  if (sensorHistory.temp.length > maxPoints) {
    sensorHistory.temp.shift();
    sensorHistory.rpm.shift();
    sensorHistory.timestamps.shift();
  }

  drawChart();
});

// ========================================
// CHART TABS
// ========================================

document.querySelectorAll('.chart-tabs .tab').forEach(function(tab) {
  tab.addEventListener('click', function() {
    document.querySelectorAll('.chart-tabs .tab').forEach(function(t) { t.classList.remove('active'); });
    this.classList.add('active');
    chartWindow = parseInt(this.dataset.window);
  });
});

window.addEventListener('resize', drawChart);
drawChart();
addLog('Aplicacion lista', 'info');
