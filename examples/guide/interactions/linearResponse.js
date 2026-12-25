function modeResponse(mu, level) {
  const steps = 1000 * 2**level;
  const h = 2.5e-9 / steps;
  const x = -7.2772e8 * h / 2;
  const y = -13457450.171834908 * mu**2 * h / 2;
  // Horner evaluation of R4(x+iy). The largest single rotation is below π.
  let re = 1, im = 0;
  for (let j=4; j>0; j--) {
    const real = 1 + (x*re - y*im)/j;
    im = (y*re + x*im)/j;
    re = real;
  }
  const gain = Math.hypot(re, im);
  const ratio = Math.exp(steps * (Math.log(gain) - x));
  const phase = steps * (Math.atan2(im, re) - y);
  return {steps, gain, ratio, phase};
}
