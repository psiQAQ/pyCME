(function () {
  const menus = ["gridModes","gridSize","gridLegs"].map(id => document.getElementById(id));
  function preview() {
    const [modes, size, legs] = menus.map(item => Number(item.value));
    const cost = gridPractice(modes, size, size, legs);
    document.getElementById("gridCost").textContent =
      cost.sweeps + " 程扫频，" + cost.points + " 个工作点，点场占 " + (cost.bytes/1048576).toFixed(2) + " MiB";
  }
  menus.forEach(item => item.addEventListener("change", preview));
  preview();
}());
