import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
SCRIPTS = RAIZ / "skill" / "copiloto-de-vagas" / "scripts"
EXEMPLOS = Path(__file__).resolve().parent / "exemplos"

sys.path.insert(0, str(SCRIPTS))
