import csv
import io
from pathlib import Path
import sys
import unittest

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "src"), str(Path(__file__).resolve().parent)]
import numpy as np
from appointment_scheduler import Distribution, SchedulerConfig, calculate_schedule
from web_model import parse_empirical, run_schedule, schedule_csv, schedule_rows, clock_label
from streamlit.testing.v1 import AppTest

class WebModelTest(unittest.TestCase):
    def test_all_distributions_match_core(self):
        for distribution in Distribution:
            cfg = SchedulerConfig(distribution=distribution, seed=42, empirical_values=parse_empirical(b'30\n10\n20\n40\n'))
            base, web = calculate_schedule(cfg), run_schedule(cfg)
            for field in ('appointment_time_min','slot_min','expected_delay_min','service_level','avg_duration_min'):
                np.testing.assert_array_equal(getattr(base,field),getattr(web,field))
            self.assertEqual(len(schedule_rows(web)),15)
            rows=list(csv.DictReader(io.StringIO(schedule_csv(web,cfg).decode('utf-8-sig'))))
            self.assertEqual(len(rows),15)
            self.assertEqual(rows[0]['Seed'],'42')
            self.assertEqual(rows[-1]['E[Slot]'],'')
    def test_validation(self):
        for bad in [b'1',b'1\nno',b'1\nnan',b'1\n-2',b'1\ninf']:
            with self.assertRaises(ValueError): parse_empirical(bad)
        with self.assertRaises(ValueError):
            run_schedule(SchedulerConfig(appointments_per_server=100, servers=10, instances=50000))
        self.assertEqual(clock_label(1440), '00:00 (day +1)')
    def test_app(self):
        a=AppTest.from_file(str(Path(__file__).with_name("streamlit_app.py"))).run(timeout=30)
        self.assertFalse(a.exception)
        a.button[0].click().run(timeout=30)
        self.assertFalse(a.exception)
        self.assertEqual(a.metric[0].value,'15')
        self.assertEqual(len(a.dataframe),1)
        self.assertEqual(len(a.get("vega_lite_chart")),1)
        a.selectbox(key="distribution").set_value(Distribution.UNIFORM.value).run(timeout=30)
        self.assertFalse(a.exception)
        self.assertEqual(len(a.dataframe),0)
        a.button[0].click().run(timeout=30)
        self.assertFalse(a.exception)
        self.assertEqual(len(a.dataframe),1)
        a.button[1].click().run(timeout=30)
        self.assertEqual(len(a.dataframe),0)

if __name__ == '__main__':
    unittest.main()
