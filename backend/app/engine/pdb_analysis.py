"""PDB parsing and structural feature extraction for mutations.

Computes simple structural proxies from PDB coordinates:
- Neighbor count within 8 Angstrom (local packing density)
- Solvent exposure proxy (inverse of neighbor count, normalized)
- Charge change from mutation
- Hydrophobicity change from mutation
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Optional

# Standard amino acid properties
AA_THREE_TO_ONE = {
    "ALA": "A", "ARG": "R", "ASN": "N", "ASP": "D", "CYS": "C",
    "GLU": "E", "GLN": "Q", "GLY": "G", "HIS": "H", "ILE": "I",
    "LEU": "L", "LYS": "K", "MET": "M", "PHE": "F", "PRO": "P",
    "SER": "S", "THR": "T", "TRP": "W", "TYR": "Y", "VAL": "V",
}

HYDROPHOBICITY = {
    "ALA": 1.8, "ARG": -4.5, "ASN": -3.5, "ASP": -3.5, "CYS": 2.5,
    "GLU": -3.5, "GLN": -3.5, "GLY": -0.4, "HIS": -3.2, "ILE": 4.5,
    "LEU": 3.8, "LYS": -3.9, "MET": 1.9, "PHE": 2.8, "PRO": -1.6,
    "SER": -0.8, "THR": -0.7, "TRP": -0.9, "TYR": -1.3, "VAL": 4.2,
}

CHARGE = {
    "ALA": 0, "ARG": 1, "ASN": 0, "ASP": -1, "CYS": 0,
    "GLU": -1, "GLN": 0, "GLY": 0, "HIS": 0.5, "ILE": 0,
    "LEU": 0, "LYS": 1, "MET": 0, "PHE": 0, "PRO": 0,
    "SER": 0, "THR": 0, "TRP": 0, "TYR": 0, "VAL": 0,
}

MOLECULAR_WEIGHT = {
    "ALA": 89, "ARG": 174, "ASN": 132, "ASP": 133, "CYS": 121,
    "GLU": 147, "GLN": 146, "GLY": 75, "HIS": 155, "ILE": 131,
    "LEU": 131, "LYS": 146, "MET": 149, "PHE": 165, "PRO": 115,
    "SER": 105, "THR": 119, "TRP": 204, "TYR": 181, "VAL": 117,
}


@dataclass
class Atom:
    serial: int
    name: str
    res_name: str
    chain: str
    res_seq: int
    x: float
    y: float
    z: float
    b_factor: float = 0.0


@dataclass
class Residue:
    res_seq: int
    res_name: str
    chain: str
    atoms: list[Atom] = field(default_factory=list)

    @property
    def ca_atom(self) -> Optional[Atom]:
        for a in self.atoms:
            if a.name.strip() == "CA":
                return a
        return self.atoms[0] if self.atoms else None


@dataclass
class MutationFeatures:
    residue_number: int
    wildtype: str
    mutant: str
    neighbor_count: int = 0
    solvent_exposure: float = 0.0
    charge_change: float = 0.0
    hydrophobicity_change: float = 0.0
    size_change: float = 0.0
    b_factor_avg: float = 0.0
    burial_score: float = 0.0

    def to_dict(self) -> dict:
        return {
            "residue_number": self.residue_number,
            "wildtype": self.wildtype,
            "mutant": self.mutant,
            "neighbor_count": self.neighbor_count,
            "solvent_exposure": round(self.solvent_exposure, 3),
            "charge_change": round(self.charge_change, 2),
            "hydrophobicity_change": round(self.hydrophobicity_change, 2),
            "size_change": round(self.size_change, 2),
            "b_factor_avg": round(self.b_factor_avg, 2),
            "burial_score": round(self.burial_score, 3),
        }


def parse_pdb(pdb_text: str) -> list[Residue]:
    """Parse PDB text into a list of Residue objects."""
    residues: dict[tuple[str, int], Residue] = {}
    for line in pdb_text.splitlines():
        if not (line.startswith("ATOM") or line.startswith("HETATM")):
            continue
        try:
            serial = int(line[6:11].strip())
            name = line[12:16].strip()
            res_name = line[17:20].strip()
            chain = line[21:22].strip() or "A"
            res_seq = int(line[22:26].strip())
            x = float(line[30:38].strip())
            y = float(line[38:46].strip())
            z = float(line[46:54].strip())
            b_factor = 0.0
            try:
                b_factor = float(line[60:66].strip())
            except (ValueError, IndexError):
                pass
            atom = Atom(serial, name, res_name, chain, res_seq, x, y, z, b_factor)
            key = (chain, res_seq)
            if key not in residues:
                residues[key] = Residue(res_seq, res_name, chain)
            residues[key].atoms.append(atom)
        except (ValueError, IndexError):
            continue
    return list(residues.values())


def _distance(a1: Atom, a2: Atom) -> float:
    return math.sqrt((a1.x - a2.x) ** 2 + (a1.y - a2.y) ** 2 + (a1.z - a2.z) ** 2)


def compute_neighbor_count(residues: list[Residue], target_seq: int, cutoff: float = 8.0) -> int:
    """Count CA atoms within cutoff angstroms of target residue CA."""
    target = None
    for r in residues:
        if r.res_seq == target_seq:
            target = r
            break
    if target is None or target.ca_atom is None:
        return 0
    count = 0
    for r in residues:
        if r.res_seq == target_seq:
            continue
        if r.ca_atom is None:
            continue
        if _distance(target.ca_atom, r.ca_atom) <= cutoff:
            count += 1
    return count


def compute_solvent_exposure(neighbor_count: int, max_neighbors: int = 15) -> float:
    """Approximate solvent exposure: 1.0 = fully exposed, 0.0 = fully buried."""
    return max(0.0, 1.0 - (neighbor_count / max_neighbors))


def extract_mutation_features(
    pdb_text: str,
    residue_number: int,
    wildtype: str,
    mutant: str,
) -> MutationFeatures:
    """Extract structural proxy features for a single mutation."""
    wt = wildtype.upper().strip()
    mt = mutant.upper().strip()
    residues = parse_pdb(pdb_text)

    neighbors = compute_neighbor_count(residues, residue_number)
    exposure = compute_solvent_exposure(neighbors)
    charge_change = CHARGE.get(mt, 0) - CHARGE.get(wt, 0)
    hydro_change = HYDROPHOBICITY.get(mt, 0) - HYDROPHOBICITY.get(wt, 0)
    size_change = MOLECULAR_WEIGHT.get(mt, 100) - MOLECULAR_WEIGHT.get(wt, 100)

    b_factor_avg = 0.0
    for r in residues:
        if r.res_seq == residue_number:
            bfacs = [a.b_factor for a in r.atoms]
            b_factor_avg = sum(bfacs) / len(bfacs) if bfacs else 0.0
            break

    burial = 1.0 - exposure

    return MutationFeatures(
        residue_number=residue_number,
        wildtype=wt,
        mutant=mt,
        neighbor_count=neighbors,
        solvent_exposure=exposure,
        charge_change=charge_change,
        hydrophobicity_change=hydro_change,
        size_change=size_change,
        b_factor_avg=b_factor_avg,
        burial_score=burial,
    )


def annotate_pdb(pdb_text: str, mutation_residues: list[int]) -> str:
    """Return PDB text with mutation residues marked in B-factor column."""
    lines = []
    mut_set = set(mutation_residues)
    for line in pdb_text.splitlines():
        if line.startswith("ATOM") or line.startswith("HETATM"):
            try:
                res_seq = int(line[22:26].strip())
                if res_seq in mut_set:
                    line = line[:60] + " 99.99" + line[66:]
            except (ValueError, IndexError):
                pass
        lines.append(line)
    remark = f"REMARK 999 MUTATION RESIDUES: {','.join(str(r) for r in mutation_residues)}"
    return remark + "\n" + "\n".join(lines)
