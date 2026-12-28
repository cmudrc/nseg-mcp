"""A file that carries a reference sweep gives the mission its polar fit,
not the single point of whatever SU2 run came last."""

import xml.etree.ElementTree as ET

from nseg_mcp import cpacs_adapter as a

BASE = """<?xml version="1.0"?>
<cpacs><header><name>t</name><version>1</version><cpacsVersion>3.2</cpacsVersion></header>
<vehicles><aircraft><model uID="m"><name>test</name><reference><area>122.4</area><length>4.2</length></reference>
<analysisResults>
<aero><solver>su2_cfd</solver><mach>0.78</mach><aoaDeg>2.0</aoaDeg>
<coefficients><CL>0.0742</CL><CD>0.0213</CD><CD0>0.0211</CD0></coefficients></aero>
{sweep}
</analysisResults></model></aircraft></vehicles></cpacs>"""

SWEEP = """<aeroSweep><sweep uID="ref_chord40"><label>reference</label><mach>0.78</mach><meshCells>1043902</meshCells>
<meshRule>40 cells across the reference chord</meshRule><points/>
<fit><polar><CD0>0.0180</CD0><k>0.0412</k><rSquared>0.99</rSquared><nPoints>6</nPoints>
<method>least squares CD = CD0 + k CL^2 over 6 runs with aoa &lt;= 8 deg</method></polar></fit></sweep>
<sweep uID="coarse_chord20"><label>coarse</label><mach>0.78</mach><meshCells>342747</meshCells><points/>
<fit><polar><CD0>0.0150</CD0><k>0.0500</k><rSquared>0.98</rSquared><nPoints>5</nPoints><method>m</method></polar></fit></sweep>
</aeroSweep>"""


def test_reference_sweep_outranks_the_last_run():
    got = a.read_from_cpacs(BASE.format(sweep=SWEEP))
    assert got["cd0"] == 0.0180 and got["k"] == 0.0412
    assert got["aero_mach"] == 0.78
    assert got["polar_source"].startswith("analysisResults/aeroSweep/ref_chord40")
    assert "1043902 cells" in got["polar_source"]


def test_without_a_sweep_the_single_point_split_is_used_and_named():
    got = a.read_from_cpacs(BASE.format(sweep=""))
    assert got["cd0"] == 0.0211
    assert got["k"] == round((0.0213 - 0.0211) / (0.0742**2), 6)
    assert got["polar_source"].startswith("analysisResults/aero")


def test_polar_source_is_written_into_the_mission_result():
    results = {
        "success": True,
        "totalFuelBurnedKg": 1.0,
        "weight_source": "x",
        "polar_source": "analysisResults/aeroSweep/ref_chord40: fit",
    }
    xml = a.write_to_cpacs(BASE.format(sweep=SWEEP), results)
    root = ET.fromstring(xml)
    assert root.findtext(".//analysisResults/mission/polarSource").startswith("analysisResults/aeroSweep/ref_chord40")
