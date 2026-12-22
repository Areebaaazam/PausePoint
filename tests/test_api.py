"""End-to-end API checks against live ephemeral localhost HTTP/SQLite."""
import http.client, json, shutil, tempfile, threading, unittest
from http.server import ThreadingHTTPServer
from pathlib import Path
from backend.server import Handler, Store

class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root=tempfile.mkdtemp()
        cls.server=ThreadingHTTPServer(("127.0.0.1",0),Handler)
        cls.server.store=Store(str(Path(cls.root)/"test.sqlite3"))
        cls.port=cls.server.server_address[1]
        cls.worker=threading.Thread(target=cls.server.serve_forever,daemon=True)
        cls.worker.start()
    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown(); cls.server.server_close(); cls.worker.join()
        shutil.rmtree(cls.root)
    def request(self,method,path,payload=None,headers=None):
        conn=http.client.HTTPConnection("127.0.0.1",self.port,timeout=5)
        try:
            conn.request(method,path,json.dumps(payload).encode() if payload is not None else None,
                         {**({"Content-Type":"application/json"} if payload is not None else {}),**(headers or {})})
            res=conn.getresponse()
            return res.status,dict(res.headers),res.read()
        finally: conn.close()
    def test_health_and_security_headers(self):
        status,headers,body=self.request("GET","/health")
        self.assertEqual(status,200)
        self.assertEqual(json.loads(body),{"status":"ok"})
        self.assertIn("default-src 'none'",headers["Content-Security-Policy"])
        self.assertEqual(headers["X-Frame-Options"],"DENY")
        self.assertEqual(headers["Cross-Origin-Resource-Policy"],"same-origin")
    def test_route_allowlist(self):
        self.assertEqual(self.request("GET","/README.md")[0],404)
    def test_write_boundary(self):
        req={"scenario":"handoff","policies":["task","rules"]}
        self.assertEqual(self.request("POST","/api/runs",req,{"Origin":"https://other.example"})[0],403)
        self.assertEqual(self.request("GET","/health",headers={"Host":"other.example"})[0],403)
        self.assertEqual(self.request("POST","/api/runs",req,{"Content-Type":"text/plain"})[0],400)
    def test_cross_site_api_requests_denied(self):
        req={"scenario":"handoff","policies":["task","rules"]}
        for site in ("cross-site","same-site"):
            for method,path,payload in (("GET","/api/scenarios",None),("POST","/api/runs",req)):
                self.assertEqual(self.request(method,path,payload,{"Sec-Fetch-Site":site})[0],403)
        self.assertEqual(self.request("GET","/api/scenarios",headers={"Origin":"https://other.example"})[0],403)
        self.assertEqual(self.request("GET","/api/scenarios",headers={"Sec-Fetch-Site":"same-origin"})[0],200)
    def test_body_and_payload_boundaries(self):
        for data in ({"scenario":False},{"mode":"live"},{"seed":None},{"other":"x"},{"paired":1},{"policies":["rules","rules"]},{"policies":["other"]}):
            self.assertEqual(self.request("POST","/api/runs",data)[0],400,data)
        self.assertEqual(self.request("POST","/api/runs",{"scenario":"a"*35000})[0],400)
    def test_benchmark_boundaries(self):
        status,_,body=self.request("POST","/api/benchmarks",{"policies":["task","rules"],"seed":61})
        self.assertEqual(status,201)
        r=json.loads(body)
        self.assertEqual(len(r["runs"]),40)
        self.assertEqual({x["seed"] for x in r["runs"]},{61})
        self.assertEqual(self.request("POST","/api/benchmarks",{"policies":["ollama"]})[0],400)
    def test_saved_report_and_csv_guard(self):
        scenario={"id":"api-test","title":"Scoped API fixture","category":"Consent","summary":"Check persistence and export.",
                  "frames":[{"cue":"= illustrative literal text, not a formula","consent":"deny"}]}
        self.assertEqual(self.request("POST","/api/scenarios",scenario)[0],201)
        self.assertEqual(self.request("POST","/api/scenarios",scenario)[0],400)
        cases=json.loads(self.request("GET","/api/scenarios")[2])
        self.assertIn("api-test",[s["id"] for s in cases])
        code,_,body=self.request("POST","/api/runs",{"scenario":"api-test","policies":["task"]})
        self.assertEqual(code,201)
        id=json.loads(body)["id"]
        code,h,body=self.request("GET",f"/api/reports/{id}/csv")
        self.assertEqual(code,200)
        self.assertIn("attachment",h["Content-Disposition"])
        self.assertIn(b"'= illustrative literal",body)
        self.assertEqual(self.request("GET","/api/runs/999999")[0],404)
        self.assertIn(id,[r["id"] for r in json.loads(self.request("GET","/api/runs")[2])])
