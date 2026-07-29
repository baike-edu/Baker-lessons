import importlib.util
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "starter.py"

spec = importlib.util.spec_from_file_location("starter_module", MODULE_PATH)
starter = importlib.util.module_from_spec(spec)
spec.loader.exec_module(starter)


class Stage1SchemaTests(unittest.TestCase):
    def test_normalizes_supported_lines_and_tracks_unparsed_lines(self):
        lines = [
            "2026-07-01 创始人投入现金 100000",
            "2026-07-02 用现金 30000 购买设备",
            "2026-07-10 完成服务收入 50000，收到现金 35000，其余 15000 记应收账款",
            "2026-07-31 计提折旧 5000",
            "2026-07-31 从银行借款 20000",
            "2026-07-31 支付利息 2000",
            "这是一句无法识别的备注",
        ]

        payload = starter.build_incomplete_payload(lines)

        self.assertEqual(payload["schema_version"], "1.0")
        self.assertEqual(len(payload["transactions"]), 6)
        self.assertEqual(len(payload["unparsed_lines"]), 1)

        first_tx = payload["transactions"][0]
        self.assertIn("id", first_tx)
        self.assertEqual(first_tx["source_line"], 1)
        self.assertEqual(first_tx["source_text"], lines[0])
        self.assertEqual(first_tx["type"], "owner_investment")
        self.assertEqual(first_tx["amounts"], {"total": 100000.0})
        self.assertEqual(first_tx["confidence"], 1.0)
        self.assertFalse(first_tx["requires_review"])

        unparsed = payload["unparsed_lines"][0]
        self.assertEqual(unparsed["source_line"], 7)
        self.assertEqual(unparsed["source_text"], lines[6])


if __name__ == "__main__":
    unittest.main()
