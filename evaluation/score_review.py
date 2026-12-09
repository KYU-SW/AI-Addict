"""Score completed blinded demo sheets against the committed key digest."""

import argparse
import csv
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from evaluation.review_metrics import LABELS, kappa, wilson  # noqa: E402


def read_csv(path):
    with path.open(encoding='utf-8-sig', newline='') as handle:
        return list(csv.DictReader(handle))


def proportion(labels):
    positives = labels.count('real')
    total = sum(label in ('real', 'artifact') for label in labels)
    return dict(real=positives, classified=total, excluded=len(labels) - total,
                ppv=positives / total if total else None, wilson_95=wilson(positives, total))


def score(directory):
    sheets = [read_csv(path) for path in sorted(directory.glob('sheet_*.csv'))]
    if len(sheets) < 2 or any(not sheet or any(not row['판정'].strip() for row in sheet) for sheet in sheets):
        return {'status': '판독 대기'}

    key_path = directory / 'key.csv'
    protocol = (directory.parent / 'PROTOCOL.md').read_text(encoding='utf-8')
    expected = re.search(r'Key SHA-256: `([0-9a-f]{64})`', protocol)
    if expected is None or hashlib.sha256(key_path.read_bytes()).hexdigest() != expected.group(1):
        raise ValueError('Private key does not match the pre-review SHA-256')
    key = read_csv(key_path)
    ids = [row['id'] for row in key if row['id']]
    votes = []
    for sheet in sheets:
        vote = {row['id']: row['판정'].strip() for row in sheet}
        if len(sheet) != len(ids) or set(vote) != set(ids) or not set(vote.values()) <= set(LABELS):
            raise ValueError('Each sheet must label every ID once using the protocol categories')
        votes.append(vote)
    rows = {event_id: [vote[event_id] for vote in votes] for event_id in ids}
    disagreements = {event_id: labels for event_id, labels in rows.items() if len(set(labels)) > 1}
    labels = {event_id: values[0] if event_id not in disagreements else 'uncertain'
              for event_id, values in rows.items()}
    system = defaultdict(list)
    missed = []
    for event in key:
        event_id = event['id']
        for system_id in event['system_events'].split():
            system[system_id].append(labels.get(event_id, 'uncertain'))
        if event['system_alarm'] == '0' and labels[event_id] == 'real':
            missed.append(event)
    system_labels = [values[0] if len(set(values)) == 1 else 'uncertain' for values in system.values()]
    return dict(status='완료', readers=len(votes), kappa_type='Cohen' if len(votes) == 2 else 'Fleiss',
                kappa=kappa(list(rows.values())), disagreements=disagreements,
                raw=proportion(list(labels.values())), system=proportion(system_labels),
                missed_count=len(missed), missed_by_reason=dict(Counter(event['suppression'] for event in missed)),
                missed=missed)


def markdown(result):
    if result['status'] == '판독 대기':
        return '# 블라인드 판독\n\n판독 대기\n'
    agreement = result['kappa']
    agreement_text = f'{agreement:.3f}' if agreement is not None else '정의되지 않음'
    lines = ['# 블라인드 판독', '', f"판독자 {result['readers']}명, {result['kappa_type']} κ {agreement_text}",
             '', '| 기준 | 실제 변화 / 확정 사건 | 제외 | 양성예측도 | Wilson 95% 신뢰구간 |',
             '|---|---:|---:|---:|---|']
    for key, name in [('raw', '원시 기준'), ('system', '전체 시스템')]:
        row = result[key]
        ci = row['wilson_95']
        ppv = f"{row['ppv']:.1%}" if ci else '—'
        interval = f'{ci[0]:.1%}–{ci[1]:.1%}' if ci else '—'
        lines.append(f"| {name} | {row['real']} / {row['classified']} | {row['excluded']} | {ppv} | {interval} |")
    lines += ['', f"놓침 후보 {result['missed_count']}건"]
    lines += [f'- {reason}: {count}건' for reason, count in sorted(result['missed_by_reason'].items())]
    lines += [f"- {r['id']} · {r['room']} · {r['parameter']} · {r['start']}–{r['end']}초 · {r['suppression']}"
              for r in result['missed']]
    lines += ['', f"판독 불일치 {len(result['disagreements'])}건"]
    lines += [f"- {event_id} · {', '.join(labels)}" for event_id, labels in result['disagreements'].items()]
    lines += ['', '선정된 시연 네 건의 비전문가 판독이며 결과의 적용 범위는 시연 표본입니다.']
    return '\n'.join(lines) + '\n'


if __name__ == '__main__':
    argparse.ArgumentParser(description=__doc__).parse_args()
    result = score(ROOT / 'review/demo')
    (ROOT / 'results/review.md').write_text(markdown(result), encoding='utf-8')
    (ROOT / 'results/review.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
