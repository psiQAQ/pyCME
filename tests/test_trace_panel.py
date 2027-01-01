"""Time histories, including sweeps that cross the same detuning twice."""
import numpy as np
import pytest

pytest.importorskip("PySide6")
from pycme import Node, Project, Pump
from pycme.plots import PlotPanel, SlowTraces


def project():
    base = Project.load("examples/seven_modes.json")
    up = Pump((Node(0,0.,1.e-32), Node(.38,.9), Node(.8,0.), Node(1.,0.)), key=1)
    off = Pump((Node(0,.4,1.e-32), Node(.37,power=0.,power_mode="step")), key=4, mu=2)
    extra = Pump((Node(0,.4,2.e-32),), key=6, mu=-1)
    return base.with_pumps([up,off,extra], sample_every=4)


def choose(combo, key):
    index = combo.findData(key)
    assert index >= 0, key
    combo.setCurrentIndex(index)


def test_trace_controls_follow_language_after_opening_in_english(qt_app, monkeypatch):
    from pycme import messages
    from pycme.localization import translate_widgets

    monkeypatch.setattr(messages, "language", "en")
    panel = PlotPanel("cavity")
    controls = panel.slow
    assert controls.left.title.text() == "Left"
    assert controls.dynamic.text() == "Active only"
    choose(controls.x, "detuning")
    choose(controls.right.kind, "input_power")
    before = controls.choices()
    monkeypatch.setattr(messages, "language", "zh-CN")
    translate_widgets(panel)
    assert controls.left.title.text() == "左轴"
    assert controls.x.currentText() == "输入光失谐"
    assert controls.right.kind.currentText() == "输入光功率"
    assert controls.dynamic.text() == "动态泵浦齿"
    assert controls.local_button.text() == "局部时间"
    assert controls.choices() == before
    choose(controls.x, "time")
    monkeypatch.setattr(messages, "language", "en")
    translate_widgets(panel)
    assert controls.x.currentText() == "Time"
    assert controls.right.kind.currentText() == "Input power"
    panel.deleteLater()


def test_independent_quantities_and_tracking_deleted_sources(qt_app):
    p = project()
    r = p.run()
    panel = PlotPanel("cavity")
    controls = panel.slow
    traces = SlowTraces(p,r)
    def redraw():
        panel.draw_power(p,traces,False,0)
    panel.changed.connect(redraw)
    redraw()
    assert controls.left.kind.count() == 10 and controls.right.kind.count() == 11
    choose(controls.left.kind, "input_power")
    choose(controls.left.pump,6)
    choose(controls.right.kind, "detuning")
    choose(controls.right.pump,4)
    assert controls.left.request().pump == 3
    assert controls.right.request().pump == 2
    np.testing.assert_allclose(panel.series[0], 2e-29, atol=0)
    assert panel.right.view.isVisible()
    choose(controls.x,"detuning")
    assert controls.left.kind.count() == 9 and controls.right.kind.count() == 10
    assert controls.right.kind.findData("detuning") == -1
    assert not np.all(np.diff(panel.times) >= 0)
    choose(controls.x,"time")
    choose(controls.right.kind,"detuning")
    choose(controls.right.pump,4)
    p = p.with_pumps([p.pumps[0],p.pumps[2]])
    traces = SlowTraces(p,p.run())
    redraw()
    assert controls.left.request().pump == 2
    assert controls.right.pump.currentIndex() == -1
    assert panel.info.text() and panel.series is None
    panel.deleteLater()


def test_path_overlay_and_local_navigation_reuse_frames(qt_app):
    p = project()
    r = p.run()
    panel = PlotPanel("cavity")
    controls = panel.slow
    traces = SlowTraces(p,r)
    panel.changed.connect(lambda: panel.draw_power(p,traces,False,0))
    panel.draw_power(p,traces,False,0)
    choose(controls.left.kind, "through_mode")
    controls.left.mode.setValue(2)
    choose(controls.right.kind, "detuning")
    # Switching from a branch to the path must discard the per-frame connection mask.
    choose(controls.x,"detuning")
    choose(controls.right.kind, "input_power")
    choose(controls.x,"time")
    choose(controls.right.kind,"detuning")
    assert panel.comb.curve.getPath().elementCount() > 1
    assert len(panel.comb.getData()[0]) > 1
    assert .38e6 in panel.comb.getData()[0] and .38e6 not in panel.times
    choose(controls.x, "detuning")
    choose(controls.right.kind, "input_power")
    controls.local_button.click()
    panel.show()
    qt_app.processEvents()
    seen = []
    panel.sampleRequested.connect(seen.append)
    controls.select(0)
    controls.next.click()
    assert seen == [0,16]
    panel.mark_sample(16)
    assert controls.local_cursor.value() == pytest.approx(.8e6)
    controls.previous.click()
    assert seen[-1] == 0
    assert len(panel.times) == len(r.time)
    panel.deleteLater()
