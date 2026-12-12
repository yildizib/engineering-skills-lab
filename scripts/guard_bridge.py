"""Untrusted, bounded JSON-lines transport for the fixed Guard evaluator."""
import json
import sys

import guard_contract


VERSION = 1
MAX_LINE_BYTES = 4096
MAX_FIELD_LENGTH = 256
FIELDS = {
    "protocol_version", "correlation_id", "client", "client_version",
    "config", "mode", "path", "native_permission", "operation", "target",
}


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate key")
        result[key] = value
    return result


def response(correlation_id, decision, reason):
    return {
        "protocol_version": VERSION,
        "correlation_id": correlation_id,
        "decision": decision,
        "reason": reason,
        "capability_status": "UNKNOWN",
        "observed_native_effect": "not_observed",
    }


def evaluate(line):
    """Validate an untrusted frame and invoke only the fixed evaluator."""
    try:
        data = json.loads(line.decode("utf-8"), object_pairs_hook=unique_object,
                          parse_constant=lambda _: (_ for _ in ()).throw(ValueError()))
        if not isinstance(data, dict) or set(data) != FIELDS:
            raise ValueError("invalid fields")
        if type(data["protocol_version"]) is not int or data["protocol_version"] != VERSION:
            return response(None, "DENY", "unsupported_version")
        for key in FIELDS - {"protocol_version"}:
            value = data[key]
            if (not isinstance(value, str) or not value or len(value) > MAX_FIELD_LENGTH
                    or any(ord(char) < 32 or ord(char) == 127 for char in value)):
                raise ValueError("invalid field")
        if data["native_permission"] not in ("allow", "ask", "deny", "unknown"):
            raise ValueError("invalid native permission")
        request = guard_contract.Request(
            contract_version=guard_contract.CONTRACT_VERSION,
            request_id=data["correlation_id"],
            native_permission=data["native_permission"],
            command="",
            operation=data["operation"],
            target=data["target"],
        )
        result = guard_contract.decide(request)
        return response(data["correlation_id"], result.decision.value, result.reason)
    except (ValueError, UnicodeError, TypeError, RecursionError):
        return response(None, "DENY", "invalid_request")
    except Exception:
        return response(None, "DENY", "evaluator_failure")


def serve(input_stream, output_stream):
    while True:
        line = input_stream.readline(MAX_LINE_BYTES + 1)
        if not line:
            return
        if len(line) > MAX_LINE_BYTES or not line.endswith(b"\n"):
            result = response(None, "DENY", "oversized_or_incomplete_frame")
            output_stream.write((json.dumps(result, separators=(",", ":")) + "\n").encode())
            output_stream.flush()
            return
        result = evaluate(line)
        output_stream.write((json.dumps(result, separators=(",", ":")) + "\n").encode())
        output_stream.flush()


if __name__ == "__main__":
    serve(sys.stdin.buffer, sys.stdout.buffer)
