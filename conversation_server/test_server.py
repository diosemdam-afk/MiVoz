import unittest
from unittest.mock import patch
import json
import server
class TestGateway(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(server.parse_options({"options":[" Me gustó ","No me gustó"]}),["Me gustó","No me gustó"])
        for value in [{"options":["Sí","sí"]},{"options":["","No"]},{"options":["a"*81,"No"]},[],{"options":["Sí"]}]:
            with self.assertRaises(ValueError): server.parse_options(value)
    def test_options(self):
        result={"status":"completed","output":[{"type":"message","content":[{"type":"output_text","text":json.dumps({"options":["Un cuento","Música"]})}]}]}
        with patch.object(server,"upstream",return_value=json.dumps(result).encode()) as fake:
            self.assertEqual(server.options("¿Qué hacemos?"),["Un cuento","Música"])
            self.assertFalse(fake.call_args.args[2]["store"])
            self.assertEqual(fake.call_args.args[2]["input"],"¿Qué hacemos?")
    def test_speech(self):
        with patch.object(server,"VOICE","abc123456789"),patch.object(server,"upstream",return_value=b"x"*150):
            self.assertEqual(server.base64.b64decode(server.speech("Hola")),b"x"*150)
if __name__=="__main__": unittest.main()
