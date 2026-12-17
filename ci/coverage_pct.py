"""Print total line coverage (%) from coverage.xml so the risk model uses REAL data."""
import sys
import xml.etree.ElementTree as ET

path = sys.argv[1] if len(sys.argv) > 1 else "coverage.xml"
print(round(float(ET.parse(path).getroot().get("line-rate")) * 100, 1))
