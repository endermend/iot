#!/bin/sh
set -eu

: "${INFLUX_READ_TOKEN:?Для источника Grafana требуется INFLUX_READ_TOKEN}"
: "${TELEGRAM_BOT_TOKEN:?Для оповещений требуется TELEGRAM_BOT_TOKEN}"
: "${TELEGRAM_CHAT_ID:?Для оповещений требуется TELEGRAM_CHAT_ID}"
: "${IOT_STUDENT_ID:?Для оповещений требуется IOT_STUDENT_ID или STUDENT_ID}"

case "${TELEGRAM_CHAT_ID#-}" in
    ""|*[!0-9]*)
        echo "TELEGRAM_CHAT_ID должен быть целым числом" >&2
        exit 1
        ;;
esac
case "$IOT_STUDENT_ID" in
    *[!a-zA-Z0-9_.-]*)
        echo "IOT_STUDENT_ID должен содержать только латиницу, цифры, точки, дефисы и подчёркивания" >&2
        exit 1
        ;;
esac

# Grafana преобразует числовую подстановку из окружения в число.
# Рендерим Chat ID заранее, чтобы YAML передал его приёмнику как строку.
umask 077
GF_PATHS_PROVISIONING=$(mktemp -d)
export GF_PATHS_PROVISIONING
mkdir "$GF_PATHS_PROVISIONING/datasources" "$GF_PATHS_PROVISIONING/alerting"
cp /opt/iot/provisioning/datasources/influx.yml "$GF_PATHS_PROVISIONING/datasources/"
sed -e "s/@TELEGRAM_CHAT_ID@/$TELEGRAM_CHAT_ID/" -e "s/@IOT_STUDENT_ID@/$IOT_STUDENT_ID/" < /opt/iot/provisioning/alerting/alerts.yml > "$GF_PATHS_PROVISIONING/alerting/alerts.yml"
exec /run.sh
