#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import argparse
import re
from decimal import Decimal, getcontext

getcontext().prec = 28

ROAM_MARK = "ROAM_HO_SYNC_COMPLETE"

# Support both newer and older field styles seen in logs
RE_FWMSG_TS = re.compile(r"FWMSG:\s*\[(\d+)\]")
RE_HWQ_NEW = re.compile(r"vdevid__peerid__tidnum__hwqid\s*:\s*(0x[0-9a-fA-F]+)")
RE_HWQ_OLD = re.compile(r"peerid_tidnum_hwq\s*:\s*(0x[0-9a-fA-F]+)")
RE_PPDU_ID = re.compile(r"\bppdu_id\s*:\s*(0x[0-9a-fA-F]+)")
RE_SWSCHED = re.compile(r"sw_sched_id__mpdutried__failed\s*:\s*(0x[0-9a-fA-F]+)")
RE_SEQNUM = re.compile(r"seqnum__sifs__sch\s*:\s*(0x[0-9a-fA-F]+)")


def ts_to_ms(ts: int) -> Decimal:
    # Internal docs use FWMSG timestamp / 19200 => milliseconds
    return Decimal(ts) / Decimal(19200)


def fmt_ms(ms: Decimal) -> str:
    return f"{ms.quantize(Decimal('0.000001'))}"


def extract_fwmsg_ts(line: str):
    m = RE_FWMSG_TS.search(line)
    return int(m.group(1)) if m else None


def extract_hwq_hex(line: str):
    m = RE_HWQ_NEW.search(line)
    if m:
        return m.group(1)
    m = RE_HWQ_OLD.search(line)
    if m:
        return m.group(1)
    return None


def parse_tried_failed(sw_hex: str):
    """
    As documented:
      sw_sched_id__mpdutried__failed
      Bit[23:12] = mpdutried
      Bit[11:0]  = failed
    """
    v = int(sw_hex, 16)
    failed = v & 0xFFF
    tried = (v >> 12) & 0xFFF
    return tried, failed


def parse_sched_status(seq_hex: str):
    """
    Use lowest 8 bits from seqnum__sifs__sch as sched status.
    Success is status == 0.
    """
    v = int(seq_hex, 16)
    return v & 0xFF


def hwqid_is_0b(hwq_hex: str):
    """
    Internal doc example uses hwqid=0b.
    For current field format, use lowest 8 bits.
    """
    v = int(hwq_hex, 16)
    return (v & 0xFF) == 0x0B


def is_good_txppdu0(line: str):
    """
    Valid successful data TX frame per documented method:
      - contains TXPPDU_0
      - has hwqid field and hwqid == 0x0b
      - has ppdu_id
      - mpdutried > 0
      - failed < mpdutried
      - sched status == 0
    """
    if "TXPPDU_0" not in line:
        return False

    hwq_hex = extract_hwq_hex(line)
    m_ppdu = RE_PPDU_ID.search(line)
    m_sw = RE_SWSCHED.search(line)
    m_seq = RE_SEQNUM.search(line)

    if not (hwq_hex and m_ppdu and m_sw and m_seq):
        return False

    try:
        if not hwqid_is_0b(hwq_hex):
            return False

        tried, failed = parse_tried_failed(m_sw.group(1))
        status = parse_sched_status(m_seq.group(1))
    except Exception:
        return False

    return tried > 0 and failed < tried and status == 0


def analyze_log(path: str):
    good_tx = []   # list of dicts: line_no, ts, line
    roam_events = []  # list of dicts: line_no, ts, line

    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        for idx, line in enumerate(f, start=1):
            ts = extract_fwmsg_ts(line)
            if ts is None:
                continue

            if is_good_txppdu0(line):
                good_tx.append({
                    "line_no": idx,
                    "ts": ts,
                    "line": line.rstrip("\n")
                })

            if ROAM_MARK in line:
                roam_events.append({
                    "line_no": idx,
                    "ts": ts,
                    "line": line.rstrip("\n")
                })

    return good_tx, roam_events


def pair_events(good_tx, roam_events):
    """
    For each ROAM_HO_SYNC_COMPLETE:
      - last successful TXPPDU_0 before roam line
      - first successful TXPPDU_0 after roam line
    """
    pairs = []

    good_line_numbers = [x["line_no"] for x in good_tx]

    for roam in roam_events:
        prev_tx = None
        next_tx = None

        # last good tx before roam
        for x in reversed(good_tx):
            if x["line_no"] < roam["line_no"]:
                prev_tx = x
                break

        # first good tx after roam
        for x in good_tx:
            if x["line_no"] > roam["line_no"]:
                next_tx = x
                break

        if prev_tx and next_tx:
            t1_ms = ts_to_ms(prev_tx["ts"])
            t2_ms = ts_to_ms(next_tx["ts"])
            latency_ms = t2_ms - t1_ms

            pairs.append({
                "roam": roam,
                "prev_tx": prev_tx,
                "next_tx": next_tx,
                "t1_ms": t1_ms,
                "t2_ms": t2_ms,
                "latency_ms": latency_ms
            })

    return pairs


def main():
    parser = argparse.ArgumentParser(
        description="Calculate roam latency from CNSS FW logs using ROAM_HO_SYNC_COMPLETE and TXPPDU_0 markers."
    )
    parser.add_argument("logfile", help="Path to CNSS FW log")
    parser.add_argument("--show-lines", action="store_true", help="Show matched log lines")
    args = parser.parse_args()

    good_tx, roam_events = analyze_log(args.logfile)

    print(f"Found successful TXPPDU_0 entries : {len(good_tx)}")
    print(f"Found {ROAM_MARK} events         : {len(roam_events)}")

    pairs = pair_events(good_tx, roam_events)

    if not pairs:
        print("\nNo complete roam-latency pairs found.")
        print("Check whether:")
        print("  - per-ppdu logging is enabled")
        print("  - log contains ROAM_HO_SYNC_COMPLETE")
        print("  - TXPPDU_0 lines include hwqid/mpdutried/failed/seqnum fields")
        return

    print("\nResults")
    print("-" * 120)
    print(f"{'Idx':<4} {'PrevLine':<8} {'RoamLine':<8} {'NextLine':<8} {'T1(ms)':<18} {'T2(ms)':<18} {'Latency(ms)':<18}")
    print("-" * 120)

    for i, p in enumerate(pairs, start=1):
        print(
            f"{i:<4} "
            f"{p['prev_tx']['line_no']:<8} "
            f"{p['roam']['line_no']:<8} "
            f"{p['next_tx']['line_no']:<8} "
            f"{fmt_ms(p['t1_ms']):<18} "
            f"{fmt_ms(p['t2_ms']):<18} "
            f"{fmt_ms(p['latency_ms']):<18}"
        )

    if args.show_lines:
        print("\nMatched lines")
        print("=" * 120)
        for i, p in enumerate(pairs, start=1):
            print(f"\nPair #{i}")
            print(f"PREV TX : line {p['prev_tx']['line_no']}: {p['prev_tx']['line']}")
            print(f"ROAM    : line {p['roam']['line_no']}: {p['roam']['line']}")
            print(f"NEXT TX : line {p['next_tx']['line_no']}: {p['next_tx']['line']}")

    # Optional summary stats
    latencies = [p["latency_ms"] for p in pairs]
    min_lat = min(latencies)
    max_lat = max(latencies)
    avg_lat = sum(latencies) / Decimal(len(latencies))

    print("\nSummary")
    print("-" * 120)
    print(f"Pairs found     : {len(pairs)}")
    print(f"Min latency(ms) : {fmt_ms(min_lat)}")
    print(f"Avg latency(ms) : {fmt_ms(avg_lat)}")
    print(f"Max latency(ms) : {fmt_ms(max_lat)}")


if __name__ == "__main__":
    main()