"""Selected GDTF 1.2 DMX value and local addressing checks.

No expansion of geometry instances or inference of a fixture footprint.
"""
from collections import Counter
import re

from .diagnostics import Diagnostic

SPEC = "GDTF 1.2 / DIN SPEC 15800:2022-02"
INT_MAX = 2**31 - 1
# Evaluation budget, not a normative resolution limit.
MAX_COMPARE_BYTES = 64

def parse_dmx_value(raw):
    match = re.fullmatch(r"([0-9]+)/([1-9][0-9]*)(s?)", raw)
    if not match:
        raise ValueError("Expected an unsigned DMXValue value/bytes or value/bytess")
    value_text, width_text, shift = match.groups()
    # Do not allocate a huge integer or shift based on untrusted byte counts.
    try:
        value = int(value_text)
        width = int(width_text)
    except ValueError as exc:
        raise OverflowError("Numeric text exceeds evaluation budget") from exc
    if value.bit_length() > width * 8:
        raise ValueError("Value does not fit its declared byte count")
    return value, width, bool(shift)

def convert_dmx(value, width, shift, target):
    """Convert most-significant bytes, mirroring or zero-filling as specified."""
    if not 1 <= target <= MAX_COMPARE_BYTES:
        raise OverflowError("Target resolution exceeds evaluation budget")
    if width > MAX_COMPARE_BYTES:
        raise OverflowError("Source resolution exceeds evaluation budget")
    if width >= target:
        return value >> (8 * (width - target))
    if shift:
        return value << (8 * (target - width))
    original = value.to_bytes(width, "big")
    repeated = (original * ((target + width - 1) // width))[:target]
    return int.from_bytes(repeated, "big")

def validate_dmx(fixture, label):
    diagnostics = []
    def report(code, element, message, category="semantic", severity="error"):
        location = element.getroottree().getpath(element)
        diagnostics.append(Diagnostic(code, category, label,
            f"line {element.sourceline}, {location}: {message}", severity))

    def number(element, name, default, low, high):
        raw = element.get(name, default)
        try:
            value = int(raw)
        except (ValueError, TypeError):
            report("GDTF_DMX_INTEGER", element, f"{name} is not a supported integer")
            return None
        if not low <= value <= high:
            report("GDTF_DMX_INTEGER", element,
                   f"{name}={raw!r} is outside {low}..{high}")
            return None
        return value

    def value(element, name, default=None, allow_none=False):
        raw = element.get(name, default)
        if raw is None or (allow_none and raw == "None"):
            return None
        try:
            return parse_dmx_value(raw)
        except OverflowError as exc:
            report("GDTF_DMX_EVALUATION_LIMIT", element, f"{name}: {exc}",
                   "coverage", "warning")
        except ValueError as exc:
            report("GDTF_DMX_VALUE", element, f"{name}={raw!r}: {exc} ({SPEC}, DMXValue)")
        return None

    def converted(element, name, parsed, target):
        if parsed is None or target is None:
            return None
        try:
            return convert_dmx(*parsed, target)
        except OverflowError as exc:
            report("GDTF_DMX_EVALUATION_LIMIT", element, f"{name}: {exc}",
                   "coverage", "warning")
            return None

    # Break numbers are local; repeated mappings on separate instances are valid.
    for reference in fixture.iter("GeometryReference"):
        seen = set()
        for br in reference.findall("Break"):
            n = number(br, "DMXBreak", "1", 1, 255)
            if n is not None:
                if n in seen:
                    report("GDTF_DMX_BREAK_DUPLICATE", br,
                           f"Repeated break {n} in one GeometryReference (Table 49)")
                seen.add(n)
            # Absolute DMXAddress syntax/range remains the responsibility of
            # the pinned XSD; its Universe.Address discrepancy is documented.

    for mode in fixture.findall("DMXModes/DMXMode"):
        channels = mode.findall("DMXChannels/DMXChannel")
        widths = {}
        master_widths = {}
        master_counts = Counter()
        for channel in channels:
            raw = channel.get("Offset", "None")
            width = None
            if raw != "None":
                parts = raw.split(",")
                try:
                    offsets = [int(part) for part in parts]
                except ValueError:
                    report("GDTF_DMX_OFFSET", channel, "Invalid offset array (Table 58)")
                else:
                    if any(not 1 <= offset <= INT_MAX for offset in offsets):
                        report("GDTF_DMX_OFFSET", channel,
                               "Offsets must be positive signed 32-bit addresses (Table 58)")
                    elif len(set(offsets)) != len(offsets):
                        report("GDTF_DMX_OFFSET_DUPLICATE", channel,
                               "Multiple significance bytes share the same offset",
                               "integrity")
                    else:
                        width = len(offsets)
                        # Relative offsets are not capped at 512 by this check.
                        # Effective addressing needs geometry/break expansion.
            if channel.get("DMXBreak", "1") != "Overwrite":
                number(channel, "DMXBreak", "1", 1, INT_MAX)
            widths[channel] = width
            logicals = channel.findall("LogicalChannel")
            if logicals:
                path = f"{channel.get('Geometry')}_{logicals[0].get('Attribute')}"
                master_counts[path] += 1
                master_widths[path] = width
                for logical in logicals:
                    for idx, fn in enumerate(logical.findall("ChannelFunction"), 1):
                        name = fn.get("Name")
                        if name is None:
                            name = f"{fn.get('Attribute', 'NoFeature')} {idx}"
                        key = f"{path}.{logical.get('Attribute')}.{name}"
                        master_counts[key] += 1
                        master_widths[key] = width

        for channel in channels:
            width = widths[channel]
            value(channel, "Highlight", "None", allow_none=True)
            for logical in channel.findall("LogicalChannel"):
                functions = logical.findall("ChannelFunction")
                starts = []
                for fn in functions:
                    start = converted(fn, "DMXFrom", value(fn, "DMXFrom", "0/1"), width)
                    starts.append(start)
                    value(fn, "Default")
                    master = fn.get("ModeMaster")
                    master_width = (master_widths.get(master)
                                    if master_counts[master] == 1 else None)
                    low = converted(fn, "ModeFrom", value(fn, "ModeFrom",
                                    "0/1" if master is not None else None), master_width)
                    high = converted(fn, "ModeTo", value(fn, "ModeTo",
                                     "0/1" if master is not None else None), master_width)
                    if master is not None and low is not None and high is not None and low > high:
                        report("GDTF_MODE_RANGE", fn,
                               "ModeFrom exceeds ModeTo at master resolution (Table 60)")

                # Do not infer the effective ranges of mode-dependent functions.
                independent = all(fn.get("ModeMaster") is None for fn in functions)
                if independent:
                    for idx in range(1, len(starts)):
                        prev, curr = starts[idx-1], starts[idx]
                        if prev is not None and curr is not None and prev >= curr:
                            report("GDTF_FUNCTION_RANGE_ORDER", functions[idx],
                                   "Consecutive DMXFrom values must increase for non-mode-dependent functions (Table 60)")
                for idx, fn in enumerate(functions):
                    start = starts[idx]
                    end = None
                    if independent and start is not None and width is not None and width <= MAX_COMPARE_BYTES:
                        if idx == len(functions) - 1:
                            end = (1 << (8 * width)) - 1
                        elif starts[idx+1] is not None:
                            end = starts[idx+1] - 1
                        if end is not None and end < start:
                            end = None
                    previous = None
                    for channel_set in fn.findall("ChannelSet"):
                        current = converted(channel_set, "DMXFrom",
                                            value(channel_set, "DMXFrom", "0/1"), width)
                        if current is not None:
                            if previous is not None and previous >= current:
                                report("GDTF_CHANNEL_SET_ORDER", channel_set,
                                       "Consecutive ChannelSet DMXFrom values must increase (Table 61)")
                            if end is not None and not start <= current <= end:
                                report("GDTF_CHANNEL_SET_RANGE", channel_set,
                                       "ChannelSet start is outside its parent function range (Table 61)")
                        previous = current

        for macro_value in mode.iter("MacroDMXValue"):
            value(macro_value, "Value")
    return diagnostics
