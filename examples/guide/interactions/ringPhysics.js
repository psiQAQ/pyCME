// Chapter 10. Identical injected pulses, no dispersion or Kerr term.
// A unit peak enters on trip zero. The coupler returns 0.9 of the field,
// the waveguide transmits 8/9, and the residual phase is 0 or pi.
function pulseSample(m, fraction, fastPs, sign) {
  const drive = fastPs >= 4 ? 0 : Math.sin(Math.PI * fastPs / 4) ** 2;
  const q = sign * 0.8;
  const entrance = drive * (1 - q ** (m + 1)) / (1 - q);
  return {
    drive, entrance,
    field: entrance * (8 / 9) ** fraction,
    slowPs: 10 * m,
    labPs: 10 * (m + fraction) + fastPs,
  };
}

// A spatial snapshot fixes the laboratory clock, not the row number.
function ringFieldAt(labPs, fraction, sign) {
  const retardedPs = labPs - 10 * fraction;
  if (retardedPs < 0) return 0;
  return pulseSample(Math.floor(retardedPs / 10), fraction, retardedPs % 10, sign).field;
}

// Uniform ring, a single power coupler and second-order dispersion only.
// The two linewidths are energy decay rates divided by 2 pi.
function meanFieldScales(parameters) {
  const { fsrGHz, intrinsicMHz, externalMHz, detuningMHz, lengthMm, beta2, gamma,
    peakW, inputMw, maxOffsetTHz } = parameters;
  if (!Object.values(parameters).every(Number.isFinite) || fsrGHz <= 0 || lengthMm <= 0 ||
      peakW <= 0 || externalMHz < 0 || intrinsicMHz < 0 || inputMw < 0 || maxOffsetTHz < 0) return null;

  const periodPs = 1000 / fsrGHz;
  const perMHz = 2 * Math.PI * periodPs * 1e-6;
  const intrinsic = perMHz * intrinsicMHz;
  const coupling = -Math.expm1(-perMHz * externalMHz);
  const detuning = perMHz * detuningMHz;
  const loss = (intrinsic + coupling) / 2;
  const logLoss = perMHz * (intrinsicMHz + externalMHz) / 2;
  const lengthM = lengthMm * 1e-3;
  const nonlinear = Math.abs(gamma) * lengthM * peakW;
  const dispersion = Math.abs(beta2) * (lengthMm * 1e-6) * (2 * Math.PI * maxOffsetTHz) ** 2 / 2;
  const drive = Math.sqrt(coupling * inputMw * 1e-3 / peakW);

  // |(1 - exp(-logLoss - i delta))/(loss + i delta) - 1| for a linear CW probe.
  // Avoid subtracting almost equal real parts at high finesse.
  const r = Math.exp(-logLoss);
  const real = -Math.expm1(-logLoss) - loss + 2 * r * Math.sin(detuning / 2) ** 2;
  const imag = r * Math.sin(detuning) - detuning;
  const linearError = coupling === 0 ? null : Math.hypot(real, imag) / Math.hypot(loss, detuning);
  const values = { periodPs, intrinsic, coupling, detuning, loss, logLoss, nonlinear,
    dispersion, drive };
  if (!Object.values(values).every(Number.isFinite) || (externalMHz > 0 && !Number.isFinite(linearError))) return null;
  // Compare frequencies directly. Rounding the phase can put exactly half an FSR below pi.
  return { ...values, linearError, checkResonance: Math.abs(detuningMHz) >= 500 * fsrGHz };
}
