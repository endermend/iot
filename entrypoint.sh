#!/bin/sh
set -e

# Переводим аргумент в верхний регистр (на случай, если ввели 'worker' вместо 'WORKER')
MODE=$(echo "$1" | tr '[:lower:]' '[:upper:]')

case "$MODE" in
    "WORKER")
        echo "--> Запуск приложения в режиме WORKER..."
        exec python -m src.lab2.worker
        ;;
    "TEST")
        echo "--> Запуск приложения в режиме TEST..."
        exec python -m src.lab2.test_anomalies
        ;;
    "GENERATOR")
        echo "--> Запуск приложения в режиме GENERATOR..."
        exec python -m src.iot.generator
        ;;
    *)
        echo "--> Режим не указан или не распознан ('$1'). Запуск WORKER по умолчанию..."
        exec python -m src.lab2.worker
        ;;
esac
