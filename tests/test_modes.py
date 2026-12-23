import json

import numpy as np
import pytest

from pycme import CME, Project


TABLE = """mu,dint_rad_s,kappa0_s_inv,kappa_ex_s_inv
-2,4,0.1,0.2
-1,1,0.2,0.2
0,0,0.3,0.2
1,1,0.4,0.2
2,4,0.5,0.2
"""
PARAMS = dict(omega0=1000, d1=10, detuning=.4, g0=.8, power=1e-33)


def test_recorded_table_is_equivalent_to_polynomial_and_survives_source_removal(tmp_path):
    from pycme.archive import load_result, save_result

    source = tmp_path / "模式 表.csv"
    source.write_bytes(TABLE.encode())
    table = CME.from_csv(source, **PARAMS)
    expected = CME(mu=[-2,-1,0,1,2], d2=2, kappa0=[.1,.2,.3,.4,.5], kappa_ex=.2, **PARAMS)
    np.testing.assert_array_equal(table.omega, expected.omega)
    np.testing.assert_array_equal(table.dint, table.mu**2)
    initial = [0,.2j,1,.1,0]
    p = Project(table, initial, [0,.1,1])
    result = p.run()
    reference = Project(expected, initial, [0,.1,1]).run()
    np.testing.assert_array_equal(result.amplitudes, reference.amplitudes)
    data = json.loads(p.to_json())["model_si"]
    assert data["mode_table_csv"] == TABLE
    assert not {"mu", "d2", "kappa0", "kappa_ex"}.intersection(data)
    path = tmp_path / "results.h5"
    save_result(path, p, result)
    assert source.read_bytes() == TABLE.encode()
    source.unlink()
    restored, _ = load_result(path)
    np.testing.assert_array_equal(restored.run().amplitudes, reference.amplitudes)


@pytest.mark.parametrize("old,new", [
    ("dint_rad_s","dint_Hz"), ("-1,1","-2,1"), ("-1,1,0.2,0.2\n",""),
    ("0,0,", "0,0.01,"), ("1,1,0.4","1,nan,0.4"),
    ("1,1,0.4","1,1,-1"), ("2,4,0.5","2,-20,0.5"),
    ("-2,4","-2.0,4"), ("2,4,0.5", "2,4,0.5,0.5"),
])
def test_table_rejects_unknown_units_missing_duplicates_and_invalid_rows(old, new):
    with pytest.raises(ValueError):
        CME(mode_table_csv=TABLE.replace(old, new), **PARAMS)


def test_overlapping_sources_rejected_and_table_changes_are_used_by_the_solver():
    with pytest.raises(ValueError, match="d2"):
        CME(mode_table_csv=TABLE, d2=0, **PARAMS)
    a = CME(mode_table_csv=TABLE, **PARAMS)
    b = CME(mode_table_csv=TABLE.replace("-1,1,", "-1,0.2,"), **PARAMS)
    initial = [0, 1, 0, 0, 0]
    run_a = Project(a, initial, [0,.1]).run()
    run_b = Project(b, initial, [0,.1]).run()
    assert abs(run_a.amplitudes[1,1] - run_b.amplitudes[1,1]) > .05
