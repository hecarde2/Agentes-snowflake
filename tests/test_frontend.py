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
        app.button(key="chat-open").click().run()

        app.chat_input[0].set_value("Primera pregunta").run()
        app.chat_input[0].set_value("Pregunta de seguimiento").run()

        self.assertFalse(app.exception)
        self.assertEqual(responder.call_count, 2)
        self.assertEqual(
            responder.call_args.kwargs["historial"][-1]["texto"],
            "Respuesta simulada",
        )
        app.button(key="chat-close").click().run()
        app.button(key="chat-open").click().run()
        self.assertEqual(responder.call_count, 2)
        self.assertEqual(len(app.chat_input), 1)

    def test_chat_inicia_colapsado_y_puede_minimizarse(self):
        app = AppTest.from_file(str(RUTA_FRONTEND)).run()

        self.assertEqual(len(app.chat_input), 0)
        app.button(key="chat-open").click().run()
        self.assertEqual(len(app.chat_input), 1)

        app.button(key="chat-close").click().run()
        self.assertEqual(len(app.chat_input), 0)
        self.assertFalse(app.exception)


if __name__ == "__main__":
    unittest.main()
