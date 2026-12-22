"""Reusable V16 SimaticML LAD XML builder components (not a general LAD compiler).

Extracted from verified V16 projects (two-motor, tank-pump, traffic-light) using
only the Python standard library. Produces Document (Engineering version="V16"),
Interface/v4 Sections, FlgNet/v4 LAD networks (single Powerrail, zh-CN default
Culture, TON with mandatory ET wiring, CTU, Contact/Coil/O-junction, Call), and
external instance DB source text. Always validate generated XML with
scripts/validate_lad.py and verify via ImportBlock + CompileAndDiagnosePlc.
"""
from itertools import count
from pathlib import Path
from xml.etree import ElementTree as ET

INTERFACE = "http://www.siemens.com/automation/Openness/SW/Interface/v4"
FLGNET = "http://www.siemens.com/automation/Openness/SW/NetworkSource/FlgNet/v4"
DEFAULT_CULTURE = "zh-CN"
SYSTEM_TYPE_VERSIONS = {
    "TON_TIME": "1.0",
    "TOF_TIME": "1.0",
    "TP_TIME": "1.0",
    "CTU_INT": "1.0",
    "CTD_INT": "1.0",
}


def add(parent, name, value=None, **attributes):
    """Append an XML subelement with optional text and attributes."""
    child = ET.SubElement(parent, name, attributes)
    child.text = value
    return child


class Network:
    """Builder for one V16 LAD SW.Blocks.CompileUnit network."""

    def __init__(self, objects, title, culture=DEFAULT_CULTURE):
        ids = objects.ids
        unit = add(objects.element, "SW.Blocks.CompileUnit", ID=next(ids), CompositionName="CompileUnits")
        attrs = add(unit, "AttributeList")
        source = add(attrs, "NetworkSource")
        graph = add(source, "FlgNet", xmlns=FLGNET)
        self.parts = add(graph, "Parts")
        self.wires = add(graph, "Wires")
        self.ids = (str(number) for number in count(21))
        self.rail = None
        add(attrs, "ProgrammingLanguage", "LAD")
        unit_objects = add(unit, "ObjectList")
        label = add(unit_objects, "MultilingualText", ID=next(ids), CompositionName="Title")
        label_objects = add(label, "ObjectList")
        item = add(label_objects, "MultilingualTextItem", ID=next(ids), CompositionName="Items")
        item_attrs = add(item, "AttributeList")
        add(item_attrs, "Culture", culture)
        add(item_attrs, "Text", title)

    def wire(self, *pins):
        """Connect pins on a single Wire; 'rail' reuses the network's single Powerrail."""
        if pins[0] == "rail":
            if self.rail is None:
                self.rail = add(self.wires, "Wire", UId=next(self.ids))
                add(self.rail, "Powerrail")
            wire, pins = self.rail, pins[1:]
        else:
            wire = add(self.wires, "Wire", UId=next(self.ids))
        for pin in pins:
            if pin is None:
                add(wire, "OpenCon", UId=next(self.ids))
            elif isinstance(pin, tuple):
                add(wire, "NameCon", UId=pin[0], Name=pin[1])
            else:
                add(wire, "IdentCon", UId=pin)

    def symbol(self, name, scope="LocalVariable"):
        """Declare an Access Symbol (supports dotted component paths)."""
        uid = next(self.ids)
        symbol = add(add(self.parts, "Access", Scope=scope, UId=uid), "Symbol")
        for component in name.split("."):
            add(symbol, "Component", Name=component)
        return uid

    def literal(self, value, datatype=None):
        """Declare a TypedConstant (when datatype is None) or LiteralConstant Access."""
        uid = next(self.ids)
        kind = "TypedConstant" if datatype is None else "LiteralConstant"
        item = add(add(self.parts, "Access", Scope=kind, UId=uid), "Constant")
        if datatype is not None:
            add(item, "ConstantType", datatype)
        add(item, "ConstantValue", value)
        return uid

    def part(self, name, instance=None, template=None, negate=False):
        """Declare a LAD Part (Contact, Coil, O, TON, CTU, etc.)."""
        uid = next(self.ids)
        attributes = {"Name": name, "UId": uid}
        if instance:
            attributes["Version"] = "1.0"
        part = add(self.parts, "Part", **attributes)
        if instance:
            data = add(part, "Instance", Scope="LocalVariable", UId=next(self.ids))
            add(data, "Component", Name=instance)
        if template:
            key, datatype, value = template
            add(part, "TemplateValue", value, Name=key, Type=datatype)
        if negate:
            add(part, "Negated", Name="operand")
        return uid

    def contacts(self, names):
        """Build series contacts for a branch; prefix '!' creates a negated contact."""
        pins = []
        for name in names:
            negate = name.startswith("!")
            signal = self.symbol(name.removeprefix("!"))
            contact = self.part("Contact", negate=negate)
            self.wire(signal, (contact, "operand"))
            if pins:
                self.wire(pins[-1], (contact, "in"))
            pins.extend([(contact, "in"), (contact, "out")])
        return pins[0], pins[-1]

    def branches(self, branches, target):
        """Wire one or more parallel contact branches from Powerrail to a target pin."""
        legs = [self.contacts(branch) for branch in branches]
        self.wire("rail", *(first for first, _ in legs))
        if len(legs) == 1:
            self.wire(legs[0][1], target)
            return
        junction = self.part("O", template=("Card", "Cardinality", str(len(legs))))
        for index, (_, last) in enumerate(legs, 1):
            self.wire(last, (junction, f"in{index}"))
        self.wire((junction, "out"), target)

    def rung(self, target, *branches):
        """Drive a Coil operand from one or more parallel contact branches."""
        coil = self.part("Coil")
        self.branches(branches, (coil, "in"))
        self.wire(self.symbol(target), (coil, "operand"))

    def ton(self, instance, pt, in_branches, q_coil, et=None):
        """Build a TON timer network; always wires ET (to et symbol or OpenCon)."""
        ton_uid = self.part("TON", instance=instance, template=("time_type", "Type", "Time"))
        self.branches(in_branches, (ton_uid, "IN"))
        self.wire(self.literal(pt), (ton_uid, "PT"))
        done = self.part("Coil")
        self.wire((ton_uid, "Q"), (done, "in"))
        self.wire(self.symbol(q_coil), (done, "operand"))
        self.wire((ton_uid, "ET"), self.symbol(et) if et else None)
        return ton_uid

    def ctu(self, instance, pv, cu_branches, r_branches, q_coil, cv=None, value_type="Int"):
        """Build a CTU counter network; wires CV to cv symbol or OpenCon."""
        ctu_uid = self.part("CTU", instance=instance, template=("value_type", "Type", value_type))
        self.branches(cu_branches, (ctu_uid, "CU"))
        self.branches(r_branches, (ctu_uid, "R"))
        self.wire(self.literal(str(pv), value_type), (ctu_uid, "PV"))
        done = self.part("Coil")
        self.wire((ctu_uid, "Q"), (done, "in"))
        self.wire(self.symbol(q_coil), (done, "operand"))
        self.wire((ctu_uid, "CV"), self.symbol(cv) if cv else None)
        return ctu_uid

    def call(self, name, kind, instance=None, inputs=(), outputs=()):
        """Build an OB/FB/FC Call block tied unconditionally to the Powerrail."""
        uid = next(self.ids)
        info = add(add(self.parts, "Call", UId=uid), "CallInfo", Name=name, BlockType=kind)
        if instance:
            inst = add(info, "Instance", Scope="GlobalVariable", UId=next(self.ids))
            add(inst, "Component", Name=instance)
        for section, parameters in (("Input", inputs), ("Output", outputs)):
            for parameter, datatype, binding in parameters:
                add(info, "Parameter", Name=parameter, Section=section, Type=datatype)
                access = self.symbol(binding, "GlobalVariable") if binding else None
                self.wire((uid, parameter), access)
        self.wire("rail", (uid, "en"))


class Block:
    """Builder for a V16 SimaticML OB/FB/FC LAD document."""

    def __init__(self, kind, name, number, interface, ob=False, culture=DEFAULT_CULTURE, auto_number=False):
        self.culture = culture
        self.root = ET.Element("Document")
        add(self.root, "Engineering", version="V16")
        block = add(self.root, f"SW.Blocks.{kind}", ID="0")
        attrs = add(block, "AttributeList")
        add(attrs, "AutoNumber", "true" if auto_number else "false")
        if ob:
            add(attrs, "SecondaryType", "ProgramCycle")
        sections = add(add(attrs, "Interface"), "Sections", xmlns=INTERFACE)
        section_items = interface.items() if isinstance(interface, dict) else interface
        for name_of_section, members in section_items:
            section = add(sections, "Section", Name=name_of_section)
            for key, datatype in members:
                attributes = {"Name": key, "Datatype": datatype}
                if datatype in SYSTEM_TYPE_VERSIONS:
                    attributes["Version"] = SYSTEM_TYPE_VERSIONS[datatype]
                add(section, "Member", **attributes)
        add(attrs, "MemoryLayout", "Optimized")
        add(attrs, "Name", name)
        add(attrs, "Number", str(number))
        add(attrs, "ProgrammingLanguage", "LAD")
        self.element = add(block, "ObjectList")
        self.ids = (f"{number:X}" for number in count(1))

    def network(self, title, culture=None):
        """Append a new LAD network to this block."""
        return Network(self, title, culture=culture or self.culture)

    def rising_edge(self, signal, previous, pulse, edge_title=None, track_title=None):
        """Emit standard 2-network rising-edge detection and previous-scan state tracking."""
        self.network(edge_title or f"Detect rising edge of {signal}").rung(pulse, (signal, f"!{previous}"))
        self.network(track_title or f"Track previous state of {signal}").rung(previous, (signal,))

    def save(self, path):
        """Indent and write the SimaticML document as UTF-8 XML."""
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        ET.indent(self.root)
        ET.ElementTree(self.root).write(target, encoding="utf-8", xml_declaration=True)


def instance_db_source(db_name, fb_name, *, optimized=True, retain=False):
    """Return V16 external .db source text for a standard FB instance DB."""
    opt = "TRUE" if optimized else "FALSE"
    ret_line = "RETAIN" if retain else "NON_RETAIN"
    return "\n".join([
        f'DATA_BLOCK "{db_name}"',
        f"{{ S7_Optimized_Access := '{opt}' }}",
        "VERSION : 0.1",
        ret_line,
        f'"{fb_name}"',
        "BEGIN",
        "END_DATA_BLOCK",
        "",
    ])
