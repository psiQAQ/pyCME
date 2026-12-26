/** Original schematic. Nominal radii, wavelengths and the pulse path are illustrative. */
export function mark() {
  return `<svg width="40" height="36" viewBox="0 0 40 36" fill="none" aria-hidden="true">
    <path d="M2 20v-4m4 8V12m4 15V9m5 22V5m5 29V2m5 29V5m5 22V9m4 15V12m4 8v-4" stroke="currentColor" stroke-width="2.6" stroke-linecap="round"/></svg>`;
}

export function ring(alt) {
  // A photonic ring in oblique projection, evanescently coupled to a straight waveguide.
  const rails = Array.from({length: 11}, (_,i) =>
    `<ellipse rx="245" ry="155" cy="${12-i}" fill="none" stroke="#1b6478" opacity=".26" stroke-width="23"/>`).join('');
  const phase = Array.from({length: 180}, (_,i) => {
    const a=i*Math.PI/90, x=245*Math.cos(a), y=155*Math.sin(a);
    return `<path d="M${(x*1.08).toFixed(1)} ${(y*1.08).toFixed(1)}l${(x*(i%5?.013:.038)).toFixed(1)} ${(y*(i%5?.013:.038)).toFixed(1)}"/>`;
  }).join('');
  const spectrum = Array.from({ length: 71 }, (_, i) => {
    const x=59+i*8.3, center=i-35;
    const h=center===0?111:86/Math.cosh(center/11);
    const color=center===0?'#ffcc8b':center<0?'#56e3cf':'#8fe3fa';
    return `<path d="M${x.toFixed(1)} 617v-${h.toFixed(1)}" stroke="${color}" stroke-width="2.3"/>`;
  }).join('');
  return `<svg class="chip" viewBox="0 0 700 686" role="img" aria-label="${alt}">
  <defs>
    <radialGradient id="light"><stop stop-color="#00687b" stop-opacity=".56"/><stop offset="1" stop-color="#011e37" stop-opacity="0"/></radialGradient>
    <linearGradient id="glass" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#074267"/><stop offset=".38" stop-color="#068088"/><stop offset=".8" stop-color="#065670"/><stop offset="1" stop-color="#358aa0"/></linearGradient>
    <linearGradient id="color"><stop stop-color="#3c8ae2"/><stop offset=".35" stop-color="#51ffe2"/><stop offset=".6" stop-color="#ecffff"/><stop offset="1" stop-color="#35c4ff"/></linearGradient>
    <linearGradient id="bus"><stop stop-color="#fa794d"/><stop offset=".36" stop-color="#f7ad70"/><stop offset=".52" stop-color="#fff4c3"/><stop offset=".7" stop-color="#59e1ce"/><stop offset="1" stop-color="#44bcff"/></linearGradient>
    <linearGradient id="fade"><stop stop-color="#fff" stop-opacity="0"/><stop offset=".17" stop-color="#fff"/><stop offset=".83" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
    <mask id="ends"><rect width="1200" height="100" x="-600" y="133" fill="url(#fade)"/></mask>
    <pattern id="lattice" x="0" y="0" width="39" height="25" patternUnits="userSpaceOnUse" patternTransform="rotate(-16)"><path stroke="#86deeb" stroke-width=".65" opacity=".16" d="M39 0H0V25"/><circle r="1.3" fill="#98fbef" opacity=".45"/></pattern>
    <radialGradient id="vignette"><stop offset=".3" stop-color="white"/><stop offset="1" stop-color="black"/></radialGradient>
    <mask id="halo"><rect width="700" height="600" fill="url(#vignette)"/></mask>
    <filter id="glow" x="-80%" y="-180%" width="260%" height="460%"><feGaussianBlur stdDeviation="5"/></filter>
    <filter id="mist" x="-100%" y="-220%" width="300%" height="540%"><feGaussianBlur stdDeviation="15"/></filter>
    <path id="orbit" d="M-245 0a245 155 0 1 1 490 0a245 155 0 1 1 -490 0" pathLength="1000"/>
  </defs>
  <ellipse cx="340" cy="260" rx="385" ry="370" fill="url(#light)"/>
  <rect width="700" height="600" fill="url(#lattice)" mask="url(#halo)" opacity=".8"/>
  <g transform="translate(329 251) rotate(-16)">
    <g stroke="#75cfec" stroke-width="1" opacity=".34">${phase}</g>
    <g fill="none" stroke-width="1" stroke="#8cbdd4" opacity=".34">
      <ellipse rx="306" ry="194" stroke-dasharray="2 9"/><ellipse rx="193" ry="121"/>
      <path d="M-11 0h22M0 -8v16M-387 0h112m550 0h113M0-238v60"/>
    </g>
    <ellipse cx="0" cy="20" rx="245" ry="155" fill="none" stroke="#020e20" stroke-width="35" filter="url(#mist)"/>
    ${rails}
    <g fill="none">
      <use href="#orbit" stroke="#56d0da" stroke-width="25" opacity=".5"/>
      <use href="#orbit" stroke="url(#glass)" stroke-width="23"/>
      <use href="#orbit" stroke="#0d3255" stroke-width="16"/>
      <use href="#orbit" stroke="url(#color)" stroke-width="11" filter="url(#glow)" opacity=".85"/>
      <use href="#orbit" stroke="url(#color)" stroke-width="3.8"/>
      <use href="#orbit" stroke="#f3ffff" stroke-width="1.15"/>
      <use href="#orbit" class="circulating" stroke="#4bfff6" stroke-dasharray="160 840" style="--phase:-465" stroke-linecap="round" stroke-width="36" filter="url(#mist)"/>
      <use href="#orbit" class="circulating" stroke="#cafff9" stroke-dasharray="80 920" style="--phase:-505" stroke-linecap="round" stroke-width="17" filter="url(#glow)"/>
      <use href="#orbit" class="circulating" stroke="#fff" stroke-dasharray="36 964" style="--phase:-527" stroke-linecap="round" stroke-width="7"/>
    </g>
    <g mask="url(#ends)">
      <path d="M-500 195H500" stroke="#063048" stroke-width="18"/>
      <path d="M-500 185H500" stroke="#42889f" stroke-width="21"/>
      <path d="M-500 185H500" stroke="#0c4059" stroke-width="19"/>
      <rect x="-484" width="968" height="13" y="178.5" rx="6.5" fill="url(#bus)" filter="url(#glow)"/>
      <rect x="-484" width="968" height="4" y="183" fill="url(#bus)"/>
      <path d="M-484 185H484" stroke="#fffeef" stroke-width="1.6"/>
      <path d="M-484 185H-50" stroke="#fff9db" stroke-width="3.2" stroke-linecap="round" stroke-dasharray="56 80" class="flowing"/>
      <path d="M15 185H484" stroke="#fff" stroke-width="5.5" stroke-linecap="round" stroke-dasharray="4 33" class="outgoing"/>
    </g>
    <ellipse cx="-10" cy="171" rx="61" ry="17" fill="#fffba0" opacity=".33" filter="url(#mist)"/>
  </g>
  <g transform="translate(0 -7)">
    <path d="M49 617h602M49 623v-12m602 12v-12" fill="none" stroke="#608397" stroke-width="1"/>
    <g class="teeth" stroke-linecap="round">${spectrum}</g>
    <circle cx="349.5" cy="506" r="6" fill="#ffc17b" filter="url(#glow)"/>
    <circle cx="349.5" cy="506" r="2.7" fill="#fff3d2"/>
  </g></svg>`;
}

export function mixing(labels) {
  const ticks = Array.from({length:9}, (_, i)=>{
    const x = 68 + i*58, m=i-4;
    const h = [13,25,43,67,106][4-Math.abs(m)];
    return `<g class="tooth line-${Math.abs(m)}">
      <path d="M${x} 339v-${h}" stroke="${m ? '#0a8079':'#bd5c27'}" stroke-width="3.4"/>
      <circle cx="${x}" cy="${339-h}" r="4.5" fill="${m ? '#0a8079':'#bd5c27'}"/>
      </g>`;
  }).join('');
  return `<svg viewBox="0 0 600 400" aria-label="${labels[0]}" role="img" class="mixing">
    <defs><marker id="dir" viewBox="0 0 10 10" refX="5" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M0 0l10 5-10 5Z" fill="#08736d"/></marker></defs>
    <g fill="none">
    <circle cx="300" cy="102" r="77" stroke="#bbd9d4" stroke-width="17"/>
    <circle cx="300" cy="102" r="77" stroke="#117b78" stroke-width="2"/>
    <path d="M377 102a77 77 0 0 0-77-77" stroke="#08736d" stroke-width="2.7" marker-end="url(#dir)"/>
    <path d="M46 200h508" stroke="#bbd9d4" stroke-width="15" stroke-linecap="round"/>
    <path d="M46 200h254" stroke="#c8632b" stroke-width="3"/>
    <path d="M300 200h250" stroke="#08736d" stroke-width="3" marker-end="url(#dir)"/>
    <path d="M68 77h111l49 41M437 101h96M470 101v84" stroke="#8fa7a7" stroke-dasharray="4 4"/>
    <path class="into-ring" d="M78 200H300a80 80 0 1 0 0-160a80 80 0 1 0 0 160h210" stroke="#bc5424" stroke-width="3.4" stroke-dasharray="12 17" opacity=".8"/>
    <path d="M46 339h508" stroke="#a1b6b6" stroke-width="1.5"/>
    <path class="pair-arrow" d="M290 250q-38 -10 -48 8 M310 250q38 -10 48 8" stroke="#08736d" stroke-width="1.7" marker-end="url(#dir)"/>
    </g>${ticks}
    <g font-size="16" fill="#193a46"><text x="68" y="66">${labels[1]}</text><text x="533" y="89" text-anchor="end">${labels[2]}</text>
    <text x="68" y="177" fill="#a64a23">${labels[3]}</text>
    <text x="300" y="109" text-anchor="middle" font-family="Cambria,Georgia,serif" font-size="28" font-style="italic">χ⁽³⁾</text>
    <text x="242" y="371" text-anchor="middle">−μ</text><text x="300" y="371" text-anchor="middle">0</text><text x="358" y="371" text-anchor="middle">+μ</text></g>
  </svg>`;
}
