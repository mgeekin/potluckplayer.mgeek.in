// Accent picker: recolours the page and swaps in the matching real screenshot. Copy buttons for the install blocks.
(function () {
  var colors = { violet: "#8b5cf6", blue: "#3b82f6", teal: "#14b8a6", amber: "#f59e0b", pink: "#ec4899" };
  var img = document.getElementById("hero-img");
  var root = document.documentElement;
  var loaded = {};

  function setAccent(name) {
    if (!colors[name]) return;
    root.style.setProperty("--accent", colors[name]);
    var src = "assets/shots/hero-" + name + ".webp";
    if (img.getAttribute("src") === src) return;
    img.classList.add("swap");
    var pre = new Image();
    pre.onload = function () { img.src = src; img.classList.remove("swap"); };
    pre.onerror = function () { img.classList.remove("swap"); };
    pre.src = src;
  }

  var inputs = document.querySelectorAll('input[name="accent"]');
  Array.prototype.forEach.call(inputs, function (input) {
    input.addEventListener("change", function () { if (input.checked) setAccent(input.value); });
  });
  // warm the cache once the page is idle so the first pick is instant
  window.addEventListener("load", function () {
    setTimeout(function () {
      Object.keys(colors).forEach(function (n) { if (!loaded[n]) { (new Image()).src = "assets/shots/hero-" + n + ".webp"; loaded[n] = 1; } });
    }, 800);
  });

  Array.prototype.forEach.call(document.querySelectorAll(".code .copy"), function (btn) {
    btn.addEventListener("click", function () {
      var text = btn.parentNode.querySelector("pre").innerText;
      var done = function () { btn.textContent = "Copied"; setTimeout(function () { btn.textContent = "Copy"; }, 1500); };
      if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(text).then(done, function () {});
      else { var t = document.createElement("textarea"); t.value = text; document.body.appendChild(t); t.select(); try { document.execCommand("copy"); done(); } catch (e) {} document.body.removeChild(t); }
    });
  });
})();
