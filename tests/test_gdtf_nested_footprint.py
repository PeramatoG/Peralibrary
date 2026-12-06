import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from test_gdtf_footprint import calculate, channel, ref, codes
from test_embedded import gdtf, zipped
from tools.validation.gdtf_footprint import mapping_offset, Work

class NestedFootprintTests(unittest.TestCase):
    def test_composed_offsets_and_breaks(self):
        geo = ('<Geometry Name="Body">'+ref("Outer","Module",'<Break DMXBreak="7" DMXOffset="20"/>')+
               '</Geometry><Geometry Name="Module">'+ref("Inner","Pixel",'<Break DMXBreak="3" DMXOffset="5"/>')+
               '</Geometry><Beam Name="Pixel"/>')
        r = calculate(geo,channel("Pixel","1,3","Overwrite"))
        self.assertTrue(r.complete)
        self.assertEqual(r.addresses,{7:{24,26}})

    def test_nested_multiple_source_breaks(self):
        geo = ('<Geometry Name="Body">'+ref("Outer","Module",'<Break DMXBreak="8" DMXOffset="10"/><Break DMXBreak="9" DMXOffset="100"/>')+
               '</Geometry><Geometry Name="Module">'+ref("Inner","Pixel",'<Break DMXBreak="4" DMXOffset="5"/>')+
               '</Geometry><Beam Name="Pixel"/>')
        r = calculate(geo,channel("Pixel","2","Overwrite")+channel("Module","3","2"))
        self.assertTrue(r.complete)
        self.assertEqual(r.addresses,{8:{12},9:{105}})

    def test_repeated_nested_instances(self):
        geo = ('<Geometry Name="Body">'+ref("A","Module",'<Break DMXOffset="1"/>')+
               ref("B","Module",'<Break DMXOffset="10"/>')+
               '</Geometry><Geometry Name="Module">'+ref("P","Pixel",'<Break DMXOffset="2"/>')+
               '</Geometry><Beam Name="Pixel"/>')
        r = calculate(geo,channel("Pixel","1,2","Overwrite"))
        self.assertTrue(r.complete)
        self.assertEqual(r.addresses,{1:{2,3,11,12}})

    def test_reference_node_numeric_and_overwrite(self):
        geo = '<Geometry Name="Body">'+ref("P","Pixel",'<Break DMXBreak="2" DMXOffset="5"/>')+'</Geometry><Beam Name="Pixel"/>'
        r = calculate(geo,channel("P","2","1")+channel("P","3","Overwrite")+channel("Pixel","1","Overwrite"))
        self.assertTrue(r.complete)
        self.assertEqual(r.addresses,{1:{2},2:{5,7}})

    def test_reference_node_local_inside_nested_definition(self):
        geo = ('<Geometry Name="Body">'+ref("A","Module",'<Break DMXBreak="3" DMXOffset="100"/>')+
               '</Geometry><Geometry Name="Module">'+ref("P")+'</Geometry><Beam Name="Pixel"/>')
        r = calculate(geo,channel("P","2"))
        self.assertTrue(r.complete)
        self.assertEqual(r.addresses,{3:{101}})

    def test_cycle_and_missing_inner_mapping(self):
        cycle = '<Geometry Name="Body">'+ref("P","Body")+'</Geometry>'
        self.assertFalse(calculate(cycle,channel("Body")).complete)
        geo = ('<Geometry Name="Body">'+ref("A","Module")+'</Geometry><Geometry Name="Module">'+
               ref("P","Pixel","")+'</Geometry><Beam Name="Pixel"/>')
        r = calculate(geo,channel("Pixel","1","Overwrite"))
        self.assertFalse(r.complete)
        self.assertEqual(r.addresses,{})

    def test_distinct_definitions_same_name(self):
        geo = ('<Geometry Name="Body"><Beam Name="Shared"/>'+ref("P","Pixel")+
               '</Geometry><Geometry Name="Pixel"><Beam Name="Shared"/></Geometry>')
        r = calculate(geo,channel("Shared"))
        self.assertFalse(r.complete)
        self.assertIn("GDTF_FOOTPRINT_UNRESOLVED",codes(r))

    def test_mapping_address(self):
        self.assertEqual(mapping_offset("2.1"),513)
        self.assertEqual(mapping_offset("3.512"),1536)
        for value in ("0","0.1","1.513","1.0"):
            with self.assertRaises(ValueError):
                mapping_offset(value)

    def test_composed_overflow(self):
        geo = ('<Geometry Name="Body">'+ref("P","Pixel",'<Break DMXOffset="2147483647"/>')+
               '</Geometry><Beam Name="Pixel"/>')
        r = calculate(geo,channel("Pixel","2","Overwrite"))
        self.assertFalse(r.complete)
        self.assertEqual(r.addresses,{})

    def test_work_budget(self):
        geo = '<Geometry Name="Body">'+ref("P")+'</Geometry><Beam Name="Pixel"/>'
        self.assertFalse(calculate(geo,channel("Pixel","1,2"),work=Work(5)).complete)

    def test_cli_json_report(self):
        xml = gdtf().replace('<DMXChannels/>','<DMXChannels><DMXChannel Geometry="Base" Offset="1,3"/></DMXChannels>')
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)/"fixture.gdtf"
            path.write_bytes(zipped("description.xml",xml))
            before = path.read_bytes()
            r = subprocess.run([sys.executable,"-m","tools.validation","--json","footprint",str(path)],
                               capture_output=True,text=True)
            self.assertEqual(r.returncode,0,r.stdout+r.stderr)
            report = json.loads(r.stdout)
            self.assertTrue(report["footprint_complete"])
            self.assertEqual(report["footprints"][0]["breaks"],[
                {"break":1,"footprint":3,"occupied_bytes":2,"unoccupied_bytes":1}])
            self.assertEqual(path.read_bytes(),before)
            path.write_bytes(b"bad")
            r = subprocess.run([sys.executable,"-m","tools.validation","--json","footprint",str(path)],
                               capture_output=True,text=True)
            self.assertEqual(r.returncode,1)
            self.assertFalse(json.loads(r.stdout)["footprint_complete"])

if __name__ == "__main__":
    unittest.main()
