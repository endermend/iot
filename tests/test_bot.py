"""Offline tests for the Telegram MQTT adapter."""

import asyncio
import json
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

from pydantic import SecretStr

from iot.presentation.bot import run_bot


class BotTests(unittest.TestCase):
    def setUp(self):
        self.client = MagicMock()
        self.client.publish.return_value.rc = 0
        self.client.publish.return_value.is_published.return_value = True
        settings = SimpleNamespace(
            telegram_bot_token=SecretStr("synthetic-token"),
            telegram_chat_id=123,
            override_topic="test/override",
        )
        self.application = MagicMock()
        with patch("iot.presentation.bot.Application") as application, patch(
            "iot.presentation.bot.CommandHandler"
        ) as handler:
            application.builder.return_value.token.return_value.build.return_value = self.application
            run_bot(self.client, settings)
            self.callback = handler.call_args_list[0].args[1]

    def test_wrong_chat_does_not_publish_or_reply(self):
        message = SimpleNamespace(text="/auto 1234", reply_text=AsyncMock())
        update = SimpleNamespace(effective_chat=SimpleNamespace(id=456), effective_message=message)
        asyncio.run(self.callback(update, SimpleNamespace(args=["1234"])))
        self.client.publish.assert_not_called()
        message.reply_text.assert_not_called()

    def test_authorized_command_publishes_and_reply_does_not_echo_pin(self):
        message = SimpleNamespace(text="/force_on 1234 device-1", reply_text=AsyncMock())
        update = SimpleNamespace(effective_chat=SimpleNamespace(id=123), effective_message=message)
        asyncio.run(self.callback(update, SimpleNamespace(args=["1234", "device-1"])))
        args, kwargs = self.client.publish.call_args
        self.assertEqual(args[0], "test/override")
        self.assertEqual(json.loads(args[1]), {"mode": "FORCE_ON", "pin": "1234", "device_id": "device-1"})
        self.assertEqual(kwargs, {"qos": 1, "retain": False})
        reply = message.reply_text.await_args.args[0]
        self.assertNotIn("1234", reply)
        self.assertIn("broker acknowledged", reply)
        self.assertIn("not confirmed", reply)


if __name__ == "__main__":
    unittest.main()
