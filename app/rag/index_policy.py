"""Non-destructive index provisioning; never delete an existing knowledge base."""
import time

def field(obj, name, default=None):
    if isinstance(obj, dict):
        return obj.get(name, default)
    return getattr(obj, name, default)

def ensure_compatible_index(client, name, dimension, spec_factory, *,
                            timeout=60, clock=time.monotonic, sleep=time.sleep):
    names = [field(x, "name") for x in client.list_indexes()]
    if name not in names:
        client.create_index(name=name, dimension=dimension, metric="cosine",
                            spec=spec_factory())
    deadline = clock() + timeout
    while True:
        info = client.describe_index(name)
        actual = field(info, "dimension")
        metric = field(info, "metric")
        if actual is not None and actual != dimension:
            raise RuntimeError(
                f"Index {name!r} has dimension {actual}, expected {dimension}. "
                "Choose a new index name and re-index documents explicitly. "
                "The existing index was not deleted."
            )
        if metric is not None and metric != "cosine":
            raise RuntimeError("Existing index metric is incompatible; choose a new index.")
        if actual == dimension and field(field(info, "status"), "ready", False):
            return
        remaining = deadline - clock()
        if remaining <= 0:
            raise TimeoutError(f"Index {name!r} was not ready within {timeout} seconds")
        sleep(min(1, remaining))
