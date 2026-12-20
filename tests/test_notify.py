import io
import json
import os
import unittest
from unittest.mock import patch

from scripts import notify


class SendEmailTests(unittest.TestCase):
    def test_sends_plain_text_to_the_project_owner(self):
        response = io.BytesIO(b'{"id":"email_123"}')
        with (
            patch.dict(
                os.environ,
                {
                    "RESEND_API_KEY": "test-key",
                    "RESEND_FROM_EMAIL": "agent@example.test",
                },
                clear=True,
            ),
            patch("scripts.notify.urlopen", return_value=response) as urlopen,
        ):
            email_id = notify.send_email("Daily report", "Report body")

        self.assertEqual(email_id, "email_123")
        request = urlopen.call_args.args[0]
        self.assertEqual(request.full_url, notify.RESEND_API_URL)
        self.assertEqual(request.get_header("Authorization"), "Bearer test-key")
        payload = json.loads(request.data)
        self.assertEqual(payload["to"], ["kalyadm542@gmail.com"])
        self.assertEqual(payload["subject"], "Daily report")
        self.assertEqual(payload["text"], "Report body")

    def test_requires_credentials_without_making_a_request(self):
        with (
            patch.dict(os.environ, {}, clear=True),
            patch("scripts.notify.urlopen") as urlopen,
        ):
            with self.assertRaisesRegex(RuntimeError, "RESEND_API_KEY"):
                notify.send_email()

        urlopen.assert_not_called()


if __name__ == "__main__":
    unittest.main()
