# -*- coding: utf-8 -*-
# desc: Room Sets (Datum Edition) — 1:1 створення комплектів листів і видів на різних поверхах з авто-переносом анотацій (Copy/Paste Sheet Annotations)
__title__ = "Room\nSets"
__doc__ = "Datum Room Set Builder: створення ідентичних комплектів листів і видів на інших поверхах або за розкладкою з автоматичним переносом розмірів, тегів та підписів листів."

import clr
import os
import sys
import re
import json
import time
import math
import uuid
import datetime
import traceback
import codecs
import shutil

try:
    unicode
except NameError:
    unicode = str
try:
    basestring
except NameError:
    basestring = str

clr.AddReference("RevitAPI")
clr.AddReference("RevitAPIUI")
clr.AddReference("PresentationFramework")
clr.AddReference("PresentationCore")
clr.AddReference("WindowsBase")
clr.AddReference("System.Xaml")
clr.AddReference("System.Data")
clr.AddReference("System.Xml")
clr.AddReference("System.Xml.Linq")
clr.AddReference("System.Windows.Forms")
try:
    clr.AddReference("Microsoft.Win32.Registry")
except Exception:
    pass

from System.IO import StringReader
from System.Xml import XmlReader
from System.Windows.Markup import XamlReader
from System.Windows.Media import Brushes, BrushConverter, VisualTreeHelper, FontFamily
from System.Windows import (Thickness, TextTrimming, Visibility, MessageBox,
                            MessageBoxButton, MessageBoxResult, CornerRadius, FontWeights,
                            VerticalAlignment)
from System.Windows.Controls import (ListBoxItem, DockPanel, TextBlock, Dock, ScrollViewer,
                                     Border, Button, CheckBox, StackPanel, Orientation)

import os
import sys
import json
import uuid
import datetime
import traceback
import codecs
try:
    unicode
except NameError:
    unicode = str
try:
    basestring
except NameError:
    basestring = str


# Embedded annotation engine; no sibling files are required.
# -*- coding: utf-8 -*-
"""
Drawing Toolkit v9 — Revit API capability adapters / RevitPythonShell.

Capture a selection, optionally pick its base point, then paste into the active
2D view at native aligned coordinates or at a picked destination point.
Rebuild supported dimensions/tags against matching local or linked target hosts.
Family dimensions follow authored reference roles and the current outer body
faces/edges, including width/height and same-family type changes.
The Sheets tab duplicates a reviewed selection of project sheets in one Undo group.
The Package tab builds reviewed sheet sets from samples and existing target views.
The Naming tab renames placed views from sheet context and Title on Sheet, preserving displayed titles.
"""




import math

import clr
clr.AddReference("RevitAPI")
clr.AddReference("RevitAPIUI")
clr.AddReference("PresentationFramework")
clr.AddReference("PresentationCore")
clr.AddReference("WindowsBase")
clr.AddReference("System.Xaml")
clr.AddReference("System.Data")
clr.AddReference("System.Xml")
clr.AddReference("System.Xml.Linq")

from Autodesk.Revit.DB import (
    CopyPasteOptions,
    BuiltInParameter,
    BuiltInCategory,
    Curve,
    CurveElement,
    Dimension,
    DimensionStyleType,
    DimensionType,
    Edge,
    ElementId,
    ElementReferenceType,
    ElementTransformUtils,
    FailureProcessingResult,
    FailureSeverity,
    FilteredElementCollector,
    FamilyInstance,
    FamilyInstanceReferenceType,
    FamilySymbol,
    GeometryInstance,
    Grid,
    IFailuresPreprocessor,
    IndependentTag,
    LeaderEndCondition,
    Level,
    LinkElementId,
    LocationCurve,
    LocationPoint,
    Line,
    MultiReferenceAnnotation,
    Plane,
    PlanarFace,
    Options,
    Reference,
    ReferenceArray,
    RevitLinkInstance,
    SketchPlane,
    SubTransaction,
    Solid,
    SpatialElementTag,
    TextNote,
    Transaction,
    TransactionGroup,
    TransactionStatus,
    Transform,
    UV,
    View,
    ViewSheet,
    ViewSchedule,
    ViewDuplicateOption,
    Viewport,
    ScheduleSheetInstance,
    StorageType,
    NamingUtils,
    ViewType,
    XYZ,
)
from Autodesk.Revit.DB.Architecture import Room, RoomTag
from Autodesk.Revit.Exceptions import OperationCanceledException
from Autodesk.Revit.UI import ExternalEvent, ExternalEventRequest, IExternalEventHandler
from Autodesk.Revit.UI.Selection import ObjectType
from System import TimeSpan, Int32, Int64, String, Boolean, Guid
import System
import Autodesk.Revit.DB as DB
import Autodesk.Revit.DB.ExtensibleStorage
from System.IO import File, FileInfo
from System.Xml import XmlReader, XmlReaderSettings, DtdProcessing
from System.Xml.Linq import XDocument, XElement
from Microsoft.Win32 import OpenFileDialog, SaveFileDialog
from System.Data import DataTable
from System.Collections.Generic import List
from System.Windows import Clipboard, CornerRadius, Thickness, TextWrapping, TextTrimming, Visibility
from System.Windows.Controls import CheckBox, Dock, DockPanel, StackPanel, TextBlock, Orientation, DataGridEditingUnit, Canvas, DataGridLength
from System.Windows.Markup import XamlReader
from System.Windows.Interop import WindowInteropHelper
from System.Windows.Media import Color, SolidColorBrush, DoubleCollection
from System.Windows.Threading import DispatcherTimer
from System.Windows.Shapes import Rectangle

# ElementIdSetFilter is missing in older Revit API versions - fall back to a manual intersection
try:
    from Autodesk.Revit.DB import ElementIdSetFilter
except ImportError:
    ElementIdSetFilter = None


def ids_in_view(view_id, wanted):
    """ElementIds from `wanted` (List[ElementId]) that are present in the view."""
    col = FilteredElementCollector(doc, view_id)
    if ElementIdSetFilter is not None:
        return col.WherePasses(ElementIdSetFilter(wanted)).WhereElementIsNotElementType().ToElementIds()
    want = set(w.IntegerValue for w in wanted)
    return [i for i in col.WhereElementIsNotElementType().ToElementIds() if i.IntegerValue in want]

# UI application is supplied by the launcher.

MAX_RECENT_CLIPS = 5
MAX_SAVED_CLIPS = 12
DEFAULT_SKIP_DUPLICATES = True
DEFAULT_PASTE_COMPATIBLE_ONLY = True
MODEL_LIKE_WARN = set(["Walls", "Floors", "RVT Links", "Views", "Ceilings", "Roofs"])

CATEGORY_PALETTE = [
    "#E57373", "#64B5F6", "#81C784", "#FFB340", "#BA68C8",
    "#4DB6AC", "#F06292", "#A1887F", "#90A4AE", "#DCE775",
]

GROUP_DIMENSIONS = "Dimensions"
GROUP_TEXT_TAGS = "Text / Tags"
GROUP_DETAIL_LINES = "Detail Lines"
GROUP_DETAIL_COMPONENTS = "Detail Components"
GROUP_FILLED_REGIONS = "Filled Regions"
GROUP_OTHER_ANNOTATION = "Other Annotation"
GROUP_MODEL = "Model Elements"

DISPLAY_DETAIL = "Detail elements"


def category_color(name):
    idx = abs(hash(name)) % len(CATEGORY_PALETTE)
    return CATEGORY_PALETTE[idx]


def hex_brush(hexcol):
    r = int(hexcol[1:3], 16)
    g = int(hexcol[3:5], 16)
    b = int(hexcol[5:7], 16)
    return SolidColorBrush(Color.FromRgb(r, g, b))


def same_document(doc_a, doc_b):
    if doc_a is None or doc_b is None:
        return False
    try:
        return doc_a.Equals(doc_b)
    except Exception:
        return doc_a == doc_b


def doc_label(doc):
    if doc is None:
        return "(no document)"
    try:
        if doc.Title:
            return doc.Title
    except Exception:
        pass
    try:
        if doc.PathName:
            return doc.PathName
    except Exception:
        pass
    return "(untitled)"


def doc_path(doc):
    if doc is None:
        return None
    try:
        if doc.PathName:
            return doc.PathName
    except Exception:
        pass
    return None


def view_label(doc, view):
    if view is None:
        return doc_label(doc)
    return u"{} · {}".format(view.Name, doc_label(doc))


def element_category_name(element):
    try:
        if element.Category is not None and element.Category.Name:
            return element.Category.Name
    except Exception:
        pass
    return "(no category)"


def increment(counter, key, amount=1):
    counter[key] = counter.get(key, 0) + amount


def round_num(value, digits=6):
    return round(float(value), digits)


def point_key(point):
    return (
        round_num(point.X),
        round_num(point.Y),
        round_num(point.Z),
    )


def in_view_plane(vector, view):
    normal = view.ViewDirection.Normalize()
    return vector.Subtract(normal.Multiply(vector.DotProduct(normal)))


def validate_copy_view(view):
    supported = (ViewType.FloorPlan, ViewType.CeilingPlan, ViewType.EngineeringPlan,
                 ViewType.Section, ViewType.Elevation, ViewType.Detail, ViewType.DraftingView)
    if view is None or view.IsTemplate or view.ViewType not in supported:
        raise Exception("Open a plan, section, elevation, detail or drafting view.")


def curve_key(curve):
    p0 = point_key(curve.GetEndPoint(0))
    p1 = point_key(curve.GetEndPoint(1))
    if p0 <= p1:
        return (p0, p1)
    return (p1, p0)


def classify_group(element):
    return tk_classify(element)



def aggregate_display_groups(group_counts):
    detail_total = (
        group_counts.get(GROUP_DETAIL_LINES, 0) +
        group_counts.get(GROUP_DETAIL_COMPONENTS, 0) +
        group_counts.get(GROUP_FILLED_REGIONS, 0) +
        group_counts.get(GROUP_OTHER_ANNOTATION, 0)
    )
    lines = []
    if group_counts.get(GROUP_DIMENSIONS, 0):
        lines.append(u"{} {}".format(group_counts[GROUP_DIMENSIONS], GROUP_DIMENSIONS))
    if group_counts.get(GROUP_TEXT_TAGS, 0):
        lines.append(u"{} {}".format(group_counts[GROUP_TEXT_TAGS], GROUP_TEXT_TAGS))
    if detail_total:
        lines.append(u"{} {}".format(detail_total, DISPLAY_DETAIL))
    if group_counts.get(GROUP_MODEL, 0):
        lines.append(u"{} {}".format(group_counts[GROUP_MODEL], GROUP_MODEL))
    return lines


def sorted_category_items(category_counts):
    return sorted(category_counts.items(), key=lambda item: (-item[1], item[0].lower()))


def selected_category_summary(category_counts, selected_categories):
    total_categories = len(category_counts)
    selected = [name for name in category_counts.keys() if name in selected_categories]
    selected_count = len(selected)
    selected_elements = sum(category_counts.get(name, 0) for name in selected)
    total_elements = sum(category_counts.values())
    preview = u", ".join(selected[:3])
    if selected_count > 3:
        preview += u", ..."
    summary = u"{} / {} categories · {} / {} elements".format(
        selected_count,
        total_categories,
        selected_elements,
        total_elements,
    )
    if preview:
        return summary + u"\n" + preview
    return summary


def safe_location_point(element):
    try:
        location = element.Location
    except Exception:
        return None
    if isinstance(location, LocationPoint):
        return location.Point
    return None


def element_reference_point(element, view):
    try:
        location = element.Location
    except Exception:
        location = None

    if isinstance(location, LocationPoint):
        return location.Point
    if isinstance(location, LocationCurve):
        try:
            return location.Curve.Evaluate(0.5, True)
        except Exception:
            pass
    try:
        bbox = element.get_BoundingBox(view)
        if bbox is not None:
            return (bbox.Min + bbox.Max) / 2.0
    except Exception:
        pass
    return None


def element_type_id_value(element):
    try:
        type_id = element.GetTypeId()
        if type_id is not None:
            return id_value(type_id)
    except Exception:
        pass
    return -1


def text_note_point_key(element, view):
    try:
        return point_key(element.Coord)
    except Exception:
        pass
    try:
        bbox = element.get_BoundingBox(view)
        if bbox is not None:
            return point_key((bbox.Min + bbox.Max) / 2.0)
    except Exception:
        pass
    return None


def element_fingerprint(element, view):
    # Be conservative: a family's insertion point alone does not identify its
    # parameters, and an arc's endpoints do not identify its shape.
    if element is None:
        return None
    if annotation_kind(element) is not None:
        return annotation_key(element, view)
    category_name = element_category_name(element)
    type_id = element_type_id_value(element)
    class_name = element.GetType().Name
    if isinstance(element, TextNote):
        try:
            if list(element.GetLeaders()):
                return None
            formatted = element.GetFormattedText()
            formatting = tuple(str(getattr(formatted, name)()) for name in (
                "GetBoldStatus", "GetItalicStatus", "GetUnderlineStatus",
                "GetAllCapsStatus", "GetSuperscriptStatus", "GetSubscriptStatus"))
            # Mixed formatting needs a per-character comparison; retain these notes.
            if any(value not in ("All", "None") for value in formatting):
                return None
            return ("TextNote", category_name, type_id, element.Text,
                    point_key(element.Coord), round_num(element.Width),
                    point_key(element.BaseDirection), point_key(element.UpDirection),
                    str(element.HorizontalAlignment), str(element.VerticalAlignment),
                    element.KeepRotatedTextReadable, formatting)
        except Exception:
            return None
    try:
        if class_name == "DetailLine" or class_name == "DetailCurve":
            curve = element.GeometryCurve
            if isinstance(curve, Line):
                return ("DetailLine", category_name, type_id,
                        id_value(element.LineStyle.Id), curve_key(curve))
    except Exception:
        pass
    return None


def collect_existing_fingerprints(target_doc, target_view):
    fingerprints = set()
    try:
        collector = FilteredElementCollector(target_doc, target_view.Id).WhereElementIsNotElementType()
        for element in collector:
            fingerprint = element_fingerprint(element, target_view)
            if fingerprint is not None:
                fingerprints.add(fingerprint)
    except Exception:
        pass
    return fingerprints


def format_counts_inline(counter):
    parts = []
    for key, value in sorted(counter.items(), key=lambda item: (-item[1], item[0])):
        parts.append(u"{} {}".format(value, key))
    return u", ".join(parts)


class AnnotationMatchError(Exception):
    """A reference could not be resolved without guessing."""


def id_value(value):
    return (int(value.Value) if hasattr(value, "Value") else int(value.IntegerValue)) if value is not None else -1


def stable_reference(reference, doc):
    return reference.ConvertToStableRepresentation(doc)


def type_name(element):
    if element is None:
        return ""
    try:
        parameter = element.get_Parameter(BuiltInParameter.SYMBOL_NAME_PARAM)
        if parameter is not None and parameter.AsString():
            return parameter.AsString()
    except Exception:
        pass
    try:
        return element.Name or ""
    except Exception:
        return ""


def owner_signature(element):
    element_type = element.Document.GetElement(element.GetTypeId())
    family_name = ""
    if element_type is not None:
        try:
            family_name = element_type.FamilyName
        except Exception:
            pass
    return (element.GetType().Name, id_value(element.Category.Id) if element.Category else None,
            family_name, type_name(element_type))


def annotation_type_signature(element_type):
    try:
        family_name = element_type.FamilyName
    except Exception:
        family_name = ""
    return (element_type.GetType().Name, id_value(element_type.Category.Id) if element_type.Category else None,
            family_name, type_name(element_type))


def lifecycle_signature(element):
    """Do not silently match a different phase or a different design option."""
    phases = []
    for attribute in ("CreatedPhaseId", "DemolishedPhaseId"):
        phase_id = getattr(element, attribute, None)
        phase = element.Document.GetElement(phase_id) if id_value(phase_id) >= 0 else None
        phases.append(type_name(phase) if phase is not None else "")
    option = getattr(element, "DesignOption", None)
    return tuple(phases) + (type_name(option) if option is not None else "",)


def parse_match_tolerance(text):
    try:
        value = float((text or "").strip().replace(",", "."))
    except Exception:
        raise ValueError("Enter a match tolerance between 0.1 and 100 mm.")
    if not 0.1 <= value <= 100.0:
        raise ValueError("Enter a match tolerance between 0.1 and 100 mm.")
    return value


def annotation_kind(element):
    if isinstance(element, Dimension):
        return "dimension"
    if isinstance(element, (IndependentTag, SpatialElementTag)):
        return "tag"
    return None


def annotation_key(element, view):
    """Only equivalent references AND placement are eligible for duplicate removal."""
    try:
        if isinstance(element, Dimension) and isinstance(element.Curve, Line):
            curve = element.Curve
            direction = curve.Direction.Normalize()
            values = (direction.X, direction.Y, direction.Z)
            if next((v for v in values if abs(v) > 1e-9), 1) < 0:
                direction = direction.Negate()
            origin = curve.Origin
            anchor = origin.Subtract(direction.Multiply(origin.DotProduct(direction)))
            references = tuple(sorted(stable_reference(r, element.Document) for r in element.References))
            segments = list(element.Segments) if element.NumberOfSegments else [element]
            text = []
            for segment in segments:
                text.append((point_key(segment.TextPosition), segment.Above, segment.Below,
                             segment.Prefix, segment.Suffix, segment.ValueOverride))
            return ("Dimension", id_value(element.GetTypeId()), references,
                    point_key(anchor), point_key(direction), tuple(sorted(text)))
        if isinstance(element, (IndependentTag, RoomTag)):
            if isinstance(element, IndependentTag):
                reference_key = stable_reference(tk_tag_reference(element), element.Document)
            else:
                rid = element.TaggedRoomId
                reference_key = (id_value(rid.HostElementId), id_value(rid.LinkInstanceId), id_value(rid.LinkedElementId))
            leader = [bool(element.HasLeader)]
            if element.HasLeader:
                leader.append(point_key(tk_leader_get(element, "Elbow")) if tk_has_elbow(element) else None)
                if isinstance(element, IndependentTag):
                    leader.append(str(element.LeaderEndCondition))
                    if element.LeaderEndCondition == LeaderEndCondition.Free:
                        leader.append(point_key(tk_leader_get(element, "End")))
                else:
                    leader.append(point_key(tk_leader_get(element, "End")))
            return ("Tag", id_value(element.GetTypeId()), reference_key,
                    point_key(element.TagHeadPosition), str(element.TagOrientation), tuple(leader))
    except Exception:
        # Unreadable layout cannot be proven identical; keep the element.
        return None
    return None


def parse_dimension_threshold(text):
    try:
        value = float((text or "").strip().replace(",", "."))
    except Exception:
        raise ValueError(u"Введіть поріг зміни від 0,1 до 100000 мм.")
    if not 0.1 <= value <= 100000.0:
        raise ValueError(u"Введіть поріг зміни від 0,1 до 100000 мм.")
    return value


def dimension_snapshot(dimension):
    """Read actual numeric lengths, never ValueString/ValueOverride."""
    snapshot = {"refs": [], "values": [], "overrides": [], "error": "", "linear": False}
    try:
        snapshot["linear"] = (isinstance(dimension.Curve, Line) and
            dimension.DimensionType.StyleType in (DimensionStyleType.Linear, DimensionStyleType.LinearFixed))
        if not snapshot["linear"]:
            snapshot["error"] = u"Порівняння в мм підтримує лише лінійні розміри."
            return snapshot
        snapshot["refs"] = [stable_reference(r, dimension.Document) for r in dimension.References]
        segments = list(dimension.Segments) if dimension.NumberOfSegments else [dimension]
        for segment in segments:
            value = None
            try:
                internal = segment.Value
                if internal is not None:
                    number = float(internal)
                    if not math.isnan(number) and not math.isinf(number) and number >= 0:
                        value = number * 304.8
            except OperationCanceledException:
                raise
            except Exception:
                pass
            snapshot["values"].append(value)
            snapshot["overrides"].append(bool(getattr(segment, "ValueOverride", None)))
        if len(snapshot["refs"]) != len(snapshot["values"]) + 1:
            snapshot["error"] = u"Кількість прив’язок не відповідає сегментам."
    except OperationCanceledException:
        raise
    except Exception as exc:
        snapshot["error"] = str(exc)
    return snapshot


def dimension_comparison(before, after, reference_map, threshold_mm):
    """Match segment endpoints, including reversed chains; never zip by position."""
    mapping = dict(reference_map or [])
    target_pairs = {}
    if after and not after.get("error"):
        for i in range(len(after["refs"]) - 1):
            pair = tuple(sorted(after["refs"][i:i + 2]))
            target_pairs.setdefault(pair, []).append(i)
    rows = []
    for i, value in enumerate(before.get("values", [])):
        row = {"segment": i + 1, "target_segment": None, "before": value, "after": None,
               "delta": None, "percent": None, "flag": False, "reason": ""}
        refs = before.get("refs", [])[i:i + 2]
        pair = [mapping.get(r) for r in refs]
        choices = target_pairs.get(tuple(sorted(pair)), []) if len(pair) == 2 and all(pair) else []
        if before.get("error") or not after or after.get("error") or len(choices) != 1:
            row["reason"] = before.get("error") or (after or {}).get("error") or u"Немає однозначної пари цільових прив’язок."
        else:
            j = choices[0]
            row["target_segment"] = j + 1
            row["after"] = after["values"][j] if j < len(after["values"]) else None
            if value is not None and row["after"] is not None:
                row["delta"] = row["after"] - value
                row["percent"] = 100.0 * row["delta"] / value if abs(value) > 1e-9 else None
                row["flag"] = abs(row["delta"]) + 1e-7 >= threshold_mm
            else:
                row["reason"] = u"Revit не повернув числове значення сегмента."
        rows.append(row)
    return {"rows": rows, "threshold_mm": threshold_mm,
            "attention": not rows or any(r["flag"] or r["reason"] for r in rows),
            "error": before.get("error", "")}


def dimension_change_text(comparison):
    if not comparison:
        return u"Немає перевіреного результату"
    lines = []
    for row in comparison["rows"]:
        old = u"{:.1f}".format(row["before"]) if row["before"] is not None else u"невідомо"
        new = u"{:.1f}".format(row["after"]) if row["after"] is not None else u"невідомо"
        delta = u" · Δ {:+.1f} мм".format(row["delta"]) if row["delta"] is not None else ""
        suffix = u" · перевірити" if row["flag"] else ""
        if row["reason"]:
            suffix = u" · {}".format(row["reason"])
        prefix = u"{}. ".format(row["segment"]) if len(comparison["rows"]) > 1 else ""
        lines.append(u"{}{} → {} мм{}{}".format(prefix, old, new, delta, suffix))
    return u"\n".join(lines) or comparison.get("error") or u"Значення недоступні"


def dimension_summary_text(comparison):
    if not comparison or len(comparison["rows"]) <= 1:
        return dimension_change_text(comparison)
    deltas = [row["delta"] for row in comparison["rows"] if row["delta"] is not None]
    maximum = max(deltas, key=abs) if deltas else None
    attention = sum(1 for row in comparison["rows"] if row["flag"] or row["reason"])
    return u"{} сегм. · найбільша Δ: {} · перевірити: {}".format(len(comparison["rows"]),
        u"{:+.1f} мм".format(maximum) if maximum is not None else u"невідомо", attention)


def dimension_source_stamp(dimension):
    snapshot = dimension_snapshot(dimension)
    try:
        curve = (point_key(dimension.Curve.Origin), point_key(dimension.Curve.Direction))
    except Exception:
        curve = None
    return (getattr(dimension, "UniqueId", ""), id_value(dimension.GetTypeId()),
            tuple(snapshot["refs"]), tuple(snapshot["values"]), curve)


def reference_owner(doc, reference):
    if id_value(reference.LinkedElementId) >= 0:
        link = doc.GetElement(reference.ElementId)
        if not isinstance(link, RevitLinkInstance):
            raise AnnotationMatchError(u"Лінк недоступний. Оновіть вибір прив’язки.")
        context = ModelContext(doc, link)
        owner = context.doc.GetElement(reference.LinkedElementId)
        inner = reference.CreateReferenceInLink()
    else:
        context, owner, inner = ModelContext(doc), doc.GetElement(reference.ElementId), reference
    if owner is None:
        raise AnnotationMatchError(u"Елемент прив’язки видалено. Оберіть його знову.")
    return context, owner, inner


def reference_description(doc, reference):
    context, owner, inner = reference_owner(doc, reference)
    role = ""
    if isinstance(owner, FamilyInstance):
        try:
            role = owner.GetReferenceName(inner)
            kind = owner.GetReferenceType(inner)
            if not role and kind != FamilyInstanceReferenceType.NotAReference:
                role = str(kind)
        except Exception:
            pass
    if not role:
        role = {ElementReferenceType.REFERENCE_TYPE_SURFACE: u"грань",
                ElementReferenceType.REFERENCE_TYPE_LINEAR: u"лінія / ребро"}.get(inner.ElementReferenceType, u"елемент")
    return u"{} / {} · {}".format(context.label, id_value(owner.Id), role)



def tk_tag_references(tag):
    if hasattr(tag, "GetTaggedReferences"):
        return list(tag.GetTaggedReferences())
    return [tag.GetTaggedReference()]


def tk_tag_reference(tag):
    refs = tk_tag_references(tag)
    if not refs:
        raise AnnotationMatchError(u"Tag has no references.")
    return refs[0]


def tk_has_elbow(tag, ref=None):
    if isinstance(tag, IndependentTag) and hasattr(tag, "HasLeaderElbow"):
        return tag.HasLeaderElbow(ref or tk_tag_reference(tag))
    return getattr(tag, "HasElbow", False)


def tk_leader_get(tag, part, ref=None):
    method = getattr(tag, "GetLeader" + part, None)
    if isinstance(tag, IndependentTag) and method:
        return method(ref or tk_tag_reference(tag))
    return getattr(tag, "Leader" + part)


def tk_leader_set(tag, part, point, ref=None):
    method = getattr(tag, "SetLeader" + part, None)
    if isinstance(tag, IndependentTag) and method:
        method(ref or tk_tag_reference(tag), point)
    else:
        setattr(tag, "Leader" + part, point)


def tk_map_rule(rebuilder, source_context, source, reference, target_context, target, signs):
    source_name = source.GetReferenceName(reference)
    rules = getattr(rebuilder, "semantic_rules", [])
    matches = [r for r in rules if r["source_family"] == source.Symbol.FamilyName and r["source_ref"] == source_name and r["target_family"] == target.Symbol.FamilyName]
    if not matches:
        return None
    if len(matches) != 1:
        return None
    if signs and any(s < 0 for s in signs):
        return None
    mapped = target.GetReferenceByName(matches[0]["target_ref"])
    return mapped


def annotation_key(element, view):
    try:
        if isinstance(element, Dimension) and isinstance(element.Curve, Line):
            curve = element.Curve
            direction = curve.Direction.Normalize()
            values = (direction.X, direction.Y, direction.Z)
            if next((v for v in values if abs(v) > 1e-9), 1) < 0:
                direction = direction.Negate()
            origin = curve.Origin
            anchor = origin.Subtract(direction.Multiply(origin.DotProduct(direction)))
            references = tuple(sorted(stable_reference(r, element.Document) for r in element.References))
            return ("Dimension", id_value(element.GetTypeId()), references, point_key(anchor), point_key(direction))
        if isinstance(element, (IndependentTag, RoomTag)):
            if isinstance(element, IndependentTag):
                reference_key = tuple(sorted(stable_reference(r, element.Document) for r in tk_tag_references(element)))
            else:
                rid = element.TaggedRoomId
                reference_key = (id_value(rid.HostElementId), id_value(rid.LinkInstanceId), id_value(rid.LinkedElementId))
            return ("Tag", id_value(element.GetTypeId()), reference_key, point_key(element.TagHeadPosition), str(element.TagOrientation))
    except Exception:
        return None
    return None


def element_fingerprint(element, view):
    if element is None:
        return None
    if annotation_kind(element) is not None:
        return annotation_key(element, view)
    category_name = element_category_name(element)
    type_id = id_value(element.GetTypeId()) if element.GetTypeId() is not None else -1
    class_name = element.GetType().Name
    if isinstance(element, TextNote):
        try:
            return ("TextNote", category_name, type_id, (element.Text or u"").strip(), point_key(element.Coord))
        except Exception:
            return None
    try:
        if class_name in ("DetailLine", "DetailCurve"):
            curve = element.GeometryCurve
            if isinstance(curve, Line):
                return ("DetailLine", category_name, type_id, id_value(element.LineStyle.Id), curve_key(curve))
    except Exception:
        pass
    if isinstance(element, FamilyInstance) and isinstance(element.Location, LocationPoint):
        try:
            return ("FamilyInstance2D", category_name, type_id, point_key(element.Location.Point))
        except Exception:
            pass
    return None


def collect_existing_fingerprints(target_doc, target_view):
    fingerprints = set()
    try:
        for element in FilteredElementCollector(target_doc, target_view.Id).WhereElementIsNotElementType():
            fp = element_fingerprint(element, target_view)
            if fp is not None:
                fingerprints.add(fp)
    except Exception:
        pass
    return fingerprints


class ModelContext(object):
    def __init__(self, host_doc, link=None):
        self.host_doc = host_doc
        self.link = link
        self.doc = link.GetLinkDocument() if link is not None else host_doc
        if self.doc is None:
            raise AnnotationMatchError("The referenced RVT link is unloaded. Load it and retry.")
        self.transform = link.GetTotalTransform() if link is not None else Transform.Identity
        self.key = id_value(link.Id) if link is not None else -1
        self.label = "Link: {}".format(link.Name) if link is not None else "Current model"

    def wrap(self, reference):
        return reference.CreateLinkReference(self.link) if self.link is not None else reference


class AnnotationRebuilder(object):
    def __init__(self, source_doc, source_view, target_doc, target_view, transform,
                 tolerance_mm=15.0, include_links=True, nearby_family_mm=120.0):
        self.source_doc, self.source_view = source_doc, source_view
        self.target_doc, self.target_view = target_doc, target_view
        self.transform = transform
        self.tolerance = tolerance_mm / 304.8
        self.nearby_family_tolerance = max(0.0, nearby_family_mm) / 304.8
        self.reference_tolerance = 1.5 / 304.8
        self.include_links = include_links
        self.contexts = [ModelContext(target_doc)]
        self.candidate_cache = {}
        self.candidate_type_exclusions = {}
        self._candidate_index = {}
        self.owner_cache = {}
        self.owner_modes = {}
        self.owner_notes = {}
        self.prepared_owner_errors = {}
        self.face_cache = {}
        self.reference_plane_cache = {}
        self.mra_dimension_ids = None
        self.copied_owners = {}
        self.bindings = []
        self.notes = []
        self.dimension_reference_map = []
        self.allow_unresolved = True
        self._accept_unresolved = False
        self.unresolved_kept = False
        if include_links:
            for link in FilteredElementCollector(target_doc, target_view.Id).OfClass(RevitLinkInstance):
                if link.GetLinkDocument() is not None:
                    self.contexts.append(ModelContext(target_doc, link))

    def remember_copy(self, source, ids):
        candidates = [self.target_doc.GetElement(eid_) for eid_ in ids]
        candidates = [e for e in candidates if e is not None and e.GetType() == source.GetType()]
        if len(candidates) == 1:
            self.copied_owners[id_value(source.Id)] = candidates[0]

    def source_reference(self, reference):
        if id_value(reference.LinkedElementId) >= 0:
            if not self.include_links:
                raise AnnotationMatchError("Enable 'Search linked RVTs' to rebuild this annotation.")
            link = self.source_doc.GetElement(reference.ElementId)
            if not isinstance(link, RevitLinkInstance):
                raise AnnotationMatchError("The source link instance is unavailable.")
            context = ModelContext(self.source_doc, link)
            owner = context.doc.GetElement(reference.LinkedElementId)
            inner = reference.CreateReferenceInLink()
        else:
            context = ModelContext(self.source_doc)
            owner = context.doc.GetElement(reference.ElementId)
            inner = reference
        if owner is None:
            raise AnnotationMatchError("A source reference points to a missing element.")
        return context, owner, inner

    def _index_candidates(self, context):
        if context.key in self._candidate_index:
            return self._candidate_index[context.key]
        collector = (FilteredElementCollector(context.doc, self.target_view.Id)
                     if context.link is None else FilteredElementCollector(context.doc))
        collector = collector.WhereElementIsNotElementType()
        exact, family, class_total = {}, {}, {}
        for candidate in collector:
            try:
                class_name = candidate.GetType().Name
                class_total[class_name] = class_total.get(class_name, 0) + 1
                candidate_signature = owner_signature(candidate)
                exact.setdefault(candidate_signature, []).append(candidate)
                if isinstance(candidate, FamilyInstance) and candidate_signature[2]:
                    family.setdefault(candidate_signature[:3], []).append(candidate)
            except Exception:
                continue
        self._candidate_index[context.key] = (exact, family, class_total)
        return exact, family, class_total

    def candidates(self, context, source):
        signature = owner_signature(source)
        key = (context.key, signature)
        if key not in self.candidate_cache:
            exact, family, class_total = self._index_candidates(context)
            if isinstance(source, FamilyInstance) and signature[2]:
                items = list(family.get(signature[:3], []))
            else:
                items = list(exact.get(signature, []))
            self.candidate_cache[key] = items
            self.candidate_type_exclusions[key] = max(0, class_total.get(source.GetType().Name, 0) - len(items))
        return self.candidate_cache[key]

    def _project(self, point):
        return in_view_plane(point, self.target_view)

    def _near(self, a, b):
        return a.DistanceTo(b) <= self.tolerance

    def _parallel(self, a, b, oriented=False):
        dot = a.Normalize().DotProduct(b.Normalize())
        return dot > 0.998 if oriented else abs(dot) > 0.998

    def _family_axis_signs(self, source, source_context, target, target_context):
        expected = self.transform.Multiply(source_context.transform)
        actual = target_context.transform
        source_axes = (source.HandOrientation, source.FacingOrientation,
                       source.GetTransform().OfVector(XYZ.BasisZ))
        target_axes = (target.HandOrientation, target.FacingOrientation,
                       target.GetTransform().OfVector(XYZ.BasisZ))
        signs = []
        for a, b in zip(source_axes, target_axes):
            dot = expected.OfVector(a).Normalize().DotProduct(actual.OfVector(b).Normalize())
            if abs(dot) <= 0.995:
                return None
            signs.append(1 if dot > 0 else -1)
        return tuple(signs)

    def _note(self, message):
        if message not in self.notes:
            self.notes.append(message)

    def _curve(self, element):
        if isinstance(element, Grid):
            return element.Curve
        if isinstance(element, CurveElement):
            return element.GeometryCurve
        location = element.Location
        return location.Curve if isinstance(location, LocationCurve) else None

    def _bounds(self, element, transform):
        box = element.get_BoundingBox(None)
        if box is None:
            return None
        points = [transform.OfPoint(box.Transform.OfPoint(XYZ(x, y, z)))
                  for x in (box.Min.X, box.Max.X)
                  for y in (box.Min.Y, box.Max.Y)
                  for z in (box.Min.Z, box.Max.Z)]
        return (XYZ(min(p.X for p in points), min(p.Y for p in points), min(p.Z for p in points)),
                XYZ(max(p.X for p in points), max(p.Y for p in points), max(p.Z for p in points)))

    def _owner_match_issue(self, source, source_context, candidate, target_context, position_tolerance=None):
        if lifecycle_signature(source) != lifecycle_signature(candidate):
            return "Different creation/demolition phase or design option."
        expected = self.transform.Multiply(source_context.transform)
        actual = target_context.transform
        if isinstance(source, Level):
            a = expected.OfPoint(XYZ(0, 0, source.ProjectElevation))
            b = actual.OfPoint(XYZ(0, 0, candidate.ProjectElevation))
            normal = actual.OfVector(XYZ.BasisZ).Normalize()
            if not self._parallel(expected.OfVector(XYZ.BasisZ), normal):
                return "Different level plane orientation."
            distance = abs(a.Subtract(b).DotProduct(normal))
            return (None if distance <= self.tolerance else
                    "Level elevation differs by {:.1f} mm.".format(distance * 304.8))
        if isinstance(source, Grid):
            a, b = self._curve(source), self._curve(candidate)
            if not isinstance(a, Line) or not isinstance(b, Line):
                return "Only straight grid references are supported."
            direction = in_view_plane(actual.OfVector(b.Direction), self.target_view)
            other = in_view_plane(expected.OfVector(a.Direction), self.target_view)
            if direction.GetLength() < 1e-9 or other.GetLength() < 1e-9:
                return "Grid direction cannot be resolved in the target view plane."
            delta = self._project(expected.OfPoint(a.Origin).Subtract(actual.OfPoint(b.Origin)))
            direction = direction.Normalize()
            if not self._parallel(direction, other):
                return "Different grid direction."
            distance = delta.Subtract(direction.Multiply(delta.DotProduct(direction))).GetLength()
            return (None if distance <= self.tolerance else
                    "Grid line offset is {:.1f} mm.".format(distance * 304.8))
        location = source.Location
        target_location = candidate.Location
        if isinstance(source, Room) and isinstance(location, LocationPoint):
            desired = actual.Inverse.OfPoint(expected.OfPoint(location.Point))
            box = candidate.get_BoundingBox(None)
            if box is None:
                return "Target room has no bounding box."
            if desired.Z < box.Min.Z - self.tolerance or desired.Z > box.Max.Z + self.tolerance:
                return "Expected room point is outside the target room's height range."
            probe = XYZ(desired.X, desired.Y, (box.Min.Z + box.Max.Z) / 2.0)
            return None if candidate.IsPointInRoom(probe) else "Expected point is outside the target room boundary."
        if isinstance(location, LocationPoint) and isinstance(target_location, LocationPoint):
            a, b = expected.OfPoint(location.Point), actual.OfPoint(target_location.Point)
            point_tolerance = self.tolerance if position_tolerance is None else position_tolerance
            if a.DistanceTo(b) > point_tolerance:
                if (isinstance(source, FamilyInstance) and isinstance(candidate, FamilyInstance)
                        and self._resized_anchor_match(source_context, source, target_context, candidate,
                                                       point_tolerance)):
                    return None
                delta = b.Subtract(a).Multiply(304.8)
                return ("Insertion point offset: {:.1f} mm; dX={:+.1f}, dY={:+.1f}, dZ={:+.1f} mm.".format(
                    a.DistanceTo(b) * 304.8, delta.X, delta.Y, delta.Z))
            return None
        a, b = self._curve(source), self._curve(candidate)
        if isinstance(a, Line) and isinstance(b, Line) and a.IsBound and b.IsBound:
            sa = [expected.OfPoint(a.GetEndPoint(i)) for i in (0, 1)]
            ta = [actual.OfPoint(b.GetEndPoint(i)) for i in (0, 1)]
            distance = min(max(sa[0].DistanceTo(ta[0]), sa[1].DistanceTo(ta[1])),
                           max(sa[0].DistanceTo(ta[1]), sa[1].DistanceTo(ta[0])))
            return (None if distance <= self.tolerance else
                    "Curve endpoints differ by up to {:.1f} mm.".format(distance * 304.8))
        sa, ta = self._bounds(source, expected), self._bounds(candidate, actual)
        if sa is None or ta is None:
            return "Geometry bounds are unavailable for comparison."
        distance = max(sa[0].DistanceTo(ta[0]), sa[1].DistanceTo(ta[1]))
        return (None if distance <= self.tolerance else
                "Transformed geometry bounds differ by up to {:.1f} mm.".format(distance * 304.8))

    def _diagnostic_distance(self, source, source_context, candidate, target_context):
        try:
            if isinstance(source.Location, LocationPoint) and isinstance(candidate.Location, LocationPoint):
                expected = self.transform.OfPoint(source_context.transform.OfPoint(source.Location.Point))
                actual = target_context.transform.OfPoint(candidate.Location.Point)
                return expected.DistanceTo(actual)
        except Exception:
            pass
        return float("inf")

    def match_owner(self, source_context, source):
        key = (source_context.key, source.UniqueId)
        if source_context.link is None and id_value(source.Id) in self.copied_owners:
            answer = (self.contexts[0], self.copied_owners[id_value(source.Id)])
            self.owner_cache[key] = answer
            self.owner_modes[key] = "copied"
            return answer
        if key in self.prepared_owner_errors:
            raise AnnotationMatchError(self.prepared_owner_errors[key])
        if key in self.owner_cache:
            for note in self.owner_notes.get(key, []):
                self._note(note)
            return self.owner_cache[key]
        matches, resized, nearby, resized_nearby, rejected = [], [], [], [], []
        checked, other_types = 0, 0
        signature = owner_signature(source)
        search_contexts = ([c for c in self.contexts if c.link is None]
                           if source_context.link is None else self.contexts)
        for context in search_contexts:
            for candidate in self.candidates(context, source):
                checked += 1
                try:
                    issue = self._owner_match_issue(source, source_context, candidate, context)
                    if (issue is not None and self.nearby_family_tolerance > self.tolerance
                            and isinstance(source, FamilyInstance) and isinstance(candidate, FamilyInstance)
                            and isinstance(source.Location, LocationPoint) and isinstance(candidate.Location, LocationPoint)
                            and self._owner_match_issue(source, source_context, candidate, context,
                                                       self.nearby_family_tolerance) is None):
                        bucket = (nearby if self._diagnostic_distance(source, source_context, candidate, context)
                                  <= self.nearby_family_tolerance else resized_nearby)
                        bucket.append((context, candidate))
                except OperationCanceledException:
                    raise
                except Exception as exc:
                    issue = "Could not inspect target geometry: {}".format(exc)
                if issue is None:
                    bucket = (resized if isinstance(source, FamilyInstance)
                              and self._diagnostic_distance(source, source_context, candidate, context) > self.tolerance
                              else matches)
                    bucket.append((context, candidate))
                else:
                    rank = self._diagnostic_distance(source, source_context, candidate, context)
                    rejected.append((rank, "{} / ID {}: {}".format(context.label, id_value(candidate.Id), issue)))
                    rejected.sort(key=lambda item: item[0])
                    del rejected[3:]
            other_types += self.candidate_type_exclusions.get((context.key, signature), 0)
        mode = "exact"
        if not matches and resized:
            matches = resized
            mode = "resized"
        if not matches and nearby:
            matches = nearby
            mode = "nearby"
        if not matches and resized_nearby:
            matches = resized_nearby
            mode = "resized_nearby"
        if not matches:
            raise AnnotationMatchError("No verified match for {} (source ID {}).".format(
                element_category_name(source), id_value(source.Id)))
        if len(matches) > 1:
            matches.sort(key=lambda pair: self._diagnostic_distance(source, source_context, pair[1], pair[0]))
        self.owner_cache[key] = matches[0]
        self.owner_modes[key] = mode
        self.owner_notes[key] = []
        return matches[0]

    def _reference_transform(self, source_context, source, target_context, target):
        transform = target_context.transform.Inverse.Multiply(self.transform).Multiply(source_context.transform)
        try:
            sc = center([source])
            tc = center([target])
            delta = tc.Subtract(transform.OfPoint(sc))
            transform = Transform.CreateTranslation(delta).Multiply(transform)
        except Exception:
            if isinstance(source.Location, LocationPoint) and isinstance(target.Location, LocationPoint):
                delta = target.Location.Point.Subtract(transform.OfPoint(source.Location.Point))
                transform = Transform.CreateTranslation(delta).Multiply(transform)
        return transform

    def _face_outline(self, face, transform):
        try:
            edges = []
            for loop in face.GetEdgesAsCurveLoops():
                for curve in loop:
                    if not isinstance(curve, Line) or not curve.IsBound:
                        continue
                    edges.append(tuple(transform.OfPoint(curve.GetEndPoint(i)) for i in (0, 1)))
            return (float(face.Area), edges) if edges else None
        except Exception:
            return None

    def _same_outline(self, source, target, transform):
        if source is None or target is None or len(source[1]) != len(target[1]):
            return False
        if abs(source[0] - target[0]) > max(1e-6, abs(source[0]) * 1e-3):
            return False
        unused = list(target[1])
        for edge in source[1]:
            a, b = [transform.OfPoint(p) for p in edge]
            matches = [i for i, (c, d) in enumerate(unused)
                       if min(max(a.DistanceTo(c), b.DistanceTo(d)),
                              max(a.DistanceTo(d), b.DistanceTo(c))) <= self.reference_tolerance]
            if len(matches) != 1:
                return False
            unused.pop(matches[0])
        return True

    def _reference_geometry(self, context, element, view=None):
        key = (context.key, element.UniqueId, element.Document.GetHashCode(),
               id_value(view.Id) if view is not None else None)
        if key in self.face_cache:
            return self.face_cache[key]
        data = {"faces": [], "lines": [], "body_points": [], "body_complete": True}
        options = Options()
        options.ComputeReferences = True
        options.IncludeNonVisibleObjects = True
        if view is not None:
            options.View = view
        def add_line(curve, reference, transform, endpoint_getter):
            if not isinstance(curve, Line) or not curve.IsBound:
                return
            ends = tuple(transform.OfPoint(curve.GetEndPoint(i)) for i in (0, 1))
            data["body_points"].extend(ends)
            if reference is None:
                return
            endpoints = []
            for i in (0, 1):
                try:
                    endpoint = endpoint_getter(i)
                    if endpoint is not None:
                        endpoints.append((endpoint, ends[i]))
                except Exception:
                    pass
            data["lines"].append((reference, ends, endpoints))
        def visit(geometry, transform, depth=0):
            if geometry is None or depth > 16:
                return
            for obj in geometry:
                if isinstance(obj, Solid):
                    for face in obj.Faces:
                        outline = self._face_outline(face, transform) if isinstance(face, PlanarFace) else None
                        if outline is not None:
                            data["body_points"].extend(p for ends in outline[1] for p in ends)
                        if isinstance(face, PlanarFace) and face.Reference is not None:
                            data["faces"].append((face.Reference, transform.OfPoint(face.Origin),
                                transform.OfVector(face.FaceNormal).Normalize(), outline))
                    for edge in obj.Edges:
                        add_line(edge.AsCurve(), edge.Reference, transform, edge.GetEndPointReference)
                elif isinstance(obj, GeometryInstance):
                    visit(obj.GetSymbolGeometry(), transform.Multiply(obj.Transform), depth + 1)
                elif isinstance(obj, Curve):
                    add_line(obj, obj.Reference, transform, obj.GetEndPointReference)
                elif isinstance(obj, Edge):
                    add_line(obj.AsCurve(), obj.Reference, transform, obj.GetEndPointReference)
        try:
            visit(element.get_Geometry(options), Transform.Identity)
        finally:
            options.Dispose()
        if not data["body_points"]:
            try:
                bb = element.get_BoundingBox(None)
                if bb is not None:
                    data["body_points"].extend(box_points(bb))
            except Exception:
                pass
        self.face_cache[key] = data
        return data

    def _geometry_variants(self, context, element, view):
        snapshots = [self._reference_geometry(context, element)]
        if context.link is None and view is not None:
            try:
                snapshots.append(self._reference_geometry(context, element, view))
            except OperationCanceledException:
                raise
            except Exception:
                pass
        result = {"faces": [], "lines": []}
        for kind in result:
            seen = set()
            for snapshot in snapshots:
                for record in snapshot[kind]:
                    key = stable_reference(record[0], context.doc)
                    if key not in seen:
                        seen.add(key)
                        result[kind].append(record)
        return result

    def planar_faces(self, context, element):
        return [face[:3] for face in self._reference_geometry(context, element)["faces"]]

    def _body_points(self, context, element):
        data = self._reference_geometry(context, element)
        points = data["body_points"]
        if not points:
            return None
        axes = self._body_axes(element)
        bounds_ = self._axis_bounds(points, axes)
        return points if all(hi - lo > 1e-5 for lo, hi in bounds_) else points

    def _body_axes(self, element):
        if isinstance(element, FamilyInstance):
            transform = element.GetTransform()
            return tuple(transform.OfVector(v).Normalize() for v in (XYZ.BasisX, XYZ.BasisY, XYZ.BasisZ))
        return (XYZ.BasisX, XYZ.BasisY, XYZ.BasisZ)

    def _axis_bounds(self, points, axes):
        return [(min(p.DotProduct(axis) for p in points), max(p.DotProduct(axis) for p in points))
                for axis in axes]

    def _outer_side(self, points, point, normal, oriented=False):
        if not points:
            return None
        lo, hi = self._axis_bounds(points, [normal])[0]
        if hi - lo <= self.reference_tolerance:
            return None
        offset = point.DotProduct(normal)
        if abs(offset - hi) <= self.reference_tolerance:
            return 1
        if not oriented and abs(offset - lo) <= self.reference_tolerance:
            return -1
        return None

    def _resized_anchor_match(self, source_context, source, target_context, target, tolerance):
        expected = self.transform.Multiply(source_context.transform)
        axes = tuple(expected.OfVector(v).Normalize() for v in self._body_axes(source))
        source_points = self._body_points(source_context, source)
        target_points = self._body_points(target_context, target)
        if not source_points or not target_points:
            return False
        source_bounds = self._axis_bounds([expected.OfPoint(p) for p in source_points], axes)
        target_bounds = self._axis_bounds([target_context.transform.OfPoint(p) for p in target_points], axes)
        errors = [min(abs(a - c), abs(b - d), abs((a + b - c - d) / 2.0))
                  for (a, b), (c, d) in zip(source_bounds, target_bounds)]
        return sum(value * value for value in errors) <= tolerance * tolerance

    def _body_mapping(self, source_context, source, target_context, target, transform):
        source_points = self._body_points(source_context, source)
        target_points = self._body_points(target_context, target)
        if not source_points or not target_points:
            return None
        source_axes = self._body_axes(source)
        target_axes = tuple(transform.OfVector(v).Normalize() for v in source_axes)
        source_bounds = self._axis_bounds(source_points, source_axes)
        target_bounds = self._axis_bounds(target_points, target_axes)
        if any(hi - lo <= 1e-5 for lo, hi in target_bounds) or any(hi - lo <= 1e-5 for lo, hi in source_bounds):
            return None
        return source_axes, source_bounds, target_axes, target_bounds

    def _relative_body_point(self, point, axes, bounds_):
        return tuple((point.DotProduct(axis) - lo) / max(hi - lo, 1e-6)
                     for axis, (lo, hi) in zip(axes, bounds_))

    def _mapped_body_point(self, point, mapping):
        source_axes, source_bounds, target_axes, target_bounds = mapping
        relative = self._relative_body_point(point, source_axes, source_bounds)
        result = XYZ(0, 0, 0)
        for value, axis, (lo, hi) in zip(relative, target_axes, target_bounds):
            result = result.Add(axis.Multiply(lo + value * (hi - lo)))
        return result

    def _same_relative_outline(self, source, target, mapping):
        if source is None or target is None or len(source[1]) != len(target[1]):
            return False
        unused = list(target[1])
        for edge in source[1]:
            a, b = [self._mapped_body_point(p, mapping) for p in edge]
            indices = [i for i, (c, d) in enumerate(unused)
                       if min(max(a.DistanceTo(c), b.DistanceTo(d)),
                              max(a.DistanceTo(d), b.DistanceTo(c))) <= self.reference_tolerance * 4.0]
            if len(indices) != 1:
                return False
            unused.pop(indices[0])
        return True

    def _outer_edge_mapping(self, ends, mapping):
        if mapping is None:
            return False
        axes, bounds_ = mapping[0], mapping[1]
        outside = 0
        for axis, (lo, hi) in zip(axes, bounds_):
            a, b = [p.DotProduct(axis) for p in ends]
            if any(max(abs(a - bound), abs(b - bound)) <= self.reference_tolerance * 2.0 for bound in (lo, hi)):
                outside += 1
        return outside >= 2

    def _map_geometric_reference(self, source_context, source, reference, target_context, target):
        transform = self._reference_transform(source_context, source, target_context, target)
        source_data = self._geometry_variants(source_context, source, self.source_view)
        target_data = self._geometry_variants(target_context, target, self.target_view)
        key = stable_reference(reference, source_context.doc)
        if reference.ElementReferenceType == ElementReferenceType.REFERENCE_TYPE_SURFACE:
            faces = [f for f in source_data["faces"] if stable_reference(f[0], source_context.doc) == key]
            if not faces:
                try:
                    geometry = source.GetGeometryObjectFromReference(reference)
                    if isinstance(geometry, PlanarFace):
                        faces = [(reference, geometry.Origin, geometry.FaceNormal,
                                  self._face_outline(geometry, Transform.Identity))]
                except Exception:
                    pass
            if not faces:
                raise AnnotationMatchError("Source ID {}: planar reference not found: {}".format(
                    id_value(source.Id), key))
            face = faces[0]
            point, normal = transform.OfPoint(face[1]), transform.OfVector(face[2]).Normalize()
            mapping = self._body_mapping(source_context, source, target_context, target, transform)
            if mapping is not None:
                mapped_pt = self._mapped_body_point(face[1], mapping)
            else:
                mapped_pt = point
            source_points = self._body_points(source_context, source)
            if self._outer_side(source_points, face[1], face[2], True) is not None:
                target_points = self._body_points(target_context, target)
                if target_points:
                    limit = max(p.DotProduct(normal) for p in target_points)
                    matches = [f for f in target_data["faces"] if self._parallel(normal, f[2], True)
                               and abs(f[1].DotProduct(normal) - limit) <= self.reference_tolerance * 2.0]
                    if len(matches) > 1 and mapping is not None:
                        outlined = [f for f in matches if self._same_relative_outline(face[3], f[3], mapping)]
                        if len(outlined) == 1:
                            matches = outlined
                    if len(matches) >= 1:
                        matches.sort(key=lambda f: f[1].DistanceTo(mapped_pt))
                        return matches[0][0]
            matches = [f for f in target_data["faces"] if self._parallel(normal, f[2], True)
                       and abs(mapped_pt.Subtract(f[1]).DotProduct(f[2])) <= self.reference_tolerance * 2.0]
            if len(matches) > 1:
                outlined = [f for f in matches if self._same_outline(face[3], f[3], transform)]
                if len(outlined) == 1:
                    matches = outlined
            if len(matches) == 1:
                return matches[0][0]
            # Fallback: nearest parallel face within 35 mm in normal projection
            parallel_faces = [f for f in target_data["faces"] if self._parallel(normal, f[2], True)]
            if parallel_faces:
                parallel_faces.sort(key=lambda f: (abs(mapped_pt.Subtract(f[1]).DotProduct(f[2])), f[1].DistanceTo(mapped_pt)))
                best_f = parallel_faces[0]
                if abs(mapped_pt.Subtract(best_f[1]).DotProduct(best_f[2])) <= 35.0 / 304.8:
                    return best_f[0]
            raise AnnotationMatchError("Target ID {} has no matching planar face for {}".format(id_value(target.Id), key))
        if reference.ElementReferenceType == ElementReferenceType.REFERENCE_TYPE_LINEAR:
            mapping = self._body_mapping(source_context, source, target_context, target, transform)
            for source_ref, ends, endpoints in source_data["lines"]:
                endpoint = next((p for r, p in endpoints if stable_reference(r, source_context.doc) == key), None)
                if stable_reference(source_ref, source_context.doc) != key and endpoint is None:
                    continue
                map_point = (lambda p: self._mapped_body_point(p, mapping)) if mapping is not None else transform.OfPoint
                a, b = [map_point(p) for p in ends]
                matches = []
                for tol_mult in (1.0, 5.0, 20.0):
                    tol = self.reference_tolerance * tol_mult
                    for target_ref, (c, d), target_endpoints in target_data["lines"]:
                        if min(max(a.DistanceTo(c), b.DistanceTo(d)), max(a.DistanceTo(d), b.DistanceTo(c))) > tol:
                            continue
                        if endpoint is None:
                            matches.append((min(max(a.DistanceTo(c), b.DistanceTo(d)), max(a.DistanceTo(d), b.DistanceTo(c))), target_ref))
                        else:
                            point = map_point(endpoint)
                            for r, p in target_endpoints:
                                if point.DistanceTo(p) <= tol:
                                    matches.append((point.DistanceTo(p), r))
                    if matches:
                        break
                if matches:
                    matches.sort(key=lambda item: item[0])
                    return matches[0][1]
                raise AnnotationMatchError("Target ID {} has no matching edge for {}.".format(id_value(target.Id), key))
        raise AnnotationMatchError("Unsupported {} reference on source ID {}: {}".format(
            str(reference.ElementReferenceType), id_value(source.Id), key))

    def _reference_plane(self, context, element, reference):
        stable = stable_reference(reference, context.doc)
        key = (context.doc.GetHashCode(), context.key, element.UniqueId, stable)
        if key in self.reference_plane_cache:
            return self.reference_plane_cache[key]
        faces = [face for face in self.planar_faces(context, element)
                 if stable_reference(face[0], context.doc) == stable]
        if len(faces) == 1:
            result = ((faces[0][1], faces[0][2]), None)
            self.reference_plane_cache[key] = result
            return result
        doc_ = context.host_doc
        if doc_.IsReadOnly:
            return (None, "The host document is read-only.")
        probe = SubTransaction(doc_) if doc_.IsModifiable else Transaction(doc_, "Inspect annotation reference")
        result = (None, "Revit did not expose a plane for this reference.")
        try:
            probe.Start()
            sketch = SketchPlane.Create(doc_, context.wrap(reference))
            plane = sketch.GetPlane()
            origin = XYZ(plane.Origin.X, plane.Origin.Y, plane.Origin.Z)
            normal = XYZ(plane.Normal.X, plane.Normal.Y, plane.Normal.Z)
            inverse = context.transform.Inverse
            result = ((inverse.OfPoint(origin), inverse.OfVector(normal).Normalize()), None)
        except OperationCanceledException:
            raise
        except Exception as exc:
            result = (None, "Revit could not read the reference plane: {}".format(exc))
        finally:
            try:
                if probe.GetStatus() == TransactionStatus.Started:
                    probe.RollBack()
            finally:
                probe.Dispose()
        self.reference_plane_cache[key] = result
        return result

    def _map_family_plane(self, source_context, source, reference, target_context, target, signs):
        rule = tk_map_rule(self, source_context, source, reference, target_context, target, signs)
        if rule is not None:
            return rule
        reference_type = source.GetReferenceType(reference)
        name = source.GetReferenceName(reference)
        if reference.ElementReferenceType != ElementReferenceType.REFERENCE_TYPE_SURFACE:
            return self._map_geometric_reference(source_context, source, reference, target_context, target)
        groups = (
            (FamilyInstanceReferenceType.Left, FamilyInstanceReferenceType.CenterLeftRight, FamilyInstanceReferenceType.Right),
            (FamilyInstanceReferenceType.Front, FamilyInstanceReferenceType.CenterFrontBack, FamilyInstanceReferenceType.Back),
            (FamilyInstanceReferenceType.Bottom, FamilyInstanceReferenceType.CenterElevation, FamilyInstanceReferenceType.Top))
        desired_type = reference_type
        built_in = False
        if signs is not None:
            for axis, group in enumerate(groups):
                if reference_type in group:
                    built_in = True
                    if signs[axis] < 0:
                        desired_type = group[2 - group.index(reference_type)]
                    break
        if built_in:
            choices = list(target.GetReferences(desired_type) or [])
            if len(choices) == 1:
                return choices[0]
        if signs == (1, 1, 1):
            try:
                s_refs = list(source.GetReferences(reference_type) or [])
                t_refs = list(target.GetReferences(desired_type) or [])
                if len(s_refs) == len(t_refs) and len(s_refs) > 0:
                    s_key = stable_reference(reference, source_context.doc)
                    for idx, sr in enumerate(s_refs):
                        if stable_reference(sr, source_context.doc) == s_key:
                            return t_refs[idx]
            except Exception:
                pass
        choices = []
        for kind in [kind for group in groups for kind in group] + [
                FamilyInstanceReferenceType.StrongReference, FamilyInstanceReferenceType.WeakReference]:
            try:
                choices.extend(list(target.GetReferences(kind) or []))
            except Exception:
                pass
        if name:
            try:
                named = target.GetReferenceByName(name)
                if named is not None:
                    choices.append(named)
            except Exception:
                pass
        choices = list(dict((stable_reference(r, target_context.doc), r) for r in choices
                           if r.ElementReferenceType == ElementReferenceType.REFERENCE_TYPE_SURFACE).values())
        if not choices:
            return self._map_geometric_reference(source_context, source, reference, target_context, target)
        source_plane, error = self._reference_plane(source_context, source, reference)
        if source_plane is None:
            return self._map_geometric_reference(source_context, source, reference, target_context, target)
        local_transform = self._reference_transform(source_context, source, target_context, target)
        point = local_transform.OfPoint(source_plane[0])
        normal = local_transform.OfVector(source_plane[1]).Normalize()
        side = self._outer_side(self._body_points(source_context, source), source_plane[0], source_plane[1])
        if side is not None:
            target_points = self._body_points(target_context, target)
            if target_points:
                limits = self._axis_bounds(target_points, [normal])[0]
                offset = limits[1 if side > 0 else 0]
                point = point.Add(normal.Multiply(offset - point.DotProduct(normal)))
        matches = []
        for choice in choices:
            candidate_plane, error = self._reference_plane(target_context, target, choice)
            if candidate_plane is None:
                continue
            if self._parallel(normal, candidate_plane[1]):
                dist = abs(point.Subtract(candidate_plane[0]).DotProduct(candidate_plane[1]))
                if dist <= 25.0 / 304.8:
                    matches.append((dist, choice))
        if matches:
            matches.sort(key=lambda item: item[0])
            return matches[0][1]
        return self._map_geometric_reference(source_context, source, reference, target_context, target)

    def _map_inner_reference(self, source_context, source, reference, target_context, target):
        ref_type = reference.ElementReferenceType
        if ref_type == ElementReferenceType.REFERENCE_TYPE_NONE:
            return Reference(target)
        if isinstance(source, FamilyInstance) and isinstance(target, FamilyInstance):
            name = source.GetReferenceName(reference)
            reference_type = source.GetReferenceType(reference)
            signs = self._family_axis_signs(source, source_context, target, target_context)
            built_in = reference_type not in (FamilyInstanceReferenceType.NotAReference,
                                              FamilyInstanceReferenceType.StrongReference,
                                              FamilyInstanceReferenceType.WeakReference)
            if signs == (1, 1, 1):
                if name:
                    matched = target.GetReferenceByName(name)
                    if matched is not None:
                        return matched
                try:
                    s_fam_id = id_value(source.Symbol.Family.Id) if source.Symbol and source.Symbol.Family else -1
                    t_fam_id = id_value(target.Symbol.Family.Id) if target.Symbol and target.Symbol.Family else -2
                    if s_fam_id >= 0 and s_fam_id == t_fam_id and same_document(source_context.doc, target_context.doc):
                        raw_stable = stable_reference(reference, source_context.doc)
                        if raw_stable and source.UniqueId in raw_stable:
                            mapped_stable = raw_stable.replace(source.UniqueId, target.UniqueId, 1)
                            if source.Symbol.UniqueId != target.Symbol.UniqueId and source.Symbol.UniqueId in mapped_stable:
                                mapped_stable = mapped_stable.replace(source.Symbol.UniqueId, target.Symbol.UniqueId, 1)
                            parsed = Reference.ParseFromStableRepresentation(target_context.doc, mapped_stable)
                            if parsed is not None:
                                return parsed
                except Exception:
                    pass
            if built_in or (ref_type == ElementReferenceType.REFERENCE_TYPE_SURFACE
                            and (name or reference_type != FamilyInstanceReferenceType.NotAReference)):
                try:
                    return self._map_family_plane(source_context, source, reference, target_context, target, signs)
                except Exception:
                    pass
        local_transform = self._reference_transform(source_context, source, target_context, target)
        source_curve, target_curve = self._curve(source), self._curve(target)
        if isinstance(source_curve, Line) and isinstance(target_curve, Line):
            source_key = stable_reference(reference, source_context.doc)
            if (ref_type == ElementReferenceType.REFERENCE_TYPE_LINEAR
                    and source_curve.IsBound and target_curve.IsBound):
                for i in (0, 1):
                    try:
                        endpoint_ref = source_curve.GetEndPointReference(i)
                    except Exception:
                        endpoint_ref = None
                    if endpoint_ref is not None and stable_reference(endpoint_ref, source_context.doc) == source_key:
                        point = local_transform.OfPoint(source_curve.GetEndPoint(i))
                        indices = [j for j in (0, 1) if self._near(point, target_curve.GetEndPoint(j))]
                        if len(indices) == 1:
                            return target_curve.GetEndPointReference(indices[0])
            if (ref_type == ElementReferenceType.REFERENCE_TYPE_LINEAR
                    and source_curve.Reference is not None and target_curve.Reference is not None
                    and stable_reference(source_curve.Reference, source_context.doc) == source_key):
                return target_curve.Reference
        return self._map_geometric_reference(source_context, source, reference, target_context, target)

    def map_reference(self, reference):
        source_context, source, inner = self.source_reference(reference)
        target_context, target = self.match_owner(source_context, source)
        mapped = self._map_inner_reference(source_context, source, inner, target_context, target)
        if mapped is None:
            raise AnnotationMatchError("The target element has no equivalent reference.")
        self.bindings.append("{} / {} -> {} / {}".format(source_context.label, id_value(source.Id),
                                                       target_context.label, id_value(target.Id)))
        return target_context.wrap(mapped)

    def target_type(self, source):
        source_type = self.source_doc.GetElement(source.GetTypeId())
        if source_type is None:
            raise AnnotationMatchError("The annotation type is missing from the source.")
        if same_document(self.source_doc, self.target_doc):
            return source_type
        cache = self.__dict__.setdefault('_target_type_cache', {})
        key = id_value(source_type.Id)
        if key in cache:
            found = self.target_doc.GetElement(cache[key])
            if found is not None:
                return found
        wanted = annotation_type_signature(source_type)
        matches = self._matching_target_types(source_type, wanted, False)
        if len(matches) != 1:
            matches = self._matching_target_types(source_type, wanted, True)
        if len(matches) != 1:
            raise AnnotationMatchError("Load the matching annotation type '{}' into the target model.".format(type_name(source_type)))
        cache[key] = matches[0].Id
        return matches[0]

    def _matching_target_types(self, source_type, wanted, rebuild):
        index = self.__dict__.setdefault('_target_type_index', {})
        class_name = wanted[0]
        if rebuild or class_name not in index:
            collector = FilteredElementCollector(self.target_doc).WhereElementIsElementType()
            try:
                collector = FilteredElementCollector(self.target_doc).OfClass(source_type.GetType()).WhereElementIsElementType()
            except Exception:
                pass
            buckets = {}
            for candidate in collector:
                try:
                    buckets.setdefault(annotation_type_signature(candidate), []).append(candidate)
                except Exception:
                    continue
            index[class_name] = buckets
        return list(index[class_name].get(wanted, []))

    def _is_dimension_text_pulled_out(self, source, dim_curve=None):
        """Returns True only if the dimension/segment text in `source` was manually pulled out
        away from its default centered position on the dimension line."""
        try:
            src_tp = getattr(source, "TextPosition", None)
            if src_tp is None:
                return False
            src_origin = getattr(source, "Origin", None)
            if src_origin is None:
                return False
            diff = src_tp.Subtract(src_origin)
            try:
                scale = float(getattr(self.source_view, "Scale", 20) or 20)
            except Exception:
                scale = 20.0
            tol_along = max(2.5, 0.12 * scale) / 304.8
            tol_perp = max(25.0, 1.2 * scale) / 304.8
            if dim_curve is not None and hasattr(dim_curve, "Direction"):
                line_dir = dim_curve.Direction.Normalize()
                along = abs(diff.DotProduct(line_dir))
                perp_vec = in_view_plane(diff.Subtract(line_dir.Multiply(diff.DotProduct(line_dir))), self.source_view)
                perp = perp_vec.GetLength()
                return along > tol_along or perp > tol_perp
            return diff.GetLength() > tol_perp
        except Exception:
            return False

    def _dimension_text(self, source, target, dim_curve=None):
        for name in ("Above", "Below", "Prefix", "Suffix"):
            try:
                value = getattr(source, name, None)
                if value:
                    setattr(target, name, value)
            except Exception:
                pass
        if not self._is_dimension_text_pulled_out(source, dim_curve):
            return
        try:
            if hasattr(source, "HasLeader") and hasattr(target, "HasLeader"):
                target.HasLeader = bool(source.HasLeader)
        except Exception:
            pass
        try:
            if source.IsTextPositionAdjustable() and target.IsTextPositionAdjustable() and source.TextPosition is not None:
                target.TextPosition = self.transform.OfPoint(source.TextPosition)
        except Exception:
            pass
        try:
            src_le = getattr(source, "LeaderEndPosition", None)
            if src_le is not None and hasattr(target, "LeaderEndPosition"):
                target.LeaderEndPosition = self.transform.OfPoint(src_le)
        except Exception:
            pass

    def _has_adjusted_dimension_text(self, source):
        try:
            curve = getattr(source, "Curve", None)
            if source.NumberOfSegments:
                for seg in source.Segments:
                    if self._is_dimension_text_pulled_out(seg, curve):
                        return True
            else:
                if self._is_dimension_text_pulled_out(source, curve):
                    return True
        except Exception:
            pass
        return False

    def _dimension_attempt(self, source, mapped):
        keys = [stable_reference(reference, self.target_doc) for reference in mapped]
        if len(set(keys)) != len(keys):
            raise AnnotationMatchError("Different source references map to the same target reference.")
        attempt = SubTransaction(self.target_doc)
        try:
            attempt.Start()
            refs = ReferenceArray()
            for reference in mapped:
                refs.Append(reference)
            line = source.Curve.CreateTransformed(self.transform)
            target = self.target_doc.Create.NewDimension(self.target_view, line, refs, self.target_type(source))
            if target is None:
                raise AnnotationMatchError("NewDimension returned no element.")
            if not target.IsValid:
                raise AnnotationMatchError("NewDimension returned IsValid=false.")
            if self.allow_unresolved or self._accept_unresolved or target.AreReferencesAvailable:
                if self._has_adjusted_dimension_text(source):
                    self.target_doc.Regenerate()
                if attempt.Commit() != TransactionStatus.Committed:
                    raise AnnotationMatchError("Revit did not commit the dimension attempt.")
                return target
            self.target_doc.Regenerate()
            if not target.AreReferencesAvailable:
                prototype_id = target.Id
                resolved = target.References
                replacement = self.target_doc.Create.NewDimension(
                    self.target_view, line, resolved, self.target_type(source))
                self.target_doc.Regenerate()
                if replacement is None or not replacement.IsValid:
                    raise AnnotationMatchError("Reference read-back retry did not create a valid dimension.")
                unresolved = False
                if not replacement.AreReferencesAvailable:
                    if not (self._accept_unresolved and self._dimension_is_drawn(replacement)):
                        raise AnnotationMatchError("NewDimension returned AreReferencesAvailable=false (IsValid=true), "
                                                   "including the reference read-back retry.")
                    unresolved = True
                self.target_doc.Delete(prototype_id)
                self.target_doc.Regenerate()
                target = self.target_doc.GetElement(replacement.Id)
                if target is None or not target.IsValid or (not unresolved and not target.AreReferencesAvailable):
                    raise AnnotationMatchError("The replacement dimension did not survive temporary-dimension cleanup.")
                if unresolved:
                    self.unresolved_kept = True
            if attempt.Commit() != TransactionStatus.Committed:
                raise AnnotationMatchError("Revit did not commit the dimension attempt.")
            return target
        finally:
            try:
                if attempt.GetStatus() == TransactionStatus.Started:
                    attempt.RollBack()
            finally:
                attempt.Dispose()

    def _dimension_is_drawn(self, dimension):
        try:
            return bool(dimension.IsValid and dimension.References.Size >= 2
                        and dimension.get_BoundingBox(self.target_view) is not None)
        except OperationCanceledException:
            raise
        except Exception:
            return False

    def _face_outline_references(self, host_reference, direction):
        if host_reference.ElementReferenceType != ElementReferenceType.REFERENCE_TYPE_SURFACE:
            return []
        if id_value(host_reference.LinkedElementId) >= 0:
            link = self.target_doc.GetElement(host_reference.ElementId)
            context = ModelContext(self.target_doc, link)
            owner = context.doc.GetElement(host_reference.LinkedElementId)
            reference = host_reference.CreateReferenceInLink()
        else:
            context = ModelContext(self.target_doc)
            owner = self.target_doc.GetElement(host_reference.ElementId)
            reference = host_reference
        if owner is None:
            return []
        data = self._geometry_variants(context, owner, self.target_view)
        key = stable_reference(reference, context.doc)
        faces = [f for f in data["faces"] if stable_reference(f[0], context.doc) == key]
        if len(faces) != 1 or faces[0][3] is None:
            return []
        face = faces[0]
        normal = context.transform.OfVector(face[2]).Normalize()
        direction = direction.Normalize()
        view_normal = self.target_view.ViewDirection.Normalize()
        if not self._parallel(normal, direction) or abs(direction.DotProduct(view_normal)) > 1e-4:
            return []
        choices = {}
        for candidate, (a, b), endpoints in data["lines"]:
            if candidate.ElementReferenceType != ElementReferenceType.REFERENCE_TYPE_LINEAR:
                continue
            if not any(min(max(a.DistanceTo(c), b.DistanceTo(d)), max(a.DistanceTo(d), b.DistanceTo(c)))
                       <= self.reference_tolerance * 2.0 for c, d in face[3][1]):
                continue
            host_a, host_b = context.transform.OfPoint(a), context.transform.OfPoint(b)
            if host_a.DistanceTo(host_b) <= self.reference_tolerance:
                continue
            tangent = host_b.Subtract(host_a).Normalize()
            if abs(tangent.DotProduct(direction)) > 1e-3 or abs(tangent.DotProduct(view_normal)) > 1e-3:
                continue
            wrapped = context.wrap(candidate)
            depth = host_a.Add(host_b).Multiply(0.5).Subtract(self.target_view.Origin).DotProduct(view_normal)
            choices[stable_reference(wrapped, self.target_doc)] = (depth, wrapped)
        ordered = sorted(choices.items(), key=lambda item: (-item[1][0], item[0]))
        return [item[1][1] for item in ordered]

    def _outline_reference_sets(self, source, mapped):
        direction = self.transform.OfVector(source.Curve.Direction).Normalize()
        choices = [self._face_outline_references(reference, direction) or [reference] for reference in mapped]
        original = tuple(stable_reference(r, self.target_doc) for r in mapped)
        seen = set([original])
        for rank in (0, 1, -1):
            refs = [items[rank if rank < len(items) else -1] for items in choices]
            keys = tuple(stable_reference(r, self.target_doc) for r in refs)
            if keys not in seen:
                seen.add(keys)
                yield refs

    def _coplanar_family_reference(self, host_reference):
        if id_value(host_reference.LinkedElementId) >= 0:
            link = self.target_doc.GetElement(host_reference.ElementId)
            context = ModelContext(self.target_doc, link)
            owner = context.doc.GetElement(host_reference.LinkedElementId)
            reference = host_reference.CreateReferenceInLink()
        else:
            context = ModelContext(self.target_doc)
            owner = self.target_doc.GetElement(host_reference.ElementId)
            reference = host_reference
        if not isinstance(owner, FamilyInstance) or reference.ElementReferenceType != ElementReferenceType.REFERENCE_TYPE_SURFACE:
            return host_reference
        key = stable_reference(reference, context.doc)
        faces = [f for f in self._geometry_variants(context, owner, self.target_view)["faces"]
                 if stable_reference(f[0], context.doc) == key]
        if len(faces) != 1:
            return host_reference
        face = faces[0]
        candidates = {}
        for kind in (FamilyInstanceReferenceType.Left, FamilyInstanceReferenceType.CenterLeftRight,
                     FamilyInstanceReferenceType.Right, FamilyInstanceReferenceType.Front,
                     FamilyInstanceReferenceType.CenterFrontBack, FamilyInstanceReferenceType.Back,
                     FamilyInstanceReferenceType.Bottom, FamilyInstanceReferenceType.CenterElevation,
                     FamilyInstanceReferenceType.Top, FamilyInstanceReferenceType.StrongReference,
                     FamilyInstanceReferenceType.WeakReference):
            try:
                for candidate in owner.GetReferences(kind) or []:
                    candidate_key = stable_reference(candidate, context.doc)
                    if candidate_key != key and candidate.ElementReferenceType == ElementReferenceType.REFERENCE_TYPE_SURFACE:
                        candidates[candidate_key] = candidate
            except Exception:
                pass
        matches = []
        for candidate in candidates.values():
            plane, error = self._reference_plane(context, owner, candidate)
            if plane is None:
                continue
            if (self._parallel(face[2], plane[1]) and
                    abs(face[1].Subtract(plane[0]).DotProduct(plane[1])) <= self.reference_tolerance * 2.0):
                matches.append(candidate)
        if len(matches) == 1:
            return context.wrap(matches[0])
        return host_reference

    def create_dimension(self, source, mapped_references=None, strict_references=False):
        self.dimension_reference_map = []
        if self.mra_dimension_ids is None:
            self.mra_dimension_ids = set(id_value(mra.DimensionId) for mra in
                FilteredElementCollector(self.source_doc).OfClass(MultiReferenceAnnotation))
        if id_value(source.Id) in self.mra_dimension_ids:
            raise AnnotationMatchError("Multi-reference annotations must be placed with their dedicated Revit tool.")
        if (not isinstance(source.Curve, Line)
                or source.DimensionType.StyleType not in (DimensionStyleType.Linear, DimensionStyleType.LinearFixed)):
            raise AnnotationMatchError("Only linear dimensions and chains are rebuilt.")
        references = list(source.References)
        if len(references) < 2:
            raise AnnotationMatchError("The source dimension has fewer than two references.")
        mapped = ([self.map_reference(reference) for reference in references]
                  if mapped_references is None else list(mapped_references))
        if len(mapped) != len(references):
            raise AnnotationMatchError("Target references count mismatch.")
        try:
            target = self._dimension_attempt(source, mapped)
        except AnnotationMatchError as first_error:
            if strict_references:
                raise
            target = None
            errors = ["Primary: {}".format(first_error)]
            alternate = [self._coplanar_family_reference(reference) for reference in mapped]
            keys = [stable_reference(r, self.target_doc) for r in mapped]
            alternate_keys = [stable_reference(r, self.target_doc) for r in alternate]
            if alternate_keys != keys:
                try:
                    target = self._dimension_attempt(source, alternate)
                    mapped = alternate
                except AnnotationMatchError as second_error:
                    errors.append("Family-plane retry: {}".format(second_error))
            if target is None:
                for index, edge_refs in enumerate(self._outline_reference_sets(source, mapped)):
                    try:
                        target = self._dimension_attempt(source, edge_refs)
                        mapped = edge_refs
                        break
                    except AnnotationMatchError as edge_error:
                        errors.append("Outline-edge retry {}: {}".format(index + 1, edge_error))
            if target is None and self.allow_unresolved:
                self._accept_unresolved = True
                try:
                    target = self._dimension_attempt(source, mapped)
                except AnnotationMatchError as last_error:
                    errors.append("Keep-unconfirmed retry: {}".format(last_error))
                finally:
                    self._accept_unresolved = False
            if target is None:
                raise AnnotationMatchError("\n".join(errors))
        self.dimension_reference_map = [(stable_reference(a, self.source_doc), stable_reference(b, self.target_doc))
                                        for a, b in zip(references, mapped)]
        if source.NumberOfSegments:
            source_segments, target_segments = list(source.Segments), list(target.Segments)
            if len(source_segments) == len(target_segments):
                try:
                    src_dir = self.transform.OfVector(source.Curve.Direction).Normalize()
                    s_ordered = sorted(source_segments, key=lambda seg: self.transform.OfPoint(seg.Origin).DotProduct(src_dir))
                    t_ordered = sorted(target_segments, key=lambda seg: seg.Origin.DotProduct(src_dir))
                    for s_seg, t_seg in zip(s_ordered, t_ordered):
                        self._dimension_text(s_seg, t_seg, source.Curve)
                except Exception:
                    for s_seg, t_seg in zip(source_segments, target_segments):
                        self._dimension_text(s_seg, t_seg, source.Curve)
        else:
            self._dimension_text(source, target, source.Curve)
        return target

    def _tag_layout(self, source, target, source_refs=None, target_refs=None):
        target.TagOrientation = source.TagOrientation
        target.TagHeadPosition = self.transform.OfPoint(source.TagHeadPosition)
        if source.HasLeader:
            target.HasLeader = True
            if isinstance(source, IndependentTag):
                condition = source.LeaderEndCondition
                if target.CanLeaderEndConditionBeAssigned(condition):
                    target.LeaderEndCondition = condition
                s_list = source_refs or [tk_tag_reference(source)]
                t_list = target_refs or [tk_tag_reference(target)]
                for s_ref, t_ref in zip(s_list, t_list):
                    try:
                        if condition == LeaderEndCondition.Free:
                            tk_leader_set(target, "End", self.transform.OfPoint(tk_leader_get(source, "End", s_ref)), t_ref)
                        if tk_has_elbow(source, s_ref):
                            tk_leader_set(target, "Elbow", self.transform.OfPoint(tk_leader_get(source, "Elbow", s_ref)), t_ref)
                    except Exception:
                        pass
            else:
                try:
                    tk_leader_set(target, "End", self.transform.OfPoint(tk_leader_get(source, "End")))
                    if tk_has_elbow(source):
                        tk_leader_set(target, "Elbow", self.transform.OfPoint(tk_leader_get(source, "Elbow")))
                except Exception:
                    pass

    def create_tag(self, source):
        if id_value(source.MultiReferenceAnnotationId) >= 0:
            raise AnnotationMatchError("A multi-reference annotation tag cannot be rebuilt independently.")
        src_refs = tk_tag_references(source)
        if not src_refs:
            raise AnnotationMatchError("Tag has no references.")
        mapped_refs = [self.map_reference(r) for r in src_refs]
        target = IndependentTag.Create(self.target_doc, self.target_type(source).Id,
            self.target_view.Id, mapped_refs[0], bool(source.HasLeader), source.TagOrientation,
            self.transform.OfPoint(source.TagHeadPosition))
        if len(mapped_refs) > 1 and hasattr(target, "AddReferences"):
            try:
                target.AddReferences(List[Reference](mapped_refs[1:]))
            except Exception:
                pass
        self.target_doc.Regenerate()
        if target is None or target.IsOrphaned:
            raise AnnotationMatchError("Revit created a tag without a valid target host.")
        self._tag_layout(source, target, src_refs, tk_tag_references(target))
        return target

    def create_room_tag(self, source):
        if self.target_view.ViewType not in (ViewType.FloorPlan, ViewType.CeilingPlan, ViewType.EngineeringPlan):
            raise AnnotationMatchError("Room tags are rebuilt on plan views.")
        room_id = source.TaggedRoomId
        if id_value(room_id.LinkInstanceId) >= 0:
            context = ModelContext(self.source_doc, self.source_doc.GetElement(room_id.LinkInstanceId))
            room = context.doc.GetElement(room_id.LinkedElementId)
        else:
            context = ModelContext(self.source_doc)
            room = context.doc.GetElement(room_id.HostElementId)
        if room is None:
            raise AnnotationMatchError("The source room is unavailable.")
        target_context, target_room = self.match_owner(context, room)
        linked_id = (LinkElementId(target_context.link.Id, target_room.Id) if target_context.link is not None
                     else LinkElementId(target_room.Id))
        point = self.transform.OfPoint(source.TagHeadPosition)
        target = self.target_doc.Create.NewRoomTag(linked_id, UV(point.X, point.Y), self.target_view.Id)
        if target is None:
            raise AnnotationMatchError("Revit could not create a room tag for this target room.")
        target.ChangeTypeId(self.target_type(source).Id)
        self._tag_layout(source, target)
        self.target_doc.Regenerate()
        return target

    def create(self, element):
        self.bindings, self.notes = [], []
        if isinstance(element, Dimension):
            result = self.create_dimension(element)
        elif isinstance(element, IndependentTag):
            result = self.create_tag(element)
        elif isinstance(element, RoomTag):
            result = self.create_room_tag(element)
        else:
            raise AnnotationMatchError("Unsupported spatial tag type.")
        if result.OwnerViewId != self.target_view.Id:
            raise AnnotationMatchError("The annotation was not created in the requested view.")
        return result


def view_basis_transform(source_view, target_view, source_anchor, target_anchor):
    """Rigid 3D transform mapping source_view's (Right, Up, ViewDir) basis at source_anchor
    to target_view's (Right, Up, ViewDir) basis at target_anchor. Always reflection-free and in-plane."""
    rs = source_view.RightDirection.Normalize()
    us = source_view.UpDirection.Normalize()
    ns = source_view.ViewDirection.Normalize()
    rt = target_view.RightDirection.Normalize()
    ut = target_view.UpDirection.Normalize()
    nt = target_view.ViewDirection.Normalize()

    tr_src = Transform.Identity
    tr_src.BasisX, tr_src.BasisY, tr_src.BasisZ = rs, us, ns
    tr_src.Origin = source_anchor

    tr_dst = Transform.Identity
    tr_dst.BasisX, tr_dst.BasisY, tr_dst.BasisZ = rt, ut, nt
    tr_dst.Origin = target_anchor

    return tr_dst.Multiply(tr_src.Inverse)


def view_stone_transform(source_elems, target_elems, source_view, target_view, fallback=None):
    try:
        sc = center(source_elems if isinstance(source_elems, (list, tuple)) else [source_elems])
        tc = center(target_elems if isinstance(target_elems, (list, tuple)) else [target_elems])
        return view_basis_transform(source_view, target_view, sc, tc)
    except Exception:
        return fallback or Transform.Identity


class SheetViewRebuilder(AnnotationRebuilder):
    """Rebuilds annotations from source_view to target_view using explicit view-local stone pairing
    with automatic fallback to view-relative geometric matching."""
    def __init__(self, source_view, target_view, transform, mapping, shared_caches=None):
        AnnotationRebuilder.__init__(self, doc, source_view, doc, target_view, transform, 25.0, False, 150.0)
        self.mapping = mapping
        self.blocked_source_uids = (shared_caches.get('blocked_source_uids') or set()) if isinstance(shared_caches, dict) else set()
        if isinstance(shared_caches, dict):
            self.face_cache = shared_caches.setdefault('face_cache', {})
            self.reference_plane_cache = shared_caches.setdefault('reference_plane_cache', {})
            if 'mra_dimension_ids' in shared_caches:
                self.mra_dimension_ids = shared_caches['mra_dimension_ids']
            else:
                self.mra_dimension_ids = set(id_value(mra.DimensionId) for mra in
                    FilteredElementCollector(doc).OfClass(MultiReferenceAnnotation))
                shared_caches['mra_dimension_ids'] = self.mra_dimension_ids

    def match_owner(self, context, source):
        if context.link is None and eid(source) in self.copied_owners:
            return self.contexts[0], self.copied_owners[eid(source)]
        if context.link is None and source.UniqueId in self.mapping:
            return self.contexts[0], self.mapping[source.UniqueId]
        if context.link is None and source.UniqueId in getattr(self, 'blocked_source_uids', set()):
            raise AnnotationMatchError(u'Камінь еталона (ID {}) пропущено (без пари) — анотацію пропущено.'.format(eid(source)))
        return AnnotationRebuilder.match_owner(self, context, source)

    def _family_axis_signs(self, source, source_context, target, target_context):
        if source.UniqueId in self.mapping and isinstance(source, FamilyInstance) and isinstance(target, FamilyInstance):
            saved = self.transform
            try:
                self.transform = view_stone_transform(source, target, self.source_view, self.target_view, saved)
                return AnnotationRebuilder._family_axis_signs(self, source, source_context, target, target_context)
            finally:
                self.transform = saved
        return AnnotationRebuilder._family_axis_signs(self, source, source_context, target, target_context)

    def _reference_transform(self, source_context, source, target_context, target):
        if source_context.link is None and source.UniqueId in self.mapping:
            return view_stone_transform(source, target, self.source_view, self.target_view, self.transform)
        return AnnotationRebuilder._reference_transform(self, source_context, source, target_context, target)


def view_annotation_transform(item, source_stones, mapping, fallback, source_view, target_view):
    hosts = []
    if isinstance(item, Dimension):
        for r in item.References:
            try:
                h = doc.GetElement(r.ElementId)
                if h is not None and h.UniqueId in mapping:
                    hosts.append(h)
            except Exception:
                pass
    elif isinstance(item, IndependentTag):
        for r in tk_tag_references(item):
            try:
                h = doc.GetElement(r.ElementId)
                if h is not None and h.UniqueId in mapping:
                    hosts.append(h)
            except Exception:
                pass
    if hosts:
        unique_hosts = []
        seen_ids = set()
        for h in hosts:
            if eid(h) not in seen_ids:
                seen_ids.add(eid(h))
                unique_hosts.append(h)
        target_hosts = [mapping[h.UniqueId] for h in unique_hosts]
        return view_stone_transform(unique_hosts, target_hosts, source_view, target_view, fallback)
    if len(source_stones) == 1 and source_stones[0].UniqueId in mapping:
        s0 = source_stones[0]
        return view_stone_transform(s0, mapping[s0.UniqueId], source_view, target_view, fallback)
    if source_stones:
        try:
            box = item.get_BoundingBox(source_view)
            if box is not None:
                point = box.Transform.OfPoint(box.Min.Add(box.Max).Multiply(0.5))
                rs = source_view.RightDirection.Normalize()
                us = source_view.UpDirection.Normalize()
                pu, pv = point.DotProduct(rs), point.DotProduct(us)
                best_s = None
                best_d = None
                for s in source_stones:
                    if s.UniqueId not in mapping:
                        continue
                    c = center([s])
                    d = math.hypot(pu - c.DotProduct(rs), pv - c.DotProduct(us))
                    if best_d is None or d < best_d:
                        best_d, best_s = d, s
                if best_s is not None:
                    return view_stone_transform(best_s, mapping[best_s.UniqueId], source_view, target_view, fallback)
        except Exception:
            pass
    return fallback


_WALL_LETTER_RE = re.compile(r'WALL\s*"?([A-Za-z]{1,3})"?(?![A-Za-z0-9])', re.I)


def _view_letter(view):
    texts = []
    try:
        param = view.get_Parameter(BuiltInParameter.VIEW_DESCRIPTION)
        if param is not None and param.AsString():
            texts.append(param.AsString())
    except Exception:
        pass
    texts.append(title(view) or u'')
    for text in texts:
        found = _WALL_LETTER_RE.search(text)
        if found:
            return found.group(1).upper()
    return None


def _view_kind_bucket(view):
    if isinstance(view, DB.ViewPlan):
        return "plan"
    if is_section_like(view):
        return "section_like"
    if isinstance(view, DB.View3D):
        return "3d"
    return str(view.ViewType)


def pair_sheet_viewports(source_sheet, target_sheet):
    """Pairs (source_port, source_view) with (target_port, target_view) by 2D sheet layout,
    row/column structure, view kind, and wall letter."""
    src_slots = sheet_view_slots(source_sheet)
    dst_slots = sheet_view_slots(target_sheet)
    if not src_slots or not dst_slots:
        return [], [v for p, v in src_slots], [v for p, v in dst_slots]

    def slot_info(slots):
        xs = [p.GetBoxCenter().X for p, v in slots]
        ys = [p.GetBoxCenter().Y for p, v in slots]
        x0, x1 = min(xs), max(xs)
        y0, y1 = min(ys), max(ys)
        dx = max(x1 - x0, 0.05)
        dy = max(y1 - y0, 0.05)
        out = []
        for idx, (p, v) in enumerate(slots):
            c = p.GetBoxCenter()
            b = p.GetBoxOutline()
            w = abs(b.MaximumPoint.X - b.MinimumPoint.X)
            h = abs(b.MaximumPoint.Y - b.MinimumPoint.Y)
            out.append({
                "idx": idx, "port": p, "view": v,
                "x": c.X, "y": c.Y,
                "nx": (c.X - x0) / dx if len(slots) > 1 else 0.5,
                "ny": (c.Y - y0) / dy if len(slots) > 1 else 0.5,
                "w": w, "h": h,
                "kind": _view_kind_bucket(v),
                "letter": _view_letter(v),
            })
        return out

    s_info = slot_info(src_slots)
    t_info = slot_info(dst_slots)

    candidates = []
    for s in s_info:
        for t in t_info:
            if s["kind"] != t["kind"]:
                continue
            dist_abs = math.hypot(s["x"] - t["x"], s["y"] - t["y"])
            dist_norm = math.hypot(s["nx"] - t["nx"], s["ny"] - t["ny"])
            size_diff = math.hypot(s["w"] - t["w"], s["h"] - t["h"])
            cost = min(dist_abs, dist_norm * 1.5) + 0.35 * size_diff
            if s["letter"] and t["letter"]:
                if s["letter"] == t["letter"]:
                    cost -= 0.15
                else:
                    cost += 0.35
            candidates.append((cost, s["idx"], t["idx"]))

    candidates.sort(key=lambda item: item[0])
    used_s, used_t = set(), set()
    paired = []
    for cost, si, ti in candidates:
        if si not in used_s and ti not in used_t:
            used_s.add(si)
            used_t.add(ti)
            paired.append((src_slots[si][0], src_slots[si][1], dst_slots[ti][0], dst_slots[ti][1]))

    # Sort paired viewports top-to-bottom, left-to-right on the sheet
    paired.sort(key=lambda row: (-round(row[0].GetBoxCenter().Y, 1), round(row[0].GetBoxCenter().X, 1)))
    unmatched_s = [src_slots[i][1] for i in range(len(src_slots)) if i not in used_s]
    unmatched_t = [dst_slots[i][1] for i in range(len(dst_slots)) if i not in used_t]
    return paired, unmatched_s, unmatched_t


def collect_view_model_elements(view, include_referenced_from=None):
    """Collects visible model elements in `view` (plus any hosts referenced by annotations in `include_referenced_from`)."""
    found = {}
    try:
        for el in FilteredElementCollector(doc, view.Id).WhereElementIsNotElementType():
            try:
                if el is None or el.Category is None or el.Category.CategoryType != DB.CategoryType.Model:
                    continue
                if id_value(el.OwnerViewId) != -1 or isinstance(el, RevitLinkInstance):
                    continue
                if isinstance(el, (DB.View, DB.ElevationMarker)):
                    continue
                bb = el.get_BoundingBox(None)
                if bb is None:
                    continue
                found[el.UniqueId] = el
            except Exception:
                continue
    except Exception:
        pass
    if include_referenced_from is not None:
        for item in owned(include_referenced_from):
            refs = []
            try:
                if isinstance(item, Dimension):
                    refs = list(item.References)
                elif isinstance(item, IndependentTag):
                    refs = tk_tag_references(item)
            except Exception:
                refs = []
            for r in refs:
                try:
                    if id_value(r.LinkedElementId) >= 0:
                        continue
                    host = doc.GetElement(r.ElementId)
                    if host is not None and host.Category is not None and host.Category.CategoryType == DB.CategoryType.Model:
                        if id_value(host.OwnerViewId) == -1 and host.get_BoundingBox(None) is not None:
                            found[host.UniqueId] = host
                except Exception:
                    pass
    return list(found.values())


def pair_elements_in_view(source_view, target_view):
    """Pairs model elements visible in `source_view` with their counterparts in `target_view`
    using 2D view-plane bounding boxes (both absolute offset from view content center and normalized [0..1] coordinates),
    element sizes, categories, and Mark/role suffixes.
    Returns (mapping_dict {source_uid: target_elem}, source_elements, target_elements, transform)."""
    src_all = collect_view_model_elements(source_view, include_referenced_from=source_view)
    dst_all = collect_view_model_elements(target_view)

    # Identify which categories are referenced by annotations in source_view
    ref_cat_ids = set()
    ref_uids = set()
    for item in owned(source_view):
        refs = []
        try:
            if isinstance(item, Dimension):
                refs = list(item.References)
            elif isinstance(item, IndependentTag):
                refs = tk_tag_references(item)
        except Exception:
            refs = []
        for r in refs:
            try:
                host = doc.GetElement(r.ElementId)
                if host is not None and host.Category is not None:
                    ref_cat_ids.add(id_value(host.Category.Id))
                    ref_uids.add(host.UniqueId)
            except Exception:
                pass

    def measure_in_view(elements, view):
        r_axis = view.RightDirection.Normalize()
        u_axis = view.UpDirection.Normalize()
        n_axis = view.ViewDirection.Normalize()
        records = []
        for el in elements:
            try:
                bb = el.get_BoundingBox(None)
                if bb is None:
                    continue
                pts = box_points(bb)
                us = [p.DotProduct(r_axis) for p in pts]
                vs = [p.DotProduct(u_axis) for p in pts]
                ns = [p.DotProduct(n_axis) for p in pts]
                u0, u1 = min(us), max(us)
                v0, v1 = min(vs), max(vs)
                n0, n1 = min(ns), max(ns)
                cat_id = id_value(el.Category.Id) if el.Category else -1
                m = mark(el)
                k = role(m) or stone_key(el) or u""
                records.append({
                    "el": el, "uid": el.UniqueId, "cat_id": cat_id,
                    "fam": owner_signature(el)[2],
                    "u0": u0, "u1": u1, "v0": v0, "v1": v1, "n0": n0, "n1": n1,
                    "uc": 0.5 * (u0 + u1), "vc": 0.5 * (v0 + v1), "nc": 0.5 * (n0 + n1),
                    "du": u1 - u0, "dv": v1 - v0, "dn": n1 - n0,
                    "role": k.strip().upper(), "mark": m.strip(),
                    "referenced": el.UniqueId in ref_uids,
                })
            except Exception:
                continue
        return records

    s_recs = measure_in_view(src_all, source_view)
    t_recs = measure_in_view(dst_all, target_view)
    if not s_recs or not t_recs:
        tr = view_basis_transform(source_view, target_view, source_view.Origin, target_view.Origin)
        return {}, src_all, dst_all, tr

    # Compute the reference bounding frame in view space from referenced categories (or all model elements)
    s_anchor_recs = [r for r in s_recs if not ref_cat_ids or r["cat_id"] in ref_cat_ids] or s_recs
    t_anchor_recs = [r for r in t_recs if not ref_cat_ids or r["cat_id"] in ref_cat_ids] or t_recs

    s_u0, s_u1 = min(r["u0"] for r in s_anchor_recs), max(r["u1"] for r in s_anchor_recs)
    s_v0, s_v1 = min(r["v0"] for r in s_anchor_recs), max(r["v1"] for r in s_anchor_recs)
    s_uc, s_vc = 0.5 * (s_u0 + s_u1), 0.5 * (s_v0 + s_v1)
    s_span_u, s_span_v = max(s_u1 - s_u0, 0.05), max(s_v1 - s_v0, 0.05)

    t_u0, t_u1 = min(r["u0"] for r in t_anchor_recs), max(r["u1"] for r in t_anchor_recs)
    t_v0, t_v1 = min(r["v0"] for r in t_anchor_recs), max(r["v1"] for r in t_anchor_recs)
    t_uc, t_vc = 0.5 * (t_u0 + t_u1), 0.5 * (t_v0 + t_v1)
    t_span_u, t_span_v = max(t_u1 - t_u0, 0.05), max(t_v1 - t_v0, 0.05)
    avg_span = 0.5 * (s_span_u + s_span_v)

    pairs = []
    for s in s_recs:
        s_nu = (s["uc"] - s_u0) / s_span_u
        s_nv = (s["vc"] - s_v0) / s_span_v
        for t in t_recs:
            if s["cat_id"] != t["cat_id"]:
                continue
            d_abs = math.hypot((s["uc"] - s_uc) - (t["uc"] - t_uc), (s["vc"] - s_vc) - (t["vc"] - t_vc))
            t_nu = (t["uc"] - t_u0) / t_span_u
            t_nv = (t["vc"] - t_v0) / t_span_v
            d_norm = math.hypot(s_nu - t_nu, s_nv - t_nv) * avg_span
            d_size = math.hypot(s["du"] - t["du"], s["dv"] - t["dv"])
            pos_err = min(d_abs, d_norm)
            if pos_err > max(avg_span * 0.75, 4.0):
                continue
            cost = pos_err + 0.45 * d_size
            if s["fam"] and t["fam"] and s["fam"] == t["fam"]:
                cost -= 0.05
            if s["role"] and t["role"] and s["role"] == t["role"]:
                cost -= 0.25
            if s["referenced"]:
                cost -= 0.02
            pairs.append((cost, s["uid"], t["uid"], s["el"], t["el"]))

    pairs.sort(key=lambda item: item[0])
    mapping = {}
    used_t = set()
    paired_s_els, paired_t_els = [], []
    for cost, s_uid, t_uid, s_el, t_el in pairs:
        if s_uid not in mapping and t_uid not in used_t:
            mapping[s_uid] = t_el
            used_t.add(t_uid)
            if s_uid in ref_uids or not ref_uids:
                paired_s_els.append(s_el)
                paired_t_els.append(t_el)

    anchor_s = paired_s_els or [r["el"] for r in s_anchor_recs]
    anchor_t = paired_t_els or [r["el"] for r in t_anchor_recs]
    view_tr = view_stone_transform(anchor_s, anchor_t, source_view, target_view)
    return mapping, anchor_s, anchor_t, view_tr


def transfer_view_annotations(source_view, target_view, mapping, subset, view_tr, pairs, copy_opts,
                              notes, omissions, phase='all', deferred=None, copies=None, shared_caches=None):
    """Transfers annotations from `source_view` to `target_view` using `SheetViewRebuilder`."""
    if isinstance(source_view, DB.View3D):
        return ({} if copies is None else copies), {'dims': 0, 'tags': 0, 'details': 0}

    ref_ids = set()
    try:
        ref_ids = set(id_value(i) for i in list(source_view.GetReferenceCallouts()) + list(source_view.GetReferenceSections()))
    except Exception:
        pass

    existing = owned(source_view)
    order = sorted(existing, key=lambda e: 1 if isinstance(e, (Dimension, IndependentTag)) else 0)
    if not copy_opts.get('dimensions', True):
        order = [e for e in order if not isinstance(e, Dimension)]
    if not copy_opts.get('tags', True):
        order = [e for e in order if not isinstance(e, (IndependentTag, RoomTag))]
    if not copy_opts.get('details', True):
        order = [e for e in order if isinstance(e, (Dimension, IndependentTag, RoomTag))]

    copies = {} if copies is None else copies
    marker_categories = set(int(getattr(BuiltInCategory, name))
                            for name in ('OST_Viewers', 'OST_Sections', 'OST_Elev', 'OST_Callouts', 'OST_ReferenceViewer')
                            if hasattr(BuiltInCategory, name))
    target_fps = collect_existing_fingerprints(doc, target_view)
    engine = None
    counts = {'dims': 0, 'tags': 0, 'details': 0}

    for item in order:
        if phase == 'main' and isinstance(item, Dimension):
            if deferred is not None:
                deferred.append(item)
            continue
        if phase == 'dims' and not isinstance(item, Dimension):
            continue
        if eid(item) in ref_ids or isinstance(item, View) or (item.Category and id_value(item.Category.Id) in marker_categories):
            continue
        if item.GetType().Name in ('SketchPlane', 'ViewFamilyType', 'ExtentElem'):
            continue
        if not isinstance(item, (TextNote, Dimension, IndependentTag, RoomTag, CurveElement, DB.FilledRegion, FamilyInstance)):
            continue

        sub = SubTransaction(doc)
        try:
            sub.Start()
            tr = view_annotation_transform(item, subset, mapping, view_tr, source_view, target_view)
            if engine is None:
                engine = SheetViewRebuilder(source_view, target_view, tr, mapping, shared_caches=shared_caches)
                engine.allow_unresolved = True
            else:
                engine.transform = tr
            engine.copied_owners.update(copies)

            if isinstance(item, (Dimension, IndependentTag, RoomTag)):
                created = engine.create(item)
                notes.extend(engine.notes)
                fp = element_fingerprint(created, target_view)
                if fp is not None and fp in target_fps:
                    sub.RollBack()
                    continue
                if fp is not None:
                    target_fps.add(fp)
                ids = [created.Id]
                if isinstance(item, Dimension):
                    counts['dims'] += 1
                else:
                    counts['tags'] += 1
            else:
                additional = tr.Multiply(ElementTransformUtils.GetTransformFromViewToView(source_view, target_view).Inverse)
                additional = in_plane_transform(additional, target_view)
                opts = CopyPasteOptions()
                try:
                    ids = list(ElementTransformUtils.CopyElements(source_view, List[ElementId]([item.Id]), target_view, additional, opts))
                finally:
                    opts.Dispose()
                same = [doc.GetElement(i) for i in ids if doc.GetElement(i) is not None and doc.GetElement(i).GetType() == item.GetType()]
                if len(same) == 1:
                    fp = element_fingerprint(same[0], target_view)
                    if fp is not None and fp in target_fps:
                        sub.RollBack()
                        continue
                    if fp is not None:
                        target_fps.add(fp)
                    copies[eid(item)] = same[0]
                counts['details'] += 1

            for ident in ids:
                created = doc.GetElement(ident)
                if created is None:
                    continue
                if isinstance(created, TextNote) and pairs:
                    new_txt = replace_text(created.Text, pairs)
                    if new_txt != created.Text:
                        created.Text = new_txt
                copy_strings(created, created, pairs, notes)
                if created.GetType() == item.GetType():
                    align_annotation_glyph(item, created, source_view, target_view)

            if sub.Commit() != TransactionStatus.Committed:
                raise ValueError('Revit rolled back the annotation.')
        except (RegenerationFailedException, ModificationForbiddenException, Cancelled, OperationCanceledException):
            raise
        except Exception as exc:
            if sub.GetStatus() == TransactionStatus.Started:
                sub.RollBack()
            if phase == 'main' and isinstance(item, Dimension) and deferred is not None:
                deferred.append(item)
            else:
                copies.pop(eid(item), None)
                omissions.append(u'{} → {} / {} ID {}: {}'.format(
                    title(source_view), title(target_view), item.GetType().Name, eid(item), err_text(exc).split('\n')[0]))
        finally:
            if sub.GetStatus() == TransactionStatus.Started:
                sub.RollBack()
            sub.Dispose()
    return copies, counts


def clear_view_annotations_for_paste(target_view, copy_opts):
    """Removes existing 2D annotations in `target_view` before pasting fresh ones from `source_view`."""
    if isinstance(target_view, DB.View3D):
        return 0
    ref_ids = set()
    try:
        ref_ids = set(id_value(i) for i in list(target_view.GetReferenceCallouts()) + list(target_view.GetReferenceSections()))
    except Exception:
        pass
    marker_categories = set(int(getattr(BuiltInCategory, name))
                            for name in ('OST_Viewers', 'OST_Sections', 'OST_Elev', 'OST_Callouts', 'OST_ReferenceViewer')
                            if hasattr(BuiltInCategory, name))
    to_delete = []
    for item in owned(target_view):
        try:
            if eid(item) in ref_ids or isinstance(item, View):
                continue
            if item.Category and id_value(item.Category.Id) in marker_categories:
                continue
            if item.GetType().Name in ('SketchPlane', 'ViewFamilyType', 'ExtentElem'):
                continue
            if isinstance(item, Dimension):
                if copy_opts.get('dimensions', True):
                    to_delete.append(item.Id)
            elif isinstance(item, (IndependentTag, RoomTag)):
                if copy_opts.get('tags', True):
                    to_delete.append(item.Id)
            elif isinstance(item, (TextNote, CurveElement, DB.FilledRegion, FamilyInstance)):
                if copy_opts.get('details', True):
                    to_delete.append(item.Id)
        except Exception:
            continue
    deleted = 0
    for did in to_delete:
        try:
            doc.Delete(did)
            deleted += 1
        except Exception:
            pass
    return deleted


def transfer_sheet_level_annotations(source_sheet, target_sheet, paired_ports, pairs, copy_opts, notes, omissions):
    """Transfers 2D annotations owned directly by `source_sheet` (such as 'WALL \"A\"' text notes, symbols, lines)
    onto `target_sheet`, and syncs viewport types & Title on Sheet AFTER view annotations have been created."""
    copied_sheet_anns = 0

    # 1. First set Title on Sheet (VIEW_DESCRIPTION) and viewport type/rotation
    for src_port, src_view, dst_port, dst_view in paired_ports:
        try:
            src_desc = src_view.get_Parameter(BuiltInParameter.VIEW_DESCRIPTION)
            dst_desc = dst_view.get_Parameter(BuiltInParameter.VIEW_DESCRIPTION)
            if src_desc is not None and dst_desc is not None and not dst_desc.IsReadOnly:
                val = (src_desc.AsString() or u"").strip()
                if val:
                    dst_desc.Set(replace_text(val, pairs))
        except Exception:
            pass
        if copy_opts.get('align_viewports', True):
            try:
                if dst_port.GetTypeId() != src_port.GetTypeId():
                    dst_port.ChangeTypeId(src_port.GetTypeId())
                dst_port.Rotation = src_port.Rotation
            except Exception:
                pass

    # Regenerate so Revit updates the viewport outlines (including newly created view annotations)
    # and activates the viewport title on dst_port before setting BoxCenter and LabelOffset.
    if copy_opts.get('align_viewports', True) and paired_ports:
        doc.Regenerate()
        for src_port, src_view, dst_port, dst_view in paired_ports:
            try:
                dst_port.SetBoxCenter(src_port.GetBoxCenter())
            except Exception:
                pass
        doc.Regenerate()
        for src_port, src_view, dst_port, dst_view in paired_ports:
            try:
                if hasattr(src_port, "LabelOffset") and hasattr(dst_port, "LabelOffset"):
                    src_min = src_port.GetBoxOutline().MinimumPoint
                    dst_min = dst_port.GetBoxOutline().MinimumPoint
                    want_paper = src_min.Add(src_port.LabelOffset)
                    dst_port.LabelOffset = want_paper.Subtract(dst_min)
                    dst_port.LabelLineLength = src_port.LabelLineLength
            except Exception:
                pass

    if not copy_opts.get('sheet_annotations', True):
        return 0

    # 2. Compute sheet shift if viewports were NOT aligned to exact same paper coordinates
    sheet_shift = XYZ(0, 0, 0)
    if paired_ports and not copy_opts.get('align_viewports', True):
        dx = sum(dp.GetBoxCenter().X - sp.GetBoxCenter().X for sp, sv, dp, dv in paired_ports) / len(paired_ports)
        dy = sum(dp.GetBoxCenter().Y - sp.GetBoxCenter().Y for sp, sv, dp, dv in paired_ports) / len(paired_ports)
        sheet_shift = XYZ(dx, dy, 0.0)
    sheet_tr = Transform.CreateTranslation(sheet_shift)

    # 3. Collect sheet-owned annotations (excluding Viewports, Schedules, TitleBlocks)
    existing_fps = collect_existing_fingerprints(doc, target_sheet)
    sheet_owned = [e for e in FilteredElementCollector(doc, source_sheet.Id).WhereElementIsNotElementType()
                   if id_value(e.OwnerViewId) == id_value(source_sheet.Id)]
    to_copy = []
    for el in sheet_owned:
        if isinstance(el, (Viewport, ScheduleSheetInstance, View)):
            continue
        if el.Category is not None and id_value(el.Category.Id) == int(BuiltInCategory.OST_TitleBlocks):
            continue
        if el.GetType().Name in ("GuideGrid", "PanelScheduleSheetInstance", "SketchPlane"):
            continue
        to_copy.append(el)

    ids_set = set(id_value(e.Id) for e in to_copy)
    to_copy = [e for e in to_copy if id_value(e.GroupId) not in ids_set]

    for el in to_copy:
        sub = SubTransaction(doc)
        try:
            sub.Start()
            opts = CopyPasteOptions()
            try:
                new_ids = list(ElementTransformUtils.CopyElements(
                    source_sheet, List[ElementId]([el.Id]), target_sheet, sheet_tr, opts))
            finally:
                opts.Dispose()
            keep = True
            for nid in new_ids:
                created = doc.GetElement(nid)
                if created is None:
                    continue
                if isinstance(created, TextNote) and pairs:
                    new_txt = replace_text(created.Text, pairs)
                    if new_txt != created.Text:
                        created.Text = new_txt
                copy_strings(created, created, pairs, notes)
                fp = element_fingerprint(created, target_sheet)
                if fp is not None and fp in existing_fps:
                    keep = False
                    break
                if fp is not None:
                    existing_fps.add(fp)
            if not keep:
                sub.RollBack()
                continue
            if sub.Commit() == TransactionStatus.Committed:
                copied_sheet_anns += 1
        except Exception as exc:
            if sub.GetStatus() == TransactionStatus.Started:
                sub.RollBack()
            omissions.append(u'Sheet {} / {} ID {}: {}'.format(
                target_sheet.SheetNumber, el.GetType().Name, eid(el), err_text(exc).split('\n')[0]))
        finally:
            if sub.GetStatus() == TransactionStatus.Started:
                sub.RollBack()
            sub.Dispose()
    return copied_sheet_anns


def execute_sheet_annotations_transfer(source_sheet, target_sheets, copy_opts, manual_pairs):
    """Transfers all annotations from `source_sheet` to each sheet in `target_sheets` in one Undo group."""
    notes, omissions = [], []
    summary_rows = []
    total_dims, total_tags, total_details, total_sheet_anns = 0, 0, 0, 0

    try:
        original_active = uidoc.ActiveView
    except Exception:
        original_active = None

    group = TransactionGroup(doc, u'Universal Toolkit: Copy Sheet Annotations')
    group.Start()
    shared_caches = {}
    try:
        for target_sheet in target_sheets:
            paired_ports, un_s, un_t = pair_sheet_viewports(source_sheet, target_sheet)
            if not paired_ports:
                omissions.append(u'{} — {}: не знайдено відповідних видових екранів (viewports).'.format(
                    target_sheet.SheetNumber, target_sheet.Name))
                continue
            if un_s:
                notes.append(u'{}: на листі-еталоні залишилися неспаровані види: {}'.format(
                    target_sheet.SheetNumber, u', '.join(title(v) for v in un_s)))

            # Prepare per-view element pairing and automatic Mark text replacements
            view_jobs = []
            sheet_pairs = list(manual_pairs)
            explicit_old = set(a for a, b in sheet_pairs)
            if source_sheet.SheetNumber != target_sheet.SheetNumber and source_sheet.SheetNumber not in explicit_old:
                sheet_pairs.append((source_sheet.SheetNumber, target_sheet.SheetNumber))
                explicit_old.add(source_sheet.SheetNumber)

            for src_port, src_view, dst_port, dst_view in paired_ports:
                if src_view.Id == dst_view.Id:
                    continue
                mapping, anchor_s, anchor_t, view_tr = pair_elements_in_view(src_view, dst_view)
                for s_uid, t_el in mapping.items():
                    s_el = doc.GetElement(s_uid)
                    if s_el is not None:
                        old_m, new_m = mark(s_el), mark(t_el)
                        if old_m and new_m and old_m != new_m and old_m not in explicit_old:
                            sheet_pairs.append((old_m, new_m))
                            explicit_old.add(old_m)
                view_jobs.append((src_port, src_view, dst_port, dst_view, mapping, anchor_s, view_tr))

            # Phase 1: Sheet annotations, viewport alignment, tags, detail items, and direct dimension attempt
            deferred_dim_jobs = []
            sh_dims, sh_tags, sh_details, sh_anns = 0, 0, 0, 0

            t = Transaction(doc, u'Copy sheet annotations: ' + target_sheet.SheetNumber)
            t.Start()
            try:
                failures = t.GetFailureHandlingOptions()
                failures.SetFailuresPreprocessor(SheetFailuresPreprocessor(notes))
                failures.SetClearAfterRollback(True)
                t.SetFailureHandlingOptions(failures)

                for src_port, src_view, dst_port, dst_view, mapping, anchor_s, view_tr in view_jobs:
                    if copy_opts.get('replace_existing', True):
                        clear_view_annotations_for_paste(dst_view, copy_opts)
                    deferred = []
                    copies, counts = transfer_view_annotations(
                        src_view, dst_view, mapping, anchor_s, view_tr, sheet_pairs, copy_opts,
                        notes, omissions, phase='all', deferred=deferred, shared_caches=shared_caches)
                    sh_dims += counts['dims']
                    sh_tags += counts['tags']
                    sh_details += counts['details']
                    if deferred and copy_opts.get('dimensions', True):
                        deferred_dim_jobs.append((src_view, dst_view, mapping, anchor_s, view_tr, copies))
                    pump_ui()

                sh_anns += transfer_sheet_level_annotations(
                    source_sheet, target_sheet, paired_ports, sheet_pairs, copy_opts, notes, omissions)

                doc.Regenerate()
                if t.Commit() != TransactionStatus.Committed:
                    fail(u'Revit відкотив транзакцію для листа ' + target_sheet.SheetNumber)
            except Exception:
                if t.GetStatus() == TransactionStatus.Started:
                    t.RollBack()
                raise
            finally:
                t.Dispose()

            # Phase 2: Any dimensions that needed the target view activated first
            for src_view, dst_view, mapping, anchor_s, view_tr, copies in deferred_dim_jobs:
                try:
                    uidoc.ActiveView = dst_view
                except Exception:
                    pass
                td = Transaction(doc, u'Rebuild dimensions: ' + title(dst_view))
                td.Start()
                try:
                    failures = td.GetFailureHandlingOptions()
                    failures.SetFailuresPreprocessor(SheetFailuresPreprocessor(notes))
                    failures.SetClearAfterRollback(True)
                    td.SetFailureHandlingOptions(failures)
                    doc.Regenerate()
                    _, counts = transfer_view_annotations(
                        src_view, dst_view, mapping, anchor_s, view_tr, sheet_pairs, copy_opts,
                        notes, omissions, phase='dims', copies=copies)
                    sh_dims += counts['dims']
                    doc.Regenerate()
                    td.Commit()
                except Exception as exc:
                    if td.GetStatus() == TransactionStatus.Started:
                        td.RollBack()
                    omissions.append(u'Розміри у виді «{}»: {}'.format(title(dst_view), err_text(exc)))
                finally:
                    if td.GetStatus() == TransactionStatus.Started:
                        td.RollBack()
                    td.Dispose()

            total_dims += sh_dims
            total_tags += sh_tags
            total_details += sh_details
            total_sheet_anns += sh_anns
            summary_rows.append(
                u'• {} — {}: видів спаровано {}, розмірів {}, тегів {}, деталей/текстів у видах {}, анотацій на листі {}'.format(
                    target_sheet.SheetNumber, target_sheet.Name, len(view_jobs),
                    sh_dims, sh_tags, sh_details, sh_anns))

        if group.Assimilate() != TransactionStatus.Committed:
            fail(u'Revit не зберіг перенесення анотацій.')
    except Exception:
        if group.GetStatus() == TransactionStatus.Started:
            group.RollBack()
        raise
    finally:
        if group.GetStatus() == TransactionStatus.Started:
            group.RollBack()
        group.Dispose()
        if target_sheets:
            try:
                uidoc.ActiveView = target_sheets[0]
            except Exception:
                if original_active is not None:
                    try:
                        uidoc.ActiveView = original_active
                    except Exception:
                        pass

    report_lines = [
        u'Еталон: {} — {}'.format(source_sheet.SheetNumber, source_sheet.Name),
        u'Оброблено цільових листів: {}'.format(len(target_sheets)),
        u'Разом створено: розмірів — {}, тегів — {}, деталей/символів/текстів у видах — {}, підписів на листі — {}.'.format(
            total_dims, total_tags, total_details, total_sheet_anns),
        u'',
        u'Деталі по листах:',
    ] + summary_rows

    if omissions:
        report_lines += [u'', u'Зауваження / пропущені елементи ({}):'.format(len(omissions))] + omissions[:40]
    if notes:
        unique_notes = []
        for n in notes:
            if n not in unique_notes:
                unique_notes.append(n)
        report_lines += [u'', u'Примітки ({}):'.format(len(unique_notes))] + unique_notes[:30]

    show_report(u'Перенесення анотацій між листами', u'\n'.join(report_lines))
    return u'Анотації перенесено на {} лист(ів): розмірів {}, тегів {}, деталей {}.'.format(
        len(target_sheets), total_dims, total_tags, total_details + total_sheet_anns)


def _sheet_annotation_score(sheet):
    """Counts annotations inside viewports on `sheet` to help auto-detect which sheet is annotated vs clean."""
    total = 0
    for port, view in sheet_view_slots(sheet):
        try:
            for e in owned(view):
                if isinstance(e, (Dimension, IndependentTag, TextNote)):
                    total += 1
        except Exception:
            pass
    return total


_COPIED_SHEET_ANN = {
    'doc_title': None,
    'sheet_uid': None,
    'sheet_num': None,
    'sheet_name': None,
    'views_count': 0,
    'ann_count': 0,
}


def _resolve_current_sheet():
    """Returns the currently active ViewSheet, or the single selected ViewSheet in Project Browser,
    or the ViewSheet that hosts the currently active view."""
    av = uidoc.ActiveView
    if isinstance(av, ViewSheet) and not av.IsPlaceholder:
        return av
    sel_sheets = [doc.GetElement(i) for i in uidoc.Selection.GetElementIds() if isinstance(doc.GetElement(i), ViewSheet) and not doc.GetElement(i).IsPlaceholder]
    if len(sel_sheets) == 1:
        return sel_sheets[0]
    if av is not None:
        for vp in FilteredElementCollector(doc).OfClass(Viewport):
            if vp.ViewId == av.Id:
                sh = doc.GetElement(vp.SheetId)
                if isinstance(sh, ViewSheet) and not sh.IsPlaceholder:
                    return sh
    return None


def copy_active_sheet_annotations():
    """Step 1 (Copy): Remembers the active (or selected) annotated sheet in the clipboard buffer
    so the user can switch to another sheet and click Paste."""
    sheet = _resolve_current_sheet()
    if sheet is None:
        all_sheets = sorted(
            [s for s in FilteredElementCollector(doc).OfClass(ViewSheet) if not s.IsPlaceholder],
            key=lambda s: nat(s.SheetNumber)
        )
        if not all_sheets:
            fail(u'У проєкті немає листів.')
        sheet = choose(
            u'Copy Sheet Annotations — Оберіть лист-джерело',
            u'Оберіть оформлений лист з анотаціями, який потрібно скопіювати в буфер:',
            [(u'{} — {}  ({} видів)'.format(
                s.SheetNumber, s.Name, len(s.GetAllViewports())), s)
             for s in all_sheets]
        )
    vp_count = len(sheet_view_slots(sheet))
    ann_count = _sheet_annotation_score(sheet)
    if vp_count == 0:
        fail(u'На листі «{} — {}» немає розміщених видів.'.format(sheet.SheetNumber, sheet.Name))
    _COPIED_SHEET_ANN['doc_title'] = doc.Title
    _COPIED_SHEET_ANN['sheet_uid'] = sheet.UniqueId
    _COPIED_SHEET_ANN['sheet_num'] = sheet.SheetNumber
    _COPIED_SHEET_ANN['sheet_name'] = sheet.Name
    _COPIED_SHEET_ANN['views_count'] = vp_count
    _COPIED_SHEET_ANN['ann_count'] = ann_count
    return u'✓ Скопійовано лист «{} — {}» ({} видів, {} анотацій). Відкрийте пустий лист і натисніть Paste Sheet!'.format(
        sheet.SheetNumber, sheet.Name, vp_count, ann_count)


def paste_sheet_annotations():
    """Step 2 (Paste): If a source sheet was copied and the user is now on a different target sheet
    (or selected target sheets in Project Browser), pastes all annotations right away.
    Otherwise opens the Source -> Target selection dialog."""
    src_sheet = None
    if _COPIED_SHEET_ANN.get('sheet_uid') and _COPIED_SHEET_ANN.get('doc_title') == doc.Title:
        cand = doc.GetElement(_COPIED_SHEET_ANN['sheet_uid'])
        if isinstance(cand, ViewSheet) and not cand.IsPlaceholder:
            src_sheet = cand

    if src_sheet is not None:
        sel_sheets = [
            doc.GetElement(i) for i in uidoc.Selection.GetElementIds()
            if isinstance(doc.GetElement(i), ViewSheet)
            and not doc.GetElement(i).IsPlaceholder
            and doc.GetElement(i).UniqueId != src_sheet.UniqueId
        ]
        active_sheet = _resolve_current_sheet()
        target_sheets = []
        if sel_sheets:
            target_sheets = sel_sheets
        elif active_sheet is not None and active_sheet.UniqueId != src_sheet.UniqueId:
            target_sheets = [active_sheet]

        if target_sheets:
            default_opts = {
                'dimensions': True,
                'tags': True,
                'details': True,
                'sheet_annotations': True,
                'align_viewports': True,
                'clear_existing': False,
            }
            return execute_sheet_annotations_transfer(src_sheet, target_sheets, default_opts, [])

    return copy_sheet_annotations_wizard(preselected_source=src_sheet)


def copy_sheet_annotations_wizard(preselected_source=None):
    """Interactive Apple-style dialog to pick Source Annotated Sheet and Target Clean Sheet(s)
    and paste all dimensions, tags, 2D details/arrows, and sheet labels."""
    all_sheets = sorted(
        [s for s in FilteredElementCollector(doc).OfClass(ViewSheet) if not s.IsPlaceholder],
        key=lambda s: nat(s.SheetNumber)
    )
    if len(all_sheets) < 2:
        fail(u'У проєкті потрібно щонайменше 2 листи (лист-еталон з анотаціями та цільовий лист).')

    active_sheet = _resolve_current_sheet()
    sel_sheets = [doc.GetElement(i) for i in uidoc.Selection.GetElementIds() if isinstance(doc.GetElement(i), ViewSheet)]

    default_source = preselected_source
    default_targets = set()

    if default_source is None and _COPIED_SHEET_ANN.get('sheet_uid') and _COPIED_SHEET_ANN.get('doc_title') == doc.Title:
        cand = doc.GetElement(_COPIED_SHEET_ANN['sheet_uid'])
        if isinstance(cand, ViewSheet):
            default_source = cand

    if len(sel_sheets) >= 2 and default_source is None:
        scored = sorted(sel_sheets, key=lambda s: (-_sheet_annotation_score(s), nat(s.SheetNumber)))
        default_source = scored[0]
        for s in scored[1:]:
            default_targets.add(s.UniqueId)
    elif active_sheet is not None:
        if default_source is not None and active_sheet.UniqueId != default_source.UniqueId:
            default_targets.add(active_sheet.UniqueId)
        else:
            score = _sheet_annotation_score(active_sheet)
            if score == 0:
                default_targets.add(active_sheet.UniqueId)
                base_num = re.sub(r'\s*-\s*\d+\s*$', '', active_sheet.SheetNumber).strip()
                if default_source is None:
                    for s in all_sheets:
                        if s.Id == active_sheet.Id:
                            continue
                        if s.SheetNumber.strip() == base_num or s.Name == active_sheet.Name:
                            default_source = s
                            break
            else:
                if default_source is None:
                    default_source = active_sheet
                base_num = default_source.SheetNumber.strip()
                for s in all_sheets:
                    if s.Id != default_source.Id and s.SheetNumber.startswith(base_num):
                        default_targets.add(s.UniqueId)

    if default_source is None:
        default_source = all_sheets[0]

    win, panel, buttons = window(
        u'Заповнити лист анотаціями за зразком',
        u'Переносить усі розміри, теги виробів/граней, стрілки напрямку, 2D-символи та підписи на листі (WALL "A" тощо) '
        u'з готового листа на такий самий лист іншого поверху або юніта.'
    )
    win.Width, win.Height = 780, 720
    fit_window(win)

    stack = StackPanel()
    stack.Margin = Thickness(0, 0, 6, 0)
    panel.Children.Add(scroll_content(stack))

    # Card 1: Source Sheet
    src_card = StackPanel()
    src_card.Children.Add(ui_section(
        u'\uE8A5', '#007AFF',
        u'1. Лист-еталон (з анотаціями)',
        u'Оберіть уже оформлений лист, з якого потрібно скопіювати всі розміри, теги та підписи.'
    ))
    src_combo = ComboBox()
    src_combo.IsTextSearchEnabled = True
    src_combo.MaxDropDownHeight = 320
    src_combo.MinHeight = 34
    for s in all_sheets:
        vp_count = len(s.GetAllViewports())
        item = ComboBoxItem()
        label_txt = u'{} — {}  ({} видів)'.format(s.SheetNumber, s.Name, vp_count)
        item.Content, item.Tag, item.ToolTip = label_txt, s, label_txt
        src_combo.Items.Add(item)
        if default_source is not None and s.UniqueId == default_source.UniqueId:
            src_combo.SelectedItem = item
    if src_combo.SelectedItem is None and src_combo.Items.Count > 0:
        src_combo.SelectedIndex = 0
    src_card.Children.Add(src_combo)
    stack.Children.Add(ui_card(src_card))

    # Card 2: Target Sheets
    dst_card = StackPanel()
    dst_badge = ui_badge(u'Обрано: 0', 'blue')
    dst_card.Children.Add(ui_section(
        u'\uE7C3', '#34C759',
        u'2. Цільовий лист / листи (без анотацій)',
        u'Позначте один або кілька листів з такими самими видами на іншому поверсі, які треба заповнити анотаціями.',
        dst_badge
    ))
    search_host, search_box, _ = ui_search(u'Пошук цільового листа за номером або назвою…')
    search_host.Margin = Thickness(0, 0, 0, 8)
    dst_card.Children.Add(search_host)

    list_panel = StackPanel()
    target_rows = []

    def update_target_count(sender=None, args=None):
        src_sel = src_combo.SelectedItem.Tag if src_combo.SelectedItem else None
        cnt = sum(1 for cb, sh, txt in target_rows if cb.IsChecked and (src_sel is None or sh.UniqueId != src_sel.UniqueId))
        dst_badge.Child.Children[dst_badge.Child.Children.Count - 1].Text = u'Обрано: {}'.format(cnt)

    for s in all_sheets:
        cb = CheckBox()
        vp_count = len(s.GetAllViewports())
        txt = u'{} — {}  ({} видів)'.format(s.SheetNumber, s.Name, vp_count)
        cb.Content = ui_text(txt)
        cb.IsChecked = s.UniqueId in default_targets
        cb.Margin = Thickness(6, 5, 6, 5)
        cb.Checked += update_target_count
        cb.Unchecked += update_target_count
        target_rows.append((cb, s, txt))
        list_panel.Children.Add(cb)

    def filter_targets(sender=None, args=None):
        q = (search_box.Text or u'').strip().lower()
        src_sel = src_combo.SelectedItem.Tag if src_combo.SelectedItem else None
        for cb, sh, txt in target_rows:
            is_src = src_sel is not None and sh.UniqueId == src_sel.UniqueId
            if is_src:
                cb.Visibility = Visibility.Collapsed
            else:
                cb.Visibility = Visibility.Visible if (not q or q in txt.lower()) else Visibility.Collapsed
        update_target_count()

    search_box.TextChanged += filter_targets
    src_combo.SelectionChanged += filter_targets

    list_scroll = scroll_content(list_panel)
    list_scroll.MaxHeight = 190
    list_border = Border()
    list_border.Background = ui_brush('#F9F9FB')
    list_border.BorderBrush = ui_brush('#E5E5EA')
    list_border.BorderThickness = Thickness(1)
    list_border.CornerRadius = CornerRadius(8)
    list_border.Padding = Thickness(4)
    list_border.Child = list_scroll
    dst_card.Children.Add(list_border)
    stack.Children.Add(ui_card(dst_card))
    filter_targets()

    # Card 3: Options
    opt_card = StackPanel()
    opt_card.Children.Add(ui_section(
        u'\uE713', '#AF52DE',
        u'3. Що переносити',
        u'Усі елементи привʼязуються до відповідного каменю/елементів на новому поверсі й скасовуються одним Ctrl+Z.'
    ))
    chk_dims = CheckBox()
    chk_dims.IsChecked = True
    opt_card.Children.Add(ui_switch_row(chk_dims, u'Розміри (Dimensions)',
        u'Лінійні розміри й ланцюжки з привʼязкою до граней і ребер цільового каменю та збереженням виносок тексту.'))

    chk_tags = CheckBox()
    chk_tags.IsChecked = True
    opt_card.Children.Add(ui_switch_row(chk_tags, u'Теги та марки (Independent Tags)',
        u'Марки виробів (напр. 47.03-W1A) та позначки обробки граней (C), (B), (W), (D) із положенням полиць.'))

    chk_details = CheckBox()
    chk_details.IsChecked = True
    opt_card.Children.Add(ui_switch_row(chk_details, u'Стрілки, 2D-символи, лінії та тексти у видах',
        u'Стрілки напрямку текстури, деталі, лінії та текстові примітки всередині кожного виду.'))

    chk_sheet_anns = CheckBox()
    chk_sheet_anns.IsChecked = True
    opt_card.Children.Add(ui_switch_row(chk_sheet_anns, u'Тексти й анотації на самому листі (WALL "A", тощо)',
        u'Текстові підписи стін під видами, символи на листі та параметри Title on Sheet.'))

    chk_align_vp = CheckBox()
    chk_align_vp.IsChecked = True
    opt_card.Children.Add(ui_switch_row(chk_align_vp, u'Вирівняти позиції видових екранів за еталоном',
        u'Поставити види на цільовому листі точно в ті самі координати (X, Y) та тип Viewport, що й на еталоні.'))

    rep_label = Label()
    rep_label.Content = u'Додаткові заміни тексту (необовʼязково, старе => нове, по одній на рядок):'
    opt_card.Children.Add(rep_label)
    rep_box = TextBox()
    rep_box.AcceptsReturn = True
    rep_box.Height = 52
    rep_box.ToolTip = u'Наприклад: 47.03 => 48.03 (марки спарованих каменів підставляються автоматично)'
    opt_card.Children.Add(rep_box)
    stack.Children.Add(ui_card(opt_card))

    chosen = {'ok': False}

    def on_run(sender, args):
        src_sel = src_combo.SelectedItem.Tag if src_combo.SelectedItem else None
        if src_sel is None:
            TaskDialog.Show(u'Перенесення анотацій', u'Оберіть лист-еталон з анотаціями.')
            return
        targets = [sh for cb, sh, txt in target_rows if cb.IsChecked and sh.UniqueId != src_sel.UniqueId]
        if not targets:
            TaskDialog.Show(u'Перенесення анотацій', u'Позначте хоча б один цільовий лист.')
            return
        chosen['source'] = src_sel
        chosen['targets'] = targets
        chosen['opts'] = {
            'dimensions': bool(chk_dims.IsChecked),
            'tags': bool(chk_tags.IsChecked),
            'details': bool(chk_details.IsChecked),
            'sheet_annotations': bool(chk_sheet_anns.IsChecked),
            'align_viewports': bool(chk_align_vp.IsChecked),
        }
        chosen['pairs'] = parse_replacements(rep_box.Text)
        chosen['ok'] = True
        win.DialogResult = True

    button(buttons, u'Скасувати', lambda s, a: win.Close(), cancel=True)
    button(buttons, u'Paste Annotations (Вставити)', on_run, default=True, kind='primary', glyph=u'\uE77F')

    if not win.ShowDialog() or not chosen['ok']:
        raise Cancelled()

    return execute_sheet_annotations_transfer(
        chosen['source'], chosen['targets'], chosen['opts'], chosen['pairs'])





def sheet_view_slots(sheet):
    """Returns [(viewport, view), ...] on `sheet` excluding legends and schedules."""
    found = []
    if sheet is None:
        return found
    for vp_id in sheet.GetAllViewports():
        port = doc.GetElement(vp_id)
        if port is None:
            continue
        view = doc.GetElement(port.ViewId)
        if view is None or isinstance(view, ViewSchedule) or view.ViewType == ViewType.Legend:
            continue
        found.append((port, view))
    return found


def nat(s):
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r'(\d+)', s or u'')]


def pump_ui():
    try:
        from System.Windows.Threading import DispatcherPriority
        from System import Action
        System.Windows.Threading.Dispatcher.CurrentDispatcher.Invoke(DispatcherPriority.Background, Action(lambda: None))
    except Exception:
        pass


def detect_room_1to1_mode(recipe, draft):
    """Automatically determines whether the selected target room is a 1:1 structural match with `recipe`
    (same wall sides, same wall/base stone roles & counts, no unpaired/extra wall stones) or has a different layout.
    Returns (is_1to1_bool, human_reason_str)."""
    try:
        if not recipe or not draft:
            return True, u'Режим 1:1 за еталоном.'
        src_uids = list(recipe.get('stones') or [])
        dst_uids = list(draft.get('stones') or [])
        mapping = draft.get('mapping') or {}
        if not src_uids or not dst_uids:
            return True, u'Режим 1:1 за еталоном.'

        src_els = [doc.GetElement(u) for u in src_uids if doc.GetElement(u) is not None]
        dst_els = [doc.GetElement(u) for u in dst_uids if doc.GetElement(u) is not None]
        if len(src_els) != len(src_uids) or len(dst_els) != len(dst_uids):
            return True, u'Режим 1:1 за еталоном.'

        # Check wall (W) and base (B) stones: are all source W/B paired and are there 0 extra W/B in target?
        paired_dst_uids = set(v for k, v in mapping.items() if v)
        unpaired_src_wb = [s for s in src_els if layout_kind(stone_layout_code(s)) in ('W', 'B') and not mapping.get(s.UniqueId)]
        extra_dst_wb = [t for t in dst_els if layout_kind(stone_layout_code(t)) in ('W', 'B') and t.UniqueId not in paired_dst_uids]
        if unpaired_src_wb or extra_dst_wb:
            return (False,
                    u'Авто-визначено зміни у складі стін/плінтусів (неспарованих: {}, додаткових: {}) — увімкнено генерацію стінових листів за новою розкладкою. Анотації переносяться лише на сумісні види.'.format(
                        len(unpaired_src_wb), len(extra_dst_wb)))

        # Compare layout wall sides count and stone counts per side
        _, src_lay = compute_layout(src_els, '', 4)
        _, dst_lay = compute_layout(dst_els, '', 4)
        src_sides = src_lay.get('sides') or []
        dst_sides = dst_lay.get('sides') or []
        if len(src_sides) != len(dst_sides):
            return (False,
                    u'Авто-визначено іншу кількість стін (в еталоні {}, у новій кімнаті {}) — стінові листи перебудовуються за розкладкою.'.format(
                        len(src_sides), len(dst_sides)))

        for s_side, d_side in zip(src_sides, dst_sides):
            if len(s_side.get('ids') or []) != len(d_side.get('ids') or []):
                return (False,
                        u'Авто-визначено іншу розбивку каменю на стіні "{}" (в еталоні {} шт., у новій кімнаті {} шт.) — увімкнено генерацію за розкладкою.'.format(
                            d_side.get('letter', '?'), len(s_side.get('ids') or []), len(d_side.get('ids') or [])))

        return (True,
                u'Авто-визначено 1:1 відповідність кімнати еталону ({} стін, {} виробів): усі листи (включно з WALL "A/B/C"), види та анотації переносяться 1:1.'.format(
                    len(dst_sides), len(dst_els)))
    except Exception:
        return True, u'Режим 1:1 за еталоном: усі листи, види та анотації переносяться ідентично.'


def resolve_effective_layout_walls(recipe, draft):
    """If the user manually toggled `layout_walls`, use their choice; otherwise auto-detect whether the room is 1:1."""
    if not isinstance(draft, dict):
        return False
    if draft.get('layout_walls_manual'):
        return bool(draft.get('layout_walls', False))
    is_1to1, _ = detect_room_1to1_mode(recipe, draft)
    effective = not is_1to1
    draft['layout_walls'] = effective
    return effective


def is_view_1to1_compatible(src_view, dst_view, mapping):
    """Checks whether `src_view` and `dst_view` have a compatible 1:1 stone layout so transferring
    dimensions and tags from `src_view` to `dst_view` is geometrically valid."""
    try:
        src_els = [el for el in collect_view_model_elements(src_view) if StoneFilter().AllowElement(el)]
        dst_els = [el for el in collect_view_model_elements(dst_view) if StoneFilter().AllowElement(el)]
        if not src_els or not dst_els:
            return False
        if len(src_els) != len(dst_els):
            return False
        src_kinds = sorted(layout_kind(stone_layout_code(e)) for e in src_els)
        dst_kinds = sorted(layout_kind(stone_layout_code(e)) for e in dst_els)
        if src_kinds != dst_kinds:
            return False
        return True
    except Exception:
        return False



def post_build_sheet_annotation_sync(source_sheets, target_sheets, mapping, pairs, notes, omissions):
    """Runs after all views, sheets, and dimensions are built:
    1) For any clean/layout sheets whose views had no annotations yet, transfers view annotations from the paired source sheet;
    2) Re-aligns every viewport BoxCenter and paper-space LabelOffset (WALL "A", WALL "B", WALL "C" etc.)
       after view annotation bounding boxes have settled so nothing shifts on the sheet."""
    if not source_sheets or not target_sheets:
        return
    copy_opts = {
        'dimensions': bool(COPY.get('dimensions', True)),
        'tags': bool(COPY.get('tags', True)),
        'details': True,
        'sheet_annotations': True,
        'align_viewports': True,
        'replace_existing': False,
    }
    shared_caches = COPY.get('shared_caches') or {}
    deferred_clean_dims = []
    t = Transaction(doc, 'Room Set Builder: sync sheet annotations and viewport titles')
    t.Start()
    try:
        failures = t.GetFailureHandlingOptions()
        failures.SetFailuresPreprocessor(SheetFailuresPreprocessor(notes))
        failures.SetClearAfterRollback(True)
        t.SetFailureHandlingOptions(failures)

        for src_sheet, dst_sheet in zip(source_sheets, target_sheets):
            if src_sheet is None or dst_sheet is None or not dst_sheet.IsValidObject:
                continue
            paired_ports, _, _ = pair_sheet_viewports(src_sheet, dst_sheet)
            if not paired_ports:
                continue
            # If any target view on this sheet has 0 annotations while its paired source view has annotations
            # (e.g. when layout_walls created clean views), automatically transfer view annotations!
            for src_port, src_view, dst_port, dst_view in paired_ports:
                if src_view.Id == dst_view.Id:
                    continue
                dst_has_ann = any(isinstance(e, (Dimension, IndependentTag, TextNote)) for e in owned(dst_view))
                src_has_ann = any(isinstance(e, (Dimension, IndependentTag, TextNote)) for e in owned(src_view))
                if src_has_ann and not dst_has_ann and (copy_opts['dimensions'] or copy_opts['tags']):
                    if not is_view_1to1_compatible(src_view, dst_view, mapping):
                        notes.append(u'Вид «{}»: інша кількість або конфігурація каменю ніж у «{}» — автоматичні розміри пропущено, вид залишено чистим.'.format(
                            title(dst_view), title(src_view)))
                        continue
                    v_map, anchor_s, anchor_t, view_tr = pair_elements_in_view(src_view, dst_view)
                    if mapping:
                        for k_uid, v_el in mapping.items():
                            if v_el is not None:
                                v_map[k_uid] = v_el
                    deferred = []
                    copies, _ = transfer_view_annotations(
                        src_view, dst_view, v_map, anchor_s, view_tr, pairs, copy_opts,
                        notes, omissions, phase='all', deferred=deferred, shared_caches=shared_caches
                    )
                    if deferred and copy_opts['dimensions']:
                        deferred_clean_dims.append((src_view, dst_view, v_map, anchor_s, view_tr, copies, src_sheet, dst_sheet, paired_ports))

            # Always restore exact viewport BoxCenter and paper-space LabelOffset after annotations are placed
            transfer_sheet_level_annotations(
                src_sheet, dst_sheet, paired_ports, pairs, copy_opts, notes, omissions
            )

        doc.Regenerate()
        t.Commit()
    except Exception:
        if t.GetStatus() == TransactionStatus.Started:
            t.RollBack()
        raise
    finally:
        t.Dispose()

    # If any layout_walls view had deferred dimensions, open the view and finish them, then re-lock viewport centers
    for src_view, dst_view, v_map, anchor_s, view_tr, copies, src_sheet, dst_sheet, paired_ports in deferred_clean_dims:
        try:
            uidoc.ActiveView = dst_view
        except Exception:
            pass
        td = Transaction(doc, 'Room Set Builder: layout view dimensions')
        td.Start()
        try:
            failures = td.GetFailureHandlingOptions()
            failures.SetFailuresPreprocessor(SheetFailuresPreprocessor(notes))
            failures.SetClearAfterRollback(True)
            td.SetFailureHandlingOptions(failures)
            doc.Regenerate()
            transfer_view_annotations(
                src_view, dst_view, v_map, anchor_s, view_tr, pairs, copy_opts,
                notes, omissions, phase='dims', copies=copies
            )
            transfer_sheet_level_annotations(
                src_sheet, dst_sheet, paired_ports, pairs, copy_opts, notes, omissions
            )
            doc.Regenerate()
            td.Commit()
        except Exception:
            if td.GetStatus() == TransactionStatus.Started:
                td.RollBack()
        finally:
            td.Dispose()

class SilentWarningsPreprocessor(IFailuresPreprocessor):
    def PreprocessFailures(self, failures_accessor):
        try:
            for failure in list(failures_accessor.GetFailureMessages()):
                if failure.GetSeverity() == FailureSeverity.Warning:
                    failures_accessor.DeleteWarning(failure)
                elif failure.GetSeverity() == FailureSeverity.Error:
                    return FailureProcessingResult.ProceedWithRollBack
        except Exception:
            pass
        return FailureProcessingResult.Continue


def apply_silent_failures(transaction):
    options = transaction.GetFailureHandlingOptions()
    options.SetFailuresPreprocessor(SilentWarningsPreprocessor())
    options.SetClearAfterRollback(True)
    transaction.SetFailureHandlingOptions(options)


class ClipRecord(object):
    def __init__(
        self,
        clip_id,
        name,
        source_doc,
        source_view,
        element_ids,
        category_counts,
        group_counts,
        annotation_count,
        model_count,
        captured_at,
        signature,
    ):
        self.clip_id = clip_id
        self.name = name
        self.source_doc = source_doc
        self.source_doc_name = doc_label(source_doc)
        self.source_doc_path = doc_path(source_doc)
        self.source_view_id = source_view.Id
        self.source_view_name = source_view.Name
        try:
            self.source_view_unique_id = source_view.UniqueId
        except Exception:
            self.source_view_unique_id = None
        self.element_ids = list(element_ids)
        self.category_counts = dict(category_counts)
        self.group_counts = dict(group_counts)
        self.annotation_count = annotation_count
        self.model_count = model_count
        self.captured_at = captured_at
        self.signature = signature
        self.source_point = None
        self.saved_at = None
        self.enabled_categories = set([name for name in self.category_counts.keys() if name not in MODEL_LIKE_WARN])

    @property
    def element_count(self):
        return len(self.element_ids)

    @property
    def category_count(self):
        return len(self.category_counts)

    @property
    def headline(self):
        if self.annotation_count and self.model_count:
            return u"{} annotations · {} model elements".format(
                self.annotation_count,
                self.model_count,
            )
        if self.annotation_count:
            return u"{} annotations".format(self.annotation_count)
        if self.model_count:
            return u"{} model elements".format(self.model_count)
        return u"{} elements".format(self.element_count)

    @property
    def source_text(self):
        return u"Source: {} · {}".format(self.source_view_name, self.source_doc_name)

    def display_group_lines(self):
        return aggregate_display_groups(self.group_counts)

    def compact_recent_text(self):
        return u"{} · {}".format(self.headline, self.source_view_name)

    @property
    def is_saved(self):
        return self.saved_at is not None


def sheet_number_key(value):
    return (value or u"").strip().lower()


def available_sheet_number(base, occupied):
    candidate, index = base, 2
    while sheet_number_key(candidate) in occupied:
        candidate = u"{}-{}".format(base, index)
        index += 1
    occupied.add(sheet_number_key(candidate))
    return candidate


def sheet_plan_errors(jobs, occupied):
    """Pure preflight, shared by the editable preview and the API operation."""
    errors, numbers, sources = {}, {}, {}
    for job in jobs:
        ident = job["source_id"]
        number, name = job["number"].strip(), job["name"].strip()
        key = sheet_number_key(number)
        if not number:
            errors[ident] = u"Введіть новий номер."
        elif any(ord(c) < 32 for c in number):
            errors[ident] = u"Приберіть службові символи з номера."
        elif key in occupied:
            errors[ident] = u"Номер уже зайнятий."
        elif not name:
            errors[ident] = u"Введіть нову назву."
        numbers.setdefault(key, []).append(ident)
        sources[ident] = sources.get(ident, 0) + 1
    for key, ids in numbers.items():
        if key and len(ids) > 1:
            for ident in ids:
                errors[ident] = u"Повтор номера у вибраному наборі."
    for ident, count in sources.items():
        if count > 1:
            errors[ident] = u"Вихідний лист повторюється в наборі."
    return errors


def viewport_title_box(port):
    outline = port.GetLabelOutline()
    low, high = outline.MinimumPoint, outline.MaximumPoint
    return [low.X, low.Y, high.X, high.Y]


def viewport_title_delta(wanted, actual):
    if len(wanted) != len(actual):
        raise ValueError(u"Revit повернув іншу структуру геометрії підпису.")
    return max([abs(a - b) for a, b in zip(wanted, actual)] or [0.0])


def viewport_title_step(columns, difference):
    """Damped least squares for three guide coordinates; also handles labels without a line."""
    matrix = [[sum(a * b for a, b in zip(columns[i], columns[j]))
               + (1e-10 if i == j else 0.0) for j in range(3)] for i in range(3)]
    rhs = [sum(a * b for a, b in zip(column, difference)) for column in columns]
    for col in range(3):
        pivot = max(range(col, 3), key=lambda row: abs(matrix[row][col]))
        matrix[col], matrix[pivot] = matrix[pivot], matrix[col]
        rhs[col], rhs[pivot] = rhs[pivot], rhs[col]
        divisor = matrix[col][col]
        if abs(divisor) < 1e-15:
            raise ValueError(u"Revit не реагує на калібрування підпису.")
        matrix[col] = [value / divisor for value in matrix[col]]
        rhs[col] /= divisor
        for row in range(3):
            if row == col:
                continue
            factor = matrix[row][col]
            matrix[row] = [a - factor * b for a, b in zip(matrix[row], matrix[col])]
            rhs[row] -= factor * rhs[col]
    return rhs


def viewport_title_solve(probe, wanted, initial, tolerance):
    parameters = list(initial)
    # Bounded trials. Every probe rolls back; only a separately verified final trial commits.
    for iteration in range(3):
        actual = probe(parameters)
        if viewport_title_delta(wanted, actual) <= tolerance:
            return parameters
        step = max(5.0 / 304.8, min(parameters[2] * 0.15, 30.0 / 304.8))
        columns = []
        for axis in range(3):
            shifted = list(parameters)
            shifted[axis] += step
            measured = probe(shifted)
            columns.append([(b - a) / step for a, b in zip(actual, measured)])
        change = viewport_title_step(columns, [a - b for a, b in zip(wanted, actual)])
        if any(math.isnan(v) or math.isinf(v) or abs(v) > 10000 for v in change):
            raise ValueError(u"Калібрування підпису не дало стабільного зміщення.")
        parameters = [a + b for a, b in zip(parameters, change)]
        parameters[2] = max(0.5 / 304.8, parameters[2])
    actual = probe(parameters)
    if viewport_title_delta(wanted, actual) > tolerance:
        raise ValueError(u"Підпис не збігся зі зразком; залишкова різниця {:.2f} мм.".format(
            viewport_title_delta(wanted, actual) * 304.8))
    return parameters


class ViewportTitleCopy(object):
    """Preserve native titles, with a measured temporary-geometry fallback for Revit 2020.

    No text-note substitutes, edits to the source, or persistent helper geometry.
    Legacy calibration is confined to the newly duplicated view, not reused legends.
    """
    tolerance = 0.25 / 304.8

    def __init__(self, doc):
        self.doc = doc

    def title_text(self, source, target):
        src = source.get_Parameter(BuiltInParameter.VIEW_DESCRIPTION)
        dst = target.get_Parameter(BuiltInParameter.VIEW_DESCRIPTION)
        desired = (src.AsString() if src else None) or source.Name
        # Duplicating a view changes Name; an empty Title on Sheet would display that new name.
        current = (dst.AsString() if dst else None) or target.Name
        if current != desired:
            if dst is None or dst.IsReadOnly or not dst.Set(desired):
                raise ValueError(u"Не вдалося зберегти «Title on Sheet» для копії виду.")
        return desired

    def line(self, port, box):
        """Accept only unambiguous straight line geometry inside the native title bounds."""
        settings = Options()
        try:
            settings.View = self.doc.GetElement(port.OwnerViewId)
            geometry = port.get_Geometry(settings)
            candidates = {}
            def collect(items):
                if items is None:
                    return
                for item in items:
                    if isinstance(item, GeometryInstance):
                        collect(item.GetInstanceGeometry())
                    elif isinstance(item, Line) and item.IsBound:
                        a, b = item.GetEndPoint(0), item.GetEndPoint(1)
                        if a.DistanceTo(b) < self.tolerance:
                            continue
                        if all(box[0] - self.tolerance <= p.X <= box[2] + self.tolerance
                               and box[1] - self.tolerance <= p.Y <= box[3] + self.tolerance for p in (a, b)):
                            points = sorted([(a.X, a.Y), (b.X, b.Y)])
                            values = list(points[0]) + list(points[1])
                            candidates[tuple(round(v, 8) for v in values)] = values
            collect(geometry)
            if len(candidates) == 1:
                return list(candidates.values())[0]
            return None
        except OperationCanceledException:
            raise
        except Exception:
            return None
        finally:
            settings.Dispose()

    def measure(self, port, require_line=False):
        box = viewport_title_box(port)
        if require_line:
            line = self.line(port, box)
            if line is None:
                raise ValueError(u"Не вдалося окремо прочитати лінію нового підпису.")
            return box + line
        return box

    def hide_content(self, view):
        state = {"template": view.ViewTemplateId, "scale": view.Scale,
                 "categories": [], "hidden": [], "flags": [], "crop": None}
        view.ViewTemplateId = ElementId.InvalidElementId
        # Keep both category classes enabled: detail lines share OST_Lines with model lines.
        for name, value in (("AreModelCategoriesHidden", False), ("AreAnnotationCategoriesHidden", False),
                            ("AreImportCategoriesHidden", True), ("ArePointCloudsHidden", True),
                            ("AreAnalyticalModelCategoriesHidden", True)):
            original = getattr(view, name)
            if original != value:
                state["flags"].append((name, original))
                setattr(view, name, value)
        if view.CropBox is not None:
            crop = view.CropBox
            state["crop"] = (view.CropBoxActive, view.CropBoxVisible, crop)
            if view.CropBoxVisible:
                view.CropBoxVisible = False
            if view.CropBoxActive:
                view.CropBoxActive = False
        for category in self.doc.Settings.Categories:
            if view.CanCategoryBeHidden(category.Id):
                original = view.GetCategoryHidden(category.Id)
                desired = id_value(category.Id) != int(BuiltInCategory.OST_Lines)
                if original != desired:
                    state["categories"].append((category.Id, original))
                    view.SetCategoryHidden(category.Id, desired)
        self.doc.Regenerate()
        # Hide remaining original graphics (including detail lines), never delete/recreate them.
        for element in FilteredElementCollector(self.doc, view.Id).WhereElementIsNotElementType():
            if element.Id != view.Id and element.CanBeHidden(view) and not element.IsHidden(view):
                state["hidden"].append(element.Id)
        if state["hidden"]:
            view.HideElements(List[ElementId](state["hidden"]))
        self.doc.Regenerate()
        return state

    def restore_content(self, view, state):
        if state["hidden"]:
            view.UnhideElements(List[ElementId](state["hidden"]))
        for category_id, value in reversed(state["categories"]):
            view.SetCategoryHidden(category_id, value)
        for name, value in state["flags"]:
            setattr(view, name, value)
        if state["crop"] is not None:
            active, visible, crop = state["crop"]
            view.CropBoxActive, view.CropBoxVisible = active, visible
        view.ViewTemplateId = state["template"]
        self.doc.Regenerate()
        if view.ViewTemplateId != state["template"]:
            raise ValueError(u"Не відновлено шаблон виду після калібрування.")
        if view.Scale != state["scale"]:
            raise ValueError(u"Змінився масштаб виду; калібрування скасовано.")
        for category_id, value in state["categories"]:
            if view.GetCategoryHidden(category_id) != value:
                raise ValueError(u"Не відновлено видимість категорії після калібрування.")
        for name, value in state["flags"]:
            if getattr(view, name) != value:
                raise ValueError(u"Не відновлено налаштування виду після калібрування.")
        if any(self.doc.GetElement(i).IsHidden(view) for i in state["hidden"]):
            raise ValueError(u"Не відновлено видимість елементів після калібрування.")
        if state["crop"] is not None:
            active, visible, crop = state["crop"]
            restored = view.CropBox
            if (view.CropBoxActive != active or view.CropBoxVisible != visible
                    or any(crop.Transform.OfPoint(p).DistanceTo(restored.Transform.OfPoint(q)) > 1e-7
                           for p, q in ((crop.Min, restored.Min), (crop.Max, restored.Max)))):
                raise ValueError(u"Змінилася область обрізки; калібрування скасовано.")

    def guide_origin(self, view):
        crop = view.CropBox
        origin = crop.Transform.OfPoint(crop.Min.Add(crop.Max).Multiply(0.5)) if crop is not None else view.Origin
        # NewDetailCurve requires the actual view plane; plan View.Origin has no useful elevation.
        level = view.GenLevel
        if level is not None and abs(view.ViewDirection.Z) > 0.9999:
            origin = XYZ(origin.X, origin.Y, level.ProjectElevation)
        else:
            origin = origin.Subtract(view.ViewDirection.Multiply(origin.Subtract(view.Origin).DotProduct(view.ViewDirection)))
        return origin

    def legacy_trial(self, original_id, view_id, sheet_id, origin, settings, parameters, wanted, require_line, keep=False):
        sub = SubTransaction(self.doc)
        try:
            sub.Start()
            # Only the newly created viewport may be deleted; its view and other elements must survive.
            removed = set(id_value(i) for i in self.doc.Delete(revit_id(original_id)))
            if removed != set([original_id]):
                raise ValueError(u"Заміна viewport зачіпає інші елементи; калібрування скасовано.")
            view = self.doc.GetElement(revit_id(view_id))
            state = self.hide_content(view)
            x, y, length = parameters
            start = origin.Add(view.RightDirection.Multiply(x * view.Scale)).Add(view.UpDirection.Multiply(y * view.Scale))
            end = start.Add(view.RightDirection.Multiply(length * view.Scale))
            guide = self.doc.Create.NewDetailCurve(view, Line.CreateBound(start, end))
            self.doc.Regenerate()
            port = Viewport.Create(self.doc, revit_id(sheet_id), view.Id, settings["center"])
            port.ChangeTypeId(settings["type"])
            port.Rotation = settings["rotation"]
            number = port.get_Parameter(BuiltInParameter.VIEWPORT_DETAIL_NUMBER)
            if settings["number"]:
                if number is None or number.IsReadOnly or not number.Set(settings["number"]):
                    raise ValueError(u"Не відновлено номер деталі на новому viewport.")
            self.doc.Regenerate()
            # Restoring content changes the body bounds, but Revit retains the native title placement.
            guide_id = id_value(guide.Id)
            removed = set(id_value(i) for i in self.doc.Delete(revit_id(guide_id)))
            if removed != set([guide_id]):
                raise ValueError(u"Видалення допоміжної лінії зачіпає інші елементи.")
            self.restore_content(view, state)
            port.SetBoxCenter(settings["center"])
            self.doc.Regenerate()
            measured = self.measure(port, require_line)
            if port.GetBoxCenter().DistanceTo(settings["center"]) > self.tolerance:
                raise ValueError(u"Під час калібрування змістився сам вид.")
            if keep:
                if viewport_title_delta(wanted, measured) > self.tolerance:
                    raise ValueError(u"Фінальна перевірка підпису не пройшла.")
                ident = id_value(port.Id)
                if sub.Commit() != TransactionStatus.Committed:
                    raise ValueError(u"Revit відкотив калібрування підпису.")
                return self.doc.GetElement(revit_id(ident))
            return measured
        finally:
            if sub.GetStatus() == TransactionStatus.Started:
                sub.RollBack()
            sub.Dispose()

    def copy(self, source, target, fresh_view, notes):
        original_id = id_value(target.Id)
        try:
            self.doc.Regenerate()
            wanted = viewport_title_box(source)
            line = self.line(source, wanted)
            require_line = line is not None
            if require_line:
                wanted += line
            native = hasattr(source, "LabelOffset") and hasattr(target, "LabelOffset") and hasattr(source, "LabelLineLength")
            if native:
                target.LabelOffset = source.LabelOffset
                target.LabelLineLength = source.LabelLineLength
                self.doc.Regenerate()
                if viewport_title_delta(wanted, self.measure(target, require_line)) > self.tolerance:
                    raise ValueError(u"Revit не відтворив положення підпису через LabelOffset.")
                return target, wanted, require_line, True
            if viewport_title_delta(wanted, self.measure(target, require_line)) > self.tolerance:
                view = self.doc.GetElement(target.ViewId)
                if not fresh_view or str(view.ViewType) not in ("FloorPlan", "CeilingPlan", "EngineeringPlan", "AreaPlan", "Elevation", "Section", "Detail", "DraftingView"):
                    raise ValueError(u"Калібрування Revit 2020 доступне для нових копій двовимірних видів.")
                number = target.get_Parameter(BuiltInParameter.VIEWPORT_DETAIL_NUMBER)
                settings = {"center": target.GetBoxCenter(), "type": target.GetTypeId(), "rotation": target.Rotation,
                            "number": number.AsString() if number else ""}
                view_id, sheet_id = id_value(view.Id), id_value(target.OwnerViewId)
                origin = self.guide_origin(view)
                width = max(wanted[2] - wanted[0], 10.0 / 304.8)
                def probe(parameters):
                    return self.legacy_trial(original_id, view_id, sheet_id, origin, settings, parameters, wanted, require_line)
                parameters = viewport_title_solve(probe, wanted, [0.0, 0.0, width], self.tolerance)
                target = self.legacy_trial(original_id, view_id, sheet_id, origin, settings, parameters, wanted, require_line, True)
                original_id = id_value(target.Id)
            if not require_line:
                type_element = self.doc.GetElement(target.GetTypeId())
                parameter = type_element.get_Parameter(BuiltInParameter.VIEWPORT_ATTR_SHOW_EXTENSION_LINE)
                if parameter is not None and parameter.AsInteger() != 0:
                    notes.append(u"«{}»: положення й габарити підпису зіставлено; довжину лінії окремо API не повернув.".format(
                        self.doc.GetElement(target.ViewId).Name))
            return target, wanted, require_line, True
        except OperationCanceledException:
            raise
        except Exception as exc:
            current = self.doc.GetElement(revit_id(original_id))
            if current is None:
                raise ValueError(u"Втрачено новий viewport після калібрування: {}".format(exc))
            notes.append(u"ПІДПИС ПОТРЕБУЄ ПЕРЕВІРКИ | вид {}: {}".format(id_value(current.ViewId), exc))
            return current, None, False, False


class SheetFailuresPreprocessor(IFailuresPreprocessor):
    def __init__(self, notes):
        self.notes = notes

    def PreprocessFailures(self, accessor):
        has_error = False
        for failure in list(accessor.GetFailureMessages()):
            message = u"Revit: {}".format(failure.GetDescriptionText())
            if message not in self.notes:
                self.notes.append(message)
            if failure.GetSeverity() == FailureSeverity.Warning:
                accessor.DeleteWarning(failure)
            elif failure.GetSeverity() == FailureSeverity.Error:
                has_error = True
        return FailureProcessingResult.ProceedWithRollBack if has_error else FailureProcessingResult.Continue


class SheetDuplicator(object):
    """Revit 2020 sheet recreation; all calls run in ExternalEvent.Execute."""
    def __init__(self, doc):
        self.doc = doc
        self.title_checks = []

    def sheets(self):
        return list(FilteredElementCollector(self.doc).OfClass(ViewSheet))

    def occupied_numbers(self):
        # Placeholders reserve numbers too, even though they are not copy sources.
        return set(sheet_number_key(s.SheetNumber) for s in self.sheets())

    def owned_elements(self, sheet):
        return [e for e in FilteredElementCollector(self.doc, sheet.Id).WhereElementIsNotElementType()
                if id_value(e.OwnerViewId) == id_value(sheet.Id)]

    def titleblocks(self, sheet):
        return [e for e in self.owned_elements(sheet) if e.Category is not None
                and id_value(e.Category.Id) == int(BuiltInCategory.OST_TitleBlocks)]

    def copy_parameters(self, source, target, notes):
        skip = set([int(BuiltInParameter.SHEET_NUMBER), int(BuiltInParameter.SHEET_NAME)])
        for parameter in source.Parameters:
            if parameter.IsReadOnly or id_value(parameter.Id) in skip or not parameter.HasValue:
                continue
            destination = target.get_Parameter(parameter.Definition)
            if destination is None or destination.IsReadOnly or destination.StorageType != parameter.StorageType:
                continue
            try:
                kind = parameter.StorageType
                if kind == StorageType.String:
                    value = parameter.AsString()
                    if value is None:
                        continue
                elif kind == StorageType.Double:
                    value = parameter.AsDouble()
                elif kind == StorageType.Integer:
                    value = parameter.AsInteger()
                elif kind == StorageType.ElementId:
                    value = parameter.AsElementId()
                else:
                    continue
                if kind == StorageType.String:
                    unchanged = destination.AsString() == value
                elif kind == StorageType.Double:
                    unchanged = destination.AsDouble() == value
                elif kind == StorageType.Integer:
                    unchanged = destination.AsInteger() == value
                else:
                    unchanged = id_value(destination.AsElementId()) == id_value(value)
                if unchanged:
                    continue
                if not destination.Set(value):
                    notes.append(u"Параметр «{}» не перенесено.".format(parameter.Definition.Name))
            except OperationCanceledException:
                raise
            except Exception as exc:
                notes.append(u"Параметр «{}»: {}".format(parameter.Definition.Name, exc))

    def place_titleblock(self, old, new):
        if not isinstance(old.Location, LocationPoint) or not isinstance(new.Location, LocationPoint):
            raise ValueError(u"Не вдалося визначити положення рамки листа.")
        point = old.Location.Point
        if old.Mirrored != new.Mirrored:
            ElementTransformUtils.MirrorElement(self.doc, new.Id,
                Plane.CreateByNormalAndOrigin(XYZ.BasisX, new.Location.Point))
            self.doc.Regenerate()
        current = new.GetTransform().OfVector(XYZ.BasisX)
        desired = old.GetTransform().OfVector(XYZ.BasisX)
        angle = current.AngleOnPlaneTo(desired, XYZ.BasisZ)
        if abs(angle) > 1e-9:
            start = new.Location.Point
            ElementTransformUtils.RotateElement(self.doc, new.Id, Line.CreateBound(start, start.Add(XYZ.BasisZ)), angle)
            self.doc.Regenerate()
        delta = point.Subtract(new.Location.Point)
        if delta.GetLength() > 1e-9:
            ElementTransformUtils.MoveElement(self.doc, new.Id, delta)
        self.doc.Regenerate()
        if new.Location.Point.DistanceTo(point) > 1e-6:
            raise ValueError(u"Revit не відтворив положення рамки.")
        for axis in (XYZ.BasisX, XYZ.BasisY):
            if old.GetTransform().OfVector(axis).DistanceTo(new.GetTransform().OfVector(axis)) > 1e-6:
                raise ValueError(u"Revit не відтворив поворот або дзеркальність рамки.")
        new.Pinned = old.Pinned

    def copy_viewport(self, old, target_sheet, notes):
        # Duplication AND placement share one rollback scope: no orphan views.
        sub = SubTransaction(self.doc)
        view = self.doc.GetElement(old.ViewId)
        try:
            sub.Start()
            if view is None:
                raise ValueError(u"Вихідний вид видалено.")
            local_notes = []
            if view.ViewType == ViewType.Legend:
                view_id = view.Id
            else:
                option = ViewDuplicateOption.WithDetailing
                if not view.CanViewBeDuplicated(option):
                    option = ViewDuplicateOption.Duplicate
                    local_notes.append(u"Вид «{}» скопійовано без деталізації.".format(view.Name))
                if not view.CanViewBeDuplicated(option):
                    raise ValueError(u"Revit не дозволяє дублювати цей вид.")
                view_id = view.Duplicate(option)
                ViewportTitleCopy(self.doc).title_text(view, self.doc.GetElement(view_id))
            new = Viewport.Create(self.doc, target_sheet.Id, view_id, old.GetBoxCenter())
            if new is None:
                raise ValueError(u"Revit не розмістив вид на листі.")
            new.ChangeTypeId(old.GetTypeId())
            new.Rotation = old.Rotation
            self.doc.Regenerate()
            new.SetBoxCenter(old.GetBoxCenter())
            src_num = old.get_Parameter(BuiltInParameter.VIEWPORT_DETAIL_NUMBER)
            dst_num = new.get_Parameter(BuiltInParameter.VIEWPORT_DETAIL_NUMBER)
            if src_num is not None and dst_num is not None and not dst_num.IsReadOnly:
                number = src_num.AsString()
                if number and not dst_num.Set(number):
                    local_notes.append(u"Номер виду «{}» на листі не перенесено.".format(view.Name))
            new, expected_title, has_line, matched = ViewportTitleCopy(self.doc).copy(
                old, new, view.ViewType != ViewType.Legend, local_notes)
            title_check = {"sheet_uid": target_sheet.UniqueId, "id": id_value(new.Id), "uid": new.UniqueId,
                           "view_name": view.Name, "wanted": expected_title, "line": has_line,
                           "center": new.GetBoxCenter(), "type": new.GetTypeId(), "rotation": new.Rotation}
            if sub.Commit() != TransactionStatus.Committed:
                raise ValueError(u"Revit відкотив розміщення виду.")
            if matched:
                self.title_checks.append(title_check)
            notes.extend(local_notes)
            return True
        except OperationCanceledException:
            raise
        except Exception as exc:
            notes.append(u"Вид «{}» пропущено: {}".format(view.Name if view else id_value(old.ViewId), exc))
            return False
        finally:
            if sub.GetStatus() == TransactionStatus.Started:
                sub.RollBack()
            sub.Dispose()

    def check_titles_after_commit(self, target_id, notes):
        sheet = self.doc.GetElement(revit_id(target_id))
        if sheet is None:
            raise ValueError(u"Новий лист видалено під час завершення транзакції.")
        reader = ViewportTitleCopy(self.doc)
        for check in self.title_checks:
            if check["sheet_uid"] != sheet.UniqueId:
                continue
            port = self.doc.GetElement(revit_id(check["id"]))
            try:
                if port is None or port.UniqueId != check["uid"]:
                    raise ValueError(u"Новий viewport видалено або замінено.")
                if port.GetBoxCenter().DistanceTo(check["center"]) > reader.tolerance:
                    raise ValueError(u"Сам вид змістився після завершення транзакції.")
                if port.GetTypeId() != check["type"] or port.Rotation != check["rotation"]:
                    raise ValueError(u"Змінилися тип або поворот viewport.")
                delta = viewport_title_delta(check["wanted"], reader.measure(port, check["line"]))
                if delta > reader.tolerance:
                    raise ValueError(u"Revit змінив підпис після завершення: різниця {:.2f} мм.".format(delta * 304.8))
            except OperationCanceledException:
                raise
            except Exception as exc:
                notes.append(u"ПІДПИС ПОТРЕБУЄ ПЕРЕВІРКИ | «{}»: {}".format(check["view_name"], exc))

    def copy_schedules(self, instances, target_sheet, notes):
        groups = {}
        for instance in instances:
            if not instance.IsTitleblockRevisionSchedule:
                groups.setdefault(id_value(instance.ScheduleId), []).append(instance)
        count = 0
        for schedule_id, placements in groups.items():
            schedule = self.doc.GetElement(revit_id(schedule_id))
            sub = SubTransaction(self.doc)
            try:
                sub.Start()
                if schedule is None or not schedule.CanViewBeDuplicated(ViewDuplicateOption.Duplicate):
                    raise ValueError(u"Revit не дозволяє дублювати специфікацію.")
                new_id = schedule.Duplicate(ViewDuplicateOption.Duplicate)
                for old in placements:
                    new = ScheduleSheetInstance.Create(self.doc, target_sheet.Id, new_id, old.Point)
                    if new is None:
                        raise ValueError(u"Специфікацію не розміщено.")
                    new.Rotation = old.Rotation
                    new.Point = old.Point
                if sub.Commit() != TransactionStatus.Committed:
                    raise ValueError(u"Revit відкотив розміщення специфікації.")
                count += len(placements)
            except OperationCanceledException:
                raise
            except Exception as exc:
                notes.append(u"Специфікація «{}» пропущена: {}".format(schedule.Name if schedule else schedule_id, exc))
            finally:
                if sub.GetStatus() == TransactionStatus.Started:
                    sub.RollBack()
                sub.Dispose()
        return count

    def duplicate_one(self, source, job, options):
        notes = []
        frames = self.titleblocks(source)
        type_id = frames[0].GetTypeId() if frames else ElementId.InvalidElementId
        target = ViewSheet.Create(self.doc, type_id)
        target.SheetNumber, target.Name = job["number"].strip(), job["name"].strip()
        if options["sheet_parameters"]:
            self.copy_parameters(source, target, notes)
            if options.get("copy_revisions", True):
                target.SetAdditionalRevisionIds(source.GetAdditionalRevisionIds())
        if frames:
            self.doc.Regenerate()
            initial = self.titleblocks(target)
            if len(initial) != 1:
                raise ValueError(u"Не вдалося отримати рамку нового листа.")
            for index, frame in enumerate(frames):
                if index == 0:
                    new = initial[0]
                else:
                    symbol = self.doc.GetElement(frame.GetTypeId())
                    if not symbol.IsActive:
                        symbol.Activate()
                        self.doc.Regenerate()
                    new = self.doc.Create.NewFamilyInstance(frame.Location.Point, symbol, target)
                if options["titleblock_parameters"]:
                    self.copy_parameters(frame, new, notes)
                self.place_titleblock(frame, new)
        # Sheet identity is never copied through sheet/titleblock parameters.
        target.SheetNumber, target.Name = job["number"].strip(), job["name"].strip()
        owned = self.owned_elements(source)
        views, schedules = 0, 0
        if options["with_views"]:
            for ident in source.GetAllViewports():
                old = self.doc.GetElement(ident)
                if old is not None and self.copy_viewport(old, target, notes):
                    views += 1
            schedules = self.copy_schedules([e for e in owned if isinstance(e, ScheduleSheetInstance)], target, notes)
        annotations = []
        for element in (owned if options.get("sheet_annotations", True) else []):
            if isinstance(element, (Viewport, ScheduleSheetInstance)):
                continue
            if element.Category is not None and id_value(element.Category.Id) == int(BuiltInCategory.OST_TitleBlocks):
                continue
            if element.GetType().Name in ("GuideGrid", "PanelScheduleSheetInstance"):
                notes.append(u"Елемент {} ({}) не підтримує цей спосіб копіювання.".format(id_value(element.Id), element.GetType().Name))
                continue
            annotations.append(element)
        ids = set(id_value(e.Id) for e in annotations)
        annotations = [e for e in annotations if id_value(e.GroupId) not in ids]
        if annotations and options.get("sheet_annotations", True):
            copy_options = CopyPasteOptions()
            try:
                ElementTransformUtils.CopyElements(source, List[ElementId]([e.Id for e in annotations]),
                    target, Transform.Identity, copy_options)
            finally:
                copy_options.Dispose()
        return {"target_id": id_value(target.Id), "notes": notes, "views": views, "schedules": schedules}

    def run(self, jobs, options):
        if not jobs:
            raise ValueError(u"Виберіть хоча б один лист.")
        if self.doc.IsReadOnly or self.doc.IsFamilyDocument:
            raise ValueError(u"Відкрийте проєкт Revit, доступний для редагування.")
        errors = sheet_plan_errors(jobs, self.occupied_numbers())
        sources = {}
        for job in jobs:
            ident = job["source_id"]
            source = self.doc.GetElement(revit_id(ident))
            if not isinstance(source, ViewSheet) or source.IsPlaceholder or source.UniqueId != job["source_uid"]:
                errors[ident] = u"Вихідний лист змінився. Оновіть список."
            elif source.SheetNumber != job["source_number"] or source.Name != job["source_name"]:
                errors[ident] = u"Номер або назва джерела змінилися. Оновіть список."
            elif not NamingUtils.IsValidName(job["name"].strip()):
                errors[ident] = u"Нова назва містить символи, заборонені Revit."
            else:
                sources[ident] = source
        if errors:
            raise ValueError(u"Виправте план копіювання:\n{}".format(u"\n".join(
                u"{}: {}".format(job["number"], errors[job["source_id"]]) for job in jobs if job["source_id"] in errors)))
        report = []
        group = TransactionGroup(self.doc, "Duplicate sheets")
        try:
            group.Start()
            for job in jobs:
                entry = dict(job)
                entry.update({"status": "failed", "notes": [], "target_id": None})
                transaction = Transaction(self.doc, "Duplicate sheet: {}".format(job["number"]))
                failures = []
                try:
                    transaction.Start()
                    failure_options = transaction.GetFailureHandlingOptions()
                    failure_options.SetFailuresPreprocessor(SheetFailuresPreprocessor(failures))
                    failure_options.SetClearAfterRollback(True)
                    transaction.SetFailureHandlingOptions(failure_options)
                    details = self.duplicate_one(sources[job["source_id"]], job, options)
                    if transaction.Commit() != TransactionStatus.Committed:
                        raise ValueError(u"Revit відкотив створення листа.")
                    self.check_titles_after_commit(details["target_id"], details["notes"])
                    details["notes"].extend(failures)
                    entry.update(details)
                    entry["status"] = "created"
                except OperationCanceledException:
                    raise
                except Exception as exc:
                    entry["notes"] = [str(exc)] + failures
                finally:
                    if transaction.GetStatus() == TransactionStatus.Started:
                        transaction.RollBack()
                    transaction.Dispose()
                report.append(entry)
            for entry in report:
                if entry["status"] == "created":
                    sheet = self.doc.GetElement(revit_id(entry["target_id"]))
                    if (sheet is None or sheet.SheetNumber != entry["number"].strip()
                            or sheet.Name != entry["name"].strip()):
                        raise ValueError(u"Revit змінив результат під час завершення. Набір відкочено.")
            if group.Assimilate() != TransactionStatus.Committed:
                raise ValueError(u"Revit не завершив копіювання набору; зміни відкочено.")
            return report
        finally:
            if group.GetStatus() == TransactionStatus.Started:
                group.RollBack()
            group.Dispose()




def revit_id(value):
    if isinstance(value, ElementId):
        return value
    if hasattr(ElementId, "Value"):
        return ElementId(Int64(int(value)))
    if int(value) < -2147483648 or int(value) > 2147483647:
        raise ValueError("This Revit version cannot represent the requested 64-bit element ID.")
    return ElementId(Int32(int(value)))

def id_value(value):
    if value is None:
        return -1
    return int(value.Value) if hasattr(value,"Value") else int(value.IntegerValue)

# Embedded package rules.
# -*- coding: utf-8 -*-
"""Pure rules, shared by the Revit command and the offline tests."""
import re

PRESETS = {
    "Guest Bathroom / Shower": ["TITLE", "KEY PLAN, 3D VIEW", "ENTRY DOOR AND SHOWER THRESHOLD", "VANITY COUNTERTOP", "STONE SCHEDULE"],
    "Guest Bathroom / Bathtub": ["TITLE", "KEY PLAN, 3D VIEW", "ENTRY DOOR THRESHOLD", "VANITY COUNTERTOP", "TUB DECK", "STONE SCHEDULE"],
    # Master Bathroom: wall sheets (A/B, C/D, ... — their count follows the room), door trims, niche, schedule.
    "Master Bathroom / WC and Shower": ["KEY PLAN, 3D VIEW", "WALLS", "ENTRY DOOR TRIM", "WC AND SHOWER", "SHOWER NICHE", "STONE SCHEDULE"],
    "Master Bathroom / Shower door trim": ["KEY PLAN, 3D VIEW", "WALLS", "ENTRY DOOR TRIM", "SHOWER DOOR TRIM", "WC DOOR TRIM", "SHOWER NICHE", "STONE SCHEDULE"],
}


CYR_TO_LAT = {
    u'А': 'A', u'В': 'B', u'С': 'C', u'Е': 'E', u'Н': 'H', u'К': 'K', u'М': 'M', u'О': 'O', u'Р': 'P', u'Т': 'T', u'Х': 'X',
    u'а': 'a', u'в': 'b', u'с': 'c', u'е': 'e', u'н': 'h', u'к': 'k', u'м': 'm', u'о': 'o', u'р': 'p', u'т': 't', u'х': 'x'
}


def clean_mark(s):
    if not s:
        return ''
    return ''.join(CYR_TO_LAT.get(ch, ch) for ch in s)


def role(mark):
    cleaned = clean_mark(mark or '')
    match = re.search(r"(?:^|[-\s_])((?:TH|TD|T|B|W|N|F|V|R)[\d.]*[A-Z]*)\s*$", cleaned.strip(), re.I)
    return match.group(1).upper() if match else None


def pair_by_mark(source, target):
    """Return only unambiguous suggestions; never resolve a collision by order."""
    result = {}
    for item in source:
        key = role(item["mark"])
        if key and sum(role(x["mark"]) == key for x in source) == 1:
            matches = [x for x in target if role(x["mark"]) == key]
            if len(matches) == 1:
                result[item["uid"]] = matches[0]["uid"]
    # Second pass: an identical Mark that is unique on both sides (e.g. W13, R13).
    used = set(result.values())
    for item in source:
        mark_text = (item["mark"] or "").strip()
        if item["uid"] in result or not mark_text:
            continue
        if sum((x["mark"] or "").strip() == mark_text for x in source) != 1:
            continue
        matches = [x for x in target if (x["mark"] or "").strip() == mark_text]
        if len(matches) == 1 and matches[0]["uid"] not in used:
            result[item["uid"]] = matches[0]["uid"]
            used.add(matches[0]["uid"])
    return result


def validate_mapping(source, target, mapping):
    """Return (pairs, skipped, extras).

    mapping[source] = target uid, or '' for a reference stone deliberately left without a pair.
    A missing/None entry means "not decided yet". Target stones that nobody uses are extras
    (a wider room has more stone than the reference).
    """
    if set(source) & set(target):
        raise ValueError("Reference stones and target stones must be different elements.")
    undecided = [x for x in source if mapping.get(x) is None]
    if undecided:
        raise ValueError("Undecided reference stones: {}.".format(len(undecided)))
    pairs = dict((k, v) for k, v in mapping.items() if k in set(source) and v)
    skipped = [x for x in source if not mapping.get(x)]
    values = list(pairs.values())
    if not pairs:
        raise ValueError("At least one reference stone needs a new stone.")
    if len(values) != len(set(values)):
        raise ValueError("Two source stones cannot use the same target.")
    if not set(values) <= set(target):
        raise ValueError("A paired stone is not in the selected target stone.")
    extras = [x for x in target if x not in set(values)]
    return pairs, skipped, extras


def parse_replacements(text):
    pairs = []
    for line in text.splitlines():
        if not line.strip():
            continue
        if "=>" not in line:
            raise ValueError("Use: old text => new text")
        old, new = [s.strip() for s in line.split("=>", 1)]
        if not old:
            raise ValueError("Replacement source cannot be empty.")
        if old in [p[0] for p in pairs]:
            raise ValueError("Duplicate replacement source: " + old)
        pairs.append((old, new))
    return pairs


def replace_text(text, pairs):
    """One pass, longest source first. Inserted text is never replaced again."""
    changes = dict(pairs)
    if not changes:
        return text
    pattern = "|".join(re.escape(s) for s in sorted(changes, key=len, reverse=True))
    return re.sub(pattern, lambda m: changes[m.group(0)], text or "")


def check_numbers(numbers, occupied):
    clean = [x.strip().lower() for x in numbers]
    if any(not x for x in clean):
        raise ValueError("Sheet number cannot be empty.")
    if len(clean) != len(set(clean)):
        raise ValueError("Duplicate proposed sheet numbers.")
    conflicts = set(clean) & set(x.strip().lower() for x in occupied)
    if conflicts:
        raise ValueError("Sheet numbers already exist: " + ", ".join(sorted(conflicts)))


def layout_issues(bounds, boxes, tolerance=0.5/304.8):
    issues = []
    for i, (label, b) in enumerate(boxes):
        if b[0] < bounds[0]-tolerance or b[1] < bounds[1]-tolerance or b[2] > bounds[2]+tolerance or b[3] > bounds[3]+tolerance:
            issues.append("Outside sheet: " + label)
        for other, a in boxes[:i]:
            if min(a[2], b[2])-max(a[0], b[0]) > tolerance and min(a[3], b[3])-max(a[1], b[1]) > tolerance:
                issues.append("Overlapping bounds: " + other + " / " + label)
    return issues

from Autodesk.Revit.UI import TaskDialog, TaskDialogCommonButtons, TaskDialogResult
from Autodesk.Revit.UI.Selection import ISelectionFilter
from System.Windows import Window, WindowStartupLocation
from System.Windows.Controls import Button, TextBox, ListBox, ListBoxItem, ComboBox, ComboBoxItem, SelectionMode, ScrollViewer, Label
from System.Windows.Automation import AutomationProperties

VERSION = '0.5.9'
SET_GUID = Guid('6fe7c9ec-5304-4620-b6d5-7cdedcf2be01')
SET_PARAMETER = 'RSB_SetId'
DATA = os.path.join(System.Environment.GetFolderPath(System.Environment.SpecialFolder.LocalApplicationData), 'RoomSetBuilder', 'data')
uiapp = __revit__
uidoc = uiapp.ActiveUIDocument
doc = uidoc.Document if uidoc else None


class Cancelled(Exception):
    pass


def fail(message):
    raise ValueError(message)


def now():
    return datetime.datetime.now().strftime('%Y%m%d_%H%M%S')


def write_json(path, data):
    directory = os.path.dirname(path)
    if not os.path.isdir(directory):
        os.makedirs(directory)
    with codecs.open(path, 'w', 'utf-8') as stream:
        json.dump(data, stream, ensure_ascii=False, indent=2)


def read_json(path):
    with codecs.open(path, 'r', 'utf-8') as stream:
        return json.load(stream)


def eid(element):
    return id_value(element.Id)


def element(uid):
    found = doc.GetElement(uid)
    if found is None:
        fail(u'Еталон містить видалений елемент: ' + uid)
    return found


def title(element):
    try:
        return element.Name
    except Exception:
        return DB.Element.Name.GetValue(element)


def occupied_numbers_and_names():
    """Sheet numbers and non-sheet view names in ONE pass over the document's views."""
    numbers, names = [], []
    for v in FilteredElementCollector(doc).OfClass(View):
        if isinstance(v, ViewSheet):
            numbers.append(v.SheetNumber)
        else:
            names.append(title(v))
    return numbers, names


def mark(element):
    parameter = element.get_Parameter(BuiltInParameter.ALL_MODEL_MARK)
    return (parameter.AsString() or '') if parameter else ''


def text_value(element, name):
    """Value of a parameter from the Text group (instance first, then type), as a string."""
    sources = [element]
    try:
        type_element = doc.GetElement(element.GetTypeId())
        if type_element:
            sources.append(type_element)
    except Exception:
        pass
    for source in sources:
        try:
            parameter = source.LookupParameter(name)
        except Exception:
            parameter = None
        if parameter and parameter.HasValue:
            value = parameter.AsString() or parameter.AsValueString() or ''
            if value.strip():
                return value.strip()
    return ''


def stone_code(element):
    """Stone role from the Text group: Type + Column Number, e.g. TH + 1 = TH1."""
    return (text_value(element, 'Type') + text_value(element, 'Column Number')).replace(' ', '')


def stone_key(element):
    """Identifier for pairing/labels: normalized role from Mark when filled, otherwise stone_code."""
    m = mark(element)
    r = role(m) if m else None
    return r or m or stone_code(element)


def stone_label(element):
    extra = u' / '.join(x for x in (text_value(element, 'Room Type'), text_value(element, 'Unit Number')) if x)
    return u'{} | {} | ID {}'.format(mark(element) or stone_key(element) or title(element), extra or title(element), eid(element))


class Choice(object):
    def __init__(self, label, value):
        self.label, self.value = label, value

    def ToString(self):
        return self.label

    def __str__(self):
        return self.label


KEEP = []  # strong references to open modeless windows


def err_text(exc):
    """Safe text of an exception for IronPython 2.7 (no UnicodeEncodeError on Cyrillic)."""
    try:
        if exc.args and isinstance(exc.args[0], basestring):
            return exc.args[0]
        return unicode(exc)
    except Exception:
        return repr(exc)


def err_where():
    """Де саме впало: тип винятку + останні кадри traceback (для діагностики відкату)."""
    try:
        et, ev, tb = sys.exc_info()
        frames = traceback.extract_tb(tb)[-3:]
        parts = [u'{}:{} {}'.format(os.path.basename(f[0]), f[1], f[2]) for f in frames]
        return u'\n[{}] '.format(getattr(et, '__name__', et)) + u' <- '.join(reversed(parts))
    except Exception:
        return u''


def soft_step(label, func, omissions, default=None):
    """Некритичний пізній крок: збій не відкочує комплект, а лишається зауваженням у звіті."""
    try:
        return func()
    except (Cancelled, OperationCanceledException):
        raise
    except Exception as exc:
        try:
            print(u'[{}] '.format(label) + traceback.format_exc())
        except Exception:
            pass
        omissions.append(u'{}: крок не виконано ({}){}'.format(label, err_text(exc), err_where()))
        return default


THEME_BASE = u"""
<Style x:Key="KeyboardFocus">
  <Setter Property="Control.Template">
    <Setter.Value><ControlTemplate><Border Margin="-3" CornerRadius="10" BorderBrush="#007AFF" BorderThickness="2"/></ControlTemplate></Setter.Value>
  </Setter>
</Style>
<Style TargetType="Button">
  <Setter Property="Background" Value="#E9E9EE"/>
  <Setter Property="Foreground" Value="#1C1C1E"/>
  <Setter Property="BorderThickness" Value="0"/>
  <Setter Property="Padding" Value="16,7"/>
  <Setter Property="MinHeight" Value="32"/>
  <Setter Property="Cursor" Value="Hand"/>
  <Setter Property="FocusVisualStyle" Value="{StaticResource KeyboardFocus}"/>
  <Setter Property="Template">
    <Setter.Value>
      <ControlTemplate TargetType="Button">
        <Grid>
          <Border x:Name="Bd" CornerRadius="8" Background="{TemplateBinding Background}"/>
          <Border x:Name="Ov" CornerRadius="8" Background="#14000000" Opacity="0" IsHitTestVisible="False"/>
          <ContentPresenter Margin="{TemplateBinding Padding}" HorizontalAlignment="Center" VerticalAlignment="Center" RecognizesAccessKey="True"/>
        </Grid>
        <ControlTemplate.Triggers>
          <Trigger Property="IsMouseOver" Value="True"><Setter TargetName="Ov" Property="Opacity" Value="1"/></Trigger>
          <Trigger Property="IsPressed" Value="True"><Setter TargetName="Ov" Property="Background" Value="#2A000000"/><Setter TargetName="Ov" Property="Opacity" Value="1"/></Trigger>
          <Trigger Property="IsEnabled" Value="False"><Setter Property="Opacity" Value="0.4"/></Trigger>
        </ControlTemplate.Triggers>
      </ControlTemplate>
    </Setter.Value>
  </Setter>
  <Style.Triggers>
    <Trigger Property="IsDefault" Value="True">
      <Setter Property="Background" Value="#007AFF"/>
      <Setter Property="Foreground" Value="#FFFFFF"/>
      <Setter Property="FontWeight" Value="SemiBold"/>
    </Trigger>
  </Style.Triggers>
</Style>
<Style TargetType="TextBox">
  <Setter Property="Background" Value="#FFFFFF"/>
  <Setter Property="BorderBrush" Value="#D1D1D6"/>
  <Setter Property="BorderThickness" Value="1"/>
  <Setter Property="Padding" Value="8,6"/>
  <Setter Property="Template">
    <Setter.Value>
      <ControlTemplate TargetType="TextBox">
        <Border x:Name="Bd" CornerRadius="8" Background="{TemplateBinding Background}" BorderBrush="{TemplateBinding BorderBrush}" BorderThickness="{TemplateBinding BorderThickness}">
          <ScrollViewer x:Name="PART_ContentHost" Margin="{TemplateBinding Padding}" Focusable="False"/>
        </Border>
        <ControlTemplate.Triggers>
          <Trigger Property="IsKeyboardFocused" Value="True"><Setter TargetName="Bd" Property="BorderBrush" Value="#007AFF"/></Trigger>
          <Trigger Property="IsEnabled" Value="False"><Setter Property="Opacity" Value="0.5"/></Trigger>
        </ControlTemplate.Triggers>
      </ControlTemplate>
    </Setter.Value>
  </Setter>
</Style>
<Style TargetType="ListBox">
  <Setter Property="Background" Value="Transparent"/>
  <Setter Property="BorderThickness" Value="0"/>
  <Setter Property="Padding" Value="0,0,4,0"/>
  <Setter Property="ScrollViewer.HorizontalScrollBarVisibility" Value="Disabled"/>
  <Setter Property="Template">
    <Setter.Value>
      <ControlTemplate TargetType="ListBox">
        <ScrollViewer Focusable="False" Padding="{TemplateBinding Padding}" VerticalScrollBarVisibility="Auto" HorizontalScrollBarVisibility="Disabled">
          <ItemsPresenter/>
        </ScrollViewer>
      </ControlTemplate>
    </Setter.Value>
  </Setter>
</Style>
<Style TargetType="ListBoxItem">
  <Setter Property="Background" Value="Transparent"/>
  <Setter Property="BorderThickness" Value="0"/>
  <Setter Property="Margin" Value="0,1"/>
  <Setter Property="Padding" Value="10,7"/>
  <Setter Property="HorizontalContentAlignment" Value="Stretch"/>
  <Setter Property="FocusVisualStyle" Value="{StaticResource KeyboardFocus}"/>
  <Setter Property="Template">
    <Setter.Value>
      <ControlTemplate TargetType="ListBoxItem">
        <Border x:Name="Bd" CornerRadius="8" Background="{TemplateBinding Background}">
          <ContentPresenter Margin="{TemplateBinding Padding}" HorizontalAlignment="{TemplateBinding HorizontalContentAlignment}" VerticalAlignment="Center"/>
        </Border>
        <ControlTemplate.Triggers>
          <Trigger Property="IsMouseOver" Value="True"><Setter TargetName="Bd" Property="Background" Value="#F2F2F7"/></Trigger>
          <Trigger Property="IsSelected" Value="True"><Setter TargetName="Bd" Property="Background" Value="#E5F0FF"/></Trigger>
        </ControlTemplate.Triggers>
      </ControlTemplate>
    </Setter.Value>
  </Setter>
</Style>
<Style TargetType="Label">
  <Setter Property="FontWeight" Value="SemiBold"/>
  <Setter Property="FontSize" Value="12"/>
  <Setter Property="Padding" Value="2,8,0,4"/>
  <Setter Property="Foreground" Value="#6E6E73"/>
</Style>
"""

THEME_COMMON = u"""
<Style x:Key="ScrollRepeat" TargetType="RepeatButton">
  <Setter Property="Focusable" Value="False"/>
  <Setter Property="IsTabStop" Value="False"/>
  <Setter Property="Template">
    <Setter.Value>
      <ControlTemplate TargetType="RepeatButton"><Border Background="Transparent"/></ControlTemplate>
    </Setter.Value>
  </Setter>
</Style>
<Style x:Key="ScrollThumb" TargetType="Thumb">
  <Setter Property="Template">
    <Setter.Value>
      <ControlTemplate TargetType="Thumb">
        <Border x:Name="Th" Margin="2" CornerRadius="4" Background="#C7C7CC"/>
        <ControlTemplate.Triggers>
          <Trigger Property="IsMouseOver" Value="True"><Setter TargetName="Th" Property="Background" Value="#8E8E93"/></Trigger>
          <Trigger Property="IsDragging" Value="True"><Setter TargetName="Th" Property="Background" Value="#636366"/></Trigger>
        </ControlTemplate.Triggers>
      </ControlTemplate>
    </Setter.Value>
  </Setter>
</Style>
<ControlTemplate x:Key="VScrollTpl" TargetType="ScrollBar">
  <Grid Background="Transparent">
    <Track x:Name="PART_Track" IsDirectionReversed="True">
      <Track.DecreaseRepeatButton><RepeatButton Command="ScrollBar.PageUpCommand" Style="{StaticResource ScrollRepeat}"/></Track.DecreaseRepeatButton>
      <Track.Thumb><Thumb Style="{StaticResource ScrollThumb}"/></Track.Thumb>
      <Track.IncreaseRepeatButton><RepeatButton Command="ScrollBar.PageDownCommand" Style="{StaticResource ScrollRepeat}"/></Track.IncreaseRepeatButton>
    </Track>
  </Grid>
</ControlTemplate>
<ControlTemplate x:Key="HScrollTpl" TargetType="ScrollBar">
  <Grid Background="Transparent">
    <Track x:Name="PART_Track" IsDirectionReversed="False">
      <Track.DecreaseRepeatButton><RepeatButton Command="ScrollBar.PageLeftCommand" Style="{StaticResource ScrollRepeat}"/></Track.DecreaseRepeatButton>
      <Track.Thumb><Thumb Style="{StaticResource ScrollThumb}"/></Track.Thumb>
      <Track.IncreaseRepeatButton><RepeatButton Command="ScrollBar.PageRightCommand" Style="{StaticResource ScrollRepeat}"/></Track.IncreaseRepeatButton>
    </Track>
  </Grid>
</ControlTemplate>
<Style TargetType="ScrollBar">
  <Setter Property="Background" Value="Transparent"/>
  <Setter Property="Width" Value="11"/>
  <Setter Property="MinWidth" Value="11"/>
  <Setter Property="Template" Value="{StaticResource VScrollTpl}"/>
  <Style.Triggers>
    <Trigger Property="Orientation" Value="Horizontal">
      <Setter Property="Width" Value="Auto"/>
      <Setter Property="MinWidth" Value="0"/>
      <Setter Property="Height" Value="11"/>
      <Setter Property="MinHeight" Value="11"/>
      <Setter Property="Template" Value="{StaticResource HScrollTpl}"/>
    </Trigger>
  </Style.Triggers>
</Style>
<Style TargetType="CheckBox">
  <Setter Property="Cursor" Value="Hand"/>
  <Setter Property="Template">
    <Setter.Value>
      <ControlTemplate TargetType="CheckBox">
        <Grid Background="Transparent">
          <Grid.ColumnDefinitions><ColumnDefinition Width="Auto"/><ColumnDefinition Width="*"/></Grid.ColumnDefinitions>
          <Border x:Name="Bx" Width="18" Height="18" CornerRadius="5" Background="#FFFFFF" BorderBrush="#C7C7CC" BorderThickness="1.5" VerticalAlignment="Center">
            <Grid>
              <Path x:Name="Ck" Data="M3.5,8.5 L7,12 L13.5,4.5" Stroke="#FFFFFF" StrokeThickness="2" StrokeStartLineCap="Round" StrokeEndLineCap="Round" StrokeLineJoin="Round" Visibility="Collapsed" HorizontalAlignment="Center" VerticalAlignment="Center"/>
              <Border x:Name="Dh" Width="8" Height="2" CornerRadius="1" Background="#FFFFFF" Visibility="Collapsed" HorizontalAlignment="Center" VerticalAlignment="Center"/>
            </Grid>
          </Border>
          <ContentPresenter Grid.Column="1" Margin="8,0,0,0" VerticalAlignment="Center" RecognizesAccessKey="True"/>
        </Grid>
        <ControlTemplate.Triggers>
          <Trigger Property="IsMouseOver" Value="True"><Setter TargetName="Bx" Property="BorderBrush" Value="#8E8E93"/></Trigger>
          <Trigger Property="IsChecked" Value="True">
            <Setter TargetName="Bx" Property="Background" Value="#007AFF"/>
            <Setter TargetName="Bx" Property="BorderBrush" Value="#007AFF"/>
            <Setter TargetName="Ck" Property="Visibility" Value="Visible"/>
          </Trigger>
          <Trigger Property="IsChecked" Value="{x:Null}">
            <Setter TargetName="Bx" Property="Background" Value="#007AFF"/>
            <Setter TargetName="Bx" Property="BorderBrush" Value="#007AFF"/>
            <Setter TargetName="Dh" Property="Visibility" Value="Visible"/>
          </Trigger>
          <Trigger Property="IsEnabled" Value="False"><Setter Property="Opacity" Value="0.45"/></Trigger>
        </ControlTemplate.Triggers>
      </ControlTemplate>
    </Setter.Value>
  </Setter>
</Style>
<Style TargetType="ComboBoxItem">
  <Setter Property="Padding" Value="10,6"/>
  <Setter Property="Foreground" Value="#1C1C1E"/>
  <Setter Property="HorizontalContentAlignment" Value="Stretch"/>
  <Setter Property="Template">
    <Setter.Value>
      <ControlTemplate TargetType="ComboBoxItem">
        <Border x:Name="Bd" CornerRadius="6" Margin="0,1" Background="Transparent" Padding="{TemplateBinding Padding}">
          <ContentPresenter HorizontalAlignment="{TemplateBinding HorizontalContentAlignment}" VerticalAlignment="Center"/>
        </Border>
        <ControlTemplate.Triggers>
          <Trigger Property="IsSelected" Value="True"><Setter TargetName="Bd" Property="Background" Value="#E5F0FF"/></Trigger>
          <Trigger Property="IsHighlighted" Value="True">
            <Setter TargetName="Bd" Property="Background" Value="#007AFF"/>
            <Setter Property="Foreground" Value="#FFFFFF"/>
          </Trigger>
          <Trigger Property="IsEnabled" Value="False"><Setter Property="Opacity" Value="0.4"/></Trigger>
        </ControlTemplate.Triggers>
      </ControlTemplate>
    </Setter.Value>
  </Setter>
</Style>
<Style TargetType="ComboBox">
  <Setter Property="Padding" Value="10,5,28,5"/>
  <Setter Property="MinHeight" Value="32"/>
  <Setter Property="Background" Value="#FFFFFF"/>
  <Setter Property="BorderBrush" Value="#D1D1D6"/>
  <Setter Property="BorderThickness" Value="1"/>
  <Setter Property="Foreground" Value="#1C1C1E"/>
  <Setter Property="Template">
    <Setter.Value>
      <ControlTemplate TargetType="ComboBox">
        <Grid>
          <Border x:Name="Bd" CornerRadius="8" Background="{TemplateBinding Background}" BorderBrush="{TemplateBinding BorderBrush}" BorderThickness="{TemplateBinding BorderThickness}"/>
          <ToggleButton x:Name="Tg" Focusable="False" ClickMode="Press" IsChecked="{Binding IsDropDownOpen, Mode=TwoWay, RelativeSource={RelativeSource TemplatedParent}}">
            <ToggleButton.Template>
              <ControlTemplate TargetType="ToggleButton">
                <Border Background="Transparent">
                  <TextBlock Text="&#xE70D;" FontFamily="Segoe Fluent Icons, Segoe MDL2 Assets" FontSize="10" Foreground="#8E8E93" HorizontalAlignment="Right" VerticalAlignment="Center" Margin="0,0,10,0"/>
                </Border>
              </ControlTemplate>
            </ToggleButton.Template>
          </ToggleButton>
          <ContentPresenter x:Name="Cp" IsHitTestVisible="False" Content="{TemplateBinding SelectionBoxItem}" ContentTemplate="{TemplateBinding SelectionBoxItemTemplate}" ContentStringFormat="{TemplateBinding SelectionBoxItemStringFormat}" Margin="{TemplateBinding Padding}" HorizontalAlignment="Left" VerticalAlignment="Center"/>
          <TextBox x:Name="PART_EditableTextBox" Style="{x:Null}" Visibility="Collapsed" Background="Transparent" BorderThickness="0" Focusable="True" IsReadOnly="{TemplateBinding IsReadOnly}" Margin="8,0,28,0" VerticalAlignment="Center" HorizontalAlignment="Stretch"/>
          <Popup x:Name="PART_Popup" Placement="Bottom" IsOpen="{TemplateBinding IsDropDownOpen}" AllowsTransparency="True" Focusable="False" PopupAnimation="Fade">
            <Grid MinWidth="{TemplateBinding ActualWidth}" MaxHeight="{TemplateBinding MaxDropDownHeight}" Margin="0,2,12,14">
              <Border CornerRadius="10" Background="#FFFFFF" BorderBrush="#26000000" BorderThickness="1">
                <Border.Effect><DropShadowEffect BlurRadius="14" ShadowDepth="3" Opacity="0.25" Color="Black"/></Border.Effect>
                <ScrollViewer Margin="4" SnapsToDevicePixels="True"><StackPanel IsItemsHost="True" KeyboardNavigation.DirectionalNavigation="Contained"/></ScrollViewer>
              </Border>
            </Grid>
          </Popup>
        </Grid>
        <ControlTemplate.Triggers>
          <Trigger Property="IsEditable" Value="True">
            <Setter TargetName="PART_EditableTextBox" Property="Visibility" Value="Visible"/>
            <Setter TargetName="Cp" Property="Visibility" Value="Collapsed"/>
          </Trigger>
          <Trigger Property="IsKeyboardFocusWithin" Value="True"><Setter TargetName="Bd" Property="BorderBrush" Value="#007AFF"/></Trigger>
          <Trigger Property="IsEnabled" Value="False"><Setter Property="Opacity" Value="0.5"/></Trigger>
        </ControlTemplate.Triggers>
      </ControlTemplate>
    </Setter.Value>
  </Setter>
</Style>
<Style TargetType="ProgressBar">
  <Setter Property="Foreground" Value="#007AFF"/>
  <Setter Property="Background" Value="#E5E5EA"/>
  <Setter Property="Template">
    <Setter.Value>
      <ControlTemplate TargetType="ProgressBar">
        <Grid Height="8" VerticalAlignment="Center">
          <Border x:Name="PART_Track" CornerRadius="4" Background="{TemplateBinding Background}"/>
          <Border x:Name="PART_Indicator" CornerRadius="4" Background="{TemplateBinding Foreground}" HorizontalAlignment="Left"/>
        </Grid>
      </ControlTemplate>
    </Setter.Value>
  </Setter>
</Style>
<Style TargetType="TabItem">
  <Setter Property="Foreground" Value="#3A3A3C"/>
  <Setter Property="Cursor" Value="Hand"/>
  <Setter Property="Template">
    <Setter.Value>
      <ControlTemplate TargetType="TabItem">
        <Border x:Name="Bd" CornerRadius="6" Background="Transparent" Padding="14,5" MinWidth="80">
          <ContentPresenter ContentSource="Header" HorizontalAlignment="Center" VerticalAlignment="Center"/>
        </Border>
        <ControlTemplate.Triggers>
          <Trigger Property="IsMouseOver" Value="True"><Setter TargetName="Bd" Property="Background" Value="#14000000"/></Trigger>
          <Trigger Property="IsSelected" Value="True">
            <Setter TargetName="Bd" Property="Background" Value="#FFFFFF"/>
            <Setter Property="FontWeight" Value="SemiBold"/>
          </Trigger>
        </ControlTemplate.Triggers>
      </ControlTemplate>
    </Setter.Value>
  </Setter>
</Style>
<Style TargetType="TabControl">
  <Setter Property="Background" Value="Transparent"/>
  <Setter Property="BorderThickness" Value="0"/>
  <Setter Property="Padding" Value="0"/>
  <Setter Property="Template">
    <Setter.Value>
      <ControlTemplate TargetType="TabControl">
        <DockPanel>
          <Border DockPanel.Dock="Top" HorizontalAlignment="Left" Background="#E3E3E8" CornerRadius="8" Padding="2" Margin="0,0,0,10">
            <StackPanel IsItemsHost="True" Orientation="Horizontal"/>
          </Border>
          <ContentPresenter ContentSource="SelectedContent"/>
        </DockPanel>
      </ControlTemplate>
    </Setter.Value>
  </Setter>
</Style>
"""

THEME_ITEMS = THEME_BASE + THEME_COMMON

THEME_XAML = (u'<ResourceDictionary xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation" '
              u'xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml">' + THEME_ITEMS + u'</ResourceDictionary>')

def apply_theme(win):
    from System.Windows.Media import FontFamily
    try:
        win.Resources.MergedDictionaries.Add(XamlReader.Parse(THEME_XAML))
    except Exception:
        pass  # без теми діалог усе одно працює
    win.Background = SolidColorBrush(Color.FromRgb(0xF5, 0xF5, 0xF7))
    win.Foreground = SolidColorBrush(Color.FromRgb(0x1C, 0x1C, 0x1E))
    win.FontFamily = FontFamily('Segoe UI Variable Text, Segoe UI, Arial')
    win.FontSize = 13


# ---------------------------------------------------------------------------
#  Apple-style дизайн-система для всіх власних діалогів
#  (хром вікна, картки, бейджі, плитки-іконки, пошук, кнопки)
# ---------------------------------------------------------------------------
_ICON_FONT = [None]
_STYLE_CACHE = {}

UI_KINDS = {
    'green':  ('#E8F8EC', '#B6EBC4', '#248A3D', u'\uE73E'),
    'blue':   ('#EAF3FF', '#B9D6FF', '#0A62D6', u'\uE946'),
    'orange': ('#FFF4E0', '#FFD9A0', '#B25E00', u'\uE7BA'),
    'red':    ('#FFF1F0', '#FFD1CC', '#D70015', u'\uE783'),
    'gray':   ('#F2F2F7', '#E5E5EA', '#636366', None),
}

SWITCH_STYLE_XAML = u"""
<Style xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation"
       xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml" TargetType="CheckBox">
  <Setter Property="Cursor" Value="Hand"/>
  <Setter Property="VerticalAlignment" Value="Center"/>
  <Setter Property="Template">
    <Setter.Value>
      <ControlTemplate TargetType="CheckBox">
        <Border x:Name="tr" Width="40" Height="24" CornerRadius="12" Background="#D1D1D6">
          <Ellipse x:Name="th" Width="20" Height="20" Fill="White" HorizontalAlignment="Left" Margin="2,0,0,0"/>
        </Border>
        <ControlTemplate.Triggers>
          <Trigger Property="IsChecked" Value="True">
            <Setter TargetName="tr" Property="Background" Value="#34C759"/>
            <Setter TargetName="th" Property="HorizontalAlignment" Value="Right"/>
            <Setter TargetName="th" Property="Margin" Value="0,0,2,0"/>
          </Trigger>
          <Trigger Property="IsEnabled" Value="False"><Setter Property="Opacity" Value="0.45"/></Trigger>
        </ControlTemplate.Triggers>
      </ControlTemplate>
    </Setter.Value>
  </Setter>
</Style>
"""

PICKER_ROW_XAML = u"""
<Style xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation"
       xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml" TargetType="ListBoxItem">
  <Setter Property="Padding" Value="12,8"/>
  <Setter Property="Margin" Value="0,1"/>
  <Setter Property="HorizontalContentAlignment" Value="Stretch"/>
  <Setter Property="Cursor" Value="Hand"/>
  <Setter Property="Template">
    <Setter.Value>
      <ControlTemplate TargetType="ListBoxItem">
        <Border x:Name="Bd" CornerRadius="8" Background="Transparent" Padding="{TemplateBinding Padding}">
          <Grid>
            <Grid.ColumnDefinitions><ColumnDefinition Width="*"/><ColumnDefinition Width="Auto"/></Grid.ColumnDefinitions>
            <ContentPresenter VerticalAlignment="Center"/>
            <TextBlock x:Name="Ck" Grid.Column="1" Text="&#xE73E;" FontFamily="Segoe Fluent Icons, Segoe MDL2 Assets"
                       FontSize="13" Foreground="#007AFF" Visibility="Collapsed" VerticalAlignment="Center" Margin="10,0,0,0"/>
          </Grid>
        </Border>
        <ControlTemplate.Triggers>
          <Trigger Property="IsMouseOver" Value="True"><Setter TargetName="Bd" Property="Background" Value="#F2F2F7"/></Trigger>
          <Trigger Property="IsSelected" Value="True">
            <Setter TargetName="Bd" Property="Background" Value="#E5F0FF"/>
            <Setter TargetName="Ck" Property="Visibility" Value="Visible"/>
          </Trigger>
        </ControlTemplate.Triggers>
      </ControlTemplate>
    </Setter.Value>
  </Setter>
</Style>
"""

EXPANDER_STYLE_XAML = u"""
<Style xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation"
       xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml" TargetType="Expander">
  <Setter Property="Template">
    <Setter.Value>
      <ControlTemplate TargetType="Expander">
        <DockPanel>
          <ToggleButton DockPanel.Dock="Top" Focusable="False" Cursor="Hand" Content="{TemplateBinding Header}"
                        IsChecked="{Binding IsExpanded, Mode=TwoWay, RelativeSource={RelativeSource TemplatedParent}}">
            <ToggleButton.Template>
              <ControlTemplate TargetType="ToggleButton">
                <Grid Background="Transparent" Margin="0,2">
                  <Grid.ColumnDefinitions><ColumnDefinition Width="Auto"/><ColumnDefinition Width="*"/></Grid.ColumnDefinitions>
                  <TextBlock x:Name="Ch" Text="&#xE76C;" FontFamily="Segoe Fluent Icons, Segoe MDL2 Assets"
                             FontSize="11" Foreground="#8E8E93" VerticalAlignment="Center" Margin="0,0,10,0"/>
                  <ContentPresenter Grid.Column="1" VerticalAlignment="Center" TextElement.FontWeight="SemiBold"/>
                </Grid>
                <ControlTemplate.Triggers>
                  <Trigger Property="IsChecked" Value="True"><Setter TargetName="Ch" Property="Text" Value="&#xE70D;"/></Trigger>
                </ControlTemplate.Triggers>
              </ControlTemplate>
            </ToggleButton.Template>
          </ToggleButton>
          <ContentPresenter x:Name="Body" Visibility="Collapsed" Margin="0,8,0,0"/>
        </DockPanel>
        <ControlTemplate.Triggers>
          <Trigger Property="IsExpanded" Value="True"><Setter TargetName="Body" Property="Visibility" Value="Visible"/></Trigger>
        </ControlTemplate.Triggers>
      </ControlTemplate>
    </Setter.Value>
  </Setter>
</Style>
"""


def ui_icon_font():
    if _ICON_FONT[0] is None:
        from System.Windows.Media import FontFamily
        _ICON_FONT[0] = FontFamily(u'Segoe Fluent Icons, Segoe MDL2 Assets')
    return _ICON_FONT[0]


def ui_style(key, xaml):
    """Один раз розбирає Style із XAML. Якщо не вийшло - повертає None (вікно все одно працює)."""
    if key not in _STYLE_CACHE:
        try:
            _STYLE_CACHE[key] = XamlReader.Parse(xaml)
        except Exception:
            _STYLE_CACHE[key] = None
    return _STYLE_CACHE[key]


def ui_apply(control, key, xaml):
    style = ui_style(key, xaml)
    if style is not None:
        try:
            control.Style = style
        except Exception:
            pass
    return control


def ui_glyph(code, size=14, color='#8E8E93'):
    glyph = TextBlock()
    glyph.FontFamily = ui_icon_font()
    glyph.Text, glyph.FontSize = code, size
    glyph.Foreground = ui_brush(color)
    glyph.HorizontalAlignment = System.Windows.HorizontalAlignment.Center
    glyph.VerticalAlignment = VerticalAlignment.Center
    return glyph


def ui_tile(code, color, size=30, font=15):
    """Кольорова плитка з іконкою - як у списку інструментів головного вікна."""
    tile = Border()
    tile.Width, tile.Height = size, size
    tile.CornerRadius = CornerRadius(size * 0.24)
    tile.Background = ui_brush(color)
    tile.Child = ui_glyph(code, font, '#FFFFFF')
    tile.VerticalAlignment = VerticalAlignment.Center
    return tile


def ui_badge(text, kind='gray', glyph=True, max_width=None):
    bg, edge, fg, icon = UI_KINDS[kind]
    badge = Border()
    badge.Background, badge.BorderBrush = ui_brush(bg), ui_brush(edge)
    badge.BorderThickness, badge.CornerRadius = Thickness(1), CornerRadius(11)
    badge.Padding = Thickness(9, 3, 9, 3)
    badge.VerticalAlignment = VerticalAlignment.Center
    row = StackPanel()
    row.Orientation = Orientation.Horizontal
    if glyph and icon:
        mark_icon = ui_glyph(icon, 10.5, fg)
        mark_icon.Margin = Thickness(0, 1, 6, 0)
        row.Children.Add(mark_icon)
    label = TextBlock()
    label.Text, label.FontSize = text, 11.5
    label.FontWeight = System.Windows.FontWeights.SemiBold
    label.Foreground = ui_brush(fg)
    label.TextTrimming = TextTrimming.CharacterEllipsis
    label.VerticalAlignment = VerticalAlignment.Center
    if max_width:
        label.MaxWidth = max_width
    row.Children.Add(label)
    badge.Child = row
    return badge


def ui_note(text, kind='blue', title_text=None):
    """Інформаційний блок з іконкою (замість емодзі ℹ️ / ⚠️)."""
    bg, edge, fg, icon = UI_KINDS[kind]
    box = Border()
    box.Background, box.BorderBrush = ui_brush(bg), ui_brush(edge)
    box.BorderThickness, box.CornerRadius = Thickness(1), CornerRadius(10)
    box.Padding = Thickness(12, 9, 12, 9)
    grid = WpfGrid()
    left, right = ColumnDefinition(), ColumnDefinition()
    left.Width = System.Windows.GridLength.Auto
    right.Width = System.Windows.GridLength(1.0, System.Windows.GridUnitType.Star)
    grid.ColumnDefinitions.Add(left)
    grid.ColumnDefinitions.Add(right)
    mark_icon = ui_glyph(icon or u'\uE946', 14, fg)
    mark_icon.VerticalAlignment = VerticalAlignment.Top
    mark_icon.Margin = Thickness(0, 1, 10, 0)
    grid.Children.Add(mark_icon)
    texts = StackPanel()
    WpfGrid.SetColumn(texts, 1)
    if title_text:
        head = ui_text(title_text, True)
        head.FontSize, head.Foreground = 12.5, ui_brush(fg)
        texts.Children.Add(head)
    body = ui_text(text)
    body.FontSize, body.Foreground = 12, ui_brush(fg)
    if title_text:
        body.Margin = Thickness(0, 2, 0, 0)
    texts.Children.Add(body)
    grid.Children.Add(texts)
    box.Child = grid
    return box


def ui_stat(number, caption, kind='gray'):
    """Плитка-показник (як у Apple Health): велике число + підпис."""
    bg, edge, fg, icon = UI_KINDS[kind]
    box = Border()
    box.Background, box.BorderBrush = ui_brush(bg), ui_brush(edge)
    box.BorderThickness, box.CornerRadius = Thickness(1), CornerRadius(10)
    box.Padding = Thickness(12, 9, 12, 9)
    stack = StackPanel()
    big = TextBlock()
    big.Text, big.FontSize = unicode(number), 22
    big.FontWeight = System.Windows.FontWeights.Bold
    big.Foreground = ui_brush(fg)
    small = ui_text(caption)
    small.FontSize, small.Foreground = 11.5, ui_brush('#636366')
    stack.Children.Add(big)
    stack.Children.Add(small)
    box.Child = stack
    return box


def ui_section(code, color, heading, subtitle=None, right=None):
    """Заголовок картки: плитка-іконка, назва, підпис і (необовязково) елемент праворуч."""
    dock = DockPanel()
    dock.Margin = Thickness(0, 0, 0, 12)
    tile = ui_tile(code, color, 32, 16)
    tile.Margin = Thickness(0, 0, 12, 0)
    tile.VerticalAlignment = VerticalAlignment.Top
    DockPanel.SetDock(tile, Dock.Left)
    dock.Children.Add(tile)
    if right is not None:
        right.Margin = Thickness(12, 0, 0, 0)
        right.VerticalAlignment = VerticalAlignment.Top
        DockPanel.SetDock(right, Dock.Right)
        dock.Children.Add(right)
    texts = StackPanel()
    texts.VerticalAlignment = VerticalAlignment.Center
    head = ui_text(heading, True)
    head.FontSize = 15
    head.Foreground = ui_brush('#1C1C1E')
    texts.Children.Add(head)
    if subtitle:
        sub = ui_text(subtitle)
        sub.FontSize, sub.Foreground = 12, ui_brush('#8E8E93')
        sub.Margin = Thickness(0, 2, 0, 0)
        texts.Children.Add(sub)
    dock.Children.Add(texts)
    return dock


def ui_card(content, padding=16, tint=None, gap=12):
    card = Border()
    if tint == 'orange':
        card.Background, card.BorderBrush = ui_brush('#FFF9EC'), ui_brush('#FFD9A0')
    else:
        card.Background, card.BorderBrush = ui_brush('#FFFFFF'), ui_brush('#E5E5EA')
    card.BorderThickness = Thickness(1)
    card.CornerRadius = CornerRadius(12)
    card.Padding = Thickness(padding)
    card.Margin = Thickness(0, 0, 0, gap)
    card.Child = content
    return card


def ui_caption(text):
    label = TextBlock()
    label.Text = text.upper()
    label.FontSize = 10.5
    label.FontWeight = System.Windows.FontWeights.SemiBold
    label.Foreground = ui_brush('#8E8E93')
    label.Margin = Thickness(4, 4, 0, 6)
    return label


def ui_switch_row(check, heading, subtitle=None):
    """Рядок з перемикачем у стилі iOS: зліва текст, справа Switch."""
    row = WpfGrid()
    left, right = ColumnDefinition(), ColumnDefinition()
    left.Width = System.Windows.GridLength(1.0, System.Windows.GridUnitType.Star)
    right.Width = System.Windows.GridLength.Auto
    row.ColumnDefinitions.Add(left)
    row.ColumnDefinitions.Add(right)
    texts = StackPanel()
    texts.VerticalAlignment = VerticalAlignment.Center
    texts.Children.Add(ui_text(heading))
    if subtitle:
        sub = ui_text(subtitle)
        sub.FontSize, sub.Foreground = 11.5, ui_brush('#8E8E93')
        sub.Margin = Thickness(0, 1, 0, 0)
        texts.Children.Add(sub)
    row.Children.Add(texts)
    check.Content = None
    check.HorizontalAlignment = System.Windows.HorizontalAlignment.Right
    check.Margin = Thickness(14, 0, 0, 0)
    ui_apply(check, 'switch', SWITCH_STYLE_XAML)
    WpfGrid.SetColumn(check, 1)
    row.Children.Add(check)
    row.Margin = Thickness(0, 5, 0, 5)
    return row


def ui_search(placeholder):
    """Поле пошуку з лупою, плейсхолдером і кнопкою очищення. Повертає (контейнер, TextBox, кнопка очищення)."""
    host = WpfGrid()
    box = TextBox()
    box.MinHeight = 34
    box.Padding = Thickness(32, 7, 30, 7)
    box.VerticalContentAlignment = VerticalAlignment.Center
    AutomationProperties.SetName(box, placeholder)
    host.Children.Add(box)
    lens = ui_glyph(u'\uE721', 13, '#8E8E93')
    lens.HorizontalAlignment = System.Windows.HorizontalAlignment.Left
    lens.Margin = Thickness(11, 0, 0, 0)
    lens.IsHitTestVisible = False
    host.Children.Add(lens)
    hint = TextBlock()
    hint.Text = placeholder
    hint.Foreground = ui_brush('#AEAEB2')
    hint.Margin = Thickness(33, 0, 30, 0)
    hint.VerticalAlignment = VerticalAlignment.Center
    hint.TextTrimming = TextTrimming.CharacterEllipsis
    hint.IsHitTestVisible = False
    host.Children.Add(hint)
    clear = Button()
    clear.Content = u'\uE711'
    clear.FontFamily = ui_icon_font()
    clear.FontSize = 9
    clear.Width, clear.Height, clear.MinHeight = 22, 22, 22
    clear.Padding = Thickness(0)
    clear.Background = Brushes.Transparent
    clear.Foreground = ui_brush('#8E8E93')
    clear.HorizontalAlignment = System.Windows.HorizontalAlignment.Right
    clear.Margin = Thickness(0, 0, 6, 0)
    clear.ToolTip = u'Очистити (Esc)'
    AutomationProperties.SetName(clear, u'Очистити пошук')
    host.Children.Add(clear)

    def changed(sender=None, args=None):
        has_text = bool(box.Text)
        hint.Visibility = Visibility.Collapsed if has_text else Visibility.Visible
        clear.Visibility = Visibility.Visible if has_text else Visibility.Collapsed

    def wipe(sender, args):
        box.Text = u''
        box.Focus()

    box.TextChanged += changed
    clear.Click += wipe
    changed()
    return host, box, clear


def btn_content(code, text):
    """Вміст кнопки: іконка Segoe Fluent + підпис."""
    row = StackPanel()
    row.Orientation = Orientation.Horizontal
    glyph = TextBlock()
    glyph.FontFamily = ui_icon_font()
    glyph.Text, glyph.FontSize = code, 13
    glyph.VerticalAlignment = VerticalAlignment.Center
    glyph.Margin = Thickness(0, 0, 7, 0)
    label = TextBlock()
    label.Text = text
    label.VerticalAlignment = VerticalAlignment.Center
    row.Children.Add(glyph)
    row.Children.Add(label)
    return row


def window(caption, message):
    """Apple-вікно без рамки Windows: заокруглена картка з тінню, червона кнопка закриття,
    заголовок по центру й нижня панель кнопок. Повертає (вікно, панель вмісту, праві кнопки);
    ліві (другорядні) кнопки лежать у buttons.Tag."""
    from System.Windows.Media.Effects import DropShadowEffect
    win = Window()
    apply_theme(win)
    win.Title = caption
    win.WindowStyle = getattr(System.Windows.WindowStyle, 'None')
    win.AllowsTransparency = True
    win.Background = Brushes.Transparent
    win.ResizeMode = System.Windows.ResizeMode.CanResizeWithGrip
    win.ShowInTaskbar = False
    win.Width, win.Height = 740, 580
    fit_window(win)
    win.MinWidth, win.MinHeight = 560, 380
    win.WindowStartupLocation = WindowStartupLocation.CenterScreen
    try:
        WindowInteropHelper(win).Owner = uiapp.MainWindowHandle
    except Exception:
        pass

    shell = Border()
    shell.Margin = Thickness(16)
    shell.CornerRadius = CornerRadius(12)
    shell.Background = ui_brush('#F5F5F7')
    shell.BorderBrush = ui_brush('#26000000')
    shell.BorderThickness = Thickness(1)
    shell.Effect = DropShadowEffect(BlurRadius=24, ShadowDepth=4, Opacity=0.28)
    root = WpfGrid()
    for height in (System.Windows.GridLength(46),
                   System.Windows.GridLength(1.0, System.Windows.GridUnitType.Star),
                   System.Windows.GridLength.Auto):
        row = RowDefinition()
        row.Height = height
        root.RowDefinitions.Add(row)

    # --- рядок заголовка ---
    bar = Border()
    bar.Background = Brushes.Transparent
    bar_grid = WpfGrid()
    caption_text = TextBlock()
    caption_text.Text = caption
    caption_text.FontWeight = System.Windows.FontWeights.SemiBold
    caption_text.Foreground = ui_brush('#1C1C1E')
    caption_text.HorizontalAlignment = System.Windows.HorizontalAlignment.Center
    caption_text.VerticalAlignment = VerticalAlignment.Center
    caption_text.TextTrimming = TextTrimming.CharacterEllipsis
    caption_text.Margin = Thickness(90, 0, 90, 0)
    caption_text.IsHitTestVisible = False
    bar_grid.Children.Add(caption_text)
    close = Border()
    close.Width, close.Height = 13, 13
    close.CornerRadius = CornerRadius(7)
    close.Background = ui_brush('#FF5F57')
    close.Cursor = System.Windows.Input.Cursors.Hand
    close.ToolTip = u'Закрити'
    close.HorizontalAlignment = System.Windows.HorizontalAlignment.Left
    close.Margin = Thickness(16, 0, 0, 0)
    cross = ui_glyph(u'\uE711', 7, '#7A0A05')
    cross.Opacity = 0.0
    close.Child = cross

    def close_enter(sender, args):
        cross.Opacity = 1.0

    def close_leave(sender, args):
        cross.Opacity = 0.0

    def close_down(sender, args):
        args.Handled = True

    def close_up(sender, args):
        win.Close()

    def drag(sender, args):
        try:
            win.DragMove()
        except Exception:
            pass

    close.MouseEnter += close_enter
    close.MouseLeave += close_leave
    close.MouseLeftButtonDown += close_down
    close.MouseLeftButtonUp += close_up
    bar.MouseLeftButtonDown += drag
    bar_grid.Children.Add(close)
    bar.Child = bar_grid
    WpfGrid.SetRow(bar, 0)
    root.Children.Add(bar)

    # --- вміст ---
    panel = DockPanel()
    panel.Margin = Thickness(22, 4, 22, 16)
    intro = TextBlock()
    intro.Text, intro.TextWrapping = message, TextWrapping.Wrap
    intro.Foreground = ui_brush('#6E6E73')
    intro.Margin = Thickness(0, 0, 0, 14)
    DockPanel.SetDock(intro, Dock.Top)
    panel.Children.Add(intro)
    WpfGrid.SetRow(panel, 1)
    root.Children.Add(panel)

    # --- нижня панель кнопок ---
    footer = Border()
    footer.CornerRadius = CornerRadius(0, 0, 12, 12)
    footer.Background = ui_brush('#F5F5F7')
    footer.BorderBrush = ui_brush('#E5E5EA')
    footer.BorderThickness = Thickness(0, 1, 0, 0)
    footer.Padding = Thickness(22, 12, 22, 12)
    foot = DockPanel()
    left = StackPanel()
    left.Orientation = Orientation.Horizontal
    left.VerticalAlignment = VerticalAlignment.Center
    DockPanel.SetDock(left, Dock.Left)
    foot.Children.Add(left)
    buttons = StackPanel()
    buttons.Orientation = Orientation.Horizontal
    buttons.HorizontalAlignment = System.Windows.HorizontalAlignment.Right
    buttons.Tag = left
    foot.Children.Add(buttons)
    footer.Child = foot
    WpfGrid.SetRow(footer, 2)
    root.Children.Add(footer)

    shell.Child = root
    win.Content = shell
    return win, panel, buttons


def make_button(text, action, default=False, cancel=False, kind=None, glyph=None):
    """kind: None (сіра), 'primary' (синя), 'danger' (червона), 'link' (текстова)."""
    b = Button()
    b.Content = btn_content(glyph, text) if glyph else text
    b.Padding = Thickness(14, 6, 14, 6)
    b.IsDefault, b.IsCancel = default, cancel
    AutomationProperties.SetName(b, text)
    if action is not None:
        b.Click += action
    if kind == 'primary':
        b.Background, b.Foreground = ui_brush('#007AFF'), ui_brush('#FFFFFF')
        b.FontWeight = System.Windows.FontWeights.SemiBold
    elif kind == 'danger':
        b.Background, b.Foreground = ui_brush('#FFE9E7'), ui_brush('#D70015')
        b.FontWeight = System.Windows.FontWeights.SemiBold
    elif kind == 'link':
        b.Background, b.Foreground = Brushes.Transparent, ui_brush('#007AFF')
    return b


def button(panel, text, action, default=False, cancel=False, kind=None, glyph=None):
    b = make_button(text, action, default, cancel, kind, glyph)
    b.Margin = Thickness(8, 0, 0, 0)
    panel.Children.Add(b)
    return b


def choose(caption, message, choices, multi=False, checked=False, preset=None, owner=None):
    if not choices:
        fail(u'Немає доступних елементів: ' + caption)
    win, panel, buttons = window(caption, message)
    if owner is not None:
        win.Owner = owner
    search_host, search, clear = ui_search(u'Пошук за назвою або номером')
    search_host.Margin = Thickness(0, 0, 0, 8)
    count = TextBlock()
    count.FontSize, count.Foreground = 12, ui_brush('#8E8E93')
    count.Margin = Thickness(2, 0, 0, 8)
    top = StackPanel()
    top.Children.Add(search_host)
    top.Children.Add(count)
    DockPanel.SetDock(top, Dock.Top)
    panel.Children.Add(top)
    box = ListBox()
    box.SelectionMode = SelectionMode.Single
    AutomationProperties.SetName(box, caption)
    entries = []
    def refresh_count(sender=None, args=None):
        count.Text = (u'Обрано листів: {}'.format(sum(1 for row, control, text, value in entries if control and control.IsChecked))
                      if multi else u'Оберіть рядок і натисніть «Далі».')
    for text, value in choices:
        row = ListBoxItem()
        row.Tag = value
        row.Padding = Thickness(10, 7, 10, 7)
        if multi:
            control = CheckBox()
            control.Content = text
            control.IsChecked = bool(checked) or bool(preset is not None and preset(value))
            control.Checked += refresh_count
            control.Unchecked += refresh_count
            AutomationProperties.SetName(control, text)
            row.Content = control
        else:
            control = None
            row.Content = text
        box.Items.Add(row)
        entries.append((row, control, text, value))
    def filter_choices(sender, args):
        query = search.Text.strip().lower()
        for row, control, text, value in entries:
            row.Visibility = Visibility.Visible if query in text.lower() else Visibility.Collapsed
        if box.SelectedItem and box.SelectedItem.Visibility != Visibility.Visible:
            box.SelectedIndex = -1
    search.TextChanged += filter_choices
    refresh_count()
    if not multi:
        box.SelectedIndex = 0
    panel.Children.Add(ui_card(box, padding=4, gap=0))
    result = []

    def accept(sender, args):
        selected = ([value for row, control, text, value in entries if control.IsChecked]
                    if multi else [row.Tag for row in box.SelectedItems])
        if not selected:
            TaskDialog.Show(caption, u'Оберіть хоча б один елемент.')
            return
        result.extend(selected)
        win.DialogResult = True
    button(buttons, u'Скасувати', lambda s, a: win.Close(), cancel=True)
    button(buttons, u'Далі', accept, default=True, kind='primary')
    search.Focus()
    if not win.ShowDialog():
        raise Cancelled()
    return result if multi else result[0]


def fields(caption, message, specs):
    """Specs: key, label, initial string or (choices, initial value), multiline."""
    win, panel, buttons = window(caption, message)
    stack = StackPanel()
    panel.Children.Add(scroll_content(ui_card(stack, padding=16, gap=0)))
    controls = {}
    for key, label, initial, multiline in specs:
        lab = Label()
        lab.Content = label
        stack.Children.Add(lab)
        if isinstance(initial, tuple):
            control = ComboBox()
            for display, value in initial[0]:
                option = ComboBoxItem()
                option.Content, option.Tag = display, value
                control.Items.Add(option)
                if value == initial[1]:
                    control.SelectedIndex = control.Items.Count - 1
        else:
            control = TextBox()
            control.Text = initial
            control.AcceptsReturn = multiline
            control.TextWrapping = TextWrapping.Wrap if multiline else TextWrapping.NoWrap
            if multiline:
                control.MinHeight = 95
                control.VerticalScrollBarVisibility = System.Windows.Controls.ScrollBarVisibility.Auto
        control.MinHeight = 34
        control.Margin = Thickness(0, 0, 0, 10)
        lab.Target = control
        AutomationProperties.SetName(control, label)
        stack.Children.Add(control)
        controls[key] = control
    result = {}

    def accept(sender, args):
        for key, control in controls.items():
            if isinstance(control, ComboBox):
                if control.SelectedItem is None:
                    TaskDialog.Show(caption, u'Оберіть значення в кожному списку.')
                    control.Focus()
                    return
                result[key] = control.SelectedItem.Tag
            else:
                result[key] = control.Text.strip()
        win.DialogResult = True
    button(buttons, u'Скасувати', lambda s, a: win.Close(), cancel=True)
    button(buttons, u'Далі', accept, default=True, kind='primary')
    if not win.ShowDialog():
        raise Cancelled()
    return result


def confirm_discard_report(owner):
    win, panel, buttons = window(u'Скасувати створення комплекту?',
        u'Усі щойно створені листи й види цього комплекту буде видалено. '
        u'Налаштування майстра залишаться для повторного запуску.')
    win.Owner = owner
    win.Width, win.Height = 520, 270
    win.MinWidth, win.MinHeight = 480, 250
    panel.LastChildFill = False
    def discard(sender, args):
        win.DialogResult = True
    button(buttons, u'Скасувати створення', discard, kind='danger')
    button(buttons, u'Повернутися до звіту', lambda s, a: win.Close(), default=True, cancel=True, kind='primary')
    return bool(win.ShowDialog())


def show_report(caption, text, can_save=False, incomplete=False):
    state_text = (u'Перевірте зауваження й натисніть «Зберегти як чернетку». Листи залишаться у Revit для доопрацювання.'
                  if incomplete else u'Натисніть «Зберегти в моделі», щоб залишити створені листи й види у Revit.')
    message = u'' if can_save else u'Звіт. Повний шлях до файла вказано нижче, якщо його збережено.'
    win, panel, buttons = window(caption, message)
    copied_text = (u'ЩЕ НЕ ЗБЕРЕЖЕНО В МОДЕЛІ\n' + state_text + '\n\n' + text) if can_save else text
    if can_save:
        panel.Children[0].Visibility = Visibility.Collapsed
        note = ui_note(state_text, 'orange' if incomplete else 'blue', u'Ще не збережено в моделі')
        note.Margin = Thickness(0, 0, 0, 12)
        DockPanel.SetDock(note, Dock.Top)
        panel.Children.Add(note)
    box = TextBox()
    box.Text, box.IsReadOnly, box.AcceptsReturn = text, True, True
    box.TextWrapping = TextWrapping.Wrap
    box.VerticalScrollBarVisibility = System.Windows.Controls.ScrollBarVisibility.Auto
    box.BorderThickness = Thickness(0)
    box.Background = Brushes.Transparent
    box.FontSize = 12
    try:
        from System.Windows.Media import FontFamily
        box.FontFamily = FontFamily(u'Cascadia Mono, Consolas, Segoe UI')
    except Exception:
        pass
    AutomationProperties.SetName(box, u'Звіт перевірки')
    left = buttons.Tag
    copy_button = button(left, u'Копіювати звіт', lambda s, a: Clipboard.SetText(copied_text), kind='link', glyph=u'\uE8C8')
    copy_button.Margin = Thickness(-8, 0, 0, 0)
    decision = [None]
    if can_save:
        def accept(sender, args):
            decision[0] = 'save'
            win.DialogResult = True
        def closing(sender, args):
            if decision[0] is None:
                if confirm_discard_report(win):
                    decision[0] = 'discard'
                else:
                    args.Cancel = True
        def key_down(sender, args):
            if args.Key == Key.Escape:
                args.Handled = True
                win.Close()
        win.Closing += closing
        win.PreviewKeyDown += key_down
        button(buttons, u'Скасувати створення', lambda s, a: win.Close(), kind='danger')
        # Explicit click/Space; Enter in the report must not accept incomplete work.
        button(buttons, u'Зберегти як чернетку' if incomplete else u'Зберегти в моделі', accept, kind='primary')
    else:
        button(buttons, u'Закрити', lambda s, a: win.Close(), cancel=True)
    panel.Children.Add(ui_card(box, padding=10, gap=0))
    win.ShowDialog()
    return decision[0] == 'save'


def show_saved_package(report):
    """Called only after transaction group disposal and final report persistence."""
    if report.get('status') not in ('draft', 'created_needs_visual_review'):
        return
    rows = report.get('sheets', [])
    found = []
    for row in rows:
        sheet = doc.GetElement(row['uid'])
        if isinstance(sheet, DB.ViewSheet):
            found.append(sheet)
    message = u'Комплект {} залишено в поточній моделі. Листів у моделі: {} із {}.\n'.format(
        report.get('package', ''), len(found), len(rows))
    if report.get('status') == 'draft':
        message += u'Це чернетка: зауважень у звіті — {}. Перевірте розміри, анотації та розміщення.\n'.format(len(report.get('omissions', [])))
    message += u'Оберіть лист і натисніть «Відкрити лист». Для запису RVT на диск збережіть проєкт у Revit.'
    win, panel, buttons = window(u'Комплект збережено в моделі', u'')
    panel.Children[0].Visibility = Visibility.Collapsed
    note = ui_note(message, 'orange' if report.get('status') == 'draft' else 'green', u'Комплект збережено в моделі')
    note.Margin = Thickness(0, 0, 0, 12)
    DockPanel.SetDock(note, Dock.Top)
    panel.Children.Add(note)
    box = ListBox()
    AutomationProperties.SetName(box, u'Створені листи в поточній моделі')
    for sheet in found:
        item = ListBoxItem()
        item.Tag = sheet
        item.Padding = Thickness(10, 7, 10, 7)
        item.Content = ui_text(sheet.SheetNumber + u' — ' + sheet.Name)
        box.Items.Add(item)
    if found:
        active_uid = getattr(uidoc.ActiveView, 'UniqueId', None)
        box.SelectedIndex = next((i for i, s in enumerate(found) if s.UniqueId == active_uid), 0)
    def open_sheet(sender, args):
        if box.SelectedItem is None:
            return
        try:
            uidoc.ActiveView = box.SelectedItem.Tag
        except Exception as exc:
            TaskDialog.Show(u'Лист збережено, але не відкрито', err_text(exc))
            return
        win.Close()
    def copy_summary(sender, args):
        Clipboard.SetText(message + '\n\n' + '\n'.join(s.SheetNumber + u' — ' + s.Name for s in found)
                          + u'\n\nЗвіт: ' + report.get('report_path', ''))
    copy_button = button(buttons.Tag, u'Копіювати результат', copy_summary, kind='link', glyph=u'\uE8C8')
    copy_button.Margin = Thickness(-8, 0, 0, 0)
    button(buttons, u'Закрити', lambda s, a: win.Close(), cancel=True)
    opened = button(buttons, u'Відкрити лист', open_sheet, default=True, kind='primary')
    opened.IsEnabled = bool(found)
    panel.Children.Add(ui_card(box, padding=4, gap=0))
    win.ShowDialog()


class StoneFilter(ISelectionFilter):
    def AllowElement(self, element):
        return bool(not element.ViewSpecific and not isinstance(element, (DB.RevitLinkInstance, DB.Group, DB.View))
                    and element.Category and element.Category.CategoryType == DB.CategoryType.Model
                    and element.get_BoundingBox(None) is not None)

    def AllowReference(self, reference, point):
        return False


def _pick_extent(plan):
    """XY rectangle (feet) of the room the plan shows: its crop box when on, else the rooms of the plan's level,
    else the walls of that level. None when nothing is found (no section box then)."""
    pts = []
    try:
        if plan.CropBoxActive:
            cb = plan.CropBox
            for x in (cb.Min.X, cb.Max.X):
                for y in (cb.Min.Y, cb.Max.Y):
                    p = cb.Transform.OfPoint(XYZ(x, y, 0.0))
                    pts.append((p.X, p.Y))
    except Exception:
        pts = []
    level = getattr(plan, 'GenLevel', None)
    if not pts and level is not None:
        for cat in (BuiltInCategory.OST_Rooms, BuiltInCategory.OST_Walls):
            for el in FilteredElementCollector(doc).OfCategory(cat).WhereElementIsNotElementType():
                try:
                    if el.LevelId != level.Id or (cat == BuiltInCategory.OST_Rooms and el.Area <= 0):
                        continue
                    bb = el.get_BoundingBox(None)
                    if bb is not None:
                        pts += [(bb.Min.X, bb.Min.Y), (bb.Max.X, bb.Max.Y)]
                except Exception:
                    pass
            if pts:
                break
    if not pts:
        return None
    return (min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts))


_PICK_HIDE = ('OST_Levels', 'OST_Grids', 'OST_SectionBox', 'OST_Cameras', 'OST_CLines', 'OST_ReferenceLines', 'OST_VolumeOfInterest',
              'OST_Viewers', 'OST_Elev', 'OST_Sections', 'OST_Callouts', 'OST_RvtLinks')
_PICK_MUTE = ('OST_Walls', 'OST_Floors', 'OST_Ceilings', 'OST_Roofs', 'OST_Doors', 'OST_Windows', 'OST_CurtainWallPanels',
              'OST_CurtainWallMullions', 'OST_StructuralColumns', 'OST_Columns')


def clean_pick_view(view, style_view=None, keep_cats=None):
    """Make the picking 3D look like the clean 3D view of the sheets: the etalon's 3D appearance when there is one, no levels,
    grids or section box lines, and the room's walls/floors/ceilings muted so the stones stand out (still pickable)."""
    if style_view is not None:
        try:
            configure_view(style_view, view)
        except Exception:
            pass
    keep = set(keep_cats or [])
    for name in _PICK_HIDE:
        bic = getattr(BuiltInCategory, name, None)
        if bic is None:
            continue
        try:
            view.SetCategoryHidden(ElementId(bic), True)
        except Exception:
            pass
    for name in _PICK_MUTE:
        bic = getattr(BuiltInCategory, name, None)
        if bic is None or int(bic) in keep:
            continue
        try:
            ogs = DB.OverrideGraphicSettings()
            ogs.SetHalftone(True)
            ogs.SetSurfaceTransparency(70)
            view.SetCategoryOverrides(ElementId(bic), ogs)
        except Exception:
            pass


def make_pick_view(plan, style_view=None, keep_cats=None):
    """Temporary isometric 3D view for picking stones. A plan only offers what its view range cuts; a 3D view with a
    section box (the plan's room, from its level up to the next level) offers every stone inside it."""
    vft = next((t for t in FilteredElementCollector(doc).OfClass(DB.ViewFamilyType)
                if t.ViewFamily == DB.ViewFamily.ThreeDimensional), None)
    if vft is None:
        return None
    ext = _pick_extent(plan)
    z0, z1 = None, None
    level = getattr(plan, 'GenLevel', None)
    if level is not None:
        z0 = level.Elevation - 1.0
        above = sorted(l.Elevation for l in FilteredElementCollector(doc).OfClass(Level) if l.Elevation > level.Elevation + 0.5)
        z1 = above[0] if above else level.Elevation + 16.0
    t = Transaction(doc, 'Room Set Builder: temporary 3D for picking')
    t.Start()
    try:
        view = DB.View3D.CreateIsometric(doc, vft.Id)
        view.Name = u'RSB pick 3D ' + uuid.uuid4().hex[:6]
        if ext is not None and z0 is not None:
            m = 2.0
            box = DB.BoundingBoxXYZ()
            box.Min = XYZ(ext[0] - m, ext[1] - m, z0)
            box.Max = XYZ(ext[2] + m, ext[3] + m, z1)
            view.SetSectionBox(box)
        try:
            view.DetailLevel = DB.ViewDetailLevel.Fine
        except Exception:
            pass
        clean_pick_view(view, style_view, keep_cats)
        t.Commit()
        return view
    except Exception:
        t.RollBack()
        return None


def drop_pick_view(view, back):
    """Return to the plan and delete the temporary 3D view."""
    try:
        uidoc.ActiveView = back
    except Exception:
        pass
    try:
        t = Transaction(doc, 'Room Set Builder: remove temporary 3D')
        t.Start()
        doc.Delete(view.Id)
        t.Commit()
    except Exception:
        pass


def pick_stones(view, message, style_view=None, keep_cats=None):
    """Pick stones in a temporary 3D view built from the plan (no view-range limits); falls back to the plan itself."""
    pick_view = make_pick_view(view, style_view, keep_cats) if isinstance(view, DB.ViewPlan) else None
    try:
        uidoc.ActiveView = pick_view or view
        if pick_view is not None:
            try:
                for ui in uidoc.GetOpenUIViews():
                    if ui.ViewId == pick_view.Id:
                        ui.ZoomToFit()
            except Exception:
                pass
        where = u'у тимчасовому чистому 3D-виді (по приміщенню; стіни й перекриття приглушені, видно весь камінь)' if pick_view is not None else u'на плані'
        TaskDialog.Show(u'Вибір каменю', message + u'\n\nВиберіть елементи ' + where + u' та натисніть Finish. Вкладені вироби, що входять у специфікацію, обирайте окремо.')
        refs = uidoc.Selection.PickObjects(ObjectType.Element, StoneFilter(), message)
        values = [doc.GetElement(r.ElementId) for r in refs]
    finally:
        if pick_view is not None:
            drop_pick_view(pick_view, view)
        else:
            try:
                uidoc.ActiveView = view
            except Exception:
                pass
    if not values:
        raise Cancelled()
    if len(set(eid(v) for v in values)) != len(values):
        fail(u'У виборі є повтори.')
    return values


def all_plans():
    return sorted([v for v in FilteredElementCollector(doc).OfClass(DB.ViewPlan)
                   if not v.IsTemplate and v.ViewType == ViewType.FloorPlan], key=lambda x: title(x))


def pick_plan(caption, plans=None):
    return choose(caption, u'Оберіть головний Floor Plan з каменем.',
                  [(title(v), v) for v in (plans if plans else all_plans())])


def pick_sheets():
    sheets = sorted([s for s in FilteredElementCollector(doc).OfClass(ViewSheet) if not s.IsPlaceholder], key=lambda s: s.SheetNumber)
    return choose(u'Листи еталона з поточної моделі', u'Позначте прапорцями листи одного готового комплекту: Title, Key Plan / 3D, вироби та Stone Schedule. Листи WA з деталями залиште без позначки. Пошук зберігає обрані листи.',
                  [(s.SheetNumber + ' — ' + s.Name, s) for s in sheets], True)


def placements(sheet):
    result = []
    for ident in sheet.GetAllViewports():
        port = doc.GetElement(ident)
        result.append((port, doc.GetElement(port.ViewId)))
    for inst in FilteredElementCollector(doc).OwnedByView(sheet.Id).OfClass(ScheduleSheetInstance):
        if not inst.IsTitleblockRevisionSchedule:
            result.append((inst, doc.GetElement(inst.ScheduleId)))
    return result


def owned(view):
    return list(FilteredElementCollector(doc).OwnedByView(view.Id).WhereElementIsNotElementType())


def stones_in_crop(view, stones):
    """Fallback for sections/elevations: stones whose box overlaps the view's crop volume."""
    box = view.CropBox
    inverse = box.Transform.Inverse
    tol = 5.0/304.8
    found = []
    for stone in stones:
        low, high = bounds([stone], inverse)
        if (high.X >= box.Min.X-tol and low.X <= box.Max.X+tol and high.Y >= box.Min.Y-tol and low.Y <= box.Max.Y+tol and
                high.Z >= box.Min.Z-tol and low.Z <= box.Max.Z+tol and not stone.IsHidden(view)):
            found.append(stone)
    return found


def visible_stones(view, stones):
    if not stones:
        return []
    wanted = List[ElementId]([s.Id for s in stones])
    ids = set(id_value(x) for x in ids_in_view(view.Id, wanted))
    found = [s for s in stones if eid(s) in ids and not s.IsHidden(view)]
    if isinstance(view, DB.ViewSection) and len(found) < len(stones):
        try:
            found_ids = set(eid(s) for s in found)
            in_crop = stones_in_crop(view, [s for s in stones if eid(s) not in found_ids])
            for s in in_crop:
                if eid(s) not in found_ids:
                    found.append(s)
        except Exception:
            pass
    return found


def plan_range_abs(view):
    """Absolute (internal) Z of a plan's view range planes: [top, cut, bottom, depth]; None = unlimited."""
    vr = view.GetViewRange()
    try:
        out = []
        for name in ('TopClipPlane', 'CutPlane', 'BottomClipPlane', 'ViewDepthPlane'):
            plane = getattr(DB.PlanViewPlane, name)
            lev_id = vr.GetLevelId(plane)
            level = doc.GetElement(lev_id) if id_value(lev_id) >= 0 else None
            out.append(None if level is None else level.Elevation + vr.GetOffset(plane))
        return out
    finally:
        vr.Dispose()


def main_plan_blockers(view, stones):
    """Stones the plan does not show, split by cause. A stone cut off only by the plan's View Range is NOT a
    blocker (new plans get their own View Range widened to the stone, see plan_range_fix); anything else
    (Hide/Isolate, category off, stone inside the range yet absent: phase / filter / workset) is.
    Returns (blockers, cut_by_range)."""
    shown = set(eid(s) for s in visible_stones(view, stones))
    try:
        top, cut, bottom, depth = plan_range_abs(view)
        lows = [z for z in (bottom, depth) if z is not None]
        low_limit = min(lows) if lows else None
    except Exception:
        top, low_limit = None, None
        unreadable = True
    else:
        unreadable = False
    tol = 1.0 / 304.8
    blockers, cut_by_range = [], []
    for s in stones:
        if eid(s) in shown:
            continue
        try:
            if s.IsHidden(view) or (s.Category is not None and view.GetCategoryHidden(s.Category.Id)):
                blockers.append(s)
                continue
        except Exception:
            pass
        if unreadable:
            cut_by_range.append(s)
            continue
        low, high = bounds([s])
        if (top is not None and low.Z >= top - tol) or (low_limit is not None and high.Z <= low_limit + tol):
            cut_by_range.append(s)
        else:
            blockers.append(s)
    return blockers, cut_by_range


def inspect(sheets):
    data = {'version': VERSION, 'revit': uiapp.Application.VersionNumber, 'document': doc.Title, 'sheets': []}
    for sheet in sheets:
        row = {'number': sheet.SheetNumber, 'name': sheet.Name, 'uid': sheet.UniqueId, 'views': []}
        for placement, view in placements(sheet):
            item = {'name': title(view), 'uid': view.UniqueId, 'type': str(view.ViewType), 'annotations': []}
            if isinstance(view, ViewSchedule):
                definition = view.Definition
                item['fields'] = [{'name': definition.GetField(f).GetName(), 'heading': definition.GetField(f).ColumnHeading,
                                   'parameter_id': id_value(definition.GetField(f).ParameterId)} for f in definition.GetFieldOrder()]
                item['filter_count'] = definition.GetFilterCount()
                item['element_ids'] = [id_value(i) for i in FilteredElementCollector(doc, view.Id).WhereElementIsNotElementType().ToElementIds()]
            else:
                item['scale'] = view.Scale
                item['template_uid'] = doc.GetElement(view.ViewTemplateId).UniqueId if id_value(view.ViewTemplateId) >= 0 else None
                for annotation in owned(view):
                    record = {'id': eid(annotation), 'class': annotation.GetType().Name}
                    if isinstance(annotation, Dimension):
                        record['style'] = str(annotation.DimensionType.StyleType)
                        record['references'] = [id_value(r.ElementId) for r in annotation.References]
                        record['value_override'] = annotation.ValueOverride if annotation.NumberOfSegments == 0 else None
                    if isinstance(annotation, TextNote):
                        record['text'] = annotation.Text
                    item['annotations'].append(record)
            row['views'].append(item)
        data['sheets'].append(row)
    return data


def capture():
    return run_capture_wizard()


def box_points(box):
    return [box.Transform.OfPoint(XYZ(x, y, z)) for x in (box.Min.X, box.Max.X)
            for y in (box.Min.Y, box.Max.Y) for z in (box.Min.Z, box.Max.Z)]


def bounds(stones, transform=None):
    transform = transform or Transform.Identity
    points = [transform.OfPoint(p) for stone in stones for p in box_points(stone.get_BoundingBox(None))]
    if not points:
        fail(u'Не вдалося прочитати габарити каменю.')
    return XYZ(min(p.X for p in points), min(p.Y for p in points), min(p.Z for p in points)), XYZ(max(p.X for p in points), max(p.Y for p in points), max(p.Z for p in points))


def center(stones):
    low, high = bounds(stones)
    return low.Add(high).Multiply(0.5)


def stone_transform(source, target):
    if isinstance(source, FamilyInstance) and isinstance(target, FamilyInstance):
        tr = target.GetTransform().Multiply(source.GetTransform().Inverse)
        if tr.HasReflection:
            fail(u'Дзеркальна відповідність {} → {} потребує окремого еталона.'.format(stone_key(source), stone_key(target)))
        if abs(tr.BasisZ.DotProduct(XYZ.BasisZ)-1) > 1e-6:
            fail(u'Нахилені вироби потребують окремого еталона.')
        return tr
    return Transform.CreateTranslation(center([target]).Subtract(center([source])))


def plane_angle(current, desired, normal):
    n = normal.Normalize()
    a = current.Subtract(n.Multiply(current.DotProduct(n))).Normalize()
    b = desired.Subtract(n.Multiply(desired.DotProduct(n))).Normalize()
    return math.atan2(n.DotProduct(a.CrossProduct(b)), a.DotProduct(b))


def presentation_vector(vector, source, target):
    """Preserve a glyph's direction in view coordinates, independent of host rotation."""
    return target.RightDirection.Multiply(vector.DotProduct(source.RightDirection)).Add(
        target.UpDirection.Multiply(vector.DotProduct(source.UpDirection))).Add(
        target.ViewDirection.Multiply(vector.DotProduct(source.ViewDirection)))


def area_transform(source, target, source_main, target_main):
    if len(source) == 1:
        return stone_transform(source[0], target[0])
    # Matched piece centres determine the room rotation, including reversed axes
    # on individual families. The user's new plan can still face project north.
    a, b = [center([s]) for s in source], [center([s]) for s in target]
    ac = XYZ(sum(p.X for p in a)/len(a), sum(p.Y for p in a)/len(a), sum(p.Z for p in a)/len(a))
    bc = XYZ(sum(p.X for p in b)/len(b), sum(p.Y for p in b)/len(b), sum(p.Z for p in b)/len(b))
    dot = sum((p.X-ac.X)*(q.X-bc.X) + (p.Y-ac.Y)*(q.Y-bc.Y) for p,q in zip(a,b))
    cross = sum((p.X-ac.X)*(q.Y-bc.Y) - (p.Y-ac.Y)*(q.X-bc.X) for p,q in zip(a,b))
    if math.hypot(dot, cross) > (1.0/304.8)**2:
        angle = math.atan2(cross, dot)
    else:
        angle = plane_angle(source_main.RightDirection, target_main.RightDirection, XYZ.BasisZ)
    rotation = Transform.CreateRotation(XYZ.BasisZ, angle)
    return Transform.CreateTranslation(bc.Subtract(rotation.OfPoint(ac))).Multiply(rotation)


def stone_dims(stone):
    mm = 1.0/304.8
    low, high = bounds([stone])
    return sorted([(high.X-low.X)/mm, (high.Y-low.Y)/mm, (high.Z-low.Z)/mm], reverse=True)


def stone_size_label(stone):
    return u'{} · {}'.format(stone_label(stone), u' × '.join(u'{:.0f}'.format(x) for x in stone_dims(stone)) + u' мм')


def auto_pair_rigid(sources, targets):
    """Pair reference stones with new stones by geometry. Returns ({source_uid: target_uid}, stats_text).

    1. Find the best rigid move (90-degree steps + shift) using look-alike anchors (Mark + size, else size only).
    2. Match in stages: exact place, then local re-alignment from already matched neighbours
       (a wider room shifts whole walls), then looser distance. Marks are preferred but not required.
    """
    mm = 1.0/304.8

    def info(stone):
        low, high = bounds([stone])
        dims = sorted([(high.X-low.X)/mm, (high.Y-low.Y)/mm, (high.Z-low.Z)/mm])
        c = center([stone])
        m = mark(stone)
        k = role(m) or m or stone_code(stone)
        return {'uid': stone.UniqueId, 'key': (k or u'').strip().upper(), 'dims': dims, 'x': c.X, 'y': c.Y}

    def same_size(a, b, tol=3.0):
        return all(abs(p-q) <= tol for p, q in zip(a['dims'], b['dims']))

    src = [info(x) for x in sources]
    dst = [info(x) for x in targets]
    if not src or not dst:
        return {}, u'немає виробів'

    def move(item, angle, shift):
        ca, sa = math.cos(angle), math.sin(angle)
        return (item['x']*ca - item['y']*sa + shift[0], item['x']*sa + item['y']*ca + shift[1])

    best, best_angle, best_shift, used_key = 0, 0.0, (0.0, 0.0), True
    for use_key in (True, False):
        def compat(a, b):
            return same_size(a, b) and (not use_key or a['key'] == b['key'])
        ranked = []
        for a in src:
            count = sum(1 for b in dst if compat(a, b))
            if count:
                ranked.append((count, a))
        ranked.sort(key=lambda row: row[0])
        for count, a in ranked[:6]:
            for b in dst:
                if not compat(a, b):
                    continue
                for quarter in range(4):
                    angle = quarter * math.pi / 2.0
                    rx, ry = move(a, angle, (0.0, 0.0))
                    shift = (b['x']-rx, b['y']-ry)
                    total = 0
                    for p in src:
                        px, py = move(p, angle, shift)
                        if any(compat(p, q) and math.hypot(px-q['x'], py-q['y']) <= 30.0*mm for q in dst):
                            total += 1
                    if total > best:
                        best, best_angle, best_shift, used_key = total, angle, shift, use_key
        if best >= 3:
            break
    if best < 2:
        return {}, u'не знайдено збігу положення (якір {})'.format(best)

    moved = dict((a['uid'], move(a, best_angle, best_shift)) for a in src)
    result, used, stages = {}, set(), []

    def assign(limit, need_size, need_key, origin=None):
        before = len(result)
        pairs = []
        for a in src:
            if a['uid'] in result:
                continue
            px, py = (origin or moved)[a['uid']]
            for b in dst:
                if b['uid'] in used:
                    continue
                if need_key and a['key'] != b['key']:
                    continue
                if need_size and not same_size(a, b):
                    continue
                distance = math.hypot(px-b['x'], py-b['y'])
                if distance <= limit:
                    pairs.append((distance, a['uid'], b['uid']))
        for distance, a_uid, b_uid in sorted(pairs):
            if a_uid not in result and b_uid not in used:
                result[a_uid] = b_uid
                used.add(b_uid)
        stages.append(len(result) - before)

    by_uid = dict((b['uid'], b) for b in dst)
    assign(40.0*mm, True, True)
    assign(40.0*mm, True, False)
    # Local re-alignment: shift each unmatched stone like its nearest matched neighbours.
    for limit in (250.0, 500.0, 900.0):
        for round_number in range(3):
            local = {}
            for a in src:
                if a['uid'] in result:
                    continue
                px, py = moved[a['uid']]
                near = sorted((math.hypot(px-moved[k][0], py-moved[k][1]), k) for k in result)[:3]
                if not near:
                    continue
                dx = sum(by_uid[result[k]]['x'] - moved[k][0] for d, k in near) / len(near)
                dy = sum(by_uid[result[k]]['y'] - moved[k][1] for d, k in near) / len(near)
                local[a['uid']] = (px+dx, py+dy)
            if not local:
                break
            before = len(result)
            assign(limit*mm, False, True, local)
            assign(limit*mm, True, False, local)
            if len(result) == before:
                break
    assign(900.0*mm, False, True)
    text = u'поворот {}°, якір {} збігів{}; етапи: {}'.format(int(round(math.degrees(best_angle))), best,
                                                           u'' if used_key else u' (без Mark)', u'+'.join(str(x) for x in stages))
    return result, text


def auto_pair_groups(sources, targets):
    """Pair by Mark groups: each group of look-alike stones is aligned on its own (rooms of other sizes
    do not move as one rigid body). Rotation is chosen in 90-degree steps by how many pairs fit."""
    mm = 1.0/304.8

    def info(stone):
        low, high = bounds([stone])
        dims = sorted([(high.X-low.X)/mm, (high.Y-low.Y)/mm, (high.Z-low.Z)/mm])
        c = center([stone])
        m = mark(stone)
        k = role(m) or m or stone_code(stone)
        return {'uid': stone.UniqueId, 'key': (k or u'').strip().upper(), 'dims': dims, 'x': c.X, 'y': c.Y}

    def same_size(a, b, tol=3.0):
        return all(abs(p-q) <= tol for p, q in zip(a['dims'], b['dims']))

    src = [info(x) for x in sources]
    dst = [info(x) for x in targets]
    if not src or not dst:
        return {}, u'немає виробів'
    sg, dg = {}, {}
    for a in src:
        sg.setdefault(a['key'], []).append(a)
    for b in dst:
        dg.setdefault(b['key'], []).append(b)

    def turn(item, quarter):
        angle = quarter * math.pi / 2.0
        ca, sa = math.cos(angle), math.sin(angle)
        return (item['x']*ca - item['y']*sa, item['x']*sa + item['y']*ca)

    def match_group(S, T, quarter, shift_for, limit):
        """Greedy one-to-one inside one group; returns [(distance, a, b)]."""
        pairs = []
        for a in S:
            px, py = turn(a, quarter)
            dx, dy = shift_for(a, px, py)
            for b in T:
                distance = math.hypot(px+dx-b['x'], py+dy-b['y'])
                if distance <= limit:
                    pairs.append((distance + (0.0 if same_size(a, b) else 400.0*mm), distance, a['uid'], b['uid']))
        done_a, done_b, out = set(), set(), []
        for cost, distance, a_uid, b_uid in sorted(pairs):
            if a_uid not in done_a and b_uid not in done_b:
                done_a.add(a_uid)
                done_b.add(b_uid)
                out.append((distance, a_uid, b_uid))
        return out

    def centroid_shift(S, T, quarter):
        pts = [turn(a, quarter) for a in S]
        sx = sum(p[0] for p in pts)/len(pts)
        sy = sum(p[1] for p in pts)/len(pts)
        return (sum(b['x'] for b in T)/len(T) - sx, sum(b['y'] for b in T)/len(T) - sy)

    best_quarter, best_fit = 0, -1
    for quarter in range(4):
        fit = 0
        for key, S in sg.items():
            T = dg.get(key)
            if T and len(T) == len(S) and key:
                shift = centroid_shift(S, T, quarter)
                fit += sum((1500.0*mm - d)/mm for d, x, y in match_group(S, T, quarter, lambda a, px, py: shift, 1500.0*mm))
        if fit > best_fit:
            best_quarter, best_fit = quarter, fit
    quarter = best_quarter
    by_uid = dict((b['uid'], b) for b in dst)
    src_by = dict((a['uid'], a) for a in src)
    result, used, stages = {}, set(), []
    # Stage 1: groups with the same count on both sides.
    for key, S in sg.items():
        T = dg.get(key)
        if T and len(T) == len(S) and key:
            shift = centroid_shift(S, T, quarter)
            for d, a_uid, b_uid in match_group(S, T, quarter, lambda a, px, py: shift, 1500.0*mm):
                result[a_uid] = b_uid
                used.add(b_uid)
    stages.append(len(result))

    def local_shift(a, px, py):
        near = []
        for k, v in result.items():
            qx, qy = turn(src_by[k], quarter)
            near.append((math.hypot(px-qx, py-qy), by_uid[v]['x']-qx, by_uid[v]['y']-qy))
        near.sort()
        near = near[:3]
        if not near:
            return (0.0, 0.0)
        return (sum(n[1] for n in near)/len(near), sum(n[2] for n in near)/len(near))

    # Stage 2: groups of other size (extra or missing pieces), shifted like the nearest paired neighbours.
    for limit in (400.0, 900.0, 1500.0):
        before = len(result)
        for key, S in sg.items():
            T = [b for b in dg.get(key, []) if b['uid'] not in used]
            S2 = [a for a in S if a['uid'] not in result]
            if T and S2:
                for d, a_uid, b_uid in match_group(S2, T, quarter, local_shift, limit*mm):
                    result[a_uid] = b_uid
                    used.add(b_uid)
        stages.append(len(result) - before)
    # Stage 3: whatever is left, by identical size only.
    before = len(result)
    S3 = [a for a in src if a['uid'] not in result]
    T3 = [b for b in dst if b['uid'] not in used]
    for d, a_uid, b_uid in match_group(S3, T3, quarter, local_shift, 500.0*mm):
        if same_size(src_by[a_uid], by_uid[b_uid]):
            result[a_uid] = b_uid
            used.add(b_uid)
    stages.append(len(result) - before)
    # Stage 4: leftovers that are the only look-alikes by size on both sides (Mark may differ).
    before = len(result)
    S4 = [a for a in src if a['uid'] not in result]
    T4 = [b for b in dst if b['uid'] not in used]
    for a in S4:
        options = [b for b in T4 if same_size(a, b)]
        if len(options) == 1 and sum(1 for x in S4 if same_size(x, options[0])) == 1:
            result[a['uid']] = options[0]['uid']
            used.add(options[0]['uid'])
    stages.append(len(result) - before)
    # Stage 5: everything still unpaired goes to the nearest unused new stone (cut layout differs in this room).
    before = len(result)
    S5 = [a for a in src if a['uid'] not in result]
    T5 = [b for b in dst if b['uid'] not in used]
    for d, a_uid, b_uid in match_group(S5, T5, quarter, local_shift, 4000.0*mm):
        result[a_uid] = b_uid
        used.add(b_uid)
    stages.append(len(result) - before)
    return result, u'групи, поворот {}°, якість {}; етапи: {}'.format(quarter*90, int(best_fit), u'+'.join(str(x) for x in stages))


def auto_pair_stones(sources, targets):
    """Run both strategies, keep the better one, fill its gaps from the other. Returns (pairs, stats)."""
    results = []
    for name, function in ((u'жорсткий', auto_pair_rigid), (u'групи', auto_pair_groups)):
        try:
            pairs, text = function(sources, targets)
        except Exception as exc:
            pairs, text = {}, u'{}: помилка {}'.format(name, err_text(exc))
        results.append((len(pairs), pairs, u'[{}: {}] {}'.format(name, len(pairs), text)))
    results.sort(key=lambda row: -row[0])
    merged = dict(results[0][1])
    taken = set(merged.values())
    for uid, target in results[1][1].items():
        if uid not in merged and target not in taken:
            merged[uid] = target
            taken.add(target)
    return merged, u' '.join(r[2] for r in results) + u' → разом {}'.format(len(merged))


def crop_element_id(view):
    """Use the documented sample's ID_PARAM relation, never view.Id +/- offsets."""
    provider = DB.ParameterValueProvider(ElementId(BuiltInParameter.ID_PARAM))
    rule = DB.FilterElementIdRule(provider, DB.FilterNumericEquals(), view.Id)
    candidates = [i for i in FilteredElementCollector(doc).WherePasses(DB.ElementParameterFilter(rule)).ToElementIds()
                  if i != view.Id]
    if len(candidates) == 1:
        return candidates[0]
    # Compatibility fallback: only crop visibility changes; retain exact flags.
    active, visible = view.CropBoxActive, view.CropBoxVisible
    try:
        view.CropBoxActive = True
        view.CropBoxVisible = False
        doc.Regenerate()
        hidden = set(id_value(i) for i in FilteredElementCollector(doc, view.Id).ToElementIds())
        view.CropBoxVisible = True
        doc.Regenerate()
        found = [i for i in FilteredElementCollector(doc, view.Id).ToElementIds()
                 if id_value(i) not in hidden and i != view.Id]
        if len(found) == 1:
            return found[0]
    finally:
        view.CropBoxVisible, view.CropBoxActive = visible, active
        doc.Regenerate()
    fail(u'Не вдалося однозначно знайти область обрізки виду «{}». Поворот не виконано.'.format(title(view)))


def align_plan_frame(source, target, transform):
    """Rotate the crop element, then verify both view axes before copying annotations."""
    desired_right = transform.OfVector(source.RightDirection).Normalize()
    desired_up = transform.OfVector(source.UpDirection).Normalize()
    desired_normal = transform.OfVector(source.ViewDirection).Normalize()
    if desired_normal.DistanceTo(target.ViewDirection.Normalize()) > 1e-6:
        fail(u'Непаралельні площини планів: ' + title(source))
    angle = plane_angle(target.RightDirection, desired_right, target.ViewDirection)
    if abs(angle) > 1e-7:
        crop_id = crop_element_id(target)
        box = target.CropBox
        pivot = box.Transform.OfPoint(box.Min.Add(box.Max).Multiply(0.5))
        axis = Line.CreateBound(pivot, pivot.Add(target.ViewDirection))
        ElementTransformUtils.RotateElement(doc, crop_id, axis, angle)
        doc.Regenerate()
    if (target.RightDirection.Normalize().DistanceTo(desired_right) > 1e-6 or
            target.UpDirection.Normalize().DistanceTo(desired_up) > 1e-6):
        fail(u'Revit не підтвердив поворот виду «{}» за еталоном. Цей крок скасовано.'.format(title(source)))
    return angle


def annotation_glyph(item):
    if isinstance(item, TextNote):
        return item.Coord, item.BaseDirection
    if (isinstance(item, FamilyInstance) and item.Category and
            id_value(item.Category.Id) == int(BuiltInCategory.OST_GenericAnnotation)):
        location = item.Location
        if isinstance(location, DB.LocationPoint):
            return location.Point, item.GetTransform().BasisX
    return None


def refit_plan_crop(target, stones):
    """Recompute only crop extents after rotation; preserve existing view range."""
    crop = target.CropBox
    low, high = bounds(stones, crop.Transform.Inverse)
    margin = 150.0/304.8
    crop.Min = XYZ(low.X-margin, low.Y-margin, crop.Min.Z)
    crop.Max = XYZ(high.X+margin, high.Y+margin, crop.Max.Z)
    target.CropBox = crop


def annotation_anchor(item):
    glyph = annotation_glyph(item)
    if glyph is not None:
        return glyph[0]
    if isinstance(item, IndependentTag):
        return item.TagHeadPosition
    return None


def align_annotation_glyph(source_item, target_item, source_view, target_view):
    """Rotate only text/generic annotation glyphs at their anchors, never detail geometry."""
    old, new = annotation_glyph(source_item), annotation_glyph(target_item)
    if old is None or new is None:
        # IndependentTag's orientation is relative to its owning view in Revit 2020.
        if isinstance(source_item, IndependentTag) and isinstance(target_item, IndependentTag):
            target_item.TagOrientation = source_item.TagOrientation
        return False
    desired = presentation_vector(old[1], source_view, target_view)
    angle = plane_angle(new[1], desired, target_view.ViewDirection)
    if abs(angle) < 1e-7:
        return False
    leaders = []
    if hasattr(target_item, 'GetLeaders'):
        for leader in target_item.GetLeaders():
            leaders.append((leader.End, leader.Elbow, leader.LeaderShape))
    pinned = target_item.Pinned
    try:
        if pinned:
            target_item.Pinned = False
        ElementTransformUtils.RotateElement(doc, target_item.Id,
            Line.CreateBound(new[0], new[0].Add(target_view.ViewDirection)), angle)
        if leaders:
            doc.Regenerate()
            actual = list(target_item.GetLeaders())
            if len(actual) != len(leaders):
                fail(u'Після повороту змінилася кількість виносок.')
            for leader, (end, elbow, shape) in zip(actual, leaders):
                leader.End = end
                if shape != DB.LeaderShape.Straight:
                    leader.Elbow = elbow
                elif leader.LeaderShape != DB.LeaderShape.Straight:
                    leader.Elbow = leader.Anchor
                if leader.LeaderShape != shape:
                    fail(u'Змінилася форма виноски після повороту.')
        doc.Regenerate()
        result = annotation_glyph(target_item)
        # Revit may flip readable text by 180 degrees; generic letter symbols may not.
        error = abs(plane_angle(result[1], desired, target_view.ViewDirection))
        readable_flip = isinstance(target_item, TextNote) and target_item.KeepRotatedTextReadable and abs(error-math.pi) < 1e-6
        if error > 1e-6 and not readable_flip:
            fail(u'Напрямок анотації не відповідає еталону.')
        if result[0].DistanceTo(new[0]) > 1.0/304.8:
            fail(u'Змінилося положення анотації під час повороту.')
    finally:
        target_item.Pinned = pinned
    return True


class ExplicitRebuilder(AnnotationRebuilder):
    """Every model host must be one of the user's explicitly mapped stones."""
    def __init__(self, source_view, target_view, transform, mapping):
        AnnotationRebuilder.__init__(self, doc, source_view, doc, target_view, transform, 10, False, 0)
        self.mapping = mapping

    def match_owner(self, context, source):
        if context.link is not None:
            raise AnnotationMatchError('Linked hosts are outside this recipe.')
        if eid(source) in self.copied_owners:
            return self.contexts[0], self.copied_owners[eid(source)]
        if source.UniqueId not in self.mapping:
            if isinstance(source, FamilyInstance):
                raise AnnotationMatchError('Host {} ({}) is not in the reviewed stone mapping.'.format(
                    eid(source), element_category_name(source)))
            # Walls, levels, grids and other non-stone hosts: geometric match in the target view.
            try:
                return AnnotationRebuilder.match_owner(self, context, source)
            except AnnotationMatchError as exc:
                raise AnnotationMatchError('Host {} ({}) is not a mapped stone and has no verified equivalent '
                                           'in the new view: {}'.format(eid(source), element_category_name(source),
                                                                        str(exc).split('\n')[0]))
        return self.contexts[0], self.mapping[source.UniqueId]

    def _family_axis_signs(self, source, source_context, target, target_context):
        # A dimension may hold several stones; each stone has its own rigid mapping.
        # The view-level transform is only correct for a single-host annotation.
        if source.UniqueId in self.mapping and isinstance(source, FamilyInstance) and isinstance(target, FamilyInstance):
            saved = self.transform
            try:
                self.transform = stone_transform(source, target)
            except ValueError:
                self.transform = saved
            try:
                return AnnotationRebuilder._family_axis_signs(self, source, source_context, target, target_context)
            finally:
                self.transform = saved
        return AnnotationRebuilder._family_axis_signs(self, source, source_context, target, target_context)

    def _reference_transform(self, source_context, source, target_context, target):
        if source.UniqueId in self.mapping:
            return stone_transform(source, target)
        return AnnotationRebuilder._reference_transform(self, source_context, source, target_context, target)


def bind_set_parameter(stones):
    """Add a dedicated instance parameter, without changing the user's shared-parameter file."""
    app = uiapp.Application
    shared = DB.SharedParameterElement.Lookup(doc, SET_GUID)
    categories = app.Create.NewCategorySet()
    for stone in stones:
        if not stone.Category.AllowsBoundParameters:
            fail(u'Категорія {} не підтримує параметр комплекту.'.format(stone.Category.Name))
        categories.Insert(stone.Category)
    if shared:
        definition = shared.GetDefinition()
        old = doc.ParameterBindings.get_Item(definition)
        if not isinstance(old, DB.InstanceBinding):
            fail(u'RSB_SetId має бути параметром екземпляра.')
        for cat in old.Categories:
            categories.Insert(cat)
    else:
        for candidate in FilteredElementCollector(doc).OfClass(DB.ParameterElement):
            if title(candidate) == SET_PARAMETER:
                fail(u'Параметр RSB_SetId з іншим GUID уже існує. Перейменуйте його перед запуском.')
        path = os.path.join(DATA, 'rsb_shared_parameters.txt')
        if not os.path.isdir(DATA):
            os.makedirs(DATA)
        if not os.path.isfile(path):
            with codecs.open(path, 'w', 'utf-8') as stream:
                stream.write('# This is a Revit shared parameter file.\n*META\tVERSION\tMINVERSION\nMETA\t2\t1\n*GROUP\tID\tNAME\n*PARAM\tGUID\tNAME\tDATATYPE\tDATACATEGORY\tGROUP\tVISIBLE\tDESCRIPTION\tUSERMODIFIABLE\n')
        previous = app.SharedParametersFilename
        try:
            app.SharedParametersFilename = path
            shared_file = app.OpenSharedParameterFile()
            if shared_file is None:
                fail(u'Не вдалося створити файл shared parameters.')
            group = shared_file.Groups.get_Item('Room Set Builder') or shared_file.Groups.Create('Room Set Builder')
            definition = group.Definitions.get_Item(SET_PARAMETER)
            if definition is None:
                spec = DB.SpecTypeId.String.Text if hasattr(DB, 'SpecTypeId') else DB.ParameterType.Text
                options = DB.ExternalDefinitionCreationOptions(SET_PARAMETER, spec)
                options.GUID = SET_GUID
                options.Description = 'Room Set Builder schedule membership'
                definition = group.Definitions.Create(options)
        finally:
            app.SharedParametersFilename = previous
    binding = app.Create.NewInstanceBinding(categories)
    group_id = DB.GroupTypeId.Data if hasattr(DB, 'GroupTypeId') else DB.BuiltInParameterGroup.PG_DATA
    success = doc.ParameterBindings.ReInsert(definition, binding, group_id) if shared else doc.ParameterBindings.Insert(definition, binding, group_id)
    if not success:
        fail(u'Не вдалося прив’язати RSB_SetId до категорій каменю.')
    doc.Regenerate()
    return DB.SharedParameterElement.Lookup(doc, SET_GUID).Id


SHEET_PARAM_FIELDS = [u'Sheet Type_01', u'FOLDER', u'SUB-FOLDER', u'UNIT TYPE', u'ROOM AND TYPE', u'LEVEL', u'UNIT']
SHEET_PARAMS = {}      # parameter name -> value written to every sheet of the set (filled at the start of a build)


def sheet_param_default(ref_sheet, name, stones):
    """Start value of a sheet parameter field: the etalon sheet's value, else a hint from the new stones."""
    try:
        p = ref_sheet.LookupParameter(name) if ref_sheet is not None else None
        if p is not None and p.StorageType == StorageType.String and p.HasValue and p.AsString():
            return p.AsString()
    except Exception:
        pass
    try:
        if stones and name == u'ROOM AND TYPE':
            return text_value(stones[0], 'Room Type') or u''
        if stones and name == u'UNIT':
            return text_value(stones[0], 'Unit Number') or u''
    except Exception:
        pass
    return u''


def apply_sheet_params(sheet, notes):
    """Write the values typed on the Комплект step into the sheet; an empty value leaves what the etalon sheet had."""
    for name, value in SHEET_PARAMS.items():
        if not value:
            continue
        p = sheet.LookupParameter(name)
        if p is None or p.IsReadOnly or p.StorageType != StorageType.String:
            notes.append(u'{}: параметр листа «{}» не заповнено (немає на листі або лише для читання).'.format(sheet.SheetNumber, name))
            continue
        p.Set(value)


def copy_strings(source, target, replacements, notes):
    # Names/numbers are explicitly reviewed; text replacement must not overwrite them.
    identity = set(int(x) for x in (BuiltInParameter.VIEW_NAME, BuiltInParameter.SHEET_NAME, BuiltInParameter.SHEET_NUMBER))
    for parameter in source.Parameters:
        if id_value(parameter.Id) in identity:
            continue
        if parameter.StorageType != StorageType.String or not parameter.HasValue:
            continue
        old = parameter.AsString()
        new = replace_text(old, replacements)
        if new == old:
            continue
        dest = target.get_Parameter(parameter.Definition)
        if dest is None or dest.IsReadOnly:
            continue
        if not dest.Set(new):
            notes.append(u'Не оновлено текст параметра {}.'.format(parameter.Definition.Name))


def replace_owned_text(view, pairs, notes):
    for item in owned(view):
        if isinstance(item, TextNote):
            new = replace_text(item.Text, pairs)
            if new != item.Text:
                item.Text = new
        else:
            copy_strings(item, item, pairs, notes)


def configure_view(source, target):
    # Snapshot the reference appearance. Source templates can contain scope boxes
    # and filters tied to the old room, so do not leave that template attached.
    target.ViewTemplateId = ElementId.InvalidElementId
    target.ApplyViewTemplateParameters(source)
    scope = target.get_Parameter(BuiltInParameter.VIEWER_VOLUME_OF_INTEREST_CROP)
    if scope and not scope.IsReadOnly:
        scope.Set(ElementId.InvalidElementId)
    target.Scale = source.Scale
    target.DetailLevel = source.DetailLevel
    target.DisplayStyle = source.DisplayStyle


def configure_plan(source, target, stones, subset=None):
    original = source.GetViewRange()
    new = target.GetViewRange()
    try:
        for name in ('TopClipPlane', 'CutPlane', 'BottomClipPlane', 'ViewDepthPlane'):
            plane = getattr(DB.PlanViewPlane, name)
            lev = original.GetLevelId(plane)
            offset = original.GetOffset(plane)
            if id_value(lev) >= 0:
                level = doc.GetElement(lev)
                offset += level.ProjectElevation - source.GenLevel.ProjectElevation
                new.SetLevelId(plane, target.GenLevel.Id)
            else:
                new.SetLevelId(plane, lev)
            new.SetOffset(plane, offset)
        target.SetViewRange(new)
    finally:
        original.Dispose()
        new.Dispose()
    low, high = bounds(stones, target.CropBox.Transform.Inverse)
    crop = target.CropBox
    margin = 150.0/304.8
    if subset and source.CropBoxActive:
        try:
            s_box = source.CropBox
            old_low, old_high = bounds(subset, s_box.Transform.Inverse)
            dx_min = max(25.0/304.8, old_low.X - s_box.Min.X)
            dx_max = max(25.0/304.8, s_box.Max.X - old_high.X)
            dy_min = max(25.0/304.8, old_low.Y - s_box.Min.Y)
            dy_max = max(25.0/304.8, s_box.Max.Y - old_high.Y)
            crop.Min = XYZ(low.X - dx_min, low.Y - dy_min, crop.Min.Z)
            crop.Max = XYZ(high.X + dx_max, high.Y + dy_max, crop.Max.Z)
        except Exception:
            crop.Min = XYZ(low.X - margin, low.Y - margin, crop.Min.Z)
            crop.Max = XYZ(high.X + margin, high.Y + margin, crop.Max.Z)
    else:
        crop.Min = XYZ(low.X - margin, low.Y - margin, crop.Min.Z)
        crop.Max = XYZ(high.X + margin, high.Y + margin, crop.Max.Z)
    target.CropBox = crop
    try:
        target.CropBoxActive = source.CropBoxActive
        target.CropBoxVisible = source.CropBoxVisible
    except Exception:
        target.CropBoxActive, target.CropBoxVisible = True, False
    src_ann_crop = source.get_Parameter(BuiltInParameter.VIEWER_ANNOTATION_CROP_ACTIVE)
    annotation_crop = target.get_Parameter(BuiltInParameter.VIEWER_ANNOTATION_CROP_ACTIVE)
    if annotation_crop and not annotation_crop.IsReadOnly:
        annotation_crop.Set(src_ann_crop.AsInteger() if src_ann_crop else 0)


def mm(value):
    return int(round(value * 304.8))


FAR_CLIP_GROW_MAX = 2500.0   # mm: the far clip of a new section may grow by at most this much to reach its stones


def section_depth_fix(view, stones):
    """A new section can be cut too shallow. Widen only the depth; never flip the viewing side."""
    try:
        box = view.CropBox
        low, high = bounds(stones, box.Transform.Inverse)
        tol = 5.0 / 304.8
        inside_xy = (high.X >= box.Min.X - tol and low.X <= box.Max.X + tol and
                     high.Y >= box.Min.Y - tol and low.Y <= box.Max.Y + tol)
        if not inside_xy:
            return False
        if high.Z < box.Min.Z - tol and (box.Min.Z - low.Z) > FAR_CLIP_GROW_MAX / 304.8:
            return False      # far beyond the far clip: that is another room, not a shallow section
        margin = 50.0 / 304.8
        # a stone deeper than the far clip (Z below Min, the camera looks toward -Z) only needs a deeper far clip;
        # the viewing side is never flipped
        new_min, new_max = min(box.Min.Z, low.Z - margin), max(box.Max.Z, high.Z + margin)
        if new_min == box.Min.Z and new_max == box.Max.Z:
            return False
        box.Min = XYZ(box.Min.X, box.Min.Y, new_min)
        box.Max = XYZ(box.Max.X, box.Max.Y, new_max)
        view.CropBox = box
        view.CropBoxActive = True
        return True
    except Exception:
        return False


def plan_range_fix(view, stones):
    """A new plan can cut the target stones off with its (copied) View Range. Widen only the range: raise Top
    and lower Bottom / View Depth to the stones; the Cut plane, level and crop stay as they are."""
    try:
        level = view.GenLevel
        if level is None:
            return False
        low, high = bounds(stones)
        margin = 50.0 / 304.8
        need_top, need_bottom = high.Z + margin, low.Z - margin
        base = level.Elevation
        top, cut, bottom, depth = plan_range_abs(view)
        vr = view.GetViewRange()
        try:
            changed = False
            if top is not None and top < need_top:
                vr.SetLevelId(DB.PlanViewPlane.TopClipPlane, level.Id)
                vr.SetOffset(DB.PlanViewPlane.TopClipPlane, need_top - base)
                changed = True
            if bottom is not None and bottom > need_bottom:
                vr.SetLevelId(DB.PlanViewPlane.BottomClipPlane, level.Id)
                vr.SetOffset(DB.PlanViewPlane.BottomClipPlane, need_bottom - base)
                bottom = need_bottom
                changed = True
            if depth is not None and bottom is not None and depth > bottom:
                vr.SetLevelId(DB.PlanViewPlane.ViewDepthPlane, level.Id)
                vr.SetOffset(DB.PlanViewPlane.ViewDepthPlane, bottom - base)
                changed = True
            if changed:
                view.SetViewRange(vr)
            return changed
        finally:
            vr.Dispose()
    except Exception:
        return False


def explain_hidden(view, missing):
    """Human-readable reasons why the new view does not show the target stones."""
    lines = []
    try:
        wanted = List[ElementId]([s.Id for s in missing])
        in_view = set(id_value(x) for x in ids_in_view(view.Id, wanted))
        absent = [s for s in missing if eid(s) not in in_view]
        lines.append(u'Revit не віддає у виді {} з {} виробів.'.format(len(absent), len(missing)))
    except Exception:
        pass
    try:
        hidden = [s for s in missing if s.IsHidden(view)]
        if hidden:
            lines.append(u'Приховано у самому виді (Hide/Isolate): {} з {}.'.format(len(hidden), len(missing)))
    except Exception:
        pass
    try:
        names = set()
        for s in missing:
            if s.Category is not None and view.GetCategoryHidden(s.Category.Id):
                names.add(s.Category.Name)
        for name in sorted(names):
            lines.append(u'Категорію «{}» приховано у виді (Visibility/Graphics).'.format(name))
    except Exception:
        pass
    try:
        if doc.IsWorkshared:
            bad = [s for s in missing if view.GetWorksetVisibility(s.WorksetId) == DB.WorksetVisibility.Hidden]
            if bad:
                lines.append(u'Робочий набір {} виробів вимкнено у виді.'.format(len(bad)))
    except Exception:
        pass
    try:
        if isinstance(view, DB.ViewSection):
            box = view.CropBox
            low, high = bounds(missing, box.Transform.Inverse)
            lines.append(u'Розріз, у координатах виду (мм). Камінь: X {}…{}, Y {}…{}, глибина {}…{}. '
                         u'Рамка виду: X {}…{}, Y {}…{}, глибина {}…{}.'.format(
                mm(low.X), mm(high.X), mm(low.Y), mm(high.Y), mm(low.Z), mm(high.Z),
                mm(box.Min.X), mm(box.Max.X), mm(box.Min.Y), mm(box.Max.Y), mm(box.Min.Z), mm(box.Max.Z)))
            if high.Z < box.Min.Z:
                lines.append(u'Камінь глибше за дальню межу розрізу (Far Clip) на {} мм: збільшіть глибину виду. '
                             u'Якщо це більше за {} мм, схоже, камінь з іншого приміщення — перевірте пари.'.format(
                                 mm(box.Min.Z - high.Z), int(FAR_CLIP_GROW_MAX)))
            elif low.Z > box.Max.Z:
                lines.append(u'Камінь лежить ПЕРЕД площиною розрізу (за камерою): схоже, цільова кімната дзеркальна або '
                             u'повернута, і розріз дивиться з протилежного боку. Потрібен окремий еталон для цього розташування.')
            elif high.X < box.Min.X or low.X > box.Max.X or high.Y < box.Min.Y or low.Y > box.Max.Y:
                lines.append(u'Камінь поза рамкою виду по ширині/висоті: перевірте відповідність пар каменю.')
        elif isinstance(view, DB.ViewPlan):
            vr = view.GetViewRange()
            try:
                parts = []
                for label, name in ((u'Top', 'TopClipPlane'), (u'Cut', 'CutPlane'), (u'Bottom', 'BottomClipPlane'), (u'Depth', 'ViewDepthPlane')):
                    plane = getattr(DB.PlanViewPlane, name)
                    level = doc.GetElement(vr.GetLevelId(plane))
                    base = level.ProjectElevation if level is not None else view.GenLevel.ProjectElevation
                    parts.append(u'{} {}'.format(label, mm(base + vr.GetOffset(plane))))
            finally:
                vr.Dispose()
            low, high = bounds(missing)
            lines.append(u'План. View Range (абсолютні відмітки, мм): {}. Камінь: Z {}…{}.'.format(u', '.join(parts), mm(low.Z), mm(high.Z)))
    except Exception:
        pass
    lines.append(u'Також перевірте Phase / Phase Filter, Design Option та фільтри виду.')
    return lines


def isolate_stones(view, stones):
    if not stones:
        fail(u'Порожній набір каменю для виду ' + title(view))
    progress_note(u'Ізоляція каменю у новому виді…')
    doc.Regenerate()
    view.IsolateElementsTemporary(List[ElementId]([s.Id for s in stones]))
    view.ConvertTemporaryHideIsolateToPermanent()
    doc.Regenerate()
    visible = set(eid(s) for s in visible_stones(view, stones))
    missing = set(eid(s) for s in stones) - visible
    if missing and isinstance(view, DB.ViewSection):
        wanted = [s for s in stones if eid(s) in missing]
        if section_depth_fix(view, wanted):
            doc.Regenerate()
            visible = set(eid(s) for s in visible_stones(view, stones))
            missing = set(eid(s) for s in stones) - visible
    if missing and isinstance(view, DB.ViewPlan):
        if plan_range_fix(view, stones):
            doc.Regenerate()
            visible = set(eid(s) for s in visible_stones(view, stones))
            missing = set(eid(s) for s in stones) - visible
    if missing:
        wanted = [s for s in stones if eid(s) in missing]
        fail(u'Шаблон або View Range приховує цільові вироби {} у виді {}.\n\nДіагностика:\n{}'.format(
            sorted(missing), title(view), u'\n'.join(explain_hidden(view, wanted))))


def is_section_like(view):
    return isinstance(view, DB.ViewSection) and view.ViewType in (ViewType.Section, ViewType.Detail, ViewType.Elevation)


# ---- ELEVATION VIEWS (real Elevation views with native markers on the key plan) ----
ELEV = {'host': None, 'made': 0, 'failed': 0, 'errors': [], 'marker': None, 'off_plan': 0}


def _flat_dir(v):
    h = XYZ(v.X, v.Y, 0.0)
    return h.Normalize() if h.GetLength() > 1e-9 else None


def elevation_type_for(hint_id=None):
    """Elevation ViewFamilyType: the one of the reference when given, else interior-like, else the first."""
    kinds = [t for t in FilteredElementCollector(doc).OfClass(DB.ViewFamilyType) if t.ViewFamily == DB.ViewFamily.Elevation]
    if not kinds:
        return None
    if hint_id is not None:
        for t in kinds:
            if t.Id == hint_id:
                return t
    for t in kinds:
        if any(k in (title(t) or u'').lower() for k in (u'interior', u'внутр', u'разверт', u'розгорт')):
            return t
    return kinds[0]


def _depth_sign(view, cam):
    """+1 when the depth of the view (what it shows) extends from the camera toward +Z of its crop box, -1 toward -Z.
    Read from the crop box itself, measured from the camera `cam` (the origin of the view need not be at the marker)."""
    try:
        box = view.CropBox
        zc = box.Transform.Inverse.OfPoint(XYZ(cam.X, cam.Y, cam.Z)).Z
        return 1.0 if (box.Max.Z - zc) > (zc - box.Min.Z) + 1e-6 else -1.0
    except Exception:
        return -1.0


def build_elevation(section, host, hint_id=None, offset_mm=600.0, at=None):
    """Creates a real Elevation (marker on `host` plan + CreateElevation) with the same orientation and crop as
    `section`. Runs inside the caller's (Sub)Transaction; the caller rolls back on any exception.
    Orientation is matched by the view's RIGHT direction, so it does not depend on ViewDirection sign conventions.
    `at` = (x, y) in mm: the marker stands exactly there (the bubble of the layout preview); without it the marker stands
    `offset_mm` in front of the middle of the view."""
    if host is None or not isinstance(host, DB.ViewPlan) or host.GenLevel is None:
        raise ValueError(u'немає плану для маркерів Elevation')
    etype = elevation_type_for(hint_id)
    if etype is None:
        raise ValueError(u'у проєкті немає типу виду Elevation')
    doc.Regenerate()
    box = section.CropBox
    tr = box.Transform
    right = _flat_dir(tr.BasisX)
    toward = _flat_dir(tr.BasisZ)
    if right is None or toward is None:
        raise ValueError(u'вид не вертикальний')
    mid = tr.OfPoint(XYZ((box.Min.X + box.Max.X) / 2.0, (box.Min.Y + box.Max.Y) / 2.0, 0.0))
    d = offset_mm / 304.8
    if at is not None:
        point = XYZ(at[0] / 304.8, at[1] / 304.8, host.GenLevel.Elevation)
    else:
        point = XYZ(mid.X + toward.X * d, mid.Y + toward.Y * d, host.GenLevel.Elevation)
    try:
        scale = int(section.Scale)
    except Exception:
        scale = 20
    marker = DB.ElevationMarker.CreateElevationMarker(doc, etype.Id, point, scale)
    ELEV['marker'] = marker.Id
    view = marker.CreateElevation(doc, host.Id, 0)
    doc.Regenerate()
    cur = _flat_dir(view.CropBox.Transform.BasisX)
    if cur is None:
        raise ValueError(u'Revit не повернув напрям нового Elevation')
    angle = math.atan2(right.Y, right.X) - math.atan2(cur.Y, cur.X)
    if abs(angle) > 1e-6:
        axis = DB.Line.CreateBound(point, point.Add(XYZ(0, 0, 1)))
        DB.ElementTransformUtils.RotateElement(doc, marker.Id, axis, angle)
        doc.Regenerate()
    vt = view.CropBox.Transform
    got = _flat_dir(vt.BasisX)
    if got is None or got.DotProduct(right) < 0.999:
        raise ValueError(u'не вдалося зорієнтувати марку Elevation за напрямом виду')
    centre = box.Transform.OfPoint(XYZ((box.Min.X + box.Max.X) / 2.0, (box.Min.Y + box.Max.Y) / 2.0, (box.Min.Z + box.Max.Z) / 2.0))
    # Z of the camera (the marker) in the view's own coordinates. The origin of an Elevation is not necessarily at the
    # marker, so "behind the camera" is measured from the marker, never from Z = 0.
    cam = point
    sign = _depth_sign(view, cam)

    def cam_z(transform):
        return transform.Inverse.OfPoint(XYZ(cam.X, cam.Y, cam.Z)).Z

    def behind(transform):
        # the wall centre must lie ahead of the camera, in the direction the view looks (depth side)
        return (transform.Inverse.OfPoint(centre).Z - cam_z(transform)) * sign < -1e-6

    if behind(vt) and at is not None:
        z = vt.BasisZ
        cb = view.CropBox
        raise ValueError(u'марка за розкладкою дивиться не на стіну (змініть ⇄ у розкладці) [центр стіни за камерою на {:.0f} мм; depth={:+.0f}; BasisZ=({:.2f}; {:.2f}); Z рамки=({:.0f}; {:.0f}) мм]'.format(
            -(vt.Inverse.OfPoint(centre).Z - cam_z(vt)) * sign * 304.8, sign, z.X, z.Y, cb.Min.Z * 304.8, cb.Max.Z * 304.8))
    if behind(vt):
        # the wall is behind the camera: the marker stands on the wrong side, move it to the other one
        DB.ElementTransformUtils.MoveElement(doc, marker.Id, XYZ(-2.0 * toward.X * d, -2.0 * toward.Y * d, 0.0))
        cam = XYZ(point.X - 2.0 * toward.X * d, point.Y - 2.0 * toward.Y * d, point.Z)
        doc.Regenerate()
        vt = view.CropBox.Transform
        sign = _depth_sign(view, cam)
        if behind(vt):
            raise ValueError(u'стіна опинилась позаду камери Elevation')
    inv = vt.Inverse
    corners = [XYZ(x, y, z) for x in (box.Min.X, box.Max.X) for y in (box.Min.Y, box.Max.Y) for z in (box.Min.Z, box.Max.Z)]
    pts = [inv.OfPoint(tr.OfPoint(c)) for c in corners]
    crop = view.CropBox
    lo_x, hi_x = min(p.X for p in pts), max(p.X for p in pts)
    lo_y, hi_y = min(p.Y for p in pts), max(p.Y for p in pts)
    zc = cam_z(vt)
    if sign < 0:
        far = min(p.Z for p in pts)
        crop.Min = XYZ(lo_x, lo_y, far if far < zc - 1e-3 else zc - 1.0)
        crop.Max = XYZ(hi_x, hi_y, zc)
    else:
        far = max(p.Z for p in pts)
        crop.Min = XYZ(lo_x, lo_y, zc)
        crop.Max = XYZ(hi_x, hi_y, far if far > zc + 1e-3 else zc + 1.0)
    view.CropBox = crop
    try:
        view.CropBoxActive = True
    except Exception:
        pass
    doc.Regenerate()
    back = view.CropBox
    if abs((back.Max.X - back.Min.X) - (hi_x - lo_x)) > 5.0 / 304.8 or abs((back.Max.Y - back.Min.Y) - (hi_y - lo_y)) > 5.0 / 304.8:
        raise ValueError(u'Revit змінив розміри рамки Elevation')
    return view


def hide_last_marker():
    """The marker just created is hidden on the key plan (a base view shares the bubble of its wall view)."""
    host, ident = ELEV.get('host'), ELEV.get('marker')
    try:
        if host is not None and ident is not None:
            found = doc.GetElement(ident)
            if found is not None and found.CanBeHidden(host):
                host.HideElements(List[ElementId]([ident]))
                return True
    except Exception:
        pass
    return False


def upgrade_to_elevation(section, hint_id=None, at=None):
    """Replaces a just created Section by a real Elevation of the same crop. Returns the Elevation, or None
    (everything is rolled back and the Section stays) when anything goes wrong."""
    host = ELEV['host']
    sub = SubTransaction(doc)
    sub.Start()
    try:
        view = build_elevation(section, host, hint_id, at=at)
        doc.Delete(section.Id)
        if sub.Commit() != TransactionStatus.Committed:
            raise ValueError(u'Revit відкотив створення Elevation')
        ELEV['made'] += 1
        return view
    except (Cancelled, OperationCanceledException):
        if sub.GetStatus() == TransactionStatus.Started:
            sub.RollBack()
        raise
    except Exception as exc:
        if sub.GetStatus() == TransactionStatus.Started:
            sub.RollBack()
        try:
            print(u'[elevation] ' + traceback.format_exc())
        except Exception:
            pass
        if at is not None:
            # the layout point did not work: the marker goes next to the wall as before, and the report says so
            ELEV['off_plan'] += 1
            text = u'марку не вдалося поставити в точку розкладки ({}); поставлено біля стіни'.format(err_text(exc))
            if text not in ELEV['errors'] and len(ELEV['errors']) < 5:
                ELEV['errors'].append(text)
            return upgrade_to_elevation(section, hint_id, None)
        ELEV['failed'] += 1
        text = err_text(exc) + err_where()
        if text not in ELEV['errors'] and len(ELEV['errors']) < 5:
            ELEV['errors'].append(text)
        return None
    finally:
        sub.Dispose()


def configure_view_soft(source, target):
    """Like configure_view, but each step may fail on its own (Section style applied to an Elevation)."""
    for step in (lambda: setattr(target, 'ViewTemplateId', ElementId.InvalidElementId),
                 lambda: target.ApplyViewTemplateParameters(source),
                 lambda: setattr(target, 'Scale', source.Scale),
                 lambda: setattr(target, 'DetailLevel', source.DetailLevel),
                 lambda: setattr(target, 'DisplayStyle', source.DisplayStyle)):
        try:
            step()
        except Exception:
            pass
    try:
        scope = target.get_Parameter(BuiltInParameter.VIEWER_VOLUME_OF_INTEREST_CROP)
        if scope and not scope.IsReadOnly:
            scope.Set(ElementId.InvalidElementId)
    except Exception:
        pass


def create_section_view(source, subset, target_stones, transform):
    """Section / detail / elevation of a wall: same orientation as the reference, moved with the paired
    stones. The crop keeps the reference margins around the stone, so a longer wall gives a longer view."""
    box = source.CropBox
    placed = transform.Multiply(box.Transform)
    old_low, old_high = bounds(subset, box.Transform.Inverse)
    new_low, new_high = bounds(target_stones, placed.Inverse)
    new_box = DB.BoundingBoxXYZ()
    new_box.Transform = placed
    z_margin = 50.0 / 304.8
    min_z = min(box.Min.Z, new_low.Z - z_margin)
    max_z = max(box.Max.Z, new_high.Z + z_margin)
    new_box.Min = XYZ(new_low.X - (old_low.X - box.Min.X), new_low.Y - (old_low.Y - box.Min.Y), min_z)
    new_box.Max = XYZ(new_high.X + (box.Max.X - old_high.X), new_high.Y + (box.Max.Y - old_high.Y), max_z)
    type_id = source.GetTypeId()
    if source.ViewType == ViewType.Detail:
        return DB.ViewSection.CreateDetail(doc, type_id, new_box)
    family = doc.GetElement(type_id)
    from_elevation = getattr(family, 'ViewFamily', None) == DB.ViewFamily.Elevation
    if getattr(family, 'ViewFamily', None) != DB.ViewFamily.Section:
        # An interior elevation cannot be created from a box: the same cut is made as a section first and then
        # replaced by a real Elevation (marker on the key plan). If that fails, the section stays.
        found = [t for t in FilteredElementCollector(doc).OfClass(DB.ViewFamilyType) if t.ViewFamily == DB.ViewFamily.Section]
        if not found:
            fail(u'У проєкті немає типу виду Section для «{}».'.format(title(source)))
        type_id = found[0].Id
    section = DB.ViewSection.CreateSection(doc, type_id, new_box)
    if from_elevation and COPY.get('layout_walls', False):
        upgraded = upgrade_to_elevation(section, source.GetTypeId())
        if upgraded is not None:
            return upgraded
    return section


def create_view(source, subset, target_stones, target_main, transform, name):
    if isinstance(source, DB.ViewPlan) and source.ViewType in (ViewType.FloorPlan, ViewType.CeilingPlan):
        target = DB.ViewPlan.Create(doc, source.GetTypeId(), target_main.GenLevel.Id)
        configure_view(source, target)
        align_plan_frame(source, target, transform)
        configure_plan(source, target, target_stones, subset=subset)
    elif isinstance(source, DB.View3D) and not source.IsPerspective:
        target = DB.View3D.CreateIsometric(doc, source.GetTypeId())
        configure_view(source, target)
        orientation = source.GetOrientation()
        target.SetOrientation(DB.ViewOrientation3D(transform.OfPoint(orientation.EyePosition), transform.OfVector(orientation.UpDirection), transform.OfVector(orientation.ForwardDirection)))
        low, high = bounds(target_stones)
        box = DB.BoundingBoxXYZ()
        margin = XYZ(0.1, 0.1, 0.1)
        box.Min, box.Max = low.Subtract(margin), high.Add(margin)
        target.SetSectionBox(box)
        target.IsSectionBoxActive = True
        target.CropBoxActive = False
    elif is_section_like(source):
        target = create_section_view(source, subset, target_stones, transform)
        configure_view(source, target)
        try:
            target.CropBoxActive, target.CropBoxVisible = True, False
        except Exception:
            pass
    else:
        fail(u'Тип виду {} не підтримується генератором 0.1: {}. Нічого не збережено.'.format(source.ViewType, title(source)))
    target.Name = name
    label = source.get_Parameter(BuiltInParameter.VIEW_DESCRIPTION)
    dest = target.get_Parameter(BuiltInParameter.VIEW_DESCRIPTION)
    if dest and not dest.IsReadOnly:
        dest.Set(label.AsString() if label and label.AsString() else title(source))
    isolate_stones(target, target_stones)
    for old, new in zip(subset, target_stones):
        target.SetElementOverrides(new.Id, source.GetElementOverrides(old.Id))
    return target


def in_plane_transform(additional, view):
    """CopyElements accepts only a rotation about the view normal plus an in-plane shift.
    A per-stone transform can tilt the view plane when a pair is turned relative to the view
    (-> 'The transformation is not within the plane of the destination view'). Keep only
    the in-plane part of it."""
    n = view.ViewDirection.Normalize()
    c0 = view.Origin
    def flat(v):
        return v.Subtract(n.Multiply(v.DotProduct(n)))
    tilted = additional.OfVector(n)
    if abs(abs(tilted.DotProduct(n)) - 1.0) < 1e-9 and not additional.HasReflection:
        origin = additional.Origin
        additional.Origin = origin.Subtract(n.Multiply(origin.DotProduct(n)))
        return additional
    r = view.RightDirection.Normalize()
    rr = flat(additional.OfVector(r))
    angle = plane_angle(r, rr, n) if rr.GetLength() > 1e-9 else 0.0
    delta = flat(additional.OfPoint(c0).Subtract(c0))
    return Transform.CreateTranslation(delta).Multiply(Transform.CreateRotationAtPoint(n, angle, c0))


def annotation_transform(item, source_stones, mapping, fallback, source_view):
    hosts = []
    if isinstance(item, Dimension):
        hosts = [doc.GetElement(r.ElementId) for r in item.References]
    elif isinstance(item, IndependentTag):
        hosts = [doc.GetElement(r.ElementId) for r in tk_tag_references(item)]
    hosts = [h for h in hosts if h and h.UniqueId in mapping]
    if hosts and len(set(eid(h) for h in hosts)) == 1:
        return stone_transform(hosts[0], mapping[hosts[0].UniqueId])
    if len(source_stones) == 1:
        return stone_transform(source_stones[0], mapping[source_stones[0].UniqueId])
    if not hosts and source_stones:
        box = item.get_BoundingBox(source_view)
        if box:
            point = box.Transform.OfPoint(box.Min.Add(box.Max).Multiply(0.5))
            distances = sorted([(point.DistanceTo(center([s])), eid(s), s) for s in source_stones])
            if len(distances) == 1 or distances[1][0] - distances[0][0] > 5.0/304.8:
                s = distances[0][2]
                return stone_transform(s, mapping[s.UniqueId])
    return fallback


def copy_annotations(source, target, subset, mapping, transform, pairs, notes, omissions,
                     phase='all', deferred=None, copies=None):
    """Integrates our fast SheetViewRebuilder & automatic view-space element pairing,
    while strictly respecting skipped/unpaired recipe stones and skipping unsafe dimensions on rotated stones."""
    if isinstance(source, DB.View3D):
        if phase != 'dims' and any(isinstance(e, (TextNote, Dimension, IndependentTag, FamilyInstance)) for e in owned(source)):
            omissions.append(u'3D {}: анотації 3D потребують перевірки вручну.'.format(title(source)))
        return {} if copies is None else copies

    recipe_uids = COPY.get('recipe_stone_uids') or set()
    used_target_uids = set(v.UniqueId for v in (mapping or {}).values() if v is not None)

    # Automatic in-view pairing is only allowed for non-recipe context elements (or when mapping is empty),
    # so an intentionally skipped/unpaired recipe stone NEVER steals a neighbor stone's annotations!
    auto_map, anchor_s, anchor_t, view_tr = pair_elements_in_view(source, target)
    merged_map = {}
    for s_uid, t_el in auto_map.items():
        if s_uid in recipe_uids:
            continue
        if t_el is not None and t_el.UniqueId not in used_target_uids:
            merged_map[s_uid] = t_el

    if mapping:
        for s_uid, t_el in mapping.items():
            if t_el is not None:
                merged_map[s_uid] = t_el

    # Block any unpaired recipe stone from falling back to geometric owner matching
    skipped_recipe_uids = set(u for u in recipe_uids if u not in (mapping or {}) or (mapping or {}).get(u) is None)

    # Also check if any paired stone in this view is rotated > 5 degrees relative to the view transform
    rotated_uids = set()
    for a in (subset or []):
        b = merged_map.get(a.UniqueId)
        if b is not None and isinstance(a, FamilyInstance) and isinstance(b, FamilyInstance):
            try:
                own = b.GetTransform().Multiply(a.GetTransform().Inverse)
                turn = math.degrees(plane_angle(transform.BasisX, own.BasisX, XYZ.BasisZ))
                turn = (turn + 180.0) % 360.0 - 180.0
                if abs(turn) > 5.0 and abs(abs(turn) - 180.0) > 5.0:
                    rotated_uids.add(a.UniqueId)
            except Exception:
                pass

    # Remove rotated stones from dimension/tag automatic host map if in dims phase, or mark them in prepared_owner_errors
    safe_map = dict((k, v) for k, v in merged_map.items() if k not in skipped_recipe_uids)
    shared_caches = COPY.get('shared_caches')
    if isinstance(shared_caches, dict):
        shared_caches['blocked_source_uids'] = skipped_recipe_uids
        shared_caches['rotated_source_uids'] = rotated_uids

    target_stones = [safe_map[s.UniqueId] for s in (subset or []) if s.UniqueId in safe_map]
    if subset and target_stones and len(subset) == len(target_stones):
        view_tr = view_stone_transform(subset, target_stones, source, target, view_tr)

    copy_opts = {
        'dimensions': bool(COPY.get('dimensions', True)) and not bool(rotated_uids),
        'tags': bool(COPY.get('tags', True)),
        'details': True,
        'sheet_annotations': True,
        'align_viewports': True,
        'replace_existing': False,
    }
    if rotated_uids and phase != 'dims' and COPY.get('dimensions', True):
        omissions.append(u'Вид «{}»: частина каменю повернута відносно еталона — розміри пропущено автоматично, перенесено лише теги та підписи.'.format(title(target)))

    eff_phase = 'all' if phase == 'main' else phase
    copies_out, _ = transfer_view_annotations(
        source, target, safe_map, subset or anchor_s, view_tr, pairs, copy_opts,
        notes, omissions, phase=eff_phase, deferred=deferred, copies=copies,
        shared_caches=shared_caches
    )
    return copies_out


def clone_schedule(source, name, set_id, parameter_id, target_stones):
    if source.Definition.IsKeySchedule or source.Definition.HasEmbeddedSchedule:
        fail(u'Key Schedule та embedded schedules не підтримуються.')
    target = doc.GetElement(source.Duplicate(ViewDuplicateOption.Duplicate))
    target.Name = name
    target.ViewTemplateId = ElementId.InvalidElementId
    definition = target.Definition
    # The explicit membership replaces the source's scope, preserving fields, totals and formatting.
    definition.ClearFilters()
    if hasattr(definition, 'IsFilteredBySheet'):
        definition.IsFilteredBySheet = False
    field = next((definition.GetField(f) for f in definition.GetFieldOrder() if definition.GetField(f).ParameterId == parameter_id), None)
    if field is None:
        available = [f for f in definition.GetSchedulableFields() if f.ParameterId == parameter_id]
        if len(available) != 1:
            fail(u'Специфікація не підтримує параметр RSB_SetId. Перевірте категорію каменю.')
        field = definition.AddField(available[0])
    field.IsHidden = True
    definition.AddFilter(DB.ScheduleFilter(field.FieldId, DB.ScheduleFilterType.Equal, set_id))
    doc.Regenerate()
    actual = set(id_value(i) for i in FilteredElementCollector(doc, target.Id).WhereElementIsNotElementType().ToElementIds())
    expected = set(eid(s) for s in target_stones)
    if actual != expected:
        fail(u'Stone Schedule не відповідає вибраному каменю. Відсутні ID: {}. Зайві ID: {}. Перевірте категорії та вкладені вироби.'.format(sorted(expected-actual), sorted(actual-expected)))
    return target


def create_references(main, jobs, notes, omissions):
    """Use actual new view identities. Sheet/detail labels are provided by Revit."""
    for source, target, subset, stones, transform in jobs:
        if target.Id == main.Id or not isinstance(target, DB.ViewPlan) or target.ViewType != ViewType.FloorPlan:
            continue
        sub = SubTransaction(doc)
        try:
            sub.Start()
            # the rectangle is built in the plan's own axes, so a rotated plan gets a callout around the stone, not a skewed one
            tr = main.CropBox.Transform
            low, high = bounds(stones, tr.Inverse)
            margin = 25.0/304.8
            z = main.GenLevel.Elevation
            p1 = tr.OfPoint(XYZ(low.X-margin, low.Y-margin, 0.0))
            p2 = tr.OfPoint(XYZ(high.X+margin, high.Y+margin, 0.0))
            DB.ViewSection.CreateReferenceCallout(doc, main.Id, target.Id, XYZ(p1.X, p1.Y, z), XYZ(p2.X, p2.Y, z))
            if sub.Commit() != TransactionStatus.Committed:
                raise ValueError('Revit rolled back the reference callout.')
        except Exception as exc:
            if sub.GetStatus() == TransactionStatus.Started:
                sub.RollBack()
            omissions.append(u'Посилання {} → {}: {}'.format(title(main), title(target), exc))
        finally:
            sub.Dispose()
    notes.append(u'Посилання на плани виробів створено заново. Перевірте положення бульбашок; оформлення нативних маркерів може відрізнятися від еталона.')


def view_on_sheet(view):
    try:
        return any(vp.ViewId == view.Id for vp in FilteredElementCollector(doc).OfClass(Viewport))
    except Exception:
        return False


def section_plan_line(view, level_z, offset_mm=450.0):
    """(tail, head) of a section line in plan for an existing elevation/section view."""
    box = view.CropBox
    tr = box.Transform
    zc = (box.Min.Z + box.Max.Z)/2.0
    bz = XYZ(tr.BasisZ.X, tr.BasisZ.Y, 0.0)
    if bz.GetLength() < 1e-9 or abs(zc) < 1e-9:
        return None
    look = bz.Normalize().Multiply(1.0 if zc > 0 else -1.0)
    d = XYZ(look.Y, -look.X, 0.0)
    c = tr.OfPoint(XYZ((box.Min.X + box.Max.X)/2.0, (box.Min.Y + box.Max.Y)/2.0, 0.0))
    c = XYZ(c.X, c.Y, level_z).Subtract(look.Multiply(offset_mm/304.8))
    half = (box.Max.X - box.Min.X)/2.0
    return c.Subtract(d.Multiply(half)), c.Add(d.Multiply(half))


def section_plan_marker_target(view, level_z, offset_mm=600.0):
    """(center_xyz, look_vector) in plan for placing a native Elevation marker."""
    box = view.CropBox
    tr = box.Transform
    zc = (box.Min.Z + box.Max.Z)/2.0
    bz = XYZ(tr.BasisZ.X, tr.BasisZ.Y, 0.0)
    if bz.GetLength() < 1e-9 or abs(zc) < 1e-9:
        return None, None
    look = bz.Normalize().Multiply(1.0 if zc > 0 else -1.0)
    c = tr.OfPoint(XYZ((box.Min.X + box.Max.X)/2.0, (box.Min.Y + box.Max.Y)/2.0, 0.0))
    center = XYZ(c.X, c.Y, level_z).Subtract(look.Multiply(offset_mm/304.8))
    return center, look


def hide_section_markers(main, views):
    """Hide section cut lines of all views in the key plan view (view-specific hide)."""
    try:
        present = set(id_value(i) for i in FilteredElementCollector(doc, main.Id).ToElementIds())
        ids = [v.Id for v in views if id_value(v.Id) in present]
        ids = [i for i in ids if doc.GetElement(i).CanBeHidden(main)]
        if ids:
            main.HideElements(List[ElementId](ids))
        return len(ids)
    except Exception:
        return 0


def create_section_references(main, views, notes, omissions):
    """Place native Elevation Markers (clean circle + arrow pointing to wall) on key plan,
    avoiding cluttered criss-crossing Section cut lines across the floor plan."""
    if main is None or not views or not isinstance(main, DB.ViewPlan) or main.GenLevel is None:
        return
    z = main.GenLevel.Elevation
    elev_done = []
    sec_done = []

    # First pass: hide raw section cut lines of newly created views in key plan
    hide_section_markers(main, views)

    # Find an Elevation ViewFamilyType (prefer Interior Elevation / Внутрішня розгортка)
    elev_types = [t for t in FilteredElementCollector(doc).OfClass(DB.ViewFamilyType) if t.ViewFamily == DB.ViewFamily.Elevation]
    elev_type = None
    if elev_types:
        elev_type = next((t for t in elev_types if any(k in (title(t) or u'').lower() for k in (u'interior', u'внутр', u'разверт', u'розгорт'))), elev_types[0])

    for view in views:
        if not is_section_like(view):
            continue
        if view.ViewType == ViewType.Elevation:
            continue  # a real Elevation already has its own marker on the plan
        sub = SubTransaction(doc)
        try:
            sub.Start()
            created_elevation = False
            center, look = section_plan_marker_target(view, z)
            if elev_type is not None and center is not None and look is not None:
                try:
                    marker = DB.ElevationMarker.CreateReferenceElevationMarker(doc, elev_type.Id, center, main.Id)
                    marker.CreateReferenceElevation(doc, 0, view.Id)
                    rot_angle = math.atan2(look.Y, look.X) - math.pi / 2.0
                    if abs(rot_angle) > 1e-4:
                        axis = DB.Line.CreateBound(center, center.Add(XYZ(0, 0, 1)))
                        DB.ElementTransformUtils.RotateElement(doc, marker.Id, axis, rot_angle)
                    created_elevation = True
                    elev_done.append(view)
                except Exception:
                    created_elevation = False

            if not created_elevation:
                # Fallback to reference section only if ElevationMarker cannot be placed
                line = section_plan_line(view, z)
                if line is None:
                    raise ValueError(u'не вдалося визначити позицію розрізу')
                DB.ViewSection.CreateReferenceSection(doc, main.Id, view.Id, line[1], line[0])
                sec_done.append(view)

            if sub.Commit() != TransactionStatus.Committed:
                raise ValueError('Revit rolled back the reference marker.')
        except Exception as exc:
            if sub.GetStatus() == TransactionStatus.Started:
                sub.RollBack()
            omissions.append(u'Маркер {} -> {}: {}'.format(title(main), title(view), exc))
        finally:
            sub.Dispose()

    # Second pass: ensure raw section lines of newly created views remain hidden in key plan
    hide_section_markers(main, views)

    if elev_done:
        notes.append(u'Кей-план «{}»: створено нативні марки Elevation (розгортки) для {} видів без ліній розрізів.'.format(
            title(main), len(elev_done)))
    if sec_done:
        notes.append(u'Кей-план «{}»: створено розрізи-посилання для {} видів.'.format(title(main), len(sec_done)))


def outline_rect(outline):
    """Read a paper-space rectangle without inventing bounds for unavailable geometry."""
    if outline is None:
        raise ValueError(u'Revit не повернув контур.')
    low, high = outline.MinimumPoint, outline.MaximumPoint
    result = [low.X, low.Y, high.X, high.Y]
    if any(math.isnan(x) or math.isinf(x) for x in result) or high.X < low.X or high.Y < low.Y:
        raise ValueError(u'Revit повернув некоректні межі.')
    return result


def port_box(port, issues=None):
    """The title is an optional diagnostic; a failed title read cannot destroy a package."""
    body = outline_rect(port.GetBoxOutline())
    try:
        label = outline_rect(port.GetLabelOutline())
        # Some hidden/empty labels return a point outline. Do not enlarge the view to (0,0).
        if label[0] == label[2] and label[1] == label[3]:
            return body
        return [min(body[0],label[0]), min(body[1],label[1]), max(body[2],label[2]), max(body[3],label[3])]
    except (Cancelled, OperationCanceledException, RegenerationFailedException, ModificationForbiddenException):
        raise
    except Exception as exc:
        if issues is not None:
            issues.append(u'Межі підпису viewport недоступні. Перевірено лише межі самого виду; підпис перевірте на листі вручну. Revit: ' + err_text(exc))
        return body


def audit_package_layout(sheets, omissions):
    """Read-only checks after Commit; local geometry-read failures become explicit warnings.

    Creation errors and fatal document/cancellation errors are never swallowed here.
    The review still offers rollback or saving a draft with these warnings.
    """
    audit = []
    for sheet in sheets:
        entry = {'number': sheet.SheetNumber, 'status': 'checked', 'items': [], 'issues': []}
        audit.append(entry)
        bounds_sheet = None
        try:
            outline = sheet.Outline
            bounds_sheet = [outline.Min.U,outline.Min.V,outline.Max.U,outline.Max.V]
            if any(math.isnan(x) or math.isinf(x) for x in bounds_sheet) or bounds_sheet[2] <= bounds_sheet[0] or bounds_sheet[3] <= bounds_sheet[1]:
                raise ValueError(u'Контур листа порожній або некоректний.')
        except (Cancelled, OperationCanceledException, RegenerationFailedException, ModificationForbiddenException):
            raise
        except Exception as exc:
            bounds_sheet = None
            entry['issues'].append(u'Не вдалося перевірити межі листа. Перевірте розміщення вручну. Revit: ' + err_text(exc))
        boxes = []
        try:
            items = placements(sheet)
        except (Cancelled, OperationCanceledException, RegenerationFailedException, ModificationForbiddenException):
            raise
        except Exception as exc:
            items = []
            entry['issues'].append(u'Не вдалося прочитати розміщені види. Перевірте лист вручну. Revit: ' + err_text(exc))
        for placement, view in items:
            record = {'view': title(view), 'status': 'checked', 'bounds': None, 'issues': []}
            entry['items'].append(record)
            try:
                if isinstance(placement, Viewport):
                    box = port_box(placement,record['issues'])
                else:
                    bound = placement.get_BoundingBox(sheet)
                    if bound is None:
                        raise ValueError(u'Revit не повернув габарити специфікації.')
                    points = box_points(bound)
                    box = [min(p.X for p in points),min(p.Y for p in points),max(p.X for p in points),max(p.Y for p in points)]
                    if any(math.isnan(x) or math.isinf(x) for x in box):
                        raise ValueError(u'Revit повернув некоректні габарити специфікації.')
                record['bounds'] = box
                boxes.append((record['view'],box))
            except (Cancelled, OperationCanceledException, RegenerationFailedException, ModificationForbiddenException):
                raise
            except Exception as exc:
                record['issues'].append(u'Автоматична перевірка розміщення недоступна; елемент залишено на листі. Перевірте його вручну. Revit: ' + err_text(exc))
            if record['issues']:
                record['status'] = 'partial' if record['bounds'] is not None else 'unavailable'
                entry['issues'].extend(record['view'] + ': ' + issue for issue in record['issues'])
        if bounds_sheet is not None:
            entry['issues'].extend(layout_issues(bounds_sheet,boxes))
        if entry['issues']:
            entry['status'] = 'needs_review'
            omissions.extend(sheet.SheetNumber + ': ' + issue for issue in entry['issues'])
    return audit


# 0.5 workflow UI. All saved state contains UniqueIds and text, never API objects.
from System.Windows.Controls import Border, TabControl, TabItem, ScrollBarVisibility, Grid as WpfGrid, ColumnDefinition, RowDefinition
from System.Windows.Controls.Primitives import UniformGrid


def fit_window(win):
    area = System.Windows.SystemParameters.WorkArea
    win.Width = min(win.Width, max(480, area.Width - 48))
    win.Height = min(win.Height, max(360, area.Height - 64))
    win.MinWidth = min(560, win.Width)
    win.MinHeight = min(400, win.Height)


def ui_text(text, bold=False):
    result = TextBlock()
    result.Text, result.TextWrapping = text, TextWrapping.Wrap
    if bold:
        result.FontWeight = System.Windows.FontWeights.SemiBold
    return result


def scroll_content(content):
    scroll = ScrollViewer()
    scroll.VerticalScrollBarVisibility = ScrollBarVisibility.Auto
    scroll.HorizontalScrollBarVisibility = ScrollBarVisibility.Disabled
    scroll.Content = content
    return scroll


PROGRESS = None
AUTO_SKIP = {'on': False}  # режим: пропускати всі подальші помилки без діалогу
COPY = {'dimensions': True, 'tags': True}  # що копіювати у види (галочки кроку 4)
import time as _time


class StageTimer(object):
    """Вимірює тривалість етапів і окремих елементів. Час очікування у діалогах не враховується."""
    def __init__(self):
        self.stages, self.parts, self.units = [], {}, []
        self.dialog, self.name, self.started = 0.0, None, None

    def mark(self, name=None):
        now = _time.time()
        if self.name is not None:
            self.stages.append((self.name, now - self.started - self.dialog))
        self.name, self.started, self.dialog = name, now, 0.0

    def add(self, key, seconds):
        self.parts[key] = self.parts.get(key, 0.0) + seconds

    def lines(self):
        def fmt(sec):
            return u'{}хв {:02d}с'.format(int(sec // 60), int(sec % 60)) if sec >= 60 else u'{:.1f}с'.format(sec)
        total = sum(s for n, s in self.stages)
        out = [u'Час етапів (разом {}, без очікування діалогів):'.format(fmt(total))]
        out += [u'  {}: {}'.format(n, fmt(s)) for n, s in self.stages]
        out += [u'  · {}: {}'.format(k, fmt(v)) for k, v in sorted(self.parts.items())]
        slow = sorted(self.units, key=lambda x: -x[2])[:5]
        if slow:
            out.append(u'Найповільніші елементи:')
            out += [u'  {} «{}»: {}'.format(u'лист' if k == 'sheet' else u'вид', t, fmt(s)) for k, t, s in slow]
        return out


STAGE = StageTimer()


def pump_ui():
    """Let WPF repaint and react to clicks while Revit is busy inside a transaction."""
    try:
        from System.Windows.Threading import Dispatcher, DispatcherPriority, DispatcherFrame, DispatcherOperationCallback
        frame = DispatcherFrame()
        def leave(state):
            frame.Continue = False
            return None
        Dispatcher.CurrentDispatcher.BeginInvoke(DispatcherPriority.Background, DispatcherOperationCallback(leave), None)
        Dispatcher.PushFrame(frame)
    except Exception:
        pass


class BuildProgress(object):
    """Modeless progress window. Revit's own window is disabled while it is open, so clicks
    on a 'frozen' Revit cannot be processed in the middle of a transaction."""

    def __init__(self, total):
        import time
        self.time = time
        self.total, self.done = max(1, int(total)), 0
        self.cancel, self.closing_ok, self.locked = False, False, False
        self.started, self.last_pump = time.time(), 0.0
        self.win = None
        try:
            from System.Windows.Controls import ProgressBar
            win, panel, buttons = window(u'Створення комплекту', u'')
            win.Width, win.Height = 640, 410
            win.MinWidth, win.MinHeight = 560, 380
            win.ResizeMode = System.Windows.ResizeMode.NoResize
            panel.Children.Clear()
            self.stage_text = ui_text(u'Підготовка…', True)
            self.stage_text.FontSize = 18
            self.stage_text.Foreground = ui_brush('#1C1C1E')
            self.detail_text = ui_text(u'')
            self.detail_text.FontSize = 12.5
            self.detail_text.Foreground = ui_brush('#8E8E93')
            self.detail_text.Margin = Thickness(0, 2, 0, 0)
            self.detail_text.MinHeight = 34
            titles = StackPanel()
            titles.VerticalAlignment = VerticalAlignment.Center
            titles.Children.Add(self.stage_text)
            titles.Children.Add(self.detail_text)
            tile = ui_tile(u'\uE72C', '#007AFF', 44, 22)
            tile.Margin = Thickness(0, 0, 14, 0)
            DockPanel.SetDock(tile, Dock.Left)
            head = DockPanel()
            head.Margin = Thickness(0, 0, 0, 18)
            head.Children.Add(tile)
            head.Children.Add(titles)
            DockPanel.SetDock(head, Dock.Top)
            panel.Children.Add(head)
            stack = StackPanel()
            self.bar = ProgressBar()
            self.bar.Minimum, self.bar.Maximum, self.bar.Value = 0, self.total, 0
            self.bar.Height = 16
            self.counter = ui_text(u'')
            self.counter.FontSize, self.counter.Foreground = 12, ui_brush('#636366')
            self.counter.Margin = Thickness(0, 8, 0, 14)
            stack.Children.Add(self.bar)
            stack.Children.Add(self.counter)
            stack.Children.Add(ui_note(u'Revit може на кілька секунд «замирати» всередині одного кроку — це нормально. '
                                       u'Вікно Revit тимчасово заблоковано; нічого не закривайте.', 'gray'))
            panel.Children.Add(stack)
            self.cancel_button = button(buttons, u'Скасувати й відкотити', self.request_cancel, kind='danger')
            win.Closing += self.on_closing
            win.Show()
            self.win = win
            self.lock_revit()
        except Exception:
            self.win = None
        self.refresh()
        self.pump(True)

    def lock_revit(self):
        try:
            import ctypes
            ctypes.windll.user32.EnableWindow(ctypes.c_void_p(uiapp.MainWindowHandle.ToInt64()), 0)
            self.locked = True
        except Exception:
            self.locked = False

    def unlock_revit(self):
        try:
            import ctypes
            ctypes.windll.user32.EnableWindow(ctypes.c_void_p(uiapp.MainWindowHandle.ToInt64()), 1)
        except Exception:
            pass
        self.locked = False

    def on_closing(self, sender, args):
        if not self.closing_ok:
            args.Cancel = True
            self.request_cancel(None, None)

    def request_cancel(self, sender, args):
        self.cancel = True
        try:
            self.stage_text.Text = u'Скасування…'
            self.detail_text.Text = u'Поточний крок завершується, після цього всі зміни буде відкочено.'
            self.cancel_button.IsEnabled = False
        except Exception:
            pass

    def refresh(self):
        if self.win is None:
            return
        try:
            seconds = int(self.time.time() - self.started)
            done = min(self.done, self.total)
            self.bar.Maximum, self.bar.Value = self.total, done
            self.counter.Text = u'Виконано кроків: {} з {} ({}%) · минуло {}:{:02d}'.format(
                done, self.total, int(100.0 * done / self.total), seconds // 60, seconds % 60)
        except Exception:
            pass

    def pump(self, force=False):
        if self.win is None:
            return
        now_value = self.time.time()
        if force or now_value - self.last_pump > 0.15:
            self.last_pump = now_value
            pump_ui()

    def stage(self, text, detail=u''):
        if self.win is not None and not self.cancel:
            try:
                self.stage_text.Text, self.detail_text.Text = text, detail
            except Exception:
                pass
        self.refresh()
        self.pump(True)

    def note(self, detail):
        if self.win is not None and not self.cancel:
            try:
                self.detail_text.Text = detail
            except Exception:
                pass
            self.pump()

    def advance(self, amount=1):
        self.done += amount
        self.refresh()
        self.pump(True)

    def checkpoint(self):
        """Call only between units, outside run_unit: a cancel there must not open the retry dialog."""
        self.pump(True)
        if self.cancel:
            raise Cancelled()

    def hide(self):
        if self.win is not None:
            self.unlock_revit()
            try:
                self.win.Hide()
            except Exception:
                pass

    def show(self):
        if self.win is not None:
            try:
                self.win.Show()
            except Exception:
                pass
            self.lock_revit()
            self.pump(True)

    def close(self):
        self.unlock_revit()
        if self.win is not None:
            self.closing_ok = True
            try:
                self.win.Close()
            except Exception:
                pass
            self.win = None


def progress_note(text):
    if PROGRESS is not None:
        PROGRESS.note(text)



def clean_name(value):
    # Revit's object-name restrictions; API validation below remains authoritative.
    return re.sub(r'\s+', ' ', re.sub(r'[\\:{}\[\]|;<>?`~\x00-\x1f]', ' - ', value or '')).strip()


def name_error(value, occupied=None):
    value = (value or '').strip()
    if not value:
        return u'Введіть значення.'
    if not NamingUtils.IsValidName(value) or any(ord(c) < 32 for c in value):
        return u'Приберіть заборонені символи: \\ : { } [ ] | ; < > ? ` ~'
    if occupied is not None and value.lower() in set(x.strip().lower() for x in occupied):
        return u'Таке значення вже існує. Змініть його або запропонуйте вільне.'
    return ''


def free_name(value, occupied):
    base = clean_name(value) or 'RSB'
    used = set(x.strip().lower() for x in occupied)
    candidate, suffix = base, 2
    while candidate.lower() in used:
        candidate = base + ' - ' + str(suffix)
        suffix += 1
    return candidate


def merge_proposal(rows, key, proposed):
    """Regenerate defaults after input changes, retaining all manual edits and exclusions."""
    row = rows.setdefault(key, {'include': True, '_auto': {}})
    previous = row.setdefault('_auto', {})
    for field, value in proposed.items():
        if field not in row or row[field] == previous.get(field):
            row[field] = value
        previous[field] = value
    return row


class DraftStore(object):
    def __init__(self, recipe=None):
        self.project = doc.ProjectInformation.UniqueId
        self.recipe = recipe
        identity = str(uuid.UUID(recipe['id'])) if recipe else re.sub(r'[^a-zA-Z0-9_-]', '', self.project)
        self.path = os.path.join(DATA, 'draft_' + ('build_' if recipe else 'reference_') + identity + '.json')

    def load(self):
        if os.path.isfile(self.path):
            data = read_json(self.path)
            if data.get('project_uid') == self.project and data.get('status') == 'editing':
                return data
        return {'schema': 1, 'project_uid': self.project, 'status': 'editing', 'step': 0,
                'recipe_id': self.recipe['id'] if self.recipe else str(uuid.uuid4()),
                'mapping': {}, 'sheets': {}, 'views': {}, 'stones': [], 'main': None,
                'key': '', 'replacements': '', 'prefix': '', 'name': '',
                'layout_walls': False, 'layout_walls_manual': False,
                'copy_dimensions': True, 'copy_tags': True,
                'preset': sorted(PRESETS)[0], 'selected_sheets': []}

    def save(self, data):
        data['updated'] = now()
        temporary = self.path + '.' + str(uuid.uuid4()) + '.tmp'
        try:
            write_json(temporary, data)
            if System.IO.File.Exists(self.path):
                System.IO.File.Replace(temporary, self.path, None)
            else:
                System.IO.File.Move(temporary, self.path)
        finally:
            if System.IO.File.Exists(temporary):
                System.IO.File.Delete(temporary)

    def pending(self):
        try:
            return os.path.isfile(self.path) and self.load().get('updated') is not None
        except Exception:
            return False


def recipe_content(recipe):
    if recipe.get('schema') != 1 or recipe.get('project_uid') != doc.ProjectInformation.UniqueId:
        fail(u'Оберіть еталон з цього RVT.')
    sheets = [element(ident) for ident in recipe['sheets']]
    views, seen = [], set()
    for sheet in sheets:
        for placement, view in placements(sheet):
            if view.UniqueId not in seen:
                views.append(view)
                seen.add(view.UniqueId)
    if recipe['main'] not in seen:
        fail(u'Головний план еталона більше не розміщений на його листах. Збережіть еталон повторно.')
    if sum(isinstance(v, ViewSchedule) for v in views) < 1:
        fail(u'В еталоні має бути одна Stone Schedule. Виправте склад листів еталона.')
    return sheets, views


def text_pairs(recipe, draft):
    pairs = parse_replacements(draft.get('replacements', ''))
    explicit = set(a for a, b in pairs)
    for sheet in [element(x) for x in recipe['sheets']]:
        row = draft['sheets'].get(sheet.UniqueId)
        if row and row.get('include') and row['number'] != sheet.SheetNumber and sheet.SheetNumber not in explicit:
            pairs.append((sheet.SheetNumber, row['number']))
            explicit.add(sheet.SheetNumber)
    for ident in recipe['stones']:
        if draft['mapping'].get(ident):
            old, new = mark(element(ident)), mark(element(draft['mapping'][ident]))
            if old and new and old != new and old not in explicit:
                pairs.append((old, new))
                explicit.add(old)
    return pairs


def ensure_proposals(recipe, draft):
    sheets, views = recipe_content(recipe)
    pairs = parse_replacements(draft.get('replacements', ''))
    occupied_numbers, occupied_names = occupied_numbers_and_names()
    for i, sheet in enumerate(sheets):
        if draft.get('prefix'):
            suffix = sheet.SheetNumber.rsplit('.', 1)[-1] if '.' in sheet.SheetNumber else str(i)
            number = draft['prefix'].rstrip('.') + '.' + suffix
        else:
            number = replace_text(sheet.SheetNumber, pairs)
            number = free_name(number, occupied_numbers)
        row = merge_proposal(draft['sheets'], sheet.UniqueId,
                             {'number': number, 'name': clean_name(replace_text(sheet.Name, pairs))})
        occupied_numbers.append(row['number'])
    pairs = text_pairs(recipe, draft)
    for view in views:
        if view.ViewType == ViewType.Legend:
            continue
        proposed = clean_name(draft.get('key', '') + ' - ' + replace_text(title(view), pairs))
        row = merge_proposal(draft['views'], view.UniqueId, {'name': free_name(proposed, occupied_names)})
        occupied_names.append(row['name'])
        if view.UniqueId == recipe['main'] or isinstance(view, ViewSchedule):
            row['include'] = True
    return sheets, views


def active_content(recipe, draft):
    sheets, views = recipe_content(recipe)
    sheets = [s for s in sheets if draft['sheets'].get(s.UniqueId, {}).get('include')]
    placed = set(v.UniqueId for s in sheets for p, v in placements(s))
    views = [v for v in views if v.UniqueId in placed and
             (v.ViewType == ViewType.Legend or draft['views'].get(v.UniqueId, {}).get('include'))]
    return sheets, views


def naming_errors(recipe, draft):
    sheets, views = active_content(recipe, draft)
    errors = {}
    numbers, names = occupied_numbers_and_names()
    for sheet in sheets:
        row = draft['sheets'][sheet.UniqueId]
        error = name_error(row['number'], numbers) or name_error(row['name'])
        if error:
            errors['sheet:' + sheet.UniqueId] = error
        numbers.append(row['number'])
    for view in views:
        if view.ViewType == ViewType.Legend:
            continue
        row = draft['views'][view.UniqueId]
        error = name_error(row['name'], names)
        if error:
            errors['view:' + view.UniqueId] = error
        names.append(row['name'])
    if not sheets:
        errors['all'] = u'Залиште хоча б один лист.'
    elif recipe['main'] not in set(v.UniqueId for v in views):
        errors['all'] = u'Залиште лист із головним планом еталона.'
    elif not any(isinstance(v, ViewSchedule) for v in views):
        errors['all'] = u'Залиште лист зі Stone Schedule.'
    return errors


from System.Windows.Input import Key, Keyboard
from System.Windows.Media import BrushConverter


def ui_brush(value):
    return BrushConverter().ConvertFromString(value)


class SearchPicker(object):
    """Visible search + results. Typed text is never accepted as an element identity."""
    def __init__(self, choices, selected=None, query='', height=200, caption=u'Пошук плану'):
        self.value, self.choices, self.entries = selected, choices, []
        self.max_height = height
        self.changing = False
        valid = dict((value, label) for label, value in choices)
        if self.value not in valid:
            self.value = None
        self.root = DockPanel()
        top = StackPanel()
        search_host, self.search, self.clear = ui_search(caption)
        self.search.Text = query or ''
        self.search.ToolTip = u'Шукайте за будь-якою частиною назви. Кілька слів — точніший результат.'
        top.Children.Add(search_host)
        self.count = ui_text('')
        self.count.FontSize, self.count.Foreground = 12, ui_brush('#8E8E93')
        self.count.Margin = Thickness(2, 8, 0, 8)
        top.Children.Add(self.count)
        DockPanel.SetDock(top, Dock.Top)
        self.root.Children.Add(top)
        bottom = StackPanel()
        self.selected_chip = Border()
        self.selected_chip.CornerRadius = CornerRadius(8)
        self.selected_chip.Padding = Thickness(10, 7, 10, 7)
        self.selected_chip.Margin = Thickness(0, 8, 0, 0)
        self.selected_text = ui_text('')
        self.selected_text.FontSize = 12
        self.selected_chip.Child = self.selected_text
        bottom.Children.Add(self.selected_chip)
        DockPanel.SetDock(bottom, Dock.Bottom)
        self.root.Children.Add(bottom)
        self.box = ListBox()
        self.box.Height = height
        self.box.SelectionMode = SelectionMode.Single
        AutomationProperties.SetName(self.box, u'Результати пошуку планів')
        row_style = ui_style('picker_row', PICKER_ROW_XAML)
        if row_style is not None:
            self.box.ItemContainerStyle = row_style
        for text, value in choices:
            row = ListBoxItem()
            row.Tag = value
            label = ui_text(text)
            label.TextWrapping = TextWrapping.NoWrap
            label.TextTrimming = TextTrimming.CharacterEllipsis
            row.Content = label
            row.ToolTip = text
            AutomationProperties.SetName(row, text)
            self.box.Items.Add(row)
            self.entries.append((row, text, value))
        self.list_card = ui_card(self.box, padding=4, gap=0)
        self.root.Children.Add(self.list_card)
        self.box.SelectionChanged += self.selected
        self.search.TextChanged += self.filter_rows
        self.search.PreviewKeyDown += self.search_key
        self.box.PreviewKeyDown += self.list_key
        self.filter_rows()

    def visible_rows(self):
        return [row for row, text, value in self.entries if row.Visibility == Visibility.Visible]

    def filter_rows(self, sender=None, args=None):
        tokens = self.search.Text.lower().split()
        self.changing = True
        try:
            self.box.SelectedIndex = -1
            for row, text, value in self.entries:
                row.Visibility = Visibility.Visible if all(token in text.lower() for token in tokens) else Visibility.Collapsed
            for row, text, value in self.entries:
                if value == self.value and row.Visibility == Visibility.Visible:
                    self.box.SelectedItem = row
                    break
        finally:
            self.changing = False
        found = len(self.visible_rows())
        self.box.Height = min(self.max_height, max(44, found * 38 + 4))
        self.count.Text = (u'Знайдено {} із {}'.format(found, len(self.entries)) if found else
                           u'Нічого не знайдено. Змініть запит або очистіть пошук.')
        self.update_selected()

    def update_selected(self):
        match = next(((row, text) for row, text, value in self.entries if value == self.value), None)
        if match:
            self.selected_text.Text = u'Обрано: ' + match[1]
            if match[0].Visibility != Visibility.Visible:
                self.selected_text.Text += u' (поза результатами пошуку)'
            self.selected_chip.Background = ui_brush('#EAF3FF')
            self.selected_text.Foreground = ui_brush('#0A62D6')
        else:
            self.selected_text.Text = u'План ще не обрано — виберіть рядок зі списку.'
            self.selected_chip.Background = ui_brush('#F2F2F7')
            self.selected_text.Foreground = ui_brush('#8E8E93')

    def selected(self, sender, args):
        if not self.changing and self.box.SelectedItem is not None:
            self.value = self.box.SelectedItem.Tag
            self.update_selected()

    def clear_search(self, sender=None, args=None):
        self.search.Text = ''
        self.search.Focus()

    def search_key(self, sender, args):
        if args.Key == Key.Escape and self.search.Text:
            self.clear_search()
            args.Handled = True
        elif args.Key in (Key.Down, Key.Enter, Key.Return):
            rows = self.visible_rows()
            if rows:
                row = self.box.SelectedItem if self.box.SelectedItem in rows else rows[0]
                self.box.SelectedItem = row
                self.box.ScrollIntoView(row)
                row.Focus()
            # Enter in the search selects a result, never advances the wizard.
            args.Handled = True

    def list_key(self, sender, args):
        if args.Key in (Key.Enter, Key.Return):
            args.Handled = True
        elif args.Key == Key.Escape and self.search.Text:
            self.clear_search()
            args.Handled = True
        elif args.Key in (Key.Up, Key.Down):
            rows = self.visible_rows()
            if rows:
                index = rows.index(self.box.SelectedItem) if self.box.SelectedItem in rows else (-1 if args.Key == Key.Down else len(rows))
                index = max(0, min(len(rows)-1, index + (1 if args.Key == Key.Down else -1)))
                self.box.SelectedItem = rows[index]
                self.box.ScrollIntoView(rows[index])
                rows[index].Focus()
            args.Handled = True


# -*- coding: utf-8 -*-
# ---- LAYOUT CORE (pure python, no Revit API; units: mm) ----
import re as _re
import math as _math

LAYOUT_KINDS = {'W': u'Стіна', 'B': u'Плінтус', 'T': u'Лиштва', 'TH': u'Поріг', 'N': u'Ніша', 'F': u'Підлога'}


def layout_kind(code):
    found = _re.match(r'^(TH|T|B|W|N|F)', (code or '').upper().replace(' ', ''))
    return found.group(1) if found else ''


def _hull(points):
    pts = sorted(set((round(x, 3), round(y, 3)) for x, y in points))
    if len(pts) < 3:
        return pts
    def cross(o, a, b):
        return (a[0]-o[0])*(b[1]-o[1]) - (a[1]-o[1])*(b[0]-o[0])
    lower, upper = [], []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def footprint_rect(points):
    """Minimum-area oriented rectangle of plan points -> centre, long axis, length, thickness."""
    hull = _hull(points)
    if len(hull) < 2:
        return None
    best = None
    for i in range(len(hull)):
        a, b = hull[i], hull[(i+1) % len(hull)]
        ang = _math.atan2(b[1]-a[1], b[0]-a[0])
        ca, sa = _math.cos(-ang), _math.sin(-ang)
        rot = [(x*ca - y*sa, x*sa + y*ca) for x, y in hull]
        x0, x1 = min(p[0] for p in rot), max(p[0] for p in rot)
        y0, y1 = min(p[1] for p in rot), max(p[1] for p in rot)
        area = (x1-x0)*(y1-y0)
        if best is None or area < best[0] - 1e-9:
            best = (area, ang, x0, x1, y0, y1)
    _, ang, x0, x1, y0, y1 = best
    mx, my = (x0+x1)/2.0, (y0+y1)/2.0
    ca, sa = _math.cos(ang), _math.sin(ang)
    centre = (mx*ca - my*sa, mx*sa + my*ca)
    length, thick = x1-x0, y1-y0
    if thick > length:
        length, thick = thick, length
        ang += _math.pi/2.0
    return {'c': centre, 'u': (_math.cos(ang), _math.sin(ang)), 'L': length, 'T': thick}


def _dot(a, b):
    return a[0]*b[0] + a[1]*b[1]


def _seg_distance(p0, p1, q0, q1):
    def point_seg(p, a, b):
        dx, dy = b[0]-a[0], b[1]-a[1]
        den = dx*dx + dy*dy
        t = 0.0 if den < 1e-9 else max(0.0, min(1.0, ((p[0]-a[0])*dx + (p[1]-a[1])*dy)/den))
        return _math.hypot(p[0]-a[0]-t*dx, p[1]-a[1]-t*dy)
    return min(point_seg(p0, q0, q1), point_seg(p1, q0, q1), point_seg(q0, p0, p1), point_seg(q1, p0, p1))


# Tolerances (mm). 1 inch = 25.4.
JOIN_GAP = 25.4        # along a wall: stones closer than 1 in are one wall, a bigger gap starts another wall
PLANE_FLUSH = 25.4     # across a wall: a face flush within 1 in = same plane
PLANE_TOUCH = 12.7     # across a wall: a thinner stone inside the wall thickness, or within 0.5 in of it = same plane
BRIDGE_KINDS = ('T', 'TH')  # stones that hold a wall together over an opening: the head stone above a door (TH) / lining stone (T)
HEAD_FROM = 0.5        # a TH stone is a head (bridges the wall) only when it starts in the upper half of the wall height; a floor threshold does not
BASE_ATTACH = 200.0     # a base-only group joins a parallel wall when it stands within this (mm) of the wall plane
TRIM_SAME = 0.6        # trim/threshold stones share one callout only when their footprints coincide (overlap / union)
LAYOUT_NOTES = []      # diagnostics of the last layout (printed by the preview)


def _note(text):
    if len(LAYOUT_NOTES) < 40:
        LAYOUT_NOTES.append(text)


def _same_plane(lo, hi, g, flush, touch):
    """Offset interval [lo, hi] of a stone against the interval of the wall plane."""
    if abs(lo - g['lo']) <= flush or abs(hi - g['hi']) <= flush:
        return True
    return max(lo - g['hi'], g['lo'] - hi, 0.0) <= touch


def build_sides(items, gap=JOIN_GAP, ang_tol=4.0, off_tol=PLANE_FLUSH, touch_tol=PLANE_TOUCH):
    """items: dicts id, code, c, u, L, T (plan footprint). Wall (W) and base (B) pieces follow each other in one
    plane = one side = one elevation.
    Across the wall: two pieces are in one plane when one face is flush within `off_tol` (1 in), or when a thinner
    stone lies inside the wall thickness / within `touch_tol` (0.5 in) of it. A piece set back further is another wall.
    Along the wall: stones closer than `gap` (1 in) are one wall; a bigger gap (a passage, a reveal) starts another
    wall, unless a stone of the same plane (W/B, or a T lining stone) bridges it: the head stone over a threshold
    keeps the wall in one piece."""
    walls = [i for i in items if layout_kind(i['code']) in ('W', 'B') and i['L'] > 2*i['T']]
    bridges = [i for i in items if layout_kind(i['code']) in BRIDGE_KINDS and i['L'] >= i['T']]
    def _is_head(b, g):
        """A TH stone bridges the wall only when it sits high (over the opening), not on the floor."""
        if layout_kind(b['code']) != 'TH':
            return True
        zs = [(i['zmin'], i['zmax']) for i in g['items'] if 'zmin' in i]
        if 'zmin' not in b or not zs:
            return True
        z0, z1 = min(z[0] for z in zs), max(z[1] for z in zs)
        return b['zmin'] >= z0 + HEAD_FROM*(z1 - z0) - 1.0
    groups = []
    for it in sorted(walls, key=lambda i: -i['L']):
        ang = _math.degrees(_math.atan2(it['u'][1], it['u'][0])) % 180.0
        placed = False
        for g in groups:
            d = abs(ang - g['ang']); d = min(d, 180.0 - d)
            if d > ang_tol:
                continue
            nrm = (-g['u'][1], g['u'][0])
            o = _dot(it['c'], nrm)
            lo, hi = o - it['T']/2.0, o + it['T']/2.0
            if _same_plane(lo, hi, g, off_tol, touch_tol):
                g['items'].append(it); placed = True; break
            off_gap = max(lo - g['hi'], g['lo'] - hi, 0.0)
            if off_gap <= 3.0*off_tol:
                _note(u'{}: зміщення від площини {} на {:.0f} мм (допуск {:.0f}) — окрема стіна'.format(it['code'], g['items'][0]['code'], off_gap, off_tol))
        if not placed:
            u = it['u']
            o = _dot(it['c'], (-u[1], u[0]))
            groups.append({'ang': ang, 'u': u, 'lo': o - it['T']/2.0, 'hi': o + it['T']/2.0, 'items': [it]})
    sides = []
    for g in groups:
        u = g['u']; nrm = (-u[1], u[0])
        spans = [(_dot(i['c'], u) - i['L']/2.0, _dot(i['c'], u) + i['L']/2.0, i, True) for i in g['items']]
        # a lining stone that lies in the same plane (the stone above a threshold) holds the wall together
        for b in bridges:
            d = abs(_math.degrees(_math.atan2(b['u'][1], b['u'][0])) % 180.0 - g['ang']); d = min(d, 180.0 - d)
            if d > ang_tol or not _is_head(b, g):
                continue
            o = _dot(b['c'], nrm)
            if _same_plane(o - b['T']/2.0, o + b['T']/2.0, g, off_tol, touch_tol):
                spans.append((_dot(b['c'], u) - b['L']/2.0, _dot(b['c'], u) + b['L']/2.0, b, False))
        spans.sort(key=lambda s: s[0])
        run = [spans[0]]
        runs = []
        for s in spans[1:]:
            prev = max(run, key=lambda r: r[1])
            gap_here = s[0] - prev[1]
            if gap_here > gap:
                if gap_here <= 1000.0:
                    _note(u'Розрив {:.0f} мм між {} і {} — окремі стіни (допуск {:.0f} мм)'.format(gap_here, prev[2]['code'], s[2]['code'], gap))
                runs.append(run); run = [s]
            else:
                run.append(s)
        runs.append(run)
        for r in runs:
            real = [s for s in r if s[3]]
            if not real:
                continue
            used = [s[2]['code'] for s in r if not s[3]]
            if used and len(real) > 1:
                _note(u'Камінь {} у площині стіни тримає її цілою'.format(u', '.join(used)))
            a0, a1 = min(s[0] for s in real), max(s[1] for s in real)
            members = [s[2] for s in real]
            thin = min(m['T'] for m in members)
            line = [m for m in members if m['T'] <= thin + 1.0]
            off = sum(_dot(m['c'], nrm) for m in line)/len(line)
            p0 = (u[0]*a0 + nrm[0]*off, u[1]*a0 + nrm[1]*off)
            p1 = (u[0]*a1 + nrm[0]*off, u[1]*a1 + nrm[1]*off)
            sides.append({'u': u, 'n': nrm, 'p0': p0, 'p1': p1, 'length': a1-a0,
                          'c': ((p0[0]+p1[0])/2.0, (p0[1]+p1[1])/2.0),
                          'ids': [m['id'] for m in members],
                          'spans': [(x[0], x[1], x[2]['id']) for x in real],
                          'bridged': bool(used),
                          'has_wall': any(layout_kind(m['code']) == 'W' for m in members)})
    walled = [x for x in sides if x['has_wall']]
    # a base that stands proud of the wall plane forms a group of its own (no wall in it): attach it to the parallel
    # wall it runs along instead of dropping it, otherwise that wall gets no base view
    for o in [x for x in sides if not x['has_wall']]:
        best = None
        o0, o1 = sorted((_dot(o['p0'], o['u']), _dot(o['p1'], o['u'])))
        for h in walled:
            if abs(_dot(h['u'], o['u'])) < 0.995:
                continue
            off = abs(_dot((o['c'][0] - h['c'][0], o['c'][1] - h['c'][1]), h['n']))
            h0, h1 = sorted((_dot(h['p0'], h['u']), _dot(h['p1'], h['u'])))
            overlap = min(o1, h1) - max(o0, h0)
            if off <= BASE_ATTACH and overlap > 0 and (best is None or off < best[0]):
                best = (off, h)
        if best:
            best[1]['ids'] = best[1]['ids'] + o['ids']
            _note(u'Плінтус {} приєднано до стіни (відступ {:.0f} мм від її площини)'.format(
                u', '.join(i for i in [m['code'] for m in items if m['id'] in o['ids']]), best[0]))
        else:
            # a base-only piece with no parallel wall beside it (the end face of a pier) is a face of its own, not nothing
            walled.append(o)
            _note(u'Плінтус {} без стіни поруч (відступ більший за {:.0f} мм) — окрема сторона'.format(
                u', '.join(m['code'] for m in items if m['id'] in o['ids']), BASE_ATTACH))
    return merge_returns(walled)


def _is_cap(s, hosts, reach):
    """A short piece whose two ends both stand on two different long faces that are perpendicular to it is the end
    face of a pier / projection (the face between D and E), not a jamb return of an opening: a jamb return touches
    its wall at one end only."""
    touch = [None, None]
    for k, e in enumerate((s['p0'], s['p1'])):
        best = None
        for h in hosts:
            if h is s or abs(_dot(h['u'], s['u'])) > 0.2:
                continue
            d = _pt_seg(e, h['p0'], h['p1'])
            if d <= reach and (best is None or d < best[0]):
                best = (d, h)     # the NEAREST face, not the first one in reach (a narrow pier has both within reach)
        touch[k] = best[1] if best else None
    return touch[0] is not None and touch[1] is not None and touch[0] is not touch[1]


def merge_returns(sides, short=200.0, reach=200.0):
    """Short perpendicular pieces (jamb returns of a window/door, < 200 mm) belong to the wall they stand in:
    they join that wall's elevation instead of getting their own callout.
    Corner walls 200-300 mm get their own callout (reduced from 300 mm threshold)."""
    hosts = [s for s in sides if s['length'] > short]
    keep = []
    for s in sides:
        if s['length'] <= short and hosts and _is_cap(s, hosts, reach):
            _note(u'Торець {:.0f} мм між двома паралельними гранями (кінець виступу/пілона) — окрема сторона, не відгалуження'.format(s['length']))
            keep.append(s)
            continue
        if s['length'] <= short and hosts:
            best = None
            for h in hosts:
                if abs(_dot(h['u'], s['u'])) > 0.98:
                    continue
                d = _pt_seg(s['c'], h['p0'], h['p1'])
                if d <= reach and (best is None or d < best[0]):
                    best = (d, h)
            if best:
                best[1]['ids'] = best[1]['ids'] + s['ids']
                best[1]['returns'] = best[1].get('returns', 0) + 1
                continue
        keep.append(s)
    return keep


PARTITION_MIN = 600.0     # a pair of perpendicular back-to-back faces at least this long is a partition (mm)
PARTITION_REACH = 250.0   # the partition's end stands within this of the wall plane (mm)
PARTITION_SPAN = 450.0    # the two faces of a partition are at most this far apart (mm)


def _partition_cuts(s, sides):
    """Positions along s['u'] (mm) where a partition meets side s from its inside: two long perpendicular faces that
    stand back to back and end on the wall plane away from the wall's ends."""
    u, n, c = s['u'], s['n'], s['c']
    base = _dot(c, u)
    a0, a1 = base - s['length']/2.0, base + s['length']/2.0
    cands = []
    for p in sides:
        if p is s or abs(_dot(p['u'], u)) > 0.1 or p['length'] < PARTITION_MIN:
            continue
        offs = sorted([(_dot((q[0]-c[0], q[1]-c[1]), n), q) for q in (p['p0'], p['p1'])], key=lambda t: abs(t[0]))
        near, far = offs[0], offs[1]
        if abs(near[0]) > PARTITION_REACH or far[0] < PARTITION_MIN - PARTITION_REACH:
            continue
        pos = _dot(near[1], u)
        if not (a0 + 50.0 < pos < a1 - 50.0):
            continue
        cands.append((pos, p, min(near[0], far[0]), max(near[0], far[0])))
    cuts = []
    for i in range(len(cands)):
        for j in range(i+1, len(cands)):
            (pi, p, lo1, hi1), (pj, q, lo2, hi2) = cands[i], cands[j]
            if abs(_dot(p['u'], q['u'])) < 0.98 or not (5.0 < abs(pi - pj) <= PARTITION_SPAN):
                continue
            if min(hi1, hi2) - max(lo1, lo2) < 300.0:
                continue
            mid = (pi + pj)/2.0
            if all(abs(mid - x) > 100.0 for x in cuts):
                cuts.append(mid)
    return sorted(cuts)


def split_sides_at_partitions(sides, items):
    """Two rooms that share one flush wall plane (a partition ends on it) have two walls there, even when a lining or
    threshold stone runs across the partition and holds the stones together: cut the side where the partition stands."""
    by_id = dict((i['id'], i) for i in items)
    out = []
    for s in sides:
        spans = s.get('spans') or []
        cuts = _partition_cuts(s, sides) if len(spans) >= 2 else []
        if not cuts:
            out.append(s)
            continue
        for x in list(cuts):
            if any(x0 < x - 20.0 and x1 > x + 20.0 for x0, x1, _ in spans):
                cuts.remove(x)
                _note(u'Стіна {:.0f} мм: перегородка, але один камінь іде крізь неї — не розділено'.format(s['length']))
        if not cuts:
            out.append(s)
            continue
        u = s['u']
        buckets = {}
        for a0, a1, mid in sorted(spans, key=lambda x: x[0]):
            buckets.setdefault(sum(1 for x in cuts if x < (a0 + a1)/2.0), []).append((a0, a1, mid))
        groups = [buckets[k] for k in sorted(buckets)]
        if len(groups) < 2:
            out.append(s)
            continue
        span_ids = set(m[2] for g in groups for m in g)
        pieces = []
        base0 = _dot(s['p0'], u)
        for g in groups:
            piece = dict(s)
            piece['ids'] = [m[2] for m in g]
            piece['spans'] = list(g)
            piece['returns'] = 0
            piece['bridged'] = False
            a0, a1 = min(m[0] for m in g), max(m[1] for m in g)
            piece['p0'] = (s['p0'][0] + u[0]*(a0 - base0), s['p0'][1] + u[1]*(a0 - base0))
            piece['p1'] = (s['p0'][0] + u[0]*(a1 - base0), s['p0'][1] + u[1]*(a1 - base0))
            piece['length'] = a1 - a0
            piece['c'] = ((piece['p0'][0] + piece['p1'][0])/2.0, (piece['p0'][1] + piece['p1'][1])/2.0)
            piece['has_wall'] = any(layout_kind(by_id[i]['code']) == 'W' for i in piece['ids'] if i in by_id)
            pieces.append([a0, a1, piece])
        pieces[0][2]['returns'] = s.get('returns', 0)
        for extra in [i for i in s['ids'] if i not in span_ids]:
            it = by_id.get(extra)
            if it is None:
                pieces[0][2]['ids'].append(extra)
                continue
            pos = _dot(it['c'], u)
            best = min(pieces, key=lambda q: 0.0 if q[0] <= pos <= q[1] else min(abs(pos - q[0]), abs(pos - q[1])))
            best[2]['ids'].append(extra)
        if not all(q[2]['has_wall'] for q in pieces):
            out.append(s)
            continue
        _note(u'Стіну {:.0f} мм розділено на {} перегородкою (по обидва боки — різні стіни)'.format(s['length'], len(pieces)))
        out.extend(q[2] for q in pieces)
    return out


def zones_of(sides, link=250.0):
    """Sides that meet at a corner (end to end, not parallel) belong to one room."""
    parent = list(range(len(sides)))
    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]; i = parent[i]
        return i
    def near(a, b):
        return _math.hypot(a[0]-b[0], a[1]-b[1]) <= link
    for i in range(len(sides)):
        for j in range(i+1, len(sides)):
            if abs(_dot(sides[i]['u'], sides[j]['u'])) > 0.98:
                continue
            if any(near(p, q) for p in (sides[i]['p0'], sides[i]['p1']) for q in (sides[j]['p0'], sides[j]['p1'])):
                parent[find(i)] = find(j)
    comps = {}
    for i in range(len(sides)):
        comps.setdefault(find(i), []).append(i)
    return sorted(comps.values(), key=lambda idx: -sum(sides[i]['length'] for i in idx))


def _inside_votes(p, segs):
    votes = 0
    for deg in (7.0, 97.0, 187.0, 277.0):
        d = (_math.cos(_math.radians(deg)), _math.sin(_math.radians(deg)))
        hits = 0
        for a, b in segs:
            ex, ey = b[0]-a[0], b[1]-a[1]
            den = d[0]*ey - d[1]*ex
            if abs(den) < 1e-9:
                continue
            t = ((a[0]-p[0])*ey - (a[1]-p[1])*ex)/den
            u = ((a[0]-p[0])*d[1] - (a[1]-p[1])*d[0])/den
            if t > 0 and 0.0 <= u <= 1.0:
                hits += 1
        votes += hits % 2
    return True if votes >= 3 else (False if votes <= 1 else None)


def orient_sides(sides, zones, inside=None):
    """Point every side's normal into its room. `inside(x, y)` (optional, e.g. Revit rooms) is tried first,
    then the room outline built from the zone's own sides, then the zone centroid."""
    for idx in zones:
        segs = [(sides[i]['p0'], sides[i]['p1']) for i in idx]
        gx = sum(sides[i]['c'][0] for i in idx)/len(idx); gy = sum(sides[i]['c'][1] for i in idx)/len(idx)
        for i in idx:
            s = sides[i]; n, c = s['n'], s['c']
            probe = 350.0
            pa = (c[0]+n[0]*probe, c[1]+n[1]*probe); pb = (c[0]-n[0]*probe, c[1]-n[1]*probe)
            res = None
            if inside:
                a, b = inside(pa[0], pa[1]), inside(pb[0], pb[1])
                if a is True and b is not True: res = False
                elif b is True and a is not True: res = True
            if res is None and len(idx) >= 3:
                a, b = _inside_votes(pa, segs), _inside_votes(pb, segs)
                if a is True and b is not True: res = False
                elif b is True and a is not True: res = True
            if res is None:
                res = _dot(n, (gx-c[0], gy-c[1])) < 0
            if res:
                s['n'] = (-n[0], -n[1])
            s['flipped_auto'] = bool(res)
    return sides


BACK_TO_BACK = 450.0   # parallel sides closer than this (a wall thickness, a passage) look away from each other


def face_apart(sides, gap=BACK_TO_BACK):
    """A side whose inward normal runs straight into another parallel side closer than `gap` (450 mm) is looking into
    the thickness of a wall or into a passage, not into a room: it is turned to look the other way."""
    flips = []
    for i, s in enumerate(sides):
        u, n = s['u'], s['n']
        a0, a1 = sorted((_dot(s['p0'], u), _dot(s['p1'], u)))
        for j, o in enumerate(sides):
            if i == j or abs(_dot(o['u'], u)) < 0.98:
                continue
            d = _dot((o['c'][0]-s['c'][0], o['c'][1]-s['c'][1]), n)
            if not (0.0 < d <= gap):
                continue
            b0, b1 = sorted((_dot(o['p0'], u), _dot(o['p1'], u)))
            if min(a1, b1) - max(a0, b0) < 100.0:
                continue
            flips.append(i)
            _note(u'Сторона {:.0f} мм дивилась у стінку/прохід ({:.0f} мм) — розвернута'.format(s['length'], d))
            break
    for i in flips:
        s = sides[i]
        s['n'] = (-s['n'][0], -s['n'][1])
        s['flipped_auto'] = not s.get('flipped_auto', False)
    return sides


def split_sides_by_room(sides, items, room_of, probes=(50.0, 150.0, 350.0)):
    """A wall that build_sides kept in one piece only because a lining/threshold stone bridges a passage, while the
    stones on either side of that passage look into different Revit rooms, is two walls of two rooms: split it there.
    Rooms are probed on the inside of the side (its normal already points into the room)."""
    by_id = dict((i['id'], i) for i in items)
    out = []
    for s in sides:
        spans = s.get('spans') or []
        if not s.get('bridged') or len(spans) < 2:
            out.append(s)
            continue
        u, n = s['u'], s['n']
        base = _dot(s['c'], u)
        members = []
        for a0, a1, mid in sorted(spans, key=lambda x: x[0]):
            pos = (a0 + a1)/2.0
            px, py = s['c'][0] + u[0]*(pos - base), s['c'][1] + u[1]*(pos - base)
            key = None
            for d in probes:
                try:
                    key = room_of(px + n[0]*d, py + n[1]*d)
                except Exception:
                    key = None
                if key is not None:
                    break
            members.append((a0, a1, mid, key))
        groups, current, cur_key = [], [], None
        for m in members:
            if m[3] is not None and cur_key is not None and m[3] != cur_key and current:
                groups.append(current)
                current = []
            if m[3] is not None:
                cur_key = m[3]
            current.append(m)
        groups.append(current)
        if len(groups) < 2:
            out.append(s)
            continue
        span_ids = set(m[2] for m in members)
        pieces = []
        for g in groups:
            piece = dict(s)
            piece['ids'] = [m[2] for m in g]
            piece['spans'] = [(m[0], m[1], m[2]) for m in g]
            piece['returns'] = 0
            pieces.append([min(m[0] for m in g), max(m[1] for m in g), piece])
        pieces[0][2]['returns'] = s.get('returns', 0)
        for extra in [i for i in s['ids'] if i not in span_ids]:     # jamb returns / attached bases follow the nearest part
            it = by_id.get(extra)
            if it is None:
                pieces[0][2]['ids'].append(extra)
                continue
            pos = _dot(it['c'], u)
            best = min(pieces, key=lambda p: 0.0 if p[0] <= pos <= p[1] else min(abs(pos - p[0]), abs(pos - p[1])))
            best[2]['ids'].append(extra)
        base0 = _dot(s['p0'], u)
        ok = True
        for a0, a1, piece in pieces:
            piece['p0'] = (s['p0'][0] + u[0]*(a0 - base0), s['p0'][1] + u[1]*(a0 - base0))
            piece['p1'] = (s['p0'][0] + u[0]*(a1 - base0), s['p0'][1] + u[1]*(a1 - base0))
            piece['length'] = a1 - a0
            piece['c'] = ((piece['p0'][0] + piece['p1'][0])/2.0, (piece['p0'][1] + piece['p1'][1])/2.0)
            piece['has_wall'] = any(layout_kind(by_id[i]['code']) == 'W' for i in piece['ids'] if i in by_id)
            ok = ok and piece['has_wall']
        if not ok:
            out.append(s)
            continue
        _note(u'Стіну {:.0f} мм розділено на {}: по різні боки проходу — різні приміщення Revit (її тримала разом лише лиштва/поріг)'.format(s['length'], len(pieces)))
        out.extend(p[2] for p in pieces)
    return out


_LETTERS = u'ABCDEFGHIJKLMNOPQRSTUVWXYZ'


def assign_letters(sides, zones, start_sides=None):
    """Zone by zone, clockwise from the left (or from a chosen start side), letters A, B, C…
    start_sides: optional dict {zone_index: side_index} — that side becomes 'A' of its zone."""
    n = 0
    start_sides = start_sides or {}
    for z, idx in enumerate(zones):
        pts = [sides[i]['c'] for i in idx]
        gx, gy = sum(p[0] for p in pts)/len(pts), sum(p[1] for p in pts)/len(pts)
        def key(i, gx=gx, gy=gy):
            c = sides[i]['c']
            th = _math.atan2(c[1]-gy, c[0]-gx)
            return (_math.pi - th) % (2*_math.pi)
        sorted_idx = sorted(idx, key=key)
        start = start_sides.get(z)
        if start is not None and start in sorted_idx:
            off = sorted_idx.index(start)
            sorted_idx = sorted_idx[off:] + sorted_idx[:off]
        for i in sorted_idx:
            sides[i]['zone'] = z
            sides[i]['letter'] = _LETTERS[n] if n < len(_LETTERS) else u'A{}'.format(n-len(_LETTERS)+1)
            n += 1
    return sides


def pack_sheets(sides, per_sheet=4, capacity=4300.0, margin=300.0, first=2):
    """Greedy: consecutive letters share a sheet until count/width is exhausted; a new zone starts a new sheet."""
    ordered = sorted(sides, key=lambda s: (s['zone'], _LETTERS.find(s['letter'][:1]), s['letter']))
    sheets, cur, width, zone = [], [], 0.0, None
    for s in ordered:
        w = max(s['length'], 250.0) + margin
        if cur and (len(cur) >= per_sheet or width + w > capacity or s['zone'] != zone):
            sheets.append(cur); cur, width = [], 0.0
        cur.append(s); width += w; zone = s['zone']
    if cur:
        sheets.append(cur)
    for k, group in enumerate(sheets):
        for s in group:
            s['sheet_index'] = first + k
    return sheets


def cluster_points(items, link=1300.0, diameter=None):
    """Single-link clusters; with `diameter`, two clusters merge only while all members stay within that distance."""
    clusters = [[it] for it in items]
    def dist(a, b):
        return _math.hypot(a['c'][0]-b['c'][0], a['c'][1]-b['c'][1])
    while True:
        best = None
        for x in range(len(clusters)):
            for y in range(x+1, len(clusters)):
                d = min(dist(a, b) for a in clusters[x] for b in clusters[y])
                if d > link:
                    continue
                if diameter is not None and max(dist(a, b) for a in clusters[x]+clusters[y] for b in clusters[x]+clusters[y]) > diameter:
                    continue
                if best is None or d < best[0]:
                    best = (d, x, y)
        if not best:
            return clusters
        _, x, y = best
        clusters[x] = clusters[x] + clusters[y]
        del clusters[y]


def _rect_poly(it):
    c, u, L, T = it['c'], it['u'], it['L'], it['T']
    return [(c[0] + u[0]*L/2*sx - u[1]*T/2*sy, c[1] + u[1]*L/2*sx + u[0]*T/2*sy)
            for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]


def _poly_area(poly):
    n = len(poly)
    return abs(sum(poly[k][0]*poly[(k+1) % n][1] - poly[(k+1) % n][0]*poly[k][1] for k in range(n)))/2.0


def _clip_convex(subject, clip):
    """Sutherland-Hodgman: the part of convex `subject` inside convex counter-clockwise `clip`."""
    out = list(subject)
    for k in range(len(clip)):
        a, b = clip[k], clip[(k+1) % len(clip)]
        inp, out = out, []
        if not inp:
            break
        def side(p):
            return (b[0]-a[0])*(p[1]-a[1]) - (b[1]-a[1])*(p[0]-a[0])
        def cross(p, q, sp, sq):
            f = sp/(sp - sq)
            return (p[0] + f*(q[0]-p[0]), p[1] + f*(q[1]-p[1]))
        prev = inp[-1]
        for cur in inp:
            sc, sp = side(cur), side(prev)
            if sc >= 0:
                if sp < 0:
                    out.append(cross(prev, cur, sp, sc))
                out.append(cur)
            elif sp >= 0:
                out.append(cross(prev, cur, sp, sc))
            prev = cur
    return out


def overlap_ratio(a, b):
    """Overlap / union of two plan footprints (0..1): 1 = the same spot. A stone that only touches a bigger one,
    or only sits inside it, scores low."""
    if _math.hypot(a['c'][0]-b['c'][0], a['c'][1]-b['c'][1]) > (a['L']+b['L'])/2.0 + (a['T']+b['T'])/2.0:
        return 0.0
    pa, pb = _rect_poly(a), _rect_poly(b)
    inter = _clip_convex(pa, pb)
    if len(inter) < 3:
        return 0.0
    ia = _poly_area(inter)
    union = _poly_area(pa) + _poly_area(pb) - ia
    return ia/union if union > 1e-6 else 0.0


def cluster_overlap(items, ratio=TRIM_SAME):
    """Stones stacked on one spot (the same footprint, one above another) are one group; stones that stand next to
    each other, even touching, are separate stones with their own callout and view."""
    parent = list(range(len(items)))
    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]; i = parent[i]
        return i
    for i in range(len(items)):
        for j in range(i+1, len(items)):
            if find(i) != find(j) and overlap_ratio(items[i], items[j]) >= ratio:
                parent[find(i)] = find(j)
    comps = {}
    for i in range(len(items)):
        comps.setdefault(find(i), []).append(items[i])
    return list(comps.values())


def other_groups(items):
    """Trim (T) and threshold (TH) stones: one callout per stone, or per stack of stones on one spot.
    Niches (N) and floor (F): one callout per cluster."""
    out = []
    def add(comp, label, kind):
        xs = [i['c'][0] for i in comp]; ys = [i['c'][1] for i in comp]
        out.append({'label': label, 'kind': kind, 'ids': [i['id'] for i in comp],
                    'c': (sum(xs)/len(xs), sum(ys)/len(ys)),
                    'codes': sorted(i['code'] for i in comp)})
    trims = [i for i in items if layout_kind(i['code']) in ('T', 'TH')]
    for comp in cluster_overlap(trims):
        kinds = set(layout_kind(i['code']) for i in comp)
        if kinds == set(['TH']):
            add(comp, LAYOUT_KINDS['TH'], 'TH')
        elif kinds == set(['T']):
            add(comp, LAYOUT_KINDS['T'], 'T')
        else:
            add(comp, u'Лиштва й поріг', 'T')
    for kinds, label, link, diameter in ((('N',), u'Ніша', 900.0, 1500.0), (('F',), u'Підлога', 1.0e9, None)):
        part = [i for i in items if layout_kind(i['code']) in kinds]
        for comp in cluster_points(part, link, diameter):
            add(comp, label, kinds[0])
    return out


def upright_angle(sides):
    """Rotation (radians) that makes the dominant wall direction horizontal/vertical: the longest sides
    set the direction, sides within 3 degrees of it (mod 90) refine it by length-weighted mean."""
    if not sides:
        return 0.0
    def ang(s):
        return _math.degrees(_math.atan2(s['u'][1], s['u'][0])) % 90.0
    base = ang(max(sides, key=lambda s: s['length']))
    num = den = 0.0
    for s in sides:
        d = (ang(s) - base + 45.0) % 90.0 - 45.0
        if abs(d) <= 3.0:
            num += s['length']*d; den += s['length']
    mean = base + (num/den if den else 0.0)
    a = -mean
    if a < -45.0:
        a += 90.0
    return _math.radians(a)


def place_callouts(positions, min_gap, steps=60):
    """positions: list of [x, y]; push overlapping bubbles apart."""
    pos = [list(p) for p in positions]
    for _ in range(steps):
        moved = False
        for i in range(len(pos)):
            for j in range(i+1, len(pos)):
                dx, dy = pos[j][0]-pos[i][0], pos[j][1]-pos[i][1]
                d = _math.hypot(dx, dy)
                if d < min_gap:
                    if d < 1e-6:
                        dx, dy, d = 1.0, 0.0, 1.0
                    push = (min_gap-d)/2.0 + 0.5
                    pos[i][0] -= dx/d*push; pos[i][1] -= dy/d*push
                    pos[j][0] += dx/d*push; pos[j][1] += dy/d*push
                    moved = True
        if not moved:
            break
    return pos


def _pt_seg(p, a, b):
    dx, dy = b[0]-a[0], b[1]-a[1]
    den = dx*dx + dy*dy
    t = 0.0 if den < 1e-9 else max(0.0, min(1.0, ((p[0]-a[0])*dx + (p[1]-a[1])*dy)/den))
    return _math.hypot(p[0]-a[0]-t*dx, p[1]-a[1]-t*dy)


def _in_poly(p, poly):
    inside = False
    for k in range(len(poly)):
        x1, y1 = poly[k]; x2, y2 = poly[(k+1) % len(poly)]
        if (y1 > p[1]) != (y2 > p[1]) and p[0] < (x2-x1)*(p[1]-y1)/(y2-y1) + x1:
            inside = not inside
    return inside


def circle_hits(c, r, poly):
    if _in_poly(c, poly):
        return True
    return any(_pt_seg(c, poly[k], poly[(k+1) % len(poly)]) < r for k in range(len(poly)))


def _ray_free(p, d, polys, limit=1.0e6):
    """Distance from p along unit direction d to the first polygon edge; 0 when p is already inside a polygon."""
    free = limit
    for poly in polys:
        if _in_poly(p, poly):
            return 0.0
        n = len(poly)
        for k in range(n):
            a, b = poly[k], poly[(k+1) % n]
            ex, ey = b[0]-a[0], b[1]-a[1]
            den = d[0]*ey - d[1]*ex
            if abs(den) < 1e-9:
                continue
            tt = ((a[0]-p[0])*ey - (a[1]-p[1])*ex)/den
            ss = ((a[0]-p[0])*d[1] - (a[1]-p[1])*d[0])/den
            if tt > 0.0 and 0.0 <= ss <= 1.0 and tt < free:
                free = tt
    return free


def place_inside(requests, obstacles, radius, gap=6.0, clearance=34.0, bounds=None):
    """Callouts stay opposite their own side, inside their own room. The ideal spot is right in front of the side
    (triangle at the wall); when it is taken, the nearest free spot is used: further into the room and/or lower/higher
    along the wall, but never beyond the ends of the side and never through another wall.
    requests: dicts anchor (x, y), inward (ix, iy) unit, span (px), optional region = [(p, q), ...] room outline in px,
    optional blockers = polygons (px) of other sides' walls that a callout must not cross
    obstacles: polygons (px). Returns centres in request order.
    When the room in front of the side is narrower than a bubble (a passage, a niche), the bubble sits in the middle of
    that space, still opposite its side."""
    boxes = []
    for poly in obstacles:
        xs = [p[0] for p in poly]; ys = [p[1] for p in poly]
        boxes.append((min(xs)-radius-4.0, min(ys)-radius-4.0, max(xs)+radius+4.0, max(ys)+radius+4.0, poly))
    step = radius*0.9
    candidates = []
    for dist_k in range(0, 18):
        for k in range(-18, 19):
            candidates.append((_math.hypot(dist_k*radius*0.5, k*radius*0.9), dist_k, k))
    candidates.sort()
    placed = []
    result = [None]*len(requests)
    for i in sorted(range(len(requests)), key=lambda n: requests[n]['span']):
        r = requests[i]
        ax, ay = r['anchor']; ix, iy = r['inward']; tx, ty = -iy, ix
        region = r.get('region')
        blockers = r.get('blockers') or []
        reach = r['span']/2.0
        free = {}
        for k in range(-18, 19):
            if abs(k*step) <= reach:
                free[k] = _ray_free((ax + tx*k*step, ay + ty*k*step), (ix, iy), blockers)
        found = None
        for strict in (True, False):
            for cost, dist_k, k in candidates:
                if k not in free:
                    continue
                d = radius + clearance + dist_k*radius*0.5
                if d >= free[k] - 2.0:
                    continue
                c = (ax + ix*d + tx*k*step, ay + iy*d + ty*k*step)
                if bounds and not (bounds[0]+radius <= c[0] <= bounds[2]-radius and bounds[1]+radius <= c[1] <= bounds[3]-radius):
                    continue
                if any(_math.hypot(c[0]-p[0], c[1]-p[1]) < 2*radius + gap for p in placed):
                    continue
                if strict and any(b[0] <= c[0] <= b[2] and b[1] <= c[1] <= b[3] and circle_hits(c, radius + 3.0, b[4]) for b in boxes):
                    continue
                if region and len(region) >= 3 and _inside_votes(c, region) is False:
                    continue
                found = c; break
            if found:
                break
        if not found:
            # narrow space in front of the side: the middle of the free strip, as close to the side's centre as possible
            for k in sorted(free, key=abs):
                if free[k] < 8.0:
                    continue
                d = min(radius + clearance, free[k]/2.0)
                c = (ax + ix*d + tx*k*step, ay + iy*d + ty*k*step)
                if any(_math.hypot(c[0]-p[0], c[1]-p[1]) < radius for p in placed):
                    continue
                found = c; break
        if not found:
            d = radius + clearance
            found = (ax + ix*d, ay + iy*d)
        placed.append(found)
        result[i] = found
    return result


ROOM_NAMES = {}        # room key -> label, filled by the Revit adapter (used in layout notes)


def split_zones_by_room(sides, zones, room_of, probe=350.0):
    """Сторони, що дивляться на різні кімнати Revit, отримують окремі зони і окремі листи.
    room_of(x, y) повертає ключ кімнати або None."""
    out = []
    for idx in zones:
        groups, order = {}, []
        for i in idx:
            s = sides[i]
            c, n = s['c'], s['n']
            # Try several probe distances so narrow rooms (< probe mm) are still detected
            key = None
            for probe_d in (50.0, 150.0, probe):
                try:
                    key = room_of(c[0] + n[0]*probe_d, c[1] + n[1]*probe_d)
                except Exception:
                    key = None
                if key is not None:
                    break
            s['room'] = key
            if key not in groups:
                groups[key] = []
                order.append(key)
            groups[key].append(i)
        named = [k for k in order if k is not None]
        if None in groups and named:
            big = max(named, key=lambda k: sum(sides[i]['length'] for i in groups[k]))
            groups[big] += groups.pop(None)
            order.remove(None)
        for key in order:
            out.append(groups[key])
    out.sort(key=lambda idx: -sum(sides[i]['length'] for i in idx))
    if len(out) > len(zones):
        for idx in out:
            key = sides[idx[0]].get('room')
            _note(u'Приміщення «{}»: {} сторін — окремі листи'.format(ROOM_NAMES.get(key, u'без Room') if key is not None else u'без Room', len(idx)))
    return out


def _report_unused(items, sides):
    """Say in the preview log why a stone is in no side: a stone that is not counted must never be silent."""
    used = set(i for s in sides for i in s['ids'])
    for it in items:
        if it['id'] in used:
            continue
        kind = layout_kind(it['code'])
        if kind in ('T', 'TH', 'N', 'F'):
            continue
        if not kind:
            _note(u'Камінь «{}» ({:.0f}×{:.0f} мм): код не розпізнано (потрібен W/B/T/TH/N/F) — не враховано'.format(it['code'] or u'без коду', it['L'], it['T']))
        elif it['L'] <= 2*it['T']:
            _note(u'Камінь {} ({:.0f}×{:.0f} мм): довжина не більша за 2 товщини — не враховано'.format(it['code'], it['L'], it['T']))
        else:
            _note(u'Камінь {} ({:.0f}×{:.0f} мм) не потрапив у жодну сторону — не враховано'.format(it['code'], it['L'], it['T']))


def build_layout(items, inside=None, per_sheet=4, capacity=4300.0, room_of=None, start_sides=None):
    del LAYOUT_NOTES[:]
    sides = build_sides(items)
    zones = zones_of(sides)
    orient_sides(sides, zones, inside)
    face_apart(sides)
    cut = split_sides_at_partitions(sides, items)
    if len(cut) != len(sides):
        sides = cut
        zones = zones_of(sides)
    if room_of is not None:
        try:
            split = split_sides_by_room(sides, items, room_of)
        except Exception:
            split = sides
        if len(split) != len(sides):
            sides = split
            zones = zones_of(sides)
        zones = split_zones_by_room(sides, zones, room_of)
    assign_letters(sides, zones, start_sides=start_sides)
    _report_unused(items, sides)
    sheets = pack_sheets(sides, per_sheet, capacity)
    return {'sides': sides, 'others': other_groups(items), 'sheets': sheets, 'angle': upright_angle(sides),
            'zones': [list(z) for z in zones]}
# ---- /LAYOUT CORE ----


# ---- LAYOUT PREVIEW (Revit adapter + WPF window) ----
from System.Windows.Shapes import Line as WLine, Polygon as WPolygon, Ellipse as WEllipse
from System.Windows import Point as WPoint
from System.Windows.Media import PointCollection, PixelFormats
from System.Windows.Media.Imaging import RenderTargetBitmap, PngBitmapEncoder, BitmapFrame

_MM = 304.8
_SHEET_COLORS = ['#007AFF', '#FF3B30', '#30B350', '#FF9500', '#7C3AED', '#0891B2', '#DB2777', '#65A30D', '#636366']

def stone_layout_code(stone):
    code = stone_code(stone)
    if layout_kind(code):
        return code
    key = (stone_key(stone) or '').split('-')[-1]
    return key


def stone_plan_points(stone):
    """Plan (XY, mm) vertices of the stone solid; bounding-box corners when the geometry is unavailable."""
    pts = []
    try:
        opt = Options()
        opt.ComputeReferences = False
        def walk(geometry):
            for obj in geometry:
                if isinstance(obj, GeometryInstance):
                    walk(obj.GetInstanceGeometry())
                elif isinstance(obj, Solid) and obj.Volume > 0:
                    for edge in obj.Edges:
                        curve = edge.AsCurve()
                        for k in (0, 1):
                            p = curve.GetEndPoint(k)
                            pts.append((p.X*_MM, p.Y*_MM))
        walk(stone.get_Geometry(opt))
    except Exception:
        pts = []
    if len(pts) < 3:
        pts = [(p.X*_MM, p.Y*_MM) for p in box_points(stone.get_BoundingBox(None))]
    return pts


def layout_items(stones):
    items, zs = [], []
    for stone in stones:
        rect = footprint_rect(stone_plan_points(stone))
        if not rect:
            continue
        rect.update({'id': stone.UniqueId, 'code': stone_layout_code(stone), 'label': stone_key(stone) or title(stone)})
        items.append(rect)
        try:
            box = stone.get_BoundingBox(None)
            zs.append((box.Min.Z + box.Max.Z)/2.0)
            rect['zmin'] = box.Min.Z*_MM
            rect['zmax'] = box.Max.Z*_MM
        except Exception:
            pass
    return items, (sum(zs)/len(zs) if zs else 0.0)


def revit_inside(z):
    def inside(x, y):
        try:
            return True if doc.GetRoomAtPoint(XYZ(x/_MM, y/_MM, z)) is not None else None
        except Exception:
            return None
    return inside


def sheet_name(prefix, index):
    return u'{}.{}'.format(prefix or u'XX', index)


def revit_room_of(z):
    """(x, y) in mm -> key of the Revit room at that point (None when there is none)."""
    def room_of(x, y):
        try:
            room = doc.GetRoomAtPoint(XYZ(x/_MM, y/_MM, z))
        except Exception:
            return None
        if room is None:
            return None
        key = id_value(room.Id)
        try:
            ROOM_NAMES[key] = u'{} {}'.format(room.Number, room.get_Parameter(BuiltInParameter.ROOM_NAME).AsString() or u'').strip()
        except Exception:
            ROOM_NAMES.setdefault(key, unicode(key))
        return key
    return room_of


def compute_layout(stones, prefix, per_sheet=4):
    items, z = layout_items(stones)
    lay = build_layout(items, revit_inside(z), per_sheet=per_sheet, room_of=revit_room_of(z))
    return items, lay


def layout_frame(items, angle, width, height, zoom=1.0, pan_x=0.0, pan_y=0.0, pad=90.0):
    """Plan -> canvas mapping of the layout preview. Returns (screen, vector, scale, unscreen) or None.
    `unscreen` is the exact inverse of `screen` (canvas px -> model mm), so a bubble put on the canvas has a model
    position that Revit markers can use."""
    ca, sa = _math.cos(angle), _math.sin(angle)
    def rot(p):
        return (p[0]*ca - p[1]*sa, p[0]*sa + p[1]*ca)
    pts = []
    for it in items:
        c, u, L, T = it['c'], it['u'], it['L'], it['T']
        for sx in (-1, 1):
            for sy in (-1, 1):
                pts.append(rot((c[0] + u[0]*L/2*sx - u[1]*T/2*sy, c[1] + u[1]*L/2*sx + u[0]*T/2*sy)))
    if not pts:
        return None
    x0, x1 = min(p[0] for p in pts), max(p[0] for p in pts)
    y0, y1 = min(p[1] for p in pts), max(p[1] for p in pts)
    width = max(width or 0.0, 400.0)
    height = max(height or 0.0, 300.0)
    base_scale = min((width - 2*pad)/max(x1-x0, 1.0), (height - 2*pad)/max(y1-y0, 1.0))
    scale = base_scale * zoom
    cx = width / 2.0 + pan_x
    cy = height / 2.0 + pan_y
    mid_x = (x0 + x1) / 2.0
    mid_y = (y0 + y1) / 2.0
    def screen(p):
        r = rot(p)
        return (cx + (r[0] - mid_x) * scale, cy + (mid_y - r[1]) * scale)
    def vector(v):
        r = (v[0]*ca - v[1]*sa, v[0]*sa + v[1]*ca)
        return (r[0], -r[1])
    def unscreen(q):
        rx = (q[0] - cx) / scale + mid_x
        ry = mid_y - (q[1] - cy) / scale
        return (rx*ca + ry*sa, -rx*sa + ry*ca)
    return screen, vector, scale, unscreen


def layout_stacks(items):
    """Stones with the same plan footprint (pieces of one column, wall + base) are one stack."""
    groups, order = {}, []
    for it in items:
        key = (round(it['c'][0]/3.0), round(it['c'][1]/3.0), round(it['L']/3.0), round(it['T']/3.0))
        if key not in groups:
            groups[key] = []
            order.append(key)
        groups[key].append(it)
    return [groups[k] for k in order]


def layout_stone_polygon(it, screen, grow=0.0):
    c, u, L, T = it['c'], it['u'], it['L'], it['T']
    L, T = max(L, grow), max(T, grow)
    return [screen((c[0] + u[0]*L/2*sx - u[1]*T/2*sy, c[1] + u[1]*L/2*sx + u[0]*T/2*sy))
            for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]


def layout_tag_anchor(group, by_id):
    """Centre of a trim/niche group, snapped onto its nearest stone when the mean falls in empty space."""
    members = [by_id[i] for i in group['ids'] if i in by_id]
    cx, cy = group['c']
    if not members:
        return group['c']
    near = min(members, key=lambda m: _math.hypot(m['c'][0]-cx, m['c'][1]-cy))
    if _math.hypot(near['c'][0]-cx, near['c'][1]-cy) > 600.0:
        return near['c']
    return group['c']


def layout_marker_points(items, sides, lay, width, height, radius=24.0):
    """Where the bubble (= the Elevation marker in Revit) of every side stands, in MODEL mm: {side index: (x, y)}.
    The bubbles are placed on the preview canvas at 100% zoom (place_inside) and mapped back to the plan, so the preview,
    the saved layout and the markers in Revit all use the same points."""
    frame = layout_frame(items, lay['angle'], width, height)
    if frame is None:
        return {}
    screen, vector, scale, unscreen = frame
    by_id = dict((i['id'], i) for i in items)
    polys = []
    for stack in layout_stacks(items):
        kinds = set(layout_kind(x['code']) for x in stack)
        small = bool(kinds & set(['T', 'TH', 'N']))
        polys.append(layout_stone_polygon(stack[0], screen, 5.0/scale if small else 0.0))
    wall_polys = [(it['id'], layout_stone_polygon(it, screen)) for it in items if layout_kind(it['code']) in ('W', 'B')]
    regions = {}
    for side in sides:
        regions.setdefault(side['zone'], []).append((screen(side['p0']), screen(side['p1'])))
    requests = []
    for i in sorted(range(len(sides)), key=lambda n: (sides[n]['zone'], sides[n]['letter'])):
        s = sides[i]
        a, b = screen(s['p0']), screen(s['p1'])
        nx, ny = vector(s['n'])
        own = set(s['ids'])
        requests.append({'anchor': screen(s['c']), 'inward': (nx, ny), 'span': _math.hypot(b[0]-a[0], b[1]-a[1]), 'side': i,
                         'region': regions.get(s['zone']),
                         'blockers': [poly for ident, poly in wall_polys if ident not in own]})
    for group in lay['others']:
        x, y = screen(layout_tag_anchor(group, by_id))
        polys.append([(x-34.0, y-9.0), (x+34.0, y-9.0), (x+34.0, y+9.0), (x-34.0, y+9.0)])
    centres = place_inside(requests, polys, radius)
    return dict((req['side'], unscreen(pos)) for req, pos in zip(requests, centres))


def layout_to_saved(lay, prefix, per_sheet):
    rows = []
    for s in lay['sides']:
        rows.append({'uids': list(s['ids']), 'letter': s['letter'], 'sheet': sheet_name(prefix, s['sheet_index']),
                     'flip': False, 'zone': s['zone']})
    return {'per_sheet': per_sheet, 'sides': rows}


def etalon_votes(draft):
    rid = draft.get('recipe_id')
    path = os.path.join(DATA, 'recipe_' + unicode(rid) + '.json')
    if not rid or not os.path.isfile(path):
        return {}
    recipe = read_json(path)
    mapping = draft.get('mapping') or {}
    sources = [element(u) for u in recipe['stones'] if mapping.get(u)]
    sheets = [element(u) for u in recipe['sheets']]
    walls = sorted([x for x in sheets if is_wall_sheet(x)], key=lambda x: _natural(x.SheetNumber))
    votes = {}
    for rank, sheet in enumerate(walls):
        for port, view in wall_slots(sheet):
            if not is_section_like(view):
                continue
            letter = _view_letter(view)
            if not letter:
                continue
            for st in visible_stones(view, sources):
                t = mapping.get(st.UniqueId)
                if t:
                    votes.setdefault(t, []).append((letter, rank))
    return votes


def apply_etalon_layout(sides, draft):
    votes = etalon_votes(draft)
    if not votes:
        return 0, len(sides), 0
    prefix = (draft.get('prefix') or u'').strip()
    top = 1 + max(r for v in votes.values() for l, r in v)
    cand = []
    for i, sd in enumerate(sides):
        tally = {}
        for uid in sd['ids']:
            for key in votes.get(uid, []):
                tally[key] = tally.get(key, 0) + 1
        if tally:
            best = max(tally.items(), key=lambda kv: kv[1])
            cand.append((best[1], i, best[0]))
    used, matched = set(), set()
    for count, i, key in sorted(cand, key=lambda c: -c[0]):
        letter, rank = key
        if letter in used:
            continue
        used.add(letter)
        matched.add(i)
        sides[i]['letter'] = letter
        sides[i]['sheet'] = sheet_name(prefix, 2 + rank)
        sides[i]['sheet_index'] = 2 + rank
    free = [l for l in _LETTERS if l not in used]
    rest = [i for i in range(len(sides)) if i not in matched]
    rest.sort(key=lambda i: (sides[i]['zone'], sides[i]['letter']))
    for k, i in enumerate(rest):
        sides[i]['letter'] = free[k] if k < len(free) else u'Z' + unicode(k)
        sides[i]['sheet'] = sheet_name(prefix, 2 + top + k // 4)
        sides[i]['sheet_index'] = 2 + top + k // 4
    return len(matched), len(sides), top


class LayoutPreview(object):
    """Plan preview with callouts. Everything here is editable before the build starts."""
    R = 24.0

    def __init__(self, stones, data, embedded=False):
        self.embedded = embedded
        self.data = data
        self.prefix = (data.get('prefix') or u'').strip()
        self.sig = sorted(s.UniqueId for s in stones)
        saved = data.get('layout') or {}
        self.per_sheet = int(saved.get('per_sheet', 4) or 4)
        self.stones = stones
        self.items, self.lay = compute_layout(stones, self.prefix, self.per_sheet)
        for note in LAYOUT_NOTES:
            try:
                print(u'[layout] ' + note)
            except Exception:
                pass
        self.by_id = dict((i['id'], i) for i in self.items)
        self.sides = self.lay['sides']
        if saved.get('sig') == self.sig and len(saved.get('sides', [])) == len(self.sides):
            for side, row in zip(self.sides, saved['sides']):
                if row.get('uids') == list(side['ids']):
                    side['letter'], side['sheet'], side['flip'] = row['letter'], row['sheet'], bool(row.get('flip'))
                    if side['flip']:
                        side['n'] = (-side['n'][0], -side['n'][1])
        for side in self.sides:
            side.setdefault('sheet', sheet_name(self.prefix, side['sheet_index']))
            side.setdefault('flip', False)
        self.selected = -1
        self.rows = []
        self._start_sides = {}       # {zone_idx: side_idx} where letter sequence starts
        self._bubble_positions = {}  # {side_idx: (canvas_x, canvas_y)} populated each redraw
        self._marker_mm = {}         # {side_idx: (x, y)} model mm of the bubble = place of the Revit Elevation marker
        self._picking_start = False  # when True, next canvas click picks the start side
        self.zoom = 1.0              # view scale factor (1.0 = fit)
        self.pan_x = 0.0             # pan horizontal offset in pixels
        self.pan_y = 0.0             # pan vertical offset in pixels
        self._drag_start = None      # (Point, start_pan_x, start_pan_y) during mouse drag
        self._is_dragging = False    # True while panning the canvas
        self._inline_edit_side = None # index of side currently being edited inline
        self.row_lines = {}          # {side_index: line_StackPanel}
        if embedded:
            self.win = None
            self.panel = DockPanel()
            intro = TextBlock()
            intro.TextWrapping = TextWrapping.Wrap
            intro.Margin = Thickness(0, 0, 0, 8)
            DockPanel.SetDock(intro, Dock.Top)
            self.panel.Children.Add(intro)
            self.buttons = StackPanel()
        else:
            self.win, self.panel, self.buttons = window(u'Розкладка видів · превʼю ключового плану', u'')
            self.win.Width, self.win.Height = 1180, 760
            fit_window(self.win)
            self.win.MinWidth = 900
        self.build_ui()
        self.redraw()

    # ---- UI ----
    def build_ui(self):
        intro = self.panel.Children[0]
        intro.Text = (u'Знайдено {} сторін, {} груп лиштви/порогів/ніш. Марки Elevation у Revit стануть точно там, де стоять бульбашки. '
                      u'Клікніть на будь-яку бульбашку на плані для швидкого редагування літери й листа прямо на ній. '
                      u'Зум: коліщатко миші або кнопки масштабу. Панорама: перетягування мишею.').format(len(self.sides), len(self.lay['others']))
        top = DockPanel()
        top.Margin = Thickness(0, 0, 0, 10)
        left_tools = StackPanel()
        left_tools.Orientation = Orientation.Horizontal
        left_tools.VerticalAlignment = VerticalAlignment.Center
        caption = ui_text(u'Макс. видів на лист')
        caption.Foreground = ui_brush('#6E6E73')
        caption.VerticalAlignment = VerticalAlignment.Center
        caption.Margin = Thickness(0, 0, 8, 0)
        left_tools.Children.Add(caption)
        self.per_box = TextBox()
        self.per_box.Text, self.per_box.Width = unicode(self.per_sheet), 52.0
        self.per_box.TextAlignment = System.Windows.TextAlignment.Center
        self.per_box.VerticalContentAlignment = VerticalAlignment.Center
        left_tools.Children.Add(self.per_box)
        btn_repack = make_button(u'Перерахувати', self.on_repack, glyph=u'\uE72C')
        btn_repack.ToolTip = u'Рівномірно розподілити сторони по листах.'
        btn_repack.Margin = Thickness(8, 0, 0, 0)
        left_tools.Children.Add(btn_repack)
        btn_add = make_button(u'Лист', self.on_add_sheet, glyph=u'\uE710')
        btn_add.ToolTip = u'Додати новий лист до списку. Потім оберіть його у полі «Лист» потрібної сторони.'
        btn_add.Margin = Thickness(8, 0, 0, 0)
        left_tools.Children.Add(btn_add)
        self._start_btn = make_button(u'', self.on_pick_start)
        self._start_btn.Content = btn_content(u'\uE707', u'Старт A')
        self._start_btn.ToolTip = u'Оберіть стіну, з якої починається літера A. Натисніть, потім клікніть на бульбашку на плані.'
        self._start_btn.Margin = Thickness(8, 0, 0, 0)
        left_tools.Children.Add(self._start_btn)
        btn_et = make_button(u'Як в еталоні', self.on_etalon, glyph=u'\uE8AB')
        btn_et.ToolTip = u'Взяти літери й листи сторін з видів WALL еталона (за парами виробів).'
        btn_et.Margin = Thickness(8, 0, 0, 0)
        left_tools.Children.Add(btn_et)
        right_tools = StackPanel()
        right_tools.Orientation = Orientation.Horizontal
        right_tools.VerticalAlignment = VerticalAlignment.Center
        zoom_group = Border()
        zoom_group.Background = ui_brush('#E9E9EE')
        zoom_group.CornerRadius = CornerRadius(8)
        zoom_row = StackPanel()
        zoom_row.Orientation = Orientation.Horizontal
        zoom_row.Children.Add(self.seg_button(u'\uE8A3', u'Збільшити масштаб плану (також коліщатком миші)', self.on_zoom_in))
        zoom_row.Children.Add(self.seg_button(u'\uE71F', u'Зменшити масштаб плану (також коліщатком миші)', self.on_zoom_out))
        zoom_row.Children.Add(self.seg_button(u'\uE73F', u'Скинути зум та центрувати план', self.on_zoom_reset, u'100%'))
        zoom_group.Child = zoom_row
        right_tools.Children.Add(zoom_group)
        btn_png = make_button(u'PNG', self.on_png, glyph=u'\uE74E')
        btn_png.ToolTip = u'Зберегти превʼю плану як PNG'
        btn_png.Margin = Thickness(8, 0, 0, 0)
        right_tools.Children.Add(btn_png)
        DockPanel.SetDock(right_tools, Dock.Right)
        top.Children.Add(right_tools)
        top.Children.Add(left_tools)
        DockPanel.SetDock(top, Dock.Top)
        self.panel.Children.Add(top)
        body = WpfGrid()
        left, right = ColumnDefinition(), ColumnDefinition()
        left.Width = System.Windows.GridLength(1.0, System.Windows.GridUnitType.Star)
        right.Width = System.Windows.GridLength(420.0 if self.embedded else 480.0)
        body.ColumnDefinitions.Add(left)
        body.ColumnDefinitions.Add(right)
        self.canvas = Canvas()
        self.canvas.Background = ui_brush('#FFFFFF')
        self.canvas.ClipToBounds = True
        self.canvas.MouseWheel += self._on_mouse_wheel
        self.canvas.MouseLeftButtonDown += self._on_mouse_down
        self.canvas.MouseLeftButtonUp += self._on_mouse_up
        self.canvas.MouseRightButtonDown += self._on_right_down
        self.canvas.MouseRightButtonUp += self._on_right_up
        self.canvas.MouseMove += self._on_mouse_move
        frame = Border()
        frame.BorderBrush, frame.BorderThickness = ui_brush('#E5E5EA'), Thickness(1)
        frame.Child = self.canvas
        frame.SizeChanged += lambda s, a: self.redraw()
        WpfGrid.SetColumn(frame, 0)
        body.Children.Add(frame)
        self.list_stack = StackPanel()
        self.list_stack.Margin = Thickness(10, 0, 0, 0)
        scroll = scroll_content(self.list_stack)
        WpfGrid.SetColumn(scroll, 1)
        body.Children.Add(scroll)
        self.panel.Children.Add(body)
        head = ui_text(u'Літера · Лист · ⇄   |   довжина · кількість · коди', True)
        head.Margin = Thickness(0, 0, 0, 4)
        self.list_stack.Children.Add(head)
        for index, side in enumerate(sorted(range(len(self.sides)), key=lambda i: (self.sides[i]['zone'], self.sides[i]['letter']))):
            self.add_row(side)
        if self.win is not None:
            self.close_button = button(self.buttons, u'Застосувати й закрити', self.on_close, default=True)
            self.win.Closing += self.on_closing

    def seg_button(self, code, tip, handler, text=None):
        b = make_button(text or u'', handler, kind='link')
        b.Content = btn_content(code, text) if text else ui_glyph(code, 13, '#007AFF')
        b.Padding = Thickness(10, 5, 10, 5)
        b.MinWidth = 34
        b.ToolTip = tip
        AutomationProperties.SetName(b, tip)
        return b

    def _sheet_names(self):
        """Sorted unique sheet names currently in the layout, including manually added extras."""
        names = sorted(set(s['sheet'] for s in self.sides))
        for ex in getattr(self, '_extra_sheets', []):
            if ex not in names:
                names.append(ex)
        return sorted(names)

    def add_row(self, index):
        side = self.sides[index]
        line = StackPanel()
        line.Orientation = Orientation.Horizontal
        line.Margin = Thickness(0, 3, 0, 3)
        # --- Letter ---
        letter = TextBox()
        letter.Text, letter.Width, letter.Margin = side['letter'], 60.0, Thickness(0, 0, 6, 0)
        letter.ToolTip = u'Літера сторони (A, B, C\u2026).'
        # --- Sheet ComboBox (editable) ---
        sheet_cb = ComboBox()
        sheet_cb.IsEditable = True
        sheet_cb.Width = 120.0
        sheet_cb.Margin = Thickness(0, 0, 6, 0)
        sheet_cb.ToolTip = u'Лист для цього виду. Оберіть зі списку або введіть нову назву.'
        for sh_name in self._sheet_names():
            cb_item = ComboBoxItem()
            cb_item.Content = sh_name
            sheet_cb.Items.Add(cb_item)
        sheet_cb.Text = side['sheet']
        # --- Flip ---
        flip = CheckBox()
        flip.Content, flip.IsChecked, flip.Margin = u'⇄', bool(side['flip']), Thickness(0, 0, 6, 0)
        flip.ToolTip = u'Розвернути напрям дивлення виду.'
        codes = sorted(set(self.by_id[i]['code'] for i in side['ids'] if i in self.by_id))
        info = ui_text(u'{:.0f}мм · {} шт · {}'.format(side['length'], len(side['ids']), u', '.join(codes[:3]) + (u'…' if len(codes) > 3 else u'')))
        info.ToolTip = u', '.join(codes)
        info.VerticalAlignment = System.Windows.VerticalAlignment.Center
        info.FontSize = 11
        info.Foreground = ui_brush('#8E8E93')
        def changed(sender=None, args=None, i=index, l=letter, sh=sheet_cb, f=flip):
            self.sides[i]['letter'] = (l.Text or u'').strip()[:3] or u'?'
            self.sides[i]['sheet'] = (sh.Text or u'').strip() or sheet_name(self.prefix, self.sides[i].get('sheet_index', 0))
            new_flip = bool(f.IsChecked)
            if new_flip != self.sides[i]['flip']:
                n = self.sides[i]['n']
                self.sides[i]['n'] = (-n[0], -n[1])
            self.sides[i]['flip'] = new_flip
            self.redraw()
        def focus(sender, args, i=index):
            self.selected = i
            self.redraw()
        letter.TextChanged += changed
        letter.GotKeyboardFocus += focus
        sheet_cb.SelectionChanged += changed
        sheet_cb.LostFocus += changed
        sheet_cb.GotKeyboardFocus += focus
        flip.Checked += changed
        flip.Unchecked += changed
        for control in (letter, sheet_cb, flip, info):
            line.Children.Add(control)
        self.row_lines[index] = line
        self.list_stack.Children.Add(line)

    # ---- drawing ----
    def project(self):
        frame = layout_frame(self.items, self.lay['angle'], self.canvas.ActualWidth, self.canvas.ActualHeight,
                             getattr(self, 'zoom', 1.0), getattr(self, 'pan_x', 0.0), getattr(self, 'pan_y', 0.0))
        if frame is None:
            return None
        screen, vector, scale, unscreen = frame
        return screen, vector, scale

    def draw_text(self, text, x, y, size, color='#1C1C1E', bold=False, centered=True):
        block = TextBlock()
        block.Text, block.FontSize, block.Foreground = text, size, ui_brush(color)
        if bold:
            block.FontWeight = System.Windows.FontWeights.SemiBold
        block.Measure(System.Windows.Size(1000.0, 100.0))
        w, h = block.DesiredSize.Width, block.DesiredSize.Height
        Canvas.SetLeft(block, x - (w/2.0 if centered else 0.0)); Canvas.SetTop(block, y - h/2.0)
        self.canvas.Children.Add(block)

    def stone_polygon(self, it, screen, grow=0.0):
        c, u, L, T = it['c'], it['u'], it['L'], it['T']
        L, T = max(L, grow), max(T, grow)
        return [screen((c[0] + u[0]*L/2*sx - u[1]*T/2*sy, c[1] + u[1]*L/2*sx + u[0]*T/2*sy))
                for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]

    def stacks(self):
        """Stones with the same plan footprint (pieces A/B/C of one column, wall + base) are drawn once; the tooltip lists all."""
        groups, order = {}, []
        for it in self.items:
            key = (round(it['c'][0]/3.0), round(it['c'][1]/3.0), round(it['L']/3.0), round(it['T']/3.0))
            if key not in groups:
                groups[key] = []
                order.append(key)
            groups[key].append(it)
        return [groups[k] for k in order]

    def redraw(self):
        self.canvas.Children.Clear()
        found = self.project()
        if not found:
            return
        screen, vector, scale = found
        polys = []
        # walls first, then bases and trims on top, so coincident pieces stay visible
        stacks = self.stacks()
        for layer in (0, 1):
            for stack in stacks:
                it = stack[0]
                kinds = set(layout_kind(x['code']) for x in stack)
                small = bool(kinds & set(['T', 'TH', 'N']))
                if (1 if (kinds & set(['B', 'T', 'TH'])) and not (kinds & set(['W', 'F', 'N'])) else 0) != layer:
                    continue
                points = self.stone_polygon(it, screen, 5.0/scale if small else 0.0)
                polys.append(points)
                poly = WPolygon()
                poly.Points = PointCollection()
                for x, y in points:
                    poly.Points.Add(WPoint(x, y))
                trim = bool(kinds & set(['T', 'TH']))
                poly.Stroke = ui_brush('#EA580C' if trim else ('#1C1C1E' if layer == 0 else '#0EA5E9'))
                poly.StrokeThickness = 1.8 if len(stack) > 1 else 1.0
                poly.Fill = ui_brush('#FFE9CC' if trim else ('#F2F2F7' if 'F' in kinds else ('#FFFFFF' if layer == 0 else '#E0F2FE')))
                poly.ToolTip = u'\n'.join(u'{} · {:.0f} × {:.0f} мм'.format(x.get('label') or x['code'], x['L'], x['T']) for x in stack)
                self.canvas.Children.Add(poly)
        order = sorted(range(len(self.sides)), key=lambda i: (self.sides[i]['zone'], self.sides[i]['letter']))
        sheets = sorted(set(s['sheet'] for s in self.sides))
        requests, colors = [], {}
        wall_polys = []
        for it in self.items:
            if layout_kind(it['code']) in ('W', 'B'):
                wall_polys.append((it['id'], self.stone_polygon(it, screen)))
        regions = {}
        for side in self.sides:
            regions.setdefault(side['zone'], []).append((screen(side['p0']), screen(side['p1'])))
        for i in order:
            s = self.sides[i]
            color = _SHEET_COLORS[sheets.index(s['sheet']) % len(_SHEET_COLORS)]
            colors[i] = color
            a, b = screen(s['p0']), screen(s['p1'])
            line = WLine()
            line.X1, line.Y1, line.X2, line.Y2 = a[0], a[1], b[0], b[1]
            line.Stroke = ui_brush('#FF9500' if i == self.selected else color)
            line.StrokeThickness = 5.0 if i == self.selected else 3.0
            line.Opacity = 0.9
            self.canvas.Children.Add(line)
            m = screen(s['c'])
            nx, ny = vector(s['n'])
            own = set(s['ids'])
            blockers = [poly for ident, poly in wall_polys if ident not in own]
            requests.append({'anchor': m, 'inward': (nx, ny), 'span': math.hypot(b[0]-a[0], b[1]-a[1]), 'side': i,
                             'region': regions.get(s['zone']), 'blockers': blockers})
        tags = []
        for group in self.lay['others']:
            x, y = screen(self.tag_anchor(group))
            tags.append((group, x, y))
            half = 34.0
            polys.append([(x-half, y-9), (x+half, y-9), (x+half, y+9), (x-half, y+9)])
        # the bubbles are placed once, at 100% zoom, in model coordinates; zoom/pan only move the picture. The same
        # points go into the saved layout and become the Revit Elevation markers.
        self._marker_mm = layout_marker_points(self.items, self.sides, self.lay, self.canvas.ActualWidth, self.canvas.ActualHeight, self.R)
        centres = []
        for req in requests:
            mm_point = self._marker_mm.get(req['side'])
            if mm_point is not None:
                centres.append(screen(mm_point))
            else:
                centres.append((req['anchor'][0] + req['inward'][0]*(self.R + 34.0), req['anchor'][1] + req['inward'][1]*(self.R + 34.0)))
        self._bubble_positions = {req['side']: pos for req, pos in zip(requests, centres)}
        for request, pos in zip(requests, centres):
            i = request['side']
            s, color = self.sides[i], colors[i]
            dx, dy = -request['inward'][0], -request['inward'][1]
            circle = WEllipse()
            circle.Width = circle.Height = 2*self.R
            circle.Fill, circle.Stroke = ui_brush('#FFFFFF'), ui_brush(color)
            circle.StrokeThickness = 2.0 if i != self.selected else 3.5
            Canvas.SetLeft(circle, pos[0]-self.R); Canvas.SetTop(circle, pos[1]-self.R)
            self.canvas.Children.Add(circle)
            tri = WPolygon()
            tri.Points = PointCollection()
            px, py = -dy, dx
            tri.Points.Add(WPoint(pos[0] + dx*(self.R+10), pos[1] + dy*(self.R+10)))
            tri.Points.Add(WPoint(pos[0] + dx*self.R*0.78 + px*9, pos[1] + dy*self.R*0.78 + py*9))
            tri.Points.Add(WPoint(pos[0] + dx*self.R*0.78 - px*9, pos[1] + dy*self.R*0.78 - py*9))
            tri.Fill = ui_brush('#1C1C1E')
            self.canvas.Children.Add(tri)
            self.draw_text(s['sheet'], pos[0], pos[1]-6, 9.5)
            self.draw_text(u'M', pos[0], pos[1]+7, 8, '#8E8E93')
            self.draw_text(s['letter'], pos[0] + dx*(self.R+20), pos[1] + dy*(self.R+20), 12, '#1C1C1E', True)
        for group, x, y in tags:
            tag = Border()
            tag.Background, tag.BorderBrush = ui_brush('#FFF4E0'), ui_brush('#FF9500')
            tag.BorderThickness, tag.CornerRadius, tag.Padding = Thickness(1.0), System.Windows.CornerRadius(4.0), Thickness(4.0, 1.0, 4.0, 1.0)
            label = TextBlock()
            label.Text, label.FontSize = group['label'], 9.5
            tag.Child = label
            tag.ToolTip = u', '.join(group['codes'])
            tag.Measure(System.Windows.Size(1000.0, 100.0))
            Canvas.SetLeft(tag, x - tag.DesiredSize.Width/2.0); Canvas.SetTop(tag, y - tag.DesiredSize.Height/2.0)
            self.canvas.Children.Add(tag)
        if getattr(self, '_inline_edit_side', None) is not None:
            sel_i = self._inline_edit_side
            if sel_i in self._bubble_positions and 0 <= sel_i < len(self.sides):
                self._draw_inline_editor(sel_i, self._bubble_positions[sel_i])

    def tag_anchor(self, group):
        """Centre of a trim/niche group, snapped onto its nearest stone when the mean falls in empty space."""
        members = [self.by_id[i] for i in group['ids'] if i in self.by_id]
        cx, cy = group['c']
        if not members:
            return group['c']
        near = min(members, key=lambda m: math.hypot(m['c'][0]-cx, m['c'][1]-cy))
        if math.hypot(near['c'][0]-cx, near['c'][1]-cy) > 600.0:
            return near['c']
        return group['c']

    # ---- actions ----
    def on_zoom_in(self, sender=None, args=None):
        self.zoom = min(10.0, self.zoom * 1.25)
        self.redraw()

    def on_zoom_out(self, sender=None, args=None):
        self.zoom = max(0.2, self.zoom / 1.25)
        self.redraw()

    def on_zoom_reset(self, sender=None, args=None):
        self.zoom = 1.0
        self.pan_x = 0.0
        self.pan_y = 0.0
        self.redraw()

    def _on_mouse_wheel(self, sender, args):
        delta = args.Delta
        if delta == 0:
            return
        factor = 1.18 if delta > 0 else (1.0 / 1.18)
        new_zoom = max(0.2, min(10.0, self.zoom * factor))
        real_factor = new_zoom / self.zoom
        pt = args.GetPosition(self.canvas)
        w = max(self.canvas.ActualWidth, 400.0)
        h = max(self.canvas.ActualHeight, 300.0)
        cx = w / 2.0 + self.pan_x
        cy = h / 2.0 + self.pan_y
        self.zoom = new_zoom
        self.pan_x = pt.X - (pt.X - cx) * real_factor - w / 2.0
        self.pan_y = pt.Y - (pt.Y - cy) * real_factor - h / 2.0
        try:
            args.Handled = True
        except Exception:
            pass
        self.redraw()

    def _on_mouse_down(self, sender, args):
        pt = args.GetPosition(self.canvas)
        self._drag_start = (pt, self.pan_x, self.pan_y)
        self._is_dragging = False
        self.canvas.CaptureMouse()

    def _on_right_down(self, sender, args):
        pt = args.GetPosition(self.canvas)
        self._drag_start = (pt, self.pan_x, self.pan_y)
        self._is_dragging = False
        self.canvas.CaptureMouse()

    def _on_mouse_move(self, sender, args):
        if self._drag_start is None:
            return
        pt = args.GetPosition(self.canvas)
        start_pt, start_px, start_py = self._drag_start
        dx = pt.X - start_pt.X
        dy = pt.Y - start_pt.Y
        if not self._is_dragging and math.hypot(dx, dy) > 4.0:
            self._is_dragging = True
            self.canvas.Cursor = System.Windows.Input.Cursors.SizeAll
        if self._is_dragging:
            self.pan_x = start_px + dx
            self.pan_y = start_py + dy
            now = _time.time()
            if now - getattr(self, '_last_drag_redraw', 0.0) >= 0.05:
                self._last_drag_redraw = now
                self._drag_dirty = False
                self.redraw()
            else:
                self._drag_dirty = True

    def _on_right_up(self, sender, args):
        if self._drag_start is not None:
            self.canvas.ReleaseMouseCapture()
            self._drag_start = None
            self._is_dragging = False
            self.canvas.Cursor = System.Windows.Input.Cursors.Arrow
            if getattr(self, '_drag_dirty', False):
                self._drag_dirty = False
                self.redraw()

    def _on_mouse_up(self, sender, args):
        was_dragging = self._is_dragging
        pt = args.GetPosition(self.canvas)
        if self._drag_start is not None:
            self.canvas.ReleaseMouseCapture()
            self._drag_start = None
            self._is_dragging = False
            self.canvas.Cursor = System.Windows.Input.Cursors.Arrow
            if getattr(self, '_drag_dirty', False):
                self._drag_dirty = False
                self.redraw()
        if not was_dragging:
            self._handle_canvas_click(pt)

    def _handle_canvas_click(self, pt):
        px, py = pt.X, pt.Y

        # 1. If clicking inside the active inline editor card, do NOT close or change it!
        if getattr(self, '_card_rect', None) is not None:
            x0, y0, x1, y1 = self._card_rect
            if x0 <= px <= x1 and y0 <= py <= y1:
                return

        # 2. Find closest bubble / callout
        best_d, best_i = None, None
        for i, (bx, by) in self._bubble_positions.items():
            d = math.hypot(px - bx, py - by)
            if best_d is None or d < best_d:
                best_d, best_i = d, i

        # Mode: Pick Start Side
        if self._picking_start:
            self._picking_start = False
            self._start_btn.Content = btn_content(u'\uE707', u'Старт A')
            self._start_btn.ClearValue(System.Windows.Controls.Control.BackgroundProperty)
            if best_i is not None and best_d < 80.0:
                try:
                    zone = self.sides[best_i]['zone']
                    self._start_sides[zone] = best_i
                    self._reassign_letters()
                except Exception:
                    import traceback
                    try:
                        print(u'[start A] ' + traceback.format_exc())
                    except Exception:
                        pass
            return

        # Mode: Inline edit on bubble / arrow / letter (expanded detection radius to 65px)
        if best_i is not None and best_d < 65.0:
            self.selected = best_i
            self._inline_edit_side = best_i
            if best_i in getattr(self, 'row_lines', {}):
                try:
                    self.row_lines[best_i].BringIntoView()
                except Exception:
                    pass
            self.redraw()
        else:
            # Clicked empty canvas: close inline editor
            if self._inline_edit_side is not None:
                self._inline_edit_side = None
                self._card_rect = None
                self.refresh_rows()
                self.redraw()

    def _draw_inline_editor(self, i, pos):
        side = self.sides[i]
        sh_names = sorted(set(s['sheet'] for s in self.sides))
        color = _SHEET_COLORS[sh_names.index(side['sheet']) % len(_SHEET_COLORS)] if side['sheet'] in sh_names else '#007AFF'

        card = Border()
        card.Background = ui_brush('#FFFFFF')
        card.BorderBrush = ui_brush(color)
        card.BorderThickness = Thickness(2)
        card.CornerRadius = System.Windows.CornerRadius(6)
        card.Padding = Thickness(8, 6, 8, 6)

        def _stop(s, a):
            try:
                a.Handled = True
            except Exception:
                pass

        # ВАЖЛИВО: лише bubbling-події. Preview-обробник з Handled=True блокував TextBox/ComboBox/Button усередині картки.
        card.MouseLeftButtonDown += _stop
        card.MouseLeftButtonUp += _stop

        panel = StackPanel()
        panel.Orientation = Orientation.Vertical

        # Header: side title + close button
        head = DockPanel()
        close = TextBlock()
        close.FontFamily = ui_icon_font()
        close.Text = u'\uE711'
        close.FontSize = 11
        close.Foreground = ui_brush('#AEAEB2')
        close.Cursor = System.Windows.Input.Cursors.Hand
        close.ToolTip = u'Закрити швидке редагування'
        close.MouseLeftButtonDown += lambda s, a: self._close_inline_editor(a)
        DockPanel.SetDock(close, Dock.Right)
        head.Children.Add(close)

        title = ui_text(u'Вид «{}» · {:.0f} мм'.format(side['letter'], side['length']), True)
        title.FontSize = 11
        head.Children.Add(title)
        panel.Children.Add(head)

        # Row: Letter, Sheet ComboBox, Flip
        row = StackPanel()
        row.Orientation = Orientation.Horizontal
        row.Margin = Thickness(0, 6, 0, 0)

        lbl_l = ui_text(u'Літ: ')
        lbl_l.VerticalAlignment = System.Windows.VerticalAlignment.Center
        row.Children.Add(lbl_l)

        let_tb = TextBox()
        let_tb.Text = side['letter']
        let_tb.Width = 52.0
        let_tb.Height = 26.0
        let_tb.FontSize = 12
        let_tb.Padding = Thickness(4, 2, 4, 2)
        let_tb.TextAlignment = System.Windows.TextAlignment.Center
        let_tb.VerticalContentAlignment = System.Windows.VerticalAlignment.Center
        let_tb.VerticalAlignment = System.Windows.VerticalAlignment.Center
        let_tb.Margin = Thickness(2, 0, 8, 0)
        let_tb.ToolTip = u'Літера сторони'
        let_tb.Foreground = ui_brush('#1C1C1E')
        let_tb.Background = ui_brush('#FFFFFF')
        let_tb.CaretBrush = ui_brush('#1C1C1E')
        row.Children.Add(let_tb)

        lbl_s = ui_text(u'Лист: ')
        lbl_s.VerticalAlignment = System.Windows.VerticalAlignment.Center
        row.Children.Add(lbl_s)

        sh_cb = ComboBox()
        sh_cb.IsEditable = True
        sh_cb.Width = 100.0
        sh_cb.Height = 26.0
        sh_cb.Margin = Thickness(2, 0, 6, 0)
        sh_cb.VerticalAlignment = System.Windows.VerticalAlignment.Center
        sh_cb.VerticalContentAlignment = System.Windows.VerticalAlignment.Center
        sh_cb.ToolTip = u'Лист для цього виду'
        sh_cb.Foreground = ui_brush('#1C1C1E')
        for sh_name in self._sheet_names():
            cbi = ComboBoxItem()
            cbi.Content = sh_name
            sh_cb.Items.Add(cbi)
        sh_cb.Text = side['sheet']
        row.Children.Add(sh_cb)

        flip_btn = Button()
        flip_btn.Content = u'⇄'
        flip_btn.ToolTip = u'Розвернути напрям дивлення виду'
        flip_btn.Width = 30.0
        flip_btn.Height = 26.0
        flip_btn.MinHeight = 26.0
        flip_btn.MinWidth = 30.0
        flip_btn.Padding = Thickness(0)
        flip_btn.Foreground = ui_brush('#1C1C1E')
        flip_btn.FontSize = 14
        try:
            from System.Windows.Media import FontFamily as _FF
            flip_btn.FontFamily = _FF(u'Segoe UI Symbol')
        except Exception:
            pass
        flip_btn.VerticalAlignment = System.Windows.VerticalAlignment.Center
        row.Children.Add(flip_btn)

        panel.Children.Add(row)
        card.Child = panel

        # Handlers
        def _commit_values(new_let=None, new_sh=None):
            if getattr(self, '_committing', False):
                return
            self._committing = True
            try:
                if new_let is None:
                    new_let = (let_tb.Text or u'').strip()[:3] or u'?'
                if new_sh is None:
                    new_sh = side['sheet']
                side['letter'] = new_let
                side['sheet'] = new_sh
                self.refresh_rows()
                self.redraw()
            finally:
                self._committing = False

        def on_letter_typing(sender=None, args=None):
            # лише оновлюємо заголовок; повна перемальовка — по Enter / втраті фокусу
            new_let = (let_tb.Text or u'').strip()[:3] or u'?'
            title.Text = u'Вид «{}» · {:.0f} мм'.format(new_let, side['length'])

        def on_letter_commit(sender=None, args=None):
            if getattr(self, '_committing', False):
                return
            new_let = (let_tb.Text or u'').strip()[:3] or u'?'
            if new_let != side['letter']:
                _commit_values(new_let=new_let)

        def on_sheet_selected(sender=None, args=None):
            item = sh_cb.SelectedItem
            if item is None:
                return
            try:
                name = u'{}'.format(item.Content).strip()
            except Exception:
                return
            if name and name != side['sheet']:
                _commit_values(new_sh=name)

        def on_letter_key(sender, args):
            if args.Key == System.Windows.Input.Key.Enter:
                on_letter_commit()
                try:
                    args.Handled = True
                except Exception:
                    pass

        def on_sheet_key(sender, args):
            if args.Key == System.Windows.Input.Key.Enter:
                name = (sh_cb.Text or u'').strip()
                if name and name != side['sheet']:
                    _commit_values(new_sh=name)
                try:
                    args.Handled = True
                except Exception:
                    pass

        def on_flip_click(sender=None, args=None):
            n = side['n']
            side['n'] = (-n[0], -n[1])
            side['flip'] = not side['flip']
            self.refresh_rows()
            self.redraw()

        let_tb.TextChanged += on_letter_typing
        let_tb.KeyDown += on_letter_key
        let_tb.LostKeyboardFocus += on_letter_commit
        sh_cb.SelectionChanged += on_sheet_selected
        sh_cb.KeyDown += on_sheet_key
        flip_btn.Click += on_flip_click

        # Measure card size
        card.Measure(System.Windows.Size(1000.0, 1000.0))
        cw = max(card.DesiredSize.Width, 230.0)
        ch = max(card.DesiredSize.Height, 68.0)
        cx = pos[0] + self.R + 8
        cy = pos[1] - ch / 2.0

        w = max(self.canvas.ActualWidth, 400.0)
        h = max(self.canvas.ActualHeight, 300.0)
        if cx + cw > w - 10:
            cx = pos[0] - self.R - cw - 8
        if cx < 10:
            cx = 10
        if cy + ch > h - 10:
            cy = h - ch - 10
        if cy < 10:
            cy = 10

        Canvas.SetLeft(card, cx)
        Canvas.SetTop(card, cy)
        self.canvas.Children.Add(card)

        # Store card bounding box so clicks inside it NEVER close it
        self._card_rect = (cx - 4, cy - 4, cx + cw + 4, cy + ch + 4)

    def _close_inline_editor(self, args=None):
        if args:
            try:
                args.Handled = True
            except Exception:
                pass
        self._inline_edit_side = None
        self._card_rect = None
        self.refresh_rows()
        self.redraw()

    def _reassign_letters(self):
        """Перераховує літери зон так, щоб обрана сторона стала «A» у своїй зоні, і перепаковує листи."""
        zones = [list(z) for z in (self.lay.get('zones') or [])]
        if not zones:
            by_zone = {}
            for i, sd in enumerate(self.sides):
                by_zone.setdefault(sd['zone'], []).append(i)
            zones = [by_zone[k] for k in sorted(by_zone)]
        assign_letters(self.sides, zones, start_sides=self._start_sides)
        pack_sheets(self.sides, self.per_sheet)
        for sd in self.sides:
            sd['sheet'] = sheet_name(self.prefix, sd['sheet_index'])
        self._inline_edit_side = None
        self._card_rect = None
        self.refresh_rows()
        self.redraw()

    def on_pick_start(self, sender, args):
        """Перемікає режим: наступний клік на канвасі вибере стартову сторону."""
        self._picking_start = not self._picking_start
        if self._picking_start:
            self._start_btn.Content = btn_content(u'\uE823', u'Клікніть на бульбашку…')
            self._start_btn.Background = ui_brush('#FFF4E0')
        else:
            self._start_btn.Content = btn_content(u'\uE707', u'Старт A')
            self._start_btn.ClearValue(System.Windows.Controls.Control.BackgroundProperty)

    def on_etalon(self, sender, args):
        try:
            got, total, top = apply_etalon_layout(self.sides, self.data)
            self._extra_sheets = []
            self.refresh_rows()
            self.redraw()
            if not got:
                text = u'Не вдалося знайти види WALL еталона для цих пар. Розкладку не змінено.'
            else:
                text = u'За еталоном розставлено {} з {} сторін (листів у еталоні: {}). Решта {} без пари - літери й листи додано після еталонних.'.format(got, total, top, total - got)
            self.panel.Children[0].Text = text
        except Exception as exc:
            self.panel.Children[0].Text = u'Як в еталоні: ' + err_text(exc)

    def on_repack(self, sender, args):
        try:
            per = max(1, min(8, int(self.per_box.Text)))
        except Exception:
            per = 4
        self.per_sheet = per
        pack_sheets(self.sides, per)
        for s in self.sides:
            s['sheet'] = sheet_name(self.prefix, s['sheet_index'])
        self.refresh_rows()
        self.redraw()

    def on_add_sheet(self, sender, args):
        """Add a new empty sheet slot to all ComboBoxes so the user can assign sides to it."""
        existing = self._sheet_names()
        idx = 0
        while sheet_name(self.prefix, idx) in existing:
            idx += 1
        new_name = sheet_name(self.prefix, idx)
        self._extra_sheets = getattr(self, '_extra_sheets', [])
        if new_name not in self._extra_sheets:
            self._extra_sheets.append(new_name)
        self.refresh_rows()

    def refresh_rows(self):
        children = list(self.list_stack.Children)
        for child in children[1:]:
            self.list_stack.Children.Remove(child)
        for i in sorted(range(len(self.sides)), key=lambda i: (self.sides[i]['zone'], self.sides[i]['letter'])):
            self.add_row(i)

    def on_png(self, sender, args):
        try:
            dialog = SaveFileDialog()
            dialog.Filter, dialog.FileName = u'PNG|*.png', u'key_plan_preview.png'
            if not dialog.ShowDialog():
                return
            old_edit = getattr(self, '_inline_edit_side', None)
            self._inline_edit_side = None
            self.redraw()
            w, h = int(self.canvas.ActualWidth), int(self.canvas.ActualHeight)
            bitmap = RenderTargetBitmap(w, h, 96.0, 96.0, PixelFormats.Pbgra32)
            bitmap.Render(self.canvas)
            if old_edit is not None:
                self._inline_edit_side = old_edit
                self.redraw()
            encoder = PngBitmapEncoder()
            encoder.Frames.Add(BitmapFrame.Create(bitmap))
            stream = File.Create(dialog.FileName)
            try:
                encoder.Save(stream)
            finally:
                stream.Close()
        except Exception as exc:
            TaskDialog.Show(u'Room Set Builder', u'Не вдалося зберегти PNG. ' + err_text(exc))

    def save(self):
        rows = []
        for i, s in enumerate(self.sides):
            row = {'uids': list(s['ids']), 'letter': s['letter'], 'sheet': s['sheet'], 'flip': bool(s['flip']), 'zone': s['zone']}
            point = (getattr(self, '_marker_mm', None) or {}).get(i)
            if point is not None:
                row['marker'] = [round(point[0], 1), round(point[1], 1)]
            rows.append(row)
        self.data['layout'] = {'sig': self.sig, 'per_sheet': self.per_sheet, 'sides': rows}

    def on_close(self, sender, args):
        self.win.Close()

    def on_closing(self, sender, args):
        try:
            self.save()
        except Exception:
            pass

    def show(self):
        self.win.ShowDialog()


def show_layout_preview(data, owner=None):
    stones = [element(ident) for ident in data['stones']]
    preview = LayoutPreview(stones, data)
    if owner is not None:
        try:
            preview.win.Owner = owner
        except Exception:
            pass
    preview.show()
# ---- /LAYOUT PREVIEW ----


WIZARD_ICONS = [(u'\uE80F', '#007AFF'), (u'\uE8AB', '#AF52DE'), (u'\uE8EC', '#FF9500'),
                (u'\uE707', '#34C759'), (u'\uE8A5', '#5AC8FA')]
CAPTURE_ICONS = [(u'\uE80F', '#007AFF'), (u'\uE8A5', '#5AC8FA'), (u'\uE707', '#34C759')]


class ErrorBanner(object):
    """Червоний банер помилки в стилі iOS. Сам ховається, коли текст порожній.
    Має властивість Text, щоб працювало старе self.error.Text = ..."""
    def __init__(self, text=u''):
        self.label = ui_text(u'')
        self.label.Foreground = ui_brush('#D70015')
        self.label.FontSize = 12.5
        scroll = scroll_content(self.label)
        scroll.MaxHeight = 88
        grid = WpfGrid()
        left, right = ColumnDefinition(), ColumnDefinition()
        left.Width = System.Windows.GridLength.Auto
        right.Width = System.Windows.GridLength(1.0, System.Windows.GridUnitType.Star)
        grid.ColumnDefinitions.Add(left)
        grid.ColumnDefinitions.Add(right)
        mark = ui_glyph(u'\uE783', 15, '#D70015')
        mark.VerticalAlignment = VerticalAlignment.Top
        mark.Margin = Thickness(0, 1, 10, 0)
        grid.Children.Add(mark)
        WpfGrid.SetColumn(scroll, 1)
        grid.Children.Add(scroll)
        self.root = Border()
        self.root.Background, self.root.BorderBrush = ui_brush('#FFF1F0'), ui_brush('#FFD1CC')
        self.root.BorderThickness, self.root.CornerRadius = Thickness(1), CornerRadius(10)
        self.root.Padding = Thickness(12, 9, 12, 9)
        self.root.Margin = Thickness(0, 10, 0, 0)
        self.root.Child = grid
        self.Text = text

    def _get_text(self):
        return self.label.Text

    def _set_text(self, value):
        self.label.Text = value or u''
        self.root.Visibility = Visibility.Visible if self.label.Text else Visibility.Collapsed

    Text = property(_get_text, _set_text)


class WorkflowWizard(object):
    """Small native WPF wizard. Close/Back/Pick all save the current page first."""
    def __init__(self, store, draft, recipe=None, error=''):
        self.store, self.data, self.recipe = store, draft, recipe
        self.capture = recipe is None
        self.labels = ([u'Тип', u'Листи', u'План і камінь'] if self.capture else
                       [u'Приміщення', u'Пари', u'Комплект', u'Розкладка', u'Листи й види'])
        self.data['step'] = max(0, min(int(self.data.get('step', 0)), len(self.labels)-1))
        self.readers, self.row_errors, self.result = [], {}, None
        caption = u'Новий еталон' if self.capture else u'Новий комплект · ' + recipe['name']
        self.win, self.panel, self.buttons = window(caption, '')
        self.win.Title = u'Room Set Builder ' + VERSION + u' · ' + (u'Новий еталон' if self.capture else u'Новий комплект')
        self.win.Width, self.win.Height = 820, 700
        fit_window(self.win)
        self.win.MinWidth = min(680, self.win.Width)
        self.panel.Children.Clear()
        self.panel.Margin = Thickness(22, 0, 22, 14)

        # --- шапка: плитка кроку + назва + контекст ---
        self.tile_host = Border()
        self.tile_host.Margin = Thickness(0, 0, 14, 0)
        DockPanel.SetDock(self.tile_host, Dock.Left)
        self.header = ui_text('')
        self.header.FontSize = 20
        self.header.FontWeight = System.Windows.FontWeights.Bold
        self.header.Foreground = ui_brush('#1C1C1E')
        context = ui_text(u'Новий еталон із поточної моделі' if self.capture else recipe['name'])
        context.FontSize, context.Foreground = 12.5, ui_brush('#8E8E93')
        context.TextTrimming = TextTrimming.CharacterEllipsis
        context.Margin = Thickness(0, 2, 0, 0)
        titles = StackPanel()
        titles.VerticalAlignment = VerticalAlignment.Center
        titles.Children.Add(self.header)
        titles.Children.Add(context)
        head = DockPanel()
        head.Margin = Thickness(0, 0, 0, 14)
        head.Children.Add(self.tile_host)
        head.Children.Add(titles)
        DockPanel.SetDock(head, Dock.Top)
        self.panel.Children.Add(head)

        # --- сегментований індикатор кроків ---
        self.progress = UniformGrid()
        self.progress.Rows = 1
        track = Border()
        track.Background = ui_brush('#E3E3E8')
        track.CornerRadius = CornerRadius(9)
        track.Padding = Thickness(2)
        track.Margin = Thickness(0, 0, 0, 12)
        track.Child = self.progress
        DockPanel.SetDock(track, Dock.Top)
        self.panel.Children.Add(track)

        # --- банер помилки (внизу) і тіло ---
        self.error = ErrorBanner(error)
        self.error_box = self.error.root
        DockPanel.SetDock(self.error_box, Dock.Bottom)
        self.panel.Children.Add(self.error_box)
        self.host = Border()
        self.panel.Children.Add(self.host)

        # --- кнопки: зліва «Зберегти й закрити», справа «Назад» і «Далі» ---
        self.pause = button(self.buttons.Tag, u'Зберегти й закрити', self.on_pause, cancel=True, kind='link')
        self.pause.Margin = Thickness(-8, 0, 0, 0)
        self.pause.ToolTip = u'Зберегти цей крок і повернутися до нього пізніше.'
        self.back = button(self.buttons, u'Назад', self.on_back)
        self.next = button(self.buttons, u'Далі', self.on_next, default=True, kind='primary')
        self.win.Closing += self.on_closing
        self.render()

    def goto(self, index):
        """Перехід на вже пройдений крок кліком по індикатору."""
        try:
            self.remember()
            self.data['step'] = index
            self.error.Text = ''
            self.render()
            self.store.save(self.data)
        except Exception as exc:
            self.error.Text = err_text(exc)

    def collect(self):
        for reader in self.readers:
            reader()

    def remember(self):
        self.collect()
        self.store.save(self.data)

    def on_closing(self, sender, args):
        try:
            self.remember()
        except Exception as exc:
            self.result = None
            args.Cancel = True
            self.error.Text = u'Не вдалося зберегти налаштування. ' + err_text(exc)

    def on_pause(self, sender, args):
        self.win.Close()

    def on_back(self, sender, args):
        try:
            self.remember()
            self.data['step'] -= 1
            self.error.Text = ''
            self.render()
            self.store.save(self.data)
        except Exception as exc:
            self.error.Text = err_text(exc)

    def on_next(self, sender, args):
        try:
            self.remember()
            self.validate()
            if self.data['step'] == len(self.labels)-1:
                self.result = 'ready'
                self.win.Close()
            else:
                self.data['step'] += 1
                self.error.Text = ''
                self.render()
                self.store.save(self.data)
        except Exception as exc:
            self.error.Text = err_text(exc)

    def pick(self, sender, args):
        try:
            self.remember()
            if not self.data.get('main'):
                fail(u'Спочатку оберіть головний план.')
            self.result = 'pick'
            self.win.Hide()
        except Exception as exc:
            self.error.Text = err_text(exc)

    def field(self, stack, key, caption, initial, multiline=False, choices=None, target=None):
        target = self.data if target is None else target
        label = Label()
        label.Content = caption
        stack.Children.Add(label)
        if choices is not None:
            control = ComboBox()
            control.IsTextSearchEnabled = True
            control.MaxDropDownHeight = 300
            for display, value in choices:
                item = ComboBoxItem()
                item.Content, item.Tag, item.ToolTip = display, value, display
                control.Items.Add(item)
                if value == initial:
                    control.SelectedItem = item
            self.readers.append(lambda: target.__setitem__(key, control.SelectedItem.Tag if control.SelectedItem else None))
        else:
            control = TextBox()
            control.Text = initial or ''
            if multiline:
                control.AcceptsReturn = True
                control.TextWrapping = TextWrapping.Wrap
                control.Height = 90
                control.VerticalScrollBarVisibility = ScrollBarVisibility.Auto
            self.readers.append(lambda: target.__setitem__(key, control.Text.strip()))
        control.Margin = Thickness(0, 0, 0, 8)
        label.Target = control
        AutomationProperties.SetName(control, caption)
        stack.Children.Add(control)
        return control

    def render(self):
        from System.Windows.Media.Effects import DropShadowEffect
        self.readers, self.row_errors = [], {}
        step = self.data['step']
        self.header.Text = u'Крок {} з {} · {}'.format(step+1, len(self.labels), self.labels[step])
        icons = CAPTURE_ICONS if self.capture else WIZARD_ICONS
        glyph, color = icons[min(step, len(icons)-1)]
        self.tile_host.Child = ui_tile(glyph, color, 44, 22)
        self.progress.Children.Clear()
        for i, label in enumerate(self.labels):
            cell = Border()
            cell.CornerRadius = CornerRadius(7)
            cell.Padding = Thickness(8, 6, 8, 6)
            cell.Background = Brushes.Transparent
            line = StackPanel()
            line.Orientation = Orientation.Horizontal
            line.HorizontalAlignment = System.Windows.HorizontalAlignment.Center
            text = TextBlock()
            text.FontSize = 12
            text.TextTrimming = TextTrimming.CharacterEllipsis
            text.VerticalAlignment = VerticalAlignment.Center
            if i < step:
                mark = ui_glyph(u'\uE73E', 11, '#007AFF')
                mark.Margin = Thickness(0, 1, 6, 0)
                line.Children.Add(mark)
                text.Text = label
                text.Foreground = ui_brush('#3A3A3C')
                cell.Cursor = System.Windows.Input.Cursors.Hand
                cell.ToolTip = u'Повернутися до цього кроку'
                cell.MouseLeftButtonUp += (lambda s, a, idx=i: self.goto(idx))
            elif i == step:
                text.Text = u'{}. {}'.format(i+1, label)
                text.FontWeight = System.Windows.FontWeights.SemiBold
                text.Foreground = ui_brush('#1C1C1E')
                cell.Background = ui_brush('#FFFFFF')
                cell.Effect = DropShadowEffect(BlurRadius=4, ShadowDepth=1, Opacity=0.22)
            else:
                text.Text = u'{}. {}'.format(i+1, label)
                text.Foreground = ui_brush('#8E8E93')
            line.Children.Add(text)
            cell.Child = line
            self.progress.Children.Add(cell)
        self.back.IsEnabled = step > 0
        self.next.Content = ((u'Зберегти еталон' if self.capture else u'Перевірити й створити')
                             if step == len(self.labels)-1 else u'Далі')
        AutomationProperties.SetName(self.next, unicode(self.next.Content))
        stack = StackPanel()
        stack.Margin = Thickness(0, 0, 6, 0)
        self.host.Child = scroll_content(stack)
        if self.capture:
            self.render_capture(stack, step)
        elif step == 0:
            self.plan_and_stones(stack, all_plans())
        elif step == 1:
            self.render_mapping(stack)
        elif step == 2:
            # Картка 1: ідентифікація й заміни
            id_card = StackPanel()
            id_card.Children.Add(ui_section(u'\uE8EC', '#FF9500', u'Ідентифікація комплекту',
                u'Код записується у властивості каменю Revit (SET GUID), префікс формує номери нових аркушів.'))
            grid_id = WpfGrid()
            grid_id.ColumnDefinitions.Add(ColumnDefinition())
            c_space = ColumnDefinition()
            c_space.Width = System.Windows.GridLength(14)
            grid_id.ColumnDefinitions.Add(c_space)
            grid_id.ColumnDefinitions.Add(ColumnDefinition())
            s_left = StackPanel()
            WpfGrid.SetColumn(s_left, 0)
            self.field(s_left, 'key', u'Код комплекту (Set ID) *', self.data['key'])
            grid_id.Children.Add(s_left)
            s_right = StackPanel()
            WpfGrid.SetColumn(s_right, 2)
            self.field(s_right, 'prefix', u'Початок номерів листів (необовʼязково)', self.data['prefix'])
            grid_id.Children.Add(s_right)
            id_card.Children.Add(grid_id)
            self.field(id_card, 'replacements', u'Заміни тексту в оформленні (одна на рядок: старе => нове)', self.data['replacements'], True)
            rep_hint = ui_text(u'Наприклад: 45.08 => 46.08 або UNIT 2629 => UNIT 2701. Замінює тексти на листах і у видах.')
            rep_hint.FontSize, rep_hint.Foreground = 11.5, ui_brush('#8E8E93')
            id_card.Children.Add(rep_hint)
            stack.Children.Add(ui_card(id_card))

            # Картка 2: параметри штампа (сітка 2 колонки)
            if not self.capture:
                params = self.data.setdefault('sheet_params', {})
                ref = None
                try:
                    ref = element(self.recipe['sheets'][0]) if self.recipe and self.recipe.get('sheets') else None
                except Exception:
                    ref = None
                new_stones = [element(x) for x in self.data.get('stones', [])]
                sp_card = StackPanel()
                sp_card.Children.Add(ui_section(u'\uE8A5', '#5AC8FA', u'Параметри штампа листів',
                    u'Записуються в основний напис (Title Block) кожного аркуша комплекту. Порожнє поле — як на листі еталона.'))
                sp_grid = WpfGrid()
                sp_grid.ColumnDefinitions.Add(ColumnDefinition())
                sp_sep = ColumnDefinition()
                sp_sep.Width = System.Windows.GridLength(14)
                sp_grid.ColumnDefinitions.Add(sp_sep)
                sp_grid.ColumnDefinitions.Add(ColumnDefinition())
                for idx, name in enumerate(SHEET_PARAM_FIELDS):
                    if name not in params:
                        params[name] = sheet_param_default(ref, name, new_stones)
                    row_idx = idx // 2
                    col_idx = 0 if (idx % 2 == 0) else 2
                    while sp_grid.RowDefinitions.Count <= row_idx:
                        sp_grid.RowDefinitions.Add(RowDefinition())
                    cell_stack = StackPanel()
                    WpfGrid.SetRow(cell_stack, row_idx)
                    WpfGrid.SetColumn(cell_stack, col_idx)
                    self.field(cell_stack, name, name, params.get(name, u''), target=params)
                    sp_grid.Children.Add(cell_stack)
                sp_card.Children.Add(sp_grid)
                stack.Children.Add(ui_card(sp_card))
        elif step == 3:
            self.render_layout(stack)
        else:
            self.render_review()
        self.next.Focus()

    def render_layout(self, stack):
        try:
            area = System.Windows.SystemParameters.WorkArea
            self.win.Width = min(max(self.win.Width, 1120.0), max(480, area.Width - 48))
            self.win.Height = min(max(self.win.Height, 740.0), max(360, area.Height - 64))
            stones = [element(ident) for ident in self.data['stones']]
            preview = LayoutPreview(stones, self.data, embedded=True)
            self.readers.append(preview.save)
            self.host.Child = preview.panel
        except Exception as exc:
            print(traceback.format_exc())
            stack.Children.Add(ui_text(u'Не вдалося побудувати превʼю розкладки. ' + err_text(exc)))

    def plan_and_stones(self, stack, plans):
        # Картка 1: вибір Floor Plan
        main_uid = self.data.get('main')
        chosen_badge = None
        if main_uid:
            p_elem = doc.GetElement(main_uid)
            if p_elem:
                chosen_badge = ui_badge(title(p_elem), 'green', max_width=240)
        p_card = StackPanel()
        p_card.Children.Add(ui_section(u'\uE707', '#007AFF', u'Головний Floor Plan',
            u'Оберіть план поверху, за яким формується Key Plan та привʼязка розгорток стін.', chosen_badge))
        picker = SearchPicker([(title(plan), plan.UniqueId) for plan in plans], self.data.get('main'),
                              self.data.get('plan_search', ''), caption=u'Пошук плану…')
        self.plan_picker = picker
        p_card.Children.Add(picker.root)
        self.readers.append(lambda: self.data.__setitem__('main', picker.value))
        self.readers.append(lambda: self.data.__setitem__('plan_search', picker.search.Text))
        stack.Children.Add(ui_card(p_card))

        # Картка 2: вибір каменю
        selected = self.data.get('stones', [])
        s_card = StackPanel()
        s_card.Children.Add(ui_section(u'\uE71D', '#FF9500', u'Вибір каменю приміщення',
            u'Усі елементи облицювання стін, плінтусів, ніш, порогів та лиштви для цієї кімнати.'))
        status_row = DockPanel()
        status_row.Margin = Thickness(0, 0, 0, 10)
        pick_button = make_button(u'Змінити вибір' if selected else u'Вибрати камінь у Revit', self.pick,
                                  default=not bool(selected), kind=None if selected else 'primary')
        pick_button.ToolTip = u'Вибір елементів каменю рамкою або кліком у Revit на обраному плані. Натисніть Finish після вибору.'
        DockPanel.SetDock(pick_button, Dock.Right)
        status_row.Children.Add(pick_button)
        if selected:
            s_badge = ui_badge(u'Вибрано: {} виробів'.format(len(selected)), 'blue')
        else:
            s_badge = ui_badge(u'Камінь ще не вибрано', 'orange')
        s_badge.HorizontalAlignment = System.Windows.HorizontalAlignment.Left
        status_row.Children.Add(s_badge)
        s_card.Children.Add(status_row)
        names = []
        for ident in selected:
            found = doc.GetElement(ident)
            names.append(stone_label(found) if found is not None else u'Видалений виріб · ' + ident)
        if names:
            summary = ui_text(u'\n'.join(names))
            summary.FontSize, summary.Foreground = 11.5, ui_brush('#636366')
            summary.Margin = Thickness(8)
            s_box = Border()
            s_box.Background = ui_brush('#F9F9FB')
            s_box.BorderBrush = ui_brush('#E5E5EA')
            s_box.BorderThickness = Thickness(1)
            s_box.CornerRadius = CornerRadius(8)
            s_box.Child = scroll_content(summary)
            s_box.MaxHeight = 96
            s_card.Children.Add(s_box)
        else:
            s_card.Children.Add(ui_note(
                u'Натисніть «Вибрати камінь у Revit». Вікно сховається на час вибору; виділіть камінь у моделі та натисніть Finish.',
                'gray'))
        if self.recipe is not None and selected and len(selected) != len(self.recipe['stones']):
            diff = len(selected) - len(self.recipe['stones'])
            if diff > 0:
                hint = u'В еталоні {} виробів, а вибрано {}. Додаткові {} потраплять у Stone Schedule.'.format(len(self.recipe['stones']), len(selected), diff)
            else:
                hint = u'В еталоні {} виробів, а вибрано {}. На наступному кроці для {} виробів еталона буде «Пропустити».'.format(len(self.recipe['stones']), len(selected), -diff)
            note_box = ui_note(hint, 'blue')
            note_box.Margin = Thickness(0, 10, 0, 0)
            s_card.Children.Add(note_box)
        stack.Children.Add(ui_card(s_card))

    def render_mapping(self, stack):
        from System.Windows.Controls import Expander
        sources = [element(s) for s in self.recipe['stones']]
        targets = [element(s) for s in self.data['stones']]
        mapping = self.data['mapping']
        fallback = pair_by_mark([{'uid': x.UniqueId, 'mark': mark(x) or stone_key(x)} for x in sources],
                                [{'uid': x.UniqueId, 'mark': mark(x) or stone_key(x)} for x in targets])
        if not any(mapping.get(x.UniqueId) is not None for x in sources):
            try:
                found, stats = auto_pair_stones(sources, targets)
                self.data['auto_note'] = u''
                self.data['auto_stats'] = stats
            except Exception as exc:
                found = {}
                self.data['auto_note'] = u'Автопідбір за геометрією не спрацював: ' + err_text(exc)
            # Unambiguous role/mark matches take priority
            used = set(fallback.values())
            for x in sources:
                pick = fallback.get(x.UniqueId)
                if not pick:
                    geom_pick = found.get(x.UniqueId)
                    if geom_pick and geom_pick not in used:
                        pick = geom_pick
                        used.add(pick)
                mapping[x.UniqueId] = pick or ''
        else:
            # If any previously unmatched stones now have an unambiguous mark match, resolve them
            used = set(v for v in mapping.values() if v)
            for x in sources:
                if not mapping.get(x.UniqueId):
                    pick = fallback.get(x.UniqueId)
                    if pick and pick not in used:
                        mapping[x.UniqueId] = pick
                        used.add(pick)
        skip = (u'— Пропустити (немає пари) —', '')
        options = [skip] + [(stone_size_label(x), x.UniqueId) for x in targets]
        matched = [x for x in sources if mapping.get(x.UniqueId)]
        unmatched = [x for x in sources if not mapping.get(x.UniqueId)]
        chosen = set(mapping.get(x.UniqueId) for x in matched)
        extras = [x for x in targets if x.UniqueId not in chosen]

        # Верхня картка: показники парування
        def again(sender, args):
            try:
                self.remember()
                self.data['mapping'].clear()
                self.render()
            except Exception as exc:
                self.error.Text = err_text(exc)
        redo = make_button(u'Підібрати знову', again, glyph=u'\uE72C')
        redo.ToolTip = u'Скинути поточні пари та виконати автопідбір заново.'
        dash = StackPanel()
        dash.Children.Add(ui_section(u'\uE8AB', '#AF52DE', u'Парування елементів з еталоном',
            u'Кожному виробу еталона відповідає виріб нового приміщення.', redo))
        kpi = UniformGrid()
        kpi.Rows = 1
        tiles = [ui_stat(len(matched), u'спаровано', 'green'),
                 ui_stat(len(unmatched), u'потребують перевірки' if unmatched else u'без пари',
                         'orange' if unmatched else 'gray'),
                 ui_stat(u'+{}'.format(len(extras)), u'додаткових у Schedule', 'gray')]
        for index, tile in enumerate(tiles):
            tile.Margin = Thickness(0, 0, 8 if index < len(tiles) - 1 else 0, 0)
            kpi.Children.Add(tile)
        dash.Children.Add(kpi)

        if self.data.get('auto_note'):
            warn = ui_note(self.data['auto_note'], 'red')
            warn.Margin = Thickness(0, 10, 0, 0)
            dash.Children.Add(warn)

        if self.data.get('auto_stats'):
            st_exp = Expander()
            ui_apply(st_exp, 'expander', EXPANDER_STYLE_XAML)
            st_exp.Header = u'Технічні деталі автопідбору'
            st_exp.Margin = Thickness(0, 10, 0, 0)
            st_t = ui_text(self.data['auto_stats'])
            st_t.FontSize, st_t.Foreground = 11.5, ui_brush('#8E8E93')
            st_exp.Content = st_t
            dash.Children.Add(st_exp)

        stack.Children.Add(ui_card(dash))

        # Потребують пари
        if unmatched:
            u_card = StackPanel()
            u_card.Children.Add(ui_section(u'\uE7BA', '#FF9500',
                u'Потребують призначення пари ({})'.format(len(unmatched)),
                u'Для цих елементів еталона пару не знайдено автоматично. Оберіть камінь зі списку найсхожіших або залиште «Пропустити».'))
            free = [t for t in targets if t.UniqueId not in chosen]
            for x in unmatched:
                want = stone_dims(x)
                close = sorted(free, key=lambda t: sum(abs(p-q) for p, q in zip(want, stone_dims(t))))
                close_ids = set(t.UniqueId for t in close)
                rest = [t for t in targets if t.UniqueId not in close_ids]
                local = [skip] + [(stone_size_label(t) + u'  (найсхожі за розміром)' if i < 5 else stone_size_label(t), t.UniqueId)
                                  for i, t in enumerate(close + rest)]
                self.field(u_card, x.UniqueId, u'Еталон: ' + stone_size_label(x), mapping.get(x.UniqueId), choices=local, target=mapping)
            stack.Children.Add(ui_card(u_card, tint='orange'))

        # Спаровані вироби - згортається
        m_box = StackPanel()
        for x in matched:
            self.field(m_box, x.UniqueId, u'Еталон: ' + stone_size_label(x), mapping.get(x.UniqueId), choices=options, target=mapping)
        expander = Expander()
        ui_apply(expander, 'expander', EXPANDER_STYLE_XAML)
        expander.Header = u'Автоматично спаровані вироби ({}) — показати й змінити'.format(len(matched))
        expander.IsExpanded = not bool(unmatched) and len(matched) <= 6
        expander.Content = m_box
        stack.Children.Add(ui_card(expander, padding=14))

    def render_capture(self, stack, step):
        if step == 0:
            card = StackPanel()
            card.Children.Add(ui_section(u'\uE80F', '#007AFF', u'Тип і назва еталона',
                u'Еталон читає листи й види відкритої RVT-моделі. Можна зберегти кілька варіантів кожного типу.'))
            self.field(card, 'preset', u'Тип приміщення', self.data['preset'],
                       choices=[(k, k) for k in sorted(PRESETS)] + [(u'Інший тип', 'Custom')])
            self.field(card, 'name', u'Назва еталона · наприклад Guest Bathroom / Shower — B11', self.data['name'])
            stack.Children.Add(ui_card(card))
        elif step == 1:
            card = StackPanel()
            card.Children.Add(ui_section(u'\uE8A5', '#5AC8FA', u'Листи готового комплекту',
                u'Один готовий комплект із поточної моделі. Листи WA з окремими деталями залиште без позначки.'))
            search_host, search, clear = ui_search(u'Пошук листів за назвою або номером')
            search_host.Margin = Thickness(0, 0, 0, 8)
            card.Children.Add(search_host)
            count = ui_text('')
            count.FontSize, count.Foreground = 12, ui_brush('#8E8E93')
            count.Margin = Thickness(2, 0, 0, 8)
            card.Children.Add(count)
            rows = []
            def refresh(sender=None, args=None):
                count.Text = u'Обрано листів: {}'.format(sum(bool(c.IsChecked) for c, ident, text in rows))
            list_box = StackPanel()
            for sheet in sorted(FilteredElementCollector(doc).OfClass(ViewSheet), key=lambda s: s.SheetNumber):
                if sheet.IsPlaceholder:
                    continue
                check = CheckBox()
                name = sheet.SheetNumber + ' — ' + sheet.Name
                check.Content = ui_text(name)
                check.IsChecked = sheet.UniqueId in self.data['selected_sheets']
                check.Margin = Thickness(6, 5, 6, 5)
                AutomationProperties.SetName(check, name)
                check.Checked += refresh
                check.Unchecked += refresh
                rows.append((check, sheet.UniqueId, name))
                list_box.Children.Add(check)
            def filter_rows(sender, args):
                for check, ident, name in rows:
                    check.Visibility = Visibility.Visible if search.Text.lower() in name.lower() else Visibility.Collapsed
            search.TextChanged += filter_rows
            card.Children.Add(list_box)
            self.readers.append(lambda: self.data.__setitem__('selected_sheets', [ident for c, ident, text in rows if c.IsChecked]))
            refresh()
            stack.Children.Add(ui_card(card))
        else:
            views = dict((v.UniqueId, v) for ident in self.data['selected_sheets'] for p, v in placements(element(ident))
                         if isinstance(v, DB.ViewPlan) and v.ViewType == ViewType.FloorPlan)
            self.plan_and_stones(stack, sorted(views.values(), key=title))

    def render_review(self):
        sheets, views = ensure_proposals(self.recipe, self.data)
        lw = None
        if resolve_effective_layout_walls(self.recipe, self.data):
            try:
                lw = layout_wall_plan(self.recipe, self.data)
            except Exception as exc:
                lw = {'error': err_text(exc)}
        lw_ok = bool(lw) and 'error' not in lw
        try:
            area = System.Windows.SystemParameters.WorkArea
            self.win.Height = min(max(self.win.Height, 800.0), max(360, area.Height - 64))
        except Exception:
            pass
        tabs = TabControl()
        tabs.Margin = Thickness(0, 0, 0, 0)
        options = StackPanel()
        sum_badge = ui_badge(u'Разом: {} листів · {} видів'.format(len(sheets), len(views)), 'blue', glyph=False)
        options.Children.Add(ui_section(u'\uE713', '#8E8E93', u'Налаштування створення комплекту',
            u'Опції копіювання оформлення та генерації розгорток стін.', sum_badge))

        def hairline():
            line = Border()
            line.Height = 1
            line.Background = ui_brush('#E5E5EA')
            line.Margin = Thickness(0, 3, 0, 3)
            return line

        for index, (key, caption, tip) in enumerate([
                ('copy_dimensions', u'Розміри (Dimensions)', u'Зняття дуже прискорює створення: не потрібно по черзі відкривати кожен вид.'),
                ('copy_tags', u'Теги (Tags)', u'Теги елементів і приміщень. Тексти, лінії та інше оформлення копіюються як і раніше.')]):
            check = CheckBox()
            check.IsChecked = bool(self.data.get(key, True))
            check.ToolTip = tip
            AutomationProperties.SetName(check, caption)
            options.Children.Add(ui_switch_row(check, caption, tip))
            options.Children.Add(hairline())
            self.readers.append(lambda c=check, k=key: self.data.__setitem__(k, bool(c.IsChecked)))
        lay_check = CheckBox()
        lay_check.IsChecked = bool(resolve_effective_layout_walls(self.recipe, self.data))
        lay_check.ToolTip = u'Для кожної сторони розкладки: вид стіни зверху й вид плінтуса знизу. Вимкніть, щоб стінові листи копіювалися з еталона.'
        AutomationProperties.SetName(lay_check, u'Стіни: чисті види за розкладкою кроку 4')
        lay_check.Click += self.toggle_layout_walls
        auto_1to1, auto_reason = detect_room_1to1_mode(self.recipe, self.data)
        options.Children.Add(ui_switch_row(lay_check,
            u'Перебудувати стіни за розкладкою кроку 4 (Авто-визначення: {})'.format(u'1:1 за еталоном' if auto_1to1 else u'За розкладкою'),
            auto_reason))
        self.readers.append(lambda c=lay_check: self.data.__setitem__('layout_walls', bool(c.IsChecked)))
        if lw is not None and not lw_ok:
            warn = ui_note(u'Режим за розкладкою не застосовано: ' + lw['error'] + u'. Стінові листи — як в еталоні.', 'orange')
            warn.Margin = Thickness(0, 10, 0, 0)
            options.Children.Add(warn)
        elif lw_ok:
            lines = [u'{} — {}  ·  сторони {}'.format(out['number'], out['name'], u', '.join(out['letters'])) for out in lw['outputs']]
            gen = ui_note(u'\n'.join(lines), 'blue', u'Стінові листи за розкладкою (генерація)')
            gen.Margin = Thickness(0, 10, 0, 0)
            options.Children.Add(gen)
            rest = ui_note(u'Решта листів (Title, Key Plan, Stone Schedule, лиштва, пороги, ніша…) — як в еталоні.', 'green')
            rest.Margin = Thickness(0, 8, 0, 0)
            options.Children.Add(rest)
        options_border = ui_card(options, padding=16, gap=10)
        dock = DockPanel()
        DockPanel.SetDock(options_border, Dock.Top)
        dock.Children.Add(options_border)
        dock.Children.Add(tabs)
        self.host.Child = dock
        for kind, items, caption in [('sheet', sheets, u'Листи'), ('view', views, u'Види')]:
            tab = TabItem()
            tab.Header = caption + ' (' + str(len(items)) + ')'
            tab.Padding = Thickness(12, 6, 12, 6)
            stack = StackPanel()
            stack.Margin = Thickness(0, 0, 6, 0)
            tab.Content = scroll_content(stack)
            tabs.Items.Add(tab)
            hint_row = DockPanel()
            hint_row.Margin = Thickness(0, 0, 0, 10)
            propose_btn = make_button(u'Запропонувати вільні назви й номери', self.propose_free)
            propose_btn.ToolTip = u'Автоматично запропонувати вільні номери та назви, що не конфліктують з існуючими.'
            DockPanel.SetDock(propose_btn, Dock.Right)
            hint_row.Children.Add(propose_btn)
            hint_text = ui_text(u'Зніміть прапорець, щоб пропустити елемент. Відредагуйте номер або назву нижче.')
            hint_text.FontSize, hint_text.Foreground = 12, ui_brush('#8E8E93')
            hint_text.VerticalAlignment = VerticalAlignment.Center
            hint_row.Children.Add(hint_text)
            stack.Children.Add(hint_row)
            for obj in items:
                if kind == 'view' and obj.ViewType == ViewType.Legend:
                    legend_note = ui_text(u'Легенда буде спільною: ' + title(obj))
                    legend_note.FontSize, legend_note.Foreground = 12, ui_brush('#8E8E93')
                    legend_note.Margin = Thickness(4, 0, 0, 8)
                    stack.Children.Add(legend_note)
                    continue
                row = self.data['sheets' if kind == 'sheet' else 'views'][obj.UniqueId]
                card = StackPanel()
                stack.Children.Add(ui_card(card, padding=12, gap=8))
                check = CheckBox()
                label = (obj.SheetNumber + ' — ' + obj.Name) if kind == 'sheet' else title(obj)
                required = kind == 'view' and (obj.UniqueId == self.recipe['main'] or isinstance(obj, ViewSchedule))
                if required:
                    label += u' · обов’язковий'
                    check.IsEnabled = False
                check.Content, check.IsChecked = ui_text(label, True), row['include']
                AutomationProperties.SetName(check, label)
                card.Children.Add(check)
                self.readers.append(self.read_check(check, row))
                if kind == 'sheet':
                    if lw_ok and obj.UniqueId in lw['removed']:
                        tag, tint = u'Замінюється листами за розкладкою (список зверху)', '#B25E00'
                    elif is_wall_sheet(obj):
                        tag, tint = u'Стіни: як в еталоні (режим за розкладкою вимкнено або не застосовано)', '#B25E00'
                    else:
                        tag, tint = u'Як в еталоні', '#248A3D'
                    note = ui_text(tag)
                    note.FontSize, note.Foreground = 11.5, ui_brush(tint)
                    note.Margin = Thickness(26, 1, 0, 0)
                    card.Children.Add(note)
                edit = WpfGrid()
                edit.Margin = Thickness(0, 8, 0, 0)
                card.Children.Add(edit)
                columns = [('number', u'Номер', 112), ('name', u'Назва', None)] if kind == 'sheet' else [('name', u'Назва', None)]
                for index, (key, caption, width) in enumerate(columns):
                    column = ColumnDefinition()
                    column.Width = System.Windows.GridLength(width) if width else System.Windows.GridLength(1.0, System.Windows.GridUnitType.Star)
                    edit.ColumnDefinitions.Add(column)
                    cell = StackPanel()
                    cell.Margin = Thickness(0, 0, 8 if key == 'number' else 0, 0)
                    WpfGrid.SetColumn(cell, index)
                    edit.Children.Add(cell)
                    cap = ui_text(caption)
                    cap.FontSize, cap.Foreground = 11, ui_brush('#8E8E93')
                    cap.Margin = Thickness(2, 0, 0, 3)
                    cell.Children.Add(cap)
                    control = TextBox()
                    control.Text = row[key]
                    control.IsEnabled = row['include']
                    control.ToolTip = caption + ': ' + label
                    AutomationProperties.SetName(control, caption + ': ' + label)
                    cell.Children.Add(control)
                    self.readers.append(lambda box=control, field=key, value=row: value.__setitem__(field, box.Text.strip()))
                    def enabled(sender, args, box=control):
                        box.IsEnabled = bool(sender.IsChecked)
                    check.Checked += enabled
                    check.Unchecked += enabled
                status = ui_text('')
                status.Foreground = SolidColorBrush(Color.FromRgb(0xD7,0x00,0x15))
                status.FontSize = 12
                card.Children.Add(status)
                self.row_errors[kind + ':' + obj.UniqueId] = status
        self.show_naming_errors()

    @staticmethod
    def read_check(check, row):
        return lambda: row.__setitem__('include', bool(check.IsChecked))

    def show_naming_errors(self):
        errors = naming_errors(self.recipe, self.data)
        for ident, label in self.row_errors.items():
            label.Text = errors.get(ident, '')
            label.Visibility = Visibility.Visible if label.Text else Visibility.Collapsed
        return errors

    def toggle_layout_walls(self, sender, args):
        try:
            self.data['layout_walls_manual'] = True
            self.collect()
            self.render()
        except Exception as exc:
            self.error.Text = err_text(exc)

    def propose_free(self, sender, args):
        try:
            self.collect()
            sheets, views = active_content(self.recipe, self.data)
            numbers, names = occupied_numbers_and_names()
            for sheet in sheets:
                row = self.data['sheets'][sheet.UniqueId]
                row['number'], row['name'] = free_name(row['number'], numbers), clean_name(row['name']) or 'Sheet'
                numbers.append(row['number'])
            for view in views:
                if view.ViewType != ViewType.Legend:
                    row = self.data['views'][view.UniqueId]
                    row['name'] = free_name(row['name'], names)
                    names.append(row['name'])
            self.store.save(self.data)
            self.error.Text = u'Запропоновано вільні значення. Перевірте їх перед створенням.'
            self.render()
        except Exception as exc:
            self.error.Text = err_text(exc)

    def validate(self):
        step = self.data['step']
        if self.capture:
            if step == 0:
                if not self.data['name'] or not self.data['preset']:
                    fail(u'Оберіть тип і введіть назву еталона.')
            elif step == 1:
                if not self.data['selected_sheets']:
                    fail(u'Позначте листи готового комплекту.')
                views = [v for ident in self.data['selected_sheets'] for p, v in placements(element(ident))]
                if not any(isinstance(v, DB.ViewPlan) and v.ViewType == ViewType.FloorPlan for v in views):
                    fail(u'Серед обраних листів немає головного Floor Plan.')
                schedules = set(v.UniqueId for v in views if isinstance(v, ViewSchedule))
                if len(schedules) < 1:
                    fail(u'Додайте лист з однією Stone Schedule.')
            else:
                self.validate_selection()
                main = self.data['main']
                if main not in set(v.UniqueId for ident in self.data['selected_sheets'] for p, v in placements(element(ident))):
                    fail(u'Оберіть головний план із вибраних листів.')
        elif step == 0:
            self.validate_selection()
            if self.data['main'] == self.recipe['main']:
                fail(u'Оберіть головний план нового приміщення, відмінний від еталона.')
            if set(self.data['stones']) & set(self.recipe['stones']):
                fail(u'Виберіть новий камінь: у виборі є вироби еталона.')
        elif step == 1:
            try:
                validate_mapping(self.recipe['stones'], self.data['stones'], self.data['mapping'])
            except Exception as exc:
                text = unicode(exc)
                if text.startswith('Undecided'):
                    fail(u'Для кожного виробу еталона оберіть пару або «Пропустити». Без вибору: ' + text.split(':')[-1].strip(' .'))
                if text.startswith('At least'):
                    fail(u'Потрібна хоча б одна пара виробів.')
                fail(u'Пари не повинні повторюватись, а новий виріб має бути з обраного каменю.')
        elif step == 2:
            if not self.data['key'] or len(self.data['key']) > 100:
                fail(u'Введіть код комплекту довжиною від 1 до 100 символів.')
            try:
                parse_replacements(self.data['replacements'])
            except Exception as exc:
                fail(u'Перевірте заміни: старе => нове, одна на рядок, без повторів лівої частини. ' + err_text(exc))
        elif step == 3:
            pass
        else:
            errors = self.show_naming_errors()
            if errors:
                fail(errors.get('all') or u'Виправте позначені номери/назви або пропустіть відповідні елементи. Поля збережено.')
            # Validate model references and geometry before a transaction is started.
            prepare_build(self.recipe, self.data)

    def validate_selection(self):
        if not self.data.get('main'):
            fail(u'Оберіть головний план.')
        main = element(self.data['main'])
        if not isinstance(main, DB.ViewPlan) or main.IsTemplate or main.ViewType != ViewType.FloorPlan:
            fail(u'Оберіть доступний Floor Plan.')
        if not self.data['stones']:
            fail(u'Оберіть камінь у Revit.')
        for ident in self.data['stones']:
            if not StoneFilter().AllowElement(element(ident)):
                fail(u'Один із виробів змінився. Повторіть вибір каменю.')


def run_wizard(store, draft, recipe=None, error=''):
    wizard = WorkflowWizard(store, draft, recipe, error)
    while True:
        wizard.win.ShowDialog()
        if wizard.result == 'pick':
            wizard.result = None
            try:
                style_view, keep_cats = None, []
                if recipe is not None:
                    try:
                        # the etalon's own 3D view gives the look; its stones' categories stay unmuted
                        style_view = next((v for v in recipe_content(recipe)[1] if isinstance(v, DB.View3D) and not v.IsPerspective and not v.IsTemplate), None)
                        keep_cats = [id_value(element(u).Category.Id) for u in recipe['stones'] if element(u).Category is not None]
                    except Exception:
                        style_view, keep_cats = None, []
                chosen = pick_stones(element(draft['main']), u'Оберіть камінь цього приміщення та натисніть Finish.', style_view, keep_cats)
                draft['stones'] = [s.UniqueId for s in chosen]
                # Keep valid mappings; remove stale targets after reselection.
                draft['mapping'] = dict((k,v) for k,v in draft['mapping'].items() if v == '' or v in draft['stones'])
                store.save(draft)
                error = ''
            except (Cancelled, OperationCanceledException):
                error = u'Вибір скасовано. Попередній набір каменю збережено.'
            except Exception as exc:
                error = err_text(exc)
            # Те саме вікно показуємо знову (без закриття й повторного створення): позиція й розмір зберігаються.
            wizard.error.Text = error
            wizard.render()
        elif wizard.result == 'ready':
            return draft
        else:
            raise Cancelled()


def run_capture_wizard():
    store = DraftStore()
    draft = store.load()
    run_wizard(store, draft)
    recipe = {'schema': 1, 'id': draft['recipe_id'], 'name': draft['name'], 'preset': draft['preset'],
              'project_uid': doc.ProjectInformation.UniqueId, 'created': now(),
              'sheets': draft['selected_sheets'], 'main': draft['main'], 'stones': draft['stones']}
    write_json(os.path.join(DATA, 'recipe_' + recipe['id'] + '.json'), recipe)
    draft['status'] = 'completed'
    store.save(draft)
    try:
        audit = inspect([element(ident) for ident in recipe['sheets']])
        write_json(os.path.join(DATA, 'audit_' + recipe['id'] + '.json'), audit)
    except Exception as exc:
        print(u'Еталон збережено. Автоматичний аудит не завершено: ' + err_text(exc))
        TaskDialog.Show(u'Еталон збережено', u'Автоматичний аудит не завершено. Його можна повторити кнопкою «Перевірити листи».\n\n' + err_text(exc))
    return recipe


from Autodesk.Revit.Exceptions import RegenerationFailedException, ModificationForbiddenException


def orientation_check(view, subset, stones, transform, notes):
    """Report pairs whose own orientation differs from the rotation used for the whole view:
    these are the stones that appear edge-on, shifted or as stray boxes in the new view."""
    for a, b in zip(subset, stones):
        try:
            if not (isinstance(a, FamilyInstance) and isinstance(b, FamilyInstance)):
                continue
            own = b.GetTransform().Multiply(a.GetTransform().Inverse)
            turn = math.degrees(plane_angle(transform.BasisX, own.BasisX, XYZ.BasisZ))
            turn = (turn + 180.0) % 360.0 - 180.0
            if abs(turn) > 5.0 and abs(abs(turn) - 180.0) > 5.0:
                notes.append(u'Вид «{}»: пара {} → {} повернута на {:.0f}° відносно виду. Перевірте пару на кроці 2.'.format(
                    title(view), stone_label(a), stone_label(b), turn))
        except Exception:
            pass


# ---- CLEAN WALL SHEETS FROM THE LAYOUT ----
WALL_SHEET_RE = re.compile(r'\bWALL(?:\s+"?|\s*")[A-Z]"?(?![A-Za-z0-9])', re.I)
WALL_PHRASE_RE = re.compile(r'\bWALL(?:\s+"?|\s*")[A-Z]"?(?![A-Za-z0-9])(?:\s*(?:AND|&|,)\s*WALL(?:\s+"?|\s*")[A-Z]"?(?![A-Za-z0-9]))*', re.I)
CLEAN_FRONT = 100.0/304.8      # the cut plane of a clean elevation stands 100 mm in front of the stone
CLEAN_CONV = {'v': 1}          # +1: a section looks along -BasisZ (checked on the first view, then remembered)


def is_wall_sheet(sheet):
    return bool(WALL_SHEET_RE.search(sheet.Name or ''))


def _natural(value):
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r'(\d+)', value or '')]


def wall_phrase(letters):
    parts = ['WALL "{}"'.format(l) for l in letters]
    if len(parts) <= 1:
        return ''.join(parts)
    return ', '.join(parts[:-1]) + ' AND ' + parts[-1]


def wall_slots(sheet):
    """(viewport, view) pairs of a sheet that hold plans/elevations: not legends, not schedules."""
    found = []
    for p, v in placements(sheet):
        if isinstance(p, Viewport) and not isinstance(v, ViewSchedule) and v.ViewType != ViewType.Legend:
            found.append((p, v))
    return found


def _next_number(last, taken):
    head, _, tail = last.rpartition('.')
    low = set(x.strip().lower() for x in taken)
    if head and tail.isdigit():
        n = int(tail)
        while True:
            n += 1
            candidate = head + '.' + str(n)
            if candidate.lower() not in low:
                return candidate
    return free_name(last, taken)


def layout_sides(draft):
    """The sides of the step 4 layout with geometry (normal into the room), letters, sheets and flips as saved there."""
    stones = [element(u) for u in draft['stones']]
    prefix = (draft.get('prefix') or u'').strip()
    saved = draft.get('layout') or {}
    items, lay = compute_layout(stones, prefix, int(saved.get('per_sheet', 4) or 4))
    sides = lay['sides']
    if saved.get('sig') == sorted(x.UniqueId for x in stones) and len(saved.get('sides', [])) == len(sides):
        for side, row in zip(sides, saved['sides']):
            if row.get('uids') == list(side['ids']):
                side['letter'], side['sheet'], side['flip'] = row['letter'], row['sheet'], bool(row.get('flip'))
                if side['flip']:
                    side['n'] = (-side['n'][0], -side['n'][1])
    for side in sides:
        side.setdefault('sheet', sheet_name(prefix, side['sheet_index']))
    # place of every side's Elevation marker: the one the user saw in the step 4 preview; when the preview was not
    # opened, the very same placement is computed here
    if saved.get('sig') == sorted(x.UniqueId for x in stones) and len(saved.get('sides', [])) == len(sides):
        for side, row in zip(sides, saved['sides']):
            if row.get('uids') == list(side['ids']) and row.get('marker'):
                side['marker'] = (float(row['marker'][0]), float(row['marker'][1]))
    if any('marker' not in side for side in sides):
        try:
            points = layout_marker_points(items, sides, lay, 1200.0, 800.0)
        except Exception:
            points = {}
        for index, side in enumerate(sides):
            if 'marker' not in side and index in points:
                side['marker'] = points[index]
    return sides


def side_stones(side):
    """(wall stones, base stones) of a layout side."""
    wall, base = [], []
    for uid in side['ids']:
        found = element(uid)
        (base if layout_kind(stone_layout_code(found)) == 'B' else wall).append(found)
    return wall, base


def layout_wall_plan(recipe, draft):
    """Wall sheets generated from the step 4 layout: per layout sheet, one column per side (the wall elevation on top,
    the base below), clean (no tags, no dimensions). The etalon wall sheets (WALL "A" ...) are replaced; every other
    etalon sheet is built as before. Returns {'error': text} when this cannot be done."""
    sheets, views = active_content(recipe, draft)
    wall_sheets = [x for x in sheets if is_wall_sheet(x)]
    if not wall_sheets:
        return {'error': u'серед вибраних листів еталона немає стінових (WALL "A")'}
    kept = [x for x in sheets if not is_wall_sheet(x)]
    placed = set(v.UniqueId for x in kept for p, v in placements(x))
    if recipe['main'] not in placed or not any(isinstance(v, ViewSchedule) and v.UniqueId in placed for v in views):
        return {'error': u'головний план або Stone Schedule стоять лише на стінових листах еталона'}
    sides = layout_sides(draft)
    if not sides:
        return {'error': u'розкладка не містить сторін'}
    groups = {}
    for side in sides:
        groups.setdefault(side['sheet'], []).append(side)
    template = max(wall_sheets, key=lambda x: len(wall_slots(x)))
    pool = sorted([draft['sheets'][x.UniqueId]['number'] for x in wall_sheets], key=_natural)
    top = pool[-1]
    taken = [x.SheetNumber for x in FilteredElementCollector(doc).OfClass(ViewSheet)]
    taken += [draft['sheets'][x.UniqueId]['number'] for x in kept]
    base_name = draft['sheets'][template.UniqueId]['name']
    outputs = []
    for k in sorted(groups, key=_natural):
        items = sorted(groups[k], key=lambda sd: (len(sd['letter']), sd['letter']))
        if pool:
            number = pool.pop(0)
        else:
            number = _next_number(top, taken)
            top = number
        taken.append(number)
        letters = [sd['letter'] for sd in items]
        phrase = wall_phrase(letters)
        if WALL_PHRASE_RE.search(base_name):
            name = WALL_PHRASE_RE.sub(lambda m: phrase, base_name, 1)
        else:
            name = clean_name(base_name + ' - ' + phrase)
        outputs.append({'group': k, 'letters': letters, 'sides': items, 'number': number, 'name': name, 'template': template})
    return {'outputs': outputs, 'removed': set(x.UniqueId for x in wall_sheets), 'template': template}
# ---- /CLEAN WALL SHEETS FROM THE LAYOUT ----


def prepare_build(recipe, draft):
    sheets, views = active_content(recipe, draft)
    layout_walls = None
    if resolve_effective_layout_walls(recipe, draft):
        try:
            layout_walls = layout_wall_plan(recipe, draft)
        except Exception as exc:
            layout_walls = {'error': err_text(exc)}
    if layout_walls and 'error' not in layout_walls:
        # the etalon wall sheets (and the views only they hold) are replaced by the layout sheets
        sheets = [x for x in sheets if x.UniqueId not in layout_walls['removed']]
        placed_views = set(v.UniqueId for x in sheets for p, v in placements(x))
        views = [v for v in views if v.UniqueId in placed_views]
    errors = naming_errors(recipe, draft)
    if errors:
        fail(u'Перевірте номери й назви на кроці 4. ' + '\n'.join(errors.values()))
    source_main = element(recipe['main'])
    target_main = element(draft['main'])
    if not isinstance(target_main, DB.ViewPlan) or target_main.IsTemplate or target_main.ViewType != ViewType.FloorPlan or target_main.Id == source_main.Id:
        fail(u'Поверніться до кроку 1 та оберіть новий Floor Plan.')
    pair_uids, skipped_uids, extra_uids = validate_mapping(recipe['stones'], draft['stones'], draft['mapping'])
    sources = [element(s) for s in recipe['stones'] if s in pair_uids]
    skipped = [element(s) for s in skipped_uids]
    extras = [element(s) for s in extra_uids]
    targets = [element(s) for s in draft['stones']]
    mapping = dict((k, element(v)) for k,v in pair_uids.items())
    if not draft['key'] or len(draft['key']) > 100:
        fail(u'Введіть код комплекту на кроці 3.')
    reused = {}
    for target in targets:
        if not StoneFilter().AllowElement(target):
            fail(u'Вибраний камінь змінився. Повторіть вибір на кроці 1.')
        parameter = target.get_Parameter(SET_GUID)
        if parameter and parameter.AsString() and parameter.AsString() != draft['key']:
            reused[parameter.AsString()] = reused.get(parameter.AsString(), 0) + 1     # the same stones may go into another set
    blockers, cut_by_range = main_plan_blockers(target_main, targets)
    if blockers:
        fail(u'Головний план не показує весь обраний камінь не через View Range (приховано у виді, вимкнено категорію, '
             u'Phase / фільтр або робочий набір): {}. На кроці 1 перевірте план і вибір виробів.'.format(
                 u', '.join(stone_label(b) for b in blockers[:5]) + (u' …' if len(blockers) > 5 else u'')))
    jobs, no_stone_views, pair_notes = [], [], []
    if cut_by_range:
        pair_notes.append(u'Головний план обрізає View Range-ом {} з {} каменів. Це не завадило: у нових планах View Range розширено до каменю.'.format(
            len(cut_by_range), len(targets)))
    for view in views:
        if isinstance(view, ViewSchedule) or view.ViewType == ViewType.Legend:
            continue
        if (not (isinstance(view, DB.ViewPlan) and view.ViewType in (ViewType.FloorPlan, ViewType.CeilingPlan)) and
                not (isinstance(view, DB.View3D) and not view.IsPerspective) and not is_section_like(view)):
            fail(u'Тип виду «{}» ({}) не підтримується: доступні плани, 3D, розрізи, фасади й деталі. Пропустіть його у вкладці «Види» або змініть еталон.'.format(title(view), view.ViewType))
        subset = visible_stones(view, sources)
        if not subset:
            if view.UniqueId == recipe['main']:
                fail(u'Головний план еталона не показує жодного парного каменю. Перевірте пари.')
            no_stone_views.append(view)
            continue
        stones = [mapping[s.UniqueId] for s in subset]
        transform = area_transform(subset, stones, source_main, target_main)
        orientation_check(view, subset, stones, transform, pair_notes)
        jobs.append([view, None, subset, stones, transform])
    return {'layout_walls': layout_walls, 'sheets': sheets, 'views': views, 'source_main': source_main, 'target_main': target_main,
            'sources': sources, 'targets': targets, 'mapping': mapping, 'jobs': jobs,
            'skipped': skipped, 'extras': extras, 'no_stone_views': no_stone_views, 'pair_notes': pair_notes,
            'pairs': text_pairs(recipe, draft), 'reused': reused}


def recover_item(kind, source, row, exception, can_skip, store, draft):
    """Called only after the failed unit's SubTransaction has rolled back."""
    win, panel, buttons = window(u'Не вдалося створити ' + (u'лист' if kind == 'sheet' else u'вид'),
                                 u'Попередні кроки збережено. Виправте поля й повторіть цей елемент або зупиніть створення.')
    win.Width, win.Height = 740, 640
    fit_window(win)
    stack = StackPanel()
    panel.Children.Add(scroll_content(ui_card(stack, 16, gap=0)))
    stack.Children.Add(ui_text(title(source), True))
    detail = TextBox()
    detail.Text = err_text(exception)
    detail.IsReadOnly, detail.AcceptsReturn, detail.TextWrapping = True, True, TextWrapping.Wrap
    detail.Height, detail.Margin = 230, Thickness(0, 8, 0, 8)
    detail.VerticalScrollBarVisibility = ScrollBarVisibility.Auto
    AutomationProperties.SetName(detail, u'Помилка Revit')
    stack.Children.Add(detail)
    controls = {}
    specs = [('number', u'Новий номер'), ('name', u'Нова назва')] if kind == 'sheet' else [('name', u'Нова назва')]
    for key, caption in specs:
        label, control = Label(), TextBox()
        label.Content, label.Target, control.Text = caption, control, row[key]
        AutomationProperties.SetName(control, caption)
        stack.Children.Add(label)
        stack.Children.Add(control)
        controls[key] = control
    error = ui_text('')
    error.Margin = Thickness(0, 8, 0, 0)
    error.Foreground = SolidColorBrush(Color.FromRgb(0xD7,0x00,0x15))
    stack.Children.Add(error)
    if not can_skip:
        stack.Children.Add(ui_text(u'Цей елемент потрібен для головного плану або Stone Schedule. Його не можна пропустити.'))
    else:
        stack.Children.Add(ui_text(u'Пропуск буде записано у звіті. Комплект залишиться чернеткою.'))
        stack.Children.Add(ui_text(u'«Пропустити всі наступні помилки» — більше не зупинятись: усі невдалі елементи потраплять у підсумковий звіт, який ви підтвердите або відхилите один раз.'))
    result = {'action': 'stop'}
    def save_fields():
        for key, control in controls.items():
            row[key] = control.Text.strip()
        store.save(draft)
    def accept(action):
        def handler(sender, args):
            try:
                save_fields()
                if action == 'retry':
                    if kind == 'sheet':
                        issue = name_error(row['number'], [s.SheetNumber for s in FilteredElementCollector(doc).OfClass(ViewSheet)]) or name_error(row['name'])
                    else:
                        issue = name_error(row['name'], [title(v) for v in FilteredElementCollector(doc).OfClass(View) if not isinstance(v, ViewSheet)])
                    if issue:
                        error.Text = issue
                        return
                result['action'] = action
                win.Close()
            except Exception as exc:
                error.Text = err_text(exc)
        return handler
    def closing(sender, args):
        try:
            save_fields()
        except Exception as exc:
            args.Cancel = True
            error.Text = err_text(exc)
    win.Closing += closing
    button(buttons.Tag, u'Зупинити й відкотити', accept('stop'), cancel=True, kind='danger').Margin = Thickness(0)
    if can_skip:
        button(buttons, u'Пропустити всі наступні', accept('skip_all'))
        button(buttons, u'Пропустити ' + (u'лист' if kind == 'sheet' else u'вид'), accept('skip'))
    button(buttons, u'Повторити', accept('retry'), default=True, kind='primary')
    if PROGRESS is not None:
        PROGRESS.hide()
    waited = _time.time()
    try:
        win.ShowDialog()
    finally:
        STAGE.dialog += _time.time() - waited
        if PROGRESS is not None:
            PROGRESS.show()
    return result['action']


def run_unit(kind, source, row, operation, can_skip, store, draft, notes, omissions):
    started, dialog_before = _time.time(), STAGE.dialog
    try:
        return _run_unit(kind, source, row, operation, can_skip, store, draft, notes, omissions)
    finally:
        STAGE.units.append((kind, title(source), _time.time() - started - (STAGE.dialog - dialog_before)))


def _run_unit(kind, source, row, operation, can_skip, store, draft, notes, omissions):
    """Commit one unit, or roll it back before correction/skip/stop. No partial unit survives."""
    while True:
        sub = SubTransaction(doc)
        note_count, omission_count = len(notes), len(omissions)
        failure = None
        try:
            sub.Start()
            result = operation()
            doc.Regenerate()
            if sub.Commit() != TransactionStatus.Committed:
                fail(u'Revit відкотив цей елемент.')
            return result
        except Exception as exc:
            failure = exc
            if sub.GetStatus() == TransactionStatus.Started:
                sub.RollBack()
            del notes[note_count:]
            del omissions[omission_count:]
            # A regeneration/document failure poisons the parent transaction: do not offer retry.
            if isinstance(exc, (RegenerationFailedException, ModificationForbiddenException)):
                raise
            if doc.IsReadOnly:
                raise
        finally:
            sub.Dispose()
        if AUTO_SKIP['on'] and can_skip:
            action = 'skip'
        else:
            action = recover_item(kind, source, row, failure, can_skip, store, draft)
            if action == 'skip_all' and can_skip:
                AUTO_SKIP['on'] = True
                action = 'skip'
        if action == 'retry':
            continue
        if action == 'skip' and can_skip:
            row['include'] = False
            store.save(draft)
            omissions.append(u'Пропущено {} «{}»: {}'.format(u'лист' if kind == 'sheet' else u'вид', title(source), err_text(failure)))
            return None
        raise Cancelled()


def place_package_sheet(source_sheet, row, pairs, view_map, schedules, notes, omissions):
    copier = SheetDuplicator(doc)
    data = copier.duplicate_one(source_sheet, {'number': row['number'], 'name': row['name']},
                 {'with_views': False, 'sheet_parameters': True, 'titleblock_parameters': True,
                  'sheet_annotations': True, 'copy_revisions': False})
    notes.extend(data['notes'])
    target_sheet = doc.GetElement(revit_id(data['target_id']))
    replace_owned_text(target_sheet, pairs, notes)
    copy_strings(source_sheet, target_sheet, pairs, notes)
    apply_sheet_params(target_sheet, notes)
    ports = []
    for placement, view in placements(source_sheet):
        if isinstance(placement, Viewport):
            target_view = view_map.get(view.UniqueId)
            if target_view is None:
                omissions.append(u'{}: пропущено viewport «{}». Перевірте тексти й посилання на цей вид.'.format(target_sheet.SheetNumber, title(view)))
                continue
            if not Viewport.CanAddViewToSheet(doc, target_sheet.Id, target_view.Id):
                fail(u'Вид не можна розмістити: ' + title(target_view))
            port = Viewport.Create(doc, target_sheet.Id, target_view.Id, placement.GetBoxCenter())
            port.ChangeTypeId(placement.GetTypeId())
            port.Rotation = placement.Rotation
            ports.append((port, placement, target_view))
        elif view.UniqueId in schedules:
            ScheduleSheetInstance.Create(doc, target_sheet.Id, schedules[view.UniqueId].Id, placement.Point)
    if ports:
        # one regeneration per sheet instead of one per viewport (box centres are absolute, so order does not matter)
        doc.Regenerate()
        for port, placement, target_view in ports:
            port.SetBoxCenter(placement.GetBoxCenter())
            if hasattr(port, 'LabelOffset'):
                port.LabelOffset, port.LabelLineLength = placement.LabelOffset, placement.LabelLineLength
            else:
                notes.append(u'{} / {}: у Revit 2020 перевірте положення та довжину підпису viewport.'.format(target_sheet.SheetNumber, title(target_view)))
    for i, (port, old, view) in enumerate(ports):
        port.get_Parameter(BuiltInParameter.VIEWPORT_DETAIL_NUMBER).Set('RSB-TEMP-' + str(i))
    for port, old, view in ports:
        parameter = old.get_Parameter(BuiltInParameter.VIEWPORT_DETAIL_NUMBER)
        if parameter and parameter.AsString():
            port.get_Parameter(BuiltInParameter.VIEWPORT_DETAIL_NUMBER).Set(parameter.AsString())
    return target_sheet


def _clean_box(side, stones, conv, span=None):
    """Crop box of an elevation of `side` seen from the room: x along the wall, y up, depth behind the cut plane."""
    n = side['n']
    nrm = XYZ(n[0], n[1], 0.0).Normalize()
    tr = Transform.Identity
    tr.BasisZ = nrm.Multiply(conv)
    tr.BasisY = XYZ.BasisZ
    tr.BasisX = tr.BasisY.CrossProduct(tr.BasisZ)
    tr.Origin = XYZ(side['c'][0]/_MM, side['c'][1]/_MM, 0.0)
    low, high = bounds(stones, tr.Inverse)
    near = high.Z if conv > 0 else -low.Z          # the face nearest to the viewer, along the room normal
    tr.Origin = tr.Origin.Add(nrm.Multiply(near + CLEAN_FRONT))
    low, high = bounds(stones, tr.Inverse)
    if span:
        # the wall and its base are drawn over the same width, so they line up on the sheet
        s_low, s_high = bounds(span, tr.Inverse)
        low = XYZ(min(low.X, s_low.X), low.Y, low.Z)
        high = XYZ(max(high.X, s_high.X), high.Y, high.Z)
    m, depth = 150.0/_MM, 50.0/_MM
    box = DB.BoundingBoxXYZ()
    box.Transform = tr
    if conv > 0:
        box.Min, box.Max = XYZ(low.X - m, low.Y - m, low.Z - depth), XYZ(high.X + m, high.Y + m, 0.0)
    else:
        box.Min, box.Max = XYZ(low.X - m, low.Y - m, 0.0), XYZ(high.X + m, high.Y + m, high.Z + depth)
    return box


def create_clean_view(side, stones, name, label, style_view, span=None, hide_marker=False):
    """Elevation of one side of the layout from inside the room, only `stones`; no tags, no dimensions."""
    type_id = None
    elev_hint = None
    if style_view is not None:
        kind = doc.GetElement(style_view.GetTypeId())
        if getattr(kind, 'ViewFamily', None) == DB.ViewFamily.Section:
            type_id = kind.Id
        elif getattr(kind, 'ViewFamily', None) == DB.ViewFamily.Elevation:
            elev_hint = kind.Id
    if type_id is None:
        found = [t for t in FilteredElementCollector(doc).OfClass(DB.ViewFamilyType) if t.ViewFamily == DB.ViewFamily.Section]
        if not found:
            fail(u'У проєкті немає типу виду Section.')
        type_id = found[0].Id
    n = side['n']
    view = None
    for attempt in (0, 1):
        conv = CLEAN_CONV['v'] if attempt == 0 else -CLEAN_CONV['v']
        view = DB.ViewSection.CreateSection(doc, type_id, _clean_box(side, stones, conv, span))
        doc.Regenerate()
        look = view.ViewDirection
        if look.X*n[0] + look.Y*n[1] > 0:           # ViewDirection points to the viewer: viewer inside the room, looking at the wall
            CLEAN_CONV['v'] = conv
            break
        doc.Delete(view.Id)
        view = None
    if view is None:
        fail(u'Не вдалося повернути вид до сторони {}.'.format(side['letter']))
    upgraded = upgrade_to_elevation(view, elev_hint, side.get('marker'))
    if upgraded is not None:
        view = upgraded
        if hide_marker:
            hide_last_marker()
    if style_view is not None:
        if view.ViewType == ViewType.Elevation:
            configure_view_soft(style_view, view)
        else:
            configure_view(style_view, view)
    view.Name = name
    dest = view.get_Parameter(BuiltInParameter.VIEW_DESCRIPTION)
    if dest and not dest.IsReadOnly:
        dest.Set(label)
    try:
        view.CropBoxActive, view.CropBoxVisible = True, False
    except Exception:
        pass
    isolate_stones(view, stones)
    return view


def clean_style(template):
    """Viewport types and appearance for the wall (top) and base (bottom) views: taken from the template wall sheet,
    where the upper viewports hold wall elevations and the lower ones the base."""
    slots = sorted(wall_slots(template), key=lambda pv: -pv[0].GetBoxCenter().Y)
    top = slots[0] if slots else None
    low = slots[-1] if slots else None
    def view_of(pv):
        return pv[1] if pv is not None and is_section_like(pv[1]) else None
    def type_of(pv):
        return pv[0].GetTypeId() if pv is not None else None
    return {'wall_view': view_of(top), 'base_view': view_of(low), 'wall_type': type_of(top), 'base_type': type_of(low)}


def _add_port(sheet, view, type_id, center):
    if not Viewport.CanAddViewToSheet(doc, sheet.Id, view.Id):
        fail(u'Вид не можна розмістити: ' + title(view))
    port = Viewport.Create(doc, sheet.Id, view.Id, center)
    if type_id is not None:
        port.ChangeTypeId(type_id)
    doc.Regenerate()
    return port


def place_clean_sheet(template, row, columns, style, pairs, view_map, schedules, notes, omissions):
    """A wall sheet of the layout: title block, annotations and legends come from the template wall sheet of the etalon;
    one column per side: wall elevation on top, base below. The group is centred in the area the template's views use."""
    copier = SheetDuplicator(doc)
    data = copier.duplicate_one(template, {'number': row['number'], 'name': row['name']},
                 {'with_views': False, 'sheet_parameters': True, 'titleblock_parameters': True,
                  'sheet_annotations': True, 'copy_revisions': False})
    notes.extend(data['notes'])
    sheet = doc.GetElement(revit_id(data['target_id']))
    replace_owned_text(sheet, pairs, notes)
    copy_strings(template, sheet, pairs, notes)
    apply_sheet_params(sheet, notes)
    for placement, view in placements(template):
        if isinstance(placement, Viewport):
            if view.ViewType == ViewType.Legend and view_map.get(view.UniqueId) is not None:
                port = Viewport.Create(doc, sheet.Id, view_map[view.UniqueId].Id, placement.GetBoxCenter())
                port.ChangeTypeId(placement.GetTypeId())
        elif view.UniqueId in schedules:
            ScheduleSheetInstance.Create(doc, sheet.Id, schedules[view.UniqueId].Id, placement.Point)
    def body(port):
        return outline_rect(port.GetBoxOutline())
    area = [port_box(p) for p, v in wall_slots(template)]
    x0, y0 = min(b[0] for b in area), min(b[1] for b in area)
    x1, y1 = max(b[2] for b in area), max(b[3] for b in area)
    template_bodies = [body(p) for p, v in wall_slots(template)]
    top_y = max(b[3] for b in template_bodies)
    gap_y = template_stack_gap(template_bodies)
    if gap_y is None:
        gap_y = 0.35
    mid = XYZ((x0 + x1)/2.0, (y0 + y1)/2.0, 0.0)
    ports = []
    for wall_view, base_view in columns:
        ports.append((_add_port(sheet, wall_view, style['wall_type'], mid) if wall_view is not None else None,
                      _add_port(sheet, base_view, style['base_type'], mid) if base_view is not None else None))
    def size(port):
        b = port_box(port)
        return b[2] - b[0], b[3] - b[1]
    gap = 0.2
    live = [col for col in ports if any(p is not None for p in col)]
    widths = [max(size(p)[0] for p in col if p is not None) for col in live]
    total = sum(widths) + gap*max(0, len(widths) - 1)
    if total > (x1 - x0) + 1e-6:
        omissions.append(u'{}: види не вміщуються по ширині ({:.0f} мм при {:.0f} мм області шаблону). Зменште «Макс. видів на лист» на кроці 4.'.format(
            sheet.SheetNumber, total*304.8, (x1 - x0)*304.8))
    left = x0 if total > (x1 - x0) else mid.X - total/2.0
    # walls hang from the top edge of the template's views; the base row sits one template gap under the lowest wall,
    # so every base is right below its wall (as on the etalon) and the bases of one sheet stand on one line
    wall_h = max([body(col[0])[3] - body(col[0])[1] for col in live if col[0] is not None] or [0.0])
    base_h = max([body(col[1])[3] - body(col[1])[1] for col in live if col[1] is not None] or [0.0])
    row_top = {0: top_y, 1: top_y - wall_h - gap_y}
    # Clamp: ensure the bottom of the base row never goes below y0 (the template's lower boundary).
    # If the wall pushes it too far down, pull it up to keep the base inside the drawing area.
    if base_h > 0:
        min_base_top = y0 + base_h  # lowest allowed top-of-base = y0 + its own height
        if row_top[1] < min_base_top:
            row_top[1] = min_base_top
    cursor = left
    for col, width in zip(live, widths):
        for r, port in enumerate(col):
            if port is None:
                continue
            b = body(port)
            have = XYZ((b[0] + b[2])/2.0, (b[1] + b[3])/2.0, 0.0)
            want = XYZ(cursor + width/2.0, row_top[r] - (b[3] - b[1])/2.0, 0.0)
            c = port.GetBoxCenter()

            port.SetBoxCenter(XYZ(c.X + want.X - have.X, c.Y + want.Y - have.Y, c.Z))
            if row_top[r] - (b[3] - b[1]) < y0 - 1e-6:
                omissions.append(u'{}: вид «{}» виходить за нижню межу області шаблону.'.format(sheet.SheetNumber, title(doc.GetElement(port.ViewId))))
        cursor += width + gap
    return sheet


def template_stack_gap(rects):
    """Vertical gap between a view and the view right under it in the etalon sheet (median over the stacked pairs)."""
    gaps = []
    for a in rects:
        found = None
        for b in rects:
            if b is a:
                continue
            below = a[1] - b[3]
            overlap = min(a[2], b[2]) - max(a[0], b[0])
            if below >= -1e-6 and below < 3.0 and overlap > 0.3*min(a[2] - a[0], b[2] - b[0]):
                found = below if found is None else min(found, below)
        if found is not None:
            gaps.append(found)
    if not gaps:
        return None
    gaps.sort()
    return gaps[len(gaps)//2]


def sheet_can_skip(source, remaining, required):
    others = set(v.UniqueId for sheet in remaining if sheet.UniqueId != source.UniqueId for p,v in placements(sheet))
    return required.issubset(others)


def rebuild_dimensions(dim_jobs, kept, mapping, pairs, notes, omissions):
    """Revit reports AreReferencesAvailable=false for views that were never opened. Each new view is
    activated outside any open Transaction, and its dimensions are built in their own Transaction."""
    if not dim_jobs:
        return
    try:
        original = uidoc.ActiveView
    except Exception:
        original = None
    for number, (source, target, subset, tr, copies, items) in enumerate(dim_jobs):
        if source.UniqueId not in kept or not target.IsValidObject:
            continue
        if PROGRESS is not None:
            PROGRESS.checkpoint()
            PROGRESS.stage(u'Розміри: вид {} з {}'.format(number + 1, len(dim_jobs)),
                           u'Відкриваю вид «{}» і будую розміри. Revit перемикає вид — це може зайняти час.'.format(title(target)))
        try:
            uidoc.ActiveView = target
        except Exception as exc:
            notes.append(u'Не вдалося відкрити вид «{}» перед створенням розмірів: {}. '
                         u'Прив’язки розмірів можуть бути недоступні.'.format(title(target), err_text(exc)))
        transaction = Transaction(doc, 'Rebuild dimensions')
        note_start, omission_start = len(notes), len(omissions)
        try:
            transaction.Start()
            failures = transaction.GetFailureHandlingOptions()
            failures.SetFailuresPreprocessor(SheetFailuresPreprocessor(notes))
            failures.SetClearAfterRollback(True)
            transaction.SetFailureHandlingOptions(failures)
            doc.Regenerate()
            copy_annotations(source, target, subset, mapping, tr, pairs, notes, omissions, 'dims', items, copies)
            doc.Regenerate()
            if transaction.Commit() != TransactionStatus.Committed:
                fail(u'Revit відкотив розміри виду ' + title(target))
        except (Cancelled, OperationCanceledException):
            raise
        except Exception as exc:
            # Розміри одного виду не повинні валити весь комплект: ця транзакція вже відкотилась окремо.
            revit_msgs = [n for n in notes[note_start:] if n]
            del omissions[omission_start:]
            omissions.append(u'Розміри не створено у виді «{}»: {}{} Решту виду й комплект збережено; розміри додайте вручну.'.format(
                title(target), err_text(exc),
                (u' Повідомлення Revit: ' + u' | '.join(revit_msgs[-3:])) if revit_msgs else u''))
        finally:
            if transaction.GetStatus() == TransactionStatus.Started:
                transaction.RollBack()
            transaction.Dispose()
    if original is not None:
        try:
            uidoc.ActiveView = original
        except Exception:
            pass


def execute_build(recipe, draft, store, plan):
    global PROGRESS
    sheets, all_views, jobs = plan['sheets'], plan['views'], plan['jobs']
    source_main, target_main = plan['source_main'], plan['target_main']
    sources, targets, mapping = plan['sources'], plan['targets'], plan['mapping']
    skipped, extras = plan.get('skipped', []), plan.get('extras', [])
    pairs, set_id = plan['pairs'], draft['key']
    view_map, schedules = {}, {}
    group = TransactionGroup(doc, 'Room Set Builder: ' + set_id)
    transaction = None
    notes, omissions, created_sheets = [], [], []
    dim_jobs = []
    lw = plan.get('layout_walls')
    if lw and 'error' in lw:
        omissions.append(u'Чисті види за розкладкою не застосовано: ' + lw['error'] + u'. Стінові листи створено як в еталоні.')
        lw = None
    clean_outputs = lw['outputs'] if lw else []
    replaced = set(lw['removed']) if lw else set()
    clean_count = sum(1 for out in clean_outputs for side in out['sides'] for part in side_stones(side) if part)
    if lw:
        notes.append(u'Стінові листи ({}) створено з розкладки кроку 4: чисті види сторін (стіна зверху, плінтус знизу) без розмірів і тегів. Листи WALL з еталона замінено.'.format(len(clean_outputs)))
    if any(is_section_like(j[0]) for j in jobs):
        notes.append(u'Розрізи й фасади створено за орієнтацією еталона; рамка обрізання повторює відступи еталона навколо каменю. Перевірте розміри, позначки та посилання на розрізи.')
    notes.append(u'Оформлення видів скопійовано без призначення вихідного View Template; crop за новим каменем із запасом 150 мм.')
    all_source_sheets, all_source_views = recipe_content(recipe)
    for sheet in all_source_sheets:
        if sheet.UniqueId not in set(s.UniqueId for s in sheets) and sheet.UniqueId not in replaced:
            omissions.append(u'Пропущено лист за вибором: {} — {}. Перевірте тексти з посиланнями на нього.'.format(sheet.SheetNumber, sheet.Name))
    for view in all_source_views:
        if view.ViewType != ViewType.Legend and not draft['views'].get(view.UniqueId, {}).get('include', True):
            omissions.append(u'Пропущено вид за вибором: ' + title(view))
    for view in plan.get('no_stone_views', []):
        omissions.append(u'Пропущено вид без парного каменю (його вироби не входять до вибраних на плані): ' + title(view) + u'. Viewport на листі не створено.')
    for text in plan.get('pair_notes', []):
        omissions.append(text)
    for old_code, count in sorted(plan.get('reused', {}).items()):
        omissions.append(u'{} виробів уже були в комплекті {}: код замінено на {}. Stone Schedule і вирівнювання комплекту {} більше не бачать ці вироби.'.format(count, old_code, draft['key'], old_code))
    if skipped:
        omissions.append(u'Вироби еталона без пари ({}): {}. Їхні позначки, розміри й лінії в нових видах не створено.'.format(len(skipped), u', '.join(stone_label(x) for x in skipped[:12]) + (u' …' if len(skipped) > 12 else u'')))
    if extras:
        omissions.append(u'Додаткові вироби ({}): {}. Вони є лише в Stone Schedule: в еталоні таких виробів немає, тому у види їх не додано.'.format(len(extras), u', '.join(stone_label(x) for x in extras[:12]) + (u' …' if len(extras) > 12 else u'')))
    for source in sources:
        a, b = bounds([source])
        c, d = bounds([mapping[source.UniqueId]], stone_transform(source, mapping[source.UniqueId]).Inverse)
        if a.DistanceTo(c) > 1/304.8 or b.DistanceTo(d) > 1/304.8:
            omissions.append(u'{} → {}: змінились габарити. Перевірте вільні позначення кромок, тексти й лінії.'.format(stone_key(source), stone_key(mapping[source.UniqueId])))
    report_path = os.path.join(DATA, 'build_' + now() + '_' + str(uuid.uuid4())[:8] + '.json')
    report = {'version': VERSION, 'package': set_id, 'recipe': recipe['id'], 'status': 'building', 'report_path': report_path, 'project_uid': doc.ProjectInformation.UniqueId,
              'mapping': dict((k, v.UniqueId) for k, v in mapping.items()), 'extras': [x.UniqueId for x in extras],
              'notes': notes, 'omissions': omissions, 'sheets': []}
    write_json(report_path, report)
    try:
        schedule_count = sum(1 for v in all_views if isinstance(v, ViewSchedule))
        AUTO_SKIP['on'] = False
        COPY['dimensions'], COPY['tags'] = bool(draft.get('copy_dimensions', True)), bool(draft.get('copy_tags', True))
        COPY['layout_walls'] = bool(resolve_effective_layout_walls(recipe, draft))
        COPY['recipe_stone_uids'] = set(recipe.get('stones') or [])
        COPY['shared_caches'] = {}
        SHEET_PARAMS.clear()
        SHEET_PARAMS.update(dict((k, v) for k, v in (draft.get('sheet_params') or {}).items() if v))
        STAGE.__init__()
        STAGE.mark(u'Підготовка')
        PROGRESS = BuildProgress(len(jobs) + schedule_count + len(sheets) + clean_count + len(clean_outputs) + 3)
        PROGRESS.stage(u'Підготовка', u'Відкриваю транзакцію Revit і записую код комплекту у {} виробів…'.format(len(targets)))
        group.Start()
        transaction = Transaction(doc, 'Generate fabrication package')
        transaction.Start()
        failures = transaction.GetFailureHandlingOptions()
        failures.SetFailuresPreprocessor(SheetFailuresPreprocessor(notes))
        failures.SetClearAfterRollback(True)
        transaction.SetFailureHandlingOptions(failures)
        parameter_id = bind_set_parameter(targets)
        for target in targets:
            parameter = target.get_Parameter(SET_GUID)
            if parameter is None or parameter.IsReadOnly or not parameter.Set(set_id):
                fail(u'Не вдалося записати код комплекту у ' + stone_label(target))
        STAGE.mark(u'Види')
        ELEV['host'], ELEV['made'], ELEV['failed'], ELEV['off_plan'] = target_main, 0, 0, 0
        del ELEV['errors'][:]
        for job_number, job in enumerate(jobs):
            source, unused, subset, stones, tr = job
            row = draft['views'][source.UniqueId]
            holder = {}
            PROGRESS.checkpoint()
            PROGRESS.stage(u'Види: {} з {}'.format(job_number + 1, len(jobs)), u'{}\n→ {}'.format(title(source), row['name']))
            def make_view():
                if (source.UniqueId == source_main.UniqueId and draft.get('reuse_main', True) and not view_on_sheet(target_main)):
                    # the key plan is the plan given in step 1: it is used as it is (no rotated copy, no isolation)
                    notes.append(u'Кей-план: використано ваш головний план «{}» без змін; нову копію не створено.'.format(title(target_main)))
                    return target_main
                progress_note(u'Створення виду «{}»…'.format(row['name']))
                t0 = _time.time()
                target = create_view(source, subset, stones, target_main, tr, row['name'])
                STAGE.add(u'створення геометрії видів', _time.time() - t0)
                progress_note(u'Копіювання текстів і анотацій виду «{}»…'.format(row['name']))
                t0 = _time.time()
                copy_strings(source, target, pairs, notes)
                items = []
                holder['copies'] = copy_annotations(source, target, subset, mapping, tr, pairs, notes, omissions, 'main', items)
                STAGE.add(u'копіювання текстів і анотацій', _time.time() - t0)
                holder['items'] = items
                return target
            target = run_unit('view', source, row, make_view, source.UniqueId != source_main.UniqueId, store, draft, notes, omissions)
            PROGRESS.advance()
            if target is not None:
                job[1] = target
                view_map[source.UniqueId] = target
                if source.UniqueId == source_main.UniqueId and isinstance(target, DB.ViewPlan):
                    ELEV['host'] = target
                if holder.get('items'):
                    dim_jobs.append((source, target, subset, tr, holder.get('copies') or {}, holder['items']))
        STAGE.mark(u'Специфікації')
        for view in all_views:
            if isinstance(view, ViewSchedule):
                row = draft['views'][view.UniqueId]
                PROGRESS.checkpoint()
                PROGRESS.stage(u'Специфікація каменю', title(view))
                schedules[view.UniqueId] = run_unit('view', view, row,
                    lambda: clone_schedule(view, row['name'], set_id, parameter_id, targets), False, store, draft, notes, omissions)
                notes.append(u'Stone Schedule перевірено: склад точно відповідає вибраному каменю.')
                PROGRESS.advance()
            elif view.ViewType == ViewType.Legend:
                view_map[view.UniqueId] = view
        clean_views = []
        wall_refs = []
        if clean_outputs:
            STAGE.mark(u'Чисті види стін')
            occupied_names = [title(v) for v in FilteredElementCollector(doc).OfClass(View) if not isinstance(v, ViewSheet)]
            occupied_names += [r['name'] for r in draft['views'].values()]
            style = clean_style(lw['template'])
            for out in clean_outputs:
                columns = []
                for side in out['sides']:
                    wall_stones, base_stones = side_stones(side)
                    span_all = list(wall_stones) + list(base_stones)
                    if not base_stones:
                        omissions.append(u'Сторона WALL "{}": плінтус (B) не знайдено серед виробів сторони. Перевірте коди каменів і площину плінтуса.'.format(side['letter']))
                    pair = []
                    for part, suffix, look in ((wall_stones, u'', style['wall_view']), (base_stones, u' BASE', style['base_view'])):
                        if not part:
                            pair.append(None)
                            continue
                        vname = free_name(clean_name(u'{} - WALL "{}"{}'.format(set_id, side['letter'], suffix)), occupied_names)
                        occupied_names.append(vname)
                        vrow = {'include': True, 'name': vname}
                        PROGRESS.checkpoint()
                        PROGRESS.stage(u'Чисті види стін', vname)
                        made = run_unit('view', lw['template'], vrow,
                            lambda part=part, vrow=vrow, look=look, side=side, base=bool(suffix): create_clean_view(side, part, vrow['name'], u'WALL "{}"'.format(side['letter']), look, span=span_all, hide_marker=base),
                            True, store, draft, notes, omissions)
                        PROGRESS.advance()
                        pair.append(made)
                    columns.append(tuple(pair))
                clean_views.append(columns)
        STAGE.mark(u'Листи')
        required = set([source_main.UniqueId] + list(schedules))
        remaining = list(sheets)
        made_sources = []
        for sheet_number, source_sheet in enumerate(sheets):
            row = draft['sheets'][source_sheet.UniqueId]
            original_number = row['number']
            PROGRESS.checkpoint()
            PROGRESS.stage(u'Листи: {} з {}'.format(sheet_number + 1, len(sheets)),
                           u'{} — {}\nРозміщення видів і копіювання оформлення листа…'.format(row['number'], row['name']))
            target_sheet = run_unit('sheet', source_sheet, row,
                lambda: place_package_sheet(source_sheet, row, pairs, view_map, schedules, notes, omissions),
                sheet_can_skip(source_sheet, remaining, required), store, draft, notes, omissions)
            if target_sheet is None:
                remaining.remove(source_sheet)
            else:
                created_sheets.append(target_sheet)
                made_sources.append(source_sheet)
                report['sheets'].append({'number': target_sheet.SheetNumber, 'name': target_sheet.Name, 'uid': target_sheet.UniqueId})
            PROGRESS.advance()
            if row['number'] != original_number:
                omissions.append(u'Номер {} змінено на {} під час виправлення. Перевірте вільні тексти з номерами листів; нативні посилання Revit оновлює сам.'.format(original_number, row['number']))
        for out, columns in zip(clean_outputs, clean_views):
            c_row = {'include': True, 'number': out['number'], 'name': out['name']}
            PROGRESS.checkpoint()
            PROGRESS.stage(u'Листи за розкладкою', u'{} — {}\nСторони: {}'.format(c_row['number'], c_row['name'], u', '.join(out['letters'])))
            c_sheet = run_unit('sheet', out['template'], c_row,
                lambda out=out, columns=columns, c_row=c_row: place_clean_sheet(out['template'], c_row, columns, style, pairs, view_map, schedules, notes, omissions),
                True, store, draft, notes, omissions)
            if c_sheet is not None:
                created_sheets.append(c_sheet)
                made_sources.append(out['template'])
                wall_refs.extend(col[0] for col in columns if col[0] is not None)
                report['sheets'].append({'number': c_sheet.SheetNumber, 'name': c_sheet.Name, 'uid': c_sheet.UniqueId})
            else:
                for col in columns:
                    for made in col:
                        if made is not None:
                            doc.Delete(made.Id)
            PROGRESS.advance()
        # Remove only generated views that became unused after a sheet was skipped.
        used = set(v.UniqueId for s in made_sources for p,v in placements(s))
        kept_jobs = []
        for job in jobs:
            source, target = job[0], job[1]
            if target is not None:
                if source.UniqueId not in used:
                    if target.Id != target_main.Id:
                        doc.Delete(target.Id)
                    view_map.pop(source.UniqueId, None)
                    omissions.append(u'Не розміщено через пропуск листа: ' + title(source))
                else:
                    kept_jobs.append(job)
        if ELEV['made']:
            notes.append(u'Створено справжніх Elevation: {} (марки Elevation на плані «{}»).'.format(ELEV['made'], title(ELEV['host'])))
            if ELEV['off_plan']:
                omissions.append(u'Марок Elevation не в точці розкладки: {} (стоять біля стіни). {}'.format(ELEV['off_plan'], u'; '.join(ELEV['errors'][:2])))
            try:
                if view_map[source_main.UniqueId].Id != ELEV['host'].Id:
                    omissions.append(u'Марки Elevation стоять на плані «{}», а не на кей-плані «{}».'.format(title(ELEV['host']), title(view_map[source_main.UniqueId])))
            except Exception:
                pass
        if ELEV['failed']:
            omissions.append(u'Elevation не вдалося створити для {} видів — вони залишилися як Section ({}). Для них створено Reference Section на кей-плані.'.format(
                ELEV['failed'], u' | '.join(ELEV['errors'])))
        STAGE.mark(u'Посилання між видами')
        PROGRESS.checkpoint()
        PROGRESS.stage(u'Посилання між видами', u'Створюю бульбашки посилань на плани виробів…')
        create_references(view_map[source_main.UniqueId], kept_jobs, notes, omissions)
        section_views = list(wall_refs) + [j[1] for j in kept_jobs if j[1] is not None and isinstance(j[1], DB.ViewSection)
                                           and j[1].ViewType in (ViewType.Section, ViewType.Elevation)]
        soft_step(u'Марки розгорток на кей-плані', lambda: create_section_references(view_map[source_main.UniqueId], section_views, notes, omissions), omissions)
        PROGRESS.advance()
        STAGE.mark(u'Фіксація транзакції Revit')
        PROGRESS.stage(u'Фіксація змін у Revit', u'Регенерація моделі та фіксація транзакції. Може тривати до кількох хвилин; Revit у цей час не реагує.')
        doc.Regenerate()
        if transaction.Commit() != TransactionStatus.Committed:
            fail(u'Revit відкотив транзакцію. ' + '\n'.join(notes))
        # Dimension references that needed an opened view are rebuilt here, followed by 1:1 sheet viewport & title alignment.
        STAGE.mark(u'Розміри та синхронізація анотацій листів')
        soft_step(u'Розміри', lambda: rebuild_dimensions(dim_jobs, set(j[0].UniqueId for j in kept_jobs), mapping, pairs, notes, omissions), omissions)
        soft_step(u'Авто-синхронізація анотацій і підписів листів',
                  lambda: post_build_sheet_annotation_sync(made_sources, created_sheets, mapping, pairs, notes, omissions),
                  omissions)
        report['views'] = [{'source_uid': j[0].UniqueId, 'target_uid': j[1].UniqueId} for j in kept_jobs]
        PROGRESS.advance()
        STAGE.mark(u'Перевірка компонування')
        PROGRESS.stage(u'Перевірка компонування', u'Перевіряю, чи види не виходять за межі листів і не перекриваються…')
        report['layout'] = soft_step(u'Перевірка компонування', lambda: audit_package_layout(created_sheets, omissions), omissions, [])
        PROGRESS.advance()
        STAGE.mark()
        notes.extend(STAGE.lines())
        report['timings'] = {'stages': [[n, round(s, 1)] for n, s in STAGE.stages], 'parts': dict((k, round(v, 1)) for k, v in STAGE.parts.items())}
        if not COPY['dimensions']:
            notes.append(u'Розміри не копіювалися (вимкнено на кроці 4).')
        if not COPY['tags']:
            notes.append(u'Теги не копіювалися (вимкнено на кроці 4).')
        PROGRESS.close()
        PROGRESS = None
        report['status'] = 'awaiting_confirmation'
        write_json(report_path, report)
        text = u'Комплект: {}\nЛистів: {}. Видів: {}. Виробів: {}.\n\n{}\n\nПотребує перевірки ({})\n{}\n\nЗауваження\n{}\n\nЗвіт: {}'.format(
            set_id, len(created_sheets), len(kept_jobs), len(targets), '\n'.join(s.SheetNumber + ' — ' + s.Name for s in created_sheets),
            len(omissions), '\n'.join(omissions) or u'Зареєстрованих пропусків немає.', '\n'.join(notes), report_path)
        if show_report(u'Листи підготовлено · ще не збережено', text, True, bool(omissions)):
            if group.Assimilate() != TransactionStatus.Committed:
                fail(u'Revit не зберіг комплект.')
            report['status'] = 'draft' if omissions else 'created_needs_visual_review'
            # The model is committed. A disk/UI failure from here must never be reported as a rollback.
            draft['status'] = 'completed'
            try:
                store.save(draft)
            except Exception as exc:
                notes.append(u'Модель збережено, але статус майстра не записано: ' + err_text(exc))
            try:
                uidoc.ActiveView = created_sheets[0]
            except Exception as exc:
                notes.append(u'Комплект збережено, але лист не відкрився: ' + err_text(exc))
        else:
            group.RollBack()
            report['status'] = 'rolled_back'
            report['rollback_reason'] = 'user_confirmed_discard'
    except (Cancelled, OperationCanceledException):
        report['status'] = 'stopped_rolled_back'
        raise
    except Exception as exc:
        report['error'], report['status'] = err_text(exc), 'failed_rolled_back'
        raise
    finally:
        if PROGRESS is not None:
            PROGRESS.close()
            PROGRESS = None
        if transaction is not None:
            if transaction.GetStatus() == TransactionStatus.Started:
                transaction.RollBack()
            transaction.Dispose()
        if group.GetStatus() == TransactionStatus.Started:
            group.RollBack()
        group.Dispose()
        try:
            write_json(report_path, report)
        except Exception as exc:
            print(u'Final model status: {}. Could not write report: {}'.format(report['status'], err_text(exc)))
    return report


def build(recipe):
    store = DraftStore(recipe)
    draft = store.load()
    error = ''
    while True:
        run_wizard(store, draft, recipe, error)
        try:
            plan = prepare_build(recipe, draft)
            return execute_build(recipe, draft, store, plan)
        except (Cancelled, OperationCanceledException):
            raise
        except Exception as exc:
            print(traceback.format_exc())
            # Transaction cleanup has finished before reopening the editable review.
            draft['step'] = 4
            store.save(draft)
            error = u'Комплект відкочено, налаштування збережено. Виправте потрібний крок або збережіть і закрийте майстер.\n' + err_text(exc) + err_where()





def saved_recipes():
    recipes, errors = [], []
    if os.path.isdir(DATA):
        for filename in sorted(os.listdir(DATA)):
            if not filename.startswith('recipe_') or not filename.endswith('.json'):
                continue
            try:
                record = read_json(os.path.join(DATA, filename))
                if record.get('schema') != 1:
                    raise ValueError(u'Непідтримувана версія еталона')
                if record.get('project_uid') != doc.ProjectInformation.UniqueId:
                    continue
                for key in ('id', 'name', 'created', 'sheets', 'stones', 'main'):
                    if key not in record:
                        raise ValueError(u'Відсутні дані: ' + key)
                recipes.append(record)
            except Exception as exc:
                errors.append(filename + ': ' + err_text(exc))
    return recipes, errors


def import_saved_recipe():
    picker = OpenFileDialog()
    picker.Title = u'Імпортувати раніше збережений еталон'
    picker.Filter = 'Room Set Builder recipe (*.json)|*.json'
    if not picker.ShowDialog():
        raise Cancelled()
    recipe = read_json(picker.FileName)
    if recipe.get('schema') != 1 or recipe.get('project_uid') != doc.ProjectInformation.UniqueId:
        fail(u'Оберіть еталон, збережений у цьому RVT.')
    recipe_id = str(uuid.UUID(recipe['id']))
    for ident in recipe['sheets'] + recipe['stones'] + [recipe['main']]:
        element(ident)
    write_json(os.path.join(DATA, 'recipe_' + recipe_id + '.json'), recipe)
    return recipe


def show_help():
    text = u"""Еталон береться з листів, видів і каменю поточного RVT. PDF потрібен лише як приклад оформлення.

1. Додайте еталон: тип і назва → листи → головний план і камінь.
2. Оберіть еталон і натисніть «Новий комплект».
3. Пройдіть 4 кроки: приміщення → пари виробів → код комплекту → листи й види.
4. На останньому кроці відредагуйте номери та назви. Зніміть прапорці з непотрібних листів або видів. Головний план і Stone Schedule обов’язкові.
5. Кількість каменю може відрізнятися від еталона: нові вироби без пари потрапляють лише в Stone Schedule, а вироби еталона без пари позначте «Пропустити».
6. Натисніть «Перевірити й створити». Після створення перевірте звіт і збережіть або відкотіть результат.

Плани шукаються за будь-якою частиною назви; кілька слів звужують результат. Пошук не змінює обраний план, доки ви не виберете інший рядок.

«Назад» зберігає поля. «Зберегти й закрити» та хрестик зберігають налаштування майстра. Після повторного запуску доступна кнопка «Продовжити».

Якщо Revit відхиляє окремий вид або лист, можна виправити назву/номер і повторити, пропустити необов’язковий елемент або зупинити. При зупинці створений комплект відкочується, а налаштування залишаються.

Пропуск листа забирає також його унікальні види; спільні види з інших листів залишаються. Пропуски потрапляють у звіт. Вільний текст зі старими посиланнями потребує перевірки.

Головне вікно не блокує Revit. Радіальні/кутові розміри й інші раніше непідтримувані елементи залишаються у звіті для ручного завершення.

Папка налаштувань: """ + DATA
    show_report(u'Як користуватися · 0.5.7', text)


def alignment_reports(recipe):
    result = []
    for filename in sorted(os.listdir(DATA), reverse=True):
        if not filename.startswith('build_') or not filename.endswith('.json'):
            continue
        try:
            report = read_json(os.path.join(DATA, filename))
            if report.get('recipe') != recipe['id'] or report.get('status') not in ('draft', 'created_needs_visual_review'):
                continue
            if report.get('project_uid', recipe['project_uid']) != doc.ProjectInformation.UniqueId:
                continue
            if not report.get('sheets') or not all(isinstance(doc.GetElement(row['uid']), DB.ViewSheet) for row in report['sheets']):
                continue
            report['report_path'] = os.path.join(DATA, filename)
            result.append(report)
        except Exception:
            continue
    return result


def prepare_alignment(recipe, report):
    source_sheets, source_views = recipe_content(recipe)
    targets = [element(row['uid']) for row in report['sheets']]
    if set(s.UniqueId for s in targets) & set(s.UniqueId for s in source_sheets):
        fail(u'У звіті вказано еталонні листи. Вирівнювання зупинено.')
    mapping = dict((key, element(value)) for key, value in report['mapping'].items())
    for stone in mapping.values():
        parameter = stone.get_Parameter(SET_GUID)
        if parameter is None or parameter.AsString() != report['package']:
            fail(u'Склад каменю більше не відповідає цьому комплекту. Вирівнювання зупинено.')
    # 0.5.4 records exact view provenance. For 0.5.3 use its persisted reviewed
    # names only when the package and complete stone mapping still match.
    provenance = dict((row['target_uid'], row['source_uid']) for row in report.get('views', []))
    names = {}
    if not provenance:
        path = DraftStore(recipe).path
        saved = read_json(path) if os.path.isfile(path) else {}
        if (saved.get('key') != report['package'] or saved.get('mapping') != report['mapping'] or
                saved.get('project_uid') != doc.ProjectInformation.UniqueId):
            fail(u'Не збережено однозначну відповідність видів старого комплекту. Не змінюйте його автоматично; потрібен звіт і налаштування саме цього запуску.')
        for uid, row in saved.get('views', {}).items():
            if row.get('include', True):
                names.setdefault(row['name'], []).append(uid)
    source_by_uid = dict((v.UniqueId, v) for v in source_views)
    source_main = element(recipe['main'])
    jobs = []
    for sheet in targets:
        for port, target in placements(sheet):
            if not isinstance(port, Viewport) or not isinstance(target, DB.ViewPlan):
                continue
            source_uid = provenance.get(target.UniqueId)
            if not source_uid and len(names.get(target.Name, [])) == 1:
                source_uid = names[target.Name][0]
            source = source_by_uid.get(source_uid)
            if source is None or source.UniqueId == target.UniqueId:
                fail(u'Не вдалося однозначно визначити еталон для «{}». Нічого не змінено.'.format(title(target)))
            refs = [(p,s) for s in source_sheets for p,v in placements(s) if isinstance(p,Viewport) and v.UniqueId == source_uid]
            if len(refs) != 1:
                fail(u'Неоднозначне розміщення еталонного виду: ' + title(source))
            subset = visible_stones(source, [element(uid) for uid in mapping])
            if not subset:
                fail(u'В еталонному виді не знайдено камінь: ' + title(source))
            stones = [mapping[s.UniqueId] for s in subset]
            tr = area_transform(subset, stones, source_main, target)
            jobs.append({'source': source, 'target': target, 'subset': subset, 'stones': stones,
                         'transform': tr, 'port': port, 'source_port': refs[0][0], 'sheet': sheet})
    if not jobs:
        fail(u'У комплекті немає планів для вирівнювання.')
    return jobs, mapping, targets


def repair_glyphs(job, mapping, notes):
    source, target = job['source'], job['target']
    candidates = [item for item in owned(target) if annotation_anchor(item) is not None]
    used = set()
    for old in owned(source):
        anchor = annotation_anchor(old)
        if anchor is None:
            continue
        tr = annotation_transform(old, job['subset'], mapping, job['transform'], source)
        expected = tr.OfPoint(anchor)
        def at_anchor(item):
            diff = annotation_anchor(item).Subtract(expected)
            planar = diff.Subtract(target.ViewDirection.Multiply(diff.DotProduct(target.ViewDirection)))
            return planar.GetLength() < 1.0/304.8
        matches = [item for item in candidates if eid(item) not in used and item.GetTypeId() == old.GetTypeId() and at_anchor(item)]
        if len(matches) != 1:
            notes.append(u'{} / анотація {}: немає однозначної відповідності за типом і точкою вставки; перевірте вручну.'.format(title(target), eid(old)))
            continue
        new = matches[0]
        used.add(eid(new))
        sub = SubTransaction(doc)
        try:
            sub.Start()
            align_annotation_glyph(old, new, source, target)
            if sub.Commit() != TransactionStatus.Committed:
                fail(u'Revit скасував поворот анотації.')
        except (RegenerationFailedException, ModificationForbiddenException, Cancelled, OperationCanceledException):
            raise
        except Exception as exc:
            if sub.GetStatus() == TransactionStatus.Started:
                sub.RollBack()
            notes.append(u'{} / анотація {}: {}'.format(title(target), eid(new), err_text(exc)))
        finally:
            if sub.GetStatus() == TransactionStatus.Started:
                sub.RollBack()
            sub.Dispose()


def execute_alignment(jobs, mapping, package):
    notes, changes = [], []
    transaction = Transaction(doc, 'Room Set Builder: align ' + package)
    try:
        transaction.Start()
        for job in jobs:
            angle = align_plan_frame(job['source'], job['target'], job['transform'])
            refit_plan_crop(job['target'], job['stones'])
            repair_glyphs(job, mapping, notes)
            port, reference = job['port'], job['source_port']
            pinned = port.Pinned
            try:
                if pinned:
                    port.Pinned = False
                port.Rotation = reference.Rotation
                doc.Regenerate()
                port.SetBoxCenter(reference.GetBoxCenter())
            finally:
                port.Pinned = pinned
            changes.append({'view_uid': job['target'].UniqueId, 'degrees': math.degrees(angle)})
        doc.Regenerate()
        if transaction.Commit() != TransactionStatus.Committed:
            fail(u'Revit скасував вирівнювання. Попередній комплект залишився без змін.')
    finally:
        if transaction.GetStatus() == TransactionStatus.Started:
            transaction.RollBack()
        transaction.Dispose()
    return changes, notes


def align_existing_package(recipe):
    reports = alignment_reports(recipe)
    if not reports:
        fail(u'Немає збережених комплектів цього еталона з усіма листами в поточній моделі.')
    report = choose(u'Вирівняти збережений комплект', u'Оберіть комплект. Наявні листи будуть вирівняні за еталоном.',
        [(u'{} · {} листів · {}'.format(r['package'], len(r['sheets']), os.path.basename(r['report_path'])), r) for r in reports])
    jobs, mapping, sheets = prepare_alignment(recipe, report)
    win, panel, buttons = window(u'Вирівнювання за еталоном',
        u'Зміниться орієнтація планів, текстів і позначень, а також положення видів на листах. '
        u'Наявні листи залишаться. Усю операцію можна скасувати одним Undo у Revit.')
    box = TextBox()
    box.IsReadOnly, box.AcceptsReturn, box.TextWrapping = True, True, TextWrapping.Wrap
    box.VerticalScrollBarVisibility = ScrollBarVisibility.Auto
    box.Text = '\n'.join(u'{} — {}: {:.1f}°'.format(j['sheet'].SheetNumber, title(j['source']),
        math.degrees(plane_angle(j['target'].RightDirection, j['transform'].OfVector(j['source'].RightDirection), j['target'].ViewDirection))) for j in jobs)
    box.BorderThickness = Thickness(0)
    box.Background = Brushes.Transparent
    panel.Children.Add(ui_card(box, 10, gap=0))
    button(buttons, u'Закрити', lambda s,a: win.Close(), cancel=True)
    def accept(sender, args):
        win.DialogResult = True
    button(buttons, u'Вирівняти комплект', accept, default=True, kind='primary')
    if not win.ShowDialog():
        return u'Вирівнювання скасовано. Модель не змінено.'
    changes, notes = execute_alignment(jobs, mapping, report['package'])
    # Post-commit diagnostics/UI must not misreport an already committed operation.
    try:
        layout = audit_package_layout(sheets, notes)
        path = os.path.join(DATA, 'alignment_' + now() + '_' + str(uuid.uuid4())[:8] + '.json')
        write_json(path, {'version': VERSION, 'status': 'aligned', 'build_report': report['report_path'],
                         'package': report['package'], 'views': changes, 'notes': notes, 'layout': layout})
        uidoc.ActiveView = jobs[0]['sheet']
        show_report(u'Комплект вирівняно в моделі',
            u'Вирівняно планів: {}.\n\n{}\n\nПопередні пропуски розмірів не відновлювалися.\nЗвіт: {}'.format(len(changes), '\n'.join(notes) or u'Нових зауважень немає.', path))
    except Exception as exc:
        return u'Комплект вирівняно в моделі. Помилка запису/показу звіту: ' + err_text(exc)
    return u'Комплект {} вирівняно. Перевірте листи; попередні пропуски розмірів залишилися у звіті створення.'.format(report['package'])


def _referenced_view_id(ref_id):
    try:
        return DB.ReferenceableViewUtils.GetReferencedViewId(doc, ref_id)
    except Exception:
        return None


def _set_stones_of(view):
    """Stones (elements with a set code) that the view shows."""
    found = []
    for i in FilteredElementCollector(doc, view.Id).WhereElementIsNotElementType().ToElementIds():
        e = doc.GetElement(i)
        if e is None or e.Category is None or e.Category.CategoryType != DB.CategoryType.Model:
            continue
        if e.OwnerViewId != ElementId.InvalidElementId:
            continue
        try:
            code = e.get_Parameter(SET_GUID)
            if code is not None and code.AsString():
                found.append(e)
        except Exception:
            continue
    return found


def _view_agrees_with_side(view, side):
    """True when the view looks at the wall of the layout side from inside the room (the test create_clean_view uses).
    ViewDirection points from the model to the viewer, so the viewer is inside when it points along the room normal."""
    look = view.ViewDirection
    return look.X * side['n'][0] + look.Y * side['n'][1] > 0


def replace_section_with_elevation(sheet, port, old, host, side=None):
    """One finished view: a real Elevation with the same crop/settings/isolation/annotations takes the place of the
    Section on the sheet; the Section and its reference bubbles on the key plan are removed.
    With `side` (a side of the layout preview) the marker stands exactly at the bubble of that side; when the old view
    looks the other way than the layout, the view is rebuilt from the layout (without the old annotations).
    Runs inside the caller's SubTransaction: any exception means 'nothing changed' for this view.
    Returns (elevation, skipped annotations, 'kept' | 'rebuilt')."""
    name = title(old)
    center = port.GetBoxCenter()
    port_type = port.GetTypeId()
    detail = None
    detail_param = port.get_Parameter(BuiltInParameter.VIEWPORT_DETAIL_NUMBER)
    if detail_param is not None and detail_param.HasValue:
        detail = detail_param.AsString()
    at = side.get('marker') if side is not None else None
    old_stones = _set_stones_of(old)
    is_base = bool(old_stones) and all(layout_kind(stone_layout_code(s)) == 'B' for s in old_stones)
    mode = 'kept'
    if side is not None and at is not None and not _view_agrees_with_side(old, side):
        mode = 'rebuilt'
        label_param = old.get_Parameter(BuiltInParameter.VIEW_DESCRIPTION)
        label = (label_param.AsString() if label_param is not None else None) or u'WALL "{}"'.format(side['letter'])
        span = [element(uid) for uid in side['ids']]
        elev = create_clean_view(side, old_stones or span, u'{} (rsb {})'.format(name, id_value(old.Id)), label, old, span=span, hide_marker=is_base)
        if elev.ViewType != ViewType.Elevation:
            raise ValueError(u'не вдалося створити Elevation за розкладкою')
    else:
        elev = build_elevation(old, host, hint_id=(old.GetTypeId() if old.ViewType == ViewType.Elevation else None), at=at)
        if is_base and at is not None:
            hide_last_marker()
    configure_view_soft(old, elev)
    try:
        label = old.get_Parameter(BuiltInParameter.VIEW_DESCRIPTION)
        dest = elev.get_Parameter(BuiltInParameter.VIEW_DESCRIPTION)
        if label is not None and dest is not None and not dest.IsReadOnly and label.AsString():
            dest.Set(label.AsString())
    except Exception:
        pass
    skipped = 0
    if mode == 'kept':
        # model elements the old view shows (the isolated stones) are isolated in the new one as well
        keep = []
        for i in FilteredElementCollector(doc, old.Id).WhereElementIsNotElementType().ToElementIds():
            e = doc.GetElement(i)
            if e is None or e.Category is None or e.Category.CategoryType != DB.CategoryType.Model:
                continue
            if e.OwnerViewId != ElementId.InvalidElementId:
                continue
            keep.append(i)
        if keep:
            doc.Regenerate()
            elev.IsolateElementsTemporary(List[ElementId](keep))
            elev.ConvertTemporaryHideIsolateToPermanent()
            doc.Regenerate()
            for i in keep:
                try:
                    elev.SetElementOverrides(i, old.GetElementOverrides(i))
                except Exception:
                    pass
            seen = set(id_value(i) for i in FilteredElementCollector(doc, elev.Id).WhereElementIsNotElementType().ToElementIds())
            shown = sum(1 for i in keep if id_value(i) in seen)
            if shown * 2 < len(keep):
                raise ValueError(u'новий Elevation бачить лише {} з {} виробів старого виду'.format(shown, len(keep)))
        # 2D annotations of the old view
        skip = set(int(getattr(BuiltInCategory, n)) for n in ('OST_Viewers', 'OST_Sections', 'OST_Elev', 'OST_Callouts', 'OST_ReferenceViewer') if hasattr(BuiltInCategory, n))
        ids = []
        for e in owned(old):
            if isinstance(e, View) or e.Category is None or e.Category.CategoryType != DB.CategoryType.Annotation:
                continue
            if id_value(e.Category.Id) in skip:
                continue
            ids.append(e.Id)
        if ids:
            options = DB.CopyPasteOptions()
            try:
                DB.ElementTransformUtils.CopyElements(old, List[ElementId](ids), elev, Transform.Identity, options)
            except Exception:
                for i in ids:
                    try:
                        DB.ElementTransformUtils.CopyElements(old, List[ElementId]([i]), elev, Transform.Identity, options)
                    except Exception:
                        skipped += 1
    # bubbles of the old Section on the key plan
    for getter in (host.GetReferenceSections, host.GetReferenceCallouts):
        try:
            refs = list(getter())
        except Exception:
            refs = []
        for rid in refs:
            target_id = _referenced_view_id(rid)
            if target_id is not None and target_id == old.Id:
                try:
                    doc.Delete(rid)
                except Exception:
                    pass
    doc.Delete(old.Id)          # the viewport goes with it
    elev.Name = name
    if not Viewport.CanAddViewToSheet(doc, sheet.Id, elev.Id):
        raise ValueError(u'Elevation не можна розмістити на листі')
    new_port = Viewport.Create(doc, sheet.Id, elev.Id, center)
    try:
        new_port.ChangeTypeId(port_type)
    except Exception:
        pass
    if detail:
        try:
            new_port.get_Parameter(BuiltInParameter.VIEWPORT_DETAIL_NUMBER).Set(detail)
        except Exception:
            pass
    return elev, skipped, mode


_WALL_LETTER_RE = re.compile(r'WALL\s*"?([A-Za-z]{1,3})"?(?![A-Za-z0-9])', re.I)


def _view_letter(view):
    """Letter of the wall a finished view shows: from its description (WALL "A") or its name."""
    texts = []
    try:
        param = view.get_Parameter(BuiltInParameter.VIEW_DESCRIPTION)
        if param is not None and param.AsString():
            texts.append(param.AsString())
    except Exception:
        pass
    texts.append(title(view) or u'')
    for text in texts:
        found = _WALL_LETTER_RE.search(text)
        if found:
            return found.group(1).upper()
    return None


EMPTY_SIDES = []     # letters of layout sides that have no view on the chosen sheets (last layout_for_sections)


def layout_for_sections(cands, question=u'Поставити марки Elevation за цією розкладкою і замінити вибрані розрізи?', host=None):
    """The step 4 layout for the stones that the chosen Section views show: the preview opens first (letters, sheets,
    flips and the bubbles = places of the future Elevation markers can be edited), and the result is returned as
    {view id: layout side}. Returns (matches, sides) or (None, None) when the user does not confirm."""
    by_view, stones, seen = {}, [], set()
    for sheet, port, view in cands:
        mine = _set_stones_of(view)
        by_view[id_value(view.Id)] = set(s.UniqueId for s in mine)
        for s in mine:
            if s.UniqueId not in seen:
                seen.add(s.UniqueId)
                stones.append(s)
    if not stones and host is None:
        return {}, []
    # Views of earlier (failed) conversions may have lost some stones, so the layout is not limited to what the views
    # show: every stone of the same set that the key plan shows can be used, or the stones can be picked by hand.
    by_code = list(stones)
    keys = set()
    for s in stones:
        try:
            keys.add(s.get_Parameter(SET_GUID).AsString())
        except Exception:
            pass
    if host is not None and keys:
        try:
            known = set(s.UniqueId for s in by_code)
            for e in FilteredElementCollector(doc, host.Id).WhereElementIsNotElementType():
                if e.UniqueId in known or e.Category is None or e.Category.CategoryType != DB.CategoryType.Model:
                    continue
                if e.OwnerViewId != ElementId.InvalidElementId:
                    continue
                code = e.get_Parameter(SET_GUID)
                if code is not None and code.AsString() in keys:
                    by_code.append(e)
                    known.add(e.UniqueId)
        except Exception:
            pass
    options = [(u'Усі камені комплекту за кодом: {} шт (видів показують {})'.format(len(by_code), len(stones)), 'code')]
    if len(by_code) != len(stones):
        options.append((u'Лише камені, які показують вибрані види: {} шт'.format(len(stones)), 'views'))
    if host is not None:
        options.append((u'Обрати камені вручну на плані', 'pick'))
    how = choose(u'Камені для розкладки', u'З яких каменів будувати розкладку (позиції марок)?', options) if len(options) > 1 else 'views'
    if how == 'code':
        stones = by_code
    elif how == 'pick':
        stones = pick_stones(host, u'Виберіть усі камені комплекту (стіни, плінтуси, лиштву, пороги).')
    if not stones:
        return {}, []
    first = sorted((sh.SheetNumber for sh, pt, v in cands), key=_natural)[0]
    prefix = first.rpartition('.')[0]
    data = {'stones': [s.UniqueId for s in stones], 'prefix': prefix}
    # real sheet numbers and the letters the views already carry go into the preview from the start
    items, lay = compute_layout(stones, prefix, 4)
    rows = []
    taken = set()
    for side in lay['sides']:
        ids = set(side['ids'])
        mine = [(sh, v) for sh, pt, v in cands if by_view[id_value(v.Id)] & ids]
        mine.sort(key=lambda sv: 1 if all(layout_kind(stone_layout_code(element(u))) == 'B' for u in by_view[id_value(sv[1].Id)]) else 0)
        letters = set(_view_letter(v) for sh, v in mine if _view_letter(v))
        letter = side['letter']
        if len(letters) == 1:
            candidate = list(letters)[0]
            if candidate not in taken:
                letter = candidate
        taken.add(letter)
        rows.append({'uids': list(side['ids']), 'letter': letter, 'sheet': mine[0][0].SheetNumber if mine else side.get('sheet') or sheet_name(prefix, side['sheet_index']),
                     'flip': False, 'zone': side['zone']})
    data['layout'] = {'sig': sorted(s.UniqueId for s in stones), 'per_sheet': 4, 'sides': rows}
    show_layout_preview(data)
    answer = TaskDialog.Show(u'Section → Elevation',
                             question,
                             TaskDialogCommonButtons.Yes | TaskDialogCommonButtons.No)
    if answer != TaskDialogResult.Yes:
        return None, None
    sides = layout_sides(data)
    matches = {}
    covered = set()
    for view_key, uids in by_view.items():
        best, score = None, 0
        for side in sides:
            overlap = len(uids & set(side['ids']))
            if overlap > score:
                best, score = side, overlap
        if best is not None:
            matches[view_key] = best
            covered.add(best['letter'])
    EMPTY_SIDES[:] = sorted(s['letter'] for s in sides if s['letter'] not in covered)
    return matches, sides


def convert_set_to_elevations():
    """Already built sets: Section views of the chosen sheets become real Elevation views with markers on the key plan."""
    sheets = pick_sheets()
    cands, plans = [], []
    for sheet in sheets:
        for ident in sheet.GetAllViewports():
            port = doc.GetElement(ident)
            view = doc.GetElement(port.ViewId)
            if isinstance(view, DB.ViewSection) and view.ViewType == ViewType.Section and not view.IsTemplate:
                cands.append((sheet, port, view))
            elif isinstance(view, DB.ViewPlan) and view.ViewType == ViewType.FloorPlan and view.GenLevel is not None:
                if all(view.Id != x.Id for x in plans):
                    plans.append(view)
    if not cands:
        fail(u'На обраних листах немає видів типу Section для заміни.')
    chosen = choose(u'Section → Elevation', u'Позначені види буде замінено на справжні Elevation з марками на кей-плані. '
                    u'Знімайте прапорці з тих видів, які мають лишитися розрізами.',
                    [(u'{} · {}'.format(sh.SheetNumber, title(v)), (sh, pt, v)) for sh, pt, v in cands], True, True)
    active = uidoc.ActiveView
    if isinstance(active, DB.ViewPlan) and active.ViewType == ViewType.FloorPlan and active.GenLevel is not None and not active.IsTemplate:
        host = active
    elif len(plans) == 1:
        host = plans[0]
    elif plans:
        host = choose(u'Кей-план для марок Elevation', u'Оберіть план, на якому стоятимуть марки Elevation.',
                      [(title(pl), pl) for pl in plans])
    else:
        fail(u'Відкрийте кей-план комплекту (план з рівнем) і запустіть дію знову.')
    # a view that is open cannot be deleted
    if any(active.Id == v.Id for sh, pt, v in chosen):
        uidoc.ActiveView = host
    # the layout preview comes first: the markers stand where its bubbles are
    matches, layout_side_list = layout_for_sections(chosen, host=host)
    if matches is None:
        return u'Заміну скасовано. Модель не змінено.'
    ELEV['host'], ELEV['marker'], ELEV['off_plan'] = host, None, 0
    del ELEV['errors'][:]
    notes = []
    rebuilt, unmatched = [], []
    done, failed, partial = [], [], []
    group = TransactionGroup(doc, u'Room Set Builder: Section → Elevation')
    group.Start()
    transaction = Transaction(doc, u'Section → Elevation')
    try:
        transaction.Start()
        failures = transaction.GetFailureHandlingOptions()
        failures.SetFailuresPreprocessor(SheetFailuresPreprocessor(notes))
        failures.SetClearAfterRollback(True)
        transaction.SetFailureHandlingOptions(failures)
        for sheet, port, view in chosen:
            label = u'{} · {}'.format(sheet.SheetNumber, title(view))
            sub = SubTransaction(doc)
            sub.Start()
            try:
                side = matches.get(id_value(view.Id))
                elev, skipped, mode = replace_section_with_elevation(sheet, port, view, host, side)
                if sub.Commit() != TransactionStatus.Committed:
                    raise ValueError(u'Revit відкотив заміну')
                done.append(label)
                if side is None:
                    unmatched.append(label)
                elif mode == 'rebuilt':
                    rebuilt.append(u'{} → WALL "{}"'.format(label, side['letter']))
                if skipped:
                    partial.append(u'{}: {} анотацій не вдалося скопіювати — перевірте вручну.'.format(label, skipped))
            except (Cancelled, OperationCanceledException):
                if sub.GetStatus() == TransactionStatus.Started:
                    sub.RollBack()
                raise
            except Exception as exc:
                if sub.GetStatus() == TransactionStatus.Started:
                    sub.RollBack()
                failed.append(u'{}: {}{}'.format(label, err_text(exc), err_where()))
                try:
                    print(u'[section→elevation] {}\n'.format(label) + traceback.format_exc())
                except Exception:
                    pass
            finally:
                sub.Dispose()
        if transaction.Commit() != TransactionStatus.Committed:
            fail(u'Revit відкотив транзакцію. ' + u'\n'.join(notes))
        group.Assimilate()
    except Exception:
        if transaction.GetStatus() == TransactionStatus.Started:
            transaction.RollBack()
        if group.GetStatus() == TransactionStatus.Started:
            group.RollBack()
        raise
    finally:
        transaction.Dispose()
        group.Dispose()
    text = u'Замінено на Elevation: {} з {}.\nМарки стоять на плані «{}».\n\n'.format(len(done), len(chosen), title(host))
    if failed:
        text += u'НЕ замінено (лишилися як були):\n' + u'\n'.join(failed) + u'\n\n'
    if partial:
        text += u'Потребує перевірки:\n' + u'\n'.join(partial) + u'\n\n'
    if rebuilt:
        text += (u'Вид дивився не так, як у розкладці — перебудовано за розкладкою (старі анотації не копіювались):\n'
                 + u'\n'.join(rebuilt) + u'\n\n')
    if unmatched:
        text += (u'Не знайшлося сторони розкладки — марка стоїть біля стіни, як раніше:\n'
                 + u'\n'.join(unmatched) + u'\n\n')
    if EMPTY_SIDES:
        text += u'Сторони розкладки без виду на цих листах (марки для них не створювались): {}\n\n'.format(u', '.join(EMPTY_SIDES))
    if ELEV['off_plan']:
        text += u'Марок не в точці розкладки: {}. {}\n\n'.format(ELEV['off_plan'], u'; '.join(ELEV['errors'][:3]))
    if notes:
        text += u'Повідомлення Revit:\n' + u'\n'.join(notes)
    show_report(u'Section → Elevation', text)
    return u'Замінено на Elevation: {} з {}.'.format(len(done), len(chosen)) + (u' Не замінено: {}.'.format(len(failed)) if failed else u'')


def _marker_of_view(host, view):
    """(marker, slot) of the Elevation marker that holds `view`, or (None, None). The whole document is searched, not only
    what `host` shows: a marker hidden on the plan (base views) or outside its crop is not returned by a view collector.
    ElevationMarker has no owner view, so it is matched only by the view it holds."""
    for marker in FilteredElementCollector(doc).OfClass(DB.ElevationMarker):
        for slot in range(4):
            try:
                if marker.GetViewId(slot) == view.Id:
                    return marker, slot
            except Exception:
                continue
    return None, None


def _marker_plan_and_centre(marker, host):
    """(host, centre XYZ) of the marker's box on `host`, or (None, None) when `host` does not show it. Only `host` is
    asked: a box on any other plan makes Revit generate that plan's graphics, which takes minutes per plan in a big
    project. The centre is the middle of the box (view.Origin of an Elevation is NOT the marker point)."""
    try:
        bb = marker.get_BoundingBox(host)
    except Exception:
        bb = None
    if bb is None:
        return None, None
    return host, XYZ((bb.Min.X + bb.Max.X) / 2.0, (bb.Min.Y + bb.Max.Y) / 2.0, (bb.Min.Z + bb.Max.Z) / 2.0)


MARKER_DIAG = []


def _mm(p):
    return u'({:.0f}; {:.0f})'.format(p.X * 304.8, p.Y * 304.8)


def reposition_elevation(view, host, side, base=False):
    """An existing Elevation: its marker moves to the layout point of `side` and turns to look at the wall; the crop is
    kept (re-expressed in the new view coordinates). Runs inside the caller's SubTransaction. The marker position is read
    from its box on the plan and checked after the move: when it is not where the layout says, ValueError rolls it back."""
    marker, slot = _marker_of_view(host, view)
    if marker is None:
        raise ValueError(u'марку цього Elevation не знайдено в проєкті')
    if marker.CurrentViewCount > 1:
        raise ValueError(u'марка тримає кілька видів — перенесіть її вручну')
    plan, here = _marker_plan_and_centre(marker, host)
    if plan is None:
        raise ValueError(u'марки цього Elevation немає на плані «{}» (вона на іншому плані) — не чіпав'.format(title(host)))
    n = side['n']
    want = XYZ(n[0], n[1], 0.0).Normalize()   # ViewDirection points to the viewer: along the room normal
    target = XYZ(side['marker'][0] / 304.8, side['marker'][1] / 304.8, here.Z)
    diag = [u'WALL "{}"{}'.format(side.get('letter'), u' BASE' if base else u''),
            u'ціль ' + _mm(target), u'було ' + _mm(here)]
    old_box = view.CropBox
    corners = [old_box.Transform.OfPoint(XYZ(x, y, z)) for x in (old_box.Min.X, old_box.Max.X)
               for y in (old_box.Min.Y, old_box.Max.Y) for z in (old_box.Min.Z, old_box.Max.Z)]
    dx, dy = target.X - here.X, target.Y - here.Y
    if abs(dx) > 1e-6 or abs(dy) > 1e-6:
        DB.ElementTransformUtils.MoveElement(doc, marker.Id, XYZ(dx, dy, 0.0))
        doc.Regenerate()
    _, now = _marker_plan_and_centre(marker, host)
    if now is None or math.hypot(now.X - target.X, now.Y - target.Y) * 304.8 > 150.0:
        raise ValueError(u'марка після переміщення не в точці розкладки ({} замість {}) — відкат'.format(
            _mm(now) if now is not None else u'?', _mm(target)))
    point = XYZ(target.X, target.Y, here.Z)
    look = _flat_dir(view.ViewDirection)
    if look is None:
        raise ValueError(u'вид не вертикальний')
    # the viewer stands inside the room: ViewDirection (toward the viewer) = n
    angle = math.atan2(want.Y, want.X) - math.atan2(look.Y, look.X)
    angle = (angle + math.pi) % (2.0 * math.pi) - math.pi
    if abs(angle) > 1e-3:
        axis = DB.Line.CreateBound(point, point.Add(XYZ(0, 0, 1)))
        DB.ElementTransformUtils.RotateElement(doc, marker.Id, axis, angle)
        doc.Regenerate()
    got = _flat_dir(view.ViewDirection)
    if got is None or got.DotProduct(want) < 0.999:
        raise ValueError(u'не вдалося розвернути марку за розкладкою')
    _, now = _marker_plan_and_centre(marker, host)
    if now is None or math.hypot(now.X - target.X, now.Y - target.Y) * 304.8 > 400.0:
        raise ValueError(u'марка після повороту не в точці розкладки ({} замість {}) — відкат'.format(
            _mm(now) if now is not None else u'?', _mm(target)))
    diag.append(u'стало ' + _mm(now))
    inv = view.CropBox.Transform.Inverse
    pts = [inv.OfPoint(c) for c in corners]
    crop = view.CropBox
    zc = inv.OfPoint(XYZ(point.X, point.Y, point.Z)).Z
    sign = _depth_sign(view, point)
    if sign < 0:
        far = min(p.Z for p in pts)
        crop.Min = XYZ(min(p.X for p in pts), min(p.Y for p in pts), far if far < zc - 1e-3 else zc - 1.0)
        crop.Max = XYZ(max(p.X for p in pts), max(p.Y for p in pts), zc)
        behind = max(p.Z for p in pts) > zc + 1e-6
    else:
        far = max(p.Z for p in pts)
        crop.Min = XYZ(min(p.X for p in pts), min(p.Y for p in pts), zc)
        crop.Max = XYZ(max(p.X for p in pts), max(p.Y for p in pts), far if far > zc + 1e-3 else zc + 1.0)
        behind = min(p.Z for p in pts) < zc - 1e-6
    if behind:
        raise ValueError(u'стіна опинилась позаду камери Elevation')
    view.CropBox = crop
    doc.Regenerate()
    MARKER_DIAG.append(u' | '.join(diag))
    if base:
        ELEV['marker'], ELEV['host'] = marker.Id, host
        hide_last_marker()
    else:
        try:
            if marker.IsHidden(host):
                host.UnhideElements(List[ElementId]([marker.Id]))
        except Exception:
            pass


def rebuild_elevation_on_host(sheet, port, view, host, side):
    """The marker of `view` is not on `host` and cannot be moved there: a new Elevation is built on `host` at the layout
    point, takes the place of the old view on the sheet, and the old marker is removed when nothing is left in it."""
    old_marker, unused = _marker_of_view(host, view)
    old_id = old_marker.Id if old_marker is not None else None
    elev, skipped, mode = replace_section_with_elevation(sheet, port, view, host, side)
    if old_id is not None:
        try:
            left = doc.GetElement(old_id)
            if left is not None and left.CurrentViewCount == 0:
                doc.Delete(old_id)
        except Exception:
            pass
    return skipped


def clean_host_markers(host, sheets):
    """Key plan = exactly the views of the chosen sheets. Empty markers (no view) are deleted; markers that hold views
    which are not on the chosen sheets are only listed. Returns (deleted, [names of foreign views])."""
    keep = set()
    for sheet in sheets:
        for ident in sheet.GetAllViewports():
            keep.add(id_value(doc.GetElement(ident).ViewId))
    deleted, foreign = 0, []
    for marker in list(FilteredElementCollector(doc, host.Id).OfClass(DB.ElevationMarker)):
        try:
            if marker.CurrentViewCount == 0:
                doc.Delete(marker.Id)
                deleted += 1
                continue
            for slot in range(4):
                try:
                    vid = marker.GetViewId(slot)
                except Exception:
                    continue
                if vid is None or vid == ElementId.InvalidElementId or id_value(vid) in keep:
                    continue
                v = doc.GetElement(vid)
                foreign.append(title(v) if v is not None else u'?')
        except Exception:
            continue
    return deleted, foreign


def fix_elevation_markers():
    """Already built sets with wrong markers: the layout preview opens, then the marker of every Elevation on the chosen
    sheets goes to the bubble of its side and turns to the wall. Views, crops and sheets are not recreated."""
    sheets = pick_sheets()
    cands, plans = [], []
    for sheet in sheets:
        for ident in sheet.GetAllViewports():
            port = doc.GetElement(ident)
            view = doc.GetElement(port.ViewId)
            if isinstance(view, DB.ViewSection) and view.ViewType == ViewType.Elevation and not view.IsTemplate:
                cands.append((sheet, port, view))
            elif isinstance(view, DB.ViewPlan) and view.ViewType == ViewType.FloorPlan and view.GenLevel is not None:
                if all(view.Id != x.Id for x in plans):
                    plans.append(view)
    if not cands:
        fail(u'На обраних листах немає видів типу Elevation.')
    active = uidoc.ActiveView
    if isinstance(active, DB.ViewPlan) and active.ViewType == ViewType.FloorPlan and active.GenLevel is not None and not active.IsTemplate:
        host = active
    elif len(plans) == 1:
        host = plans[0]
    elif plans:
        host = choose(u'Кей-план з марками', u'Оберіть план, на якому стоять марки Elevation.', [(title(pl), pl) for pl in plans])
    else:
        fail(u'Відкрийте кей-план комплекту (план з рівнем) і запустіть дію знову.')
    matches, unused = layout_for_sections(cands, u'Перенести марки Elevation в точки цієї розкладки?', host=host)
    if matches is None:
        return u'Скасовано. Модель не змінено.'
    done, failed, unmatched = [], [], []
    del MARKER_DIAG[:]
    ELEV['host'], ELEV['marker'], ELEV['off_plan'] = host, None, 0
    del ELEV['errors'][:]
    cleaned, foreign = 0, []
    group = TransactionGroup(doc, u'Room Set Builder: марки за розкладкою')
    group.Start()
    transaction = Transaction(doc, u'Марки Elevation за розкладкою')
    notes = []
    try:
        transaction.Start()
        failures = transaction.GetFailureHandlingOptions()
        failures.SetFailuresPreprocessor(SheetFailuresPreprocessor(notes))
        failures.SetClearAfterRollback(True)
        transaction.SetFailureHandlingOptions(failures)
        for sheet, port, view in cands:
            label = u'{} · {}'.format(sheet.SheetNumber, title(view))
            side = matches.get(id_value(view.Id))
            if side is None or not side.get('marker'):
                unmatched.append(label)
                continue
            stones = _set_stones_of(view)
            base = bool(stones) and all(layout_kind(stone_layout_code(s)) == 'B' for s in stones)
            sub = SubTransaction(doc)
            sub.Start()
            try:
                marker, slot = _marker_of_view(host, view)
                on_host = marker is not None and _marker_plan_and_centre(marker, host)[0] is not None
                if on_host:
                    reposition_elevation(view, host, side, base)
                    note = u''
                else:
                    skipped = rebuild_elevation_on_host(sheet, port, view, host, side)
                    note = u' (перебудовано на плані' + (u'; анотацій не скопійовано: {}'.format(skipped) if skipped else u'') + u')'
                if sub.Commit() != TransactionStatus.Committed:
                    raise ValueError(u'Revit відкотив зміну')
                done.append(u'{} → WALL "{}"{}'.format(label, side['letter'], note))
            except (Cancelled, OperationCanceledException):
                if sub.GetStatus() == TransactionStatus.Started:
                    sub.RollBack()
                raise
            except Exception as exc:
                if sub.GetStatus() == TransactionStatus.Started:
                    sub.RollBack()
                failed.append(u'{}: {}{}'.format(label, err_text(exc), err_where()))
                try:
                    print(u'[fix-markers] {}\n'.format(label) + traceback.format_exc())
                except Exception:
                    pass
            finally:
                sub.Dispose()
        try:
            doc.Regenerate()
            cleaned, foreign = clean_host_markers(host, sheets)
        except Exception:
            pass
        if transaction.Commit() != TransactionStatus.Committed:
            fail(u'Revit відкотив транзакцію. ' + u'\n'.join(notes))
        group.Assimilate()
    except Exception:
        if transaction.GetStatus() == TransactionStatus.Started:
            transaction.RollBack()
        if group.GetStatus() == TransactionStatus.Started:
            group.RollBack()
        raise
    finally:
        transaction.Dispose()
        group.Dispose()
    text = u'Марок перенесено: {} з {}. План «{}».\n\n'.format(len(done), len(cands), title(host))
    if done:
        text += u'\n'.join(done) + u'\n\n'
    if cleaned:
        text += u'Видалено порожніх марок на плані: {}\n\n'.format(cleaned)
    if foreign:
        text += u'На плані є марки видів, яких немає на вибраних листах (НЕ видаляв):\n' + u'\n'.join(foreign) + u'\n\n'
    if MARKER_DIAG:
        text += u'Діагностика (мм): \n' + u'\n'.join(MARKER_DIAG) + u'\n\n'
    if failed:
        text += u'НЕ змінено (лишилися як були):\n' + u'\n'.join(failed) + u'\n\n'
    if EMPTY_SIDES:
        text += u'Сторони розкладки без виду на цих листах: {}\n\n'.format(u', '.join(EMPTY_SIDES))
    if unmatched:
        text += u'Не знайшлося сторони розкладки (марки не чіпали):\n' + u'\n'.join(unmatched) + u'\n\n'
    if notes:
        text += u'Повідомлення Revit:\n' + u'\n'.join(notes)
    show_report(u'Марки за розкладкою', text)
    return u'Марок перенесено: {} з {}.'.format(len(done), len(cands)) + (u' Не змінено: {}.'.format(len(failed)) if failed else u'')


# ---- МАРКИ ELEVATION: вирівняти поворот · перемістити марку, лишивши вид на місці ----
MK_STEP_DEG = 90.0              # до якого кроку вирівнюється напрям виду (рахується від осі X проєкту)
MK_MAX_DEV_DEG = 1.0            # відхилення більше цього — навмисний кут: марку не чіпаємо, лише повідомляємо
MK_KEEP_TOL_FT = 2.0 / 304.8    # допуск: на скільки вид може не повернутись на місце після переміщення марки (2 мм)


class ElevationMarkerFilter(ISelectionFilter):
    def AllowElement(self, element):
        return isinstance(element, DB.ElevationMarker) or (
            isinstance(element, DB.ViewSection) and element.ViewType == ViewType.Elevation)

    def AllowReference(self, reference, point):
        return False


def _active_plan():
    host = uidoc.ActiveView
    if not (isinstance(host, DB.ViewPlan) and not host.IsTemplate):
        fail(u'Відкрийте план (кей-план), на якому видно марки Elevation.')
    return host


def _markers_of_selection(host, prompt, allow_pick=True):
    """Марки Elevation з виділення в Revit: самі марки та марки виділених Elevation-видів (повтори прибрані).
    Без виділення — вибір на плані."""
    elements = [doc.GetElement(i) for i in uidoc.Selection.GetElementIds()]
    if not any(isinstance(e, (DB.ElevationMarker, DB.ViewSection)) for e in elements):
        if not allow_pick:
            fail(u'Виділіть марку Elevation на плані.')
        refs = uidoc.Selection.PickObjects(ObjectType.Element, ElevationMarkerFilter(), prompt)
        elements = [doc.GetElement(r.ElementId) for r in refs]
    markers, seen = [], set()
    for e in elements:
        m = None
        if isinstance(e, DB.ElevationMarker):
            m = e
        elif isinstance(e, DB.ViewSection) and e.ViewType == ViewType.Elevation:
            m, unused = _marker_of_view(host, e)
        if m is not None and id_value(m.Id) not in seen:
            seen.add(id_value(m.Id))
            markers.append(m)
    if not markers:
        fail(u'У виборі немає марок Elevation.')
    return markers


def _marker_views(marker):
    views = []
    for slot in range(4):
        try:
            vid = marker.GetViewId(slot)
        except Exception:
            continue
        v = doc.GetElement(vid) if vid is not None else None
        if isinstance(v, DB.View):
            views.append(v)
    return views


def _marker_label(marker, views):
    return title(views[0]) if views else u'марка {}'.format(id_value(marker.Id))


def snap_elevation_markers():
    """Доводить напрям виду вибраних марок до найближчого кроку MK_STEP_DEG (поворот навколо центру марки).
    Відхилення більше MK_MAX_DEV_DEG не чіпається: це навмисний кут."""
    host = _active_plan()
    try:
        markers = _markers_of_selection(host, u'Виберіть марки Elevation для вирівнювання, потім Finish')
    except OperationCanceledException:
        return u'Скасовано.'
    step = math.radians(MK_STEP_DEG)
    tol = math.radians(MK_MAX_DEV_DEG)
    done, same, skipped, failed = [], 0, [], []
    group = TransactionGroup(doc, u'Sheet Toolkit: вирівняти марки Elevation')
    transaction = Transaction(doc, u'Вирівняти марки Elevation')
    group.Start()
    try:
        transaction.Start()
        for marker in markers:
            views = _marker_views(marker)
            label = _marker_label(marker, views)
            look = _flat_dir(views[0].ViewDirection) if views else None
            if look is None:
                skipped.append(u'{}: немає горизонтального виду'.format(label))
                continue
            angle = math.atan2(look.Y, look.X)
            target = round(angle / step) * step
            delta = target - angle
            if abs(delta) < 1e-7:
                same += 1
                continue
            if abs(delta) > tol:
                skipped.append(u'{}: відхилення {:.2f}° більше {}° — не чіпав'.format(
                    label, math.degrees(delta), MK_MAX_DEV_DEG))
                continue
            plan, centre = _marker_plan_and_centre(marker, host)
            if centre is None:
                skipped.append(u'{}: марки немає на цьому плані'.format(label))
                continue
            sub = SubTransaction(doc)
            sub.Start()
            try:
                axis = DB.Line.CreateBound(centre, centre.Add(XYZ(0, 0, 1)))
                DB.ElementTransformUtils.RotateElement(doc, marker.Id, axis, delta)
                doc.Regenerate()
                got = _flat_dir(views[0].ViewDirection)
                want = XYZ(math.cos(target), math.sin(target), 0.0)
                if got is None or got.DotProduct(want) < 0 or abs(got.X * want.Y - got.Y * want.X) > 1e-6:
                    raise ValueError(u'напрям виду не став рівним — відкат')
                sub.Commit()
                done.append(u'{}: {:+.3f}°'.format(label, math.degrees(delta)))
            except Exception as exc:
                if sub.GetStatus() == TransactionStatus.Started:
                    sub.RollBack()
                failed.append(u'{}: {}{}'.format(label, err_text(exc), err_where()))
            finally:
                sub.Dispose()
        if transaction.Commit() != TransactionStatus.Committed:
            fail(u'Revit відкотив транзакцію.')
        group.Assimilate()
    except Exception:
        if transaction.GetStatus() == TransactionStatus.Started:
            transaction.RollBack()
        if group.GetStatus() == TransactionStatus.Started:
            group.RollBack()
        raise
    finally:
        transaction.Dispose()
        group.Dispose()
    text = u'Вирівняно: {}. Уже рівні: {}. Крок {}°.\n\n'.format(len(done), same, MK_STEP_DEG)
    if done:
        text += u'Виправлено (поворот):\n' + u'\n'.join(done) + u'\n\n'
    if skipped:
        text += u'Пропущено:\n' + u'\n'.join(skipped) + u'\n\n'
    if failed:
        text += u'НЕ змінено (лишилися як були):\n' + u'\n'.join(failed) + u'\n\n'
    show_report(u'Вирівняти марки Elevation', text)
    return u'Вирівняно марок: {}. Уже рівні: {}.'.format(len(done), same) + (u' Не змінено: {}.'.format(len(failed)) if failed else u'')


def _world_corners(box):
    return [box.Transform.OfPoint(XYZ(x, y, z)) for x in (box.Min.X, box.Max.X)
            for y in (box.Min.Y, box.Max.Y) for z in (box.Min.Z, box.Max.Z)]


def _keep_view_in_place(view, corners):
    """Після зсуву марки Revit тягне за нею вид. Тут CropBox переписується в нових координатах так, щоб його світові
    кути (рамка й площина розрізу — синя лінія) стали там само, де були. Повертає найбільше неповернення (фути)."""
    inv = view.CropBox.Transform.Inverse
    pts = [inv.OfPoint(c) for c in corners]
    crop = view.CropBox
    crop.Min = XYZ(min(p.X for p in pts), min(p.Y for p in pts), min(p.Z for p in pts))
    crop.Max = XYZ(max(p.X for p in pts), max(p.Y for p in pts), max(p.Z for p in pts))
    view.CropBox = crop
    doc.Regenerate()
    worst = 0.0
    for a, b in zip(corners, _world_corners(view.CropBox)):
        worst = max(worst, a.DistanceTo(b))
    return worst


def _owned_snapshot(view):
    """{id: (ElementId, XYZ min)} анотацій, що належать цьому виду (текст, розміри, лінії, марки…)."""
    snap = {}
    try:
        for el in FilteredElementCollector(doc).WherePasses(DB.ElementOwnerViewFilter(view.Id)):
            try:
                bb = el.get_BoundingBox(view)
                if bb is not None:
                    snap[id_value(el.Id)] = (el.Id, bb.Transform.OfPoint(bb.Min))
            except Exception:
                continue
    except Exception:
        pass
    return snap


def _restore_owned(view, snap):
    """Якщо Revit разом із видом зсунув його анотації — повертає їх у площині виду на колишнє місце.
    Повертає (зсунулось, повернуто)."""
    normal = view.ViewDirection
    moved = fixed = 0
    for key, (el_id, was) in snap.items():
        el = doc.GetElement(el_id)
        if el is None:
            continue
        try:
            bb = el.get_BoundingBox(view)
            if bb is None:
                continue
            now_min = bb.Transform.OfPoint(bb.Min)
            d = XYZ(was.X - now_min.X, was.Y - now_min.Y, was.Z - now_min.Z)
            d = d - normal.Multiply(d.DotProduct(normal))   # лише в площині виду
            if d.GetLength() < 0.002:                       # ~0,6 мм
                continue
            moved += 1
            DB.ElementTransformUtils.MoveElement(doc, el_id, d)
            fixed += 1
        except Exception:
            continue
    return moved, fixed


def _move_markers_keep_views(host, markers, delta):
    """Зсуває марки на delta (фути, у площині плану); види лишаються на місці. Повертає (done, failed)."""
    done, failed = [], []
    group = TransactionGroup(doc, u'Sheet Toolkit: перемістити марку, вид лишається')
    transaction = Transaction(doc, u'Перемістити марку Elevation')
    group.Start()
    try:
        transaction.Start()
        for marker in markers:
            views = _marker_views(marker)
            label = _marker_label(marker, views)
            if not views:
                failed.append(u'{}: марка без видів'.format(label))
                continue
            plan, before = _marker_plan_and_centre(marker, host)
            if before is None:
                failed.append(u'{}: марки немає на цьому плані'.format(label))
                continue
            saved = [(v, _world_corners(v.CropBox), _owned_snapshot(v)) for v in views]
            sub = SubTransaction(doc)
            sub.Start()
            try:
                DB.ElementTransformUtils.MoveElement(doc, marker.Id, delta)
                doc.Regenerate()
                plan, now = _marker_plan_and_centre(marker, host)
                if now is None or math.hypot(now.X - before.X - delta.X, now.Y - before.Y - delta.Y) * 304.8 > 20.0:
                    raise ValueError(u'марка не стала в нове місце — відкат')
                notes = []
                for v, corners, snap in saved:
                    worst = _keep_view_in_place(v, corners)
                    if worst > MK_KEEP_TOL_FT:
                        raise ValueError(u'вид «{}» не вдалося лишити на місці (розбіжність {:.1f} мм) — відкат'.format(
                            title(v), worst * 304.8))
                    moved, fixed = _restore_owned(v, snap)
                    if moved:
                        notes.append(u'анотацій зсунулось разом із видом: {}, повернуто: {}'.format(moved, fixed))
                sub.Commit()
                done.append(label + (u' ({})'.format(u'; '.join(notes)) if notes else u''))
            except Exception as exc:
                if sub.GetStatus() == TransactionStatus.Started:
                    sub.RollBack()
                failed.append(u'{}: {}'.format(label, err_text(exc)))
            finally:
                sub.Dispose()
        if transaction.Commit() != TransactionStatus.Committed:
            fail(u'Revit відкотив транзакцію.')
        group.Assimilate()
    except Exception:
        if transaction.GetStatus() == TransactionStatus.Started:
            transaction.RollBack()
        if group.GetStatus() == TransactionStatus.Started:
            group.RollBack()
        raise
    finally:
        transaction.Dispose()
        group.Dispose()
    return done, failed


NUDGE_XAML = u'''
<Window xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation"
        xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml"
        Title="Перемістити марку Elevation" SizeToContent="WidthAndHeight" ResizeMode="NoResize"
        Topmost="True" ShowInTaskbar="False" WindowStyle="ToolWindow"
        FontFamily="Segoe UI Variable Text, Segoe UI, Arial" FontSize="13" Background="#F5F5F7">
  <StackPanel Margin="16" Width="280">
    <TextBlock TextWrapping="Wrap" Foreground="#6E6E73"
               Text="Виділіть марку на плані й рухайте стрілками (або клавішами ← ↑ → ↓, Shift = крок ×10). Вид стоїть на місці. Кожен крок скасовується Ctrl+Z."/>
    <Grid Margin="0,12,0,0" HorizontalAlignment="Center">
      <Grid.RowDefinitions><RowDefinition Height="Auto"/><RowDefinition Height="Auto"/><RowDefinition Height="Auto"/></Grid.RowDefinitions>
      <Grid.ColumnDefinitions><ColumnDefinition Width="Auto"/><ColumnDefinition Width="Auto"/><ColumnDefinition Width="Auto"/></Grid.ColumnDefinitions>
      <Button x:Name="btnUp" Grid.Row="0" Grid.Column="1" Content="↑" Width="52" Height="40" Margin="2" FontSize="18"/>
      <Button x:Name="btnLeft" Grid.Row="1" Grid.Column="0" Content="←" Width="52" Height="40" Margin="2" FontSize="18"/>
      <Button x:Name="btnRight" Grid.Row="1" Grid.Column="2" Content="→" Width="52" Height="40" Margin="2" FontSize="18"/>
      <Button x:Name="btnDown" Grid.Row="2" Grid.Column="1" Content="↓" Width="52" Height="40" Margin="2" FontSize="18"/>
    </Grid>
    <StackPanel Orientation="Horizontal" Margin="0,12,0,0" HorizontalAlignment="Center">
      <TextBlock Text="Крок, мм:" VerticalAlignment="Center" Margin="0,0,8,0"/>
      <ComboBox x:Name="cbStep" IsEditable="True" Width="80" Text="10">
        <ComboBoxItem Content="1"/><ComboBoxItem Content="5"/><ComboBoxItem Content="10"/>
        <ComboBoxItem Content="50"/><ComboBoxItem Content="100"/><ComboBoxItem Content="250"/>
      </ComboBox>
    </StackPanel>
    <Border BorderBrush="#E5E5EA" BorderThickness="0,1,0,0" Margin="0,14,0,10"/>
    <TextBlock Text="Двома кліками (як Move): від → до" FontWeight="SemiBold"/>
    <StackPanel Orientation="Horizontal" Margin="0,6,0,0">
      <RadioButton x:Name="rbFree" Content="Вільно" IsChecked="True" Margin="0,0,14,0"/>
      <RadioButton x:Name="rbX" Content="Лише ↔" Margin="0,0,14,0" ToolTip="Рух тільки по горизонталі екрана"/>
      <RadioButton x:Name="rbY" Content="Лише ↕" ToolTip="Рух тільки по вертикалі екрана"/>
    </StackPanel>
    <Button x:Name="btnPick" Content="Вказати: від → до" Margin="0,8,0,0" Padding="10,6"/>
    <TextBlock x:Name="tbStatus" TextWrapping="Wrap" Margin="0,12,0,0" Foreground="#3C3C43" MinHeight="34"/>
  </StackPanel>
</Window>
'''

_NUDGE = [None]


class MarkerNudgePanel(object):
    """Немодальна панель: рух виділеної марки Elevation стрілками з одразу видимим результатом у Revit.
    Вид (рамка й синя лінія) щоразу лишається на місці."""

    def __init__(self, uiapp):
        self.win = load_xaml(NUDGE_XAML)
        for n in u'btnUp btnDown btnLeft btnRight btnPick cbStep rbFree rbX rbY tbStatus'.split():
            setattr(self, n, self.win.FindName(n))
        self.handler = Handler()
        self.handler.on_error = self.set_status
        try:
            self.ev = ExternalEvent.Create(self.handler)
        except Exception:
            main_w = _RS_MAIN[0]
            self.handler = main_w.handler if main_w is not None else self.handler
            self.ev = main_w.ev if main_w is not None else None
        self.btnUp.Click += lambda s, e: self.queue_nudge(0, 1, False)
        self.btnDown.Click += lambda s, e: self.queue_nudge(0, -1, False)
        self.btnLeft.Click += lambda s, e: self.queue_nudge(-1, 0, False)
        self.btnRight.Click += lambda s, e: self.queue_nudge(1, 0, False)
        self.btnPick.Click += lambda s, e: self.queue(self.pick_move)
        self.win.PreviewKeyDown += self.on_key
        self.win.Closed += self.on_closed
        try:
            from System.Windows import SystemParameters
            self.win.WindowStartupLocation = WindowStartupLocation.Manual
            self.win.Left = max(0.0, SystemParameters.WorkArea.Width - 340.0)
            self.win.Top = 140.0
        except Exception:
            pass
        try:
            WindowInteropHelper(self.win).Owner = uiapp.MainWindowHandle
        except Exception:
            pass
        self.win.Show()

    def set_status(self, text):
        try:
            self.tbStatus.Text = text
        except Exception:
            pass

    def on_closed(self, s, e):
        _NUDGE[0] = None

    def on_key(self, s, e):
        from System.Windows.Input import Key, Keyboard, ModifierKeys
        from System.Windows.Controls import TextBox as NudgeTextBox
        if isinstance(e.OriginalSource, NudgeTextBox):
            return
        steps = {Key.Left: (-1, 0), Key.Right: (1, 0), Key.Up: (0, 1), Key.Down: (0, -1)}
        if e.Key in steps:
            e.Handled = True
            big = (int(Keyboard.Modifiers) & int(ModifierKeys.Shift)) != 0
            self.queue_nudge(steps[e.Key][0], steps[e.Key][1], big)

    def queue(self, work):
        self.handler.queue.append((u'nudge', lambda uiapp: self.safe(uiapp, work)))
        req = self.ev.Raise()
        if req != ExternalEventRequest.Accepted and req != ExternalEventRequest.Pending:
            self.handler.queue = []
            self.set_status(u'Revit зайнятий (активна команда). Спробуйте ще раз.')

    def queue_nudge(self, sx, sy, big):
        self.queue(lambda uiapp: self.nudge(uiapp, sx, sy, big))

    def safe(self, uiapp, work):
        try:
            work(uiapp)
        except OperationCanceledException:
            self.set_status(u'Скасовано.')
        except Exception as exc:
            self.set_status(u'✗ ' + err_text(exc))

    def prepare(self, uiapp):
        global uidoc, doc
        uidoc = uiapp.ActiveUIDocument
        doc = uidoc.Document if uidoc else None
        if doc is None or doc.IsFamilyDocument:
            fail(u'Відкрийте RVT-проєкт.')
        host = _active_plan()
        markers = _markers_of_selection(host, None, False)
        right = _flat_dir(host.RightDirection)
        up = _flat_dir(host.UpDirection)
        if right is None or up is None:
            fail(u'Не вдалося визначити напрям екрана плану.')
        return host, markers, right, up

    def step_ft(self, big):
        try:
            mm = float(unicode(self.cbStep.Text).replace(u',', u'.'))
        except Exception:
            fail(u'Крок має бути числом у мм.')
        if mm <= 0:
            fail(u'Крок має бути більшим за нуль.')
        return mm * (10.0 if big else 1.0) / 304.8

    def apply(self, host, markers, delta):
        done, failed = _move_markers_keep_views(host, markers, delta)
        mm = delta.GetLength() * 304.8
        if failed:
            self.set_status(u'✗ Не змінено: ' + u'; '.join(failed))
        else:
            self.set_status(u'✓ Марок: {}; зсув {:.1f} мм. Вид на місці.'.format(len(done), mm)
                            + (u' ' + u'; '.join(d for d in done if u'(' in d) if any(u'(' in d for d in done) else u''))

    def nudge(self, uiapp, sx, sy, big):
        host, markers, right, up = self.prepare(uiapp)
        step = self.step_ft(big)
        delta = right.Multiply(sx * step).Add(up.Multiply(sy * step))
        self.apply(host, markers, delta)

    def pick_move(self, uiapp):
        host, markers, right, up = self.prepare(uiapp)
        p1 = uidoc.Selection.PickPoint(u'Клік 1: де марка зараз (центр кола). Esc — скасувати')
        p2 = uidoc.Selection.PickPoint(u'Клік 2: куди перенести (Esc — скасувати)')
        d = XYZ(p2.X - p1.X, p2.Y - p1.Y, 0.0)
        dx, dy = d.DotProduct(right), d.DotProduct(up)
        if bool(self.rbX.IsChecked):
            dy = 0.0
        elif bool(self.rbY.IsChecked):
            dx = 0.0
        delta = right.Multiply(dx).Add(up.Multiply(dy))
        if delta.GetLength() < 1e-6:
            self.set_status(u'Нульове переміщення.')
            return
        self.apply(host, markers, delta)


def open_marker_nudge(uiapp):
    """Відкриває панель руху марки (кнопка «Перемістити марку» у Room Sets)."""
    panel = _NUDGE[0]
    if panel is not None:
        try:
            panel.win.Activate()
            return u'Панель руху марки вже відкрита.'
        except Exception:
            _NUDGE[0] = None
    _NUDGE[0] = MarkerNudgePanel(uiapp)
    return u'Панель руху марки відкрита: виділіть марку на плані й рухайте стрілками.'


# ---- ВИД ІЗ ВИДІЛЕНОГО: запам'ятати елементи + сторону, відкрити лист, вставити готовий вид ----
# Strip height (DIP): matches the bottom toolbar. The panel registers as a Win32 AppBar and sits on top of the taskbar.
VM_BAR_HEIGHT = 36.0

VM_XAML = u'''
<Window xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation"
        xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml"
        Title="View from Selection → Sheet" Height="36" ResizeMode="NoResize" WindowStyle="None"
        Topmost="False" ShowInTaskbar="False" ShowActivated="False"
        FontFamily="Segoe UI Variable Text, Segoe UI, Arial" FontSize="12" Background="{DynamicResource BarBg}" Foreground="{DynamicResource PillText}">
  <Window.Resources>
    <Style x:Key="PillB" TargetType="Button">
      <Setter Property="Foreground" Value="{DynamicResource PillText}"/>
      <Setter Property="Background" Value="{DynamicResource PillBg}"/>
      <Setter Property="Margin" Value="2,0"/>
      <Setter Property="Padding" Value="12,0"/>
      <Setter Property="Height" Value="22"/>
      <Setter Property="Cursor" Value="Hand"/>
      <Setter Property="Template">
        <Setter.Value>
          <ControlTemplate TargetType="Button">
            <Border x:Name="bd" Background="{TemplateBinding Background}" CornerRadius="11" Padding="{TemplateBinding Padding}">
              <ContentPresenter HorizontalAlignment="Center" VerticalAlignment="Center"/>
            </Border>
            <ControlTemplate.Triggers>
              <Trigger Property="IsMouseOver" Value="True"><Setter TargetName="bd" Property="Opacity" Value="0.85"/></Trigger>
              <Trigger Property="IsPressed" Value="True"><Setter TargetName="bd" Property="Opacity" Value="0.65"/></Trigger>
              <Trigger Property="IsEnabled" Value="False"><Setter TargetName="bd" Property="Opacity" Value="0.4"/></Trigger>
            </ControlTemplate.Triggers>
          </ControlTemplate>
        </Setter.Value>
      </Setter>
    </Style>
    <Style x:Key="PillR" TargetType="RadioButton">
      <Setter Property="Foreground" Value="{DynamicResource PillText}"/>
      <Setter Property="Margin" Value="2,0"/>
      <Setter Property="Padding" Value="12,0"/>
      <Setter Property="Height" Value="22"/>
      <Setter Property="Cursor" Value="Hand"/>
      <Setter Property="Template">
        <Setter.Value>
          <ControlTemplate TargetType="RadioButton">
            <Border x:Name="bd" Background="{DynamicResource PillBg}" CornerRadius="11" Padding="{TemplateBinding Padding}">
              <ContentPresenter HorizontalAlignment="Center" VerticalAlignment="Center"/>
            </Border>
            <ControlTemplate.Triggers>
              <Trigger Property="IsMouseOver" Value="True"><Setter TargetName="bd" Property="Background" Value="{DynamicResource PillHover}"/></Trigger>
              <Trigger Property="IsChecked" Value="True">
                <Setter TargetName="bd" Property="Background" Value="{DynamicResource SelBg}"/>
                <Setter Property="Foreground" Value="{DynamicResource SelText}"/>
              </Trigger>
            </ControlTemplate.Triggers>
          </ControlTemplate>
        </Setter.Value>
      </Setter>
    </Style>
    <Style x:Key="PillT" TargetType="ToggleButton">
      <Setter Property="Foreground" Value="{DynamicResource PillText}"/>
      <Setter Property="Margin" Value="2,0"/>
      <Setter Property="Padding" Value="12,0"/>
      <Setter Property="Height" Value="22"/>
      <Setter Property="Cursor" Value="Hand"/>
      <Setter Property="Template">
        <Setter.Value>
          <ControlTemplate TargetType="ToggleButton">
            <Border x:Name="bd" Background="{DynamicResource PillBg}" CornerRadius="11" Padding="{TemplateBinding Padding}">
              <ContentPresenter HorizontalAlignment="Center" VerticalAlignment="Center"/>
            </Border>
            <ControlTemplate.Triggers>
              <Trigger Property="IsMouseOver" Value="True"><Setter TargetName="bd" Property="Background" Value="{DynamicResource PillHover}"/></Trigger>
              <Trigger Property="IsChecked" Value="True">
                <Setter TargetName="bd" Property="Background" Value="{DynamicResource SelBg}"/>
                <Setter Property="Foreground" Value="{DynamicResource SelText}"/>
              </Trigger>
            </ControlTemplate.Triggers>
          </ControlTemplate>
        </Setter.Value>
      </Setter>
    </Style>
    <Style TargetType="TextBox">
      <Setter Property="Foreground" Value="{DynamicResource PillText}"/>
      <Setter Property="CaretBrush" Value="{DynamicResource PillText}"/>
      <Setter Property="Template">
        <Setter.Value>
          <ControlTemplate TargetType="TextBox">
            <Border Background="{DynamicResource PillBg}" CornerRadius="11" Height="22">
              <ScrollViewer x:Name="PART_ContentHost" Margin="12,0" VerticalAlignment="Center"/>
            </Border>
          </ControlTemplate>
        </Setter.Value>
      </Setter>
    </Style>
  </Window.Resources>
  <Border BorderBrush="{DynamicResource BarBorder}" BorderThickness="0,1,0,0">
    <Grid>
      <Grid.ColumnDefinitions>
        <ColumnDefinition Width="*"/><ColumnDefinition Width="Auto"/><ColumnDefinition Width="*"/>
      </Grid.ColumnDefinitions>
      <TextBlock x:Name="tbStatus" Grid.Column="0" Margin="16,0,12,0" VerticalAlignment="Center" FontSize="11"
                 Foreground="{DynamicResource Hint}" TextTrimming="CharacterEllipsis"/>
      <StackPanel Grid.Column="1" Orientation="Horizontal" VerticalAlignment="Center">
        <Button x:Name="btnCapture" Style="{StaticResource PillB}"
                ToolTip="1. Select elements in Revit (plan or 3D) and capture them">
          <StackPanel Orientation="Horizontal">
            <TextBlock Text="Capture"/>
            <TextBlock x:Name="tbSel" Margin="6,0,0,0" Foreground="{DynamicResource SelText}" FontWeight="SemiBold"/>
          </StackPanel>
        </Button>
        <Border Width="14"/>
        <StackPanel x:Name="gridSide" Orientation="Horizontal" ToolTip="2. Side: viewing direction (like the elevation marker arrow on the plan)">
          <RadioButton x:Name="rbUp" GroupName="side" Style="{StaticResource PillR}" Content="↑" Width="28" Padding="0"/>
          <RadioButton x:Name="rbLeft" GroupName="side" Style="{StaticResource PillR}" Content="←" Width="28" Padding="0"/>
          <RadioButton x:Name="rbRight" GroupName="side" Style="{StaticResource PillR}" Content="→" Width="28" Padding="0"/>
          <RadioButton x:Name="rbDown" GroupName="side" Style="{StaticResource PillR}" Content="↓" Width="28" Padding="0"/>
        </StackPanel>
        <Border Width="14"/>
        <RadioButton x:Name="rbElev" GroupName="kind" Style="{StaticResource PillR}" Content="Elevation" IsChecked="True"
                     ToolTip="Elevation: marker on the plan"/>
        <RadioButton x:Name="rbSect" GroupName="kind" Style="{StaticResource PillR}" Content="Section"/>
        <RadioButton x:Name="rbPlan" GroupName="kind" Style="{StaticResource PillR}" Content="Plan"
                     ToolTip="Floor Plan cropped to the selection (for horizontal items). No side needed"/>
        <RadioButton x:Name="rbRcp" GroupName="kind" Style="{StaticResource PillR}" Content="RCP"
                     ToolTip="Reflected Ceiling Plan cropped to the selection. No side needed"/>
        <Border Width="14"/>
        <ToggleButton x:Name="chkIso" Style="{StaticResource PillT}" Content="Isolate selected" IsChecked="True"
                      ToolTip="Everything else is hidden in the view"/>
        <Grid Width="150" Margin="2,0,0,0">
          <TextBox x:Name="tbName" ToolTip="View label (optional)"/>
          <TextBlock Text="View label" Margin="12,0,0,0" VerticalAlignment="Center" IsHitTestVisible="False" Foreground="{DynamicResource Hint}">
            <TextBlock.Style>
              <Style TargetType="TextBlock">
                <Setter Property="Visibility" Value="Collapsed"/>
                <Style.Triggers>
                  <DataTrigger Binding="{Binding Text, ElementName=tbName}" Value="">
                    <Setter Property="Visibility" Value="Visible"/>
                  </DataTrigger>
                </Style.Triggers>
              </Style>
            </TextBlock.Style>
          </TextBlock>
        </Grid>
        <Border Width="14"/>
        <Button x:Name="btnInsert" Style="{StaticResource PillB}" Background="{DynamicResource SelBg}" Foreground="{DynamicResource SelText}" FontWeight="SemiBold"
                Content="Place on sheet ▸" ToolTip="3. Open the target sheet and place the view"/>
      </StackPanel>
      <StackPanel Grid.Column="2" Orientation="Horizontal" HorizontalAlignment="Right" VerticalAlignment="Center">
        <StackPanel x:Name="swBar" Orientation="Horizontal" Margin="0,0,8,0">
          <RadioButton x:Name="swVm" GroupName="barview" Style="{StaticResource PillR}" Content="View Creation" Padding="10,0"
                       ToolTip="Show only the View Creation bar"/>
          <RadioButton x:Name="swAnn" GroupName="barview" Style="{StaticResource PillR}" Content="Annotations" Padding="10,0"
                       ToolTip="Show only the Annotations bar"/>
          <RadioButton x:Name="swBoth" GroupName="barview" Style="{StaticResource PillR}" Content="Both" Padding="10,0"
                       ToolTip="Show both bars at once"/>
        </StackPanel>
        <Button x:Name="btnClose" Style="{StaticResource PillB}" Background="Transparent" Foreground="{DynamicResource Hint}"
                Content="✕" Width="24" Padding="0" Margin="0,0,10,0" ToolTip="Close"/>
      </StackPanel>
    </Grid>
  </Border>
</Window>
'''

_VM = [None]


def _sheet_plan_of_view(view):
    """План, що стоїть на тому ж аркуші, де й `view` (кей-план поруч із 3D)."""
    try:
        for port in FilteredElementCollector(doc).OfClass(Viewport):
            if port.ViewId == view.Id:
                sheet = doc.GetElement(port.SheetId)
                for ident in sheet.GetAllViewports():
                    other = doc.GetElement(doc.GetElement(ident).ViewId)
                    if isinstance(other, DB.ViewPlan) and not other.IsTemplate and other.GenLevel is not None \
                            and other.ViewType == ViewType.FloorPlan:
                        return other
    except Exception:
        pass
    return None


def _host_plan_for(elements, active):
    """План для марок Elevation: активний план, інакше план на тому ж аркуші, інакше найближчий за рівнем."""
    if isinstance(active, DB.ViewPlan) and not active.IsTemplate and active.GenLevel is not None \
            and active.ViewType == ViewType.FloorPlan:
        return active
    found = _sheet_plan_of_view(active)
    if found is not None:
        return found
    low, high = bounds(elements)
    best, gap = None, None
    for v in FilteredElementCollector(doc).OfClass(DB.ViewPlan):
        if v.IsTemplate or v.GenLevel is None or v.ViewType != ViewType.FloorPlan:
            continue
        g = abs(v.GenLevel.Elevation - low.Z)
        if gap is None or g < gap:
            best, gap = v, g
    return best


def _set_ceiling_range(view, level, low, high):
    """RCP бачить лише те, що ВИЩЕ за Cut plane: ставимо Cut трохи нижче за виділене, Top - над ним.
    Порядок кроків важливий: Revit вимагає Top >= Cut >= Bottom >= View Depth на кожному кроці."""
    P = DB.PlanViewPlane
    base, margin, big = level.Elevation, 50.0 / 304.8, 500.0
    cut = low.Z - base - margin
    top = max(high.Z - base + margin, cut + margin)
    bottom = cut - 1.0
    vr = view.GetViewRange()
    try:
        def put(plane, off):
            vr.SetLevelId(plane, level.Id)
            vr.SetOffset(plane, off)
        put(P.TopClipPlane, big)
        put(P.ViewDepthPlane, -big)
        put(P.BottomClipPlane, -big)
        put(P.CutPlane, cut)
        put(P.BottomClipPlane, bottom)
        put(P.ViewDepthPlane, bottom)
        put(P.TopClipPlane, top)
        view.SetViewRange(vr)
    finally:
        vr.Dispose()


def _crop_plan_to(view, elements, margin_ft):
    low, high = bounds(elements)
    box = view.CropBox
    inv = box.Transform.Inverse
    pts = [inv.OfPoint(XYZ(x, y, z)) for x in (low.X, high.X) for y in (low.Y, high.Y) for z in (low.Z, high.Z)]
    new_box = DB.BoundingBoxXYZ()
    new_box.Transform = box.Transform
    new_box.Min = XYZ(min(p.X for p in pts) - margin_ft, min(p.Y for p in pts) - margin_ft, box.Min.Z)
    new_box.Max = XYZ(max(p.X for p in pts) + margin_ft, max(p.Y for p in pts) + margin_ft, box.Max.Z)
    view.CropBoxActive = True
    view.CropBox = new_box
    view.CropBoxVisible = False


def _elements_level(elements, host):
    """Рівень, на якому стоять виділені елементи (як у Properties -> Level); інакше рівень плану-хоста; інакше None.
    Рівні різних зон (LEVEL 34 MOB, LEVEL 39_YZH...) мають близькі позначки, тож шукати за Z не можна."""
    counts, ids = {}, {}
    for el in elements:
        lid = None
        try:
            lid = el.LevelId
        except Exception:
            lid = None
        if lid is None or lid == ElementId.InvalidElementId:
            for bip in (BuiltInParameter.FAMILY_LEVEL_PARAM, BuiltInParameter.SCHEDULE_LEVEL_PARAM,
                        BuiltInParameter.INSTANCE_REFERENCE_LEVEL_PARAM):
                try:
                    p = el.get_Parameter(bip)
                    if p is not None and p.HasValue and p.AsElementId() != ElementId.InvalidElementId:
                        lid = p.AsElementId()
                        break
                except Exception:
                    continue
        if lid is None or lid == ElementId.InvalidElementId:
            continue
        key = id_value(lid)
        counts[key] = counts.get(key, 0) + 1
        ids[key] = lid
    for key in sorted(counts, key=lambda k: -counts[k]):
        level = doc.GetElement(ids[key])
        if isinstance(level, DB.Level):
            return level
    try:
        if host is not None and host.GenLevel is not None:
            return host.GenLevel
    except Exception:
        pass
    return None


BROWSER_PARAMS = [u'FOLDER', u'SUB-FOLDER', u'LEVEL', u'UNIT', u'UNIT TYPE', u'ROOM AND TYPE']


def _copy_browser_params(view, donors):
    """Параметри групування Project Browser (FOLDER, SUB-FOLDER, LEVEL, UNIT...) беремо з виду-сусіда на листі,
    а якщо його немає - з самого листа. Так новий вид потрапляє в ту саму папку, а не в папку дубльованого плану."""
    for name in BROWSER_PARAMS:
        value = None
        for donor in donors:
            if donor is None:
                continue
            try:
                p = donor.LookupParameter(name)
                if p is not None and p.HasValue and p.StorageType == DB.StorageType.String and p.AsString():
                    value = p.AsString()
                    break
            except Exception:
                continue
        try:
            dest = view.LookupParameter(name)
            if dest is not None and not dest.IsReadOnly and dest.StorageType == DB.StorageType.String:
                dest.Set(value or u'')
        except Exception:
            pass


def plan_view_from_selection(elements, kind, style_view, name, label, isolate, warnings, host=None, sheet=None):
    """Floor Plan (kind='plan') або Reflected Ceiling Plan (kind='rcp') лише для `elements` - для горизонтальних
    виробів (стільниці, плити, стелі). Рівень - найближчий не вище за низ виділеного. Рамка - габарит з полем."""
    low, high = bounds(elements)
    family = DB.ViewFamily.CeilingPlan if kind == 'rcp' else DB.ViewFamily.FloorPlan
    types = [t for t in FilteredElementCollector(doc).OfClass(DB.ViewFamilyType) if t.ViewFamily == family]
    if not types:
        fail(u'The project has no {} view type.'.format(u'Reflected Ceiling Plan' if kind == 'rcp' else u'Floor Plan'))
    level = _elements_level(elements, host)
    if level is None:
        levels = sorted(FilteredElementCollector(doc).OfClass(DB.Level), key=lambda l: l.Elevation)
        if not levels:
            fail(u'The project has no levels.')
        level = levels[0]
        for lv in levels:
            if lv.Elevation <= low.Z + 0.05:
                level = lv
        warnings.append(u'Element level not found, used the nearest level by elevation: ' + title(level))
    view = None
    try:
        view = DB.ViewPlan.Create(doc, types[0].Id, level.Id)
    except Exception as exc:
        # Revit не дає другий план цього типу на рівні: дублюємо існуючий
        for other in FilteredElementCollector(doc).OfClass(DB.ViewPlan):
            try:
                if (not other.IsTemplate and other.GenLevel is not None and other.GenLevel.Id == level.Id
                        and doc.GetElement(other.GetTypeId()).ViewFamily == family):
                    view = doc.GetElement(other.Duplicate(DB.ViewDuplicateOption.Duplicate))
                    break
            except Exception:
                continue
        if view is None:
            fail(u'Could not create {}: {}'.format(u'RCP' if kind == 'rcp' else u'plan', err_text(exc).split(u'\n')[0]))
    if style_view is not None:
        configure_view_soft(style_view, view)
    else:
        try:
            view.ViewTemplateId = ElementId.InvalidElementId
        except Exception:
            pass
    view.Name = name
    if label:
        dest = view.get_Parameter(BuiltInParameter.VIEW_DESCRIPTION)
        if dest and not dest.IsReadOnly:
            dest.Set(label)
    _copy_browser_params(view, [style_view, sheet])
    doc.Regenerate()
    if kind == 'rcp':
        try:
            _set_ceiling_range(view, level, low, high)
        except Exception as exc:
            warnings.append(u'RCP View Range was not set: ' + err_text(exc).split(u'\n')[0])
    try:
        _crop_plan_to(view, elements, 150.0 / 304.8)
    except Exception as exc:
        warnings.append(u'View crop was not applied: ' + err_text(exc).split(u'\n')[0])
    if isolate:
        try:
            isolate_stones(view, elements)
        except Exception as exc:
            warnings.append(u'Isolating the selection failed: ' + err_text(exc).split(u'\n')[0])
    return view


def view_from_selection(elements, look, kind, host, style_view, name, label, isolate, warnings, sheet=None):
    """Section або Elevation сторони `look` (напрям погляду на плані) лише для `elements`. Рамка охоплює вибране
    з полями, площина розрізу стоїть перед ним. kind='plan' / 'rcp' - горизонтальний вид без сторони.
    Працює всередині відкритої транзакції викликача."""
    if kind in ('plan', 'rcp'):
        return plan_view_from_selection(elements, kind, style_view, name, label, isolate, warnings, host, sheet)
    low, high = bounds(elements)
    mid = low.Add(high).Multiply(0.5)
    toward = look.Negate()                     # ViewDirection вказує на глядача
    side = {'n': (toward.X, toward.Y), 'c': (mid.X * _MM, mid.Y * _MM), 'letter': name, 'marker': None}
    type_id, elev_hint = None, None
    if style_view is not None:
        family = doc.GetElement(style_view.GetTypeId())
        if getattr(family, 'ViewFamily', None) == DB.ViewFamily.Section:
            type_id = family.Id
        elif getattr(family, 'ViewFamily', None) == DB.ViewFamily.Elevation:
            elev_hint = family.Id
    if type_id is None:
        found = [t for t in FilteredElementCollector(doc).OfClass(DB.ViewFamilyType) if t.ViewFamily == DB.ViewFamily.Section]
        if not found:
            fail(u'The project has no Section view type.')
        type_id = found[0].Id
    view = None
    for attempt in (0, 1):
        conv = CLEAN_CONV['v'] if attempt == 0 else -CLEAN_CONV['v']
        view = DB.ViewSection.CreateSection(doc, type_id, _clean_box(side, elements, conv, None))
        doc.Regenerate()
        vd = view.ViewDirection
        if vd.X * toward.X + vd.Y * toward.Y > 0:
            CLEAN_CONV['v'] = conv
            break
        doc.Delete(view.Id)
        view = None
    if view is None:
        fail(u'Could not turn the view to the chosen side.')
    if kind == 'elevation':
        ELEV['host'] = host
        ELEV['errors'] = []
        upgraded = upgrade_to_elevation(view, elev_hint, None) if host is not None else None
        if upgraded is not None:
            view = upgraded
        else:
            warnings.append(u'Could not create Elevation, kept Section' + (
                u': ' + ELEV['errors'][0] if ELEV.get('errors') else u' (no host plan for the marker)'))
    if style_view is not None:
        configure_view_soft(style_view, view)
    view.Name = name
    if label:
        dest = view.get_Parameter(BuiltInParameter.VIEW_DESCRIPTION)
        if dest and not dest.IsReadOnly:
            dest.Set(label)
    try:
        view.CropBoxActive, view.CropBoxVisible = True, False
    except Exception:
        pass
    if isolate:
        try:
            isolate_stones(view, elements)
        except Exception as exc:
            warnings.append(u'Isolating the selection failed: ' + err_text(exc).split(u'\n')[0])
    return view


class ViewMakerPanel(object):
    """Немодальна панель: 1) запам'ятати виділене, 2) сторона, 3) на відкритому листі «Вставити»."""

    def __init__(self, uiapp):
        self.win = load_xaml(VM_XAML)
        for n in u'btnCapture btnInsert tbSel tbStatus tbName chkIso rbUp rbDown rbLeft rbRight rbElev rbSect rbPlan rbRcp gridSide btnClose swVm swAnn swBoth'.split():
            setattr(self, n, self.win.FindName(n))
        self.theme, self.tick, self.susp, self.abar_hwnd, self.revit_hwnd = None, 0, False, None, 0
        self.hidden = False   # смугу сховано перемикачем (вікно живе, резерв місця знято)
        self.apply_theme()
        self.handler = Handler()
        self.handler.on_error = self.set_status
        try:
            self.ev = ExternalEvent.Create(self.handler)
        except Exception:
            main_w = _RS_MAIN[0]
            self.handler = main_w.handler if main_w is not None else self.handler
            self.ev = main_w.ev if main_w is not None else None
        self.ids = []
        self.host_id = None
        self.right, self.up = XYZ.BasisX, XYZ.BasisY
        self.btnCapture.Click += lambda s, e: self.queue(self.capture)
        self.btnInsert.Click += lambda s, e: self.queue(self.insert)
        for rb in (self.rbElev, self.rbSect, self.rbPlan, self.rbRcp):
            rb.Checked += self.on_kind
        self.btnClose.Click += lambda s, e: self.win.Close()
        self.swVm.Click += lambda s, e: bar_switch(u'vm')
        self.swAnn.Click += lambda s, e: bar_switch(u'ann')
        self.swBoth.Click += lambda s, e: bar_switch(u'both')
        self.win.Closing += lambda s, e: self.on_closing()
        self.timer = DispatcherTimer()
        self.timer.Interval = TimeSpan.FromMilliseconds(400)
        self.timer.Tick += lambda s, e: self.watch()
        self.timer.Start()
        self.win.Closed += self.on_closed
        self.dock(uiapp)

    def dock(self, uiapp):
        """AppBar at the bottom of the screen (on top of the taskbar): Windows shrinks the work area,
        so maximized Revit is not covered. Falls back to a plain window if the AppBar fails."""
        w = self.win
        self.abar_hwnd = None
        try:
            self.revit_hwnd = uiapp.MainWindowHandle.ToInt64()
        except Exception:
            self.revit_hwnd = 0
        w.WindowStartupLocation = WindowStartupLocation.Manual
        try:
            WindowInteropHelper(w).Owner = uiapp.MainWindowHandle
        except Exception:
            pass
        try:
            WindowInteropHelper(w).EnsureHandle()
            from System.Windows import SystemParameters
            wa = SystemParameters.WorkArea
            self.place(wa.Left, wa.Bottom - VM_BAR_HEIGHT, wa.Width, VM_BAR_HEIGHT)
        except Exception:
            pass
        w.Show()
        self.abar_apply()
        try:
            bar_sync()
        except Exception as ex:
            tk_log(u'view maker switch: {}'.format(ex))

    def apply_theme(self):
        """Colors follow the Windows app theme (same palette as the annotation bar)."""
        t = u'dark' if ann_sys_dark() else u'light'
        if t == self.theme:
            return
        self.theme = t
        pal = ANN_BAR_PAL[t]
        res = self.win.Resources
        for key, val in ((u'BarBg', u'#' + pal['card_d'][-6:]), (u'BarBorder', pal['border_d']),
                         (u'PillBg', pal['pill']), (u'PillHover', pal['pill_h']), (u'PillText', pal['pill_t']),
                         (u'SelBg', pal['seg_sel_bg']), (u'SelText', pal['seg_sel_t']), (u'Hint', pal['hint'])):
            res[key] = ann_brush(val)

    def watch(self):
        """Every 2 s: re-check the Windows theme. Revit minimized: release the reserved space; restored: reserve again."""
        self.tick += 1
        if self.tick % 5 == 0:
            try:
                self.apply_theme()
            except Exception as ex:
                tk_log(u'view maker theme: {}'.format(ex))
        if self.hidden:
            return
        try:
            import ctypes
            iconic = bool(ctypes.windll.user32.IsIconic(ctypes.c_void_p(self.revit_hwnd)))
        except Exception:
            return
        if iconic:
            if self.abar_hwnd:
                self.abar_remove()
                self.susp = True
        elif self.susp:
            self.susp = False
            self.abar_apply()
        elif self.abar_hwnd:
            abar_check()

    def on_closing(self):
        try:
            self.timer.Stop()
        except Exception:
            pass
        self.abar_remove()

    def place(self, left, top, width, height):
        w = self.win
        w.Width = float(width)
        w.Height = float(height)
        w.Left = float(left)
        w.Top = float(top)

    def abar_apply(self):
        if abar_set(u'vm', 1, self.win, lambda width: VM_BAR_HEIGHT, self.place):
            self.abar_hwnd = True

    def abar_remove(self):
        abar_drop(u'vm')
        self.abar_hwnd = None

    def set_status(self, text):
        try:
            self.tbStatus.Text = (text or u'').replace(u'\n', u'  ')
            self.tbStatus.ToolTip = text
        except Exception:
            pass

    def bar_hide(self):
        """Сховати смугу, не закриваючи її: стан (захоплене виділення, сторона, назва) лишається."""
        if self.hidden:
            return
        self.hidden = True
        self.susp = False
        self.abar_remove()
        try:
            self.win.Hide()
        except Exception:
            pass

    def bar_show(self):
        if not self.hidden:
            return
        self.hidden = False
        try:
            self.win.Show()
        except Exception:
            pass
        self.abar_apply()

    def sw_paint(self, state):
        """Підсвітити активний сегмент перемикача View Creation / Annotations / Both."""
        for rb, key in ((self.swVm, u'vm'), (self.swAnn, u'ann'), (self.swBoth, u'both')):
            try:
                rb.IsChecked = (key == state)
            except Exception:
                pass

    def on_closed(self, s, e):
        _VM[0] = None
        try:
            bar_after_close(u'vm')
        except Exception as ex:
            tk_log(u'view maker closed: {}'.format(ex))

    def on_kind(self, s, e):
        """План / RCP не мають сторони: стрілки вимикаємо."""
        horizontal = bool(self.rbPlan.IsChecked) or bool(self.rbRcp.IsChecked)
        self.gridSide.IsEnabled = not horizontal
        self.gridSide.Opacity = 0.3 if horizontal else 1.0

    def queue(self, work):
        self.handler.queue.append((u'viewmaker', lambda uiapp: self.safe(uiapp, work)))
        req = self.ev.Raise()
        if req != ExternalEventRequest.Accepted and req != ExternalEventRequest.Pending:
            self.handler.queue = []
            self.set_status(u'Revit is busy (a command is active). Try again.')

    def safe(self, uiapp, work):
        try:
            work(uiapp)
        except OperationCanceledException:
            self.set_status(u'Cancelled.')
        except Exception as exc:
            print(traceback.format_exc())
            self.set_status(u'✗ ' + err_text(exc))

    def prepare(self, uiapp):
        global uidoc, doc
        uidoc = uiapp.ActiveUIDocument
        doc = uidoc.Document if uidoc else None
        if doc is None or doc.IsFamilyDocument:
            fail(u'Open an RVT project.')

    def capture(self, uiapp):
        self.prepare(uiapp)
        elements = []
        for ident in uidoc.Selection.GetElementIds():
            el = doc.GetElement(ident)
            if el is None or isinstance(el, (DB.View, DB.ElevationMarker, DB.Viewport)):
                continue
            cat = el.Category
            if cat is None or cat.CategoryType != DB.CategoryType.Model or el.get_BoundingBox(None) is None:
                continue
            elements.append(el)
        if not elements:
            fail(u'First select model elements in Revit (not views or annotations).')
        host = _host_plan_for(elements, uidoc.ActiveView)
        self.ids = [e.Id for e in elements]
        self.host_id = host.Id if host is not None else None
        r = _flat_dir(host.RightDirection) if host is not None else None
        u = _flat_dir(host.UpDirection) if host is not None else None
        self.right, self.up = (r or XYZ.BasisX), (u or XYZ.BasisY)
        self.tbSel.Text = u'\u00d7{}'.format(len(elements))
        self.tbSel.ToolTip = (u'Host plan for the marker: ' + title(host)) if host is not None \
            else u'No host plan found for the marker: Section will be used.'
        self.set_status(u'✓ Captured {}. {} Choose a side, open a sheet and press “Place on sheet”.'.format(
            len(elements), (u'Plan: ' + title(host) + u'.') if host is not None else u'No host plan for the marker: Section will be used.'))

    def chosen_side(self):
        for rb, sx, sy in ((self.rbUp, 0, 1), (self.rbDown, 0, -1), (self.rbLeft, -1, 0), (self.rbRight, 1, 0)):
            if bool(rb.IsChecked):
                return sx, sy
        fail(u'Choose a side (arrow): the viewing direction.')

    def insert(self, uiapp):
        self.prepare(uiapp)
        if not self.ids:
            fail(u'First capture the selected elements.')
        sheet = uidoc.ActiveView
        if not isinstance(sheet, DB.ViewSheet):
            fail(u'Open a sheet (the sheet itself, no activated view) and press again.')
        elements = [doc.GetElement(i) for i in self.ids]
        if any(e is None for e in elements):
            fail(u'The captured elements no longer exist in the model. Select them again.')
        if bool(self.rbPlan.IsChecked):
            kind = 'plan'
        elif bool(self.rbRcp.IsChecked):
            kind = 'rcp'
        else:
            kind = 'elevation' if bool(self.rbElev.IsChecked) else 'section'
        if kind in ('plan', 'rcp'):
            sx, sy, look = 0, 0, None
        else:
            sx, sy = self.chosen_side()
            look = self.right.Multiply(sx).Add(self.up.Multiply(sy))
        host = doc.GetElement(self.host_id) if self.host_id is not None else None
        style_view, style_type = None, None
        for port, v in wall_slots(sheet):
            if is_section_like(v):
                style_view, style_type = v, port.GetTypeId()
                break
        text = (self.tbName.Text or u'').strip()
        used = [v.Name for v in FilteredElementCollector(doc).OfClass(DB.View)]
        if kind == 'plan':
            default = u'{} - plan'.format(sheet.SheetNumber)
        elif kind == 'rcp':
            default = u'{} - RCP'.format(sheet.SheetNumber)
        else:
            arrow = {(0, 1): u'↑', (0, -1): u'↓', (-1, 0): u'←', (1, 0): u'→'}[(sx, sy)]
            default = u'{} - view {}'.format(sheet.SheetNumber, arrow)
        name = free_name(text or default, used)
        outline = sheet.Outline
        centre = XYZ((outline.Min.U + outline.Max.U) / 2.0, (outline.Min.V + outline.Max.V) / 2.0, 0.0)
        warnings = []
        group = TransactionGroup(doc, u'Sheet Toolkit: view from selection')
        transaction = Transaction(doc, u'View from selection on sheet')
        group.Start()
        try:
            transaction.Start()
            view = view_from_selection(elements, look, kind, host, style_view, name, text,
                                       bool(self.chkIso.IsChecked), warnings, sheet)
            port = _add_port(sheet, view, style_type, centre)
            if transaction.Commit() != TransactionStatus.Committed:
                fail(u'Revit rolled the transaction back.')
            group.Assimilate()
        except Exception:
            if transaction.GetStatus() == TransactionStatus.Started:
                transaction.RollBack()
            if group.GetStatus() == TransactionStatus.Started:
                group.RollBack()
            raise
        finally:
            transaction.Dispose()
            group.Dispose()
        try:
            uidoc.Selection.SetElementIds(List[ElementId]([port.Id]))
        except Exception:
            pass
        self.set_status(u'✓ {} “{}” placed on sheet {}: centred, move it where needed.'.format(
            {ViewType.Elevation: u'Elevation', ViewType.FloorPlan: u'Plan', ViewType.CeilingPlan: u'RCP'}.get(
                view.ViewType, u'Section'), view.Name, sheet.SheetNumber)
            + (u'\n⚠ ' + u'; '.join(warnings) if warnings else u''))


def open_view_maker(uiapp):
    """Відкриває панель «Вид із виділеного → лист» (кнопка у Room Sets)."""
    panel = _VM[0]
    if panel is not None:
        try:
            if panel.hidden:
                panel.bar_show()
                bar_sync()
            panel.win.Activate()
            return u'The “View from Selection” panel is already open.'
        except Exception:
            _VM[0] = None
    _VM[0] = ViewMakerPanel(uiapp)
    return u'Panel open: select elements, capture, choose a side, open a sheet and place.'


class RsbHandler(IExternalEventHandler):
    """Runs Room Set Builder actions in a valid Revit API context."""
    def __init__(self, runner):
        self.runner = runner

    def Execute(self, app):
        try:
            self.runner(app)
        except Exception:
            print(traceback.format_exc())

    def GetName(self):
        return u'Room Set Builder'


# ---------------------------------------------------------------------------
# Оновити Title: легенда "UNIT NUMBER" для вибраних листів
# ---------------------------------------------------------------------------
UNIT_LEGEND_RE = re.compile(r'UNIT\s+NUMBER.*?L(\d+)_(\d{4})\s*$', re.I)
UNIT_IN_TEXT_RE = re.compile(r'(?<![A-Z0-9])UNIT\s+(\d{4})(?!\d)', re.I)


def unit_legends():
    """Legend views named like '00 - UNIT NUMBER L37_4508' -> [(view, construction level, marketing unit)]."""
    found = []
    for view in FilteredElementCollector(doc).OfClass(View):
        try:
            if view.IsTemplate or view.ViewType != ViewType.Legend:
                continue
            match = UNIT_LEGEND_RE.search(title(view))
        except Exception:
            continue
        if match:
            found.append((view, match.group(1), match.group(2)))
    return sorted(found, key=lambda x: title(x[0]))


def is_unit_legend(view):
    try:
        return view.ViewType == ViewType.Legend and UNIT_LEGEND_RE.search(title(view)) is not None
    except Exception:
        return False


def selected_sheets_in_browser():
    """Sheets from the current Revit selection: sheets themselves, views selected in the browser (their sheets),
    and viewports/elements picked on the active sheet."""
    found = {}
    def add(sheet):
        if isinstance(sheet, ViewSheet) and not sheet.IsPlaceholder:
            found[id_value(sheet.Id)] = sheet
    try:
        ids = list(uidoc.Selection.GetElementIds())
    except Exception:
        ids = []
    for ident in ids:
        item = doc.GetElement(ident)
        if isinstance(item, ViewSheet):
            add(item)
        elif isinstance(item, Viewport):
            add(doc.GetElement(item.SheetId))
        elif isinstance(item, View):
            for port in FilteredElementCollector(doc).OfClass(Viewport):
                if port.ViewId == item.Id:
                    add(doc.GetElement(port.SheetId))
        elif item is not None and isinstance(uidoc.ActiveView, ViewSheet):
            add(uidoc.ActiveView)
    return sorted(found.values(), key=lambda s: s.SheetNumber)


def sheet_unit_numbers(sheet):
    """Distinct 'UNIT ####' values found in the sheet's own texts, in text/drafting views on it and in its name."""
    units = []

    def scan(text):
        for match in UNIT_IN_TEXT_RE.finditer(text or u''):
            if match.group(1) not in units:
                units.append(match.group(1))
    for note in FilteredElementCollector(doc, sheet.Id).OfClass(TextNote):
        scan(note.Text)
    for ident in sheet.GetAllViewports():
        port = doc.GetElement(ident)
        view = doc.GetElement(port.ViewId)
        if view is None or is_unit_legend(view):
            continue
        if view.ViewType in (ViewType.Legend, ViewType.DraftingView):
            for note in FilteredElementCollector(doc, view.Id).OfClass(TextNote):
                scan(note.Text)
    if not units:
        scan(sheet.Name)
    return units


def sheet_frame(sheet):
    for block in FilteredElementCollector(doc, sheet.Id).OfCategory(BuiltInCategory.OST_TitleBlocks).WhereElementIsNotElementType():
        box = block.get_BoundingBox(sheet)
        if box is not None:
            return box
    return None


def unit_legend_ports(sheet, only=None):
    result = []
    for ident in sheet.GetAllViewports():
        port = doc.GetElement(ident)
        view = doc.GetElement(port.ViewId)
        if view is not None and is_unit_legend(view) and (only is None or view.Id == only.Id):
            result.append((port, view))
    return result


def template_placement(template):
    """Bottom-right corner of the template legend on its sheet, measured from the title block's bottom-right corner."""
    ports = []
    for port in FilteredElementCollector(doc).OfClass(Viewport):
        if port.ViewId == template.Id:
            sheet = doc.GetElement(port.SheetId)
            if sheet is not None:
                ports.append((sheet.SheetNumber, sheet, port))
    if not ports:
        return None
    ports.sort(key=lambda x: x[0])
    sheet, port = ports[0][1], ports[0][2]
    outline, frame = port.GetBoxOutline(), sheet_frame(sheet)
    data = {'type': port.GetTypeId(), 'sheet': sheet.SheetNumber, 'frame': frame is not None,
            'center': port.GetBoxCenter(), 'right': outline.MaximumPoint.X, 'bottom': outline.MinimumPoint.Y}
    if frame is not None:
        data['dx'] = frame.Max.X - outline.MaximumPoint.X
        data['dy'] = outline.MinimumPoint.Y - frame.Min.Y
    return data


def place_unit_legend(sheet, legend, ref):
    frame = sheet_frame(sheet)
    start = XYZ((frame.Min.X + frame.Max.X) / 2.0, (frame.Min.Y + frame.Max.Y) / 2.0, 0) if frame is not None else ref['center']
    if not Viewport.CanAddViewToSheet(doc, sheet.Id, legend.Id):
        raise ValueError(u'Легенду не можна розмістити на листі.')
    port = Viewport.Create(doc, sheet.Id, legend.Id, start)
    if ref is not None and ref['type'] is not None and ref['type'] != ElementId.InvalidElementId:
        port.ChangeTypeId(ref['type'])
    doc.Regenerate()
    outline = port.GetBoxOutline()
    if frame is not None and 'dx' in ref:
        want_right, want_bottom = frame.Max.X - ref['dx'], frame.Min.Y + ref['dy']
    else:
        want_right, want_bottom = ref['right'], ref['bottom']
    shift = XYZ(want_right - outline.MaximumPoint.X, want_bottom - outline.MinimumPoint.Y, 0)
    port.SetBoxCenter(port.GetBoxCenter() + shift)
    doc.Regenerate()
    return port


def unit_legend_values(template_cn, template_unit, template_cn_unit, unit, cn):
    """Every number highlighted in the template legend -> its new value (whole numbers only, one pass)."""
    old_mk, old_nn = template_unit[:2], template_unit[2:]
    new_mk, new_nn = unit[:2], unit[2:]
    pairs = {template_unit: unit, old_mk: new_mk, old_nn: new_nn, template_cn: cn}
    if template_cn_unit:
        pairs[template_cn_unit] = cn + new_nn
    return pairs


def replace_numbers(text, pairs):
    pattern = u'(?<!\\d)(' + u'|'.join(re.escape(k) for k in sorted(pairs, key=len, reverse=True)) + u')(?!\\d)'
    return re.sub(pattern, lambda m: pairs[m.group(1)], text or u'')


def fill_unit_legend(legend, pairs):
    changed = 0
    for item in owned(legend):
        if isinstance(item, TextNote):
            new = replace_numbers(item.Text, pairs)
            if new != item.Text:
                item.Text = new
                changed += 1
    return changed


def duplicate_unit_legend(template, name):
    option = ViewDuplicateOption.WithDetailing
    if not template.CanViewBeDuplicated(option):
        option = ViewDuplicateOption.Duplicate
    new = doc.GetElement(template.Duplicate(option))
    if not owned(new) and owned(template):
        # a legend duplicate that came out empty: copy the content explicitly
        ids = List[ElementId]([x.Id for x in owned(template) if not isinstance(x, DB.Viewport)])
        ElementTransformUtils.CopyElements(template, ids, new, Transform.Identity, CopyPasteOptions())
    new.Name = name
    return new


def update_title_sheets():
    """Chosen sheets get their own copy of the 'UNIT NUMBER' legend, filled for the unit written on the sheet,
    placed at the same spot of the sheet as the template legend."""
    templates = unit_legends()
    if not templates:
        fail(u'Не знайдено легенду виду «… UNIT NUMBER L37_4508» (Legends). Вона потрібна як шаблон.')
    if len(templates) == 1:
        template, template_cn, template_unit = templates[0]
    else:
        template, template_cn, template_unit = choose(u'Оновити Title', u'Оберіть легенду-шаблон Unit Number.',
                                                      [(title(v), (v, c, u)) for v, c, u in templates])
    ref = template_placement(template)
    sheets = selected_sheets_in_browser()
    if not sheets:
        active = uidoc.ActiveView
        if isinstance(active, ViewSheet) and not active.IsPlaceholder:
            sheets = [active]
            preset_note = u'Revit не передав виділення з браузера — позначено лише активний лист. '
        else:
            preset_note = u'Revit не передав виділення з браузера. '
    else:
        preset_note = u'Позначено листи з вашого виділення ({}). '.format(len(sheets))
    # the list is always shown for confirmation; the model selection is pre-checked
    wanted = set(id_value(x.Id) for x in sheets)
    all_sheets = sorted([s for s in FilteredElementCollector(doc).OfClass(ViewSheet) if not s.IsPlaceholder], key=lambda s: s.SheetNumber)
    sheets = choose(u'Оновити Title', preset_note + u'Перевірте або додайте листи. Номер юніта береться з тексту «UNIT ####» на листі.',
                    [(s.SheetNumber + u' — ' + s.Name, s) for s in all_sheets], True,
                    preset=lambda sh: id_value(sh.Id) in wanted)
    if not sheets:
        fail(u'Листи не обрано.')
    # template construction number from the "4508 = 3701" example
    template_cn_unit = None
    for item in owned(template):
        if isinstance(item, TextNote):
            match = re.search(r'(?<!\d)' + template_unit + r'\s*=\s*(\d{4})(?!\d)', item.Text or u'')
            if match:
                template_cn_unit = match.group(1)
    jobs, skipped, up_to_date = [], [], []
    for sheet in sheets:
        units = sheet_unit_numbers(sheet)
        label = u'{} — {}'.format(sheet.SheetNumber, sheet.Name)
        if not units:
            skipped.append(u'{}: на листі немає тексту «UNIT ####».'.format(label))
        elif len(units) > 1:
            skipped.append(u'{}: знайдено кілька номерів юніта ({}).'.format(label, u', '.join(units)))
        elif units[0] == template_unit:
            up_to_date.append(label)
        else:
            jobs.append((sheet, units[0]))
    if not jobs:
        fail(u'Нічого оновлювати.\n' + u'\n'.join(skipped + [u'{}: це юніт шаблону.'.format(x) for x in up_to_date]))
    # construction level prefix: unchanged while the marketing level equals the template's, otherwise asked once
    construction = {template_unit[:2]: template_cn}
    for prefix in sorted(set(u[:2] for s, u in jobs)):
        if prefix not in construction:
            value = fields(u'Оновити Title', u'Рівень {} (marketing) відсутній у шаблоні. Введіть відповідний рівень construction.'.format(prefix),
                           [('cn', u'Level prefix CONSTRUCTION для {}xx'.format(prefix), u'', False)])['cn']
            if not re.match(r'^\d{2}$', value):
                fail(u'Level prefix має складатися з двох цифр.')
            construction[prefix] = value
    rows = [u'{} → UNIT {} → {}'.format(s.SheetNumber, u, re.sub(r'L\d+_\d{4}', u'L{}_{}'.format(construction[u[:2]], u), title(template))) for s, u in jobs]
    answer = TaskDialog.Show(u'Оновити Title', u'Буде створено/оновлено легенду:\n' + u'\n'.join(rows[:25]) + (u'\n…' if len(rows) > 25 else u''),
                             TaskDialogCommonButtons.Yes | TaskDialogCommonButtons.No)
    if answer != TaskDialogResult.Yes:
        return u'Оновлення Title скасовано. Модель не змінено.'
    names = dict((title(v), v) for v in FilteredElementCollector(doc).OfClass(View))
    notes, done, failed = [], [], []
    group = TransactionGroup(doc, u'Room Set Builder: Оновити Title')
    group.Start()
    transaction = Transaction(doc, u'Оновити Title')
    try:
        transaction.Start()
        failures = transaction.GetFailureHandlingOptions()
        failures.SetFailuresPreprocessor(SheetFailuresPreprocessor(notes))
        failures.SetClearAfterRollback(True)
        transaction.SetFailureHandlingOptions(failures)
        for sheet, unit in jobs:
            label = u'{} · UNIT {}'.format(sheet.SheetNumber, unit)
            cn = construction[unit[:2]]
            name = re.sub(r'L\d+_\d{4}', u'L{}_{}'.format(cn, unit), title(template))
            sub = SubTransaction(doc)
            sub.Start()
            try:
                legend = names.get(name)
                created = legend is None
                if created:
                    legend = duplicate_unit_legend(template, name)
                    names[name] = legend
                pairs = unit_legend_values(template_cn, template_unit, template_cn_unit, unit, cn)
                changed = fill_unit_legend(legend, pairs) if created else 0
                if created and not changed:
                    notes.append(u'{}: у легенді не знайдено текстів для заміни.'.format(label))
                removed, already = 0, False
                for port, old in unit_legend_ports(sheet):
                    if old.Id == legend.Id:
                        already = True
                        continue
                    doc.Delete(port.Id)
                    removed += 1
                if not already:
                    if ref is None:
                        frame = sheet_frame(sheet)
                        if frame is None:
                            raise ValueError(u'Шаблон не розміщено на жодному листі й на листі немає title block.')
                        ref = {'type': None, 'center': None, 'right': frame.Max.X, 'bottom': frame.Min.Y}
                        notes.append(u'Шаблон не стоїть на жодному листі — легенду поставлено в правий нижній кут title block.')
                    place_unit_legend(sheet, legend, ref)
                if sub.Commit() != TransactionStatus.Committed:
                    raise ValueError(u'Revit відкотив зміни листа')
                done.append(u'{} → «{}»{}{}'.format(label, name, u' (нова легенда)' if created else u' (легенда вже була — лише розміщено)',
                            u'; замінено старих легенд на листі: {}'.format(removed) if removed > 0 else u''))
            except (Cancelled, OperationCanceledException):
                if sub.GetStatus() == TransactionStatus.Started:
                    sub.RollBack()
                raise
            except Exception as exc:
                if sub.GetStatus() == TransactionStatus.Started:
                    sub.RollBack()
                names.pop(name, None)
                failed.append(u'{}: {}{}'.format(label, err_text(exc), err_where()))
            finally:
                sub.Dispose()
        if transaction.Commit() != TransactionStatus.Committed:
            fail(u'Revit відкотив транзакцію. ' + u'\n'.join(notes))
        group.Assimilate()
    except Exception:
        if transaction.GetStatus() == TransactionStatus.Started:
            transaction.RollBack()
        if group.GetStatus() == TransactionStatus.Started:
            group.RollBack()
        raise
    finally:
        transaction.Dispose()
        group.Dispose()
    text = u'Оновлено листів: {} з {}.\n\n'.format(len(done), len(jobs)) + u'\n'.join(done) + u'\n\n'
    if failed:
        text += u'НЕ оновлено:\n' + u'\n'.join(failed) + u'\n\n'
    if skipped:
        text += u'Пропущено:\n' + u'\n'.join(skipped) + u'\n\n'
    if up_to_date:
        text += u'Це юніт шаблону (без змін): ' + u', '.join(up_to_date) + u'\n\n'
    if template_cn_unit and template_cn_unit != template_cn + template_unit[2:]:
        text += (u'Увага: у шаблоні приклад «{} = {}» не збігається з правилом «цифри після рівня однакові» (очікувалось {}). '
                 u'Нові легенди заповнено за правилом.\n\n').format(template_unit, template_cn_unit, template_cn + template_unit[2:])
    if notes:
        text += u'Повідомлення Revit:\n' + u'\n'.join(notes)
    show_report(u'Оновити Title', text)
    return u'Title: оновлено {} з {} листів.'.format(len(done), len(jobs)) + (u' Помилок: {}.'.format(len(failed)) if failed else u'')



# ======================================================================
#  Datum UI Engine & Standalone Room Sets Window
# ======================================================================
ICON_FONT = FontFamily(u"Segoe Fluent Icons, Segoe MDL2 Assets")
_ANN_BRUSH = {}


def ann_brush(hexcol):
    b = _ANN_BRUSH.get(hexcol)
    if b is None:
        b = BrushConverter().ConvertFromString(hexcol)
        try:
            b.Freeze()
        except Exception:
            pass
        _ANN_BRUSH[hexcol] = b
    return b


def tk_log(msg):
    try:
        if not os.path.isdir(DATA):
            os.makedirs(DATA)
        log_path = os.path.join(DATA, 'room_sets_debug.log')
        with open(log_path, 'ab') as f:
            f.write((time.strftime('%H:%M:%S ') + unicode(msg) + u'\n').encode('utf-8'))
    except Exception:
        pass


def bind_hint(tb, hint):
    def sync(s=None, e=None):
        hint.Visibility = Visibility.Collapsed if tb.Text else Visibility.Visible
    tb.TextChanged += sync
    sync()


class Handler(IExternalEventHandler):
    def __init__(self):
        self.queue = []
        self.on_error = None

    def Execute(self, app):
        global uiapp, uidoc, doc
        uiapp = app
        uidoc = app.ActiveUIDocument
        doc = uidoc.Document if uidoc else None
        q, self.queue = self.queue, []
        for key, func in q:
            try:
                func(app)
            except Exception as ex:
                tk_log(u"Handler error [{}]: {}\n{}".format(key, ex, traceback.format_exc()))
                if self.on_error:
                    self.on_error(u"Помилка: {}".format(ex))

    def GetName(self):
        return "DatumRoomSetsHandler"


ANN_BAR_PAL = {
    u"light": {
        "shadow": "#FFFFFF", "card_d": "#FAF6F6F8", "card_f": None,
        "border_d": "#26000000", "border_f": "#14000000", "div": "#1A000000",
        "hint": "#8E8E93", "icon": "#8E8E93", "ghost": "#01000000", "ghost_h": "#14000000",
        "pill": "#09000000", "pill_h": "#12000000", "pill_t": "#1C1C1E",
        "seg_t": "#6E6E73", "seg_h": "#0F000000", "seg_sel_bg": "#1F0A84FF", "seg_sel_t": "#0A84FF",
    },
    u"dark": {
        "shadow": "#232326", "card_d": "#F2232326", "card_f": "#F2262629",
        "border_d": "#33FFFFFF", "border_f": "#26FFFFFF", "div": "#26FFFFFF",
        "hint": "#98989D", "icon": "#A1A1A6", "ghost": "#01FFFFFF", "ghost_h": "#1FFFFFFF",
        "pill": "#16FFFFFF", "pill_h": "#26FFFFFF", "pill_t": "#F2F2F7",
        "seg_t": "#A1A1A6", "seg_h": "#1AFFFFFF", "seg_sel_bg": "#3D0A84FF", "seg_sel_t": "#64B5FF",
    },
}


def ann_sys_dark():
    try:
        from Microsoft.Win32 import Registry
        k = Registry.CurrentUser.OpenSubKey(r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize")
        if k is not None:
            v = k.GetValue("AppsUseLightTheme", 1)
            k.Close()
            return int(v) == 0
    except Exception:
        pass
    try:
        import winreg
        k = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize")
        v, _ = winreg.QueryValueEx(k, "AppsUseLightTheme")
        winreg.CloseKey(k)
        return int(v) == 0
    except Exception:
        return True


def abar_set(key, order, win, height, place):
    return False


def abar_drop(key):
    pass


def abar_check():
    pass


def bar_sync():
    pass


def bar_switch(mode):
    pass


def bar_after_close(which):
    pass


def load_xaml(src):
    last = None
    for full, common in ((THEME_ITEMS, THEME_COMMON), (u"", u"")):
        try:
            text = src.replace(u"@THEME@", full).replace(u"@COMMON@", common)
            return XamlReader.Load(XmlReader.Create(StringReader(text)))
        except Exception as ex:
            last = ex
    raise last


ROOM_SETS_XAML = u"""
<Window xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation"
        xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml"
        Title="Datum · Room Sets" Width="960" Height="560" MinWidth="820" MinHeight="480"
        WindowStyle="None" AllowsTransparency="True" Background="Transparent"
        ResizeMode="CanResizeWithGrip" Topmost="True" ShowInTaskbar="False"
        WindowStartupLocation="CenterScreen"
        Foreground="#F5F5F7" UseLayoutRounding="True" SnapsToDevicePixels="True"
        FontFamily="Segoe UI Variable Text, Segoe UI, Arial" FontSize="13">
  <Window.Resources>
    <Style x:Key="Btn" TargetType="Button">
      <Setter Property="Foreground" Value="#F5F5F7"/>
      <Setter Property="Background" Value="#1C1C1E"/>
      <Setter Property="Height" Value="36"/>
      <Setter Property="Padding" Value="16,0"/>
      <Setter Property="FontWeight" Value="SemiBold"/>
      <Setter Property="Cursor" Value="Hand"/>
      <Setter Property="BorderThickness" Value="0"/>
      <Setter Property="Template">
        <Setter.Value>
          <ControlTemplate TargetType="Button">
            <Border x:Name="b" Background="{TemplateBinding Background}" BorderBrush="#2C2C2E" BorderThickness="1"
                    CornerRadius="18" Padding="{TemplateBinding Padding}">
              <ContentPresenter HorizontalAlignment="Center" VerticalAlignment="Center"/>
            </Border>
            <ControlTemplate.Triggers>
              <Trigger Property="IsMouseOver" Value="True">
                <Setter TargetName="b" Property="Background" Value="#2C2C2E"/>
                <Setter TargetName="b" Property="BorderBrush" Value="#3A3A3C"/>
              </Trigger>
              <Trigger Property="IsPressed" Value="True"><Setter TargetName="b" Property="Background" Value="#3A3A3C"/></Trigger>
              <Trigger Property="IsEnabled" Value="False"><Setter TargetName="b" Property="Opacity" Value="0.4"/></Trigger>
            </ControlTemplate.Triggers>
          </ControlTemplate>
        </Setter.Value>
      </Setter>
    </Style>

    <Style x:Key="BtnPrimary" TargetType="Button" BasedOn="{StaticResource Btn}">
      <Setter Property="Background" Value="#0071E3"/>
      <Setter Property="Foreground" Value="#FFFFFF"/>
      <Setter Property="Template">
        <Setter.Value>
          <ControlTemplate TargetType="Button">
            <Border x:Name="b" Background="{TemplateBinding Background}" CornerRadius="19"
                    Padding="{TemplateBinding Padding}">
              <ContentPresenter HorizontalAlignment="Center" VerticalAlignment="Center"/>
            </Border>
            <ControlTemplate.Triggers>
              <Trigger Property="IsMouseOver" Value="True"><Setter TargetName="b" Property="Background" Value="#2997FF"/></Trigger>
              <Trigger Property="IsPressed" Value="True"><Setter TargetName="b" Property="Background" Value="#005BB5"/></Trigger>
              <Trigger Property="IsEnabled" Value="False"><Setter TargetName="b" Property="Opacity" Value="0.4"/></Trigger>
            </ControlTemplate.Triggers>
          </ControlTemplate>
        </Setter.Value>
      </Setter>
    </Style>

    <Style x:Key="BtnGreen" TargetType="Button" BasedOn="{StaticResource Btn}">
      <Setter Property="Background" Value="#1E8E3E"/>
      <Setter Property="Foreground" Value="#FFFFFF"/>
      <Setter Property="Template">
        <Setter.Value>
          <ControlTemplate TargetType="Button">
            <Border x:Name="b" Background="{TemplateBinding Background}" CornerRadius="18"
                    Padding="{TemplateBinding Padding}">
              <ContentPresenter HorizontalAlignment="Center" VerticalAlignment="Center"/>
            </Border>
            <ControlTemplate.Triggers>
              <Trigger Property="IsMouseOver" Value="True"><Setter TargetName="b" Property="Background" Value="#28A745"/></Trigger>
              <Trigger Property="IsPressed" Value="True"><Setter TargetName="b" Property="Background" Value="#197533"/></Trigger>
              <Trigger Property="IsEnabled" Value="False"><Setter TargetName="b" Property="Opacity" Value="0.4"/></Trigger>
            </ControlTemplate.Triggers>
          </ControlTemplate>
        </Setter.Value>
      </Setter>
    </Style>

    <Style x:Key="BtnLink" TargetType="Button" BasedOn="{StaticResource Btn}">
      <Setter Property="Background" Value="Transparent"/>
      <Setter Property="Foreground" Value="#4DA3FF"/>
      <Setter Property="Height" Value="30"/>
      <Setter Property="Template">
        <Setter.Value>
          <ControlTemplate TargetType="Button">
            <Border x:Name="b" Background="{TemplateBinding Background}" CornerRadius="15"
                    Padding="{TemplateBinding Padding}">
              <ContentPresenter HorizontalAlignment="Center" VerticalAlignment="Center"/>
            </Border>
            <ControlTemplate.Triggers>
              <Trigger Property="IsMouseOver" Value="True"><Setter TargetName="b" Property="Background" Value="#14FFFFFF"/></Trigger>
              <Trigger Property="IsPressed" Value="True"><Setter TargetName="b" Property="Background" Value="#26FFFFFF"/></Trigger>
              <Trigger Property="IsEnabled" Value="False"><Setter TargetName="b" Property="Opacity" Value="0.4"/></Trigger>
            </ControlTemplate.Triggers>
          </ControlTemplate>
        </Setter.Value>
      </Setter>
    </Style>

    <Style x:Key="RoundBtn" TargetType="Button">
      <Setter Property="Foreground" Value="#C7C7CC"/>
      <Setter Property="Width" Value="32"/>
      <Setter Property="Height" Value="32"/>
      <Setter Property="Margin" Value="0,0,6,0"/>
      <Setter Property="Cursor" Value="Hand"/>
      <Setter Property="Template">
        <Setter.Value>
          <ControlTemplate TargetType="Button">
            <Border x:Name="b" CornerRadius="16" Background="#161618" BorderBrush="#26FFFFFF" BorderThickness="1">
              <ContentPresenter HorizontalAlignment="Center" VerticalAlignment="Center"
                                TextElement.FontFamily="Segoe Fluent Icons, Segoe MDL2 Assets"
                                TextElement.FontSize="13" TextElement.Foreground="{TemplateBinding Foreground}"/>
            </Border>
            <ControlTemplate.Triggers>
              <Trigger Property="IsMouseOver" Value="True"><Setter TargetName="b" Property="Background" Value="#2C2C2E"/></Trigger>
              <Trigger Property="IsPressed" Value="True"><Setter TargetName="b" Property="Background" Value="#3A3A3C"/></Trigger>
              <Trigger Property="IsEnabled" Value="False"><Setter TargetName="b" Property="Opacity" Value="0.4"/></Trigger>
            </ControlTemplate.Triggers>
          </ControlTemplate>
        </Setter.Value>
      </Setter>
    </Style>

    <Style x:Key="RoundBtnClose" TargetType="Button" BasedOn="{StaticResource RoundBtn}">
      <Setter Property="Margin" Value="0"/>
      <Setter Property="Template">
        <Setter.Value>
          <ControlTemplate TargetType="Button">
            <Border x:Name="b" CornerRadius="16" Background="#161618" BorderBrush="#26FFFFFF" BorderThickness="1">
              <ContentPresenter HorizontalAlignment="Center" VerticalAlignment="Center"
                                TextElement.FontFamily="Segoe Fluent Icons, Segoe MDL2 Assets"
                                TextElement.FontSize="12" TextElement.Foreground="{TemplateBinding Foreground}"/>
            </Border>
            <ControlTemplate.Triggers>
              <Trigger Property="IsMouseOver" Value="True">
                <Setter TargetName="b" Property="Background" Value="#FF453A"/>
                <Setter Property="Foreground" Value="#FFFFFF"/>
              </Trigger>
              <Trigger Property="IsPressed" Value="True"><Setter TargetName="b" Property="Background" Value="#D70015"/></Trigger>
            </ControlTemplate.Triggers>
          </ControlTemplate>
        </Setter.Value>
      </Setter>
    </Style>

    <Style x:Key="RowBtn" TargetType="Button">
      <Setter Property="Foreground" Value="#F5F5F7"/>
      <Setter Property="Cursor" Value="Hand"/>
      <Setter Property="HorizontalContentAlignment" Value="Stretch"/>
      <Setter Property="Template">
        <Setter.Value>
          <ControlTemplate TargetType="Button">
            <Border x:Name="b" Background="Transparent" Padding="14,10">
              <ContentPresenter HorizontalAlignment="Stretch" VerticalAlignment="Center"/>
            </Border>
            <ControlTemplate.Triggers>
              <Trigger Property="IsMouseOver" Value="True"><Setter TargetName="b" Property="Background" Value="#12FFFFFF"/></Trigger>
              <Trigger Property="IsPressed" Value="True"><Setter TargetName="b" Property="Background" Value="#22FFFFFF"/></Trigger>
              <Trigger Property="IsEnabled" Value="False"><Setter TargetName="b" Property="Opacity" Value="0.4"/></Trigger>
            </ControlTemplate.Triggers>
          </ControlTemplate>
        </Setter.Value>
      </Setter>
    </Style>

    <Style x:Key="Caption" TargetType="TextBlock">
      <Setter Property="Foreground" Value="#8E8E93"/>
      <Setter Property="FontSize" Value="10.5"/>
      <Setter Property="FontWeight" Value="SemiBold"/>
      <Setter Property="Margin" Value="4,16,0,6"/>
    </Style>

    <Style TargetType="TextBox">
      <Setter Property="Padding" Value="10,7"/>
      <Setter Property="Background" Value="#161618"/>
      <Setter Property="Foreground" Value="#F5F5F7"/>
      <Setter Property="CaretBrush" Value="#F5F5F7"/>
      <Setter Property="Template">
        <Setter.Value>
          <ControlTemplate TargetType="TextBox">
            <Border x:Name="bd" Background="{TemplateBinding Background}" BorderBrush="#2C2C2E"
                    BorderThickness="1" CornerRadius="10" Padding="{TemplateBinding Padding}">
              <ScrollViewer x:Name="PART_ContentHost"/>
            </Border>
            <ControlTemplate.Triggers>
              <Trigger Property="IsKeyboardFocused" Value="True"><Setter TargetName="bd" Property="BorderBrush" Value="#0A84FF"/></Trigger>
            </ControlTemplate.Triggers>
          </ControlTemplate>
        </Setter.Value>
      </Setter>
    </Style>

    <Style TargetType="ListBoxItem">
      <Setter Property="Foreground" Value="#F5F5F7"/>
      <Setter Property="Padding" Value="10,8"/>
      <Setter Property="Margin" Value="0,2"/>
      <Setter Property="HorizontalContentAlignment" Value="Stretch"/>
      <Setter Property="Cursor" Value="Hand"/>
      <Setter Property="Template">
        <Setter.Value>
          <ControlTemplate TargetType="ListBoxItem">
            <Border x:Name="bd" CornerRadius="11" Background="Transparent" BorderBrush="Transparent" BorderThickness="1"
                    Padding="{TemplateBinding Padding}">
              <ContentPresenter/>
            </Border>
            <ControlTemplate.Triggers>
              <Trigger Property="IsMouseOver" Value="True"><Setter TargetName="bd" Property="Background" Value="#14FFFFFF"/></Trigger>
              <Trigger Property="IsSelected" Value="True">
                <Setter TargetName="bd" Property="Background" Value="#132C4E"/>
                <Setter TargetName="bd" Property="BorderBrush" Value="#2F6FD1"/>
              </Trigger>
            </ControlTemplate.Triggers>
          </ControlTemplate>
        </Setter.Value>
      </Setter>
    </Style>
  </Window.Resources>

  <Border Margin="14" CornerRadius="26" Background="#09090B" BorderBrush="#24FFFFFF" BorderThickness="1">
    <Border.Effect>
      <DropShadowEffect BlurRadius="28" ShadowDepth="6" Direction="270" Opacity="0.55" Color="Black"/>
    </Border.Effect>
    <Grid>
      <Grid.RowDefinitions>
        <RowDefinition Height="58"/>
        <RowDefinition Height="*"/>
      </Grid.RowDefinitions>

      <!-- ============ Top Datum Header Bar ============ -->
      <Border x:Name="dragBar" Grid.Row="0" Background="#0F0F12" CornerRadius="26,26,0,0"
              BorderBrush="#1F1F24" BorderThickness="0,0,0,1" Padding="18,0,16,0">
        <Grid>
          <Grid.ColumnDefinitions>
            <ColumnDefinition Width="Auto"/>
            <ColumnDefinition Width="*"/>
            <ColumnDefinition Width="Auto"/>
          </Grid.ColumnDefinitions>

          <!-- Datum Brand + Module Pill -->
          <StackPanel Grid.Column="0" Orientation="Horizontal" VerticalAlignment="Center">
            <Border Width="28" Height="28" CornerRadius="8">
              <Border.Background>
                <LinearGradientBrush StartPoint="0,0" EndPoint="1,1">
                  <GradientStop Color="#2997FF" Offset="0"/>
                  <GradientStop Color="#0A84FF" Offset="0.55"/>
                  <GradientStop Color="#5E5CE6" Offset="1"/>
                </LinearGradientBrush>
              </Border.Background>
              <Viewbox Width="18" Height="18">
                <Grid Width="32" Height="32">
                  <Path Fill="#FFFFFF" Data="F0 M9,9 H15.8 C20,9 23,11.8 23,16 C23,20.2 20,23 15.8,23 H9 Z M12,11.8 V20.2 H15.6 C18.1,20.2 19.8,18.6 19.8,16 C19.8,13.4 18.1,11.8 15.6,11.8 Z"/>
                </Grid>
              </Viewbox>
            </Border>
            <TextBlock Text="Datum" Margin="10,0,0,0" FontSize="15" FontWeight="Bold" Foreground="#F5F5F7" VerticalAlignment="Center"/>
            <Border Background="#132C4E" BorderBrush="#2F6FD1" BorderThickness="1" CornerRadius="9" Padding="9,3" Margin="10,0,0,0" VerticalAlignment="Center">
              <StackPanel Orientation="Horizontal">
                <TextBlock FontFamily="Segoe Fluent Icons, Segoe MDL2 Assets" Text="&#xE80F;" FontSize="11" Foreground="#4DA3FF" VerticalAlignment="Center" Margin="0,0,6,0"/>
                <TextBlock Text="Room Sets · 1:1 &amp; Sheet Annotations" FontSize="11.5" FontWeight="SemiBold" Foreground="#93C5FD" VerticalAlignment="Center"/>
              </StackPanel>
            </Border>
          </StackPanel>

          <!-- Project Title in Center -->
          <TextBlock x:Name="tbDocBadge" Grid.Column="1" Foreground="#8E8E93" FontSize="12"
                     HorizontalAlignment="Center" VerticalAlignment="Center" TextTrimming="CharacterEllipsis" Margin="16,0"/>

          <!-- Window Controls -->
          <StackPanel Grid.Column="2" Orientation="Horizontal" VerticalAlignment="Center">
            <Button x:Name="btnRefresh" Style="{StaticResource RoundBtn}" Content="&#xE72C;" ToolTip="Перечитати еталони поточної RVT-моделі"/>
            <Button x:Name="btnRHelp" Style="{StaticResource RoundBtn}" Content="&#xE897;" ToolTip="Довідка Room Sets"/>
            <Button x:Name="btnPin" Style="{StaticResource RoundBtn}" Content="&#xE718;" ToolTip="Закріпити поверх вікон Revit (Topmost)"/>
            <Button x:Name="btnClose" Style="{StaticResource RoundBtnClose}" Content="&#xE711;" ToolTip="Закрити"/>
          </StackPanel>
        </Grid>
      </Border>

      <!-- ============ Main Content: Left Sidebar (Etalons) + Right Workspace ============ -->
      <Grid Grid.Row="1">
        <Grid.ColumnDefinitions>
          <ColumnDefinition Width="270"/>
          <ColumnDefinition Width="*"/>
        </Grid.ColumnDefinitions>

        <!-- Left Sidebar: Saved Etalons -->
        <Border Grid.Column="0" Background="#0C0C0F" BorderBrush="#1F1F24" BorderThickness="0,0,1,0"
                CornerRadius="0,0,0,26" Padding="14,14,14,16">
          <Grid>
            <Grid.RowDefinitions>
              <RowDefinition Height="Auto"/>
              <RowDefinition Height="Auto"/>
              <RowDefinition Height="*"/>
              <RowDefinition Height="Auto"/>
            </Grid.RowDefinitions>

            <TextBlock Grid.Row="0" Text="ЕТАЛОНИ ПРИМІЩЕНЬ" Foreground="#8E8E93" FontSize="10.5" FontWeight="SemiBold" Margin="4,0,0,8"/>

            <Grid Grid.Row="1" Margin="0,0,0,10">
              <TextBox x:Name="tbRecSearch"/>
              <TextBlock x:Name="hRecSearch" Text="Пошук еталона…" Foreground="#636366"
                         Margin="11,0,0,0" VerticalAlignment="Center" IsHitTestVisible="False"/>
            </Grid>

            <Border Grid.Row="2" Background="#111114" BorderBrush="#1F1F24" BorderThickness="1" CornerRadius="14" Padding="4">
              <Grid>
                <ListBox x:Name="lstRecipes" Background="Transparent" BorderThickness="0"
                         ScrollViewer.HorizontalScrollBarVisibility="Disabled"/>
                <TextBlock x:Name="tbRecEmpty" Foreground="#8E8E93" FontSize="12" TextWrapping="Wrap"
                           TextAlignment="Center" Margin="14,0" VerticalAlignment="Center" IsHitTestVisible="False"/>
              </Grid>
            </Border>

            <StackPanel Grid.Row="3" Margin="0,12,0,0">
              <Button x:Name="btnAddRef" Style="{StaticResource Btn}" Height="36"
                      ToolTip="Зберегти листи, головний план і камінь поточної моделі як еталон">
                <StackPanel Orientation="Horizontal" HorizontalAlignment="Center">
                  <TextBlock FontFamily="Segoe Fluent Icons, Segoe MDL2 Assets" Text="&#xE710;" Foreground="#4DA3FF" FontSize="13" VerticalAlignment="Center" Margin="0,0,8,0"/>
                  <TextBlock x:Name="tbAddRef" Text="Додати еталон"/>
                </StackPanel>
              </Button>
              <Button x:Name="btnImportRef" Style="{StaticResource BtnLink}" Content="Імпортувати еталон (.json)…" Margin="0,4,0,0"
                      ToolTip="Завантажити раніше збережений еталон (.json)"/>
            </StackPanel>
          </Grid>
        </Border>

        <!-- Right Workspace -->
        <Grid Grid.Column="1" Margin="22,16,22,16">
          <Grid.RowDefinitions>
            <RowDefinition Height="Auto"/>
            <RowDefinition Height="*"/>
            <RowDefinition Height="Auto"/>
          </Grid.RowDefinitions>

          <!-- Selected Etalon Title Header -->
          <Grid Grid.Row="0" Margin="0,0,0,12">
            <Grid.ColumnDefinitions>
              <ColumnDefinition Width="*"/>
              <ColumnDefinition Width="Auto"/>
            </Grid.ColumnDefinitions>
            <StackPanel>
              <TextBlock x:Name="tbRTitle" FontSize="22" FontWeight="Bold" Foreground="#F5F5F7" TextTrimming="CharacterEllipsis"/>
              <TextBlock x:Name="tbRSub" Foreground="#98989D" FontSize="12.5" Margin="0,3,0,0" TextTrimming="CharacterEllipsis"/>
            </StackPanel>
            <Border Grid.Column="1" Background="#122B1D" BorderBrush="#1E5B35" BorderThickness="1" CornerRadius="10" Padding="10,5" VerticalAlignment="Top">
              <TextBlock Text="✓ 1:1 Клонування + Авто-Анотації" Foreground="#4ADE80" FontSize="11.5" FontWeight="SemiBold"/>
            </Border>
          </Grid>

          <!-- Scrollable Content -->
          <ScrollViewer Grid.Row="1" VerticalScrollBarVisibility="Auto" HorizontalScrollBarVisibility="Disabled">
            <StackPanel Margin="0,0,6,0">

              <!-- Hero Card: Create Room Set Package -->
              <Border CornerRadius="18" Background="#111114" BorderBrush="#222228" BorderThickness="1" Padding="18,16">
                <StackPanel>
                  <TextBlock x:Name="tbRSummary" Foreground="#D1D1D6" FontSize="13" TextWrapping="Wrap"/>
                  <Grid Margin="0,14,0,0">
                    <Grid.ColumnDefinitions>
                      <ColumnDefinition Width="*"/>
                      <ColumnDefinition Width="Auto"/>
                    </Grid.ColumnDefinitions>
                    <Button x:Name="btnCreatePkg" Grid.Column="0" Style="{StaticResource BtnPrimary}" Height="42" FontSize="14"/>
                    <Button x:Name="btnResetDraft" Grid.Column="1" Style="{StaticResource Btn}" Height="42" Margin="8,0,0,0"
                            Content="Почати заново" Visibility="Collapsed"
                            ToolTip="Скинути незавершений чернетковий крок цього еталона і почати з кроку 1"/>
                  </Grid>
                </StackPanel>
              </Border>

              <!-- How it works (Automatic pipeline) -->
              <TextBlock Style="{StaticResource Caption}" Text="ЩО ВИКОНУЄТЬСЯ АВТОМАТИЧНО ПРИ СТВОРЕННІ КОМПЛЕКТУ"/>
              <Border CornerRadius="18" Background="#111114" BorderBrush="#222228" BorderThickness="1" Padding="18,16">
                <StackPanel>
                  <Grid Margin="0,0,0,12">
                    <Grid.ColumnDefinitions><ColumnDefinition Width="Auto"/><ColumnDefinition Width="*"/></Grid.ColumnDefinitions>
                    <Border Width="26" Height="26" CornerRadius="13" Background="#132C4E" BorderBrush="#2F6FD1" BorderThickness="1" VerticalAlignment="Center">
                      <TextBlock Text="1" Foreground="#4DA3FF" FontWeight="Bold" FontSize="12" HorizontalAlignment="Center" VerticalAlignment="Center"/>
                    </Border>
                    <StackPanel Grid.Column="1" Margin="12,0,0,0" VerticalAlignment="Center">
                      <TextBlock Text="План і камінь нового приміщення" FontWeight="SemiBold" Foreground="#F5F5F7"/>
                      <TextBlock Text="Обираєте Floor Plan іншого поверху та виділяєте камінь приміщення." Foreground="#98989D" FontSize="11.5" TextWrapping="Wrap" Margin="0,1,0,0"/>
                    </StackPanel>
                  </Grid>

                  <Grid Margin="0,0,0,12">
                    <Grid.ColumnDefinitions><ColumnDefinition Width="Auto"/><ColumnDefinition Width="*"/></Grid.ColumnDefinitions>
                    <Border Width="26" Height="26" CornerRadius="13" Background="#132C4E" BorderBrush="#2F6FD1" BorderThickness="1" VerticalAlignment="Center">
                      <TextBlock Text="2" Foreground="#4DA3FF" FontWeight="Bold" FontSize="12" HorizontalAlignment="Center" VerticalAlignment="Center"/>
                    </Border>
                    <StackPanel Grid.Column="1" Margin="12,0,0,0" VerticalAlignment="Center">
                      <TextBlock Text="Авто-парування виробів та код комплекту" FontWeight="SemiBold" Foreground="#F5F5F7"/>
                      <TextBlock Text="Скрипт автоматично зіставляє камінь з еталоном за марками й геометрією та оновлює коди (напр. 47.03 → 48.03)." Foreground="#98989D" FontSize="11.5" TextWrapping="Wrap" Margin="0,1,0,0"/>
                    </StackPanel>
                  </Grid>

                  <Grid>
                    <Grid.ColumnDefinitions><ColumnDefinition Width="Auto"/><ColumnDefinition Width="*"/></Grid.ColumnDefinitions>
                    <Border Width="26" Height="26" CornerRadius="13" Background="#122B1D" BorderBrush="#1E5B35" BorderThickness="1" VerticalAlignment="Center">
                      <TextBlock Text="✓" Foreground="#4ADE80" FontWeight="Bold" FontSize="12" HorizontalAlignment="Center" VerticalAlignment="Center"/>
                    </Border>
                    <StackPanel Grid.Column="1" Margin="12,0,0,0" VerticalAlignment="Center">
                      <TextBlock Text="1:1 Клонування листів, видів і автоматичний Copy/Paste анотацій" FontWeight="SemiBold" Foreground="#4ADE80"/>
                      <TextBlock Text="Усі листи (включно з WALL &quot;A/B/C&quot;), види, специфікації, розміри, теги, винесення та підписи на листах створюються й вирівнюються автоматично за один прохід." Foreground="#98989D" FontSize="11.5" TextWrapping="Wrap" Margin="0,1,0,0"/>
                    </StackPanel>
                  </Grid>
                </StackPanel>
              </Border>
            </StackPanel>
          </ScrollViewer>

          <!-- Bottom Status Bar -->
          <Border Grid.Row="2" CornerRadius="12" Background="#111114" BorderBrush="#1F1F24" BorderThickness="1"
                  Padding="12,8" Margin="0,12,0,0">
            <TextBlock x:Name="tbRStatus" Foreground="#A1A1A6" FontSize="12" TextWrapping="Wrap"/>
          </Border>
        </Grid>
      </Grid>
    </Grid>
  </Border>
</Window>
"""

_RS_MAIN = [None]


class RoomSetsWindow(object):
    def __init__(self, app):
        global uiapp, uidoc, doc
        uiapp = app
        uidoc = app.ActiveUIDocument
        doc = uidoc.Document if uidoc else None

        self.win = XamlReader.Load(XmlReader.Create(StringReader(ROOM_SETS_XAML)))
        try:
            WindowInteropHelper(self.win).Owner = app.MainWindowHandle
        except Exception:
            pass

        names = (
            "dragBar", "tbDocBadge", "btnRefresh", "btnRHelp", "btnPin", "btnClose",
            "tbRecSearch", "hRecSearch", "lstRecipes", "tbRecEmpty", "btnAddRef", "tbAddRef", "btnImportRef",
            "tbRTitle", "tbRSub", "tbRSummary", "btnCreatePkg", "btnResetDraft",
            "tbRStatus"
        )
        for n in names:
            setattr(self, n, self.win.FindName(n))

        self.closed = False
        self.room_busy = False
        self.room_job = None
        self._rfill = False
        self.room = {
            "recipes": [], "sel": None, "pend": {}, "pend_new": False,
            "error": None, "errors": [], "title": u"", "status": u"",
            "sig": None, "force": True
        }

        self.handler = Handler()
        self.handler.on_error = self.set_status
        self.own_ev = False
        try:
            self.ev = ExternalEvent.Create(self.handler)
            self.own_ev = True
        except Exception:
            # Running from Universal Toolkit Modules inside an active ExternalEvent.Execute
            tk_win = globals().get("TOOLKIT")
            if tk_win is not None and hasattr(tk_win, "handler") and hasattr(tk_win, "ev"):
                self.handler = tk_win.handler
                self.ev = tk_win.ev
            else:
                self.ev = None

        bind_hint(self.tbRecSearch, self.hRecSearch)
        self.tbRecSearch.TextChanged += lambda s, e: self.render_recipes()
        self.tbRecSearch.KeyDown += self.on_rec_search_key
        self.lstRecipes.SelectionChanged += self.on_recipe_picked

        self.dragBar.MouseLeftButtonDown += self.on_drag
        self.btnClose.Click += self.on_close
        self.btnPin.Click += self.on_pin
        self.btnRefresh.Click += self.on_refresh
        self.btnRHelp.Click += lambda s, e: self.room_go("help")

        self.btnAddRef.Click += lambda s, e: self.room_go("capture")
        self.btnImportRef.Click += lambda s, e: self.room_go("import")
        self.btnCreatePkg.Click += self.on_room_create
        self.btnResetDraft.Click += self.on_reset_draft

        self.win.Loaded += self.on_loaded
        self.win.Activated += self.on_activated
        self.win.Closed += self.on_closed

    def set_status(self, text):
        self.room["status"] = unicode(text or u"")
        try:
            self.tbRStatus.Text = self.room["status"]
        except Exception:
            pass

    def run(self, fn, key="room"):
        if self.ev is None:
            try:
                fn(uiapp)
            except Exception as ex:
                self.set_status(u"Помилка: " + err_text(ex))
            return
        self.handler.queue = [q for q in self.handler.queue if q[0] != key]
        self.handler.queue.append((key, fn))
        self.ev.Raise()

    def on_loaded(self, s, e):
        try:
            self.room_read(uiapp)
            self.render_room()
        except Exception:
            self.run(self.do_room_load, "roomload")

    def on_activated(self, s, e):
        tk_win = globals().get("TOOLKIT")
        if self.room_busy or (tk_win is not None and getattr(tk_win, "_print_busy", False)):
            return
        self.run(self.do_room_load, "roomload")

    def on_refresh(self, s, e):
        self.room["force"] = True
        self.run(self.do_room_load, "roomload")

    def on_drag(self, s, e):
        try:
            self.win.DragMove()
        except Exception:
            pass

    def on_pin(self, s, e):
        self.win.Topmost = not self.win.Topmost
        self.btnPin.Opacity = 1.0 if self.win.Topmost else 0.45

    def on_close(self, s, e):
        self.win.Close()

    def on_closed(self, s, e):
        self.closed = True
        if _RS_MAIN[0] is self:
            _RS_MAIN[0] = None
        if self.own_ev and self.ev is not None:
            try:
                self.ev.Dispose()
            except Exception:
                pass

    def room_read(self, app):
        global uiapp, uidoc, doc
        R = self.room
        uiapp = app
        uidoc = app.ActiveUIDocument
        doc = uidoc.Document if uidoc is not None else None
        R["error"] = None
        R["recipes"], R["pend"], R["pend_new"], R["title"], R["errors"] = [], {}, False, u"", []
        if doc is None or doc.IsFamilyDocument:
            R["error"] = u"Відкрийте RVT-проєкт (не сімейство)."
            return
        recipes, errors = saved_recipes()
        R["recipes"] = recipes
        R["errors"] = errors
        R["title"] = doc.Title
        R["pend_new"] = DraftStore().pending()
        R["pend"] = dict((r["id"], DraftStore(r).pending()) for r in recipes)

    def do_room_load(self, app):
        if self.room_busy:
            return
        self.room_read(app)
        self.render_room()

    def cur_recipe(self):
        sel = self.room["sel"]
        for r in self.room["recipes"]:
            if r["id"] == sel:
                return r
        return None

    def render_room(self):
        R = self.room
        try:
            self.tbDocBadge.Text = (u"Проєкт: " + R["title"]) if R["title"] else u""
        except Exception:
            pass
        sig = (
            R["error"], R["title"], R["pend_new"],
            tuple((r["id"], r["name"], len(r["sheets"]), len(r["stones"]), R["pend"].get(r["id"], False))
                  for r in R["recipes"]),
            tuple(R["errors"])
        )
        if R["force"] or sig != R["sig"]:
            R["sig"] = sig
            R["force"] = False
            self.render_recipes()
        else:
            self.update_room_detail()

    def make_recipe_item(self, r):
        pend = bool(self.room["pend"].get(r["id"]))
        it = ListBoxItem()
        it.Tag = r["id"]
        it.ToolTip = r["name"]
        dp = DockPanel()
        ic = Border()
        ic.Width = 32
        ic.Height = 32
        ic.CornerRadius = CornerRadius(8)
        ic.Background = ann_brush("#0F2A4D")
        ic.Margin = Thickness(0, 0, 10, 0)
        g = TextBlock()
        g.FontFamily = ICON_FONT
        g.Text = u"\uE80F"
        g.FontSize = 15
        g.Foreground = ann_brush("#4DA3FF")
        g.HorizontalAlignment = System.Windows.HorizontalAlignment.Center
        g.VerticalAlignment = VerticalAlignment.Center
        ic.Child = g
        DockPanel.SetDock(ic, Dock.Left)
        dp.Children.Add(ic)

        sp = StackPanel()
        sp.VerticalAlignment = VerticalAlignment.Center
        t1 = TextBlock()
        t1.Text = r["name"]
        t1.Foreground = ann_brush("#F5F5F7")
        t1.FontWeight = FontWeights.SemiBold
        t1.TextTrimming = TextTrimming.CharacterEllipsis
        t2 = TextBlock()
        t2.Text = u"{} листів  ·  {} виробів".format(len(r["sheets"]), len(r["stones"])) + (u"  ·  є чернетка" if pend else u"")
        t2.Foreground = ann_brush("#4DA3FF" if pend else "#8E8E93")
        t2.FontSize = 11.5
        t2.TextTrimming = TextTrimming.CharacterEllipsis
        sp.Children.Add(t1)
        sp.Children.Add(t2)
        dp.Children.Add(sp)
        it.Content = dp
        return it

    def render_recipes(self):
        R = self.room
        q = (self.tbRecSearch.Text or u"").lower().split()
        known = any(r["id"] == R["sel"] for r in R["recipes"])
        self._rfill = True
        try:
            self.lstRecipes.Items.Clear()
            shown, sel_item, first = 0, None, None
            for r in R["recipes"]:
                hay = (r["name"] + u" " + r.get("preset", u"")).lower()
                if q and not all(t in hay for t in q):
                    continue
                it = self.make_recipe_item(r)
                self.lstRecipes.Items.Add(it)
                shown += 1
                if first is None:
                    first = it
                if r["id"] == R["sel"]:
                    sel_item = it
            if not known:
                sel_item = first
                R["sel"] = first.Tag if first is not None else None
            if sel_item is not None:
                self.lstRecipes.SelectedItem = sel_item
        finally:
            self._rfill = False

        if R["error"]:
            msg = R["error"]
        elif shown == 0:
            msg = u"Нічого не знайдено. Змініть запит." if R["recipes"] else u"Додайте готовий комплект листів з відкритої моделі."
        else:
            msg = u""
        self.tbRecEmpty.Text = msg
        self.update_room_detail()

    def on_recipe_picked(self, s, e):
        if self._rfill or e.AddedItems.Count == 0:
            return
        self.room["sel"] = unicode(e.AddedItems[0].Tag)
        self.update_room_detail()

    def update_room_detail(self):
        R = self.room
        r = self.cur_recipe()
        err = R["error"]
        pend = bool(r and R["pend"].get(r["id"]))
        self.tbAddRef.Text = u"Продовжити еталон" if R["pend_new"] else u"Додати еталон"
        if err:
            head, sub = u"Room Set Builder", err
            summ = u"Відкрийте RVT-проєкт (не сімейство), щоб працювати з еталонами та переносом анотацій."
            cta = u"Новий комплект"
        elif r is not None:
            head = r["name"]
            sub = u"{} листів  ·  {} виробів".format(len(r["sheets"]), len(r["stones"]))
            if R["title"]:
                sub += u"  ·  " + R["title"]
            summ = (
                u"Знайдено збережену чернетку цього комплекту. Натисніть «Продовжити комплект» або «Почати заново»."
                if pend else
                u"Створює 1:1 ідентичні листи і види на іншому поверсі з автоматичним переносом усіх розмірів, тегів і підписів."
            )
            cta = u"Продовжити комплект" if pend else u"Новий комплект (1:1 з авто-анотаціями)"
        else:
            head = u"Почніть з готового комплекту-еталона"
            sub = R["title"] or u""
            summ = (
                u"Збережіть оформлений комплект листів, головний план і камінь як еталон — і клонуйте його 1:1 на інші поверхи "
                u"разом з усіма анотаціями, або користуйтесь швидким Copy / Paste Sheet нижче."
            )
            cta = u"Продовжити еталон" if R["pend_new"] else u"Додати перший еталон"

        self.tbRTitle.Text = head
        self.tbRSub.Text = sub
        self.tbRSummary.Text = summ
        self.btnCreatePkg.Content = cta
        self.btnResetDraft.Visibility = Visibility.Visible if pend else Visibility.Collapsed

        ok = not err
        self.btnCreatePkg.IsEnabled = ok
        for b in (self.btnAddRef, self.btnImportRef):
            b.IsEnabled = ok

        if not self.room_busy:
            st = R["status"]
            if not st:
                if R["errors"]:
                    st = u"Деякі еталони не вдалося прочитати: " + u" | ".join(R["errors"])
                else:
                    st = u"Готово. Режим 1:1 за еталоном увімкнено за замовчуванням — усі листи, види та анотації переносяться ідентично."
            self.tbRStatus.Text = st

    def on_rec_search_key(self, s, e):
        if e.Key == Key.Escape and self.tbRecSearch.Text:
            self.tbRecSearch.Text = u""
            e.Handled = True

    def on_room_create(self, s, e):
        r = self.cur_recipe()
        if r is not None:
            self.room_go("build", r)
        else:
            self.room_go("capture")

    def on_reset_draft(self, s, e):
        r = self.cur_recipe()
        if r is None:
            return
        try:
            store = DraftStore(r)
            if os.path.isfile(store.path):
                os.remove(store.path)
            self.room["pend"][r["id"]] = False
            self.room["status"] = u"Чернетку скинуто. Натисніть «Новий комплект», щоб почати з кроку 1."
            self.update_room_detail()
            self.render_recipes()
        except Exception as ex:
            self.set_status(u"Не вдалося скинути чернетку: " + err_text(ex))

    def on_room_align(self, s, e):
        r = self.cur_recipe()
        if r is not None:
            self.room_go("align", r)

    def room_go(self, action, recipe=None):
        if self.room_busy or self.closed:
            return
        if action == "help":
            try:
                show_help()
            except Exception as ex:
                self.set_status(u"Довідка: " + err_text(ex))
            return
        self.room_busy = True
        self.room_job = (action, recipe)
        self.room["status"] = u"Виконується…"
        self.win.Hide()
        if self.ev is None:
            self.do_room_action(uiapp)
            return
        self.handler.queue.append(("roomact", self.do_room_action))
        req = self.ev.Raise()
        if req != ExternalEventRequest.Accepted and req != ExternalEventRequest.Pending:
            self.handler.queue = [q for q in self.handler.queue if q[0] != "roomact"]
            self.room_busy = False
            self.room["status"] = u"Revit зайнятий активною командою. Натисніть Esc у Revit і спробуйте ще раз."
            self.win.Show()
            self.update_room_detail()

    def do_room_action(self, app):
        global uiapp, uidoc, doc
        R = self.room
        action, recipe = self.room_job
        self.room_job = None
        status = u""
        try:
            uiapp = app
            uidoc = app.ActiveUIDocument
            doc = uidoc.Document if uidoc else None
            if doc is None or doc.IsFamilyDocument:
                fail(u"Відкрийте RVT-проєкт.")
            if action in ("capture", "import"):
                result = capture() if action == "capture" else import_saved_recipe()
                R["sel"] = result["id"]
                status = u"✓ Еталон «{}» збережено. Тепер можна створити новий комплект.".format(result["name"])
            elif action == "copysheetann":
                status = copy_active_sheet_annotations()
            elif action == "pastesheetann":
                status = paste_sheet_annotations()
            elif action == "wizardsheetann":
                status = copy_sheet_annotations_wizard()
            elif action == "audit":
                data = inspect(pick_sheets())
                path = os.path.join(DATA, "audit_" + now() + ".json")
                write_json(path, data)
                show_report(u"Перевірка листів", json.dumps(data, ensure_ascii=False, indent=2) + "\n\n" + path)
                status = u"✓ Перевірку листів завершено. Модель не змінювалася."
            elif action == "align":
                status = align_existing_package(recipe)
            elif action == "elevations":
                status = convert_set_to_elevations()
            elif action == "fixmarkers":
                status = fix_elevation_markers()
            elif action == "snapmarkers":
                status = snap_elevation_markers()
            elif action == "movemarker":
                status = open_marker_nudge(app)
            elif action == "viewmaker":
                status = open_view_maker(app)
            elif action == "updatetitle":
                status = update_title_sheets()
            elif action == "build":
                report = build(recipe)
                if report["status"] == "rolled_back":
                    status = (u"Створення скасовано за підтвердженням. Нових листів немає. "
                              u"Налаштування збережено — натисніть «Продовжити комплект».")
                else:
                    status = u"✓ Комплект {} створено в моделі: листів — {}. {}".format(
                        report["package"], len(report["sheets"]),
                        u"Чернетка: перевірте зауваження звіту." if report["status"] == "draft"
                        else u"Усі види та анотації перенесено.")
                    try:
                        show_saved_package(report)
                    except Exception as exc:
                        status += u" Не вдалося відкрити список листів: " + err_text(exc)
        except (Cancelled, OperationCanceledException):
            status = u"Дію скасовано. Налаштування збережено."
        except Exception as exc:
            print(traceback.format_exc())
            status = u"Операцію не завершено: " + err_text(exc)
            TaskDialog.Show(u"Datum · Room Sets", status)
        self.room_busy = False
        R["status"] = status
        try:
            self.room_read(app)
        except Exception:
            pass
        try:
            self.win.Show()
            self.win.Activate()
        except Exception:
            pass
        R["force"] = True
        self.render_room()


def launch_room_sets():
    if _RS_MAIN[0] is not None:
        try:
            _RS_MAIN[0].win.Close()
        except Exception:
            pass
        _RS_MAIN[0] = None
    win = RoomSetsWindow(uiapp)
    _RS_MAIN[0] = win
    win.win.Show()
    return win


launch_room_sets()
