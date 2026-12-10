"""Read PATH wave files and harmonize baseline answers.

Participant records remain local; logs/reports contain aggregates only.
"""
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path

import pandas as pd

from path_project.errors import CohortError
from path_project.features import decode_component, transform_entry


def fingerprint(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def json_write(path, value):
    Path(path).write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + '\n',
                          encoding='utf-8', newline='\n')


def load_contract(root):
    """Return (data source settings, feature mapping)."""
    root = Path(root)
    sources = json.loads((root / 'configs/data_sources.json').read_text(encoding='utf-8'))
    mapping = json.loads((root / 'configs/feature_mapping.json').read_text(encoding='utf-8'))
    return sources, mapping


def validate_ids(frame, wave, identifier, invalid_identifiers):
    if identifier not in frame:
        raise CohortError(f'Wave {wave}: identifier column absent.')
    values = frame[identifier]
    bad_type = values.map(lambda value: not isinstance(value, str))
    if bad_type.any():
        raise CohortError(f'Wave {wave}: {int(bad_type.sum())} non-string/missing identifiers; IDs were not coerced.')
    invalid = values.isin(invalid_identifiers) | values.ne(values.str.strip())
    if invalid.any():
        raise CohortError(f'Wave {wave}: {int(invalid.sum())} empty/sentinel/whitespace identifiers; no values emitted.')
    duplicated = values.duplicated(keep=False)
    if duplicated.any():
        raise CohortError(f'Wave {wave}: {int(duplicated.sum())} rows have duplicate PERSONID; one-to-one join required. No IDs emitted.')


def field_index(mapping):
    return {field['name']: field for field in mapping['fields']}


def read_wave(path, wave, columns, config):
    """Read selected columns once as strings, preserving lexical IDs and sentinels."""
    with Path(path).open(newline='', encoding=config['read_encoding']) as stream:
        header = next(csv.reader(stream, delimiter='\t'))
    missing = set(columns) - set(header)
    if missing:
        raise CohortError(f'Wave {wave}: {len(missing)} configured columns absent; check the feature header validator.')
    frame = pd.read_csv(path, sep='\t', usecols=columns, dtype='string',
                        keep_default_na=False, na_filter=False, encoding=config['read_encoding'])
    frame = frame[columns]
    validate_ids(frame, wave, config['identifier'], config['invalid_identifiers'])
    return frame


def status_series(frame, entry):
    column = entry['source_columns'][0]
    transformed = [transform_entry(entry, {column: value}) for value in frame[column]]
    return (pd.Series(pd.array([v for v,r in transformed], dtype='Int8'), index=frame.index),
            pd.Series(pd.array([r for v,r in transformed], dtype='string'), index=frame.index))


def harmonize_features(frame, wave, mapping, config):
    """Fixed dictionary operations only; all inputs come from this baseline frame."""
    result = pd.DataFrame(index=frame.index)
    component_counts = {}
    for field in mapping['fields']:
        if field['role'] != 'candidate_predictor':
            continue
        name = field['name']
        entry = field['waves'][str(wave)]
        if entry['source_wave'] != wave or entry['source_time'] != 'starting_interview' or not entry['available_at_prediction_time']:
            raise CohortError(f'{name}: future-information exclusion failed.')
        if config['identifier'] in entry['source_columns']:
            raise CohortError('PERSONID cannot be a feature input.')
        values, reasons, details = [], [], []
        counts = Counter()
        for raw in frame[entry['source_columns']].to_dict(orient='records'):
            value, reason = transform_entry(entry, raw)
            missing = {}
            for component in entry['components']:
                _, component_reason = decode_component(component, raw[component['column']])
                if component_reason != 'observed':
                    missing[component['column']] = component_reason
                    counts[component_reason] += 1
            values.append(value)
            reasons.append(reason)
            details.append(json.dumps(missing, sort_keys=True) if missing else None)
        result[name] = pd.array(values, dtype='Float64')
        result[name + config['feature_reason_suffix']] = pd.array(reasons, dtype='string')
        result[name + config['component_reason_suffix']] = pd.array(details, dtype='string')
        component_counts[name] = dict(sorted(counts.items()))
    return result, component_counts
