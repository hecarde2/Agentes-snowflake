import unittest
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

RUTA_FRONTEND = Path(__file__).resolve().parents[1] / "frontend" / "app_ui.py"


class ChatFrontendTests(unittest.TestCase):
    @patch(
        "backend.app.responder_pregunta",
        return_value={
            "respuesta": "Respuesta simulada",
            "delegados": [],
            "agente": "coordinador",
        },
    )
    def test_chat_envia_el_historial_al_backend(self, responder):
        app = AppTest.from_file(str(RUTA_FRONTEND)).run()

        app.chat_input[0].set_value("Primera pregunta").run()
        app.chat_input[0].set_value("Pregunta de seguimiento").run()

        self.assertFalse(app.exception)
        self.assertEqual(responder.call_count, 2)
        self.assertEqual(
            responder.call_args.kwargs["historial"][-1]["texto"],
            "Respuesta simulada",
        )


if __name__ == "__main__":
    unittest.main()
