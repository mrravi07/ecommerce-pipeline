import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest


class DashboardTest(unittest.TestCase):
    def setUp(self):
        self.app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"),
                                     default_timeout=25).run()
        self.assertFalse(self.app.exception)

    def test_trace_and_quality(self):
        self.assertEqual(self.app.metric[2].value, "₹4,875,799")
        self.app.selectbox[0].set_value(66).run()
        self.assertFalse(self.app.exception)
        self.assertEqual(self.app.selectbox[0].value, 66)
        self.app.segmented_control[0].set_value("Pipeline quality").run()
        self.app.selectbox[0].select("Invalid version").run()
        self.assertFalse(self.app.exception)
        self.assertEqual(len(self.app.dataframe[-1].value), 4)

    def test_city_and_category_filters(self):
        self.app.segmented_control[0].set_value("Order value").run()
        self.app.selectbox[0].select("Delhi").run()
        self.assertFalse(self.app.exception)
        self.assertEqual(self.app.metric[3].value, "₹3,299,038")
        self.app.selectbox[1].select("Fashion").run()
        self.assertFalse(self.app.exception)
        rows = self.app.dataframe[-1].value
        self.assertEqual(set(rows.city), {"Delhi"})
        self.assertEqual(set(rows.category), {"Fashion"})
        self.assertEqual(len(rows), int(self.app.metric[0].value))
