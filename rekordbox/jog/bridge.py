"""Vestax Spin 2 -> rekordbox 0.2.1. Only live MIDI I/O requires python-rtmidi."""
import argparse
import csv
from pathlib import Path
import re
import sys
import time

CONTROLS = 'Spin2 Controls'
JOG = 'PIONEER DDJ-ERGO'
INPUTS = ('Vestax MIDI In', 'XMOS Spin 2', 'Vestax Spin 2')
CONTROL_FILE = Path(__file__).with_name('Spin2-Controls.midi.csv')


def control_codes():
    with CONTROL_FILE.open(encoding='utf-8-sig', newline='') as f:
        rows = csv.reader(f)
        if next(rows, None) != ['@file', '1', CONTROLS]:
            raise ValueError('Wrong Spin2 Controls CSV header')
        codes = [bytes.fromhex(code) for row in rows for code in row[3:8] if code]
    if len(codes) != 41 or len(set(codes)) != 41 or any(len(x) != 2 for x in codes):
        raise ValueError('Expected 41 distinct MIDI inputs')
    return set(codes)


class Bridge:
    """All changes of state and MIDI writes take place on the same thread."""

    def __init__(self, controls, jog, reverse=False, jog_format='centered'):
        self.controls, self.jog = controls, jog
        self.codes = control_codes()
        self.sign = -1 if reverse else 1
        self.centered = jog_format == 'centered'
        self.touch = [False, False]   # touch actually sent to the DJ software
        self.vinyl = [True, True]     # local SCRATCH switch, independent of the GUI
        self.switch_down = [False, False]
        self.bend = [None, None]
        self.until = [0., 0.]
        self.held = set()
        self.manual = set()

    def button(self, deck, note, on):
        key = (deck, note)
        if on != (key in self.held):
            self.controls([0x90 + deck, note, 127 if on else 0])
            (self.held.add if on else self.held.discard)(key)

    def release(self, deck):
        if self.bend[deck] is not None:
            self.button(deck, self.bend[deck], False)
            self.bend[deck] = None

    def tick(self, now):
        for d in range(2):
            if now >= self.until[d]:
                self.release(d)

    def contact(self, d, on):
        if self.jog and self.touch[d] != on:
            self.jog([0x90 + d, 0x36, 127 if on else 0])
            self.touch[d] = on

    def rotate(self, d, val, now):
        delta = self.sign * (val - 0x40)
        if not delta:
            return
        if self.jog:
            # The Spin 2 uses the same CC for the rim and top on each deck.
            cc = 0x22 if self.touch[d] else 0x21
            while delta:
                # Reversing -64 gives +64, one step beyond a signed 7-bit CC.
                step = max(-64, min(63, delta))
                encoded = 0x40 + step if self.centered else step & 0x7f
                self.jog([0xB0 + d, cc, encoded])
                delta -= step
        elif not any((d, n) in self.manual for n in (0x20, 0x21)):
            note = 0x21 if delta > 0 else 0x20
            if self.bend[d] != note:
                self.release(d)
                self.button(d, note, True)
                self.bend[d] = note
            self.until[d] = now + 0.065

    def receive(self, msg, now):
        if len(msg) != 3:
            return
        s, key, val = msg
        if not (0 <= key < 128 and 0 <= val < 128):
            return
        d = s & 15
        if s == 0xB2 and key in (0x10, 0x11):
            self.rotate(key - 0x10, val, now)
        elif s in (0x90, 0x91, 0x92, 0x80, 0x81, 0x82):
            on = s >= 0x90 and val != 0
            if d < 2 and key == 0x3B:
                self.contact(d, on and self.vinyl[d])
            elif d < 2 and key == 0x2D:
                if on and not self.switch_down[d]:
                    self.contact(d, False)
                    self.vinyl[d] = not self.vinyl[d]
                self.switch_down[d] = on
            elif bytes([0x90 + d, key]) in self.codes:
                if d < 2 and key in (0x20, 0x21):
                    self.release(d)
                    (self.manual.add if on else self.manual.discard)((d, key))
                self.button(d, key, on)
        elif s in (0xB0, 0xB1, 0xB4) and bytes([s, key]) in self.codes:
            self.controls(msg)

    def stop(self):
        # Attempt the other deck even if one of the virtual ports went away.
        errors = []
        for d in range(2):
            try:
                self.contact(d, False)
            except Exception as exc:
                errors.append(exc)
        for d, n in list(self.held):
            try:
                self.button(d, n, False)
            except Exception as exc:
                errors.append(exc)
        self.manual.clear()
        self.bend = [None, None]
        self.switch_down = [False, False]
        if errors:
            raise RuntimeError('Could not release all MIDI controls') from errors[0]


def matches(actual, wanted):
    # WinMM may append a numeric index to the port name.
    return re.fullmatch(re.escape(wanted) + r'(?: \d+)?', actual, re.I) is not None


def resolve(names, wanted):
    found = [(i, n) for i, n in enumerate(names) if any(matches(n, w) for w in wanted)]
    if len(found) != 1:
        raise ValueError(f'Missing or ambiguous port: {wanted}. Run --list.')
    return found[0]


def route(args, inputs, outputs):
    source = resolve(inputs, (args.input,) if args.input else INPUTS)
    if args.monitor:
        return source, None, None
    controls = resolve(outputs, (args.controls_out,))
    jog = None if args.bend_only else resolve(outputs, (args.jog_out,))
    if jog and jog[0] == controls[0]:
        raise ValueError('The jog and controls outputs must be different.')
    for name in (CONTROLS, JOG, args.controls_out, args.jog_out):
        if matches(source[1], name) or (args.input and matches(name, args.input)):
            raise ValueError('Loopback input rejected. Select the physical Spin 2 input.')
    return source, controls, jog


def run(args, midi, clock=time.monotonic, sleep=time.sleep):
    source = midi.MidiIn(queue_size_limit=4096)
    controls = midi.MidiOut()
    jog = midi.MidiOut()
    inputs, outputs = source.get_ports(), controls.get_ports()
    if args.list:
        print('Input:', inputs, '\nOutput:', outputs)
        return
    src, ctl, wheel = route(args, inputs, outputs)

    def sender(out, label):
        def send(msg):
            if args.trace or args.monitor:
                print(label, bytes(msg).hex(' ').upper())
            if not args.monitor:
                out.send_message(msg)
        return send

    bridge = Bridge(sender(controls, 'controls'), None if args.bend_only else
                    sender(jog, 'jog'), args.reverse, args.jog_format)
    opened = []
    try:
        for device, port in ((controls, ctl), (jog, wheel), (source, src)):
            if port:
                device.open_port(port[0])
                opened.append(device)
        print('Input:', src[1])
        if args.monitor:
            print('Monitor only. All outputs below are simulated.')
        else:
            print('Controls:', ctl[1], '| Jog:', wheel[1] if wheel else 'bend-only')
        print('Spin 2 ready. Ctrl+C to stop.')
        next_check = clock() + 1
        while True:
            event = source.get_message()
            now = clock()
            bridge.tick(now)
            if event:
                if args.trace or args.monitor:
                    print('in', bytes(event[0]).hex(' ').upper())
                bridge.receive(event[0], now)
            else:
                if now >= next_check:
                    # No timeout on stationary touch. Only release if the port disappears.
                    if src[1] not in source.get_ports():
                        raise RuntimeError('Spin 2 disconnected. Reconnect and restart.')
                    next_check = now + 1
                sleep(.001)
    except KeyboardInterrupt:
        pass
    finally:
        try:
            bridge.stop()
        finally:
            for device in reversed(opened):
                device.close_port()


def options(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument('--list', action='store_true', help='list MIDI ports and exit')
    mode.add_argument('--monitor', action='store_true', help='preview without sending MIDI')
    ap.add_argument('--input', help='physical MIDI input name')
    ap.add_argument('--controls-out', default=CONTROLS)
    ap.add_argument('--jog-out', default=JOG)
    ap.add_argument('--reverse', action='store_true')
    ap.add_argument('--jog-format', choices=('centered', 'signed'), default='centered')
    ap.add_argument('--bend-only', action='store_true')
    ap.add_argument('--trace', action='store_true', help='print traffic while sending MIDI')
    return ap.parse_args(argv)


if __name__ == '__main__':
    args = options()
    try:
        import rtmidi
    except ImportError:
        sys.exit('Install python-rtmidi in this Python environment first.')
    try:
        run(args, rtmidi)
    except (ValueError, RuntimeError, OSError, rtmidi.RtMidiError) as error:
        sys.exit(f'MIDI error: {error}')
