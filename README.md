# Acoustic Camera — визуализация источников шума транспорта

**Author:** Jakhangir Aushakmanov · **Team:** STEAM_VICTORY · ORTAQ 2026

> **Status: MVP in development.** The PC software has been checked in simulation only. The firmware has not yet been tested on hardware.

*A 16-microphone acoustic camera (INMP441 + Raspberry Pi Pico) that overlays a sound-direction heat map on camera video.*

## Проблема
Переоборудованный транспорт (например, прямоточные выхлопы) создаёт сильный шум, и в потоке трудно определить, какая именно машина его издаёт.

## Идея
Звук доходит до разных микрофонов в разное время. По этим задержкам программа находит направление на самый громкий источник и показывает его поверх видео.

`16× INMP441 → Raspberry Pi Pico (I²S, PIO + DMA) → USB → Mac (Delay-and-Sum) → тепловая карта на видео`

## Компоненты
- 16 × INMP441 (I²S MEMS)
- Raspberry Pi Pico (RP2040)
- камера, компьютер (Mac)
- резисторы 47 Ω (SCK, WS), 100 кОм (подтяжка каждой линии SD к GND), конденсаторы 100 нФ (на каждый микрофон) и 100 мкФ (у Pico)

## Подключение
| Сигнал | Pico |
|---|---|
| SCK (все микрофоны, через 47 Ω) | GP10 |
| WS (все микрофоны, через 47 Ω) | GP11 |
| SD, пары 1–8 | GP2–GP9 |
| Питание микрофонов | 3V3, GND |

В каждой паре: нечётный микрофон L/R → 3V3, чётный L/R → GND.

## Параметры
| Параметр | Значение |
|---|---|
| Частота дискретизации | 16 кГц |
| SCK | 1.024 МГц |
| Блок | 1024 отсчёта |
| Рабочая полоса | 1.5–4 кГц |
| Обзор (по умолчанию) | 60° × 45° |

## Структура
```
code/firmware/main_v2.py   прошивка MicroPython (на плате сохранить как main.py)
code/pc/acoustic_camera.py обработка и визуализация
code/pc/test_beamformer.py проверка алгоритма на модели
code/pc/requirements.txt
CAD/                       3D-модели и чертежи корпуса
```

## Запуск
```bash
cd code/pc
pip install -r requirements.txt
python test_beamformer.py          # проверка на модели
python acoustic_camera.py --sim    # демонстрация без железа
python acoustic_camera.py --port /dev/cu.usbmodemXXXX --camera 0
```

## Ограничения
- низкие частоты выхлопа плохо локализуются решёткой диаметром около 32 см;
- определяется направление (углы), а не GPS-координаты;
- это не сертифицированный шумомер.

## Планы
- сборка и испытания всех 16 каналов, калибровка с камерой;
- обнаружение машин и номерных знаков (компьютерное зрение);
- классификация типа шума нейросетью;
- помощник на базе облачной LLM для отчётов;
- передача материалов уполномоченным органам (решение принимает человек).

---
© 2026 Jakhangir Aushakmanov
