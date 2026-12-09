import argparse
import json
import os
import sqlite3
from collections import Counter, defaultdict

SPIDER_TEST = 'data/spider_data_processed/spider_test.json'
DB_DIR = 'data/spider_data/test_database'
RESULTS_DIR = 'results'
OUT_DIR = 'output'

SYNTAX_PATTERNS = [
    'syntax error',
    'unrecognized token',
    'incomplete input',
    'parser stack overflow',
    'unterminated',
    'malformed',
    'near',
]

SCHEMA_PATTERNS = [
    'no such table',
    'no such column',
    'ambiguous column name',
    'unknown column',
]

def normalize(sql):
    return (sql or '').strip()

def is_overgeneration(sql):
    s = normalize(sql)
    upper = s.upper()
    if len(s) > 400:
        return True
    if upper.count(' AND ') >= 4 or upper.count(' OR ') >= 4:
        return True
    if upper.count('SELECT ') > 1:
        return True
    return False

def categorize_error(sql, err_msg):
    s = normalize(sql)

    if not s:
        return 'empty_output', 'syntax_invalid'

    if err_msg is None:
        return 'valid', 'valid'

    msg = err_msg.lower()

    if is_overgeneration(s) and any(p in msg for p in SYNTAX_PATTERNS):
        return 'overgeneration', 'syntax_invalid'

    if any(p in msg for p in SYNTAX_PATTERNS):
        return 'syntax_error', 'syntax_invalid'

    if any(p in msg for p in SCHEMA_PATTERNS):
        return 'schema_error', 'schema_invalid'

    return 'other_runtime_error', 'other_invalid'

def build_instance_to_dbid():
    data = json.load(open(SPIDER_TEST, encoding='utf-8'))
    return {row['instance_id']: row['input']['db_id'] for row in data}

def get_conn(db_id):
    db_path = os.path.join(DB_DIR, db_id, f'{db_id}.sqlite')
    if not os.path.exists(db_path):
        return None
    return sqlite3.connect(db_path)

def analyze_file(path, instance_to_dbid):
    rows = json.load(open(path, encoding='utf-8'))

    total = len(rows)
    valid_count = 0
    syntax_invalid_count = 0
    invalid_breakdown = Counter()
    family_breakdown = Counter()
    examples = defaultdict(list)
    detailed = []

    for row in rows:
        pred = normalize(row.get('predicted_sql', ''))
        db_id = instance_to_dbid.get(row.get('instance_id'))
        err_msg = None

        if not pred:
            pass
        elif db_id is None:
            err_msg = 'db_id_not_found'
        else:
            conn = get_conn(db_id)
            if conn is None:
                err_msg = 'database_file_not_found'
            else:
                try:
                    conn.execute('EXPLAIN QUERY PLAN ' + pred).fetchall()
                except Exception as e:
                    err_msg = str(e)
                finally:
                    conn.close()

        category, family = categorize_error(pred, err_msg)
        is_valid = (category == 'valid')

        if is_valid:
            valid_count += 1
        if family == 'syntax_invalid':
            syntax_invalid_count += 1

        if not is_valid:
            invalid_breakdown[category] += 1
            family_breakdown[family] += 1
            if len(examples[category]) < 3:
                examples[category].append({
                    'instance_id': row.get('instance_id'),
                    'question': row.get('question'),
                    'predicted_sql': pred,
                    'error_message': err_msg,
                })

        detailed.append({
            **row,
            'db_id': db_id,
            'valid_sql': is_valid,
            'error_category': category,
            'error_family': family,
            'error_message': err_msg,
        })

    summary = {
        'file': os.path.basename(path),
        'total': total,
        'valid_sql_count': valid_count,
        'valid_sql_rate': round(100 * valid_count / total, 2) if total else 0.0,
        'syntax_invalid_count': syntax_invalid_count,
        'syntax_invalid_rate': round(100 * syntax_invalid_count / total, 2) if total else 0.0,
        'invalid_breakdown': dict(invalid_breakdown),
        'invalid_family_breakdown': dict(family_breakdown),
        'example_cases': dict(examples),
    }
    return summary, detailed

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--regime', choices=['zero', 'few'], required=True)
    args = parser.parse_args()

    os.makedirs(OUT_DIR, exist_ok=True)
    instance_to_dbid = build_instance_to_dbid()

    spider_files = sorted(
        f for f in os.listdir(RESULTS_DIR)
        if f.startswith('result_spider_') and f.endswith('.json') and f'_{args.regime}_' in f
    )

    all_summaries = []

    for fname in spider_files:
        path = os.path.join(RESULTS_DIR, fname)
        summary, detailed = analyze_file(path, instance_to_dbid)
        all_summaries.append(summary)

        base = fname.replace('.json', '')
        with open(os.path.join(OUT_DIR, f'{base}_validity_detailed.json'), 'w', encoding='utf-8') as f:
            json.dump(detailed, f, indent=2, ensure_ascii=False)

    with open(os.path.join(OUT_DIR, f'spider_{args.regime}_validity_summary.json'), 'w', encoding='utf-8') as f:
        json.dump(all_summaries, f, indent=2, ensure_ascii=False)

    print(f"{'file':48} {'valid':>8} {'valid%':>8} {'syntax_bad':>11} {'syntax%':>8}")
    print("-" * 90)
    for s in all_summaries:
        print(f"{s['file']:48} {s['valid_sql_count']:>8} {s['valid_sql_rate']:>7.2f}% {s['syntax_invalid_count']:>11} {s['syntax_invalid_rate']:>7.2f}%")

if __name__ == '__main__':
    main()
