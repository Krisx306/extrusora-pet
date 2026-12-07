var socket = io();
var chartWindow = 60;
var HISTORY_SECONDS = 1800;
var sensorHistory = { t1: [], t2: [], rpm: [], timestamps: [] };
var state = {};

function pad2(n) { return n.toString().padStart(2, '0'); }

function getTime() {
  var d = new Date();
  return pad2(d.getHours()) + ':' + pad2(d.getMinutes()) + ':' + pad2(d.getSeconds());
}

function setText(id, value) {
  var el = document.getElementById(id);
  if (el) el.textContent = value;
}

function fmt1(n) {
  return (typeof n === 'number' && isFinite(n)) ? n.toFixed(1) : '--';
}

function addLog(message, level) {
  var list = document.getElementById('logList');
  var item = document.createElement('div');
  item.className = 'log-item log-' + (level || 'info');
  item.innerHTML = '<span class="log-time">' + getTime() + '</span><span>' + message + '</span>';
  list.insertBefore(item, list.firstChild);
  if (list.children.length > 50) list.removeChild(list.lastChild);
}

setInterval(function() { setText('clock', getTime()); }, 1000);
setText('clock', getTime());

// ========================================
// NAVEGACION
// ========================================

function showView(viewId) {
  document.querySelectorAll('.menu-view').forEach(function(v) {
    v.classList.remove('active');
  });
  document.getElementById(viewId).classList.add('active');
  document.querySelectorAll('.nav-item').forEach(function(n) {
    n.classList.toggle('active', n.dataset.view === viewId);
  });
  updateOLED(viewId);
  if (viewId === 'viewProceso') drawChart();
}

document.querySelectorAll('.nav-item[data-view]').forEach(function(btn) {
  btn.addEventListener('click', function() {
    showView(this.dataset.view);
  });
});

// ========================================
// ESPEJO DEL DISPLAY LOCAL
// ========================================

function updateOLED(viewId) {
  var screen = document.getElementById('oledScreen');
  var lines = [];

  if (viewId === 'viewProceso') {
    lines = [
      { text: 'FILARPET', cls: 'oled-title' },
      { text: '----------------', cls: 'oled-separator' },
      { text: 'T1:' + fmt1(state.temp_actual1) + ' T2:' + fmt1(state.temp_actual2), cls: '' },
      { text: 'RPM: ' + Math.round(state.rpm_actual || 0), cls: '' },
      { text: 'MOTOR: ' + (state.motor ? 'ON' : 'OFF'), cls: '' },
    ];
  } else if (viewId === 'viewConfig') {
    lines = [
      { text: 'SETPOINTS', cls: 'oled-title' },
      { text: '----------------', cls: 'oled-separator' },
      { text: 'T1: ' + state.temp_zona1 + ' C', cls: '' },
      { text: 'T2: ' + state.temp_zona2 + ' C', cls: '' },
      { text: 'SP: ' + hzToRpm(state.velocidad_motor) + ' RPM', cls: '' },
    ];
  } else if (viewId === 'viewCalentamiento') {
    lines = [
      { text: 'CALENTAMIENTO', cls: 'oled-title' },
      { text: '----------------', cls: 'oled-separator' },
      { text: 'Z1:' + fmt1(state.temp_actual1) + '/' + state.temp_zona1 + ' ' + (state.calentamiento1 ? 'ON' : 'OFF'), cls: '' },
      { text: 'Z2:' + fmt1(state.temp_actual2) + '/' + state.temp_zona2 + ' ' + (state.calentamiento2 ? 'ON' : 'OFF'), cls: '' },
    ];
  } else if (viewId === 'viewMotor') {
    lines = [
      { text: 'MOTOR', cls: 'oled-title' },
      { text: '----------------', cls: 'oled-separator' },
      { text: 'RPM: ' + Math.round(state.rpm_actual || 0), cls: '' },
      { text: 'SP: ' + hzToRpm(state.velocidad_motor) + ' RPM', cls: '' },
      { text: 'MOTOR: ' + (state.motor ? 'ON' : 'OFF'), cls: '' },
    ];
  } else if (viewId === 'viewPID') {
    lines = [
      { text: 'CONTROL PID', cls: 'oled-title' },
      { text: '----------------', cls: 'oled-separator' },
      { text: 'PID1:' + Math.round(state.pid1 || 0) + '% PID2:' + Math.round(state.pid2 || 0) + '%', cls: '' },
      { text: 'Kp:' + (state.pid_kp || 0).toFixed(1), cls: '' },
      { text: 'Ki:' + (state.pid_ki || 0).toFixed(2), cls: '' },
      { text: 'Kd:' + (state.pid_kd || 0).toFixed(1), cls: '' },
    ];
  } else if (viewId === 'viewEstado') {
    lines = [
      { text: 'ESTADO SISTEMA', cls: 'oled-title' },
      { text: '----------------', cls: 'oled-separator' },
      { text: 'Z1:' + (state.calentamiento1 ? 'ON ' : 'OFF') + ' Z2:' + (state.calentamiento2 ? 'ON ' : 'OFF'), cls: '' },
      { text: 'MOTOR: ' + (state.motor ? 'ON' : 'OFF'), cls: '' },
      { text: 'T1: ' + fmt1(state.temp_actual1) + ' C', cls: '' },
      { text: 'T2: ' + fmt1(state.temp_actual2) + ' C', cls: '' },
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

function zoneChip(on, pv, sp) {
  if (!on) return { text: 'APAGADA', cls: 'off' };
  if (typeof pv !== 'number' || !isFinite(pv)) return { text: 'SIN DATO', cls: 'off' };
  if (pv < sp - 3) return { text: 'CALENTANDO', cls: 'warn' };
  if (pv > sp + 3) return { text: 'SOBRE SP', cls: 'warn' };
  return { text: 'EN SETPOINT', cls: 'ok' };
}

function applyChip(zone, chip) {
  document.querySelectorAll('[data-chip="' + zone + '"]').forEach(function(el) {
    el.textContent = chip.text;
    el.className = 'chip chip-' + chip.cls;
  });
}

function setBadge(id, on, onText, offText) {
  var el = document.getElementById(id);
  el.textContent = on ? onText : offText;
  el.className = 'status-badge ' + (on ? 'badge-on' : 'badge-off');
}

function setBand(id, on, pct) {
  var el = document.getElementById(id);
  el.classList.toggle('on', on);
  el.style.fillOpacity = on ? (0.25 + 0.6 * Math.min(pct, 100) / 100) : '';
}

function updateUI(s) {
  s = Object.assign({}, s);
  if (!s.wifi) {
    s.temp_actual1 = null;
    s.temp_actual2 = null;
  }
  state = s;

  var pid1 = Math.round(s.pid1 || 0);
  var pid2 = Math.round(s.pid2 || 0);

  // Setpoints
  syncSlider(1, s.temp_zona1, s.temp_actual1);
  syncSlider(2, s.temp_zona2, s.temp_actual2);
  setText('cfgVelocidad', hzToRpm(s.velocidad_motor));

  // Proceso - esquema
  setText('mimT1', fmt1(s.temp_actual1));
  setText('mimT2', fmt1(s.temp_actual2));
  setText('mimSp1', 'SP ' + s.temp_zona1 + ' °C');
  setText('mimSp2', 'SP ' + s.temp_zona2 + ' °C');
  setText('mimOut1', 'SAL ' + pid1 + ' %');
  setText('mimOut2', 'SAL ' + pid2 + ' %');
  setText('mimRpm', Math.round(s.rpm_actual || 0));
  setText('mimHz', 'SP ' + hzToRpm(s.velocidad_motor) + ' RPM');
  setBand('mimBand1', s.calentamiento1, pid1);
  setBand('mimBand2', s.calentamiento2, pid2);
  document.getElementById('mimic').classList.toggle('running', !!s.motor);

  // Proceso - tarjetas
  setText('ovT1', fmt1(s.temp_actual1));
  setText('ovT2', fmt1(s.temp_actual2));
  setText('ovSp1', s.temp_zona1);
  setText('ovSp2', s.temp_zona2);
  setText('ovOut1', pid1);
  setText('ovOut2', pid2);
  document.getElementById('ovBar1').style.width = Math.min(pid1, 100) + '%';
  document.getElementById('ovBar2').style.width = Math.min(pid2, 100) + '%';
  setText('ovRpm', Math.round(s.rpm_actual || 0));
  setText('ovHz', hzToRpm(s.frecuencia));
  setText('ovHzSp', hzToRpm(s.velocidad_motor));
  var motChip = document.getElementById('ovMotorChip');
  motChip.textContent = s.motor ? 'EN MARCHA' : 'APAGADO';
  motChip.className = 'chip ' + (s.motor ? 'chip-ok' : 'chip-off');

  applyChip(1, zoneChip(s.calentamiento1, s.temp_actual1, s.temp_zona1));
  applyChip(2, zoneChip(s.calentamiento2, s.temp_actual2, s.temp_zona2));

  // Calentamiento
  setText('calT1Actual', fmt1(s.temp_actual1));
  setText('calT1Target', s.temp_zona1);
  setText('calT2Actual', fmt1(s.temp_actual2));
  setText('calT2Target', s.temp_zona2);

  document.getElementById('btnCalentamiento1').classList.toggle('on', s.calentamiento1);
  setText('cal1Status', s.calentamiento1 ? 'ON' : 'OFF');
  setText('cal1Label', s.calentamiento1 ? 'ZONA 1 - PULSAR PARA PARAR' : 'ZONA 1 - PULSAR PARA INICIAR');

  document.getElementById('btnCalentamiento2').classList.toggle('on', s.calentamiento2);
  setText('cal2Status', s.calentamiento2 ? 'ON' : 'OFF');
  setText('cal2Label', s.calentamiento2 ? 'ZONA 2 - PULSAR PARA PARAR' : 'ZONA 2 - PULSAR PARA INICIAR');

  // Motor
  setText('motVelocidad', hzToRpm(s.velocidad_motor));
  setText('motRPM', Math.round(s.rpm_actual || 0));
  setText('motFrec', hzToRpm(s.frecuencia));
  setText('motEstado', s.estado_motor || '--');
  var btnMot = document.getElementById('btnMotor');
  btnMot.classList.toggle('on', s.motor);
  setText('motStatus', s.motor ? 'ON' : 'OFF');
  btnMot.querySelector('.toggle-label').textContent = s.motor ? 'PULSAR PARA PARAR' : 'PULSAR PARA ARRANCAR';

  // PID
  document.getElementById('pidBar1').style.width = Math.min(pid1, 100) + '%';
  document.getElementById('pidBar2').style.width = Math.min(pid2, 100) + '%';
  setText('pidVal1', pid1 + '%');
  setText('pidVal2', pid2 + '%');
  setText('cfgPidKp', (s.pid_kp || 0).toFixed(1));
  setText('cfgPidKi', (s.pid_ki || 0).toFixed(2));
  setText('cfgPidKd', (s.pid_kd || 0).toFixed(1));

  // Estado
  setBadge('estCal1', s.calentamiento1, 'ON', 'OFF');
  setBadge('estCal2', s.calentamiento2, 'ON', 'OFF');
  setBadge('estMot', s.motor, 'ON', 'OFF');
  setText('estT1', fmt1(s.temp_actual1) + ' °C');
  setText('estT2', fmt1(s.temp_actual2) + ' °C');
  setText('estRPM', Math.round(s.rpm_actual || 0));
  setText('estPid1', pid1 + '%');
  setText('estPid2', pid2 + '%');
  setBadge('estWifi', s.wifi, 'OK', '--');
  [['estAl1', s.alarma1], ['estAl2', s.alarma2]].forEach(function(a) {
    var el = document.getElementById(a[0]);
    el.textContent = a[1] ? 'ALARMA' : 'NORMAL';
    el.className = 'status-badge ' + (a[1] ? 'badge-alarm' : 'badge-on');
  });

  // Barra superior
  document.getElementById('statusDot').className = 'status-dot' + (s.wifi ? ' connected' : '');
  setText('statusText', s.wifi ? 'ESP32 conectado' : 'Esperando ESP32');

  var badge = document.getElementById('alarmBadge');
  if (s.alarma1 || s.alarma2) {
    badge.dataset.level = 'alarm';
    setText('alarmText', 'Alarma ' + (s.alarma1 ? 'zona 1' : '') + (s.alarma1 && s.alarma2 ? ' y ' : '') + (s.alarma2 ? 'zona 2' : ''));
  } else if (!s.wifi) {
    badge.dataset.level = 'warn';
    setText('alarmText', 'Sin comunicación');
  } else {
    badge.dataset.level = 'ok';
    setText('alarmText', 'Sin alarmas');
  }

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

// Conversion DM542 en paso completo: 200 pulsos = 1 vuelta
var PASOS_POR_REV = 200;
function hzToRpm(hz) { return Math.round((hz || 0) * 60 / PASOS_POR_REV * 10) / 10; }
function rpmToHz(rpm) { return Math.round(rpm * PASOS_POR_REV / 60); }

// Setpoints de temperatura con deslizador y autoguardado: el numero sigue al
// dedo y, cuando el control se queda quieto ESPERA_SP_MS, ese valor pasa a ser
// el nuevo setpoint. "pendiente" evita que una lectura anterior del ESP32
// devuelva el control a su posicion vieja.
var ESPERA_SP_MS = 2000;
var spPendiente = {};

function syncSlider(zona, setpoint, actual) {
  var sld = document.getElementById('sldTemp' + zona);
  setText('spActual' + zona, Number(actual || 0).toFixed(1));
  var p = spPendiente[zona];
  if (p && (p.esperando || (setpoint !== p.valor && Date.now() < p.hasta))) return;
  delete spPendiente[zona];
  sld.disabled = false;
  sld.value = setpoint;
  setText('cfgTempZona' + zona, setpoint);
}

document.querySelectorAll('.sp-slider').forEach(function(sld) {
  var zona = sld.dataset.zona;
  var temporizador = null;
  sld.addEventListener('input', function() {
    var valor = parseInt(sld.value, 10);
    clearTimeout(temporizador);
    spPendiente[zona] = { esperando: true };
    setText('cfgTempZona' + zona, valor);
    setText('spEstado' + zona, 'Se guarda en ' + ESPERA_SP_MS / 1000 + ' s...');
    temporizador = setTimeout(function() {
      spPendiente[zona] = { valor: valor, hasta: Date.now() + 6000 };
      sendCommand(sld.dataset.action, valor);
      setText('spEstado' + zona, 'Guardado: ' + valor + ' \u00B0C');
    }, ESPERA_SP_MS);
  });
});

// Ajustes enteros (velocidad)
document.querySelectorAll('.adj-btn:not(.adj-pid)').forEach(function(btn) {
  btn.addEventListener('click', function() {
    var action = this.dataset.action;
    var step = parseInt(this.dataset.step);
    var current = parseInt(this.parentElement.querySelector('.adj-value').textContent);
    if (isNaN(current)) return;
    var newVal = current + step;

    if (action === 'set_velocidad') {
      if (newVal < 9) newVal = 9;
      if (newVal > 90) newVal = 90;
      newVal = rpmToHz(newVal);
    }

    sendCommand(action, newVal);
  });
});

// Ajustes PID (decimales)
document.querySelectorAll('.adj-pid').forEach(function(btn) {
  btn.addEventListener('click', function() {
    var action = this.dataset.action;
    var step = parseFloat(this.dataset.step);
    var current = parseFloat(this.parentElement.querySelector('.adj-value').textContent);
    if (isNaN(current)) return;
    var newVal = Math.round((current + step) * 100) / 100;
    var max = (action === 'set_pid_ki') ? 10 : 50;
    if (newVal < 0) newVal = 0;
    if (newVal > max) newVal = max;
    sendCommand(action, newVal);
  });
});

// ========================================
// GRAFICO DE TENDENCIAS
// ========================================

function niceMax(v, step) { return Math.ceil(v / step) * step; }

function drawChart() {
  var canvas = document.getElementById('chartCanvas');
  var rect = canvas.getBoundingClientRect();
  if (rect.width === 0) return;

  var ctx = canvas.getContext('2d');
  var dpr = window.devicePixelRatio || 1;
  canvas.width = rect.width * dpr;
  canvas.height = rect.height * dpr;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  var w = rect.width;
  var h = rect.height;
  ctx.clearRect(0, 0, w, h);

  var cs = getComputedStyle(document.documentElement);
  var cLine = cs.getPropertyValue('--line').trim();
  var cDim = cs.getPropertyValue('--text-dim').trim();
  var cFaint = cs.getPropertyValue('--text-faint').trim();

  var pad = { top: 12, right: 46, bottom: 26, left: 46 };
  var cw = w - pad.left - pad.right;
  var ch = h - pad.top - pad.bottom;
  var now = Date.now() / 1000;
  var from = now - chartWindow;

  var idx = [];
  for (var i = 0; i < sensorHistory.timestamps.length; i++) {
    if (sensorHistory.timestamps[i] >= from) idx.push(i);
  }

  var tVals = [];
  var rVals = [];
  idx.forEach(function(i) {
    tVals.push(sensorHistory.t1[i], sensorHistory.t2[i]);
    rVals.push(sensorHistory.rpm[i]);
  });

  var tMin = 0, tMax = 100, rMax = 10;
  if (tVals.length) {
    tMin = Math.max(0, Math.floor((Math.min.apply(null, tVals) - 5) / 10) * 10);
    tMax = niceMax(Math.max.apply(null, tVals) + 5, 10);
    if (tMax - tMin < 20) tMax = tMin + 20;
    rMax = Math.max(10, niceMax(Math.max.apply(null, rVals) + 2, 5));
  }

  ctx.font = '10px Arial, Helvetica, sans-serif';
  ctx.lineWidth = 1;
  for (var g = 0; g <= 4; g++) {
    var gy = pad.top + (ch / 4) * g;
    ctx.strokeStyle = cLine;
    ctx.beginPath();
    ctx.moveTo(pad.left, gy);
    ctx.lineTo(w - pad.right, gy);
    ctx.stroke();

    ctx.fillStyle = cDim;
    ctx.textBaseline = 'middle';
    ctx.textAlign = 'right';
    ctx.fillText(Math.round(tMax - ((tMax - tMin) / 4) * g), pad.left - 6, gy);
    ctx.textAlign = 'left';
    ctx.fillText(Math.round(rMax - (rMax / 4) * g), w - pad.right + 6, gy);
  }

  if (idx.length < 2) {
    ctx.fillStyle = cFaint;
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.font = '12px Arial, Helvetica, sans-serif';
    ctx.fillText('SIN DATOS EN LA VENTANA', pad.left + cw / 2, pad.top + ch / 2);
  } else {
    var series = [
      { data: sensorHistory.t1, color: '#d97706', min: tMin, max: tMax },
      { data: sensorHistory.t2, color: '#e11d48', min: tMin, max: tMax },
      { data: sensorHistory.rpm, color: '#0284c7', min: 0, max: rMax },
    ];
    series.forEach(function(s) {
      ctx.strokeStyle = s.color;
      ctx.lineWidth = 2;
      ctx.lineJoin = 'round';
      ctx.beginPath();
      idx.forEach(function(i, n) {
        var x = pad.left + ((sensorHistory.timestamps[i] - from) / chartWindow) * cw;
        var y = pad.top + ch - ((s.data[i] - s.min) / ((s.max - s.min) || 1)) * ch;
        if (n === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      });
      ctx.stroke();
    });
  }

  ctx.fillStyle = cDim;
  ctx.font = '10px Arial, Helvetica, sans-serif';
  ctx.textBaseline = 'top';
  var labels = [['-' + chartWindow + 's', 'left', pad.left], ['-' + Math.round(chartWindow / 2) + 's', 'center', pad.left + cw / 2], ['ahora', 'right', pad.left + cw]];
  labels.forEach(function(l) {
    ctx.textAlign = l[1];
    ctx.fillText(l[0], l[2], h - pad.bottom + 8);
  });
}

// ========================================
// SOCKET.IO
// ========================================

socket.on('connect', function() {
  addLog('Conectado al servidor', 'info');
});

socket.on('disconnect', function() {
  document.getElementById('statusDot').className = 'status-dot';
  setText('statusText', 'Servidor desconectado');
  var badge = document.getElementById('alarmBadge');
  badge.dataset.level = 'warn';
  setText('alarmText', 'Sin comunicación');
  addLog('Conexion perdida', 'danger');
});

socket.on('state_update', function(s) {
  updateUI(s);

  if (!s.wifi) { drawChart(); return; }

  var ts = Date.now() / 1000;
  sensorHistory.t1.push(s.temp_actual1);
  sensorHistory.t2.push(s.temp_actual2);
  sensorHistory.rpm.push(s.rpm_actual);
  sensorHistory.timestamps.push(ts);

  while (sensorHistory.timestamps.length && sensorHistory.timestamps[0] < ts - HISTORY_SECONDS) {
    sensorHistory.t1.shift();
    sensorHistory.t2.shift();
    sensorHistory.rpm.shift();
    sensorHistory.timestamps.shift();
  }

  drawChart();
});

document.querySelectorAll('.chart-tabs .tab').forEach(function(tab) {
  tab.addEventListener('click', function() {
    document.querySelectorAll('.chart-tabs .tab').forEach(function(t) { t.classList.remove('active'); });
    this.classList.add('active');
    chartWindow = parseInt(this.dataset.window);
    drawChart();
  });
});

window.addEventListener('resize', drawChart);
drawChart();
addLog('Aplicacion lista', 'info');
