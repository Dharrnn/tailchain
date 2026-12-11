"""Arm A of the agent eval: a flight-status-style MCP server on stdio. One tool, `flight_record`, returns the asked
flight's own record (times, delays, BTS cause minutes, tail) and nothing else: no earlier legs, no traversal.
Stdlib JSON-RPC like tailchain/mcp.py; reads the same store so both arms see identical data."""
from __future__ import annotations

import json
import re
import sys

from tailchain import graph

FIELDS = ("id", "date", "carrier", "flight", "tail", "origin", "dest", "sched_dep_utc", "sched_arr_utc", "dep_utc",
          "arr_utc", "dep_delay", "arr_delay", "cancelled", "cancel_code", "diverted", "carrier_min", "weather_min",
          "nas_min", "security_min", "late_aircraft_min")
QUERY = ("MATCH (l:Leg) WHERE l.carrier = $carrier AND l.flight = $flight AND l.date = date($date) RETURN "
         + ", ".join(f"l.{f} AS {f}" for f in FIELDS))
TOOL = {"name": "flight_record",
        "description": "Status record for one flight on one date, as a flight-status API gives it: scheduled and actual "
                       "times (UTC), departure and arrival delay in minutes, cancellation or diversion, the tail "
                       "number, and BTS's delay-cause minutes for the flight (carrier, weather, NAS, security, late "
                       "aircraft). Returns a list when the flight number flies several routes that day.",
        "inputSchema": {"type": "object", "required": ["flight", "date"], "properties": {
            "flight": {"type": "string", "description": "carrier and number, e.g. DL1018"},
            "date": {"type": "string", "description": "YYYY-MM-DD, scheduled local departure date"}}}}
_FLIGHT = re.compile(r"^([A-Za-z0-9]{2})(\d{1,4})$")


def record(db, flight, date):
    m = _FLIGHT.match(str(flight).strip())
    if not m or not re.match(r"^\d{4}-\d{2}-\d{2}$", str(date)):
        return {"error": "flight must look like DL1018 and date like 2026-09-20"}, True
    rows = graph.run_text(db, QUERY, {"carrier": m.group(1).upper(), "flight": str(int(m.group(2))), "date": date})
    return ({"flights": rows} if rows else {"error": f"no record for {flight} on {date}"}), not rows


def handle(msg, db):
    rid, method, params = msg.get("id"), msg.get("method"), msg.get("params") or {}
    if rid is None:
        return None
    ok = lambda r: {"jsonrpc": "2.0", "id": rid, "result": r}  # noqa: E731
    if method == "initialize":
        return ok({"protocolVersion": params.get("protocolVersion") or "2025-06-18", "capabilities": {"tools": {}},
                   "serverInfo": {"name": "flat", "version": "0.1.0"}})
    if method == "ping":
        return ok({})
    if method == "tools/list":
        return ok({"tools": [TOOL]})
    if method == "tools/call" and params.get("name") == TOOL["name"]:
        args = params.get("arguments") or {}
        try:
            payload, err = record(db, args.get("flight", ""), args.get("date", ""))
        except Exception as e:  # report in-band, keep serving
            payload, err = {"error": f"{type(e).__name__}: {e}"}, True
        return ok({"content": [{"type": "text", "text": json.dumps(payload, default=str)}], "isError": err})
    return {"jsonrpc": "2.0", "id": rid, "error": {"code": -32601, "message": f"method not found: {method}"}}


def serve(store):
    db = graph.open_store(store)
    try:
        for line in sys.stdin:
            if line.strip():
                resp = handle(json.loads(line), db)
                if resp is not None:
                    sys.stdout.write(json.dumps(resp) + "\n")
                    sys.stdout.flush()
    finally:
        db.close()


if __name__ == "__main__":
    serve(sys.argv[1] if len(sys.argv) > 1 else str(graph.ROOT / "bundles" / "demo.rl"))
