"""Installer safety helpers; no credentials or real infrastructure required."""
import importlib.util
import json
import pathlib
import tempfile
import unittest
from unittest.mock import patch
spec=importlib.util.spec_from_file_location("installer",pathlib.Path(__file__).with_name("deploy-skyski.py"))
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class Tests(unittest.TestCase):
    def test_env_merge(self):
        src="# comment\nCONSOLE_PROXY_KEY=unchanged\nOTHER=value\nCONSOLE_OIDC_CLIENTS='{}'\n"
        out=m.merge_env(src,{"CONSOLE_OIDC_CLIENTS":'{"mcsm":{}}',"NEW":"value"})
        self.assertIn("CONSOLE_PROXY_KEY=unchanged\nOTHER=value\n",out)
        self.assertEqual(out.count("CONSOLE_OIDC_CLIENTS="),1)
        self.assertIn("NEW=value",out)
    def test_duplicate_rejected(self):
        with self.assertRaises(m.DeployError):m.merge_env("X=1\nX=2\n",{"X":"3"})
    def test_host(self):
        m.validate_host("skyski.top","mcsm.skyski.top")
        for bad in ("console.skyski.top","email.skyski.top","mcsm.example.org","https://mcsm.skyski.top","a.b.skyski.top"):
            with self.assertRaises(m.DeployError):m.validate_host("skyski.top",bad)
    def test_integrity(self):
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d)
            (root/m.ARCHIVE).write_bytes(b"fixture")
            (root/"ALL-IN-ONE-SOURCE.txt").write_text(m.SOURCE+"\n")
            image="sha256:"+"a"*64
            (root/"ALL-IN-ONE-IMAGE-ID.txt").write_text(image+"\n")
            (root/"ALL-IN-ONE-SHA256SUMS.txt").write_text("".join(m.digest(root/f)+"  "+f+"\n" for f in m.FILES if f!="ALL-IN-ONE-SHA256SUMS.txt"))
            self.assertEqual(m.verify_bundle(root),image)
            (root/m.ARCHIVE).write_bytes(b"corrupt")
            with self.assertRaises(m.DeployError):m.verify_bundle(root)
    def test_private_write(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/"config";m.private_write(p,"first");m.private_write(p,"second")
            self.assertEqual(p.read_text(),"second");self.assertEqual(p.stat().st_mode & 0o777,0o600)
    def test_public_redirect(self):
        from urllib.error import HTTPError
        from email.message import Message
        host="mcsm.skyski.test";issuer="https://console.skyski.test"
        def redirect(url,code,target):
            headers=Message();headers["Location"]=target
            return HTTPError(url,code,"redirect",headers,None)
        with patch.object(m.urllib.request,"build_opener") as factory:
            factory.return_value.open.side_effect=[
                redirect("https://"+host+"/",302,"https://"+host+"/_skyski/start"),
                redirect("https://"+host+"/_skyski/start",303,issuer+"/enter?state=fixture")]
            self.assertTrue(m.verify_public_entry(host,issuer))
            factory.return_value.open.side_effect=[
                redirect("https://"+host+"/",302,"https://unrelated.example/")]
            self.assertFalse(m.verify_public_entry(host,issuer))
            factory.return_value.open.side_effect=[
                redirect("https://"+host+"/",404,issuer+"/enter?state=fixture")]
            self.assertFalse(m.verify_public_entry(host,issuer))
if __name__=="__main__":unittest.main()
