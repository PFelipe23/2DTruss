import csv

import pytest

from poe_truss.cli import compare_ftool
from poe_truss.export import as_csv
from verification.ftool_benchmarks import BENCHMARKS, EVIDENCE, comparison_rows


@pytest.mark.parametrize('benchmark', BENCHMARKS)
def test_archived_ftool_comparison_matches_the_neutral_file(benchmark, tmp_path):
    directory = EVIDENCE / benchmark
    comparison = directory / 'FTool_CONFRONTO_COMPLETO.csv'
    rows = comparison_rows(benchmark, directory / f'{benchmark}.pos')
    with comparison.open(encoding='utf-8-sig', newline='') as source:
        archived = list(csv.DictReader(source, delimiter=';'))
    csv_text = as_csv(rows)
    regenerated = list(csv.DictReader(csv_text.lstrip('\ufeff').splitlines(), delimiter=';'))
    assert len(regenerated) == len(archived)
    for current, recorded in zip(regenerated, archived):
        fields = recorded.keys() - {'valor_POE'}
        assert {field: current[field] for field in fields} == {field: recorded[field] for field in fields}
    fresh_comparison = tmp_path / 'confronto.csv'
    fresh_comparison.write_text(csv_text, encoding='utf-8', newline='')
    failures = [row for row in compare_ftool(fresh_comparison) if not row['aprovado']]
    assert failures == []


def test_asymmetric_suction_exercises_horizontal_reaction():
    rows = comparison_rows('B02', EVIDENCE / 'B02/B02.pos')
    reaction = next(row for row in rows if (row['tipo'], row['identificador'], row['componente'])
                    == ('reacao', 'B00', 'RX'))
    assert reaction['valor_FTOOL_PREENCHER'] == pytest.approx(1.8)
