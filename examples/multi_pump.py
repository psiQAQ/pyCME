"""Independent drives, two on one tooth. Book §18.7, #run-multi_pump.

Run python -m examples.multi_pump from the project root. This short numerical
example illustrates coherent addition, power ramps, reverse sweeps and an
unsampled terminal state. It does not model a specific fabricated device.
"""
import math

from pycme import Node, Pump, Simulation
from pycme.normalized import normalized_project, scales


def make_project():
    base = normalized_project(modes=33, x=2.4, alpha=-1., d2=.12, end_alpha=None,
                              step=.005, finish=12., samples=241, seed=42, rms=1.e-6)
    rate, _ = scales(base.model)

    def node(time, alpha=None, x=None, *, jump=False):
        return Node(time/rate, None if alpha is None else alpha*rate, x,
                    power_mode="step" if jump else "linear")

    main = Pump((node(0,-1.,2.4), node(3.,1.), node(4.25,x=3.),
                 node(5.,1.), node(8.,-1.), node(12.038,-1.)), key=1)
    side = Pump((node(0,.48,0.), node(2.37,x=.36), node(4.,.8),
                 node(7.,x=0.,jump=True)), mu=2, phase=math.pi/2, key=2)
    other = Pump((node(0,.48,.09), node(4.,.8), node(9.,x=0.,jump=True)),
                 mu=2, phase=math.pi, key=3)
    return base.with_pumps((main,side,other), sample_every=10).with_analysis_eta(.5)


if __name__ == "__main__":
    simulation = Simulation(make_project())
    result = simulation.run(outputs=[{"quantity":"input_power", "pump":2, "name":"X2"},
                                     {"quantity":"through_mode", "mode":2, "name":"out2"}])
    print(result.to_json())
