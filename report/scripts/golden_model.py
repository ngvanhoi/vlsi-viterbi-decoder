#!/usr/bin/env python3
"""
Golden Reference Model & Cycle-Accurate Hardware Simulator
for Viterbi Decoder (K=3, R=1/2, G1=111b, G2=101b, 4-state, RE, 5-bit PM).

Spec conventions (to be cross-checked once input.txt/output.txt are provided):
- Bit order: MSB-first (data_in[15:14] = rx_pair at step t0, ..., data_in[1:0] at t7).
- Encoded output pair per step: (O1, O2) where
    O1 = in_bit ^ S0 ^ S1
    O2 = in_bit ^ S1
  and state transition is: (S0_next, S1_next) = (in_bit, S0).
  State index encoding: state = (S0 << 1) | S1  (0=00, 1=01, 2=10, 3=11).
- Initial Path Metrics: PM[00]=0, PM[01]=PM[10]=PM[11]=16 (5-bit unsigned [0..31]).
- Tie-breaking: '<=' operator (branch A / smaller state index wins).
"""

from __future__ import annotations

import argparse
import itertools
import json
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Dict, List, Tuple


# ---------------------------------------------------------------------------
# 1. Trellis definitions (G1 = x^2 + x + 1 = 111b, G2 = x^2 + 1 = 101b)
# ---------------------------------------------------------------------------

def encoder_step(state: int, in_bit: int) -> Tuple[int, int]:
    """Return (next_state, out_2bit) where state = (S0<<1)|S1, out = (O1<<1)|O2."""
    s0 = (state >> 1) & 1
    s1 = state & 1
    o1 = in_bit ^ s0 ^ s1
    o2 = in_bit ^ s1
    next_state = ((in_bit & 1) << 1) | s0
    return next_state, (o1 << 1) | o2


def encode_frame(msg_8bit: int, n_bits: int = 8, init_state: int = 0) -> int:
    """Encode n_bits MSB-first into 2*n_bits MSB-first codeword."""
    state = init_state
    codeword = 0
    for i in range(n_bits - 1, -1, -1):
        bit = (msg_8bit >> i) & 1
        state, sym = encoder_step(state, bit)
        codeword = (codeword << 2) | sym
    return codeword


def hamming_dist_2bit(a: int, b: int) -> int:
    diff = (a ^ b) & 0x3
    return ((diff >> 1) & 1) + (diff & 1)


def compute_bmu(rx_pair: int) -> Tuple[int, int, int, int]:
    """Return (bm_00, bm_01, bm_10, bm_11)."""
    return (
        hamming_dist_2bit(rx_pair, 0b00),
        hamming_dist_2bit(rx_pair, 0b01),
        hamming_dist_2bit(rx_pair, 0b10),
        hamming_dist_2bit(rx_pair, 0b11),
    )


# Predecessors for each next_state (branch A = smaller predecessor state, branch B = larger)
# Verified directly from encoder_step:
#   S00 (0): from S00 (in=0, out=00), from S01 (in=0, out=11)
#   S01 (1): from S10 (in=0, out=10), from S11 (in=0, out=01)
#   S10 (2): from S00 (in=1, out=11), from S01 (in=1, out=00)
#   S11 (3): from S10 (in=1, out=01), from S11 (in=1, out=10)
TRELLIS_PREDS: Dict[int, Tuple[Tuple[int, int], Tuple[int, int], int]] = {
    # next_state: ((predA, symA), (predB, symB), decoded_bit)
    0: ((0, 0b00), (1, 0b11), 0),
    1: ((2, 0b10), (3, 0b01), 0),
    2: ((0, 0b11), (1, 0b00), 1),
    3: ((2, 0b01), (3, 0b10), 1),
}


def verify_trellis_consistency() -> None:
    """Cross-check TRELLIS_PREDS against encoder_step for all 8 transitions."""
    found = {s: [] for s in range(4)}
    for prev_s in range(4):
        for in_bit in (0, 1):
            nxt_s, sym = encoder_step(prev_s, in_bit)
            found[nxt_s].append((prev_s, sym, in_bit))
    for nxt_s in range(4):
        entries = sorted(found[nxt_s], key=lambda x: x[0])
        (pA, sA, bA), (pB, sB, bB) = entries
        assert bA == bB
        assert TRELLIS_PREDS[nxt_s] == ((pA, sA), (pB, sB), bA), f"Mismatch at state {nxt_s}"


# ---------------------------------------------------------------------------
# 2. Algorithmic Fast Decoder (for exhaustive sweeps)
# ---------------------------------------------------------------------------

def decode_frame_fast(codeword_16bit: int) -> Tuple[int, int, bool, bool, List[int], List[int]]:
    """
    Decode 16-bit MSB-first frame.
    Returns:
      data_out (8-bit int),
      best_state (0..3),
      acsu_tie_occurred (bool),
      min_tie_occurred (bool),
      step_max_sum (len 8, max pre-compare sum at t0..t7),
      step_max_pm  (len 8, max post-compare PM at t0..t7),
    """
    pm = [0, 16, 16, 16]
    hist = [0, 0, 0, 0]
    acsu_tie = False
    step_max_sum: List[int] = []
    step_max_pm: List[int] = []

    for step in range(8):
        rx = (codeword_16bit >> (14 - 2 * step)) & 0x3
        bm = compute_bmu(rx)
        next_pm = [0, 0, 0, 0]
        next_hist = [0, 0, 0, 0]
        max_sum_this = 0

        for s in range(4):
            (pA, symA), (pB, symB), dec_bit = TRELLIS_PREDS[s]
            sumA = pm[pA] + bm[symA]
            sumB = pm[pB] + bm[symB]
            if sumA > max_sum_this:
                max_sum_this = sumA
            if sumB > max_sum_this:
                max_sum_this = sumB
            if sumA == sumB and sumA < 16:
                acsu_tie = True
            if sumA <= sumB:
                next_pm[s] = sumA
                next_hist[s] = ((hist[pA] & 0x7F) << 1) | dec_bit
            else:
                next_pm[s] = sumB
                next_hist[s] = ((hist[pB] & 0x7F) << 1) | dec_bit

        pm = next_pm
        hist = next_hist
        step_max_sum.append(max_sum_this)
        step_max_pm.append(max(pm))

    # Min_Selector (2-level comparator tree with <= tie-breaking: S00 > S01 > S10 > S11)
    min_val = min(pm)
    min_tie = pm.count(min_val) > 1

    if pm[0] <= pm[1]:
        m01, id01 = pm[0], 0
    else:
        m01, id01 = pm[1], 1
    if pm[2] <= pm[3]:
        m23, id23 = pm[2], 2
    else:
        m23, id23 = pm[3], 3
    best_state = id01 if m01 <= m23 else id23

    return hist[best_state], best_state, acsu_tie, min_tie, step_max_sum, step_max_pm


# ---------------------------------------------------------------------------
# 3. Cycle-Accurate Hardware Simulator (for Specification Timing Diagrams)
# ---------------------------------------------------------------------------

@dataclass
class CycleRecord:
    cycle: int
    # Inputs sampled at posedge
    rst_n: int
    start: int
    data_in_hex: str
    # Registered state BEFORE posedge (stable during this cycle)
    state: str
    step_cnt: int
    in_shift_reg_hex: str
    pm_before: List[int]
    hist_before_bin: List[str]
    # Moore outputs & combinational signals during this cycle (before posedge)
    ready: int
    done: int
    init: int
    en: int
    rx_pair_bin: str
    bm: List[int]
    acsu_sums: Dict[str, List[int]]
    surv_dec_bin: str
    best_state: int
    data_out_comb_bin: str
    # Registered state AFTER posedge
    next_state: str
    next_step_cnt: int
    pm_after: List[int]
    hist_after_bin: List[str]


class ViterbiCycleSimulator:
    """
    Cycle-accurate model matching the Viterbi_Decoder_Top specification:
    - Moore FSM: ST_IDLE -> ST_LOAD (1 cyc) -> ST_DECODE (8 cyc) -> ST_DONE (1 cyc) -> ST_IDLE
    - Total latency per frame: 10 cycles from start acceptance (1 LOAD + 8 DECODE + 1 DONE).
    """

    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        self.state = "ST_IDLE"
        self.step_cnt = 0
        self.in_shift_reg = 0
        self.pm = [0, 0, 0, 0]
        self.hist = [0, 0, 0, 0]
        self.cycle = 0

    def _comb_outputs(self) -> Dict[str, object]:
        ready = 1 if self.state == "ST_IDLE" else 0
        done = 1 if self.state == "ST_DONE" else 0
        init = 1 if self.state == "ST_LOAD" else 0
        en = 1 if self.state == "ST_DECODE" else 0

        rx_pair = (self.in_shift_reg >> 14) & 0x3
        bm = list(compute_bmu(rx_pair))

        acsu_sums: Dict[str, List[int]] = {}
        surv_bits = [0, 0, 0, 0]
        next_pm_comb = [0, 0, 0, 0]
        next_hist_comb = [0, 0, 0, 0]

        for s in range(4):
            (pA, symA), (pB, symB), dec_bit = TRELLIS_PREDS[s]
            sumA = self.pm[pA] + bm[symA]
            sumB = self.pm[pB] + bm[symB]
            acsu_sums[f"S{s:02b}"] = [sumA, sumB]
            if sumA <= sumB:
                surv_bits[s] = 0
                next_pm_comb[s] = sumA
                next_hist_comb[s] = ((self.hist[pA] & 0x7F) << 1) | dec_bit
            else:
                surv_bits[s] = 1
                next_pm_comb[s] = sumB
                next_hist_comb[s] = ((self.hist[pB] & 0x7F) << 1) | dec_bit

        # surv_dec[3:0] -> MSB is surv_dec[3] (Node 3), LSB is surv_dec[0] (Node 0)
        surv_dec_str = f"{surv_bits[3]}{surv_bits[2]}{surv_bits[1]}{surv_bits[0]}"

        # Min_Selector (combinational)
        m01, id01 = (self.pm[0], 0) if self.pm[0] <= self.pm[1] else (self.pm[1], 1)
        m23, id23 = (self.pm[2], 2) if self.pm[2] <= self.pm[3] else (self.pm[3], 3)
        best_state = id01 if m01 <= m23 else id23
        data_out_comb = self.hist[best_state]

        return {
            "ready": ready,
            "done": done,
            "init": init,
            "en": en,
            "rx_pair": rx_pair,
            "bm": bm,
            "acsu_sums": acsu_sums,
            "surv_dec_str": surv_dec_str,
            "next_pm_comb": next_pm_comb,
            "next_hist_comb": next_hist_comb,
            "best_state": best_state,
            "data_out_comb": data_out_comb,
        }

    def step(self, start: int = 0, data_in: int = 0, rst_n: int = 1) -> CycleRecord:
        comb = self._comb_outputs()

        state_before = self.state
        step_before = self.step_cnt
        shift_before = self.in_shift_reg
        pm_before = list(self.pm)
        hist_before = [f"{h:08b}" for h in self.hist]

        if rst_n == 0:
            self.state = "ST_IDLE"
            self.step_cnt = 0
            self.in_shift_reg = 0
            self.pm = [0, 0, 0, 0]
            self.hist = [0, 0, 0, 0]
        else:
            # Latch data_in on start in ST_IDLE or during ST_LOAD (per spec: ST_LOAD latches data_in,
            # init=1 initializes PM/SMU and step_cnt=0). To make data_in sampling unambiguous,
            # data_in is latched into in_shift_reg on posedge of ST_LOAD (or when entering ST_LOAD).
            # Spec Section 4 (FSM_Controller):
            #   ST_IDLE: start==1 -> ST_LOAD
            #   ST_LOAD: init=1, latch data_in[15:0] into in_shift_reg, step_cnt<=0 -> ST_DECODE
            #   ST_DECODE: en=1, shift left 2 bits, step_cnt++, if step_cnt==7 -> ST_DONE
            #   ST_DONE: done=1, -> ST_IDLE
            if self.state == "ST_IDLE":
                if start == 1:
                    self.state = "ST_LOAD"
            elif self.state == "ST_LOAD":
                self.in_shift_reg = data_in & 0xFFFF
                self.step_cnt = 0
                self.pm = [0, 16, 16, 16]
                self.hist = [0, 0, 0, 0]
                self.state = "ST_DECODE"
            elif self.state == "ST_DECODE":
                self.pm = list(comb["next_pm_comb"])
                self.hist = list(comb["next_hist_comb"])
                self.in_shift_reg = ((self.in_shift_reg << 2) & 0xFFFF)
                if self.step_cnt == 7:
                    self.state = "ST_DONE"
                    self.step_cnt = 0
                else:
                    self.step_cnt += 1
            elif self.state == "ST_DONE":
                self.state = "ST_IDLE"
                self.step_cnt = 0

        rec = CycleRecord(
            cycle=self.cycle,
            rst_n=rst_n,
            start=start,
            data_in_hex=f"0x{data_in & 0xFFFF:04X}",
            state=state_before,
            step_cnt=step_before,
            in_shift_reg_hex=f"0x{shift_before:04X}",
            pm_before=pm_before,
            hist_before_bin=hist_before,
            ready=int(comb["ready"]),
            done=int(comb["done"]),
            init=int(comb["init"]),
            en=int(comb["en"]),
            rx_pair_bin=f"{int(comb['rx_pair']):02b}",
            bm=list(comb["bm"]),
            acsu_sums=dict(comb["acsu_sums"]),
            surv_dec_bin=str(comb["surv_dec_str"]),
            best_state=int(comb["best_state"]),
            data_out_comb_bin=f"{int(comb['data_out_comb']):08b}",
            next_state=self.state,
            next_step_cnt=self.step_cnt,
            pm_after=list(self.pm),
            hist_after_bin=[f"{h:08b}" for h in self.hist],
        )
        self.cycle += 1
        return rec


# ---------------------------------------------------------------------------
# 4. Exhaustive Verifications & Surveys
# ---------------------------------------------------------------------------

def run_exhaustive_pm_bound_sweep() -> Dict[str, object]:
    """Exhaustively sweep all 2^16 = 65,536 possible 16-bit input frames."""
    max_sum_per_step = [0] * 8
    max_pm_per_step = [0] * 8
    min_pm_max_per_step = [0] * 8  # max over all frames of min(PM) at step t

    for cw in range(65536):
        pm = [0, 16, 16, 16]
        for step in range(8):
            rx = (cw >> (14 - 2 * step)) & 0x3
            bm = compute_bmu(rx)
            next_pm = [0, 0, 0, 0]
            for s in range(4):
                (pA, symA), (pB, symB), _ = TRELLIS_PREDS[s]
                sumA = pm[pA] + bm[symA]
                sumB = pm[pB] + bm[symB]
                if sumA > max_sum_per_step[step]:
                    max_sum_per_step[step] = sumA
                if sumB > max_sum_per_step[step]:
                    max_sum_per_step[step] = sumB
                next_pm[s] = sumA if sumA <= sumB else sumB
            pm = next_pm
            m_pm = max(pm)
            if m_pm > max_pm_per_step[step]:
                max_pm_per_step[step] = m_pm
            mn_pm = min(pm)
            if mn_pm > min_pm_max_per_step[step]:
                min_pm_max_per_step[step] = mn_pm

    # Theoretical bounds:
    # t=1 (step 0): pre-compare sum <= 18, post-compare PM <= 18, min PM <= 1
    # t>=2 (step >= 1): min PM <= t, post-compare PM <= t + 2
    # pre-compare sum: t=2 -> 18+2=20? Wait: check! At t=1, PM[S01]=18, PM[S11]=18,
    # so at t=2 pre-compare sum for branch from S01 or S11 can be 18+2=20!
    # That's why exhaustive sweep is SO valuable!
    theoretical_pm_bound = [18] + [t + 2 for t in range(2, 9)]
    theoretical_min_pm_bound = list(range(1, 9))

    return {
        "total_frames_checked": 65536,
        "steps": [f"t{i+1}" for i in range(8)],
        "empirical_max_pre_compare_sum": max_sum_per_step,
        "empirical_max_post_compare_pm": max_pm_per_step,
        "empirical_max_min_pm": min_pm_max_per_step,
        "theoretical_pm_bound": theoretical_pm_bound,
        "theoretical_min_pm_bound": theoretical_min_pm_bound,
        "overall_max_intermediate_value": max(max(max_sum_per_step), max(max_pm_per_step)),
        "fits_in_5bit_unsigned": max(max(max_sum_per_step), max(max_pm_per_step)) <= 31,
    }


def run_exhaustive_error_survey() -> Dict[str, object]:
    """
    Exhaustive survey over all 256 8-bit messages x all <=2-bit error patterns on 16 bits
    (1 + 16 + 120 = 137 patterns => 35,072 total cases).
    Tracks overall FER/BER, per-bit-position error rate (t0..t7), and breakdown by tie-break.
    """
    error_groups = {
        "0_bit_error": [0],
        "1_bit_error": [1 << b for b in range(16)],
        "2_bit_error": [(1 << b1) | (1 << b2) for b1, b2 in itertools.combinations(range(16), 2)],
    }

    summary: Dict[str, object] = {}
    for label, patterns in error_groups.items():
        total_cases = 0
        frame_errors = 0
        bit_errors_total = 0
        bit_errors_by_pos = [0] * 8  # index 0 = t0 (MSB bit 7), index 7 = t7 (LSB bit 0)

        # Breakdown by Min_Selector tie-break AND any tie-break (ACSU or Min_Selector)
        cases_with_any_tie = 0
        fer_with_any_tie = 0
        cases_no_tie = 0
        fer_no_tie = 0

        cases_with_min_tie = 0
        fer_with_min_tie = 0
        cases_no_min_tie = 0
        fer_no_min_tie = 0

        bit_err_pos_min_tie = [0] * 8
        bit_err_pos_no_min_tie = [0] * 8

        for msg in range(256):
            cw = encode_frame(msg, 8)
            for err_mask in patterns:
                total_cases += 1
                rx_cw = cw ^ err_mask
                dec, _, acsu_tie, min_tie, _, _ = decode_frame_fast(rx_cw)
                any_tie = acsu_tie or min_tie
                diff = msg ^ dec
                is_fer = diff != 0

                if is_fer:
                    frame_errors += 1
                if any_tie:
                    cases_with_any_tie += 1
                    if is_fer:
                        fer_with_any_tie += 1
                else:
                    cases_no_tie += 1
                    if is_fer:
                        fer_no_tie += 1

                if min_tie:
                    cases_with_min_tie += 1
                    if is_fer:
                        fer_with_min_tie += 1
                else:
                    cases_no_min_tie += 1
                    if is_fer:
                        fer_no_min_tie += 1

                if diff:
                    for pos in range(8):
                        if (diff >> (7 - pos)) & 1:
                            bit_errors_total += 1
                            bit_errors_by_pos[pos] += 1
                            if min_tie:
                                bit_err_pos_min_tie[pos] += 1
                            else:
                                bit_err_pos_no_min_tie[pos] += 1

        summary[label] = {
            "patterns_per_msg": len(patterns),
            "total_cases": total_cases,
            "frame_errors": frame_errors,
            "fer_pct": round(100.0 * frame_errors / total_cases, 4),
            "bit_errors_total": bit_errors_total,
            "ber_pct": round(100.0 * bit_errors_total / (total_cases * 8), 4),
            "bit_error_rate_by_pos_pct": [
                round(100.0 * c / total_cases, 4) for c in bit_errors_by_pos
            ],
            "bit_errors_by_pos": bit_errors_by_pos,
            "tie_any": {
                "cases": cases_with_any_tie,
                "frame_errors": fer_with_any_tie,
                "fer_pct": round(100.0 * fer_with_any_tie / cases_with_any_tie, 4) if cases_with_any_tie else 0.0,
            },
            "no_tie_any": {
                "cases": cases_no_tie,
                "frame_errors": fer_no_tie,
                "fer_pct": round(100.0 * fer_no_tie / cases_no_tie, 4) if cases_no_tie else 0.0,
            },
            "tie_min_selector": {
                "cases": cases_with_min_tie,
                "frame_errors": fer_with_min_tie,
                "fer_pct": round(100.0 * fer_with_min_tie / cases_with_min_tie, 4) if cases_with_min_tie else 0.0,
                "bit_err_pos_pct": [
                    round(100.0 * c / cases_with_min_tie, 4) if cases_with_min_tie else 0.0
                    for c in bit_err_pos_min_tie
                ],
            },
            "no_tie_min_selector": {
                "cases": cases_no_min_tie,
                "frame_errors": fer_no_min_tie,
                "fer_pct": round(100.0 * fer_no_min_tie / cases_no_min_tie, 4) if cases_no_min_tie else 0.0,
                "bit_err_pos_pct": [
                    round(100.0 * c / cases_no_min_tie, 4) if cases_no_min_tie else 0.0
                    for c in bit_err_pos_no_min_tie
                ],
            },
        }

    # Distance bucket breakdown for 2-bit errors (d = |b2 - b1|)
    dist_bucket_defs = [
        ("d_1_adjacent", 1, 1),
        ("d_2_to_4_near", 2, 4),
        ("d_5_to_8_medium", 5, 8),
        ("d_9_to_15_far", 9, 15),
    ]
    dist_buckets: Dict[str, object] = {}
    for bkey, d_lo, d_hi in dist_bucket_defs:
        bpats = [
            (1 << b1) | (1 << b2)
            for b1, b2 in itertools.combinations(range(16), 2)
            if d_lo <= abs(b2 - b1) <= d_hi
        ]
        btot = 0
        berr = 0
        for msg in range(256):
            cw = encode_frame(msg, 8)
            for m in bpats:
                btot += 1
                dec, *_ = decode_frame_fast(cw ^ m)
                if dec != msg:
                    berr += 1
        dist_buckets[bkey] = {
            "d_range": [d_lo, d_hi],
            "patterns_per_msg": len(bpats),
            "total_cases": btot,
            "frame_errors": berr,
            "fer_pct": round(100.0 * berr / btot, 4),
        }
    summary["2_bit_error"]["distance_buckets"] = dist_buckets
    return summary


def run_worked_examples() -> Dict[str, object]:
    """Generate cycle-accurate traces for worked examples used in Ch1, Ch3, Ch4, AppA."""
    # Example A: 8-bit frame 10011010 (0x9A) — starts with 1,0,0,1,1,0 matching requirements.md Table 1.1,
    # followed by 1,0 (unterminated frame, ends at non-zero state).
    msg_a = 0b10011010
    cw_a_clean = encode_frame(msg_a, 8)
    # 1-bit error at bit 11 (step t2, O1 flipped) -> still corrects 100%
    cw_a_1err = cw_a_clean ^ (1 << 11)
    # 2-bit error at bit 11 (t2) and bit 6 (t4) -> still corrects 100%
    cw_a_2err = cw_a_clean ^ (1 << 11) ^ (1 << 6)

    def simulate_single_frame(cw: int, include_busy_start: bool = False) -> List[Dict[str, object]]:
        sim = ViterbiCycleSimulator()
        trace = []
        # Cycle 0: reset active
        trace.append(asdict(sim.step(start=0, data_in=0, rst_n=0)))
        # Cycle 1: IDLE, start=1
        trace.append(asdict(sim.step(start=1, data_in=cw, rst_n=1)))
        # Cycle 2: LOAD (data_in held stable during LOAD)
        trace.append(asdict(sim.step(start=0, data_in=cw, rst_n=1)))
        # Cycles 3..10: 8 DECODE cycles
        for k in range(8):
            spurious_start = 1 if (include_busy_start and k == 3) else 0
            trace.append(asdict(sim.step(start=spurious_start, data_in=0xAAAA if spurious_start else cw, rst_n=1)))
        # Cycle 11: DONE
        trace.append(asdict(sim.step(start=0, data_in=0, rst_n=1)))
        # Cycle 12: back to IDLE
        trace.append(asdict(sim.step(start=0, data_in=0, rst_n=1)))
        return trace

    # Verify all 3 decode back to msg_a
    dec_clean, bs_clean, _, _, _, _ = decode_frame_fast(cw_a_clean)
    dec_1err, bs_1err, _, _, _, _ = decode_frame_fast(cw_a_1err)
    dec_2err, bs_2err, _, _, _, _ = decode_frame_fast(cw_a_2err)
    assert dec_clean == msg_a, f"Clean decode mismatch: {dec_clean:08b} vs {msg_a:08b}"
    assert dec_1err == msg_a, f"1-err decode mismatch: {dec_1err:08b} vs {msg_a:08b}"
    assert dec_2err == msg_a, f"2-err decode mismatch: {dec_2err:08b} vs {msg_a:08b}"

    # Verify requirements.md 6-bit sequence: inputs 1,0,0,1,1,0 -> outputs 11,10,11,11,01,01
    req_6bit_cw = encode_frame(0b100110, 6)
    assert req_6bit_cw == 0b111011110101, f"requirements.md mismatch: {req_6bit_cw:012b}"

    return {
        "example_clean": {
            "msg_bin": f"{msg_a:08b}",
            "msg_hex": f"0x{msg_a:02X}",
            "codeword_bin": f"{cw_a_clean:016b}",
            "codeword_hex": f"0x{cw_a_clean:04X}",
            "decoded_bin": f"{dec_clean:08b}",
            "best_state": f"S{bs_clean:02b}",
            "trace": simulate_single_frame(cw_a_clean, include_busy_start=True),
        },
        "example_1err": {
            "msg_bin": f"{msg_a:08b}",
            "error_mask_bin": f"{(1 << 11):016b}",
            "codeword_bin": f"{cw_a_1err:016b}",
            "codeword_hex": f"0x{cw_a_1err:04X}",
            "decoded_bin": f"{dec_1err:08b}",
            "best_state": f"S{bs_1err:02b}",
            "trace": simulate_single_frame(cw_a_1err),
        },
        "example_2err": {
            "msg_bin": f"{msg_a:08b}",
            "error_mask_bin": f"{((1 << 11) | (1 << 6)):016b}",
            "codeword_bin": f"{cw_a_2err:016b}",
            "codeword_hex": f"0x{cw_a_2err:04X}",
            "decoded_bin": f"{dec_2err:08b}",
            "best_state": f"S{bs_2err:02b}",
            "trace": simulate_single_frame(cw_a_2err),
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Viterbi Decoder Golden Model & Verification")
    parser.add_argument("--verify", action="store_true", help="Run full verification and export JSON")
    parser.add_argument(
        "--out",
        type=Path,
        default=Path(__file__).resolve().parent.parent / "data" / "golden_results.json",
    )
    args = parser.parse_args()

    verify_trellis_consistency()
    pm_bounds = run_exhaustive_pm_bound_sweep()
    error_survey = run_exhaustive_error_survey()
    worked = run_worked_examples()

    assert error_survey["0_bit_error"]["frame_errors"] == 0, "Zero-error sweep must be 100% pass!"
    assert pm_bounds["fits_in_5bit_unsigned"], "PM exceeded 5-bit unsigned!"

    results = {
        "pm_bound_sweep": pm_bounds,
        "error_survey": error_survey,
        "worked_examples": worked,
    }

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")

    print("=== VERIFICATION SUMMARY ===")
    print(f"Trellis consistency: PASS")
    print(f"0-bit error exhaustive (256/256): PASS (FER = {error_survey['0_bit_error']['fer_pct']}%)")
    print(f"65,536-frame PM sweep:")
    print(f"  Steps:          {pm_bounds['steps']}")
    print(f"  Max pre-sum:    {pm_bounds['empirical_max_pre_compare_sum']}")
    print(f"  Max post-PM:    {pm_bounds['empirical_max_post_compare_pm']}")
    print(f"  Theory PM <=:   {pm_bounds['theoretical_pm_bound']}")
    print(f"  Max min(PM):    {pm_bounds['empirical_max_min_pm']}")
    print(f"  Overall max:    {pm_bounds['overall_max_intermediate_value']} (fits 5-bit [0..31]: {pm_bounds['fits_in_5bit_unsigned']})")
    for k in ("1_bit_error", "2_bit_error"):
        e = error_survey[k]
        print(f"{k} ({e['total_cases']} cases): FER={e['fer_pct']}%, BER={e['ber_pct']}%")
        print(f"  Bit err by pos (t0..t7 %): {e['bit_error_rate_by_pos_pct']}")
        print(f"  Min-tie FER: {e['tie_min_selector']['fer_pct']}% ({e['tie_min_selector']['cases']} cases) vs No-min-tie FER: {e['no_tie_min_selector']['fer_pct']}% ({e['no_tie_min_selector']['cases']} cases)")
    print(f"Saved full golden results to: {args.out}")


if __name__ == "__main__":
    main()
