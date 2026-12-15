"""Dossier validation, workflow planning, evidence and reports for IVES."""
from dataclasses import dataclass, asdict
from hashlib import sha256
from pathlib import Path
from typing import Mapping
import json
import math
import re
import subprocess
import sys

class CaseError(ValueError):
    pass

class UnavailableAdapter(CaseError):
    pass

@dataclass(frozen=True)
class Quantity:
    value: float
    unit: str
    source: str
    def validate(self, unit):
        if isinstance(self.value, bool) or not isinstance(self.value, (int, float)) or not math.isfinite(self.value):
            raise CaseError('quantity must be finite')
        if self.unit != unit or not self.source.strip():
            raise CaseError(f'expected unit {unit} and a source')

@dataclass(frozen=True)
class Dossier:
    component_id: str
    geometry_sha256: str
    material: str
    young: Quantity
    poisson: Quantity
    load: Quantity
    boundary_conditions: str
    goal: str
    def validate(self):
        if not all(isinstance(x, str) and x.strip() for x in (self.component_id, self.material, self.boundary_conditions, self.goal)):
            raise CaseError('component, material, boundary conditions and goal are required')
        if len(self.geometry_sha256) != 64 or any(c not in '0123456789abcdef' for c in self.geometry_sha256):
            raise CaseError('geometry identity must be lowercase SHA-256')
        self.young.validate('MPa'); self.poisson.validate('1'); self.load.validate('N')
        if not 100 <= self.young.value <= 200000 or not 0 <= self.poisson.value < .49 or not .1 <= self.load.value <= 1000:
            raise CaseError('inputs outside legacy solver range')
    def identity(self):
        self.validate()
        return sha256(json.dumps(asdict(self), sort_keys=True, separators=(',', ':')).encode()).hexdigest()

@dataclass(frozen=True)
class Adapter:
    name: str
    status: str
    description: str

REGISTRY = {name: Adapter(name, 'unavailable', 'Not integrated or verified') for name in
            ('Code_Aster', 'FreeCAD', 'OpenFOAM', 'MBDyn', 'OpenRadioss', 'OpenTURNS', 'ParaView', 'NVIDIA NIM')}
REGISTRY.update({
    'gmsh': Adapter('gmsh', 'legacy', 'Gmsh/OpenCASCADE CAD and meshing script'),
    'scipy_fem3d': Adapter('scipy_fem3d', 'legacy', 'Linear tetrahedral demo'),
    'scipy_fem2d_monte_carlo': Adapter('scipy_fem2d_monte_carlo', 'legacy', 'Standalone V7 demo'),
})

def plan(dossier: Dossier, requested: list[str], dependencies: Mapping[str, list[str]]):
    dossier.validate()
    if len(set(requested)) != len(requested):
        raise CaseError('duplicate steps')
    for step in requested:
        if step not in REGISTRY or REGISTRY[step].status == 'unavailable':
            raise UnavailableAdapter(step)
        for dep in dependencies.get(step, []):
            if dep not in requested or requested.index(dep) >= requested.index(step):
                raise CaseError(f'missing or out-of-order dependency: {dep}')
    return {'case_id': dossier.identity(), 'steps': requested, 'dependencies': dict(dependencies), 'status': 'planned'}

def verify_evidence(dossier: Dossier, evidence: dict):
    if evidence.get('case_id') != dossier.identity():
        raise CaseError('stale or mismatched evidence')
    if evidence.get('execution_status') != 'completed':
        raise CaseError('execution did not complete')
    if not evidence.get('solver_version') or not isinstance(evidence.get('result_sha256'), str) or not re.fullmatch(r'[0-9a-f]{64}', evidence['result_sha256']):
        raise CaseError('missing solver version or result identity')
    return {'numerical_verification': 'not established', 'physical_validation': 'not established',
            'engineering_acceptance': 'not assessed'}

def run_command(command: list[str], cwd: Path):
    """Run explicit command, preserving a failed return code instead of manufacturing evidence."""
    result = subprocess.run(command, cwd=cwd, text=True, capture_output=True, check=False)
    return {'command': command, 'exit_code': result.returncode, 'stdout': result.stdout, 'stderr': result.stderr,
            'execution_status': 'completed' if result.returncode == 0 else 'failed'}

def report(dossier: Dossier, evidence: dict):
    return {'component_id': dossier.component_id, 'case_id': dossier.identity(),
            'evidence': evidence, 'assessment': verify_evidence(dossier, evidence),
            'limitations': 'Execution alone does not establish numerical verification, physical validation or design acceptance.'}

# Registry-owned execution order for the currently supported structural route.
ROUTES = {'static_linear_3d': ('gmsh', 'scipy_fem3d'), 'beam_2d_uncertainty': ('scipy_fem2d_monte_carlo',)}
DEPENDENCIES = {'gmsh': (), 'scipy_fem3d': ('gmsh',), 'scipy_fem2d_monte_carlo': ()}

def registered_route(goal):
    if goal not in ROUTES:
        raise UnavailableAdapter(f'unsupported goal: {goal}')
    ordered = ROUTES[goal]
    for index, name in enumerate(ordered):
        if name not in REGISTRY or REGISTRY[name].status == 'unavailable':
            raise UnavailableAdapter(name)
        if any(dep not in ordered[:index] for dep in DEPENDENCIES[name]):
            raise CaseError(f'unsatisfied adapter dependencies: {name}')
    return ordered
