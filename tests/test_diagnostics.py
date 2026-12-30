import socket
import unittest
from unittest.mock import patch
from database.diagnostics import diagnose
from database.connection import parse_pooler


class Diagnostics(unittest.TestCase):
    def setUp(self):
        self.cfg = parse_pooler("postgresql://postgres.example:[YOUR-DATABASE-PASSWORD]@aws-1-ap-northeast-1.pooler.supabase.com:5432/postgres")

    def test_server_errors(self):
        for msg, code in [("password authentication failed", "AUTH"), ("Tenant or user not found", "PROJECT"), ("too many connections","BUSY"), ("SSL error","TLS"), ("failed to resolve host","DNS"), ("circuit breaker","LIMIT")]:
            out = diagnose(Exception(msg+" SECRET"),self.cfg)
            self.assertIn("["+code+"]",out)
            self.assertNotIn("SECRET",out)

    @patch("database.diagnostics.socket.create_connection")
    def test_network(self,probe):
        for err,code in [(socket.gaierror(),"DNS"),(TimeoutError(),"NETWORK"),(None,"TIMEOUT")]:
            probe.side_effect = err
            self.assertIn("["+code+"]",diagnose(Exception("timeout"),self.cfg))
