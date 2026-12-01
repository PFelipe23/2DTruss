"""Converte a saída neutra dos três benchmarks FTool em tabelas para a CLI."""

import argparse
from math import fsum, hypot, isclose, isfinite
from pathlib import Path

from poe_truss.catalog import load_catalog
from poe_truss.cli import ROOT, load
from poe_truss.engine import run_project
from poe_truss.export import as_csv, ftool_comparison_full_rows, ftool_rows


EVIDENCE = ROOT / 'verification/ftool'
BENCHMARKS = {
    'A02': ('FTool_A02_trelica_triangular.json', 'F10'),
    'B01': ('cobertura_duas_aguas.json', 'S_GRAV'),
    'B02': ('FTool_B02_succao_assimetrica.json', 'W_UP_LEFT'),
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_pos(path):
    blocks = {}
    for line in path.read_text(encoding='ascii').splitlines():
        line = line.strip()
        if line.startswith('%'):
            require(line not in blocks, f'Bloco duplicado no POS: {line}')
            block = blocks[line] = []
        elif line:
            require(bool(blocks), 'Cabeçalho ausente no POS.')
            block.append(line.split())
    require('%END' in blocks and blocks.get('%HEADER.ANALYSIS.ALGORITHM') == [["'LINEAR'"]],
            'O POS precisa conter uma análise linear completa do FTool.')
    return blocks


def numbered(blocks, name, cast=float):
    count, *lines = blocks[name]
    rows = {int(line[0]): tuple(map(cast, line[1:])) for line in lines}
    require(len(rows) == len(lines) == int(count[0]), f'Tabela incompleta no POS: {name}')
    require(all(isfinite(value) for row in rows.values() for value in row),
            f'Valor não finito no POS: {name}')
    return rows


def end_forces(blocks, elements):
    require(blocks['%RESULT.CASE.STEP.ELEMENT.NODAL.SCALAR'] == [['1'], ["'SIGMA_XX", "'"]],
            'Exporte o POS com o diagrama de esforço normal ativo.')
    count, *lines = blocks['%RESULT.CASE.STEP.ELEMENT.NODAL.SCALAR.DATA']
    forces = {int(element[0]): (float(start[0]), float(end[0]))
              for element, start, end in zip(lines[::3], lines[1::3], lines[2::3])}
    require(len(lines) == 3 * int(count[0]) == 3 * len(elements) and forces.keys() == elements.keys(),
            'A tabela de esforço normal precisa conter as duas pontas de todas as barras.')
    return forces


def comparison_rows(benchmark, pos_path):
    project_name, state = BENCHMARKS[benchmark]
    project = load(ROOT / 'examples' / project_name)
    result = run_project(project, load_catalog(ROOT / 'catalogo_perfis.csv'))
    exported = ftool_rows(result, state)
    blocks = read_pos(pos_path)
    coordinates = numbered(blocks, '%NODE.COORD')
    by_point = {point: node for node, point in coordinates.items()}
    require(len(coordinates) == len(by_point) == len(exported['nodes']), 'Quantidade de nós divergente.')
    node_ids = {node['node']: by_point.get((node['x_m'], node['y_m'], 0)) for node in exported['nodes']}
    require(set(node_ids.values()) == coordinates.keys(), 'Coordenadas dos nós divergentes.')

    supports = numbered(blocks, '%NODE.SUPPORT', int)
    loads = numbered(blocks, '%LOAD.CASE.NODAL.FORCE')
    require({key for key in blocks if key.startswith('%LOAD.')} == {'%LOAD.CASE.NODAL.FORCE'}
            and loads.keys() <= coordinates.keys(), 'O POS deve conter somente as forças nodais do caso.')
    displacements = numbered(blocks, '%RESULT.CASE.STEP.NODAL.DISPLACEMENT')
    require(supports.keys() == displacements.keys() == coordinates.keys(),
            'Apoios ou deslocamentos ausentes no POS.')
    restraints = {support['node']: (support['ux'], support['uy']) for support in exported['supports']}
    values = {}
    joint_forces = {}
    for node in exported['nodes']:
        key = node['node']
        native = node_ids[key]
        require(supports[native] == (*restraints.get(key, (False, False)), 1, 1, 1, 1),
                f'Vínculos divergentes no nó {key}.')
        fx, fy, *other = loads.get(native, (0,) * 6)
        require(not any(other) and isclose(fx, node['fx_kN'], rel_tol=5e-6, abs_tol=1e-6)
                and isclose(fy, node['fy_kN'], rel_tol=5e-6, abs_tol=1e-6),
                f'Cargas divergentes no nó {key}.')
        joint_forces[native] = ([-fx], [-fy])
        ux, uy, *_ = displacements[native]
        values['deslocamento', key, 'UX'] = ux * 1000
        values['deslocamento', key, 'UY'] = uy * 1000

    elements = numbered(blocks, '%ELEMENT.BEAM', int)
    by_ends = {frozenset(beam[-2:]): number for number, beam in elements.items()}
    require(len(elements) == len(by_ends) == len(exported['members']), 'Quantidade de barras divergente.')
    materials = numbered(blocks, '%MATERIAL.ISOTROPIC')
    sections = numbered(blocks, '%SECTION.PROPERTY')
    releases = numbered(blocks, '%BEAM.END.LIBERATION', int)
    normal = end_forces(blocks, elements)
    for member in exported['members']:
        key = member['member']
        ends = frozenset((node_ids[member['node_i']], node_ids[member['node_j']]))
        require(ends in by_ends, f'Conectividade divergente na barra {key}.')
        number = by_ends[ends]
        material, section, _, release, start, end = elements[number]
        require(releases[release] == (1, 1, 1, 1, 1, 0) * 2,
                f'Liberação de rotação ausente na barra {key}.')
        require(isclose(materials[material][0] / 1000, project['material']['E_MPa'], rel_tol=5e-6)
                and isclose(sections[section][0] * 10000, member['area_cm2'], rel_tol=5e-6, abs_tol=1e-5),
                f'Área ou módulo E divergente na barra {key}.')
        start_force, end_force = normal[number]
        require(isfinite(start_force) and isfinite(end_force)
                and isclose(-start_force, end_force, rel_tol=5e-6, abs_tol=1e-6),
                f'Forças de extremidade incompatíveis com carregamento nodal na barra {key}.')
        values['barra', key, 'N'] = end_force
        x0, y0, _ = coordinates[start]
        x1, y1, _ = coordinates[end]
        dx, dy = x1 - x0, y1 - y0
        length = hypot(dx, dy)
        for native, force in ((start, start_force), (end, end_force)):
            joint_forces[native][0].append(force * dx / length)
            joint_forces[native][1].append(force * dy / length)

    for node, native in node_ids.items():
        restrained = restraints.get(node, (False, False))
        for component, fixed, terms in zip(('RX', 'RY'), restrained, joint_forces[native]):
            reaction = fsum(terms)
            require(fixed or abs(reaction) <= 0.01, f'Resíduo em grau livre no nó {node}, {component}.')
            if node in restraints:
                values['reacao', node, component] = reaction if fixed else 0.0

    rows = ftool_comparison_full_rows(result, state)
    for row in rows:
        key = row['tipo'], row['identificador'], row['componente']
        row['valor_FTOOL_PREENCHER'] = round(values[key], 9)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('benchmark', choices=BENCHMARKS)
    parser.add_argument('--pos', type=Path, help='POS recém-gerado ou POS arquivado, se omitido')
    parser.add_argument('--out', '-o', type=Path, required=True)
    args = parser.parse_args()
    path = args.pos or EVIDENCE / args.benchmark / f'{args.benchmark}.pos'
    try:
        rows = comparison_rows(args.benchmark, path)
    except (OSError, ValueError, KeyError, IndexError) as error:
        parser.error(f'Comparação pendente. {path}: {error}')
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(as_csv(rows), encoding='utf-8', newline='')


if __name__ == '__main__':
    main()
