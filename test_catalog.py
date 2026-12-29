import json, threading, unittest
from urllib.request import urlopen, Request
from app import Handler, ThreadingHTTPServer

class CatalogTest(unittest.TestCase):
    def test_catalog_and_legacy_results(self):
        with ThreadingHTTPServer(('127.0.0.1',0),Handler) as server:
            threading.Thread(target=server.serve_forever,daemon=True).start()
            base='http://127.0.0.1:%s'%server.server_port
            def call(path,data=None):
                with urlopen(Request(base+path,data,{'Content-Type':'application/json'}),timeout=5) as response:
                    return response.read()
            for item in json.loads(call('/api/v1/experiments')):
                self.assertIn(item['title'],call('/experiments/'+item['id']).decode())
            prefix='/api/v1/experiments/vapor-pressure/'
            sample=call(prefix+'example')
            result=json.loads(call(prefix+'analyze',sample))
            self.assertEqual(result,json.loads(call('/api/v1/analyze',sample)))
            self.assertAlmostEqual(result['enthalpy_kJ_mol'],39.79,places=2)
            server.shutdown()

if __name__=='__main__':
    unittest.main()
