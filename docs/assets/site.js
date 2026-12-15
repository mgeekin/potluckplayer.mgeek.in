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

  // Download buttons from artifacts.json (written by CI after each build). If it is missing, empty or unreachable, the fallback
  // buttons already in the page (latest release, all releases) stay.
  var box = document.getElementById("downloads"), meta = document.getElementById("dl-meta");
  function ok(u) { return typeof u === "string" && u.indexOf("https://github.com/") === 0; }
  function mb(n) { return n >= 1048576 ? (n / 1048576).toFixed(1) + " MB" : Math.max(1, Math.round(n / 1024)) + " KB"; }
  if (box && window.fetch) {
    fetch("artifacts.json", { cache: "no-cache" }).then(function (r) { return r.ok ? r.json() : Promise.reject(); }).then(function (d) {
      var list = (d.artifacts || []).filter(function (a) { return ok(a.url); });
      if (!list.length) return;
      var names = { linux: "Linux", windows: "Windows", macos: "macOS", all: "Checksums" }, order = ["linux", "windows", "macos", "all"];
      box.textContent = "";
      order.forEach(function (p) {
        var items = list.filter(function (a) { return a.platform === p; });
        if (!items.length) return;
        var g = document.createElement("div"); g.className = "dl-group";
        var h = document.createElement("h3"); h.textContent = names[p]; g.appendChild(h);
        var row = document.createElement("div"); row.className = "dl-list";
        items.forEach(function (a) {
          var l = document.createElement("a"); l.className = "dl"; l.href = a.url;
          var s = document.createElement("strong"); s.textContent = a.label;
          var m = document.createElement("span"); m.textContent = a.file + " (" + mb(a.size) + ")";
          l.appendChild(s); l.appendChild(m); row.appendChild(l);
        });
        g.appendChild(row); box.appendChild(g);
      });
      if (meta) meta.textContent = "Version " + d.version + " (" + d.tag + "), built " + (d.updated || "").slice(0, 10) + ". Older builds are on the releases page.";
      if (d.release_url && ok(d.release_url)) {
        var more = document.createElement("p"); more.className = "note";
        var a = document.createElement("a"); a.href = d.release_url; a.textContent = "Release notes and all files for this build";
        more.appendChild(a); box.appendChild(more);
      }
    }).catch(function () { /* keep the fallback buttons */ });
  }
})();
