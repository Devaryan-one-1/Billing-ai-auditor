import ast
import unittest
from pathlib import Path


class BoundaryTests(unittest.TestCase):
    def test_callers_use_evidence_public_interface_and_evidence_is_transport_independent(self):
        service = Path(__file__).resolve().parents[2] / "auditor"
        violations = []
        for path in service.rglob("*.py"):
            inside = path.parent.name == "evidence"
            for node in ast.walk(ast.parse(path.read_text())):
                if isinstance(node, ast.ImportFrom):
                    names = [node.module or ""] + [".".join(filter(None, (node.module, a.name)))
                                                   for a in node.names]
                elif isinstance(node, ast.Import):
                    names = [a.name for a in node.names]
                else:
                    continue
                for name in names:
                    if not inside and ("evidence._" in name or name in {"psycopg.rows", "sqlite3"}):
                        violations.append((path.name, name))
                    if inside and (name.split(".")[0] in {"fastapi","uvicorn","tests"}
                                   or name.startswith(("auditor.api", "auditor.worker", "auditor.config"))
                                   or isinstance(node, ast.ImportFrom) and node.level > 1):
                        violations.append((path.name, name))
        self.assertEqual(violations, [])
