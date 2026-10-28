"""Copy canonical fixtures into the Swift test bundle's generated resources."""
import shutil
from pathlib import Path

root = Path(__file__).resolve().parents[1]
source = root / "contracts" / "fixtures"
target = root / "apps" / "ios" / "ParentingAssistantTests" / "Fixtures"
target.mkdir(parents=True, exist_ok=True)
for fixture in source.glob("*.json"):
    shutil.copyfile(fixture, target / fixture.name)
print("Prepared Swift contract resources from contracts/fixtures")
