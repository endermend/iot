COMPOSE ?= docker compose
DOCKER ?= docker
BROKER_NAME ?= iot_mqtt
BROKER_PORT ?= 1883
LED_TOPIC ?= +/+/led

.PHONY: up led logs

up:
	$(COMPOSE) up -d --wait influxdb
	@set -eu; \
	influxdb="$$($(COMPOSE) ps -q influxdb)"; \
	network="$$($(DOCKER) inspect -f '{{range $$name, $$_ := .NetworkSettings.Networks}}{{println $$name}}{{end}}' "$$influxdb")"; \
	[ -n "$$network" ] && [ "$$(printf '%s\n' "$$network" | wc -l)" -eq 1 ] || { echo 'Cannot determine the InfluxDB network' >&2; exit 1; }; \
	if $(DOCKER) container inspect "$(BROKER_NAME)" >/dev/null 2>&1; then \
		$(DOCKER) inspect -f '{{range $$name, $$net := .NetworkSettings.Networks}}{{if eq $$name "'"$$network"'"}}{{range $$net.Aliases}}{{println .}}{{end}}{{end}}{{end}}' "$(BROKER_NAME)" | grep -qx mqtt || { echo 'Existing broker lacks the mqtt network alias' >&2; exit 1; }; \
		$(DOCKER) inspect -f '{{range (index .HostConfig.PortBindings "1883/tcp")}}{{.HostIp}}:{{.HostPort}}{{end}}' "$(BROKER_NAME)" | grep -Fxq '127.0.0.1:$(BROKER_PORT)' || { echo 'Existing broker has an unexpected port binding' >&2; exit 1; }; \
		$(DOCKER) start "$(BROKER_NAME)" >/dev/null; \
	else \
		$(DOCKER) run -d --name "$(BROKER_NAME)" --network "$$network" --network-alias mqtt \
			-p "127.0.0.1:$(BROKER_PORT):1883" --user 1883:1883 --entrypoint /bin/sh eclipse-mosquitto:2.0 -c \
			'printf "%s\n" "listener 1883" "allow_anonymous true" "persistence false" > /tmp/lab.conf && exec mosquitto -c /tmp/lab.conf' >/dev/null; \
	fi; \
	attempt=0; until $(DOCKER) exec "$(BROKER_NAME)" mosquitto_sub -h mqtt -t '$$SYS/broker/version' -C 1 -W 3 >/dev/null 2>&1; do \
		attempt=$$((attempt + 1)); [ "$$attempt" -lt 10 ] || { echo 'MQTT broker did not become ready' >&2; exit 1; }; sleep 1; \
	done
	IOT_BROKER_URL=mqtt IOT_WORKER_PORT=1883 $(COMPOSE) --profile bot --profile generate up -d --build --wait --no-deps worker bot generator

led:
	$(DOCKER) exec -i "$(BROKER_NAME)" mosquitto_sub -h 127.0.0.1 -q 1 -v -t '$(LED_TOPIC)'

logs:
	$(COMPOSE) --profile bot --profile generate logs -f worker bot generator
