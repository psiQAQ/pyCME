"""Real Qt controls. The table and preview operate on the same sparse paths."""
from dataclasses import replace
import math

import numpy as np
import pytest

pytest.importorskip("PySide6")
from PySide6 import QtCore as Qt, QtWidgets as W
from pycme import Node, Project, Pump
from pycme.editor import Editor
from pycme.scan_editor import ScanDialog


@pytest.fixture
def path():
    base = Project.load("examples/seven_modes.json")
    pump = Pump((Node(0, .2, 1e-32), Node(.13, .5), Node(.2, power=2e-32),
                 Node(.4, .1), Node(1.05, power=0., power_mode="step")))
    return base.with_pumps([pump], step=.1, sample_every=4)


def test_colors_sort_sparse_cells_live_sampling_and_snap(qt_app, path):
    d = ScanDialog(None, path)
    d.show()
    qt_app.processEvents()
    row = lambda i: d.table.item(i, 0)
    assert not row(0).flags() & Qt.Qt.ItemIsEditable
    assert [row(i).background().color().name() for i in range(1,4)] == [
        "#ffe3e1", "#dfedff", "#def4e6"]
    # A tie goes to the earlier sample at t = 0.
    assert "200000" in row(2).toolTip() and row(2).toolTip().splitlines()[2].endswith(" 0")
    assert d.table.cellWidget(1, d.SNAP) is not None
    assert d.table.cellWidget(3, d.SNAP) is None
    assert not d.table.item(1, d.POWER).text()
    assert d.table.item(1, d.POWER).data(Qt.Qt.UserRole)
    d.snap_all.click()
    assert len(d.pumps[0].nodes) == 5 and d.error.text()
    assert d.pumps[0].nodes[-1].time == pytest.approx(1.2)
    row(1).setText("650000")
    assert [n.time for n in d.pumps[0].nodes] == [0, .2, .4, .65, pytest.approx(1.2)]
    assert d.pumps[0].nodes[3].power is None
    d.table.cellWidget(3,d.SNAP).click()
    assert d.pumps[0].nodes[3].time == .8
    d.stride.setText("2")
    assert row(1).background().color().name() == "#def4e6"
    assert d.snapshot().sampling.every == 2
    d.reject()
    d.deleteLater()


def test_pump_identity_and_reference_are_independent(qt_app, path):
    d = ScanDialog(None, path)
    d.add_pump.click()
    d.add_pump.click()
    assert d.current == 2 and len(d.pumps) == 3
    d.mode.setValue(-2)
    d.phase_mode.setCurrentIndex(d.phase_mode.findData("locked"))
    last = d.pumps[-1]
    assert last.mu == -2 and 0 < last.phase < math.tau
    d.preview_mode.setCurrentIndex(d.preview_mode.findData("some"))
    d.boxes[last.key].setChecked(True)
    d.previous.click()
    d.delete_pump.click()
    assert d.pumps[-1] == last and d.current == 1
    assert d.boxes[last.key].isChecked()
    d.reference.setCurrentIndex(d.reference.findData("grid"))
    old = d.snapshot().program.omega(1, .4)
    d.lock.setCurrentIndex(d.lock.findData("laser"))
    assert d.snapshot().program.omega(1, .4) == old
    assert d.snapshot().pumps[1].phase == last.phase
    d.add_pump.click()
    assert not d.boxes[d.pumps[-1].key].isChecked()
    d.preview_mode.setCurrentIndex(d.preview_mode.findData("all"))
    assert len(d.powers) == 3
    assert all(line.getData()[0][-1] == pytest.approx(1.05e6) for line in d.powers)
    d.deleteLater()


def test_main_editor_uses_only_step_and_stride_for_rk4(qt_app, path):
    e = Editor()
    e.load(path)
    assert "samples" not in e.edits and "finish_s" not in e.edits
    assert e.snapshot().to_json() == path.to_json()
    e.edits["sample_every"].setText("3")
    assert e.snapshot().sampling.count == 4
    assert "4" in e.timing.text()
    e.method.select("DOP853")
    e.edits["output_interval"].setText("100000")
    p = e.snapshot()
    assert p.sampling.count == 11 and p.sampling.step is None
    d = ScanDialog(None, p)
    assert d.table.item(1, 0).background().color().name() == "#dfedff"
    d.deleteLater()
    e.deleteLater()
