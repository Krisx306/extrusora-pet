/*
  Firmware ESP32 - Extrusora PET
  Lee temperatura (MAX6675) y RPM (FC-03)
  Envia datos por HTTP POST al servidor Flask cada 500ms
*/

#include <WiFi.h>
#include <HTTPClient.h>

// ============================================================
// CONFIGURACION - MODIFICAR ESTOS VALORES
// ============================================================

// WiFi
const char* WIFI_SSID     = "TU_RED_WIFI";
const char* WIFI_PASSWORD = "TU_CLAVE_WIFI";

// IP del computador donde corre el servidor Flask
// Ejecutar en terminal: ipconfig (Windows) o ifconfig (Mac/Linux)
const char* SERVER_IP   = "192.168.1.100";
const int   SERVER_PORT = 5050;

// ============================================================
// PINES - Conexion fisica de sensores
// ============================================================

// Termopar MAX6675 (SPI manual)
const int PIN_MAX6675_CLK = 18;   // SCK  -> GPIO18
const int PIN_MAX6675_CS  = 5;    // CS   -> GPIO5
const int PIN_MAX6675_DO  = 19;   // SO   -> GPIO19

// Sensor RPM FC-03 (interrupcion)
const int PIN_RPM_SENSOR = 2;     // D0   -> GPIO2

// LED indicador (built-in)
const int PIN_LED = 2;

// ============================================================
// CONFIGURACION RPM
// ============================================================

const int RANURAS_DISCO = 20;     // Numero de ranuras del disco encoder

// ============================================================
// VARIABLES GLOBALES
// ============================================================

volatile unsigned long pulseCount = 0;
unsigned long lastRpmCalcTime = 0;
float currentRpm = 0.0;
float currentTemp = 0.0;

unsigned long lastSendTime = 0;
const unsigned long SEND_INTERVAL = 500; // Enviar cada 500ms

String serverUrl;

// ============================================================
// FUNCION: Leer temperatura del MAX6675
// ============================================================

float readMAX6675() {
  uint16_t value = 0;

  digitalWrite(PIN_MAX6675_CS, LOW);
  delayMicroseconds(10);

  for (int i = 15; i >= 0; i--) {
    digitalWrite(PIN_MAX6675_CLK, HIGH);
    delayMicroseconds(10);
    if (digitalRead(PIN_MAX6675_DO)) {
      value |= (1 << i);
    }
    digitalWrite(PIN_MAX6675_CLK, LOW);
    delayMicroseconds(10);
  }

  digitalWrite(PIN_MAX6675_CS, HIGH);

  // Bit 2 = 1 significa termopar desconectado
  if (value & 0x04) {
    Serial.println("[ERROR] Termopar no conectado");
    return -1.0;
  }

  // Bits 15-3 contienen la temperatura, resolucion 0.25°C
  value >>= 3;
  return value * 0.25;
}

// ============================================================
// FUNCION: Interrupcion del sensor RPM
// ============================================================

void IRAM_ATTR onRpmPulse() {
  pulseCount++;
}

// ============================================================
// FUNCION: Calcular RPM
// ============================================================

float calculateRpm() {
  unsigned long now = millis();
  unsigned long elapsed = now - lastRpmCalcTime;

  if (elapsed < 100) return currentRpm; // Minimo 100ms entre calculos

  noInterrupts();
  unsigned long pulses = pulseCount;
  pulseCount = 0;
  interrupts();

  lastRpmCalcTime = now;

  // RPM = (pulsos / ranuras) * (60000 / tiempo_ms)
  float rpm = ((float)pulses / RANURAS_DISCO) * (60000.0 / elapsed);
  return rpm;
}

// ============================================================
// FUNCION: Conectar WiFi
// ============================================================

void connectWiFi() {
  Serial.print("[WiFi] Conectando a ");
  Serial.println(WIFI_SSID);

  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);

  int attempts = 0;
  while (WiFi.status() != WL_CONNECTED && attempts < 30) {
    delay(500);
    Serial.print(".");
    attempts++;
  }

  if (WiFi.status() == WL_CONNECTED) {
    Serial.println();
    Serial.print("[WiFi] Conectado! IP: ");
    Serial.println(WiFi.localIP());
  } else {
    Serial.println();
    Serial.println("[WiFi] ERROR: No se pudo conectar");
    Serial.println("[WiFi] Verificar SSID y password");
  }
}

// ============================================================
// FUNCION: Enviar datos al servidor Flask
// ============================================================

bool sendData(float temp, float rpm) {
  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("[HTTP] WiFi desconectado, reconectando...");
    connectWiFi();
    return false;
  }

  HTTPClient http;
  http.begin(serverUrl);
  http.addHeader("Content-Type", "application/json");

  // Construir JSON manualmente (sin libreria externa)
  String json = "{\"temp\":";
  json += String(temp, 1);
  json += ",\"rpm\":";
  json += String(rpm, 1);
  json += "}";

  int httpCode = http.POST(json);

  if (httpCode == 200) {
    Serial.print("[OK] Temp: ");
    Serial.print(temp, 1);
    Serial.print(" C | RPM: ");
    Serial.print(rpm, 1);
    Serial.println();
  } else {
    Serial.print("[HTTP] Error codigo: ");
    Serial.println(httpCode);
  }

  http.end();
  return (httpCode == 200);
}

// ============================================================
// SETUP
// ============================================================

void setup() {
  Serial.begin(115200);
  Serial.println();
  Serial.println("================================");
  Serial.println("  Extrusora PET - ESP32");
  Serial.println("================================");

  // Construir URL del servidor
  serverUrl = "http://";
  serverUrl += SERVER_IP;
  serverUrl += ":";
  serverUrl += SERVER_PORT;
  serverUrl += "/api/sensor";

  Serial.print("[Config] Servidor: ");
  Serial.println(serverUrl);

  // Configurar pines MAX6675
  pinMode(PIN_MAX6675_CLK, OUTPUT);
  pinMode(PIN_MAX6675_CS, OUTPUT);
  pinMode(PIN_MAX6675_DO, INPUT);
  digitalWrite(PIN_MAX6675_CS, HIGH);
  digitalWrite(PIN_MAX6675_CLK, LOW);

  // Configurar pin RPM con interrupcion
  pinMode(PIN_RPM_SENSOR, INPUT_PULLUP);
  attachInterrupt(digitalPinToInterrupt(PIN_RPM_SENSOR), onRpmPulse, FALLING);

  // Conectar WiFi
  connectWiFi();

  lastRpmCalcTime = millis();
  lastSendTime = millis();

  Serial.println("[Listo] Iniciando lectura de sensores...");
  Serial.println();
}

// ============================================================
// LOOP
// ============================================================

void loop() {
  unsigned long now = millis();

  if (now - lastSendTime >= SEND_INTERVAL) {
    lastSendTime = now;

    // Leer sensores
    currentTemp = readMAX6675();
    currentRpm = calculateRpm();

    // Si el termopar falla, no enviar dato corrupto
    if (currentTemp < 0) {
      currentTemp = 0;
    }

    // Enviar al servidor
    sendData(currentTemp, currentRpm);
  }
}
