# Nutripet (IoT)

Proyecto académico basado en ESP8266 que integra hardware + firmware + interfaz web embebida.

## Descripción

Sistema IoT diseñado para calcular y dispensar porciones de alimento de manera automática y precisa.

El dispositivo ejecuta un servidor web interno que permite configurar:

- Horarios de alimentación
- Peso del perro
- Tamaño de porciones
- Tipo de alimento

La interfaz web (HTML, CSS y JavaScript) se encuentra embebida directamente en el firmware del microcontrolador.

## Tecnologías Utilizadas

ESP8266 (NodeMCU)  
Arduino IDE  
Programación en C/C++ (.ino)  
HTML / CSS / JavaScript (web embebida)  
Comunicación HTTP  
Sincronización horaria NTP  
ThingSpeak (visualización de datos en la nube)

## Instalación

1. Copiá `secrets.example.h` como `secrets.h` y completá tus datos de WiFi y ThingSpeak.
2. Abrí `codigo.ino` en Arduino IDE y cargalo en el ESP8266.

## Funcionalidades

- Cálculo automático de raciones
- Sistema de dispensación mediante servo
- Sincronización horaria vía NTP
- Panel web de configuración
- Visualización de datos en la nube

## Prototipo

![Prototipo](assets/foto1.jpg)

## Interfaz web: antes y ahora

### Antes (2024)

<p>
  <img src="assets/web-2024-1.png" alt="Interfaz 2024 - estado" width="49%">
  <img src="assets/web-2024-2.png" alt="Interfaz 2024 - configuración" width="49%">
</p>

### Ahora (2026) — NutriPet

<p>
  <img src="assets/web-2026-1.png" alt="Interfaz 2026 - estado" width="49%">
  <img src="assets/web-2026-2.png" alt="Interfaz 2026 - configuración" width="49%">
</p>
