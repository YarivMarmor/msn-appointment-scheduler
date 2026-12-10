import tkinter as tk
import pytest
from appointment_scheduler.gui import SchedulerApp, auto_scale, RUN_MODES

def test_auto_scale():
    assert auto_scale(300, 200) == 0.75
    assert auto_scale(1200, 720) == 1.0
    assert auto_scale(4000, 3000) == 2.0

def test_display_and_calculation(monkeypatch):
    try:
        app = SchedulerApp()
    except tk.TclError:
        pytest.skip("Tk display unavailable")
    try:
        app.update()
        app.geometry("650x450")
        app.update()
        app.display_size.set("75%")
        app._apply_scale()
        app.update()
        assert app.scale == 0.75
        assert app.viewport.xview()[1] < 1
        assert app.viewport.yview()[1] < 1
        before = {k: v.get() for k, v in app.vars.items()}
        app.display_size.set("200%")
        app._apply_scale()
        app.update()
        assert app.scale == 2.0
        assert app.viewport.xview()[1] < 1
        assert app.viewport.yview()[1] < 1
        app._fit_display()
        assert app.display_size.get() == "Auto"
        assert app.scale == 0.75
        assert before == {k: v.get() for k, v in app.vars.items()}
        monkeypatch.setitem(RUN_MODES, "Fast for exploration", 250)
        def fail(*args, **kwargs):
            pytest.fail(str(args))
        monkeypatch.setattr("appointment_scheduler.gui.messagebox.showerror", fail)
        app._calculate()
        app.update()
        assert len(app.tree.get_children()) == 15
        assert app.export_button.instate(["!disabled"])
        result = app.result
        app.display_size.set("125%")
        app._apply_scale()
        app.update()
        assert app.result is result
        assert len(app.tree.get_children()) == 15
    finally:
        app.destroy()
