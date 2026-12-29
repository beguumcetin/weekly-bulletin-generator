//Panelin ortak iskeleti: yan menü ve üst çubuk. Her sayfa bu dosyayı <body>'nin
//başında çağırır; böylece menü tek yerden yönetilir.
(function () {
	var MENU = [
		{ items: [{ href: "index.html", icon: "grid", label: "Ana Sayfa" }] },
		{
			title: "Veri",
			items: [
				{ href: "evds-verileri.html", icon: "cloud-download", label: "EVDS Verileri" },
				{ href: "database-verileri.html", icon: "database", label: "Database Verileri" },
			],
		},
		{
			title: "Bülten",
			items: [
				{ href: "bulten-olustur.html", icon: "file-earmark-text", label: "Bülten Oluştur" },
				{ href: "bulten-gecmisi.html", icon: "clock-history", label: "Bülten Geçmişi" },
				{ href: "ai-konfigurasyon.html", icon: "sliders", label: "AI Konfigürasyonu" },
			],
		},
	];

	var STORAGE_KEY = "panel-menu-dar";
	var currentPage = location.pathname.split("/").pop() || "index.html";
	var pageTitle = "";

	var menuHtml = MENU.map(function (group) {
		var links = group.items.map(function (item) {
			var isActive = item.href === currentPage;
			if (isActive) pageTitle = item.label;
			return '<a class="panel-link' + (isActive ? " active" : "") + '" href="' + item.href + '" title="' + item.label + '"' +
				(isActive ? ' aria-current="page"' : "") + '>' +
				'<i class="bi bi-' + item.icon + '" aria-hidden="true"></i><span>' + item.label + '</span></a>';
		}).join("");
		return (group.title ? '<div class="panel-group">' + group.title + '</div>' : "") + links;
	}).join("");

	document.body.insertAdjacentHTML("afterbegin",
		'<a class="visually-hidden-focusable panel-skip" href="#icerik">İçeriğe geç</a>' +
		'<aside class="panel-sidebar" id="yanMenu">' +
		'<a class="panel-brand" href="index.html"><img src="assets/images/itosam-logo.svg" alt="İTOSAM"></a>' +
		'<nav aria-label="Ana menü">' + menuHtml + '</nav>' +
		'</aside>' +
		'<div class="panel-backdrop"></div>' +
		'<header class="panel-topbar">' +
		'<button type="button" class="panel-toggle" aria-label="Menüyü aç veya kapat" aria-controls="yanMenu"><i class="bi bi-list" aria-hidden="true"></i></button>' +
		'<h1>' + pageTitle + '</h1>' +
		'</header>');

	var toggleButton = document.querySelector(".panel-toggle");
	var smallScreen = window.matchMedia("(max-width: 991.98px)");

	function updateExpanded() {
		var isOpen = smallScreen.matches
			? document.body.classList.contains("menu-acik")
			: !document.body.classList.contains("menu-dar");
		toggleButton.setAttribute("aria-expanded", String(isOpen));
	}

	function closeMobileMenu() {
		document.body.classList.remove("menu-acik");
		updateExpanded();
	}

	if (localStorage.getItem(STORAGE_KEY) === "1") {
		document.body.classList.add("menu-dar");
	}
	updateExpanded();

	//telefonda menü üstten açılır, masaüstünde daralıp genişler
	toggleButton.addEventListener("click", function () {
		if (smallScreen.matches) {
			document.body.classList.toggle("menu-acik");
		} else {
			var isNarrow = document.body.classList.toggle("menu-dar");
			localStorage.setItem(STORAGE_KEY, isNarrow ? "1" : "0");
		}
		updateExpanded();
	});

	document.querySelector(".panel-backdrop").addEventListener("click", closeMobileMenu);
	document.addEventListener("keydown", function (event) {
		if (event.key === "Escape") closeMobileMenu();
	});
	smallScreen.addEventListener("change", closeMobileMenu);
})();
