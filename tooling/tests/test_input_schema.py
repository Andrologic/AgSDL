"""Static validation of declared run input across language editions."""

from decimal import Decimal
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agsdl.validator import CONTRACT, LEGACY_CONTRACT, RUN_INPUT_PROTOTYPE, validate_document


def document():
    return {
        "contract": CONTRACT, "id": "example", "agents": {},
        "mcpServers": {"s": {"command": ["server"]}},
        "flow": {
            "input": {"type": "object", "properties": {
                "optional": {"type": "array", "items": {"type": "string"}, "maxItems": 2}},
                "additionalProperties": False},
            "entry": "call", "steps": {"call": {
                "type": "call", "mcp": {"server": "s", "tool": "run"},
                "arguments": {"arg": {"input": ["optional", 1]}}}},
        },
    }


def errors(report):
    return [item for item in report.diagnostics if item["severity"] == "error"]


class InputSchemaTest(unittest.TestCase):
    def test_declared_input_requires_a_compatible_contract(self):
        doc = document()
        for marker in (CONTRACT, RUN_INPUT_PROTOTYPE):
            with self.subTest(marker=marker):
                doc["contract"] = marker
                report = validate_document(doc, {})
                self.assertTrue(report.valid, errors(report))
                self.assertEqual(report.as_json()["contract"], marker)
        doc["contract"] = LEGACY_CONTRACT
        report = validate_document(doc, {})
        self.assertIn(("SHAPE", "/flow/input"), [(d["code"], d["path"]) for d in errors(report)])
        del doc["flow"]["input"]
        report = validate_document(doc, {})
        self.assertFalse(report.valid, "a selector alone also requires the new contract")
        doc["contract"] = "other"
        self.assertIn("/contract", [d["path"] for d in errors(validate_document(doc, {}))])

    def test_paths_and_schema_consistency(self):
        doc = document()
        arg = doc["flow"]["steps"]["call"]["arguments"]["arg"]
        for path in (["optional", 2], ["missing"], ["optional", "bad"], ["optional", 0, "x"]):
            arg["input"] = path
            self.assertTrue(any(d["code"] == "MESSAGE_PATH" for d in errors(validate_document(doc, {}))), path)
        arg["input"] = []
        self.assertTrue(validate_document(doc, {}).valid)
        doc["flow"]["input"]["required"] = ["missing"]
        self.assertTrue(any(d["code"] == "SCHEMA" for d in errors(validate_document(doc, {}))))
        del doc["flow"]["input"]
        self.assertTrue(any(d["code"] == "MESSAGE_PATH" for d in errors(validate_document(doc, {}))))

    def test_large_exponent_index_reports_the_selection_path(self):
        doc = document()
        operand = doc["flow"]["steps"]["call"]["arguments"]["arg"]
        operand["input"] = ["optional", Decimal("1e10000")]
        problems = errors(validate_document(doc, {}))
        self.assertEqual([(d["code"], d["path"]) for d in problems],
                         [("MESSAGE_PATH", "/flow/steps/call/arguments/arg/input")])
        self.assertIn("index 1E+10000 is beyond", problems[0]["message"])

    def test_resources_and_flow_error(self):
        doc = document()
        flow = doc["flow"]
        flow["steps"]["call"]["next"] = {"step": "approve", "message": {"resources": {"r": {"input": ["optional", 0], "mediaType": "text/plain"}}}}
        flow["steps"]["approve"] = {"type": "approval", "next": {"yes": "call"}}
        flow["onError"] = {"step": "approve", "message": {"resources": {"r": {"input": ["missing"]}}}}
        found = errors(validate_document(doc, {}))
        self.assertTrue(any(d["path"] == "/flow/onError/message/resources/r/input" for d in found), found)
        flow["onError"]["message"]["resources"]["r"]["input"] = []
        self.assertTrue(validate_document(doc, {}).valid, errors(validate_document(doc, {})))

    def test_entry_path_and_composition_restrictions(self):
        doc = document()
        call = doc["flow"]["steps"]["call"]
        call["arguments"]["arg"] = {"path": []}
        call["next"] = "call"
        self.assertTrue(any("first activation" in d["message"] for d in errors(validate_document(doc, {}))))
        doc["flow"]["steps"] = {"start": {"type": "compose", "composition": "body", "next": {"done": "start"}}}
        doc["flow"]["entry"] = "start"
        call["next"] = {"output": "done"}
        doc["compositions"] = {"body": {"entry": "call", "steps": {"call": call}, "outputs": ["done"]}}
        self.assertTrue(any("first activation" in d["message"] for d in errors(validate_document(doc, {}))))
        call["arguments"]["arg"] = {"input": []}
        self.assertTrue(any("inside a composition" in d["message"] for d in errors(validate_document(doc, {}))))

    def test_published_semantics_and_ordinary_documents(self):
        doc = document()
        doc["flow"]["steps"]["call"]["mcp"]["server"] = "missing"
        self.assertTrue(any(d["code"] == "REFERENCE" for d in errors(validate_document(doc, {}))))
        doc = document()
        doc["contract"] = "agsdl-0.4.0"
        del doc["flow"]["input"]
        doc["flow"]["steps"]["call"]["arguments"]["arg"] = {"path": []}
        ordinary = validate_document(doc, {})
        self.assertTrue(ordinary.valid, errors(ordinary))
        self.assertEqual(ordinary.as_json()["contract"], LEGACY_CONTRACT)
        doc["contract"] = CONTRACT
        self.assertTrue(validate_document(doc, {}).valid)

    def test_composition_resource_input_is_rejected(self):
        doc = document()
        doc["compositions"] = {"body": {"entry": "one", "outputs": ["done"], "steps": {
            "one": {"type": "call", "command": "true", "next": {
                "step": "two", "message": {"resources": {"r": {"input": []}}}}},
            "two": {"type": "approval", "next": {"yes": {"output": "done"}}},
        }}}
        found = errors(validate_document(doc, {}))
        self.assertTrue(any("inside a composition" in d["message"] for d in found), found)


if __name__ == "__main__":
    unittest.main()
