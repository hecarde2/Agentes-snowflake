import unittest
from unittest.mock import MagicMock, patch

from backend import app


class HistorialChatTests(unittest.TestCase):
    def test_historial_conserva_turnos_y_descarta_saludo_inicial(self):
        contenidos = app._construir_contenidos(
            [
                {"rol": "assistant", "texto": "Saludo inicial"},
                {"rol": "user", "texto": "Primera pregunta"},
                {"rol": "assistant", "texto": "Primera respuesta"},
                {"rol": "user", "texto": "Pregunta pendiente"},
            ],
            "Nueva pregunta",
        )

        self.assertEqual(
            [contenido.role for contenido in contenidos],
            ["user", "model", "user"],
        )
        self.assertEqual(
            contenidos[-1].parts[0].text,
            "Pregunta pendiente\n\nNueva pregunta",
        )

    def test_historial_ignora_mensajes_fallidos_y_limita_su_tamano(self):
        historial = []
        for indice in range(16):
            historial.extend(
                [
                    {"rol": "user", "texto": f"Pregunta {indice}"},
                    {"rol": "assistant", "texto": f"Respuesta {indice}"},
                ]
            )

        contenidos = app._construir_contenidos(historial, "Pregunta actual")

        self.assertLessEqual(len(contenidos), 13)
        self.assertEqual(contenidos[0].parts[0].text, "Pregunta 10")
        self.assertEqual(contenidos[-1].parts[0].text, "Pregunta actual")


class EnrutamientoAgentesTests(unittest.TestCase):
    @patch.object(app, "_consultar_agente", return_value="Respuesta técnica")
    @patch.object(app.genai, "Client")
    @patch.object(app, "_clave_gemini", return_value="clave-de-prueba")
    def test_agente_especialista_recibe_el_historial(
        self, _clave, cliente, consultar_agente
    ):
        historial = [{"rol": "user", "texto": "Pregunta anterior"}]

        resultado = app.responder_pregunta("ingenieria", "Pregunta nueva", historial)

        self.assertEqual(resultado["respuesta"], "Respuesta técnica")
        self.assertEqual(resultado["agente"], "ingenieria")
        consultar_agente.assert_called_once_with(
            cliente.return_value,
            "ingenieria",
            "Pregunta nueva",
            historial=historial,
        )

    @patch.object(
        app,
        "_consultar_agente",
        side_effect=["Análisis SQL", "Análisis de auditoría", "Plan consolidado"],
    )
    @patch.object(app.genai, "Client")
    @patch.object(app, "_clave_gemini", return_value="clave-de-prueba")
    def test_coordinador_consulta_a_ambos_especialistas(
        self, _clave, cliente, consultar_agente
    ):
        historial = [{"rol": "user", "texto": "Conversación previa"}]

        resultado = app.responder_pregunta("coordinador", "Problema mixto", historial)

        self.assertEqual(resultado["respuesta"], "Plan consolidado")
        self.assertEqual(len(resultado["delegados"]), 2)
        self.assertEqual(
            [llamada.args[1] for llamada in consultar_agente.call_args_list],
            ["ingenieria", "auditoria", "coordinador"],
        )
        self.assertTrue(
            all(
                llamada.kwargs["historial"] == historial
                for llamada in consultar_agente.call_args_list
            )
        )
        prompt_final = consultar_agente.call_args.args[2]
        self.assertIn("El usuario ha identificado explícitamente un problema mixto", prompt_final)
        self.assertIn("problema mixto", prompt_final)

    @patch.object(
        app,
        "_consultar_agente",
        side_effect=[
            "Revisar SQL y medir rendimiento.",
            "Validar calidad y controles de acceso.",
            "No soy el agente adecuado para esta solicitud. Cambia a ese perfil.",
        ],
    )
    @patch.object(app.genai, "Client")
    @patch.object(app, "_clave_gemini", return_value="clave-de-prueba")
    def test_coordinador_desglosa_solicitud_mixta_aunque_modelo_la_derive(
        self, _clave, cliente, consultar_agente
    ):
        historial = [
            {"rol": "user", "texto": "Divide un problema mixto en subtareas."},
            {
                "rol": "assistant",
                "texto": "No soy el agente adecuado. Cambia al perfil de Ingeniería.",
            },
        ]

        resultado = app.responder_pregunta(
            "coordinador",
            "Divide un problema mixto (rendimiento + calidad + seguridad) en subtareas.",
            historial,
        )

        self.assertIn("## 3. Plan de acción", resultado["respuesta"])
        self.assertIn("Ingeniería SQL y Rendimiento", resultado["respuesta"])
        self.assertIn("Auditoría (Calidad y Seguridad)", resultado["respuesta"])
        self.assertNotIn("No soy el agente adecuado", resultado["respuesta"])
        self.assertEqual(len(consultar_agente.call_args_list), 3)
        self.assertEqual(
            consultar_agente.call_args_list[0].kwargs["historial"],
            [{"rol": "user", "texto": "Divide un problema mixto en subtareas."}],
        )
        self.assertEqual(
            consultar_agente.call_args_list[2].kwargs["historial"],
            [{"rol": "user", "texto": "Divide un problema mixto en subtareas."}],
        )

    @patch.object(app.genai, "Client")
    def test_pregunta_vacia_se_rechaza_antes_de_crear_cliente(self, cliente):
        with self.assertRaisesRegex(ValueError, "Escribe una pregunta"):
            app.responder_pregunta("ingenieria", "  ")

        cliente.assert_not_called()


class ConsultaSoloLecturaTests(unittest.TestCase):
    def test_bloquea_escrituras_antes_de_conectar(self):
        salida = app.consultar_snowflake("DELETE FROM RAW.VENTAS")

        self.assertIn("ACCESO BLOQUEADO", salida)
        self.assertIn("DELETE", salida)

    def test_bloquea_multiples_sentencias(self):
        salida = app.consultar_snowflake("SELECT 1; SELECT 2")

        self.assertIn("ACCESO BLOQUEADO", salida)
        self.assertIn("múltiples sentencias", salida)

    @patch.object(app.snowflake.connector, "connect")
    def test_bloquea_roles_administrativos(self, conectar):
        with patch.dict(app.os.environ, {"SNOWFLAKE_ROLE": "SYSADMIN"}):
            salida = app.consultar_snowflake("SELECT 1")

        self.assertIn("mínimo privilegio", salida)
        conectar.assert_not_called()


class DiagnosticoConexionTests(unittest.TestCase):
    @patch.object(app.snowflake.connector, "connect")
    def test_consulta_usa_timeouts_de_conexion_y_sentencia(self, conectar):
        conexion = MagicMock()
        cursor = conexion.cursor.return_value
        cursor.description = [("OK",)]
        cursor.fetchmany.return_value = [(1,)]
        conectar.return_value = conexion

        with patch.object(app, "_snowflake_configurado", return_value=True), patch.dict(
            app.os.environ, {"SNOWFLAKE_ROLE": "R_ANALISIS"}
        ):
            salida = app.consultar_snowflake("SELECT 1")

        self.assertIn("1", salida)
        self.assertEqual(
            conectar.call_args.kwargs["session_parameters"],
            {"STATEMENT_TIMEOUT_IN_SECONDS": 20},
        )
        self.assertEqual(conectar.call_args.kwargs["login_timeout"], 5)
        self.assertEqual(conectar.call_args.kwargs["network_timeout"], 20)
        self.assertEqual(conectar.call_args.kwargs["socket_timeout"], 20)
        cursor.execute.assert_called_once_with("SELECT 1")

    @patch.object(app, "_consultar_snowflake", return_value="Columnas: OK\n1")
    @patch.object(app.genai, "Client")
    def test_diagnostico_gemini_tiene_timeout_y_devuelve_estado(
        self, crear_cliente, consultar_snowflake
    ):
        crear_cliente.return_value.models.get.return_value = MagicMock()
        variables = {
            "GEMINI_API_KEY": "clave-de-prueba",
            "SNOWFLAKE_ACCOUNT": "cuenta-prueba",
            "SNOWFLAKE_USER": "usuario-prueba",
            "SNOWFLAKE_PASSWORD": "contrasena-prueba",
            "SNOWFLAKE_ROLE": "R_ANALISIS",
        }

        with patch.dict(app.os.environ, variables):
            resultado = app.probar_conexiones()

        self.assertTrue(resultado["gemini_ok"])
        self.assertTrue(resultado["snowflake_ok"])
        self.assertEqual(
            crear_cliente.call_args.kwargs["http_options"].timeout,
            app.GEMINI_TIMEOUT_DIAGNOSTICO_MS,
        )
        crear_cliente.return_value.models.get.assert_called_once_with(
            model=app.MODELO
        )
        crear_cliente.return_value.models.generate_content.assert_not_called()
        consultar_snowflake.assert_called_once_with(
            "SELECT 1 AS ok",
            timeout_segundos=app.SNOWFLAKE_TIMEOUT_DIAGNOSTICO_SEGUNDOS,
        )

    def test_error_de_cuota_detiene_reintentos_y_fallback(self):
        error = app.genai_errors.ClientError(
            429,
            {
                "error": {
                    "status": "RESOURCE_EXHAUSTED",
                    "message": "GenerateRequestsPerDayPerProjectPerModel-FreeTier",
                }
            },
        )
        cliente = MagicMock()
        cliente.models.generate_content.side_effect = error

        with self.assertRaisesRegex(RuntimeError, "agotó la cuota disponible"):
            app._generar(
                cliente,
                contenidos=app._construir_contenidos([], "Pregunta"),
                instruccion_sistema="Instrucciones",
            )

        cliente.models.generate_content.assert_called_once()


if __name__ == "__main__":
    unittest.main()
