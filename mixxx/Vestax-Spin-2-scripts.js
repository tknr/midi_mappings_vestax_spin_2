// Vestax Spin 2 for Mixxx 2.5+. MIDI addresses come from the Spin 2 TSI and djay map.
var VestaxSpin2 = {
    // Adjust these after checking the motion on your Spin 2.
    jogTicksPerRevolution: 300,
    jogDirection: 1,
    jogBendScale: 1,
    seekSecondsPerTick: 0.15,
    shifted: false,
    decks: [],
    connections: [],
    ledValues: {},
    rolls: ["0.125", "0.25", "0.5"],
};

VestaxSpin2.makeDeck = function(number) {
    return {
        number: number,
        midiChannel: number - 1,
        group: "[Channel" + number + "]",
        fx: "[EffectRack1_EffectUnit" + number + "]",
        vinyl: true,
        touching: false,
        scratching: false,
        samplerHeld: false,
        fxSlot: 0,
        held: {},
    };
};

VestaxSpin2.slot = function(deck, slot) {
    return "[EffectRack1_EffectUnit" + deck.number + "_Effect" + slot + "]";
};

VestaxSpin2.sampler = function(deck, pad) {
    return "[Sampler" + ((deck.number - 1) * 6 + pad + 1) + "]";
};

VestaxSpin2.pressed = function(status, value) {
    return (status & 0xf0) === 0x90 && value > 0;
};

VestaxSpin2.pulse = function(group, key) {
    engine.setValue(group, key, 1);
    engine.setValue(group, key, 0);
};

VestaxSpin2.toggle = function(group, key) {
    engine.setValue(group, key, engine.getValue(group, key) ? 0 : 1);
};

VestaxSpin2.led = function(channel, note, on) {
    var status = 0x90 + channel;
    var value = on ? 0x7f : 0;
    var id = status * 128 + note;
    if (this.ledValues[id] !== value) {
        this.ledValues[id] = value;
        midi.sendShortMsg(status, note, value);
    }
};

VestaxSpin2.watch = function(group, key, callback) {
    this.connections.push(engine.makeConnection(group, key, callback));
    callback(engine.getValue(group, key));
};

VestaxSpin2.updatePadLeds = function(deck) {
    var samplerLayer = deck.samplerHeld && this.shifted;
    var fxLayer = deck.samplerHeld && !this.shifted;
    var samplerCount = engine.getValue("[App]", "num_samplers");
    for (var pad = 0; pad < 6; pad++) {
        var green = false;
        var orange = false;
        if (samplerLayer) {
            if ((deck.number - 1) * 6 + pad + 1 <= samplerCount) {
                green = engine.getValue(this.sampler(deck, pad), "play");
            }
        } else if (fxLayer) {
            if (pad < 3) {
                green = deck.fxSlot === pad + 1;
            } else {
                var slot = this.slot(deck, pad - 2);
                green = engine.getValue(slot, "loaded") && engine.getValue(slot, "enabled");
            }
        } else if (pad < 3) {
            orange = engine.getValue(deck.group, "beatloop_" + this.rolls[pad] + "_enabled");
        } else {
            green = engine.getValue(deck.group, "hotcue_" + (pad - 2) + "_enabled");
        }
        var note = 0x26 + pad + (pad >= 3 ? 1 : 0);
        this.led(deck.midiChannel, note, orange);
        this.led(deck.midiChannel, note + 0x30, green);
    }
};

VestaxSpin2.watchSamplers = function(count) {
    for (var i = 1; i <= 12; i++) {
        if (this.samplerConnections[i]) {
            this.samplerConnections[i].disconnect();
            delete this.samplerConnections[i];
        }
        if (i <= count) {
            var deck = this.decks[i <= 6 ? 0 : 1];
            this.samplerConnections[i] = engine.makeConnection(
                "[Sampler" + i + "]", "play", this.updatePadLeds.bind(this, deck));
        }
    }
    this.decks.forEach(this.updatePadLeds.bind(this));
};

VestaxSpin2.init = function() {
    var mapping = VestaxSpin2;
    mapping.shifted = false;
    mapping.decks = [mapping.makeDeck(1), mapping.makeDeck(2)];
    mapping.connections = [];
    mapping.samplerConnections = [];
    mapping.ledValues = {};

    mapping.decks.forEach(function(deck) {
        [
            ["play_indicator", 0x5e], ["cue_indicator", 0x2f], ["sync_enabled", 0x31],
            ["slip_enabled", 0x61], ["pfl", 0x32], ["loop_enabled", 0x24],
        ].forEach(function(binding) {
            mapping.watch(deck.group, binding[0], function(value) {
                mapping.led(deck.midiChannel, binding[1], value);
            });
        });
        mapping.watch(deck.fx, "group_" + deck.group + "_enable", function(value) {
            mapping.led(deck.midiChannel, 0x22, value);
        });
        mapping.led(deck.midiChannel, 0x2d, !deck.vinyl);

        var updatePads = mapping.updatePadLeds.bind(mapping, deck);
        mapping.rolls.forEach(function(size, index) {
            mapping.watch(deck.group, "beatloop_" + size + "_enabled", updatePads);
            mapping.watch(deck.group, "hotcue_" + (index + 1) + "_enabled", updatePads);
            mapping.watch(mapping.slot(deck, index + 1), "loaded", updatePads);
            mapping.watch(mapping.slot(deck, index + 1), "enabled", updatePads);
            engine.softTakeover(mapping.slot(deck, index + 1), "meta", true);
        });
        engine.softTakeover(deck.fx, "mix", true);

        // The TSI lists eight LED notes per deck, starting at the bottom of each meter.
        mapping.watch(deck.group, "vu_meter", function(level) {
            var count = Math.max(0, Math.min(8, Math.ceil(level * 8)));
            var firstNote = deck.number === 1 ? 0x26 : 0x2e;
            for (var i = 0; i < 8; i++) {
                mapping.led(2, firstNote + i, i < count);
            }
        });
    });
    mapping.watch("[App]", "num_samplers", mapping.watchSamplers.bind(mapping));
    mapping.watch("[Recording]", "status", function(value) {
        mapping.led(2, 0x25, value > 0);
    });
    mapping.led(2, 0x20, false);
};

VestaxSpin2.shutdown = function() {
    var mapping = VestaxSpin2;
    mapping.connections.concat(mapping.samplerConnections || []).forEach(function(connection) {
        connection.disconnect();
    });
    mapping.decks.forEach(function(deck) {
        Object.keys(deck.held).forEach(function(note) {
            engine.setValue(deck.group, deck.held[note], 0);
        });
        if (engine.isScratching(deck.number)) {
            engine.scratchDisable(deck.number, false);
        }
    });
    Object.keys(mapping.ledValues).forEach(function(id) {
        var status = Math.floor(id / 128);
        midi.sendShortMsg(status, id % 128, 0);
    });
};

VestaxSpin2.setScratch = function(deck) {
    var shouldScratch = deck.vinyl && deck.touching && !this.shifted;
    if (shouldScratch === deck.scratching) {
        if (this.shifted && engine.isScratching(deck.number)) {
            engine.scratchDisable(deck.number, false);
        }
        return;
    }
    deck.scratching = shouldScratch;
    if (shouldScratch) {
        var alpha = 1 / 8;
        engine.scratchEnable(deck.number, this.jogTicksPerRevolution, 100 / 3, alpha, alpha / 32);
    } else {
        engine.scratchDisable(deck.number, !this.shifted);
    }
};

VestaxSpin2.jog = function(channel, control, value) {
    var mapping = VestaxSpin2;
    var deck = mapping.decks[control - 0x10];
    var ticks = (value - 64) * mapping.jogDirection;
    if (!ticks) {
        return;
    }
    if (mapping.shifted) {
        var duration = engine.getValue(deck.group, "duration");
        if (duration > 0) {
            var position = engine.getValue(deck.group, "playposition");
            var target = position + (ticks * mapping.seekSecondsPerTick) / duration;
            engine.setValue(deck.group, "playposition", Math.max(0, Math.min(1, target)));
        }
    } else if (deck.scratching || engine.isScratching(deck.number)) {
        engine.scratchTick(deck.number, ticks);
    } else {
        engine.setValue(deck.group, "jog", ticks * mapping.jogBendScale);
    }
};

VestaxSpin2.strip = function(channel, control, value) {
    var deck = VestaxSpin2.decks[channel];
    if (engine.getValue(deck.group, "track_loaded")) {
        engine.setValue(deck.group, "playposition", value / 127);
    }
};

VestaxSpin2.fxTarget = function(deck) {
    if (deck.samplerHeld && deck.fxSlot > 0) {
        return [this.slot(deck, deck.fxSlot), "meta"];
    }
    return [deck.fx, "mix"];
};

VestaxSpin2.selectFxKnob = function(deck, slot) {
    if (deck.fxSlot !== slot) {
        deck.fxSlot = slot;
        var target = this.fxTarget(deck);
        engine.softTakeoverIgnoreNextValue(target[0], target[1]);
    }
};

VestaxSpin2.fxKnob = function(channel, control, value) {
    var mapping = VestaxSpin2;
    var target = mapping.fxTarget(mapping.decks[channel]);
    engine.setParameter(target[0], target[1], value / 127);
};

VestaxSpin2.globalButton = function(channel, note, value, status) {
    var mapping = VestaxSpin2;
    var down = mapping.pressed(status, value);
    if (note === 0x20) {
        mapping.shifted = down;
        mapping.led(2, note, down);
        mapping.decks.forEach(function(deck) {
            mapping.setScratch(deck);
            mapping.updatePadLeds(deck);
        });
    } else if (down) {
        if (note === 0x21 || note === 0x22) {
            mapping.pulse("[Library]", note === 0x21 ? "MoveUp" : "MoveDown");
        } else if (note === 0x23 || note === 0x24) {
            mapping.pulse(mapping.decks[note - 0x23].group, "LoadSelectedTrack");
        } else {
            mapping.pulse("[Recording]", "toggle_recording");
        }
    }
};

VestaxSpin2.hold = function(deck, note, key) {
    deck.held[note] = key;
    engine.setValue(deck.group, key, 1);
};

VestaxSpin2.deckButton = function(channel, note, value, status) {
    var mapping = VestaxSpin2;
    var deck = mapping.decks[channel];
    var group = deck.group;
    var down = mapping.pressed(status, value);
    var shifted = mapping.shifted;

    if (note === 0x3b) {
        deck.touching = down;
        mapping.setScratch(deck);
        return;
    }
    if (note === 0x33) {
        if (down && !deck.samplerHeld && shifted) {
            engine.setValue("[Skin]", "show_samplers", 1);
        }
        if (!down) {
            // Change the pickup target back to dry/wet before leaving the layer.
            mapping.selectFxKnob(deck, 0);
        }
        deck.samplerHeld = down;
        mapping.updatePadLeds(deck);
        return;
    }
    if (!down) {
        if (deck.held[note]) {
            engine.setValue(group, deck.held[note], 0);
            delete deck.held[note];
        }
        return;
    }
    if (deck.held[note]) {
        return;
    }

    if (note >= 0x62 && note <= 0x67) {
        var pad = note - 0x62;
        if (shifted) {
            var sample = mapping.sampler(deck, pad);
            if ((deck.number - 1) * 6 + pad + 1 <= engine.getValue("[App]", "num_samplers") &&
                    engine.getValue(sample, "track_loaded")) {
                mapping.pulse(sample, "start_play");
            }
        } else if (pad < 3) {
            mapping.selectFxKnob(deck, deck.fxSlot === pad + 1 ? 0 : pad + 1);
        } else {
            mapping.toggle(mapping.slot(deck, pad - 2), "enabled");
        }
        mapping.updatePadLeds(deck);
        return;
    }

    if (note >= 0x26 && note <= 0x28) {
        var size = mapping.rolls[note - 0x26];
        if (shifted) {
            mapping.pulse(group, "beatloop_" + size + "_toggle");
        } else {
            mapping.hold(deck, note, "beatlooproll_" + size + "_activate");
        }
        return;
    }
    if (note >= 0x2a && note <= 0x2c) {
        var cue = "hotcue_" + (note - 0x29);
        if (shifted) {
            mapping.pulse(group, cue + "_clear");
        } else {
            mapping.hold(deck, note, cue + "_activate");
        }
        return;
    }

    switch (note) {
    case 0x20:
    case 0x21:
        var direction = note === 0x20 ? "down" : "up";
        if (shifted) {
            mapping.pulse(group, "rate_perm_" + direction + "_small");
        } else {
            mapping.hold(deck, note, "rate_temp_" + direction);
        }
        break;
    case 0x22:
        if (shifted) {
            mapping.pulse(deck.fx, "next_chain_preset");
        } else {
            mapping.toggle(deck.fx, "group_" + group + "_enable");
        }
        break;
    case 0x23:
        mapping.pulse(group, "loop_halve");
        break;
    case 0x24:
        mapping.pulse(group, "beatloop_activate");
        break;
    case 0x25:
        mapping.pulse(group, "loop_double");
        break;
    case 0x2d:
        deck.vinyl = !deck.vinyl;
        mapping.setScratch(deck);
        mapping.led(channel, note, !deck.vinyl);
        break;
    case 0x2e:
        if (shifted) {
            mapping.pulse(group, "start_stop");
        } else {
            mapping.toggle(group, "play");
        }
        break;
    case 0x2f:
        if (shifted) {
            mapping.pulse(group, "beatjump_backward");
        } else {
            mapping.hold(deck, note, "cue_default");
        }
        break;
    case 0x30:
        mapping.pulse(group, shifted ? "beatjump_forward" : "cue_gotoandplay");
        break;
    case 0x31:
        mapping.toggle(group, shifted ? "slip_enabled" : "sync_enabled");
        break;
    case 0x32:
        mapping.toggle(group, shifted ? "keylock" : "pfl");
        break;
    }
};
