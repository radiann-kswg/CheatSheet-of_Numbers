// 配色の手動切替。auto は OS の prefers-color-scheme に従う。
// head で同期読込して、描画前に保存済みの配色を当てる。
(() => {
	const KEY = "cheatsheet-theme";
	const apply = (theme) => {
		if (theme === "auto") delete document.documentElement.dataset.theme;
		else document.documentElement.dataset.theme = theme;
	};
	let saved = "auto";
	try {
		const value = localStorage.getItem(KEY);
		if (value === "light" || value === "dark") saved = value;
	} catch { /* 保存領域が使えない環境では auto のまま。 */ }
	apply(saved);

	addEventListener("DOMContentLoaded", () => {
		const select = document.getElementById("theme");
		select.value = saved;
		select.addEventListener("change", () => {
			apply(select.value);
			try { localStorage.setItem(KEY, select.value); } catch { /* 上と同じ。 */ }
		});
	});
})();
