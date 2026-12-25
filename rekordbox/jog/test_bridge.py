"""Offline tests. Run with python test_bridge.py, no MIDI driver or packages needed."""
import csv
from contextlib import redirect_stdout
from io import StringIO
import unittest
from unittest.mock import Mock

from bridge import Bridge, CONTROL_FILE, CONTROLS, JOG, options, route, run


class Mapping(unittest.TestCase):
    def setUp(self):
        self.c, self.j = [], []
        self.b = Bridge(self.c.append, self.j.append)

    def test_decks_and_both_release_types(self):
        for d in range(2):
            for msg in ([0xB2, 16+d, 64], [0xB2, 16+d, 65], [0x90+d, 59, 1],
                        [0xB2, 16+d, 63], [0xB2, 17-d, 66], [0x80+d, 59, 64],
                        [0x90+d, 59, 127], [0x90+d, 59, 0]):
                self.b.receive(msg, 0)
            self.assertEqual(self.j, [
                [0xB0+d, 0x21, 65], [0x90+d, 0x36, 127], [0xB0+d, 0x22, 63],
                [0xB1-d, 0x21, 66], [0x90+d, 0x36, 0],
                [0x90+d, 0x36, 127], [0x90+d, 0x36, 0]])
            self.j.clear()
        self.assertFalse(self.c)

    def test_scratch_switch_during_touch(self):
        for msg in ([0x90, 59, 127], [0x90, 45, 127], [0x90, 45, 127],
                    [0x90, 45, 0], [0x90, 59, 0], [0x90, 59, 127],
                    [0xB2, 16, 65], [0x90, 59, 0], [0x90, 45, 127],
                    [0x90, 59, 127], [0xB2, 16, 65]):
            self.b.receive(msg, 0)
        self.assertEqual(self.j, [[144, 54, 127], [144, 54, 0], [176, 33, 65],
                                  [144, 54, 127], [176, 34, 65]])

    def test_delta_conservation(self):
        for mode in ('centered', 'signed'):
            for rev in (True, False):
                b = Bridge(self.c.append, self.j.append, rev, mode)
                for v in range(128):
                    self.j.clear()
                    b.receive([0xB2, 16, v], 0)
                    self.assertEqual(bool(self.j), v != 64)
                    total = 0
                    for s, cc, val in self.j:
                        self.assertEqual((s, cc), (176, 33))
                        self.assertTrue(0 <= val < 128)
                        total += val-64 if mode == 'centered' else (val+64) % 128 - 64
                    self.assertEqual(total, (64-v) if rev else (v-64))

    def test_stop_and_long_hold(self):
        for d in (0, 1):
            self.b.receive([144+d, 59, 127], 0)
        self.b.tick(120)
        self.assertEqual(len(self.j), 2)
        self.b.stop()
        self.b.stop()
        self.assertEqual(self.j[2:], [[144, 54, 0], [145, 54, 0]])

    def test_bend_timeout_reversal_and_manual_override(self):
        b = Bridge(self.c.append, None)
        b.receive([178, 16, 66], 0)
        b.receive([178, 16, 63], .02)
        b.receive([178, 16, 63], .05)
        b.tick(.1)
        self.assertEqual(self.c, [[144, 33, 127], [144, 33, 0], [144, 32, 127]])
        b.tick(.12)
        self.assertEqual(self.c[-1], [144, 32, 0])
        b.receive([178, 17, 65], 1)
        b.receive([145, 32, 127], 1.01)
        b.receive([178, 17, 65], 1.02)
        b.tick(2)
        self.assertEqual(self.c[-3:], [[145, 33, 127], [145, 33, 0], [145, 32, 127]])
        b.stop()
        self.assertEqual(self.c[-1], [145, 32, 0])

    def test_all_csv_inputs_and_isolation(self):
        with CONTROL_FILE.open(newline='') as f:
            rows = list(csv.reader(f))[1:]
        self.assertTrue(all(len(r) == 15 and not any(r[8:13]) for r in rows))
        for code in self.b.codes:
            data = list(code) + [127]
            self.b.receive(data, 0)
            self.assertEqual(self.c[-1], data)
        for invalid in ([0xf0, 1, 0xf7], [0x90, 58, 1], [0xb0, 127, 127],
                        [0xb2, 17, 128], [0xf8], [0x90, 55]):
            self.b.receive(invalid, 0)
        self.assertEqual(len(self.c), 41)
        self.assertFalse(self.j)


class Ports(unittest.TestCase):
    def test_two_endpoints(self):
        args = options(['--controls-out', 'Controls A', '--jog-out', 'Jog A'])
        paths = route(args, ['XMOS Spin 2 4'], ['Jog A 8', 'Controls A 9'])
        self.assertEqual([p[0] for p in paths], [0, 1, 0])
        self.assertIsNone(route(options(['--bend-only']), ['Vestax MIDI In'], [CONTROLS])[2])

    def test_ambiguous_missing_and_feedback(self):
        for argv, inputs, outputs in [
            ([], ['Vestax MIDI In 0', 'Vestax MIDI In 1'], [CONTROLS, JOG]),
            ([], ['Vestax MIDI In'], [CONTROLS]),
            (['--input', JOG], [JOG+' 1'], [CONTROLS, JOG]),
            (['--jog-out', CONTROLS], ['Vestax MIDI In'], [CONTROLS])]:
            with self.assertRaises(ValueError):
                route(options(argv), inputs, outputs)

    def devices(self, messages):
        midi, src, ctl, jog = Mock(), Mock(), Mock(), Mock()
        midi.MidiIn.return_value = src
        midi.MidiOut.side_effect = [ctl, jog]
        src.get_ports.return_value = ['Vestax MIDI In']
        ctl.get_ports.return_value = [CONTROLS, JOG]
        src.get_message.side_effect = messages
        return midi, src, ctl, jog

    def test_monitor_no_output(self):
        midi, src, ctl, jog = self.devices([([0xB2, 16, 65], 0), KeyboardInterrupt])
        ctl.get_ports.return_value = []
        with redirect_stdout(StringIO()) as out:
            run(options(['--monitor']), midi)
        self.assertIn('jog B0 21 41', out.getvalue())
        for device in (ctl, jog):
            device.open_port.assert_not_called()
            device.send_message.assert_not_called()
        src.close_port.assert_called_once()

    def test_input_disappears(self):
        midi, src, ctl, jog = self.devices([([145, 59, 127], 0), None])
        src.get_ports.side_effect = [['Vestax MIDI In'], []]
        with redirect_stdout(StringIO()), self.assertRaisesRegex(RuntimeError, 'disconnected'):
            run(options([]), midi, clock=iter([0, .1, 1.2]).__next__)
        self.assertEqual([c.args[0] for c in jog.send_message.call_args_list],
                         [[145, 54, 127], [145, 54, 0]])
        for device in (src, ctl, jog):
            device.close_port.assert_called_once()


if __name__ == '__main__':
    unittest.main(verbosity=2)
