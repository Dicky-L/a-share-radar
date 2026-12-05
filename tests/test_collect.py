import pathlib
import tempfile
import unittest
from unittest.mock import Mock
from datetime import datetime
from types import SimpleNamespace
from zoneinfo import ZoneInfo
from scripts.scheduled_date import target_date
from collect import normal_code, parse_quote, fetch_quotes, save_snapshot, trading_calendar, discover_codes

DAY = "2026-10-20"

def quote(code="600000", stamp="20261020150001", price="9.23", amount="120000"):
    f = [""] * 54
    f[1], f[2], f[3], f[30], f[32], f[37] = "浦发银行", code, price, stamp, "1.5", amount
    return "v_sh" + code + '="' + "~".join(f) + '";'

class TestCollector(unittest.TestCase):
    def test_delayed_friday_collection(self):
        now = datetime(2026, 12, 5, 3, 0, tzinfo=ZoneInfo("Asia/Shanghai"))
        self.assertEqual(target_date(now, "schedule", 18, 15, weekdays=True), "2026-12-04")
        self.assertEqual(target_date(now, "workflow_dispatch", 18, 15, weekdays=True), "2026-12-05")

    def test_trade_calendar_api_compatibility(self):
        new = Mock(return_value="new")
        old = Mock(return_value="old")
        self.assertEqual(trading_calendar(SimpleNamespace(calendar_trade_date_hist_sina=new,
                                                         tool_trade_date_hist_sina=old)), "new")
        old.assert_not_called()
        self.assertEqual(trading_calendar(SimpleNamespace(tool_trade_date_hist_sina=old)), "old")

    def test_trade_calendar_provider_failure_is_not_silenced(self):
        new = Mock(side_effect=RuntimeError("provider unavailable"))
        old = Mock()
        with self.assertRaises(RuntimeError):
            trading_calendar(SimpleNamespace(calendar_trade_date_hist_sina=new,
                                              tool_trade_date_hist_sina=old))
        old.assert_not_called()

    def test_universe_missing_first_api_falls_back(self):
        class Frame:
            columns = ["代码"]
            def __getitem__(self, key):
                return [f"60{i:04d}" for i in range(3000)]
        codes, source = discover_codes(SimpleNamespace(stock_zh_a_spot=lambda: Frame()))
        self.assertEqual(len(codes), 3000)
        self.assertEqual(source, "AKShare Sina")

    def test_code(self):
        self.assertEqual(normal_code("sh600000"), "600000")
        self.assertEqual(normal_code("SZ300001"), "300001")
        self.assertIsNone(normal_code("bj830001"))
    def test_tencent_amount_in_wan(self):
        item = parse_quote(quote(), DAY)
        self.assertEqual(item["turnover_yi"], 12.0)
        self.assertEqual(item["price"], 9.23)
    def test_outdated_quote_refused(self):
        with self.assertRaises(ValueError):
            parse_quote(quote(stamp="20261019150000"), DAY)
    def test_incomplete_day_quote_refused(self):
        with self.assertRaises(ValueError):
            parse_quote(quote(stamp="20261020100000"), DAY)
    def test_missing_universe_is_error(self):
        response = Mock(content=quote().encode("gbk"))
        response.raise_for_status.return_value = None
        with self.assertRaises(RuntimeError):
            fetch_quotes(["600000", "600001", "600002"], DAY,
                         request_get=lambda *args, **kwargs: response)
    def test_incomplete_not_published(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                save_snapshot({"date":DAY, "market":{"turnover_yi":1}, "stocks":[]},
                              pathlib.Path(tmp))
            self.assertFalse((pathlib.Path(tmp) / "index.json").exists())

if __name__ == "__main__":
    unittest.main()
