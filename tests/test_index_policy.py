import unittest
from app.rag.index_policy import ensure_compatible_index

class Client:
    def __init__(self, exists=True, dimension=1536, ready=True):
        self.exists, self.dimension, self.ready = exists, dimension, ready
        self.created = []
    def list_indexes(self):
        return [{"name":"kb"}] if self.exists else []
    def create_index(self, **kwargs):
        self.created.append(kwargs)
    def describe_index(self, name):
        return {"dimension":self.dimension,"metric":"cosine","status":{"ready":self.ready}}
    def delete_index(self, **kwargs):
        raise AssertionError("Must not delete index")

class IndexPolicyTests(unittest.TestCase):
    def test_existing_mismatch_never_deleted(self):
        client = Client(dimension=3072)
        with self.assertRaisesRegex(RuntimeError,"not deleted"):
            ensure_compatible_index(client,"kb",1536,lambda:None)
        self.assertEqual(client.created,[])
    def test_existing_ready(self):
        client = Client()
        ensure_compatible_index(client,"kb",1536,lambda:None)
        self.assertEqual(client.created,[])
    def test_create(self):
        client = Client(exists=False)
        ensure_compatible_index(client,"kb",1536,lambda:"spec")
        self.assertEqual(client.created[0]["dimension"],1536)
    def test_timeout(self):
        client = Client(ready=False)
        now = [0]
        with self.assertRaises(TimeoutError):
            ensure_compatible_index(client,"kb",1536,lambda:None,timeout=2,
                clock=lambda:now[0],sleep=lambda s:now.__setitem__(0,now[0]+s))
        self.assertEqual(now[0],2)
    def test_missing_metric_or_string_ready_does_not_pass(self):
        for info in ({"dimension":1536,"status":{"ready":True}},
                     {"dimension":1536,"metric":"cosine","status":{"ready":"false"}}):
            client=Client()
            client.describe_index=lambda _:info
            now=[0]
            with self.assertRaises(TimeoutError):
                ensure_compatible_index(client,"kb",1536,lambda:None,timeout=1,
                    clock=lambda:now[0],sleep=lambda s:now.__setitem__(0,now[0]+s))
    def test_invalid_configuration_never_creates_index(self):
        client=Client(exists=False)
        for dimension,timeout in ((0,1),(True,1),(1536,0),(1536,float("nan"))):
            with self.assertRaises(ValueError):
                ensure_compatible_index(client,"kb",dimension,lambda:None,timeout=timeout)
        self.assertEqual(client.created,[])
