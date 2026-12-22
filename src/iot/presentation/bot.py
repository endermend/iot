"""Telegram commands for publishing manual control requests."""

import asyncio
import json
import logging
import re

from paho.mqtt.client import Client, MQTT_ERR_SUCCESS
from telegram import Update
from telegram.error import InvalidToken
from telegram.ext import Application, CommandHandler, ContextTypes

from iot.infrastructure.settings import Settings

logger = logging.getLogger(__name__)
COMMANDS = {"auto": "AUTO", "force_on": "FORCE_ON", "force_off": "FORCE_OFF"}


def run_bot(client: Client, settings: Settings) -> None:
    """Run the Telegram polling loop using an existing MQTT publishing session."""
    if settings.telegram_bot_token is None or settings.telegram_chat_id is None:
        raise ValueError("Telegram bot token and chat ID are required")

    async def handle_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        if update.effective_chat is None or update.effective_chat.id != settings.telegram_chat_id:
            return
        message = update.effective_message
        if message is None or not message.text:
            return
        command = message.text.split()[0].split("@")[0][1:].lower()
        if command not in COMMANDS:
            return
        args = context.args or []
        if not 1 <= len(args) <= 2 or re.fullmatch(r"[0-9]{4}", args[0]) is None:
            await message.reply_text("Usage: /auto|/force_on|/force_off PIN [device_id] (PIN: four digits)")
            return
        payload = {"mode": COMMANDS[command], "pin": args[0]}
        if len(args) == 2:
            payload["device_id"] = args[1]
        try:
            info = client.publish(settings.override_topic, json.dumps(payload), qos=1, retain=False)
            if info.rc != MQTT_ERR_SUCCESS:
                raise RuntimeError("MQTT publish failed")
            async with asyncio.timeout(10):
                while not info.is_published():
                    await asyncio.sleep(0.05)
        except (RuntimeError, ValueError, TimeoutError):
            logger.warning("Failed to publish control request")
            await message.reply_text("MQTT publication failed or was not acknowledged.")
            return
        await message.reply_text("MQTT broker acknowledged the request; worker acceptance is not confirmed.")

    application = Application.builder().token(settings.telegram_bot_token.get_secret_value()).build()
    for command in COMMANDS:
        application.add_handler(CommandHandler(command, handle_command))
    try:
        with asyncio.Runner() as runner:
            runner.get_loop()
            application.run_polling(close_loop=False)
    except InvalidToken:
        raise RuntimeError("Telegram bot token was rejected") from None
