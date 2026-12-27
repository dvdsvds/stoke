(function () {
  var box = document.querySelector(".search");
  var input = document.getElementById("site-search");
  var results = document.getElementById("search-results");
  if (!box || !input || !results) return;

  var root = document.body.dataset.root || "";
  var ko = document.documentElement.lang === "ko";
  var index = null;

  function load() {
    if (!index) {
      index = fetch(root + "assets/search-index." + (ko ? "ko" : "en") + ".json").then(function (r) {
        if (!r.ok) throw new Error(r.status);
        return r.json();
      });
      index.catch(function () { index = null; });
    }
    return index;
  }

  function message(text) {
    var p = document.createElement("p");
    p.textContent = text;
    results.replaceChildren(p);
    results.hidden = false;
  }

  // Title matches come first, then the description, then the page text.
  function rank(page, q) {
    if (page.title.toLowerCase().includes(q)) return 0;
    if (page.excerpt.toLowerCase().includes(q)) return 1;
    return page.text.toLowerCase().includes(q) ? 2 : 3;
  }

  function show(pages, q) {
    var found = pages
      .map(function (page) { return { page: page, rank: rank(page, q) }; })
      .filter(function (m) { return m.rank < 3; })
      .sort(function (a, b) { return a.rank - b.rank; })
      .slice(0, 8);
    if (!found.length) return message(ko ? "검색 결과가 없습니다." : "No results.");
    results.replaceChildren.apply(results, found.map(function (m) {
      var a = document.createElement("a");
      var title = document.createElement("b");
      var excerpt = document.createElement("span");
      a.href = root + m.page.url;
      title.textContent = m.page.title;
      excerpt.textContent = m.page.excerpt;
      a.append(title, excerpt);
      return a;
    }));
    results.hidden = false;
  }

  function search() {
    var q = input.value.trim().toLowerCase();
    if (!q) { results.hidden = true; return; }
    load().then(function (pages) {
      if (input.value.trim().toLowerCase() === q) show(pages, q);
    }, function () {
      message(ko ? "검색 목록을 불러오지 못했습니다." : "Could not load the search index.");
    });
  }

  input.addEventListener("input", search);
  input.addEventListener("focus", search);

  box.addEventListener("keydown", function (e) {
    if (e.key === "Escape") {
      results.hidden = true;
      input.blur();
      return;
    }
    if (e.key !== "ArrowDown" && e.key !== "ArrowUp") return;
    var items = [input].concat(Array.from(results.querySelectorAll("a")));
    var next = items[items.indexOf(document.activeElement) + (e.key === "ArrowDown" ? 1 : -1)];
    if (next && !results.hidden) {
      e.preventDefault();
      next.focus();
    }
  });

  document.addEventListener("click", function (e) {
    if (!box.contains(e.target)) results.hidden = true;
  });
  box.addEventListener("focusout", function (e) {
    if (e.relatedTarget && !box.contains(e.relatedTarget)) results.hidden = true;
  });

  document.addEventListener("keydown", function (e) {
    if (e.key !== "/" || e.ctrlKey || e.metaKey || e.altKey) return;
    if (/^(INPUT|TEXTAREA)$/.test(document.activeElement.tagName)) return;
    e.preventDefault();
    input.focus();
  });
})();
