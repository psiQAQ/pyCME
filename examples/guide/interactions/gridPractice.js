function gridPractice(modes, columns, rows, legs) {
  const sweeps = rows * legs;
  const points = columns * sweeps;
  return {points, sweeps, bytes: 16 * modes * points};
}
