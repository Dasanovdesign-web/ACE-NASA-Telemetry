# debug_ssc.py
from sscws.sscws import SscWs
from sscws.timeinterval import TimeInterval
from datetime import datetime, timedelta, timezone

ssc = SscWs()
end   = datetime.now(timezone.utc) - timedelta(days=45)
start = end - timedelta(days=2)
interval = TimeInterval(start, end)

result = ssc.get_locations(["ace"], interval)  # NO list wrapper

print("=== Top-level keys ===")
for k, v in result.items():
    print(f"  '{k}': {type(v)},  len={len(v) if hasattr(v,'__len__') else 'N/A'}")

data = result.get("Data")
node = data[0]

print("\n=== data[0] type ===")
print(type(node))

print("\n=== data[0] keys or dir ===")
if isinstance(node, dict):
    for k, v in node.items():
        print(f"  '{k}': {type(v)},  repr={repr(v)[:120]}")
else:
    print([x for x in dir(node) if not x.startswith("__")])

# Drill into Coordinates
print("\n=== Coordinates ===")
coords = node.get("Coordinates") if isinstance(node, dict) else getattr(node, "Coordinates", None)
print(f"type: {type(coords)},  len: {len(coords)}")
c0 = coords[0]
print(f"coords[0] type: {type(c0)}")
if isinstance(c0, dict):
    for k, v in c0.items():
        print(f"  '{k}': {type(v)},  repr={repr(v)[:120]}")
else:
    print([x for x in dir(c0) if not x.startswith("__")])

# Drill into Time
print("\n=== Time ===")
time_data = node.get("Time") if isinstance(node, dict) else getattr(node, "Time", None)
print(f"type: {type(time_data)},  first 3: {time_data[:3]}")

# Drill into RadialDistance
print("\n=== RadialDistance ===")
rd = node.get("RadialDistance") if isinstance(node, dict) else getattr(node, "RadialDistance", None)
print(f"type: {type(rd)},  repr[:200]: {repr(rd)[:200]}")