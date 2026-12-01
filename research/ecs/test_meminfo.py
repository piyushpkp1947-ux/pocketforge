from integrated_runner import parse_linux_meminfo


def test_parse_linux_meminfo_reads_kib_values():
    values = parse_linux_meminfo("MemTotal:       1000 kB\nMemAvailable:    700 kB\nSwapFree:        300 kB\n")
    assert values["MemAvailable"] == 700
    assert values["SwapFree"] == 300


def test_parse_linux_meminfo_ignores_malformed_lines():
    values = parse_linux_meminfo("bad line\nMemAvailable: nope kB\nSwapFree: 4 kB\n")
    assert "MemAvailable" not in values
    assert values["SwapFree"] == 4
