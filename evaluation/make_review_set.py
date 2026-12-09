"""Generate blinded PNGs and privately map each ID to existing benchmark events."""

import argparse
import csv
import hashlib
import os
import random
import sys
from pathlib import Path

import numpy as np
from matplotlib import pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from data.real_replayer import RealCaseReplayer  # noqa: E402
from evaluation.common import ARMS, Episode, raw_baseline, replay_agents  # noqa: E402
from evaluation.review_metrics import matches  # noqa: E402
from replay.replayer import FS  # noqa: E402

SIGNALS = {'map': 'MAP (mmHg)', 'hr': 'HR (bpm)', 'spo2': 'SpO2 (%)',
           'bis': 'BIS', 'sqi': 'SQI (%)', 'etco2': 'EtCO2 (mmHg)', 'bt': 'Temp (C)'}
WAVES = {'map': ('wave', 'art'), 'hr': ('wave', 'ecg'), 'spo2': ('wave', 'pleth'),
         'bis': ('eeg', 'eeg1'), 'etco2': ('vent', 'co2')}
SUPPRESSIONS = {'flush': 'flush', 'sensor_fault': 'sensor', 'artifact': 'sensor',
                'transient': 'transient'}


def plot_event(path, episode, end, cache, room):
    start = int(episode.start)
    stop = int(episode.end if episode.end is not None else end)
    lo, hi = max(0, start - 60), min(end, stop + 61)
    ticks = np.arange(lo, hi)
    wave = WAVES.get(episode.parameter)
    fig, axes = plt.subplots(len(SIGNALS) + bool(wave), 1, figsize=(10, 9), sharex=True)
    for axis, (parameter, label) in zip(axes, SIGNALS.items()):
        values = [getattr(cache[episode.room_id, t], parameter) for t in ticks]
        axis.plot(ticks - start, np.asarray(values, dtype=float), linewidth=0.9)
        axis.set_ylabel(label, fontsize=8)
    if wave:
        group, channel = wave
        rate = FS[group]
        samples = getattr(room, group).get(channel)
        axes[-1].set_ylabel(channel.upper(), fontsize=8)
        if samples is None or not np.isfinite(samples[lo * rate:hi * rate]).any():
            axes[-1].text(0.5, 0.5, 'Waveform unavailable', transform=axes[-1].transAxes, ha='center')
        else:
            window = samples[lo * rate:hi * rate]
            axes[-1].plot(lo - start + np.arange(len(window)) / rate, window, linewidth=0.5)
    for axis in axes:
        axis.axvspan(0, stop - start, color='0.84', zorder=0)
        axis.grid(alpha=0.18)
    axes[-1].set_xlabel('Seconds relative to target start')
    fig.suptitle(f'{path.stem} | Target: {SIGNALS[episode.parameter]}')
    fig.tight_layout()
    fig.savefig(path, dpi=110)
    plt.close(fig)


def suppression_reason(episode, records, end):
    kinds = set()
    for record in records:
        interval = Episode(record['room_id'], record['parameter'], record['start'], '', end=record['end'])
        if matches(episode, interval, end):
            kinds.add(SUPPRESSIONS.get(record['kind']))
    return next((reason for reason in ('flush', 'sensor', 'transient') if reason in kinds), 'unrecorded')


def generate():
    os.chdir(ROOT)
    rp = RealCaseReplayer(from_demo_start=True, data_dir=str(ROOT / 'review/demo/no-parquet'))
    rp._load_sync()
    if any(room.source != 'clip' for room in rp.rooms.values()):
        raise ValueError('Only checked-in demo clips may be used')
    cache = {(r, t): rp.get_vitals(r, t) for r in rp.rooms for t in range(rp.max_ticks)}
    raw = raw_baseline(lambda r, t: cache[r, t], list(rp.rooms), rp.max_ticks)
    if len(raw) != 65:
        raise ValueError(f'Expected 65 raw events, found {len(raw)}')
    run = replay_agents(lambda r, t: cache[r, t], list(rp.rooms), rp.max_ticks, ARMS['full'])
    raw_order = list(range(len(raw)))
    id_order = list(range(1, len(raw) + 1))
    rng = random.Random(20261209)
    rng.shuffle(id_order)
    rng.shuffle(raw_order)
    out = ROOT / 'review/demo'
    plots = out / 'plots'
    plots.mkdir(parents=True, exist_ok=True)
    rows = []
    matched_system = set()
    for i in raw_order:
        episode = raw[i]
        room = rp.rooms[episode.room_id]
        event_id = f'R{id_order[i]:03}'
        system = [j for j, other in enumerate(run.episodes, 1) if matches(episode, other, room.length)]
        matched_system.update(system)
        reason = '' if system else suppression_reason(episode, run.suppression[episode.room_id], room.length)
        rows.append(dict(id=event_id, room=room.room, start=episode.start,
                         end=room.length if episode.end is None else episode.end,
                         parameter=episode.parameter, level=episode.first_level, system_alarm=int(bool(system)),
                         system_events=' '.join(str(j) for j in system), suppression=reason))
        plot_event(plots / f'{event_id}.png', episode, room.length, cache, room)

    key_path = out / 'key.csv'
    with key_path.open('w', encoding='utf-8', newline='') as handle:
        fields = list(rows[0])
        writer = csv.DictWriter(handle, fields, lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
        for j, episode in enumerate(run.episodes, 1):
            if j not in matched_system:
                room = rp.rooms[episode.room_id]
                writer.writerow(dict(room=room.room, parameter=episode.parameter, start=episode.start,
                                     end=room.length if episode.end is None else episode.end,
                                     system_alarm=1, system_events=j))

    for reader in ('reader1', 'reader2'):
        sheet = out / f'sheet_{reader}.csv'
        if not sheet.exists():
            with sheet.open('w', encoding='utf-8', newline='') as handle:
                writer = csv.writer(handle, lineterminator='\n')
                writer.writerow(['id', '판정', '메모'])
                writer.writerows((row['id'], '', '') for row in rows)
    digest = hashlib.sha256(key_path.read_bytes()).hexdigest()
    print(f'{len(rows)} plots; key SHA-256 {digest}')


if __name__ == '__main__':
    argparse.ArgumentParser(description=__doc__).parse_args()
    generate()
