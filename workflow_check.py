"""Check the wiring of a single n8n workflow export without executing it."""
import argparse
import json
import sys
from pathlib import Path

VERSION = "0.1.0"

def issue(code, detail, *, level="error", subject=""):
    return dict(level=level, code=code, subject=subject, detail=detail)

def scan(doc):
    findings, nodes, edges = [], {}, set()
    if not isinstance(doc, dict) or not isinstance(doc.get("nodes"), list):
        return nodes, edges, [issue("E_SCHEMA", "Expected one workflow object containing a nodes array.")]
    ids = set()
    for index, node in enumerate(doc["nodes"]):
        if not isinstance(node, dict) or not isinstance(node.get("name"), str) or not node["name"].strip():
            findings.append(issue("E_NODE", f"Node at index {index} must have a non-empty name."))
            continue
        name = node["name"]
        node_id = node.get("id")
        if isinstance(node_id, str) and node_id:
            if node_id in ids:
                findings.append(issue("E_DUP_ID", "Node ID is used more than once.", subject=name))
            ids.add(node_id)
        if name in nodes:
            findings.append(issue("E_DUP_NAME", "Node name is used more than once.", subject=name))
            continue
        nodes[name] = node
        if not isinstance(node.get("type"), str) or not node["type"].strip():
            findings.append(issue("E_NODE_TYPE", "Node type must be a non-empty string.", subject=name))
    connection_map = doc.get("connections")
    if not isinstance(connection_map, dict):
        findings.append(issue("E_CONNECTIONS", "Expected a connections object (use {} if there is no wiring)."))
        return nodes, edges, findings
    for source, ports in connection_map.items():
        valid_source = source in nodes
        if not valid_source:
            findings.append(issue("E_SOURCE", "Connection source is not a node.", subject=source))
        if not isinstance(ports, dict):
            findings.append(issue("E_WIRING", "Expected an object mapping connection types to output slots.", subject=source))
            continue
        for port_type, outputs in ports.items():
            if not isinstance(outputs, list):
                findings.append(issue("E_WIRING", f"Expected output slots for {port_type}.", subject=source))
                continue
            for slot, targets in enumerate(outputs):
                # Some exports use null for an empty output slot.
                if targets is None:
                    continue
                if not isinstance(targets, list):
                    findings.append(issue("E_WIRING", f"Expected target list at {port_type}[{slot}].", subject=source))
                    continue
                for target in targets:
                    if not isinstance(target, dict):
                        findings.append(issue("E_TARGET_FORMAT", "Connection target must be an object.", subject=source))
                        continue
                    dest, conn_type, inlet = target.get("node"), target.get("type"), target.get("index")
                    if (not isinstance(dest, str) or not dest.strip() or
                            not isinstance(conn_type, str) or not conn_type.strip() or
                            type(inlet) is not int or inlet < 0):
                        findings.append(issue("E_TARGET_FORMAT", "Expected target node, type and nonnegative integer input index.", subject=source))
                        continue
                    if dest not in nodes:
                        findings.append(issue("E_TARGET", f"Connection points to missing node: {dest}", subject=source))
                        continue
                    if valid_source:
                        edges.add((source, port_type, slot, dest, conn_type, inlet))
    return nodes, edges, findings

def compare(before, after, before_edges, after_edges):
    findings = []
    for name in sorted(before.keys() - after.keys()):
        findings.append(issue("W_NODE_REMOVED", "Node removed or renamed.", level="warning", subject=name))
    for name in sorted(before.keys() & after.keys()):
        if before[name].get("disabled") is not True and after[name].get("disabled") is True:
            findings.append(issue("W_NODE_DISABLED", "Node was newly disabled.", level="warning", subject=name))
        if before[name].get("type") != after[name].get("type"):
            findings.append(issue("W_TYPE_CHANGED", "Node type changed.", level="warning", subject=name))
    for src, kind, slot, dest, target_type, inlet in sorted(before_edges - after_edges):
        detail = f"Removed wiring: {kind}[{slot}] -> {dest}:{target_type}[{inlet}]"
        findings.append(issue("W_EDGE_REMOVED", detail, level="warning", subject=src))
    return findings

def read_document(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", help="path to the current n8n JSON export")
    parser.add_argument("--baseline", help="path to a previous export of the same workflow")
    parser.add_argument("--json", action="store_true", help="emit a JSON report")
    parser.add_argument("--strict", action="store_true", help="also fail on comparison warnings")
    parser.add_argument("--version", action="version", version=VERSION)
    args = parser.parse_args(argv)
    try:
        current = read_document(args.export)
        baseline = read_document(args.baseline) if args.baseline is not None else None
    except (OSError, ValueError, RecursionError) as exc:
        # Don't echo file contents or operating-system paths in reports.
        finding = issue("E_INPUT", f"Could not read a UTF-8 JSON export ({type(exc).__name__}).")
        if args.json:
            print(json.dumps({"status": "input_error", "findings": [finding]}))
        else:
            print(finding["detail"], file=sys.stderr)
        return 2
    nodes, edges, findings = scan(current)
    if args.baseline is not None:
        old_nodes, old_edges, old_findings = scan(baseline)
        if old_findings:
            findings.extend({**f, "scope": "baseline"} for f in old_findings)
        if not findings:
            findings.extend(compare(old_nodes, nodes, old_edges, edges))
    errors = sum(f["level"] == "error" for f in findings)
    warnings = len(findings) - errors
    status = "fail" if errors or (warnings and args.strict) else ("warn" if warnings else "pass")
    if args.json:
        print(json.dumps(dict(status=status, nodes=len(nodes), connections=len(edges), findings=findings), indent=2))
    else:
        for f in findings:
            location = f" [{f['subject']!r}]" if f["subject"] else ""
            scope = " baseline" if f.get("scope") else ""
            print(f"{f['level'].upper()}{scope} {f['code']}{location}: {ascii(f['detail'])[1:-1]}")
        print(f"{status.upper()}: {len(nodes)} nodes, {len(edges)} connections, {errors} errors, {warnings} warnings.")
    return int(status == "fail")

if __name__ == "__main__":
    raise SystemExit(main())

